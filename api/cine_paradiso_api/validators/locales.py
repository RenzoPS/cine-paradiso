from cine_paradiso_api.utils import (
    validar_entero_positivo,
    validar_string_no_vacio,
)


def validar_id_local(id_local) -> int:
    return validar_entero_positivo(id_local, 'id_local')


def validar_nombre_local(nombre) -> str:
    return validar_string_no_vacio(nombre, 'nombre')


def validar_direccion_local(direccion) -> str:
    return validar_string_no_vacio(direccion, 'direccion')