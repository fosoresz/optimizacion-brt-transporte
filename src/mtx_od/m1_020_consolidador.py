#Generar la base de datos ".db" una vez
#caracterizados los datos y corregidos a mano

import pandas as pd
import os
import sqlite3
from datetime import datetime

# --- CONFIGURACIÓN ---
rutas_carpetas = [r'..\00. RAW/2024_09',
                  r'..\00. RAW/2024_10',
                  r'..\00. RAW/2024_11',
                  r'..\00. RAW/2025_12',
                  r'..\00. RAW/2025_01',
                  r'..\00. RAW/2025_02',
                  r'..\00. RAW/2025_03',
                  r'..\00. RAW/2025_04',
                  r'..\00. RAW/2025_05']
db_nombre = 'validaciones_mensuales.db'
filas_a_saltar = 3
hojas_saltadas = ""

# --- PROCESAMIENTO ---
print("---")
print(f"Conectándose a la base de datos: {db_nombre}")
conn = sqlite3.connect(db_nombre)
lista_df_completo = []

for ruta_carpeta in rutas_carpetas:
    for nombre_archivo in os.listdir(ruta_carpeta):
        if nombre_archivo.endswith('.xlsx'):
            ruta_completa = os.path.join(ruta_carpeta, nombre_archivo)
            print(f"  > Procesando archivo: {nombre_archivo}")

            try:
                diccionario_hojas = pd.read_excel(ruta_completa, sheet_name=None, header=None)

                for nombre_hoja, df_hoja in diccionario_hojas.items():
                    print(f"    > Leyendo hoja: {nombre_hoja}")
                    print(f"    Tiene {df_hoja.shape[1]} columnas...")
                    if df_hoja.shape[1] > 9:
                        print(f"Saltando hoja {nombre_hoja} - {nombre_archivo}")
                        hojas_saltadas += f"[{nombre_hoja}]" + " " +nombre_archivo + "\n"
                        continue

                    df_temporal = df_hoja.iloc[filas_a_saltar:].copy()
                    if df_temporal.empty:
                        print("      - Hoja vacía, saltando...")
                        continue

                    primera_fila_valida_idx = df_temporal.first_valid_index()
                    if primera_fila_valida_idx is None:
                        print("      - No se encontraron datos válidos en la hoja, saltando...")
                        continue

                    encabezados = df_temporal.loc[primera_fila_valida_idx]
                    df_limpio = df_temporal.loc[primera_fila_valida_idx + 1:].copy()
                    df_limpio.columns = encabezados
                    df_limpio.dropna(how='all', inplace=True)

                    if df_limpio.empty:
                        print("      - Hoja limpia está vacía después de la limpieza, saltando.")
                        continue

                    # --- Lógica de unificación de Fecha y Hora más robusta ---
                    if 'Fecha' in df_limpio.columns and 'Hora' in df_limpio.columns:
                        try:
                            # Convertir la columna de Fecha
                            df_limpio['Fecha'] = pd.to_datetime(
                                df_limpio['Fecha'], format='%d/%m/%y', errors='coerce'
                            )
                            # Convertir la columna de Hora
                            df_limpio['Hora'] = pd.to_datetime(
                                df_limpio['Hora'], format='%H:%M:%S', errors='coerce'
                            )

                            # Unir las columnas de fecha y hora
                            df_limpio['fecha_hora'] = df_limpio['Fecha'].dt.date.astype(str) + ' ' + df_limpio[
                                'Hora'].dt.time.astype(str)
                            df_limpio['fecha_hora'] = pd.to_datetime(df_limpio['fecha_hora'], errors='coerce')

                            df_limpio.drop(['Fecha', 'Hora'], axis=1, inplace=True)
                        except Exception as e:
                            print(f"      - Error al convertir y unir fecha y hora: {e}")
                            print("      - Saltando la combinación de fecha y hora para esta hoja.")
                            df_limpio['fecha_hora'] = pd.NaT
                    else:
                        print("      - Las columnas 'Fecha' o 'Hora' no existen. No se puede combinar.")
                        df_limpio['fecha_hora'] = pd.NaT

                    # Sigue el resto del código
                    print(f"      - Se encontraron {len(df_limpio)} filas válidas.")
                    lista_df_completo.append(df_limpio.copy())

                    if 'fecha_hora' in df_limpio.columns:
                        df_limpio.dropna(subset=['fecha_hora'], inplace=True)

                        if not df_limpio.empty:
                            mes_anio = df_limpio['fecha_hora'].dt.strftime('%Y_%m').iloc[0]
                            tabla_nombre = f'registros_validaciones_{mes_anio}'
                            print(f"      - Guardando en tabla: {tabla_nombre}")
                            hojas_saltadas += f"{mes_anio} : [{nombre_hoja}]" + " " + nombre_archivo + "\n"
                            df_limpio.to_sql(tabla_nombre, conn, if_exists='append', index=False)
                        else:
                            print("      - No hay fechas válidas, saltando la inserción en SQL.")
                    else:
                        print("      - La columna 'fecha_hora' no se pudo crear. No se guardarán datos en SQL.")

            except Exception as e:
                print(f"Error al procesar el archivo {nombre_archivo}: {e}")

conn.close()

hojas_dat = open("hojas.txt", "r+")
hojas_dat.write(hojas_saltadas)
hojas_dat.close()

print("---")
print("¡Todos los archivos han sido procesados y guardados en tablas mensuales en la base de datos!")
print("---")