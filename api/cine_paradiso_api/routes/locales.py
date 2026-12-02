

from flask import Blueprint, jsonify, request

from cine_paradiso_api.seguridad import verificar_administrador
from cine_paradiso_api.services.locales import (
    activar_local,
    crear_local,
    desactivar_local,
    editar_local,
    listar_locales,
    listar_locales_activos,
    previsualizar_desactivacion_local,
)
from cine_paradiso_api.utils import (
    rechazar_campos_desconocidos,
    validar_cuerpo_no_vacio,
)


locales_bp = Blueprint('locales', __name__)


@locales_bp.route('/locales', methods=['GET'])
def obtener_locales():
    return jsonify({'locales': listar_locales_activos()})


@locales_bp.route('/locales/admin', methods=['GET'])
def obtener_locales_admin():
    verificar_administrador()
    return jsonify({'locales': listar_locales()})


@locales_bp.route('/locales', methods=['POST'])
def post_local():
    verificar_administrador()

    datos = validar_cuerpo_no_vacio(request.get_json(silent=True))
    rechazar_campos_desconocidos(
        datos,
        {'nombre', 'direccion', 'salas'},
    )

    resultado = crear_local(
        datos.get('nombre'),
        datos.get('direccion'),
        datos.get('salas'),
    )

    return jsonify(resultado), 201


@locales_bp.route('/locales/<id_local>', methods=['PATCH'])
def patch_editar_local(id_local):
    verificar_administrador()

    datos = validar_cuerpo_no_vacio(request.get_json(silent=True))
    rechazar_campos_desconocidos(
        datos,
        {'nombre', 'direccion'},
    )

    resultado = editar_local(
        id_local,
        datos.get('nombre'),
        datos.get('direccion'),
    )

    return jsonify(resultado)


@locales_bp.route(
    '/locales/<id_local>/previsualizar-desactivacion',
    methods=['GET'],
)
def get_previsualizar_desactivacion_local(id_local):
    verificar_administrador()
    return jsonify(previsualizar_desactivacion_local(id_local))


@locales_bp.route('/locales/<id_local>', methods=['DELETE'])
def delete_local(id_local):
    verificar_administrador()
    return jsonify(desactivar_local(id_local))


@locales_bp.route('/locales/<id_local>/activar', methods=['PATCH'])
def patch_activar_local(id_local):
    verificar_administrador()
    return jsonify(activar_local(id_local))
