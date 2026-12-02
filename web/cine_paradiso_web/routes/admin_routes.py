from datetime import datetime

from flask import Blueprint, flash, redirect, render_template, request, url_for

from cine_paradiso_web.constants import TOKEN_COOKIE_NOMBRE
from cine_paradiso_web.seguridad import verificar_administrador
from cine_paradiso_web.services.api_service import ApiError
from cine_paradiso_web.services.compras import (
    cancelar_compra_admin,
    listar_compras_validacion_admin,
    obtener_qr_base64,
    validar_ingreso_por_id_compra,
    validar_ingreso_qr,
)
from cine_paradiso_web.services.dashboard_service import obtener_dashboard
from cine_paradiso_web.services.locales_service import (
    activar_local,
    crear_local,
    desactivar_local,
    editar_local,
    listar_locales,
    previsualizar_desactivacion_local,
)
from cine_paradiso_web.services.peliculas_service import (
    actualizar_pelicula as guardar_pelicula,
    buscar_peliculas_tmdb as consultar_tmdb,
    eliminar_pelicula as dar_de_baja_pelicula,
    importar_pelicula as importar_desde_tmdb,
    listar_todas_peliculas,
    obtener_pelicula,
)
from cine_paradiso_web.services.funciones_service import (
    actualizar_funcion as guardar_funcion,
    cancelar_funcion as cancelar_funcion_admin,
    crear_funcion as programar_funcion,
    listar_todas_funciones,
    obtener_funcion,
    preview_cancelar_funcion as preview_cancelar_funcion_service,
)
from cine_paradiso_web.services.salas_service import (
    activar_sala,
    crear_sala,
    desactivar_sala,
    editar_sala,
    listar_salas,
    previsualizar_desactivacion_sala,
)
admin_bp = Blueprint('admin', __name__, url_prefix='/admin')
CAMPOS_EDITABLES_PELICULA = (
    'sinopsis',
    'poster_url',
    'clasificacion',
    'disponible_desde',
    'disponible_hasta',
)


def _parsear_fecha_local(valor: str, campo: str) -> str:
    try:
        fecha_hora = datetime.fromisoformat(valor)
    except ValueError as error:
        raise ValueError(f"El campo '{campo}' no contiene una fecha válida.") from error

    if fecha_hora.tzinfo is not None:
        raise ValueError(f"El campo '{campo}' debe usar la hora local del cine.")

    return fecha_hora.strftime('%Y-%m-%dT%H:%M:%S-03:00')


def _datos_edicion_desde_formulario() -> dict:
    datos = {}
    for campo in CAMPOS_EDITABLES_PELICULA:
        valor = request.form.get(campo, '').strip()
        if campo in ('disponible_desde', 'disponible_hasta'):
            if valor:
                valor = _parsear_fecha_local(valor, campo)
            else:
                valor = None
        else:
            valor = valor or None
        datos[campo] = valor
    return datos


def _datos_funcion_desde_formulario() -> dict:
    valor_fecha = request.form.get('fecha_hora', '').strip()
    fecha_hora = _parsear_fecha_local(valor_fecha, 'fecha_hora')

    return {
        'id_pelicula': request.form.get('id_pelicula', '').strip(),
        'id_sala': request.form.get('id_sala', '').strip(),
        'fecha_hora': fecha_hora,
        'precio': request.form.get('precio', '').strip(),
    }


def _leer_id_local(valor: str | None) -> int | None:
    if not valor:
        return None

    try:
        id_local = int(valor)
    except ValueError as error:
        raise ValueError('El local seleccionado no es válido.') from error

    if id_local < 1:
        raise ValueError('El local seleccionado no es válido.')

    return id_local


def _opciones_funcion() -> tuple[list[dict], list[dict], list[dict]]:
    peliculas = [
        pelicula
        for pelicula in listar_todas_peliculas()['peliculas']
        if pelicula['activa']
        and pelicula['duracion_min']
        and pelicula['disponible_desde']
        and pelicula['disponible_hasta']
    ]
    salas_disponibles = listar_salas()['salas']
    locales = []
    locales_vistos = set()
    for sala in salas_disponibles:
        if sala['id_local'] not in locales_vistos:
            locales.append({
                'id_local': sala['id_local'],
                'local': sala['local'],
                'direccion': sala['direccion'],
            })
            locales_vistos.add(sala['id_local'])

    return peliculas, locales, salas_disponibles


