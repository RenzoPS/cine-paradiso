
from sqlalchemy import text

from . import ejecutar_consulta


def listar_salas() -> list[dict]:
    return ejecutar_consulta(
        '''
        SELECT
            s.id_sala,
            s.nombre AS sala,
            s.activo,
            l.id_local,
            l.nombre AS local,
            l.direccion
        FROM salas s
        JOIN locales l ON l.id_local = s.fk_id_local
        ORDER BY l.id_local, s.id_sala
        '''
    )


def crear_sala(conexion, id_local: int, nombre: str) -> int:
    resultado = conexion.execute(
        text(
            '''
            INSERT INTO salas (fk_id_local, nombre)
            VALUES (:id_local, :nombre)
            '''
        ),
        {
            'id_local': id_local,
            'nombre': nombre,
        },
    )

    return resultado.lastrowid


def obtener_sala_por_id(conexion, id_sala: int) -> dict | None:
    fila = conexion.execute(
        text(
            '''
            SELECT id_sala, fk_id_local, activo
            FROM salas
            WHERE id_sala = :id_sala
            '''
        ),
        {'id_sala': id_sala},
    ).mappings().one_or_none()

    return dict(fila) if fila is not None else None


def bloquear_sala(conexion, id_sala: int) -> dict | None:
    fila = conexion.execute(
        text(
            '''
            SELECT id_sala, fk_id_local, activo
            FROM salas
            WHERE id_sala = :id_sala
            FOR UPDATE
            '''
        ),
        {'id_sala': id_sala},
    ).mappings().one_or_none()

    return dict(fila) if fila is not None else None


def tiene_funciones_futuras(conexion, id_sala: int) -> bool:
    resultado = conexion.execute(
        text(
            '''
            SELECT 1
            FROM funciones
            WHERE fk_id_sala = :id_sala
              AND fecha_hora > UTC_TIMESTAMP() - INTERVAL 3 HOUR
              AND cancelada = FALSE
            LIMIT 1
            '''
        ),
        {'id_sala': id_sala},
    ).first()

    return resultado is not None


def obtener_funciones_futuras(conexion, id_sala: int) -> list[int]:
    resultado = conexion.execute(
        text(
            '''
            SELECT id_funcion
            FROM funciones
            WHERE fk_id_sala = :id_sala
              AND fecha_hora > UTC_TIMESTAMP() - INTERVAL 3 HOUR
              AND cancelada = FALSE
            ORDER BY fecha_hora, id_funcion
            '''
        ),
        {'id_sala': id_sala},
    )

    return [fila[0] for fila in resultado]


def activar_sala(conexion, id_sala: int) -> None:
    conexion.execute(
        text(
            '''
            UPDATE salas
            SET activo = TRUE
            WHERE id_sala = :id_sala
            '''
        ),
        {'id_sala': id_sala},
    )


def desactivar_sala(conexion, id_sala: int) -> None:
    conexion.execute(
        text(
            '''
            UPDATE salas
            SET activo = FALSE
            WHERE id_sala = :id_sala
            '''
        ),
        {'id_sala': id_sala},
    )


def actualizar_sala(
    conexion,
    id_sala: int,
    nombre: str,
) -> None:
    conexion.execute(
        text(
            '''
            UPDATE salas
            SET nombre = :nombre
            WHERE id_sala = :id_sala
            '''
        ),
        {
            'id_sala': id_sala,
            'nombre': nombre,
        },
    )