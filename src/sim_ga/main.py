import m01_simulador as simulador_eventos
import m04_ga as ga
import c01_cargador as cargador

import matplotlib.pyplot as plt

TIEMPO_SIMULACION = 12600  # 3.5 Horas
POBLACION = 30                  # Individuos por generación
GENERACIONES = 50

def genera_datos_prueba():
    """ Carga un set de datos de juguete para probar el simulador. """
    paquete_rutas = {
        'Ruta_01': ['0', '2'],  # Expreso
        'Ruta_02': ['2', '3'],  # Regular
        'Ruta_03': ['3', '4']  # Regular
    }

    config_estaciones = {
        '0': {'nombre': 'Naranjal', 'capacidad_max': 500, 'andenesNS': 1, 'andenesSN': 1},
        '1': {'nombre': 'Izaguirre', 'capacidad_max': 200, 'andenesNS': 1, 'andenesSN': 1},
        '2': {'nombre': 'Tomás Valle', 'capacidad_max': 300, 'andenesNS': 2, 'andenesSN': 1},
        '3': {'nombre': 'UNI', 'capacidad_max': 200, 'andenesNS': 1, 'andenesSN': 1},
        '4': {'nombre': 'Estación Central', 'capacidad_max': 600, 'andenesNS': 1, 'andenesSN': 1}
    }

    matriz_od = {
        '0': {'4': 1.0},
        '1': {'4': 1.0},
        '2': {'4': 1.0},
        '3': {'4': 1.0},
        '4': {'1': 1.0},
    }

    config_buses = {
        'Ruta_01': {'capacidad': 100, 'frecuencia_s': 30},  # 1 cada 1 min
        'Ruta_02': {'capacidad': 100, 'frecuencia_s': 30},  # 1 cada 3 min
    }

    tiempos_viaje = {
        ('0', '1'): 120, ('1', '2'): 120, ('2', '3'): 120, ('3', '4'): 120,
        ('0', '2'): 240, ('2', '4'): 240, ('0', '4'):120
    }

    validaciones = []
    TIEMPO_SIMULACION = 600  # 1 hora
    for t in range(0, TIEMPO_SIMULACION, 600):
        validaciones.append((t+1, '0', 30))  # 10 personas en A
        validaciones.append((t+1, '1', 20))  # 05 personas en B
        validaciones.append((t+1, '2', 50))  # 03 personas en C

    return paquete_rutas, config_estaciones, matriz_od, config_buses, tiempos_viaje, validaciones, TIEMPO_SIMULACION

def cargar_datos_prueba():
    config_estaciones = cargador.cargar_config_estaciones(r'../20. CSV/tst01_caracteristicas_estaciones_rdx.csv')
    matriz_od = cargador.cargar_matriz_od(r'../20. CSV/tst01_rel_matriz_od_rdx.csv')
    config_buses = cargador.cargar_config_buses('../20. CSV/tst01_buses_rdx.csv')
    tiempos_viaje = cargador.cargar_tiempos_viaje('../20. CSV/tst01_tiempos_rdx.csv')
    validaciones = cargador.cargar_validaciones('../20. CSV/tst01_validaciones_rdx.csv', True)
    paquete_rutas = cargador.cargar_rutas_base('../20. CSV/tst01_rutas_rdx.csv')

    return paquete_rutas, config_estaciones, matriz_od, config_buses, tiempos_viaje, validaciones

def cargar_datos_reales():
    config_estaciones = cargador.cargar_config_estaciones(r'../20. CSV/sim_caracteristicas_estaciones.csv')
    matriz_od = cargador.cargar_matriz_od(r'../20. CSV/sim_rel_matriz_od.csv')
    config_buses = cargador.cargar_config_buses('../20. CSV/sim_buses.csv')
    tiempos_viaje = cargador.cargar_tiempos_viaje('../20. CSV/sim_tiempos.csv')
    validaciones = cargador.cargar_validaciones('../01. PREPROCESAMIENTO/BASE_VALIDACIONES_01.db', False)
    paquete_rutas = cargador.cargar_rutas_base('../20. CSV/sim_rutas.csv')

    return paquete_rutas, config_estaciones, matriz_od, config_buses, tiempos_viaje, validaciones

def main():
    print("Cargando datos de prueba...")
    # Probar un solo paquete de rutas para verificar que el simulador funciona
        #paquete_inicial, cfg_est, od, cfg_bus, t_viaje, valid, t_sim = genera_datos_prueba()
        #paquete_inicial, cfg_est, od, cfg_bus, t_viaje, valid = cargar_datos_prueba()
    paquete_inicial, cfg_est, od, cfg_bus, t_viaje, valid = cargar_datos_reales()


    # =========================================================================
    print("\n" + "=" * 50)
    print("--- EVALUANDO SITUACIÓN ACTUAL (LÍNEA BASE) ---")
    print("=" * 50)
    simulacion_base = simulador_eventos.Simulador(paquete_inicial, cfg_est, od, cfg_bus, t_viaje, True)
    simulacion_base.cargar_eventos_validaciones(valid)
    simulacion_base.cargar_eventos_salida_buses(TIEMPO_SIMULACION)

    #CORRER EL SIMULADOR
    fitness_base = simulacion_base.run(TIEMPO_SIMULACION)
    print(f"Fitness del paquete inicial: {fitness_base}")
    simulacion_base.imprimir_reporte_aglomeracion()
'''
    # =========================================================================
    # 2. Instanciamos el GA
    optimizador = ga.AlgoritmoGenetico(
        tamano_poblacion=POBLACION,
        genes_rutas=list(cfg_bus.keys()),
        limites_frecuencia=(60, 900),
        paquete_rutas=paquete_inicial,
        cfg_est=cfg_est,
        od=od,
        cfg_bus_base=cfg_bus,
        t_viaje=t_viaje,
        validaciones=valid,
        t_simulacion=int(TIEMPO_SIMULACION)
    )

    # 3. ¡CORRER GA!
    mejor_solucion, historial = optimizador.ejecutar(GENERACIONES)

    # --- RESULTADOS ---

    # Gráfico
    plt.figure(figsize=(10, 6))

    # Dibujamos la línea base como referencia
    plt.axhline(y=fitness_base, color='r', linestyle='--', label='Línea Base (Actual)')

    plt.plot(historial, marker='o', linestyle='-', color='b', label='Evolución GA')
    plt.title('Mejora de la Aglomeración (Fitness) por Generación')
    plt.xlabel('Generación')
    plt.ylabel('Nivel de Colapso (Menor es Mejor)')
    plt.legend()
    plt.grid(True)
    plt.savefig('grafico_evolucion.png')
    print("\n[VITAL] Gráfico guardado como 'grafico_evolucion.png'")

    # Archivo de Frecuencias
    with open('frecuencias_optimas.txt', 'w') as f:
        f.write("RutaID,Frecuencia(s),Frecuencia(min)\n")
        for ruta, freq in mejor_solucion.items():
            mins = freq / 60
            f.write(f"{ruta},{freq},{mins:.1f}\n")
    print("[VITAL] Frecuencias guardadas en 'frecuencias_optimas.txt'")

    # Comparación final en consola
    print("\n" + "=" * 50)
    print(f"RESUMEN FINAL:")
    print(f"Situación Inicial: {fitness_base:.2f}")
    print(f"Situación Optimizada: {historial[-1]:.2f}")
    mejora = ((fitness_base - historial[-1]) / fitness_base) * 100
    print(f"MEJORA TOTAL: {mejora:.2f}%")
    print("=" * 50)'''

if __name__ == "__main__":
    main()