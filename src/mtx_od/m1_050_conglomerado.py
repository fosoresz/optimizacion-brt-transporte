#Crear las tablas juntando los viajes en intervalos
#de tiempo (15 minutos) según el tipo de día y
#generando un csv de salida de las tablas (6 tablas:
# 2 periodos de tiempo de 3 tipos de día)

import sqlite3
import pandas as pd



def generar_flujo_mediana_tabla_sql(db_nombre, nombre_tabla_origen, intervalo_minutos=10, grupo_dias=1):
    """
    Calcula el flujo de validaciones por estación, agrupado por un intervalo de tiempo y
    filtrado por un grupo de días, usando la MEDIANA de las validaciones, y guarda el
    resultado en una nueva tabla SQL.

    Args:
        db_nombre (str): Nombre del archivo de la base de datos SQLite.
        nombre_tabla_origen (str): Nombre de la tabla de origen (ej. 'validaciones_E01').
        intervalo_minutos (int): Intervalo de tiempo para agrupar (ej. 10 para 10 minutos).
        grupo_dias (int): Grupo de días a analizar:
                          1 = Lunes a Viernes (0, 1, 2, 3, 4 en Pandas)
                          2 = Sabado (5 en Pandas)
                          3 = Domingo (6 en Pandas)
    """
    conn = None
    try:
        conn = sqlite3.connect(db_nombre)

        # 1. Leer los datos de la tabla de origen
        # Asumimos que cada fila en la tabla de origen es una validación.
        df = pd.read_sql_query(f'SELECT * FROM "{nombre_tabla_origen}"', conn)

        if df.empty:
            print(
                f"ERROR: La tabla '{nombre_tabla_origen}' está vacía o no existe. No se puede generar la tabla de flujo.")
            return

        # 2. Convertir a datetime y definir el día de la semana (0=Lunes, 6=Domingo)
        df['fecha_hora'] = pd.to_datetime(df['fecha_hora'])
        df['dia_semana_pandas'] = df['fecha_hora'].dt.dayofweek  # 0=Lunes, 6=Domingo

        # 3. Filtrar por Grupo de Días
        if grupo_dias == 1:  # Lunes a Viernes
            dias_a_filtrar = [0, 1, 2, 3, 4]
            nombre_grupo = "Días Laborables (Lun-Vie)"
            sufijo_tabla = "G1"
        elif grupo_dias == 2:  # Sábado
            dias_a_filtrar = [5]
            nombre_grupo = "Sábado"
            sufijo_tabla = "G2"
        elif grupo_dias == 3:  # Domingo
            dias_a_filtrar = [6]
            nombre_grupo = "Domingo"
            sufijo_tabla = "G3"
        else:
            print("ERROR: El parámetro grupo_dias debe ser 1 (Lun-Vie), 2 (Sáb) o 3 (Dom).")
            return

        # FILTRADO Y CREACIÓN DE COPIA EXPLÍCITA (Soluciona SettingWithCopyWarning)
        df_filtrado = df[df['dia_semana_pandas'].isin(dias_a_filtrar)].copy()

        if df_filtrado.empty:
            print(
                f"ERROR: No se encontraron datos para el Grupo {grupo_dias} ({nombre_grupo}) en la tabla '{nombre_tabla_origen}'.")
            return

        # 4. Crear la columna de intervalo de tiempo
        freq_str = f'{intervalo_minutos}min'
        df_filtrado['hora_intervalo'] = df_filtrado['fecha_hora'].dt.floor(freq_str).dt.strftime('%H:%M')

        # 5. Agrupar por DÍA, intervalo de HORA y PARADA y CONTAR LAS FILAS (validaciones)
        # Se usa .size() para contar las filas de registros brutos.
        print("INFO: Contando filas (validaciones) por día, intervalo y parada...")

        df_agrupado_diario = df_filtrado.groupby([
            df_filtrado['fecha_hora'].dt.date.rename('fecha'),  # Agrupamos por día específico
            'hora_intervalo',
            'nombre_parada'
        ]).size().reset_index(name='validaciones_diarias_sumadas')  # .size() cuenta las filas/validaciones

        # 6. Calcular la MEDIANA de esas sumas diarias
        df_mediana = df_agrupado_diario.groupby([
            'hora_intervalo',
            'nombre_parada'
        ])['validaciones_diarias_sumadas'].median().reset_index(name='mediana_validaciones')

        # 7. Pivotear la tabla para que las estaciones sean las columnas
        df_pivot = df_mediana.pivot_table(
            index='hora_intervalo',
            columns='nombre_parada',
            values='mediana_validaciones',
            fill_value=0
        )

        # 8. Ordenar el índice de tiempo
        df_pivot = df_pivot.sort_index()

        # 9. Guardar el resultado pivoteado en una nueva tabla SQL
        nombre_tabla_destino = f"flujo_mediana_{nombre_tabla_origen}_{sufijo_tabla}_{intervalo_minutos}min"

        print(f"Guardando el flujo mediano en la tabla SQL: '{nombre_tabla_destino}'...")

        # Para que 'hora_intervalo' sea una columna y no el índice en SQL
        df_pivot_export = df_pivot.reset_index()
        df_pivot_export.to_sql(nombre_tabla_destino, conn, if_exists='replace', index=False)

        print(f"Tabla '{nombre_tabla_destino}' creada exitosamente en la base de datos.")
        print(f"Flujo MEDIANO calculado para el grupo: {nombre_grupo}, con intervalo de {intervalo_minutos} minutos.")

        # Opcional: imprimir las primeras filas de la tabla generada para visualización
        df_final = pd.read_sql_query(f'SELECT * FROM "{nombre_tabla_destino}" LIMIT 10', conn)
        print("\nPrimeras 10 filas de la nueva tabla SQL:")
        print(df_final)

    except sqlite3.OperationalError as e:
        print(
            f"Error en la base de datos: {e}. Asegúrate de que la tabla '{nombre_tabla_origen}' existe y las columnas son correctas.")
    except Exception as e:
        print(f"Ocurrió un error inesperado durante el procesamiento: {e}")
    finally:
        if conn:
            conn.close()


