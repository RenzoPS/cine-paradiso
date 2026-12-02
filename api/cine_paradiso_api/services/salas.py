
from cine_paradiso_api.repositories import transaccion
from cine_paradiso_api.repositories import funciones as db_funciones
from cine_paradiso_api.repositories import locales as db_locales
from cine_paradiso_api.repositories import salas as db_salas
from cine_paradiso_api.services.compras import (
    _enviar_mail_cancelacion_admin,
    _vencer_reservas_de_funcion_en_transaccion,
)
from cine_paradiso_api.services.funciones import (
    _cancelar_funcion_en_transaccion,
)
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


def previsualizar_desactivacion_sala(id_sala) -> dict:
    id_validado = validar_id_sala(id_sala)

    with transaccion() as conexion:
        sala = db_salas.obtener_sala_por_id(
            conexion,
            id_validado,
        )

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

        funciones_futuras = db_salas.obtener_funciones_futuras(
            conexion,
            id_validado,
        )

        compras_a_cancelar = 0

        for id_funcion in funciones_futuras:
            compras_a_cancelar += db_funciones.contar_compras_cancelables(
                conexion,
                id_funcion,
            )

    return {
        'id_sala': id_validado,
        'funciones_a_cancelar': len(funciones_futuras),
        'compras_a_cancelar': compras_a_cancelar,
    }


def desactivar_sala(id_sala) -> dict:
    id_validado = validar_id_sala(id_sala)

    para_mail = []
    compras_canceladas = 0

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

        funciones_futuras = db_salas.obtener_funciones_futuras(
            conexion,
            id_validado,
        )

        for id_funcion in funciones_futuras:
            _vencer_reservas_de_funcion_en_transaccion(
                conexion,
                id_funcion,
            )

            resultado = _cancelar_funcion_en_transaccion(
                conexion,
                id_funcion,
            )

            para_mail.extend(resultado['para_mail'])
            compras_canceladas += resultado['compras_canceladas']

        db_salas.desactivar_sala(conexion, id_validado)

    mails_enviados = 0

    for id_compra, datos, entradas, tenia_qr in para_mail:
        if _enviar_mail_cancelacion_admin(
            id_compra,
            datos,
            entradas,
            tenia_qr,
        ):
            mails_enviados += 1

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
            raise ErrorAPI(
                code='sala.not.found',
                message='Sala no encontrada',
                description=f'No existe una sala con id {id_validado}',
                status=404,
            )

        db_salas.actualizar_sala(
            conexion,
            id_validado,
            nombre_validado,
        )

    return {
        'id_sala': id_validado,
        'nombre': nombre_validado,
    }