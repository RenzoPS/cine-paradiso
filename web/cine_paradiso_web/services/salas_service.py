
from cine_paradiso_web.services.api_service import llamar_api


def listar_salas() -> dict:
    return llamar_api(
        'GET',
        'salas',
    )


def crear_sala(id_local: int, nombre: str) -> dict:
    return llamar_api(
        'POST',
        'salas',
        json={
            'id_local': id_local,
            'nombre': nombre,
        },
    )


def activar_sala(id_sala: int) -> dict:
    return llamar_api(
        'PATCH',
        f'salas/{id_sala}/activar',
    )


def desactivar_sala(id_sala: int) -> dict:
    return llamar_api(
        'DELETE',
        f'salas/{id_sala}',
    )
