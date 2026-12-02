from flask import Blueprint, flash, jsonify, redirect, render_template, request, url_for

from cine_paradiso_web.constants import TOKEN_COOKIE_NOMBRE
from cine_paradiso_web.seguridad import verificar_administrador
from cine_paradiso_web.services.api_service import ApiError
from cine_paradiso_web.services.butacas_services import (
    actualizar_butaca,
    configurar_grilla_butacas,
    crear_butaca_sala,
    crear_compra_butacas,
    dar_de_baja_butaca,
    listar_butacas_sala,
    obtener_mapa_butacas,
    preview_baja_butaca,
)
from cine_paradiso_web.services.funciones_service import listar_salas

butacas_bp = Blueprint('butacas', __name__)
butacas_admin_bp = Blueprint('butacas_admin', __name__, url_prefix='/admin/butacas')


def _agrupar_por_fila(butacas: list[dict]) -> list[dict]:
    filas_dict: dict[str, list[dict]] = {}
    for b in butacas:
        filas_dict.setdefault(b['fila'], []).append(b)
    return [
        {'fila': fila, 'butacas': sorted(lista, key=lambda x: x['numero'])}
        for fila, lista in filas_dict.items()
    ]


@butacas_bp.route('/funciones/<int:id_funcion>/butacas', methods=['GET', 'POST'])
def butacas(id_funcion: int):
    if request.method == 'POST':
        if not request.cookies.get(TOKEN_COOKIE_NOMBRE):
            flash('Tenés que iniciar sesión para reservar butacas.', 'error')
            return redirect(url_for('auth.login'))

        butacas_seleccionadas = request.form.getlist('butacas')
        if not butacas_seleccionadas:
            flash('Seleccioná al menos una butaca para continuar.', 'warning')
            return redirect(url_for('butacas.butacas', id_funcion=id_funcion))

        try:
            ids_butacas = [int(id_b) for id_b in butacas_seleccionadas]
            compra = crear_compra_butacas(id_funcion, ids_butacas)
            return redirect(url_for('servicios.paso_servicios', id_compra=compra['id_compra']))
        except ApiError as error:
            flash(error.mensaje, 'error')
            return redirect(url_for('butacas.butacas', id_funcion=id_funcion))

    try:
        mapa = obtener_mapa_butacas(id_funcion)
    except ApiError as error:
        flash(error.mensaje, 'error')
        mapa = {'funcion': {}, 'capacidad': 0, 'disponibles': 0, 'filas': []}

    return render_template(
        'butacas.html',
        id_funcion=id_funcion,
        funcion=mapa.get('funcion', {}),
        filas=mapa.get('filas', []),
        capacidad=mapa.get('capacidad', 0),
        disponibles=mapa.get('disponibles', 0),
    )


@butacas_admin_bp.route('/', methods=['GET'])
def index():
    redireccion = verificar_administrador()
    if redireccion:
        return redireccion

    try:
        salas = listar_salas().get('salas', [])
    except ApiError as error:
        flash(error.mensaje, 'error')
        salas = []

    id_sala_str = request.args.get('id_sala', '').strip()
    id_sala = int(id_sala_str) if id_sala_str.isdigit() else (salas[0]['id_sala'] if salas else None)

    sala_actual = next((s for s in salas if s['id_sala'] == id_sala), None)
    datos_sala = None
    filas_agrupadas = []

    if sala_actual:
        try:
            datos_sala = listar_butacas_sala(id_sala)
            filas_agrupadas = _agrupar_por_fila(datos_sala.get('butacas', []))
        except ApiError as error:
            flash(error.mensaje, 'error')

    return render_template(
        'admin/butacas.html',
        salas=salas,
        sala_actual=sala_actual,
        datos_sala=datos_sala,
        filas_agrupadas=filas_agrupadas,
    )


@butacas_admin_bp.route('/salas/<int:id_sala>/grilla', methods=['POST'])
def guardar_grilla(id_sala: int):
    redireccion = verificar_administrador()
    if redireccion:
        return redireccion

    try:
        filas = int(request.form.get('filas', 0))
        columnas = int(request.form.get('columnas', 0))
        res = configurar_grilla_butacas(id_sala, filas, columnas)
        canceladas = res.get('compras_canceladas', 0)
        msg = f'Grilla configurada ({filas} filas × {columnas} columnas).'
        if canceladas:
            msg += f' Se cancelaron {canceladas} compra(s) afectada(s).'
        flash(msg, 'success')
    except ValueError:
        flash('Las filas y columnas deben ser números enteros.', 'error')
    except ApiError as error:
        flash(error.mensaje, 'error')

    return redirect(url_for('butacas_admin.index', id_sala=id_sala))


@butacas_admin_bp.route('/salas/<int:id_sala>/crear', methods=['POST'])
def crear(id_sala: int):
    redireccion = verificar_administrador()
    if redireccion:
        return redireccion

    fila = request.form.get('fila', '').strip()
    try:
        numero = int(request.form.get('numero', 0))
        crear_butaca_sala(id_sala, fila, numero)
        flash(f'Butaca {fila.upper()}-{numero} agregada o reactivada.', 'success')
    except ValueError:
        flash('El número de butaca debe ser un entero positivo.', 'error')
    except ApiError as error:
        flash(error.mensaje, 'error')

    return redirect(url_for('butacas_admin.index', id_sala=id_sala))


@butacas_admin_bp.route('/<int:id_butaca>/editar', methods=['POST'])
def editar(id_butaca: int):
    redireccion = verificar_administrador()
    if redireccion:
        return redireccion

    id_sala = request.form.get('id_sala', type=int)
    fila = request.form.get('fila', '').strip()
    activo = request.form.get('activo') == '1'

    try:
        numero = int(request.form.get('numero', 0))
        res = actualizar_butaca(id_butaca, fila, numero, activo)
        canceladas = res.get('compras_canceladas', 0)
        msg = f'Butaca actualizada a {fila.upper()}-{numero}.'
        if canceladas:
            msg += f' Se cancelaron {canceladas} compra(s) afectada(s).'
        flash(msg, 'success')
    except ValueError:
        flash('El número de butaca debe ser un entero positivo.', 'error')
    except ApiError as error:
        flash(error.mensaje, 'error')

    return redirect(url_for('butacas_admin.index', id_sala=id_sala))


@butacas_admin_bp.route('/<int:id_butaca>/baja/preview', methods=['GET'])
def preview_baja(id_butaca: int):
    redireccion = verificar_administrador()
    if redireccion:
        return jsonify({'errors': [{'message': 'No autorizado'}]}), 401

    try:
        return jsonify(preview_baja_butaca(id_butaca))
    except ApiError as error:
        return jsonify({'errors': [{'message': error.mensaje}]}), error.status_code or 400


@butacas_admin_bp.route('/<int:id_butaca>/baja', methods=['POST'])
def baja(id_butaca: int):
    redireccion = verificar_administrador()
    if redireccion:
        return redireccion

    id_sala = request.form.get('id_sala', type=int)
    try:
        res = dar_de_baja_butaca(id_butaca)
        canceladas = res.get('compras_canceladas', 0)
        msg = 'Butaca dada de baja correctamente.'
        if canceladas:
            msg += f' Se cancelaron {canceladas} compra(s) y se notificó a los clientes.'
        flash(msg, 'success')
    except ApiError as error:
        flash(error.mensaje, 'error')

    return redirect(url_for('butacas_admin.index', id_sala=id_sala))
