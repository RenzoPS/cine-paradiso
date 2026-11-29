
from cine_paradiso_web.services.api_service import llamar_api


def listar_locales() -> dict:
    return llamar_api(
        'GET',
        'locales',
    )


def crear_local(nombre: str, direccion: str, salas: list) -> dict:
    return llamar_api(
        'POST',
        'locales',
        json={
            'nombre': nombre,
            'direccion': direccion,
            'salas': salas,
        },
    )


def activar_local(id_local: int) -> dict:
    return llamar_api(
        'PATCH',
        f'locales/{id_local}/activar',
    )


def desactivar_local(id_local: int) -> dict:
    return llamar_api(
        'DELETE',
        f'locales/{id_local}',
    )
