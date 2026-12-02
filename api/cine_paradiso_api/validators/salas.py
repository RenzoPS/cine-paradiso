from cine_paradiso_api.utils import (
    validar_entero_positivo,
    validar_string_no_vacio,
)


def validar_id_sala(id_sala) -> int:
    return validar_entero_positivo(id_sala, 'id_sala')


def validar_nombre_sala(nombre) -> str:
    return validar_string_no_vacio(nombre, 'nombre')