@admin_bp.route('/', methods=['GET'])
def index():
    redireccion = verificar_administrador()
    if redireccion:
        return redireccion

    return render_template('admin/index.html')


@admin_bp.route('/dashboard', methods=['GET'])
def dashboard():
    redireccion = verificar_administrador()
    if redireccion:
        return redireccion

    try:
        dashboard = obtener_dashboard()
    except ApiError as error:
        flash(error.mensaje, 'error')
        dashboard = None

    return render_template('admin/dashboard.html', dashboard=dashboard)


@admin_bp.route('/peliculas', methods=['GET'])
def peliculas():
    redireccion = verificar_administrador()
    if redireccion:
        return redireccion

    try:
        respuesta = listar_todas_peliculas()
    except ApiError as error:
        flash(error.mensaje, 'error')
        peliculas = []
    else:
        peliculas = respuesta['peliculas']

    return render_template('admin/peliculas.html', peliculas=peliculas)


@admin_bp.route('/peliculas/tmdb', methods=['GET'])
def buscar_peliculas_tmdb():
    redireccion = verificar_administrador()
    if redireccion:
        return redireccion

    consulta = request.args.get('q', '').strip()
    resultados = []

    if consulta:
        try:
            respuesta = consultar_tmdb(consulta)
        except ApiError as error:
            flash(error.mensaje, 'error')
        else:
            resultados = respuesta['resultados']

    return render_template(
        'admin/buscar_peliculas.html',
        consulta=consulta,
        resultados=resultados,
    )


@admin_bp.route('/peliculas/importar', methods=['POST'])
def importar_pelicula():
    redireccion = verificar_administrador()
    if redireccion:
        return redireccion

    consulta = request.form.get('q', '').strip()
    id_tmdb = request.form.get('tmdb_id', '').strip()

    try:
        tmdb_id = int(id_tmdb)
    except ValueError:
        flash('El identificador de TMDB debe ser un número entero.', 'error')
        return redirect(url_for('admin.buscar_peliculas_tmdb', q=consulta))

    if tmdb_id < 1:
        flash('El identificador de TMDB debe ser positivo.', 'error')
        return redirect(url_for('admin.buscar_peliculas_tmdb', q=consulta))

    try:
        pelicula = importar_desde_tmdb(tmdb_id)
    except ApiError as error:
        flash(error.mensaje, 'error')
        return redirect(url_for('admin.buscar_peliculas_tmdb', q=consulta))

    flash(f"Se importó '{pelicula['titulo']}' al catálogo.", 'success')
    return redirect(url_for('admin.peliculas'))


@admin_bp.route('/peliculas/<int:id_pelicula>/editar', methods=['GET', 'POST'])
def editar_pelicula(id_pelicula):
    redireccion = verificar_administrador()
    if redireccion:
        return redireccion

    if request.method == 'POST':
        try:
            datos = _datos_edicion_desde_formulario()
        except ValueError as error:
            flash(str(error), 'error')
            return redirect(url_for('admin.editar_pelicula', id_pelicula=id_pelicula))

        try:
            guardar_pelicula(id_pelicula, datos)
        except ApiError as error:
            flash(error.mensaje, 'error')
            return redirect(url_for('admin.editar_pelicula', id_pelicula=id_pelicula))

        flash('Los datos de la película se actualizaron correctamente.', 'success')
        return redirect(url_for('admin.peliculas'))

    try:
        pelicula = obtener_pelicula(id_pelicula)
    except ApiError as error:
        flash(error.mensaje, 'error')
        return redirect(url_for('admin.peliculas'))

    return render_template(
        'admin/editar_pelicula.html',
        id_pelicula=id_pelicula,
        pelicula=pelicula,
    )


@admin_bp.route('/peliculas/<int:id_pelicula>/baja', methods=['POST'])
def dar_de_baja(id_pelicula):
    redireccion = verificar_administrador()
    if redireccion:
        return redireccion

    try:
        dar_de_baja_pelicula(id_pelicula)
    except ApiError as error:
        flash(error.mensaje, 'error')
    else:
        flash('La película se dio de baja correctamente.', 'success')

    return redirect(url_for('admin.peliculas'))


