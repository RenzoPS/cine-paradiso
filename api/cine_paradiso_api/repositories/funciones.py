from sqlalchemy import text

from . import ejecutar_consulta, ejecutar_escalar, fila_a_dict
from ..constants import (
    ESTADO_PAGADA,
    ESTADO_PENDIENTE,
)

CAMPOS_FUNCION = '''
    f.id_funcion,
    p.id_pelicula,
    p.titulo AS pelicula,
    p.poster_url,
    p.duracion_min,
    s.id_sala,
    s.nombre AS sala,
    l.id_local,
    l.nombre AS local,
    l.direccion,
    f.fecha_hora,
    f.precio,
    f.cancelada
'''

TABLAS_FUNCION = '''
    FROM funciones f
    JOIN peliculas p ON p.id_pelicula = f.fk_id_pelicula
    JOIN salas s ON s.id_sala = f.fk_id_sala
    JOIN locales l ON l.id_local = s.fk_id_local
'''


def _construir_filtros(filtros: dict) -> tuple[str, dict]:
    condiciones = [
        'f.fecha_hora > UTC_TIMESTAMP() - INTERVAL 3 HOUR',
    ]
    parametros = {}

    if not filtros.get('incluir_canceladas'):
        condiciones.append('f.cancelada = FALSE')

    if filtros.get('id_pelicula') is not None:
        condiciones.append('f.fk_id_pelicula = :id_pelicula')
        parametros['id_pelicula'] = filtros['id_pelicula']

    if filtros.get('id_local') is not None:
        condiciones.append('s.fk_id_local = :id_local')
        parametros['id_local'] = filtros['id_local']

    condiciones.append(
        'f.fecha_hora BETWEEN p.disponible_desde AND p.disponible_hasta'
    )

    if filtros.get('fecha') is not None:
        condiciones.extend((
            'f.fecha_hora >= :fecha',
            'f.fecha_hora < DATE_ADD(:fecha, INTERVAL 1 DAY)',
        ))
        parametros['fecha'] = filtros['fecha']

    return f"WHERE {' AND '.join(condiciones)}", parametros


def listar_funciones(limit: int, offset: int, filtros: dict) -> tuple[list[dict], int]:
    where, parametros_filtro = _construir_filtros(filtros)
    total = ejecutar_escalar(
        f'SELECT COUNT(*) {TABLAS_FUNCION} {where}',
        parametros_filtro,
    ) or 0

    funciones = ejecutar_consulta(
        f'''
        SELECT {CAMPOS_FUNCION}
        {TABLAS_FUNCION}
        {where}
        ORDER BY f.fecha_hora, f.id_funcion
        LIMIT :limit OFFSET :offset
        ''',
        {**parametros_filtro, 'limit': limit, 'offset': offset},
    )

    return funciones, total


def obtener_funcion_por_id(id_funcion: int) -> dict | None:
    funciones = ejecutar_consulta(
        f'''
        SELECT {CAMPOS_FUNCION}
        {TABLAS_FUNCION}
        WHERE f.id_funcion = :id_funcion
        ''',
        {'id_funcion': id_funcion},
    )

    return funciones[0] if funciones else None


def obtener_funcion_por_id_en_transaccion(
    conexion,
    id_funcion: int,
) -> dict | None:
    resultado = conexion.execute(
        text(
            f'''
            SELECT {CAMPOS_FUNCION}
            {TABLAS_FUNCION}
            WHERE f.id_funcion = :id_funcion
            '''
        ),
        {'id_funcion': id_funcion},
    )

    fila = resultado.mappings().first()
    return dict(fila) if fila is not None else None



def obtener_pelicula_para_funcion(conexion, id_pelicula: int) -> dict | None:
    fila = conexion.execute(
        text(
            '''
            SELECT duracion_min, disponible_desde, disponible_hasta
            FROM peliculas
            WHERE id_pelicula = :id_pelicula
            FOR UPDATE
            '''
        ),
        {'id_pelicula': id_pelicula},
    ).first()

    return fila_a_dict(fila) if fila is not None else None


def obtener_hora_actual(conexion):
    return conexion.execute(
        text('SELECT UTC_TIMESTAMP() - INTERVAL 3 HOUR')
    ).scalar_one()


