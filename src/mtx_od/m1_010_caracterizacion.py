#Determinar cuantas columnas tiene cada archivo, luego filtrar las que difieran para corregir manualmente.

import pandas as pd
import os

outFile = open(r'..\30. OUTPUTS\m1_010_caracterizacion.csv', "w+")
rutas_carpetas = [r'..\00. RAW/2024_09',
                  r'..\00. RAW/2024_10',
                  r'..\00. RAW/2024_11',
                  r'..\00. RAW/2025_12',
                  r'..\00. RAW/2025_01',
                  r'..\00. RAW/2025_02',
                  r'..\00. RAW/2025_03',
                  r'..\00. RAW/2025_04',
                  r'..\00. RAW/2025_05']

for ruta_carpeta in rutas_carpetas:
    for nombre_archivo in os.listdir(ruta_carpeta):
        ruta_completa = ""
        if nombre_archivo.endswith('.xlsx'):
            ruta_completa = os.path.join(ruta_carpeta, nombre_archivo)
            print(f"  > Leyendo archivo: {nombre_archivo}")

            diccionario_hojas = pd.read_excel(ruta_completa, sheet_name=None, header=None)
            num_hojas = 0
            fila_control = ""

            for nombre_hoja, df_hoja in diccionario_hojas.items():
                df_temporal = df_hoja.iloc[3:].copy()

                primera_fila_valida_idx = df_temporal.first_valid_index()

                if primera_fila_valida_idx is None:
                    continue  # Si la hoja está vacía, la omitimos

                encabezados = df_temporal.loc[primera_fila_valida_idx]
                df_limpio = df_temporal.loc[primera_fila_valida_idx + 1:].copy()
                df_limpio.columns = encabezados
                df_limpio.dropna(how='all', inplace=True)

                columnas = df_limpio.columns.tolist()
                columnas.remove(columnas[0])

                fila_control += str(len(columnas)) + ","
                num_hojas += 1

            text_out = f"{nombre_archivo[:10]},{num_hojas},{fila_control[:-1]}"
            salida_txt = text_out + "\n"
            print(salida_txt)
            outFile.write(salida_txt)

outFile.close()