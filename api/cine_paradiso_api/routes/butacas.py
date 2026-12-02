from flask import Blueprint, jsonify, request

from ..seguridad import verificar_administrador
from ..services.butacas import (
    actualizar_butaca,
    configurar_grilla_butacas,
    crear_butaca,
    dar_de_baja_butaca,
    listar_butacas_sala,
    obtener_mapa_butacas,
    preview_baja_butaca,
)

butacas_bp = Blueprint('butacas', __name__)


@butacas_bp.route('/funciones/<id_funcion>/butacas', methods=['GET'])
def obtener_butacas_funcion(id_funcion):
    return jsonify(obtener_mapa_butacas(id_funcion))


@butacas_bp.route('/salas/<int:id_sala>/butacas', methods=['GET'])
def get_butacas_sala(id_sala: int):
    verificar_administrador()
    return jsonify(listar_butacas_sala(id_sala))


@butacas_bp.route('/salas/<int:id_sala>/butacas', methods=['POST'])
def post_butaca_sala(id_sala: int):
    verificar_administrador()
    return jsonify(crear_butaca(id_sala, request.get_json(silent=True))), 201


@butacas_bp.route('/salas/<int:id_sala>/butacas/grilla', methods=['PUT'])
def put_grilla_butacas_sala(id_sala: int):
    verificar_administrador()
    return jsonify(configurar_grilla_butacas(id_sala, request.get_json(silent=True)))


@butacas_bp.route('/butacas/<int:id_butaca>', methods=['PUT'])
def put_butaca(id_butaca: int):
    verificar_administrador()
    return jsonify(actualizar_butaca(id_butaca, request.get_json(silent=True)))


@butacas_bp.route('/butacas/<int:id_butaca>/baja/preview', methods=['GET'])
def get_preview_baja_butaca(id_butaca: int):
    verificar_administrador()
    return jsonify(preview_baja_butaca(id_butaca))


@butacas_bp.route('/butacas/<int:id_butaca>/baja', methods=['POST'])
def post_baja_butaca(id_butaca: int):
    verificar_administrador()
    return jsonify(dar_de_baja_butaca(id_butaca))

