#Realizacion de los gráficos para observar
#donde se encuentran los picos de manera aproximada


import sqlite3
import matplotlib.pyplot as plt
import pandas as pd


def obtener_datos_flujo(db_nombre):
    """
    Se conecta a la base de datos y obtiene el flujo promedio
    de la tabla pre-calculada 'validaciones_5_min'.
    """
    conn = None
    try:
        conn = sqlite3.connect(db_nombre)
        cursor = conn.cursor()

        # ¡Esta es la consulta simple!
        sql_query = "SELECT * FROM validaciones_tiempo ORDER BY hora_5min;"

        cursor.execute(sql_query)
        resultados = cursor.fetchall()
        return resultados
    except sqlite3.OperationalError as e:
        print(f"Error en la base de datos: {e}")
        return None
    finally:
        if conn:
            conn.close()


def generar_grafico_flujo_comparativo(datos):
    """
    Genera un gráfico de barras comparativo del flujo por tipo de día.
    """
    if not datos:
        print("No se encontraron datos para graficar.")
        return

    horas = [fila[0] for fila in datos]
    flujo_normal = [fila[1] for fila in datos]
    flujo_sabado = [fila[2] for fila in datos]
    flujo_domingo = [fila[3] for fila in datos]

    # Crear una figura con 3 subplots para comparar los días
    fig, (ax1, ax2, ax3) = plt.subplots(3, 1, figsize=(15, 12), sharex=False, sharey=True)
    fig.suptitle('Flujo Promedio de Validaciones por Tipo de Día', fontsize=16)

    # Gráfico de Día Normal
    ax1.bar(horas, flujo_normal, color='steelblue', label='Día Normal (L-V)')
    ax1.set_ylabel('Validaciones Promedio')
    ax1.set_title('Día Normal (Lunes-Viernes)')
    ax1.grid(axis='y', linestyle='--')

    # Gráfico de Sábado
    ax2.bar(horas, flujo_sabado, color='orange', label='Sábado')
    ax2.set_ylabel('Validaciones Promedio')
    ax2.set_title('Sábado')
    ax2.grid(axis='y', linestyle='--')

    # Gráfico de Domingo
    ax3.bar(horas, flujo_domingo, color='red', label='Domingo')
    ax3.set_xlabel('Hora del Día')
    ax3.set_ylabel('Validaciones Promedio')
    ax3.set_title('Domingo')
    ax3.grid(axis='y', linestyle='--')

    # --- Solución para el Eje X ---
    # Generar una lista de etiquetas de horas perfectas, cada 30 minutos
    tick_labels = [f'{h:02d}:{m:02d}' for h in range(24) for m in range(0, 60, 30)]

    # Establecer la posición de las etiquetas
    tick_positions = [horas.index(label) if label in horas else None for label in tick_labels]

    # Eliminar los 'None' si no se encuentra la etiqueta
    final_positions = [pos for pos in tick_positions if pos is not None]
    final_labels = [tick_labels[i] for i, pos in enumerate(tick_positions) if pos is not None]
    #final_labels = tick_labels

    # Aplicar los ticks y etiquetas perfectos a los ejes
    ax1.set_xticks(final_positions)
    ax1.set_xticklabels(final_labels, rotation=90, ha='center')
    ax2.set_xticks(final_positions)
    ax2.set_xticklabels(final_labels, rotation=90, ha='center')
    ax3.set_xticks(final_positions)
    ax3.set_xticklabels(final_labels, rotation=90, ha='center')

    # -- Fin de la solución --

    plt.tight_layout(rect=[0, 0.03, 1, 0.95])
    plt.show()