@admin_bp.route('/funciones', methods=['GET'])
def funciones():
    redireccion = verificar_administrador()
    if redireccion:
        return redireccion

    try:
        respuesta = listar_todas_funciones(incluir_canceladas=True)
    except ApiError as error:
        flash(error.mensaje, 'error')
        funciones_disponibles = []
    else:
        funciones_disponibles = respuesta['funciones']

    return render_template(
        'admin/funciones.html',
        funciones=funciones_disponibles,
    )


@admin_bp.route('/funciones/nueva', methods=['GET', 'POST'])
def nueva_funcion():
    redireccion = verificar_administrador()
    if redireccion:
        return redireccion

    if request.method == 'POST':
        try:
            datos = _datos_funcion_desde_formulario()
        except ValueError as error:
            flash(str(error), 'error')
            return redirect(url_for(
                'admin.nueva_funcion',
                id_local=request.form.get('id_local', ''),
            ))

        try:
            programar_funcion(datos)
        except ApiError as error:
            flash(error.mensaje, 'error')
            return redirect(url_for(
                'admin.nueva_funcion',
                id_local=request.form.get('id_local', ''),
            ))

        flash('La función se programó correctamente.', 'success')
        return redirect(url_for('admin.funciones'))

    try:
        id_local = _leer_id_local(request.args.get('id_local'))
        peliculas, locales, salas = _opciones_funcion()
    except ValueError as error:
        flash(str(error), 'error')
        return redirect(url_for('admin.nueva_funcion'))
    except ApiError as error:
        flash(error.mensaje, 'error')
        return redirect(url_for('admin.funciones'))

    return render_template(
        'admin/editar_funcion.html',
        funcion=None,
        peliculas=peliculas,
        locales=locales,
        salas=salas,
        id_local=id_local,
    )


@admin_bp.route('/funciones/<int:id_funcion>/editar', methods=['GET', 'POST'])
def editar_funcion(id_funcion):
    redireccion = verificar_administrador()
    if redireccion:
        return redireccion

    if request.method == 'POST':
        try:
            datos = _datos_funcion_desde_formulario()
        except ValueError as error:
            flash(str(error), 'error')
            return redirect(url_for(
                'admin.editar_funcion',
                id_funcion=id_funcion,
                id_local=request.form.get('id_local', ''),
            ))

        try:
            guardar_funcion(id_funcion, datos)
        except ApiError as error:
            flash(error.mensaje, 'error')
            return redirect(url_for(
                'admin.editar_funcion',
                id_funcion=id_funcion,
                id_local=request.form.get('id_local', ''),
            ))

        flash('La función se actualizó correctamente.', 'success')
        return redirect(url_for('admin.funciones'))

    try:
        funcion = obtener_funcion(id_funcion)
        id_local = _leer_id_local(request.args.get('id_local')) or funcion['id_local']
        peliculas, locales, salas = _opciones_funcion()
    except ValueError as error:
        flash(str(error), 'error')
        return redirect(url_for('admin.editar_funcion', id_funcion=id_funcion))
    except ApiError as error:
        flash(error.mensaje, 'error')
        return redirect(url_for('admin.funciones'))

    return render_template(
        'admin/editar_funcion.html',
        funcion=funcion,
        peliculas=peliculas,
        locales=locales,
        salas=salas,
        id_local=id_local,
    )


@admin_bp.route('/validar', methods=['GET', 'POST'])
def ingresar_qr():
    redireccion = verificar_administrador()
    if redireccion:
        return redireccion

    resultado_valido = None
    motivo_rechazo = None

    if request.method == 'POST':
        valor_compra = request.form.get('id_compra', '').strip()
        try:
            id_compra = int(valor_compra)
            if id_compra < 1:
                raise ValueError
        except ValueError:
            motivo_rechazo = 'La compra seleccionada no es válida.'
        else:
            try:
                resultado_valido = validar_ingreso_por_id_compra(id_compra)
            except ApiError as error:
                motivo_rechazo = error.mensaje

    try:
        compras = listar_compras_validacion_admin()['compras']
    except ApiError as error:
        flash(error.mensaje, 'error')
        compras = []

    token = request.cookies.get(TOKEN_COOKIE_NOMBRE)
    for compra in compras:
        if compra.get('estado') in ('pagada', 'usada') and token:
            compra['qr_imagen'] = obtener_qr_base64(compra['id_compra'], token)
        else:
            compra['qr_imagen'] = None

    return render_template(
        'admin/validar_qr.html',
        qr_token=None,
        compras=compras,
        resultado_valido=resultado_valido,
        motivo_rechazo=motivo_rechazo,
    )