def obtener_funcion_superpuesta(
    conexion,
    id_sala: int,
    inicio,
    fin,
    id_funcion: int | None = None,
) -> int | None:
    excluir_funcion = ''
    parametros = {'id_sala': id_sala, 'inicio': inicio, 'fin': fin}
    if id_funcion is not None:
        excluir_funcion = 'AND f.id_funcion != :id_funcion'
        parametros['id_funcion'] = id_funcion

    return conexion.execute(
        text(
            f'''
            SELECT f.id_funcion
            FROM funciones f
            JOIN peliculas p ON p.id_pelicula = f.fk_id_pelicula
            WHERE f.fk_id_sala = :id_sala
              {excluir_funcion}
              AND f.cancelada = FALSE
              AND f.fecha_hora < :fin
              AND CASE
                    WHEN p.duracion_min IS NULL OR p.duracion_min < 1
                    THEN '9999-12-31 23:59:59'
                    ELSE DATE_ADD(f.fecha_hora, INTERVAL p.duracion_min MINUTE)
                  END > :inicio
            LIMIT 1
            '''
        ),
        parametros,
    ).scalar_one_or_none()


def obtener_sala_de_funcion(conexion, id_funcion: int) -> int | None:
    return conexion.execute(
        text(
            '''
            SELECT fk_id_sala
            FROM funciones
            WHERE id_funcion = :id_funcion
            FOR UPDATE
            '''
        ),
        {'id_funcion': id_funcion},
    ).scalar_one_or_none()


def obtener_compra_de_funcion(conexion, id_funcion: int) -> int | None:
    return conexion.execute(
        text(
            '''
            SELECT id_compra
            FROM compras
            WHERE fk_id_funcion = :id_funcion
              AND estado IN ('pendiente', 'pagada')
            LIMIT 1
            FOR UPDATE
            '''
        ),
        {'id_funcion': id_funcion},
    ).scalar_one_or_none()


def insertar_funcion(conexion, datos: dict) -> int:
    resultado = conexion.execute(
        text(
            '''
            INSERT INTO funciones (fk_id_pelicula, fk_id_sala, fecha_hora, precio)
            VALUES (:id_pelicula, :id_sala, :fecha_hora, :precio)
            '''
        ),
        datos,
    )
    return resultado.lastrowid


def actualizar_funcion_sql(conexion, id_funcion: int, datos: dict) -> None:
    conexion.execute(
        text(
            '''
            UPDATE funciones
            SET fk_id_pelicula = :id_pelicula,
                fk_id_sala = :id_sala,
                fecha_hora = :fecha_hora,
                precio = :precio
            WHERE id_funcion = :id_funcion
            '''
        ),
        {**datos, 'id_funcion': id_funcion},
    )


def compras_cancelables(conexion, id_funcion: int) -> list[dict]:
    """Compras pagadas o pendientes de una función (para cancelar). Con FOR UPDATE."""
    resultado = conexion.execute(
        text(
            '''
            SELECT id_compra, fk_id_funcion, estado
            FROM compras
            WHERE fk_id_funcion = :id_funcion
              AND estado IN (:estado_pagada, :estado_pendiente)
            FOR UPDATE
            '''
        ),
        {
            'id_funcion': id_funcion,
            'estado_pagada': ESTADO_PAGADA,
            'estado_pendiente': ESTADO_PENDIENTE,
        },
    )
    return [fila_a_dict(fila) for fila in resultado]


def contar_compras_cancelables(conexion, id_funcion: int) -> int:
    """Cuenta las compras pagadas o pendientes de una función."""
    return conexion.execute(
        text(
            '''
            SELECT COUNT(*)
            FROM compras
            WHERE fk_id_funcion = :id_funcion
              AND estado IN (:estado_pagada, :estado_pendiente)
            '''
        ),
        {
            'id_funcion': id_funcion,
            'estado_pagada': ESTADO_PAGADA,
            'estado_pendiente': ESTADO_PENDIENTE,
        },
    ).scalar() or 0



def marcar_funcion_cancelada(conexion, id_funcion: int) -> None:
    """Marca la función como cancelada (ya no se vende)."""
    conexion.execute(
        text('UPDATE funciones SET cancelada = TRUE WHERE id_funcion = :id_funcion'),
        {'id_funcion': id_funcion},
    )