def generar_grafico_apilado_estaciones(db_nombre, tipo_dia='Dia_Normal', hora_inicio='00:00', hora_fin='23:59'):
    """
    Genera un gráfico de barras apiladas mostrando la contribución de las 10 estaciones
    principales, agrupando el resto y asignando colores personalizados para un rango de tiempo específico.
    """

    estaciones = 20

    conn = None
    try:
        conn = sqlite3.connect(db_nombre)
        # Leer los datos directamente a un DataFrame de pandas
        df = pd.read_sql_query(f"SELECT hora_5min, parada, {tipo_dia} FROM flujo_estaciones_manana ORDER BY hora_5min;",
                               conn)

        # --- Lógica de filtrado por rango de tiempo ---
        df = df[(df['hora_5min'] >= hora_inicio) & (df['hora_5min'] <= hora_fin)]
        # --- Fin de la lógica de filtrado ---

        # Transformar los datos para que cada estación sea una columna
        df_pivot = df.pivot_table(index='hora_5min', columns='parada', values=tipo_dia, aggfunc='sum')

        # Eliminar las columnas que no tienen flujo para el tipo de día seleccionado
        df_pivot = df_pivot.fillna(0)
        df_pivot = df_pivot.loc[:, (df_pivot != 0).any(axis=0)]

        # --- Lógica para agrupar las estaciones ---
        # 1. Identificar las top estaciones (puedes ajustar el número)
        top_estaciones = df_pivot.sum().nlargest(estaciones).index

        # 2. Sumar el flujo de todas las demás estaciones en una nueva columna
        otras_estaciones = df_pivot.columns.difference(top_estaciones)
        df_pivot['Estaciones Varias'] = df_pivot[otras_estaciones].sum(axis=1)

        # 3. Mantener solo las top estaciones y la nueva columna
        df_pivot_top = df_pivot[list(top_estaciones) + ['Estaciones Varias']]

        # --- Fin de la lógica de agrupación ---

        # --- Lógica para asignar colores ---
        colores = plt.cm.tab20(range(len(top_estaciones)))
        dict_colores = dict(zip(top_estaciones, colores))
        dict_colores['Estaciones Varias'] = 'black'
        lista_colores_a_usar = [dict_colores[estacion] for estacion in df_pivot_top.columns]
        # --- Fin de la lógica de colores ---

        # Definir la frecuencia deseada para los ticks (ej. cada 30 minutos)
        frecuencia_minutos = 30
        horas_completas = list(df_pivot_top.index)
        tick_indices = [i for i, hora in enumerate(horas_completas) if
                        int(hora.split(':')[1]) % frecuencia_minutos == 0 or hora == hora_inicio or hora == hora_fin]
        tick_labels = [horas_completas[i] for i in tick_indices]

        # Crear el gráfico de barras apiladas
        df_pivot_top.plot(kind='bar', stacked=True, figsize=(20, 10), color=lista_colores_a_usar)
        plt.title(
            f'Contribución de Estaciones al Flujo en un {tipo_dia.replace("_", " ")} ({hora_inicio} - {hora_fin})',
            fontsize=16)
        plt.xlabel('Hora del Día')
        plt.ylabel('Validaciones Promedio')

        # Aplicar las etiquetas y posiciones de los ticks
        plt.xticks(tick_indices, tick_labels, rotation=90, ha='center')

        plt.legend(title='Estación', bbox_to_anchor=(1.05, 1), loc='upper left')
        plt.tight_layout()
        plt.show()

    except sqlite3.OperationalError as e:
        print(f"Error en la base de datos: {e}")
    finally:
        if conn:
            conn.close()

if __name__ == "__main__":
    db_nombre = 'BASE_VALIDACIONES_01.db'

    print("Obteniendo datos de flujo de validaciones...")
    datos_flujo = obtener_datos_flujo(db_nombre)

    if datos_flujo:
        generar_grafico_flujo_comparativo(datos_flujo)
        generar_grafico_apilado_estaciones(db_nombre, tipo_dia='Dia_Normal', hora_inicio='06:30', hora_fin='08:00')
        #generar_grafico_apilado_estaciones(db_nombre, tipo_dia='Dia_Normal', hora_inicio='18:00', hora_fin='19:00')

        #generar_grafico_apilado_estaciones(db_nombre, tipo_dia='Sabado', hora_inicio='06:30', hora_fin='08:00')
        #generar_grafico_apilado_estaciones(db_nombre, tipo_dia='Domingo', hora_inicio='06:30', hora_fin='08:00')
    else:
        print(
            "No se pudieron obtener los datos o la consulta falló. Asegúrate de que la tabla 'validaciones_5_min' existe en tu base de datos.")