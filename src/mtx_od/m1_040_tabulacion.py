#Creamos la tabla promedio de validaciones diarias
#y de suma total diaria para analizar si
#existe diferencia diaria de uso en el sistema
#y generar los grupos de días

import sqlite3

def generar_tabla_promedio_diario(db_nombre, nombre_nueva_tabla, validaciones):
    """
    Crea la tabla 'STS_T01' a partir de 'validaciones_consolidadas'.

    La tabla resultante muestra el promedio de validaciones por día de la semana
    (LUNES a DOMINGO) para cada mes.

    Args:
        db_nombre (str): Nombre del archivo de la base de datos SQLite.
    """
    conn = None
    try:
        conn = sqlite3.connect(db_nombre)
        cursor = conn.cursor()

        # 1. Eliminar la tabla si ya existe
        print(f"Eliminando la tabla '{nombre_nueva_tabla}' si existe...")
        cursor.execute(f"DROP TABLE IF EXISTS {nombre_nueva_tabla};")

        # 2. Sentencia SQL para calcular el promedio diario por mes y día de la semana
        # Nota: SQLite usa 0=Domingo, 1=Lunes, ..., 6=Sábado. Usaremos CASE para mapearlo.
        sql_query = f"""
        CREATE TABLE {nombre_nueva_tabla} AS
        WITH ValidacionesPorDia AS (
            -- 1. Contar el número de validaciones (registros) por día y mes
            SELECT
                -- **¡CAMBIO CLAVE AQUÍ!** Usamos la columna 'mes' ya consolidada
                mes AS MES_KEY, 
                -- Extraer el día de la semana (0=Dom, 1=Lun, etc.)
                CAST(strftime('%w', fecha_hora) AS INTEGER) AS DIA_SEMANA_NUM,
                -- Extraer la fecha sin hora (para contar los días únicos)
                strftime('%Y-%m-%d', fecha_hora) AS FECHA,
                -- Cuenta de validaciones para ese día
                COUNT(*) AS VALIDACIONES_TOTALES
            FROM
                {validaciones}
            GROUP BY
                MES_KEY,
                FECHA,
                DIA_SEMANA_NUM
        ),
        PromedioDiario AS (
            -- 2. Agrupar por Mes y Día de la Semana para calcular el promedio
            SELECT
                T1.MES_KEY,
                T1.DIA_SEMANA_NUM,
                -- Calculamos el promedio: (Suma total de validaciones) / (Número de días únicos de ese tipo en el mes)
                CAST(SUM(T1.VALIDACIONES_TOTALES) AS REAL) / COUNT(DISTINCT T1.FECHA) AS PROMEDIO_VALIDACIONES
            FROM
                ValidacionesPorDia T1
            GROUP BY
                T1.MES_KEY,
                T1.DIA_SEMANA_NUM
            ORDER BY
                T1.MES_KEY
        )
        -- 3. Pivotar los resultados de filas a columnas y renombrar
        SELECT
            P.MES_KEY AS MES,
            MAX(CASE WHEN P.DIA_SEMANA_NUM = 1 THEN P.PROMEDIO_VALIDACIONES ELSE NULL END) AS LUNES,
            MAX(CASE WHEN P.DIA_SEMANA_NUM = 2 THEN P.PROMEDIO_VALIDACIONES ELSE NULL END) AS MARTES,
            MAX(CASE WHEN P.DIA_SEMANA_NUM = 3 THEN P.PROMEDIO_VALIDACIONES ELSE NULL END) AS MIERCOLES,
            MAX(CASE WHEN P.DIA_SEMANA_NUM = 4 THEN P.PROMEDIO_VALIDACIONES ELSE NULL END) AS JUEVES,
            MAX(CASE WHEN P.DIA_SEMANA_NUM = 5 THEN P.PROMEDIO_VALIDACIONES ELSE NULL END) AS VIERNES,
            MAX(CASE WHEN P.DIA_SEMANA_NUM = 6 THEN P.PROMEDIO_VALIDACIONES ELSE NULL END) AS SABADO,
            MAX(CASE WHEN P.DIA_SEMANA_NUM = 0 THEN P.PROMEDIO_VALIDACIONES ELSE NULL END) AS DOMINGO
        FROM
            PromedioDiario P
        GROUP BY
            P.MES_KEY
        ORDER BY
            P.MES_KEY;
        """

        print(f"Creando la tabla '{nombre_nueva_tabla}' con el promedio diario de validaciones...")
        cursor.execute(sql_query)
        conn.commit()
        print(f"Tabla '{nombre_nueva_tabla}' creada exitosamente.")

    except sqlite3.OperationalError as e:
        print(f"Error en la base de datos: {e}")
    finally:
        if conn:
            conn.close()

