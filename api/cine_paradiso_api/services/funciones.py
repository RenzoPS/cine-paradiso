from datetime import timedelta

from ..constants import BASE_URL, MINUTOS_APERTURA_SALA, MINUTOS_LIMPIEZA_SALA
from ..paginacion import paginar
from ..repositories import transaccion
from ..repositories import funciones as db_funciones
from ..repositories import compras as db_compras
from ..repositories import salas as db_salas
from ..utils import ErrorAPI, formatear_fecha_hora
from ..validators.funciones import (
    validar_cuerpo_funcion,
    validar_id_funcion,
    validar_parametros_listado_funciones,
)


def _formatear_funcion(funcion: dict) -> dict:
    funcion['fecha_hora'] = formatear_fecha_hora(funcion['fecha_hora'])
    funcion['precio'] = str(funcion['precio'])
    return funcion


def listar_funciones(args) -> dict:
    limit, offset, filtros = validar_parametros_listado_funciones(args)
    funciones, total = db_funciones.listar_funciones(limit, offset, filtros)
    funciones = [_formatear_funcion(funcion) for funcion in funciones]

    return paginar(
        items=funciones,
        total=total,
        limit=limit,
        offset=offset,
        recurso='funciones',
        path=f'{BASE_URL}/funciones',
        filtros=filtros,
    )


def buscar_funcion(id_funcion) -> dict:
    id_validado = validar_id_funcion(id_funcion)
    funcion = db_funciones.obtener_funcion_por_id(id_validado)

    if funcion is None:
        raise _error_funcion_no_encontrada(id_validado)

    return _formatear_funcion(funcion)



def _validar_sala(conexion, id_sala: int) -> None:
    if db_salas.bloquear_sala(conexion, id_sala) is None:
        raise ErrorAPI(
            code='sala.not.found',
            message='Sala no encontrada',
            description='No existe la sala indicada para la funcion',
            status=404,
        )


def _validar_programacion(
    conexion,
    datos: dict,
    id_funcion: int | None = None,
) -> None:
    pelicula = db_funciones.obtener_pelicula_para_funcion(conexion, datos['id_pelicula'])
    if pelicula is None:
        raise ErrorAPI(
            code='pelicula.not.found',
            message='Pelicula no encontrada',
            description='No existe la pelicula indicada para la funcion',
            status=404,
        )
    if pelicula['duracion_min'] is None or pelicula['duracion_min'] <= 0:
        raise ErrorAPI(
            code='pelicula.runtime.invalid',
            message='Duracion de pelicula invalida',
            description='La pelicula debe tener una duracion positiva para programar una funcion',
            status=409,
        )
    if pelicula['disponible_desde'] is None or pelicula['disponible_hasta'] is None:
        raise ErrorAPI(
            code='pelicula.availability.missing',
            message='Disponibilidad de pelicula incompleta',
            description='La pelicula debe tener un periodo de disponibilidad configurado',
            status=409,
        )
    if not pelicula['disponible_desde'] <= datos['fecha_hora'] <= pelicula['disponible_hasta']:
        raise ErrorAPI(
            code='funcion.outside.availability',
            message='Funcion fuera del periodo disponible',
            description='La fecha de la funcion debe estar dentro del periodo de disponibilidad de la pelicula',
            status=409,
        )

    ahora = db_funciones.obtener_hora_actual(conexion)
    if datos['fecha_hora'] <= ahora:
        raise ErrorAPI(
            code='funcion.in.past',
            message='Fecha de funcion pasada',
            description='No se pueden programar funciones en el pasado',
            status=409,
        )

    # Entre funciones de una misma sala tiene que quedar el margen de limpieza y apertura.
    margen_minutos = MINUTOS_LIMPIEZA_SALA + MINUTOS_APERTURA_SALA
    margen = timedelta(minutes=margen_minutos)
    fin_funcion = datos['fecha_hora'] + timedelta(minutes=pelicula['duracion_min'])
    superpuesta = db_funciones.obtener_funcion_superpuesta(
        conexion,
        datos['id_sala'],
        datos['fecha_hora'] - margen,
        fin_funcion + margen,
        id_funcion,
    )
    if superpuesta is not None:
        raise ErrorAPI(
            code='funcion.schedule.conflict',
            message='Conflicto de horario',
            description=f'La sala ya tiene otra funcion en ese horario o a menos de {margen_minutos} minutos',
            status=409,
        )


def crear_funcion(body) -> dict:
    datos = validar_cuerpo_funcion(body)
    with transaccion() as conexion:
        _validar_sala(conexion, datos['id_sala'])
        _validar_programacion(conexion, datos)
        id_funcion = db_funciones.insertar_funcion(conexion, datos)

    funcion = db_funciones.obtener_funcion_por_id(id_funcion)
    if funcion is None:
        raise RuntimeError(f'La funcion creada con id {id_funcion} no pudo recuperarse')

    return _formatear_funcion(funcion)


