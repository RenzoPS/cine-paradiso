
from sqlalchemy import text

from . import ejecutar_consulta


def listar_locales() -> list[dict]:
    return ejecutar_consulta(
        '''
        SELECT id_local, nombre AS local, direccion, activo
        FROM locales
        ORDER BY id_local
        '''
    )


def listar_locales_activos() -> list[dict]:
    return ejecutar_consulta(
        '''
        SELECT id_local, nombre AS local, direccion, activo
        FROM locales
        WHERE activo = TRUE
        ORDER BY id_local
        '''
    )


def crear_local(conexion, nombre: str, direccion: str) -> int:
    resultado = conexion.execute(
        text(
            '''
            INSERT INTO locales (nombre, direccion)
            VALUES (:nombre, :direccion)
            '''
        ),
        {
            'nombre': nombre,
            'direccion': direccion,
        },
    )

    return resultado.lastrowid


def obtener_local_por_id(conexion, id_local: int) -> dict | None:
    fila = conexion.execute(
        text(
            '''
            SELECT id_local, activo
            FROM locales
            WHERE id_local = :id_local
            '''
        ),
        {'id_local': id_local},
    ).mappings().one_or_none()

    return dict(fila) if fila is not None else None


def bloquear_local(conexion, id_local: int) -> dict | None:
    fila = conexion.execute(
        text(
            '''
            SELECT id_local, activo
            FROM locales
            WHERE id_local = :id_local
            FOR UPDATE
            '''
        ),
        {'id_local': id_local},
    ).mappings().one_or_none()

    return dict(fila) if fila is not None else None


def tiene_funciones_futuras(conexion, id_local: int) -> bool:
    resultado = conexion.execute(
        text(
            '''
            SELECT 1
            FROM funciones f
            JOIN salas s ON s.id_sala = f.fk_id_sala
            WHERE s.fk_id_local = :id_local
              AND f.fecha_hora > UTC_TIMESTAMP() - INTERVAL 3 HOUR
              AND f.cancelada = FALSE
            LIMIT 1
            '''
        ),
        {'id_local': id_local},
    ).first()

    return resultado is not None


def obtener_funciones_futuras(conexion, id_local: int) -> list[int]:
    resultado = conexion.execute(
        text(
            '''
            SELECT f.id_funcion
            FROM funciones f
            JOIN salas s ON s.id_sala = f.fk_id_sala
            WHERE s.fk_id_local = :id_local
              AND f.fecha_hora > UTC_TIMESTAMP() - INTERVAL 3 HOUR
              AND f.cancelada = FALSE
            ORDER BY f.fecha_hora, f.id_funcion
            '''
        ),
        {'id_local': id_local},
    )

    return [fila[0] for fila in resultado]


def activar_local(conexion, id_local: int) -> None:
    conexion.execute(
        text(
            '''
            UPDATE locales
            SET activo = TRUE
            WHERE id_local = :id_local
            '''
        ),
        {'id_local': id_local},
    )


def desactivar_local(conexion, id_local: int) -> None:
    conexion.execute(
        text(
            '''
            UPDATE locales
            SET activo = FALSE
            WHERE id_local = :id_local
            '''
        ),
        {'id_local': id_local},
    )


def actualizar_local(
    conexion,
    id_local: int,
    nombre: str,
    direccion: str,
) -> None:
    conexion.execute(
        text(
            '''
            UPDATE locales
            SET nombre = :nombre,
                direccion = :direccion
            WHERE id_local = :id_local
            '''
        ),
        {
            'id_local': id_local,
            'nombre': nombre,
            'direccion': direccion,
        },
    )