from flask import Blueprint, jsonify, request

from cine_paradiso_api.seguridad import verificar_administrador
from cine_paradiso_api.services.salas import (
    activar_sala,
    crear_sala,
    desactivar_sala,
    listar_salas,
)
from cine_paradiso_api.utils import (
    rechazar_campos_desconocidos,
    validar_cuerpo_no_vacio,
)


salas_bp = Blueprint('salas', __name__)


@salas_bp.route('/salas', methods=['GET'])
def obtener_salas():
    verificar_administrador()
    return jsonify(listar_salas())


@salas_bp.route('/salas', methods=['POST'])
def post_sala():
    verificar_administrador()

    datos = validar_cuerpo_no_vacio(request.get_json(silent=True))
    rechazar_campos_desconocidos(
        datos,
        {'id_local', 'nombre'},
    )

    resultado = crear_sala(
        datos.get('id_local'),
        datos.get('nombre'),
    )

    return jsonify(resultado), 201


@salas_bp.route('/salas/<id_sala>', methods=['DELETE'])
def delete_sala(id_sala):
    verificar_administrador()
    return jsonify(desactivar_sala(id_sala))


@salas_bp.route('/salas/<id_sala>/activar', methods=['PATCH'])
def patch_activar_sala(id_sala):
    verificar_administrador()
    return jsonify(activar_sala(id_sala))