@admin_bp.route('/compras/<int:id_compra>/cancelar', methods=['POST'])
def cancelar_compra(id_compra):
    redireccion = verificar_administrador()
    if redireccion:
        return redireccion

    try:
        resultado = cancelar_compra_admin(id_compra)
    except ApiError as error:
        flash(error.mensaje, 'error')
    else:
        flash(f'La compra #{id_compra} se canceló y sus butacas quedaron libres.', 'success')
        if not resultado.get('mail_enviado'):
            flash('No se pudo enviar el mail de aviso al cliente.',  'warning')

    return redirect(url_for('admin.ingresar_qr'))


@admin_bp.route('/validar/<qr_token>', methods=['GET', 'POST'])
def validar_qr(qr_token):
    redireccion = verificar_administrador()
    if redireccion:
        return redireccion

    resultado_valido = None
    motivo_rechazo = None

    if request.method == 'POST':
        try:
            resultado_valido = validar_ingreso_qr(qr_token)
        except ApiError as error:
            motivo_rechazo = error.mensaje

    return render_template(
        'admin/validar_qr.html',
        qr_token=qr_token,
        compras=[],
        resultado_valido=resultado_valido,
        motivo_rechazo=motivo_rechazo,
    )


@admin_bp.route('/funciones/<int:id_funcion>/cancelar', methods=['POST'])
def cancelar_funcion(id_funcion):
    redireccion = verificar_administrador()
    if redireccion:
        return redireccion

    try:
        resultado = cancelar_funcion_admin(id_funcion)
    except ApiError as error:
        flash(error.mensaje, 'error')
    else:
        flash(f'La función #{id_funcion} se canceló. {resultado["compras_canceladas"]} compras canceladas, {resultado["mails_enviados"]} mails enviados.', 'success')
        if resultado['mails_enviados'] < resultado['compras_canceladas']:
            flash('Algunos mails de aviso no pudieron enviarse.', 'warning')

    return redirect(url_for('admin.funciones'))


@admin_bp.route('/funciones/<int:id_funcion>/cancelar/confirmar', methods=['GET'])
def confirmar_cancelacion_funcion(id_funcion):
    redireccion = verificar_administrador()
    if redireccion:
        return redireccion

    try:
        resultado = preview_cancelar_funcion_service(id_funcion)
    except ApiError as error:
        flash(error.mensaje, 'error')
        return redirect(url_for('admin.funciones'))

    return render_template(
        'admin/confirmar_cancelacion_funcion.html',
        id_funcion=id_funcion,
        compras_a_cancelar=resultado['compras_a_cancelar'],
    )


@admin_bp.route('/locales-salas', methods=['GET'])
def locales_salas():
    redireccion = verificar_administrador()
    if redireccion:
        return redireccion

    try:
        locales = listar_locales()['locales']
        salas = listar_salas()['salas']
    except ApiError as error:
        flash(error.mensaje, 'error')
        locales = []
        salas = []

    return render_template(
        'admin/locales_salas.html',
        locales=locales,
        salas=salas,
    )


@admin_bp.route('/locales/<int:id_local>/desactivar/confirmar', methods=['GET'])
def confirmar_desactivacion_local(id_local):
    redireccion = verificar_administrador()
    if redireccion:
        return redireccion

    try:
        resultado = previsualizar_desactivacion_local(id_local)
    except ApiError as error:
        flash(error.mensaje, 'error')
        return redirect(url_for('admin.locales_salas'))

    return render_template(
        'admin/confirmar_desactivacion.html',
        tipo_recurso='local',
        id_recurso=id_local,
        funciones_a_cancelar=resultado['funciones_a_cancelar'],
        compras_a_cancelar=resultado['compras_a_cancelar'],
        accion_confirmar=url_for(
            'admin.desactivar_local_admin',
            id_local=id_local,
        ),
    )


