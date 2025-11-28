#Generamos 2 tablas dentro de la database
#separando fechas: 1 antes de CHIMPU OCLLO y
#1 despues de CHIMPU OCLLO

import sqlite3


def consolidar_validaciones(db_nombre):
    """
    Consolida las tablas de validaciones por mes en una sola tabla llamada
    'validaciones_consolidadas', agrupando los datos por fecha y estación.

    Args:
        db_nombre (str): Nombre del archivo de la base de datos SQLite.
    """
    conn = None
    try:
        conn = sqlite3.connect(db_nombre)
        cursor = conn.cursor()

        # Primero, eliminar la tabla si ya existe para evitar errores y duplicados.
        print("Eliminando la tabla 'validaciones_consolidadas' si existe...")
        cursor.execute("DROP TABLE IF EXISTS validaciones_consolidadas;")

        # Obtener los nombres de todas las tablas de validaciones disponibles
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name LIKE 'registros_validaciones%';")
        tablas = [tabla[0] for tabla in cursor.fetchall()]

        if not tablas:
            print("No se encontraron tablas de validaciones para consolidar.")
            return

        # Generar las sentencias SELECT para cada tabla
        union_queries = []
        for tabla in tablas:
            mes_t = str(tabla.replace('registros_validaciones_', '').replace('_', '-'))
            print(tabla.replace('registros_validaciones_', '').replace('_', '-'))

            # Construir la sentencia SELECT para una sola tabla
            query = f"""
            SELECT
                "Parada" AS parada,
                "Nombre Parada" AS nombre_parada,
                "Ubicacion" AS ubicacion,
                strftime('%Y-%m-%d %H:%M:%S', "fecha_hora") AS fecha_hora,
                "Nombre del titulo" AS tipo_usuario,
                "Nombre de Linea" AS tipo_linea,
                "Monto S/." AS monto_soles,
                '{mes_t}' AS mes
            FROM
                "{tabla}"
            WHERE
                "Nombre Parada" IS NOT NULL
            """
            union_queries.append(query)

        # Unir todas las consultas con UNION ALL
        consolidated_query = " UNION ALL ".join(union_queries)

        # Crear la tabla consolidada a partir de la consulta unificada
        final_query = f"CREATE TABLE validaciones_consolidadas AS {consolidated_query};"

        print("Creando la tabla consolidada...")
        cursor.execute(final_query)
        conn.commit()
        print("Tabla 'validaciones_consolidadas' creada exitosamente.")

    except sqlite3.OperationalError as e:
        print(f"Error en la base de datos: {e}")
    finally:
        if conn:
            conn.close()


def crear_subtabla_por_rango_de_fecha(db_nombre, nombre_nueva_tabla, fecha_inicio, fecha_fin):
    """
    Crea una nueva tabla a partir de 'validaciones_consolidadas' filtrando por un rango de fechas.

    Args:
        db_nombre (str): Nombre del archivo de la base de datos SQLite.
        nombre_nueva_tabla (str): Nombre para la nueva tabla.
        fecha_inicio (str): Fecha de inicio del rango (formato 'YYYY-MM-DD').
        fecha_fin (str): Fecha de fin del rango (formato 'YYYY-MM-DD').
    """
    conn = None
    try:
        conn = sqlite3.connect(db_nombre)
        cursor = conn.cursor()

        # Eliminar la tabla si ya existe
        cursor.execute(f"DROP TABLE IF EXISTS {nombre_nueva_tabla};")

        # Crear la nueva tabla filtrando por fecha
        create_query = f"""
        CREATE TABLE {nombre_nueva_tabla} AS
        SELECT *
        FROM validaciones_consolidadas
        WHERE fecha_hora BETWEEN '{fecha_inicio}' AND '{fecha_fin}';
        """
        print(f"Creando la tabla '{nombre_nueva_tabla}' con datos desde {fecha_inicio} hasta {fecha_fin}...")
        cursor.execute(create_query)
        conn.commit()
        print(f"Tabla '{nombre_nueva_tabla}' creada exitosamente.")

    except sqlite3.OperationalError as e:
        print(f"Error en la base de datos: {e}")
    finally:
        if conn:
            conn.close()


if __name__ == "__main__":
    db_nombre = 'BASE_VALIDACIONES_01.db'

    # Primero, consolida todas las validaciones
    #consolidar_validaciones(db_nombre)

    # Luego, crea la tabla con el rango de fechas que necesitas
    nombre_nueva_tabla = 'validaciones_E01'
    fecha_inicio = '2024-09-01 00:00'
    fecha_fin = '2024-12-21 23:59'
    crear_subtabla_por_rango_de_fecha(db_nombre, nombre_nueva_tabla, fecha_inicio, fecha_fin)

    nombre_nueva_tabla = 'validaciones_E02'
    fecha_inicio = '2024-12-22 00:00'
    fecha_fin = '2025-05-31 23:59'
    crear_subtabla_por_rango_de_fecha(db_nombre, nombre_nueva_tabla, fecha_inicio, fecha_fin)
