from cine_paradiso_web.services.api_service import llamar_api

def obtener_mapa_butacas(id_funcion: int) -> dict:
    return llamar_api(
        'GET',
        f'funciones/{id_funcion}/butacas',
    )


def crear_compra_butacas(id_funcion: int, butacas: list[int]) -> dict:
    return llamar_api(
        'POST',
        'compras',
        json={
            'id_funcion': id_funcion,
            'butacas': butacas,
        },
    )

def listar_butacas_sala(id_sala: int) -> dict:
    return llamar_api(
        'GET',
        f'salas/{id_sala}/butacas',
    )


def crear_butaca_sala(id_sala: int, fila: str, numero: int) -> dict:
    return llamar_api(
        'POST',
        f'salas/{id_sala}/butacas',
        json={
            'fila': fila,
            'numero': numero,
        },
    )


def configurar_grilla_butacas(id_sala: int, filas: int, columnas: int) -> dict:
    return llamar_api(
        'PUT',
        f'salas/{id_sala}/butacas/grilla',
        json={
            'filas': filas,
            'columnas': columnas,
        },
    )


def actualizar_butaca(id_butaca: int, fila: str, numero: int, activo: bool) -> dict:
    return llamar_api(
        'PUT',
        f'butacas/{id_butaca}',
        json={
            'fila': fila,
            'numero': numero,
            'activo': activo,
        },
    )


def preview_baja_butaca(id_butaca: int) -> dict:
    return llamar_api(
        'GET',
        f'butacas/{id_butaca}/baja/preview',
    )


def dar_de_baja_butaca(id_butaca: int) -> dict:
    return llamar_api(
        'POST',
        f'butacas/{id_butaca}/baja',
    )