@admin_bp.route('/salas/<int:id_sala>/desactivar/confirmar', methods=['GET'])
def confirmar_desactivacion_sala(id_sala):
    redireccion = verificar_administrador()
    if redireccion:
        return redireccion

    try:
        resultado = previsualizar_desactivacion_sala(id_sala)
    except ApiError as error:
        flash(error.mensaje, 'error')
        return redirect(url_for('admin.locales_salas'))

    return render_template(
        'admin/confirmar_desactivacion.html',
        tipo_recurso='sala',
        id_recurso=id_sala,
        funciones_a_cancelar=resultado['funciones_a_cancelar'],
        compras_a_cancelar=resultado['compras_a_cancelar'],
        accion_confirmar=url_for(
            'admin.desactivar_sala_admin',
            id_sala=id_sala,
        ),
    )


@admin_bp.route('/salas/<int:id_sala>/desactivar', methods=['POST'])
def desactivar_sala_admin(id_sala):
    redireccion = verificar_administrador()
    if redireccion:
        return redireccion

    try:
        desactivar_sala(id_sala)
    except ApiError as error:
        flash(error.mensaje, 'error')
    else:
        flash('La sala se desactivó correctamente.', 'success')

    return redirect(url_for('admin.locales_salas'))


@admin_bp.route('/locales/<int:id_local>/desactivar', methods=['POST'])
def desactivar_local_admin(id_local):
    redireccion = verificar_administrador()
    if redireccion:
        return redireccion

    try:
        desactivar_local(id_local)
    except ApiError as error:
        flash(error.mensaje, 'error')
    else:
        flash('El local se desactivó correctamente.', 'success')

    return redirect(url_for('admin.locales_salas'))



@admin_bp.route('/locales/nuevo', methods=['POST'])
def crear_local_admin():
    redireccion = verificar_administrador()
    if redireccion:
        return redireccion

    nombre = request.form.get('nombre', '').strip()
    direccion = request.form.get('direccion', '').strip()
    salas = request.form.getlist('salas')

    try:
        crear_local(nombre, direccion, salas)
    except ApiError as error:
        flash(error.mensaje, 'error')
    else:
        flash('El local y sus salas iniciales se crearon correctamente.', 'success')

    return redirect(url_for('admin.locales_salas'))


@admin_bp.route('/locales/<int:id_local>/editar', methods=['POST'])
def editar_local_admin(id_local):
    redireccion = verificar_administrador()
    if redireccion:
        return redireccion

    nombre = request.form.get('nombre', '').strip()
    direccion = request.form.get('direccion', '').strip()

    try:
        editar_local(id_local, nombre, direccion)
    except ApiError as error:
        flash(error.mensaje, 'error')
    else:
        flash('El local se actualizó correctamente.', 'success')

    return redirect(url_for('admin.locales_salas'))


@admin_bp.route('/locales/<int:id_local>/salas/nueva', methods=['POST'])
def crear_sala_admin(id_local):
    redireccion = verificar_administrador()
    if redireccion:
        return redireccion

    nombre = request.form.get('nombre', '').strip()

    try:
        crear_sala(id_local, nombre)
    except ApiError as error:
        flash(error.mensaje, 'error')
    else:
        flash('La sala se agregó correctamente.', 'success')

    return redirect(url_for('admin.locales_salas'))


@admin_bp.route('/salas/<int:id_sala>/editar', methods=['POST'])
def editar_sala_admin(id_sala):
    redireccion = verificar_administrador()
    if redireccion:
        return redireccion

    nombre = request.form.get('nombre', '').strip()

    try:
        editar_sala(id_sala, nombre)
    except ApiError as error:
        flash(error.mensaje, 'error')
    else:
        flash('La sala se actualizó correctamente.', 'success')

    return redirect(url_for('admin.locales_salas'))


@admin_bp.route('/locales/<int:id_local>/activar', methods=['POST'])
def activar_local_admin(id_local):
    redireccion = verificar_administrador()
    if redireccion:
        return redireccion

    try:
        activar_local(id_local)
    except ApiError as error:
        flash(error.mensaje, 'error')
    else:
        flash('El local se activó correctamente.', 'success')

    return redirect(url_for('admin.locales_salas'))


@admin_bp.route('/salas/<int:id_sala>/activar', methods=['POST'])
def activar_sala_admin(id_sala):
    redireccion = verificar_administrador()
    if redireccion:
        return redireccion

    try:
        activar_sala(id_sala)
    except ApiError as error:
        flash(error.mensaje, 'error')
    else:
        flash('La sala se activó correctamente.', 'success')

    return redirect(url_for('admin.locales_salas'))
