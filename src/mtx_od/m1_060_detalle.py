#Funcion reemplaza por cálculos en excel,
#se determinó el flujo por estacion


import sqlite3
import pandas as pd


def obtener_total_viajes_por_estacion(db_nombre, tipo_dia, hora_inicio, hora_fin):
    """
    Se conecta a la base de datos, filtra los datos de un período
    específico y devuelve el total de validaciones por estación.

    Args:
        db_nombre (str): Nombre del archivo de la base de datos SQLite.
        tipo_dia (str): La columna a usar ('Dia_Normal', 'Sabado', 'Domingo').
        hora_inicio (str): Hora de inicio del período a analizar (ej. '18:00').
        hora_fin (str): Hora de fin del período a analizar (ej. '19:00').

    Returns:
        pd.DataFrame: Un DataFrame con el total de validaciones por estación.
    """
    conn = None
    try:
        conn = sqlite3.connect(db_nombre)

        # 1. Leer los datos de la base de datos
        sql_query = f"SELECT parada, {tipo_dia} FROM flujo_estaciones_noche WHERE hora_5min BETWEEN '{hora_inicio}' AND '{hora_fin}';"
        df = pd.read_sql_query(sql_query, conn)

        if df.empty:
            print(f"No se encontraron datos para {tipo_dia} de {hora_inicio} a {hora_fin}.")
            return None

        # 2. Agrupar por estación y sumar las validaciones
        df_total = df.groupby('parada')[tipo_dia].sum().reset_index()
        df_total.rename(columns={tipo_dia: 'Total_Validaciones'}, inplace=True)

        # 3. Ordenar los resultados de forma descendente
        df_total = df_total.sort_values(by='Total_Validaciones', ascending=False)

        return df_total

    except sqlite3.OperationalError as e:
        print(f"Error en la base de datos: {e}")
        return None
    finally:
        if conn:
            conn.close()


if __name__ == "__main__":
    db_nombre = 'BASE_VALIDACIONES_01.db'

    print("Calculando el total de validaciones por estación para el pico de la tarde...")

    # Parámetros para el período de la tarde (18:00 a 19:00) en un día normal
    df_resultados = obtener_total_viajes_por_estacion(
        db_nombre,
        tipo_dia='Dia_Normal',
        hora_inicio='18:00',
        hora_fin='19:00'
    )

    if df_resultados is not None:
        print("\nTotal de viajes por estación (18:00 - 19:00):")
        print(df_resultados)

        # 4. Dividir el total de viajes entre 13
        df_resultados['Total_Validaciones_x_13'] = df_resultados['Total_Validaciones'] / 13

        # 5. Exportar los resultados a un archivo CSV
        nombre_archivo_salida = 'viajes_por_estacion_dividido_13.csv'
        df_resultados.to_csv(nombre_archivo_salida, index=False)

        print(f"\nResultados exportados a '{nombre_archivo_salida}'.")
        print(df_resultados)