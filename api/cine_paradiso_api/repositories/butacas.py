from sqlalchemy import text
from . import ejecutar_consulta, fila_a_dict

def listar_butacas_de_funcion(id_funcion: int, id_sala: int) -> list[dict]:
    return ejecutar_consulta(
        '''
        SELECT b.id_butaca,
               b.fila,
               b.numero,
               EXISTS (
                   SELECT 1
                   FROM entradas e
                   WHERE e.fk_id_funcion = :id_funcion
                     AND e.fk_id_butaca = b.id_butaca
               ) AS ocupada
        FROM butacas b
        WHERE b.fk_id_sala = :id_sala
          AND b.activo = TRUE 
        ORDER BY b.fila, b.numero
        ''',
        {'id_funcion': id_funcion, 'id_sala': id_sala},
    )

def listar_butacas_de_sala(id_sala: int, incluir_inactivas: bool = True, conexion=None) -> list[dict]:
    filtro_activo = '' if incluir_inactivas else 'AND b.activo = TRUE'
    sql = f'''
        SELECT b.id_butaca,
               b.fk_id_sala AS id_sala,
               b.fila,
               b.numero,
               b.activo
        FROM butacas b
        WHERE b.fk_id_sala = :id_sala
          {filtro_activo}
        ORDER BY b.fila, b.numero
        '''
    if conexion is None: 
        return ejecutar_consulta(sql, {'id_sala': id_sala})

    resultado = conexion.execute(text(sql), {'id_sala': id_sala})
    return [fila_a_dict(fila) for fila in resultado]

def obtener_butaca_por_id(id_butaca: int) -> dict | None:
    filas = ejecutar_consulta(
        '''
        SELECT b.id_butaca,
               b.fk_id_sala AS id_sala,
               b.fila,
               b.numero,
               b.activo,
               s.nombre AS sala,
               l.id_local,
               l.nombre AS local
        FROM butacas b
        JOIN salas s ON s.id_sala = b.fk_id_sala
        JOIN locales l ON l.id_local = s.fk_id_local
        WHERE b.id_butaca = :id_butaca
        ''',
        {'id_butaca': id_butaca},
    )
    return filas[0] if filas else None


def obtener_butaca_por_ubicacion(conexion, id_sala: int, fila: str, numero: int) -> dict | None:
    resultado = conexion.execute(
        text(
            '''
            SELECT id_butaca, fk_id_sala AS id_sala, fila, numero, activo
            FROM butacas
            WHERE fk_id_sala = :id_sala
              AND fila = :fila
              AND numero = :numero
            FOR UPDATE
            '''
        ),
        {'id_sala': id_sala, 'fila': fila, 'numero': numero},
    )
    filas = [fila_a_dict(f) for f in resultado]
    return filas[0] if filas else None


def bloquear_sala(conexion, id_sala: int) -> dict | None:
    resultado = conexion.execute(
        text(
            '''
            SELECT id_sala, nombre, activo
            FROM salas
            WHERE id_sala = :id_sala
            FOR UPDATE
            '''
        ),
        {'id_sala': id_sala},
    )
    filas = [fila_a_dict(f) for f in resultado]
    return filas[0] if filas else None


def bloquear_butaca(conexion, id_butaca: int) -> dict | None:
    resultado = conexion.execute(
        text(
            '''
            SELECT id_butaca, fk_id_sala AS id_sala, fila, numero, activo
            FROM butacas
            WHERE id_butaca = :id_butaca
            FOR UPDATE
            '''
        ),
        {'id_butaca': id_butaca},
    )
    filas = [fila_a_dict(f) for f in resultado]
    return filas[0] if filas else None


def insertar_butaca(conexion, id_sala: int, fila: str, numero: int) -> int:
    resultado = conexion.execute(
        text(
            '''
            INSERT INTO butacas (fk_id_sala, fila, numero, activo)
            VALUES (:id_sala, :fila, :numero, TRUE)
            '''
        ),
        {'id_sala': id_sala, 'fila': fila, 'numero': numero},
    )
    return resultado.lastrowid or 0


def actualizar_butaca_sql(conexion, id_butaca: int, fila: str, numero: int, activo: bool = True) -> None:
    conexion.execute(
        text(
            '''
            UPDATE butacas
            SET fila = :fila,
                numero = :numero,
                activo = :activo
            WHERE id_butaca = :id_butaca
            '''
        ),
        {'id_butaca': id_butaca, 'fila': fila, 'numero': numero, 'activo': activo},
    )


def cambiar_estado_butaca(conexion, id_butaca: int, activo: bool) -> None:
    conexion.execute(
        text(
            '''
            UPDATE butacas
            SET activo = :activo
            WHERE id_butaca = :id_butaca
            '''
        ),
        {'id_butaca': id_butaca, 'activo': activo},
    )


def compras_cancelables_por_butacas(conexion, ids_butacas: list[int]) -> list[dict]:
    if not ids_butacas:
        return []
    placeholders = ', '.join(f':b_{i}' for i in range(len(ids_butacas)))
    params = {f'b_{i}': id_b for i, id_b in enumerate(ids_butacas)}
    resultado = conexion.execute(
        text(
            f'''
            SELECT DISTINCT c.id_compra, c.estado, f.id_funcion
            FROM compras c
            JOIN entradas e ON e.fk_id_compra = c.id_compra
            JOIN funciones f ON f.id_funcion = c.fk_id_funcion
            WHERE e.fk_id_butaca IN ({placeholders})
              AND c.estado IN ('pendiente', 'pagada')
              AND f.cancelada = FALSE
              AND f.fecha_hora > UTC_TIMESTAMP() - INTERVAL 3 HOUR
            FOR UPDATE
            '''
        ),
        params,
    )
    return [fila_a_dict(f) for f in resultado]


def funciones_futuras_de_sala(id_sala: int) -> list[int]:
    filas = ejecutar_consulta(
        '''
        SELECT id_funcion
        FROM funciones
        WHERE fk_id_sala = :id_sala
          AND cancelada = FALSE
          AND fecha_hora > UTC_TIMESTAMP() - INTERVAL 3 HOUR
        ''',
        {'id_sala': id_sala},
    )
    return [f['id_funcion'] for f in filas]