def exportar_tabla_a_csv(db_nombre, nombre_tabla_sql, nombre_archivo_csv):
    """
    Lee una tabla completa de la base de datos SQLite y la exporta a un archivo CSV.

    Args:
        db_nombre (str): Nombre del archivo de la base de datos SQLite.
        nombre_tabla_sql (str): Nombre de la tabla SQL a exportar (ej. 'flujo_mediana_validaciones_E01_G1_15min').
        nombre_archivo_csv (str): Nombre del archivo CSV de salida (ej. 'flujo_laborales_E01.csv').
    """
    conn = None
    try:
        conn = sqlite3.connect(db_nombre)

        print(f"\nLeyendo la tabla SQL '{nombre_tabla_sql}' para exportar a CSV...")

        # Leer la tabla completa en un DataFrame de Pandas
        df_exportar = pd.read_sql_query(f'SELECT * FROM "{nombre_tabla_sql}"', conn)

        if df_exportar.empty:
            print(f"ADVERTENCIA: La tabla '{nombre_tabla_sql}' está vacía. No se creó el archivo CSV.")
            return

        # Exportar el DataFrame a CSV
        df_exportar.to_csv(nombre_archivo_csv, index=False, decimal='.')

        print(f"¡Éxito! Archivo CSV guardado como '{nombre_archivo_csv}' en la misma carpeta del script.")

    except sqlite3.OperationalError as e:
        print(f"ERROR al exportar: La tabla '{nombre_tabla_sql}' no existe en la base de datos. {e}")
    except Exception as e:
        print(f"Ocurrió un error inesperado durante la exportación a CSV: {e}")
    finally:
        if conn:
            conn.close()

# Ejemplo de uso (simulando que las tablas E01 existen)
if __name__ == "__main__":
    db_nombre = 'BASE_VALIDACIONES_01.db'

    # --------------------------------------------------------------------------
    """# --- 1.2 Generar la tabla para Grupos de Días ---
    for i in range (2,4):
        tabla_a_analizar = 'validaciones_E01'
        intervalo_t0 = 15
        grupo_g1 = i
        generar_flujo_mediana_tabla_sql(
            db_nombre,
            nombre_tabla_origen=tabla_a_analizar,
            intervalo_minutos=intervalo_t0,
            grupo_dias=grupo_g1
    )
    for i in range(1,4):
        tabla_a_analizar = 'validaciones_E02'
        intervalo_t0 = 15
        grupo_g1 = i
        generar_flujo_mediana_tabla_sql(
            db_nombre,
            nombre_tabla_origen=tabla_a_analizar,
            intervalo_minutos=intervalo_t0,
            grupo_dias=grupo_g1
    )"""

    exportar_tabla_a_csv(db_nombre, "flujo_mediana_validaciones_E02_G1_15min", "validaciones_E02_G1_15min.csv")