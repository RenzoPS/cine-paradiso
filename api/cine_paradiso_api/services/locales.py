from cine_paradiso_api.repositories import transaccion
from cine_paradiso_api.repositories import locales as db_locales
from cine_paradiso_api.repositories import salas as db_salas
from cine_paradiso_api.utils import ErrorAPI
from cine_paradiso_api.validators.locales import (
    validar_direccion_local,
    validar_id_local,
    validar_nombre_local,
)
from cine_paradiso_api.validators.salas import validar_nombre_sala


def listar_locales() -> dict:
    return {'locales': db_locales.listar_locales()}


def crear_local(nombre, direccion, salas) -> dict:
    nombre_validado = validar_nombre_local(nombre)
    direccion_validada = validar_direccion_local(direccion)

    if not isinstance(salas, list) or not salas:
        raise ErrorAPI(
            code='local.salas.required',
            message='El local debe tener al menos una sala',
            description='Se debe proporcionar una lista con al menos una sala para crear el local',
        )

    salas_validadas = [
        validar_nombre_sala(nombre_sala)
        for nombre_sala in salas
    ]

    with transaccion() as conexion:
        id_local = db_locales.crear_local(
            conexion,
            nombre_validado,
            direccion_validada,
        )

        salas_creadas = []

        for nombre_sala in salas_validadas:
            id_sala = db_salas.crear_sala(
                conexion,
                id_local,
                nombre_sala,
            )

            salas_creadas.append({
                'id_sala': id_sala,
                'nombre': nombre_sala,
            })

    return {
        'id_local': id_local,
        'nombre': nombre_validado,
        'direccion': direccion_validada,
        'salas': salas_creadas,
    }


def activar_local(id_local) -> dict:
    id_validado = validar_id_local(id_local)

    with transaccion() as conexion:
        local = db_locales.bloquear_local(conexion, id_validado)

        if local is None:
            raise ErrorAPI(
                code='local.not.found',
                message='Local no encontrado',
                description=f'No existe un local con id {id_validado}',
                status=404,
            )

        if local['activo']:
            raise ErrorAPI(
                code='local.already.active',
                message='Local ya activado',
                description='El local indicado ya se encuentra activo',
                status=409,
            )

        db_locales.activar_local(conexion, id_validado)

    return {
        'id_local': id_validado,
        'activo': True,
    }


def desactivar_local(id_local) -> dict:
    id_validado = validar_id_local(id_local)

    with transaccion() as conexion:
        local = db_locales.bloquear_local(conexion, id_validado)

        if local is None:
            raise ErrorAPI(
                code='local.not.found',
                message='Local no encontrado',
                description=f'No existe un local con id {id_validado}',
                status=404,
            )

        if not local['activo']:
            raise ErrorAPI(
                code='local.already.inactive',
                message='Local ya desactivado',
                description='El local indicado ya se encuentra desactivado',
                status=409,
            )

        if db_locales.tiene_funciones_futuras(conexion, id_validado):
            raise ErrorAPI(
                code='local.has.future.functions',
                message='No se puede desactivar el local',
                description='El local tiene funciones futuras y no se puede desactivar mientras existan',
                status=409,
            )

        db_locales.desactivar_local(conexion, id_validado)

    return {
        'id_local': id_validado,
        'activo': False,
    }