def actualizar_funcion(id_funcion, body) -> dict:
    id_validado = validar_id_funcion(id_funcion)
    datos = validar_cuerpo_funcion(body)
    with transaccion() as conexion:
        id_sala_actual = db_funciones.obtener_sala_de_funcion(conexion, id_validado)
        if id_sala_actual is None:
            raise _error_funcion_no_encontrada(id_validado)

        # Verificar que la función no esté cancelada
        funcion_actual = db_funciones.obtener_funcion_por_id_en_transaccion(
            conexion,
            id_validado,
        )
        if funcion_actual and funcion_actual.get('cancelada'):
            raise ErrorAPI(
                code='funcion.cancelada',
                message='Función cancelada',
                description='No se puede editar una función que fue cancelada',
                status=409,
            )

        compra = db_funciones.obtener_compra_de_funcion(conexion, id_validado)
        if compra is not None:
            raise ErrorAPI(
                code='funcion.has.sales',
                message='La función tiene compras activas',
                description='No se puede editar una función con compras pendientes o pagadas',
                status=409,
            )

        for id_sala in sorted({id_sala_actual, datos['id_sala']}):
            _validar_sala(conexion, id_sala)
        _validar_programacion(conexion, datos, id_validado)
        db_funciones.actualizar_funcion_sql(conexion, id_validado, datos)

    funcion = db_funciones.obtener_funcion_por_id(id_validado)
    if funcion is None:
        raise _error_funcion_no_encontrada(id_validado)

    return _formatear_funcion(funcion)


def _error_funcion_no_encontrada(id_funcion: int) -> ErrorAPI:
    return ErrorAPI(
        code='funcion.not.found',
        message='Funcion no encontrada',
        description=f'No existe una funcion con id {id_funcion}',
        status=404,
    )


def _validar_funcion_cancelable(conexion, id_funcion: int) -> None:
    """
    Bloquea la funcion y verifica que exista, que no este cancelada y que no haya empezado.
    """
    db_compras.bloquear_funcion(conexion, id_funcion)
    funcion = db_funciones.obtener_funcion_por_id_en_transaccion(conexion, id_funcion)

    if funcion is None:
        raise _error_funcion_no_encontrada(id_funcion)

    if funcion['cancelada']:
        raise ErrorAPI(
            code='funcion.ya.cancelada',
            message='Función ya cancelada',
            description='La función ya fue cancelada anteriormente',
            status=409,
        )

    if funcion['fecha_hora'] <= db_funciones.obtener_hora_actual(conexion):
        raise ErrorAPI(
            code='funcion.ya.comenzo',
            message='Función ya comenzó',
            description='No se puede cancelar una función que ya empezó',
            status=409,
        )


def _cancelar_funcion_en_transaccion(conexion, id_funcion: int) -> dict:
    """
    Cancela una funcion y todas sus compras pagadas o pendientes dentro de una transaccion ya abierta.
    No envia mails: devuelve los datos para mandarlos despues de confirmar la transaccion.
    """
    # Import interno: services/compras importa este modulo.
    from .compras import _vencer_reservas_de_funcion_en_transaccion, cancelar_compras_como_admin

    _vencer_reservas_de_funcion_en_transaccion(conexion, id_funcion)
    _validar_funcion_cancelable(conexion, id_funcion)
    compras = db_funciones.compras_cancelables(conexion, id_funcion)
    db_funciones.marcar_funcion_cancelada(conexion, id_funcion)

    return {
        'compras_canceladas': len(compras),
        'para_mail': cancelar_compras_como_admin(conexion, compras),
    }


def cancelar_funciones_en_cascada(conexion, funciones: list[int]) -> tuple[list[tuple], int]:
    """
    Cancela varias funciones (por la baja de su sala o de su local) dentro de una transaccion ya abierta.
    Devuelve los datos para los mails y la cantidad de compras canceladas.
    """
    para_mail = []
    compras_canceladas = 0

    for id_funcion in funciones:
        resultado = _cancelar_funcion_en_transaccion(conexion, id_funcion)
        para_mail.extend(resultado['para_mail'])
        compras_canceladas += resultado['compras_canceladas']

    return para_mail, compras_canceladas


def contar_compras_de_funciones(conexion, funciones: list[int]) -> int:
    """
    Cuenta las compras pagadas o pendientes que se cancelarian con estas funciones (para las vistas previas).
    """
    return sum(db_funciones.contar_compras_cancelables(conexion, id_funcion) for id_funcion in funciones)


def cancelar_funcion(id_funcion) -> dict:
    """
    El administrador cancela una funcion completa: la marca como cancelada, cancela todas sus compras
    pagadas y pendientes, libera las butacas y avisa por mail a cada cliente. Todo en una sola transaccion.
    """
    # Import interno: services/compras importa este modulo.
    from .compras import notificar_cancelaciones

    id_validado = validar_id_funcion(id_funcion)

    with transaccion() as conexion:
        resultado = _cancelar_funcion_en_transaccion(conexion, id_validado)

    return {
        'id_funcion': id_validado,
        'cancelada': True,
        'compras_canceladas': resultado['compras_canceladas'],
        'mails_enviados': notificar_cancelaciones(resultado['para_mail']),
    }


def preview_cancelar_funcion(id_funcion) -> dict:
    """
    Vista previa: cuenta cuantas compras se cancelarian, sin cancelar nada.
    """
    # Import interno: services/compras importa este modulo.
    from .compras import _vencer_reservas_de_funcion_en_transaccion

    id_validado = validar_id_funcion(id_funcion)

    with transaccion() as conexion:
        _vencer_reservas_de_funcion_en_transaccion(conexion, id_validado)
        _validar_funcion_cancelable(conexion, id_validado)
        compras = db_funciones.compras_cancelables(conexion, id_validado)

    return {
        'id_funcion': id_validado,
        'compras_a_cancelar': len(compras),
        'detalle': [
            {'id_compra': c['id_compra'], 'estado': c['estado']}
            for c in compras
        ],
    }
