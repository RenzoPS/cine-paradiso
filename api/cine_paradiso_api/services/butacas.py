import string

from ..utils import ErrorAPI
from ..repositories import butacas as db_butacas
from ..repositories import compras as db_compras
from ..repositories import transaccion
from .compras import (
    CANCELADA_POR_ADMIN,
    ESTADO_PAGADA,
    _enviar_mail_cancelacion_admin,
    vencer_reservas_de_funcion,
)
from .funciones import buscar_funcion


def _generar_nombres_filas(cantidad_filas: int) -> list[str]:
    if cantidad_filas < 1 or cantidad_filas > 702:
        raise ErrorAPI(
            code='butacas.filas.invalid',
            message='Cantidad de filas inválida',
            description='La cantidad de filas debe estar entre 1 y 702',
            status=400,
        )
    letras = string.ascii_uppercase
    resultado = []
    for i in range(cantidad_filas):
        if i < 26:
            resultado.append(letras[i])
        else:
            primera = letras[(i // 26) - 1]
            segunda = letras[i % 26]
            resultado.append(f'{primera}{segunda}')
    return resultado


def _validar_fila_y_numero(fila_raw, numero_raw) -> tuple[str, int]:
    if not isinstance(fila_raw, str) or not fila_raw.strip():
        raise ErrorAPI(
            code='butaca.fila.invalid',
            message='Fila inválida',
            description='La fila es obligatoria',
            status=400,
        )
    fila = fila_raw.strip().upper()
    if len(fila) > 2 or not fila.isalpha():
        raise ErrorAPI(
            code='butaca.fila.invalid',
            message='Fila inválida',
            description='La fila debe tener 1 o 2 letras (ej: A, B, AA)',
            status=400,
        )
    try:
        numero = int(numero_raw)
    except (TypeError, ValueError):
        raise ErrorAPI(
            code='butaca.numero.invalid',
            message='Número de butaca inválido',
            description='El número de butaca debe ser un entero positivo',
            status=400,
        )
    if numero < 1 or numero > 999:
        raise ErrorAPI(
            code='butaca.numero.invalid',
            message='Número de butaca inválido',
            description='El número de butaca debe estar entre 1 y 999',
            status=400,
        )
    return fila, numero


def _cancelar_compras_afectadas(conexion, ids_butacas: list[int]) -> list[tuple]:
    compras = db_butacas.compras_cancelables_por_butacas(conexion, ids_butacas)
    para_mail = []
    for compra in compras:
        id_compra = compra['id_compra']
        para_mail.append((
            id_compra,
            db_compras.obtener_datos_para_mail(id_compra),
            db_compras.obtener_entradas_de_compra(id_compra),
            compra['estado'] == ESTADO_PAGADA,
        ))
        db_compras.marcar_compra_cancelada(conexion, id_compra, CANCELADA_POR_ADMIN)
        db_compras.eliminar_entradas_de_compra(conexion, id_compra)
    return para_mail


def _notificar_cancelaciones(para_mail: list[tuple]) -> int:
    enviados = 0
    for id_compra, datos_mail, entradas, tenia_qr in para_mail:
        if _enviar_mail_cancelacion_admin(id_compra, datos_mail, entradas, tenia_qr):
            enviados += 1
    return enviados


def obtener_mapa_butacas(id_funcion) -> dict:
    funcion = buscar_funcion(id_funcion)
    vencer_reservas_de_funcion(funcion['id_funcion'])
    butacas = db_butacas.listar_butacas_de_funcion(funcion['id_funcion'], funcion['id_sala'])

    filas = []
    for butaca in butacas:
        if not filas or filas[-1]['fila'] != butaca['fila']:
            filas.append({'fila': butaca['fila'], 'butacas': []})
        filas[-1]['butacas'].append({
            'id_butaca': butaca['id_butaca'],
            'numero': butaca['numero'],
            'ocupada': bool(butaca['ocupada']),
        })

    ocupadas = sum(1 for butaca in butacas if butaca['ocupada'])

    return {
        'funcion': funcion,
        'capacidad': len(butacas),
        'disponibles': len(butacas) - ocupadas,
        'filas': filas,
    }


def listar_butacas_sala(id_sala: int) -> dict:
    butacas = db_butacas.listar_butacas_de_sala(id_sala, incluir_inactivas=True)
    return {
        'id_sala': id_sala,
        'total_activas': sum(1 for b in butacas if b['activo']),
        'total_inactivas': sum(1 for b in butacas if not b['activo']),
        'butacas': [
            {
                'id_butaca': b['id_butaca'],
                'id_sala': b['id_sala'],
                'fila': b['fila'],
                'numero': b['numero'],
                'activo': bool(b['activo']),
            }
            for b in butacas
        ],
    }


def crear_butaca(id_sala: int, body: dict) -> dict:
    if not isinstance(body, dict):
        raise ErrorAPI(code='request.invalid', message='Cuerpo inválido', description='Se esperaba JSON', status=400)

    fila, numero = _validar_fila_y_numero(body.get('fila'), body.get('numero'))

    with transaccion() as conexion:
        sala = db_butacas.bloquear_sala(conexion, id_sala)
        if sala is None:
            raise ErrorAPI(code='sala.not.found', message='Sala no encontrada', description='No existe la sala indicada', status=404)

        existente = db_butacas.obtener_butaca_por_ubicacion(conexion, id_sala, fila, numero)
        if existente is not None:
            if existente['activo']:
                raise ErrorAPI(
                    code='butaca.duplicate',
                    message='Butaca duplicada',
                    description=f'Ya existe una butaca activa en fila {fila} número {numero}',
                    status=409,
                )
            db_butacas.cambiar_estado_butaca(conexion, existente['id_butaca'], True)
            id_butaca = existente['id_butaca']
        else:
            id_butaca = db_butacas.insertar_butaca(conexion, id_sala, fila, numero)

    return db_butacas.obtener_butaca_por_id(id_butaca)


def actualizar_butaca(id_butaca: int, body: dict) -> dict:
    if not isinstance(body, dict):
        raise ErrorAPI(code='request.invalid', message='Cuerpo inválido', description='Se esperaba JSON', status=400)

    fila, numero = _validar_fila_y_numero(body.get('fila'), body.get('numero'))
    activo = bool(body.get('activo', True))

    butaca_actual = db_butacas.obtener_butaca_por_id(id_butaca)
    if butaca_actual is None:
        raise ErrorAPI(code='butaca.not.found', message='Butaca no encontrada', description='No existe la butaca', status=404)

    for id_f in db_butacas.funciones_futuras_de_sala(butaca_actual['id_sala']):
        vencer_reservas_de_funcion(id_f)

    para_mail = []
    with transaccion() as conexion:
        butaca = db_butacas.bloquear_butaca(conexion, id_butaca)
        if butaca is None:
            raise ErrorAPI(code='butaca.not.found', message='Butaca no encontrada', description='No existe la butaca', status=404)

        colision = db_butacas.obtener_butaca_por_ubicacion(conexion, butaca['id_sala'], fila, numero)
        if colision is not None and colision['id_butaca'] != id_butaca:
            raise ErrorAPI(
                code='butaca.duplicate',
                message='Ubicación ocupada',
                description=f'Ya existe otra butaca en la fila {fila} número {numero} en esta sala',
                status=409,
            )

        if butaca['activo'] and not activo:
            para_mail = _cancelar_compras_afectadas(conexion, [id_butaca])

        db_butacas.actualizar_butaca_sql(conexion, id_butaca, fila, numero, activo)

    mails_enviados = _notificar_cancelaciones(para_mail)
    resultado = db_butacas.obtener_butaca_por_id(id_butaca)
    resultado['compras_canceladas'] = len(para_mail)
    resultado['mails_enviados'] = mails_enviados
    return resultado


def configurar_grilla_butacas(id_sala: int, body: dict) -> dict:
    if not isinstance(body, dict):
        raise ErrorAPI(code='request.invalid', message='Cuerpo inválido', description='Se esperaba JSON', status=400)

    try:
        cant_filas = int(body.get('filas'))
        cant_columnas = int(body.get('columnas'))
    except (TypeError, ValueError):
        raise ErrorAPI(
            code='butacas.grilla.invalid',
            message='Dimensiones inválidas',
            description='Filas y columnas deben ser números enteros',
            status=400,
        )

    if cant_columnas < 1 or cant_columnas > 100:
        raise ErrorAPI(
            code='butacas.columnas.invalid',
            message='Cantidad de columnas inválida',
            description='La cantidad de columnas debe estar entre 1 y 100',
            status=400,
        )

    etiquetas_filas = _generar_nombres_filas(cant_filas)
    ubicaciones_deseadas = {(fila, col) for fila in etiquetas_filas for col in range(1, cant_columnas + 1)}

    for id_f in db_butacas.funciones_futuras_de_sala(id_sala):
        vencer_reservas_de_funcion(id_f)

    para_mail = []
    creadas = 0
    reactivadas = 0
    desactivadas = 0

    with transaccion() as conexion:
        sala = db_butacas.bloquear_sala(conexion, id_sala)
        if sala is None:
            raise ErrorAPI(code='sala.not.found', message='Sala no encontrada', description='No existe la sala indicada', status=404)

        existentes = db_butacas.listar_butacas_de_sala(id_sala, incluir_inactivas=True, conexion=conexion)
        mapa_existentes = {(b['fila'], b['numero']): b for b in existentes}

        for fila, col in sorted(ubicaciones_deseadas):
            b = mapa_existentes.get((fila, col))
            if b is None:
                db_butacas.insertar_butaca(conexion, id_sala, fila, col)
                creadas += 1
            elif not b['activo']:
                db_butacas.cambiar_estado_butaca(conexion, b['id_butaca'], True)
                reactivadas += 1

        ids_a_bajar = [
            b['id_butaca']
            for b in existentes
            if b['activo'] and (b['fila'], b['numero']) not in ubicaciones_deseadas
        ]
        if ids_a_bajar:
            para_mail = _cancelar_compras_afectadas(conexion, ids_a_bajar)
            for id_b in ids_a_bajar:
                db_butacas.cambiar_estado_butaca(conexion, id_b, False)
                desactivadas += 1

    mails_enviados = _notificar_cancelaciones(para_mail)
    return {
        'id_sala': id_sala,
        'filas': cant_filas,
        'columnas': cant_columnas,
        'creadas': creadas,
        'reactivadas': reactivadas,
        'desactivadas': desactivadas,
        'compras_canceladas': len(para_mail),
        'mails_enviados': mails_enviados,
    }


def preview_baja_butaca(id_butaca: int) -> dict:
    butaca = db_butacas.obtener_butaca_por_id(id_butaca)
    if butaca is None:
        raise ErrorAPI(
            code='butaca.not.found',
            message='Butaca no encontrada',
            description='No existe la butaca',
            status=404,
        )

    for id_f in db_butacas.funciones_futuras_de_sala(butaca['id_sala']):
        vencer_reservas_de_funcion(id_f)

    with transaccion() as conexion:
        compras = db_butacas.compras_cancelables_por_butacas(conexion, [id_butaca])

    return {
        'id_butaca': id_butaca,
        'compras_a_cancelar': len(compras),
        'detalle': [{'id_compra': c['id_compra'], 'estado': c['estado']} for c in compras],
    }


def dar_de_baja_butaca(id_butaca: int) -> dict:
    butaca = db_butacas.obtener_butaca_por_id(id_butaca)
    if butaca is None:
        raise ErrorAPI(
            code='butaca.not.found',
            message='Butaca no encontrada',
            description='No existe la butaca',
            status=404,
        )
    if not butaca['activo']:
        raise ErrorAPI(
            code='butaca.ya.inactiva',
            message='Butaca ya dada de baja',
            description='La butaca ya está inactiva',
            status=409,
        )

    for id_f in db_butacas.funciones_futuras_de_sala(butaca['id_sala']):
        vencer_reservas_de_funcion(id_f)

    with transaccion() as conexion:
        butaca_bloq = db_butacas.bloquear_butaca(conexion, id_butaca)
        if butaca_bloq is None or not butaca_bloq['activo']:
            raise ErrorAPI(
                code='butaca.ya.inactiva',
                message='Butaca ya dada de baja',
                description='La butaca ya está inactiva',
                status=409,
            )

        para_mail = _cancelar_compras_afectadas(conexion, [id_butaca])
        db_butacas.cambiar_estado_butaca(conexion, id_butaca, False)

    mails_enviados = _notificar_cancelaciones(para_mail)
    return {
        'id_butaca': id_butaca,
        'activo': False,
        'compras_canceladas': len(para_mail),
        'mails_enviados': mails_enviados,
    }
