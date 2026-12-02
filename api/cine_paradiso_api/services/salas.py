
from cine_paradiso_api.repositories import transaccion
from cine_paradiso_api.repositories import locales as db_locales
from cine_paradiso_api.repositories import salas as db_salas
from cine_paradiso_api.services.compras import notificar_cancelaciones
from cine_paradiso_api.services.funciones import (
    cancelar_funciones_en_cascada,
    contar_compras_de_funciones,
)
from cine_paradiso_api.services.locales import error_local_no_encontrado
from cine_paradiso_api.utils import ErrorAPI
from cine_paradiso_api.validators.locales import validar_id_local
from cine_paradiso_api.validators.salas import (
    validar_id_sala,
    validar_nombre_sala,
)


def _error_sala_no_encontrada(id_sala: int) -> ErrorAPI:
    return ErrorAPI(
        code='sala.not.found',
        message='Sala no encontrada',
        description=f'No existe una sala con id {id_sala}',
        status=404,
    )


def _validar_sala_activa(sala: dict | None, id_sala: int) -> None:
    """
    Para dar de baja una sala: tiene que existir y estar activa.
    """
    if sala is None:
        raise _error_sala_no_encontrada(id_sala)

    if not sala['activo']:
        raise ErrorAPI(
            code='sala.already.inactive',
            message='Sala ya desactivada',
            description='La sala indicada ya se encuentra desactivada',
            status=409,
        )


def listar_salas() -> dict:
    return {'salas': db_salas.listar_salas()}


def crear_sala(id_local, nombre) -> dict:
    id_local_validado = validar_id_local(id_local)
    nombre_validado = validar_nombre_sala(nombre)

    with transaccion() as conexion:
        local = db_locales.bloquear_local(
            conexion,
            id_local_validado,
        )

        if local is None:
            raise error_local_no_encontrado(id_local_validado)

        if not local['activo']:
            raise ErrorAPI(
                code='local.inactive',
                message='El local está desactivado',
                description='No se pueden agregar salas a un local desactivado',
                status=409,
            )

        id_sala = db_salas.crear_sala(
            conexion,
            id_local_validado,
            nombre_validado,
        )

    return {
        'id_sala': id_sala,
        'id_local': id_local_validado,
        'nombre': nombre_validado,
    }


def activar_sala(id_sala) -> dict:
    id_validado = validar_id_sala(id_sala)

    with transaccion() as conexion:
        sala = db_salas.bloquear_sala(conexion, id_validado)

        if sala is None:
            raise _error_sala_no_encontrada(id_validado)

        if sala['activo']:
            raise ErrorAPI(
                code='sala.already.active',
                message='Sala ya activada',
                description='La sala indicada ya se encuentra activa',
                status=409,
            )

        local = db_locales.bloquear_local(
            conexion,
            sala['fk_id_local'],
        )

        if local is None or not local['activo']:
            raise ErrorAPI(
                code='local.inactive',
                message='El local está desactivado',
                description='No se puede activar una sala perteneciente a un local desactivado',
                status=409,
            )

        db_salas.activar_sala(conexion, id_validado)

    return {
        'id_sala': id_validado,
        'activo': True,
    }


def previsualizar_desactivacion_sala(id_sala) -> dict:
    id_validado = validar_id_sala(id_sala)

    with transaccion() as conexion:
        sala = db_salas.obtener_sala_por_id(
            conexion,
            id_validado,
        )

        _validar_sala_activa(sala, id_validado)

        funciones_futuras = db_salas.obtener_funciones_futuras(conexion, id_validado)
        compras_a_cancelar = contar_compras_de_funciones(conexion, funciones_futuras)

    return {
        'id_sala': id_validado,
        'funciones_a_cancelar': len(funciones_futuras),
        'compras_a_cancelar': compras_a_cancelar,
    }


def desactivar_sala(id_sala) -> dict:
    id_validado = validar_id_sala(id_sala)

    with transaccion() as conexion:
        sala = db_salas.bloquear_sala(conexion, id_validado)

        _validar_sala_activa(sala, id_validado)

        funciones_futuras = db_salas.obtener_funciones_futuras(conexion, id_validado)
        para_mail, compras_canceladas = cancelar_funciones_en_cascada(conexion, funciones_futuras)
        db_salas.desactivar_sala(conexion, id_validado)

    mails_enviados = notificar_cancelaciones(para_mail)

    return {
        'id_sala': id_validado,
        'activo': False,
        'funciones_canceladas': len(funciones_futuras),
        'compras_canceladas': compras_canceladas,
        'mails_enviados': mails_enviados,
    }


def editar_sala(id_sala, nombre) -> dict:
    id_validado = validar_id_sala(id_sala)
    nombre_validado = validar_nombre_sala(nombre)

    with transaccion() as conexion:
        sala = db_salas.bloquear_sala(
            conexion,
            id_validado,
        )

        if sala is None:
            raise _error_sala_no_encontrada(id_validado)

        db_salas.actualizar_sala(
            conexion,
            id_validado,
            nombre_validado,
        )

    return {
        'id_sala': id_validado,
        'nombre': nombre_validado,
    }