def generar_tabla_suma_diaria(db_nombre, nombre_nueva_tabla, validaciones):
    """
    Crea la tabla 'STS_T01' a partir de 'validaciones_consolidadas'.

    La tabla resultante muestra el promedio de validaciones por día de la semana
    (LUNES a DOMINGO) para cada mes.

    Args:
        db_nombre (str): Nombre del archivo de la base de datos SQLite.
    """
    conn = None
    try:
        conn = sqlite3.connect(db_nombre)
        cursor = conn.cursor()

        # 1. Eliminar la tabla si ya existe
        print(f"Eliminando la tabla '{nombre_nueva_tabla}' si existe...")
        cursor.execute(f"DROP TABLE IF EXISTS {nombre_nueva_tabla};")

        # 2. Sentencia SQL para calcular el promedio diario por mes y día de la semana
        # Nota: SQLite usa 0=Domingo, 1=Lunes, ..., 6=Sábado. Usaremos CASE para mapearlo.
        sql_query = f"""
        CREATE TABLE {nombre_nueva_tabla} AS
        WITH ValidacionesPorDia AS (
            -- 1. Contar el número de validaciones (registros) por día y mes
            SELECT
                -- **¡CAMBIO CLAVE AQUÍ!** Usamos la columna 'mes' ya consolidada
                mes AS MES_KEY, 
                -- Extraer el día de la semana (0=Dom, 1=Lun, etc.)
                CAST(strftime('%w', fecha_hora) AS INTEGER) AS DIA_SEMANA_NUM,
                -- Extraer la fecha sin hora (para contar los días únicos)
                strftime('%Y-%m-%d', fecha_hora) AS FECHA,
                -- Cuenta de validaciones para ese día
                COUNT(*) AS VALIDACIONES_TOTALES
            FROM
                {validaciones}
            GROUP BY
                MES_KEY,
                FECHA,
                DIA_SEMANA_NUM
        ),
        SumaDiaria AS (
            -- 2. Agrupar por Mes y Día de la Semana para calcular el promedio
            SELECT
                T1.MES_KEY,
                T1.DIA_SEMANA_NUM,
                -- Calculamos el promedio: (Suma total de validaciones) / (Número de días únicos de ese tipo en el mes)
                SUM(T1.VALIDACIONES_TOTALES)  AS SUMA_VALIDACIONES
            FROM
                ValidacionesPorDia T1
            GROUP BY
                T1.MES_KEY,
                T1.DIA_SEMANA_NUM
            ORDER BY
                T1.MES_KEY
        )
        -- 3. Pivotar los resultados de filas a columnas y renombrar
        SELECT
            P.MES_KEY AS MES,
            MAX(CASE WHEN P.DIA_SEMANA_NUM = 1 THEN P.SUMA_VALIDACIONES ELSE NULL END) AS LUNES,
            MAX(CASE WHEN P.DIA_SEMANA_NUM = 2 THEN P.SUMA_VALIDACIONES ELSE NULL END) AS MARTES,
            MAX(CASE WHEN P.DIA_SEMANA_NUM = 3 THEN P.SUMA_VALIDACIONES ELSE NULL END) AS MIERCOLES,
            MAX(CASE WHEN P.DIA_SEMANA_NUM = 4 THEN P.SUMA_VALIDACIONES ELSE NULL END) AS JUEVES,
            MAX(CASE WHEN P.DIA_SEMANA_NUM = 5 THEN P.SUMA_VALIDACIONES ELSE NULL END) AS VIERNES,
            MAX(CASE WHEN P.DIA_SEMANA_NUM = 6 THEN P.SUMA_VALIDACIONES ELSE NULL END) AS SABADO,
            MAX(CASE WHEN P.DIA_SEMANA_NUM = 0 THEN P.SUMA_VALIDACIONES ELSE NULL END) AS DOMINGO
        FROM
            SumaDiaria P
        GROUP BY
            P.MES_KEY
        ORDER BY
            P.MES_KEY;
        """

        print(f"Creando la tabla '{nombre_nueva_tabla}' con la suma diaria de validaciones...")
        cursor.execute(sql_query)
        conn.commit()
        print(f"Tabla '{nombre_nueva_tabla}' creada exitosamente.")

    except sqlite3.OperationalError as e:
        print(f"Error en la base de datos: {e}")
    finally:
        if conn:
            conn.close()

if __name__ == "__main__":
    db_nombre = 'BASE_VALIDACIONES_01.db'

    generar_tabla_promedio_diario(db_nombre, "TST_E01", "validaciones_E01")
    generar_tabla_promedio_diario(db_nombre, "TST_E02", "validaciones_E02")

    generar_tabla_suma_diaria(db_nombre, "TSS_E01", "validaciones_E01")
    generar_tabla_suma_diaria(db_nombre, "TSS_E02", "validaciones_E02")
