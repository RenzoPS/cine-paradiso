
from cine_paradiso_api.repositories import transaccion
from cine_paradiso_api.repositories import locales as db_locales
from cine_paradiso_api.repositories import salas as db_salas
from cine_paradiso_api.utils import ErrorAPI
from cine_paradiso_api.validators.locales import validar_id_local
from cine_paradiso_api.validators.salas import (
    validar_id_sala,
    validar_nombre_sala,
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
            raise ErrorAPI(
                code='local.not.found',
                message='Local no encontrado',
                description=f'No existe un local con id {id_local_validado}',
                status=404,
            )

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
            raise ErrorAPI(
                code='sala.not.found',
                message='Sala no encontrada',
                description=f'No existe una sala con id {id_validado}',
                status=404,
            )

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


def desactivar_sala(id_sala) -> dict:
    id_validado = validar_id_sala(id_sala)

    with transaccion() as conexion:
        sala = db_salas.bloquear_sala(conexion, id_validado)

        if sala is None:
            raise ErrorAPI(
                code='sala.not.found',
                message='Sala no encontrada',
                description=f'No existe una sala con id {id_validado}',
                status=404,
            )

        if not sala['activo']:
            raise ErrorAPI(
                code='sala.already.inactive',
                message='Sala ya desactivada',
                description='La sala indicada ya se encuentra desactivada',
                status=409,
            )

        if db_salas.tiene_funciones_futuras(conexion, id_validado):
            raise ErrorAPI(
                code='sala.has.future.functions',
                message='No se puede desactivar la sala',
                description='La sala tiene funciones futuras y no se puede desactivar mientras existan',
                status=409,
            )

        db_salas.desactivar_sala(conexion, id_validado)

    return {
        'id_sala': id_validado,
        'activo': False,
    }
