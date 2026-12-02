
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
from cine_paradiso_api.validators.locales import (
    validar_direccion_local,
    validar_id_local,
    validar_nombre_local,
)
from cine_paradiso_api.validators.salas import validar_nombre_sala


def listar_locales() -> list[dict]:
    return db_locales.listar_locales()


def listar_locales_activos() -> list[dict]:
    return db_locales.listar_locales_activos()


def editar_local(id_local, nombre, direccion) -> dict:
    id_validado = validar_id_local(id_local)
    nombre_validado = validar_nombre_local(nombre)
    direccion_validada = validar_direccion_local(direccion)

    with transaccion() as conexion:
        local = db_locales.bloquear_local(conexion, id_validado)

        if local is None:
            raise ErrorAPI(
                code='local.not.found',
                message='Local no encontrado',
                description=f'No existe un local con id {id_validado}',
                status=404,
            )

        db_locales.actualizar_local(
            conexion,
            id_validado,
            nombre_validado,
            direccion_validada,
        )

    return {
        'id_local': id_validado,
        'nombre': nombre_validado,
        'direccion': direccion_validada,
    }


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
                message='Local ya activo',
                description='El local indicado ya se encuentra activo',
                status=409,
            )

        db_locales.activar_local(conexion, id_validado)

    return {
        'id_local': id_validado,
        'activo': True,
    }


def previsualizar_desactivacion_local(id_local) -> dict:
    id_validado = validar_id_local(id_local)

    with transaccion() as conexion:
        local = db_locales.obtener_local_por_id(conexion, id_validado)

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

        funciones_futuras = db_locales.obtener_funciones_futuras(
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
        'id_local': id_validado,
        'funciones_a_cancelar': len(funciones_futuras),
        'compras_a_cancelar': compras_a_cancelar,
    }


def desactivar_local(id_local) -> dict:
    id_validado = validar_id_local(id_local)
    para_mail = []
    compras_canceladas = 0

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

        funciones_futuras = db_locales.obtener_funciones_futuras(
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

        db_locales.desactivar_local(conexion, id_validado)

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
        'id_local': id_validado,
        'activo': False,
        'funciones_canceladas': len(funciones_futuras),
        'compras_canceladas': compras_canceladas,
        'mails_enviados': mails_enviados,
    }
