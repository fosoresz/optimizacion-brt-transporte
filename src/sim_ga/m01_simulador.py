import heapq
import time

from m03_bus import *
from m02_estacion import *

EVENT_PRIORITIES = {
    'SALIDA_BUS_TRAMO': 0, # <-- La más alta (libera recursos)
    'LLEGADA_BUS': 1,
    'SALIDA_BUS_INICIAL': 1,
    'VALIDACION': 2 # <-- La más baja
}

def seg_a_hms(segundos):
    """ Convierte segundos a formato HH:MM:SS para facilitar lectura """
    h = int(segundos // 3600)
    m = int((segundos % 3600) // 60)
    s = int(segundos % 60)
    return f"{h:02d}:{m:02d}:{s:02d}"

class Simulador:
    """
    Motor de Simulación de Eventos Discretos (DES).
    Maneja la cola de eventos y el estado del sistema.
    """

    def __init__(self, paquete_rutas, config_estaciones, matriz_od, config_buses, tiempos_viaje, debug_mode):
        self.tiempo_actual = 0
        self.cola_eventos = []  # heapq (priority queue)
        self.event_counter = 0  # <<< --- [MODIFICACIÓN 1] Añadir contador

        # --- ACTIVAR / DESACTIVAR REPORTES ---
        self.debug_mode = debug_mode

        # --- Configuración del "Cromosoma" ---
        self.paquete_rutas = paquete_rutas  # {'Ruta_01': ['A', 'C', 'F'], ...}
        self.matriz_od = matriz_od  # {'A': {'F': 0.4, 'M': 0.6}, ...}
        self.config_buses = config_buses  # {'Ruta_01': {'capacidad': 150, 'frecuencia_s': 180}, ...}
        self.tiempos_viaje = tiempos_viaje  # {('A', 'B'): 120, ('B', 'C'): 90, ...} (en segundos)

        # --- Estado del Sistema ---
        self.estaciones = {
            id_est: Estacion(id_est, data['nombre'], data['capacidad_max'], data['andenesNS'], data['andenesSN'] )
            for id_est, data in config_estaciones.items()
        }
        self.buses = {}  # Se llenará dinámicamente

        self._validar_consistencia_datos()


        # --- Optimización de Velocidad (PRE-CÁLCULO) ---
        print("Pre-calculando mapa de viajes...")
        # self.mapa_viajes[origen][destino] -> ('TIPO', 'RUTA_ID', 'BAJADA_EN')
        # TIPO = 'DIRECTO', 'TRANSBORDO', 'INACCESIBLE'
        self.mapa_viajes = self._precalcular_mapa_viajes(paquete_rutas)
        print("Pre-cálculo finalizado.")

        # --- Métricas de Fitness ---
        self.max_aglomeracion_por_estacion = defaultdict(float)
        self.tiempos_de_viaje_completados = []  # (timestamp, duracion)
        self.log_atrapados = []

    # ------------------------------------------------------------------
    # --- 1. PRE-CÁLCULO (La "Inteligencia" del Simulador) ---
    # ------------------------------------------------------------------

    def _validar_consistencia_datos(self):
        """
        Verifica que los IDs en la Matriz OD y las Rutas existan en las Estaciones.
        Esto previene el error de 'buses vacíos' por IDs incorrectos.
        """
        ids_estaciones = set(self.estaciones.keys())
        errores = 0

        # 1. Verificar Rutas
        for ruta, paradas in self.paquete_rutas.items():
            for p in paradas:
                if p not in ids_estaciones:
                    print(f"Error FATAL: La ruta {ruta} tiene una parada '{p}' que no existe en config_estaciones.")
                    errores += 1

        # 2. Verificar Matriz OD (Destinos)
        for origen, destinos in self.matriz_od.items():
            if origen not in ids_estaciones:
                # Warning suave, puede ser gente entrando de una estación externa al sistema
                pass
            for destino in destinos.keys():
                if destino not in ids_estaciones:
                    print(
                        f"Error CRÍTICO OD: Pasajeros en '{origen}' quieren ir a '{destino}', pero '{destino}' no es una estación válida.")
                    errores += 1

        if errores > 0:
            print("-" * 40)
            print(f"SE DETECTARON {errores} INCONSISTENCIAS DE IDs.")
            print("-" * 40)
            # Puedes descomentar la siguiente línea si quieres que pare obligatoriamente:
            raise ValueError("Inconsistencia de datos detectada.")
        else:
            print("TODO BIEN :)")

    def _precalcular_mapa_viajes(self, paquete_rutas):
        # Calcula el MEJOR plan de viaje (directo o N transbordos) para CUALQUIER
        # par Origen-Destino. Esta es la "inteligencia" que usarán los pasajeros.
        # Se ejecuta UNA VEZ por cromosoma (1 Paquete de rutas).

        MAX_TRANSBORDOS_PERMITIDOS = 2
        mapa_viajes = defaultdict(lambda: defaultdict(lambda: ('INACCESIBLE', [], None)))
        all_estaciones = self.estaciones.keys()

        # 0. Crear un lookup de qué rutas paran en qué estación
        rutas_en_estacion = defaultdict(list)
        for ruta_id, paradas in paquete_rutas.items():
            for parada in paradas:
                rutas_en_estacion[parada].append(ruta_id)

        # 1. Encontrar todos los viajes DIRECTOS (Capa 0)
        for ruta_id, paradas in paquete_rutas.items():
            for i in range(len(paradas)):
                for j in range(i + 1, len(paradas)):
                    origen = paradas[i]
                    destino = paradas[j]

                    plan_actual = mapa_viajes[origen][destino]
                    if plan_actual[0] == 'INACCESIBLE':
                        # Encontrado el primer plan directo
                        mapa_viajes[origen][destino] = ('DIRECTO', [ruta_id], destino)
                    elif plan_actual[0] == 'DIRECTO':
                        # Ya había un plan directo, AGREGAR esta ruta
                        mapa_viajes[origen][destino][1].append(ruta_id)

        # [Lógica de Transbordos Iterativa]
        # 2. Encontrar viajes con 1, 2, ..., N transbordos
        # Este bucle se repetirá MAX_TRANSBORDOS_PERMITIDOS veces (2 en este caso)
        # Cada iteración (k) encuentra un nivel más de transbordos

        # Usamos una bandera para saber si se encontraron nuevos viajes
        # Si en una pasada no se encuentra nada nuevo, paramos.
        se_encontraron_nuevos_viajes = True

        for k in range(MAX_TRANSBORDOS_PERMITIDOS):
            if not se_encontraron_nuevos_viajes:
                break  # Optimización: no hay más transbordos que encontrar

            # Switch para verificar cuando se encuentra un transbordo
            se_encontraron_nuevos_viajes = False

            for origen in all_estaciones:
                for destino in all_estaciones:
                    if origen == destino: continue

                    # Si ya tenemos un plan para este O/D, saltar.
                    # Esto asegura que prioricemos planes con MENOS transbordos
                    # (porque se encontraron en pasadas anteriores)
                    if mapa_viajes[origen][destino][0] != 'INACCESIBLE':
                        continue

                    # Buscar un nexo (estación de transbordo)
                    for nexo in all_estaciones:
                        if nexo == origen or nexo == destino: continue

                        # Plan para el primer tramo (O -> Nexo)
                        plan_tramo1 = mapa_viajes[origen][nexo]
                        # Plan para el segundo tramo (Nexo -> D)
                        plan_tramo2 = mapa_viajes[nexo][destino]

                        # --- Esta es la lógica clave ---
                        # ¿Podemos ir de Origen a Nexo DIRECTAMENTE?
                        # ¿Y podemos ir de Nexo a Destino DE ALGUNA FORMA?

                        if plan_tramo1[0] == 'DIRECTO' and plan_tramo2[0] != 'INACCESIBLE':
                            # ¡Tenemos un transbordo!
                            # El plan es: Tomar la ruta del plan_tramo1
                            # y bajarse en el 'nexo'.
                            # Lo que pase después (plan_tramo2) no nos importa
                            # al *subir* al primer bus.

                            rutas_tramo1 = plan_tramo1[1]
                            mapa_viajes[origen][destino] = ('TRANSBORDO', rutas_tramo1, nexo)

                            se_encontraron_nuevos_viajes = True

                            # Encontramos un nexo, pasamos al prox destino
                            break
                            # --- [FIN MODIFICACIÓN 2] ---

        return mapa_viajes

    # ------------------------------------------------------------------
    # --- 2. CARGA DE EVENTOS INICIALES ---
    # ------------------------------------------------------------------

    def programar_evento(self, timestamp, tipo, data):
        """ Añade un evento a la cola de prioridad. """
        # <<< --- [MODIFICACIÓN 2] Usar el contador ---
        self.event_counter += 1
        prioridad = EVENT_PRIORITIES.get(tipo, 99)
        evento = (timestamp, prioridad, self.event_counter, tipo, data)
        heapq.heappush(self.cola_eventos, evento)

    def cargar_eventos_validaciones(self, lista_validaciones):
        """
        Carga las validaciones instantáneas (datos reales) en la cola de eventos.
        Formato esperado: [(timestamp_s, id_estacion, cantidad), ...]
        """
        for timestamp, id_estacion, cantidad in lista_validaciones:
            if id_estacion in self.estaciones:
                data = {'estacion': id_estacion, 'cantidad': cantidad}
                self.programar_evento(timestamp, 'VALIDACION', data)

    def cargar_eventos_salida_buses(self, tiempo_simulacion_s):
        """
        Crea los eventos de 'SALIDA_BUS' iniciales según la frecuencia.
        """
        for ruta_id, config in self.config_buses.items():
            frecuencia_s = config['frecuencia_s']
            id_parada_inicial = self.paquete_rutas[ruta_id][0]

            for t in range(0, tiempo_simulacion_s, frecuencia_s):
                bus_id = f"{ruta_id}_Bus_{int(t / frecuencia_s)}"
                data = {'ruta_id': ruta_id, 'bus_id': bus_id, 'parada': id_parada_inicial}
                self.programar_evento(t, 'SALIDA_BUS_INICIAL', data)

    # ------------------------------------------------------------------
    # --- 3. MANEJADORES DE EVENTOS ---
    # ------------------------------------------------------------------

    def _manejar_validacion(self, data):
        """ Un pasajero (o grupo) valida su tarjeta en una estación. """
        id_est = data['estacion']
        cant = data['cantidad']
        est = self.estaciones[id_est]

        # Distribuir esta cantidad según la Matriz OD
        pasajeros_distribuidos = {}
        if id_est in self.matriz_od:
            for dest, prop in self.matriz_od[id_est].items():
                pasajeros_distribuidos[dest] = cant * prop

        #Saliendo de la condicional
        est.agregar_pasajeros(pasajeros_distribuidos)

        # Registrar métrica de aglomeración
        if est.pasajeros_en_estacion > self.max_aglomeracion_por_estacion[id_est]:
            self.max_aglomeracion_por_estacion[id_est] = est.pasajeros_en_estacion

    def _manejar_salida_bus_inicial(self, data):
        """ Un bus inicia su ruta desde la primera parada. """
        # Crear la instancia del bus
        bus = Bus(data['bus_id'], data['ruta_id'], self.paquete_rutas, self.config_buses[data['ruta_id']]['capacidad'])
        self.buses[bus.id] = bus

        # Programar su llegada a la *misma* estación (tiempo 0) para que
        # recoja pasajeros.
        data_llegada = {'bus_id': bus.id, 'id_estacion': data['parada']}
        self.programar_evento(self.tiempo_actual, 'LLEGADA_BUS', data_llegada)

    def _manejar_llegada_bus(self, data):
        """ Un bus llega a una estación. """
        bus = self.buses[data['bus_id']]
        est = self.estaciones[data['id_estacion']]

        #print(f"{self.tiempo_actual}: Bus {bus.id} llega a {est.id}")

        # Intentar ocupar un andén
        if est.intentar_ocupar_anden(bus):
            # Si hay espacio, procesar bajada/subida
            self._procesar_bus_en_anden(bus, est)
        else:
            # Si no, el bus se queda en cola_buses_esperando
            pass  # Se procesará cuando otro bus libere un andén

    def _procesar_bus_en_anden(self, bus, est):
        # Capturamos estado inicial para reportar 'deltas'
        ocupacion_inicial_bus = bus.ocupacion_actual

        # 1. Bajar pasajeros (destino o transbordo)
        pasajeros_en_transbordo = bus.bajar_pasajeros(est.id)

        # Si alguien bajó para transbordo, se añade a la cola de espera
        if pasajeros_en_transbordo:
            est.agregar_pasajeros(pasajeros_en_transbordo)
            # Actualizar métrica de aglomeración por si este transbordo
            # crea un nuevo pico.
            if est.pasajeros_en_estacion > self.max_aglomeracion_por_estacion[est.id]:
                self.max_aglomeracion_por_estacion[est.id] = est.pasajeros_en_estacion

        # Calculamos cuántos bajaron realmente comparando ocupación
        # (Ocupación bajó X cantidad, esa es la cantidad que se bajó)
        ocupacion_tras_bajada = bus.ocupacion_actual
        total_bajaron = ocupacion_inicial_bus - ocupacion_tras_bajada


        # 2. Subir pasajeros (lógica "inteligente" usando el mapa)
        cap_disponible = bus.get_capacidad_disponible()
        if cap_disponible > 0 and est.pasajeros_en_estacion > 0: #and est.pasajeros_en_estacion > 0 added
            # Iterar sobre las colas de espera en la estación
            # Usamos list() para poder modificar el dict mientras iteramos
            for dest_final, cant_esperando in list(est.cola_espera_por_destino.items()):
                a_tst = cant_esperando
                if cant_esperando <= 0: continue

                # Consultar el plan de viaje pre-calculado
                tipo, rutas_validas_plan, est_bajada = self.mapa_viajes[est.id][dest_final]

                # ¿Deben estos pasajeros tomar ESTE bus?
                # SÍ, si el plan es válido Y el bus actual
                # es una de las rutas válidas en el plan.
                if tipo != 'INACCESIBLE' and bus.ruta_id in rutas_validas_plan:
                    # ¡Sí! Suben.
                    cantidad_a_subir = min(cant_esperando, cap_disponible)

                    bus.subir_pasajeros(cantidad_a_subir, dest_final, est_bajada)

                    # Actualizar estado de la estación
                    est.cola_espera_por_destino[dest_final] -= cantidad_a_subir
                    est.pasajeros_en_estacion -= cantidad_a_subir

                    cap_disponible -= cantidad_a_subir
                    if cap_disponible == 0: break  # Bus lleno

        # Calculamos cuántos subieron comparando con el estado tras bajada
        total_subieron = bus.ocupacion_actual - ocupacion_tras_bajada

        # --- REPORTE VISUAL PARA TESIS ---
        if self.debug_mode:
            # Solo imprimimos si pasó algo (alguien subió o bajó) para no llenar de basura la pantalla
            # O si prefieres ver CADA parada, quita el 'if total_bajaron...'
            if total_bajaron > 0 or total_subieron > 0:
                print(f"[{seg_a_hms(self.tiempo_actual)}] 🚌 {bus.id:<15} en {est.nombre[:15]:<15} | "
                      f"🔻Baj: {total_bajaron:5.1f} | "
                      f"🔺Sub: {total_subieron:5.1f} | "
                      f"🚌 Ocup: {int(bus.ocupacion_actual)}/{bus.capacidad_max} | "
                      f"👥 Est.Espera: {int(est.pasajeros_en_estacion)}")

        # 3. Programar la SALIDA del bus
        tiempo_en_parada_s = 30  # Asumir segundos fijos, t_uso = 0.1875s/pax
        t_flujo = (total_bajaron + total_subieron) * 0.1875
        tiempo_salida = int(self.tiempo_actual + tiempo_en_parada_s + t_flujo)
        self.programar_evento(
            tiempo_salida,
            'SALIDA_BUS_TRAMO',
            {'bus_id': bus.id, 'id_estacion_actual': est.id, 'sentido_al_llegar':bus.sentido_actual}
        )

    def _manejar_salida_bus_tramo(self, data):
        """ Un bus sale de una estación hacia la siguiente. """
        bus = self.buses[data['bus_id']]
        est_actual = self.estaciones[data['id_estacion_actual']]
        sentido = data.get('sentido_al_llegar', 'NS')

        # 1. Liberar el andén
        bus_en_espera = est_actual.liberar_anden(sentido)

        if bus_en_espera:
            # Había un bus esperando, procesarlo AHORA
            #print(f"{self.tiempo_actual}: Bus {bus_en_espera.id} (de cola) atendiendo en {est_actual.id}")  # Debug

            est_actual.ocupar_anden_directo(sentido)
            self._procesar_bus_en_anden(bus_en_espera, est_actual)

        # 2. Encontrar próxima parada
        id_prox_parada = bus.get_proxima_parada(est_actual.id)

        if id_prox_parada:
            # 3. Calcular tiempo de viaje
            # (Asumimos que 'tiempos_viaje' tiene la clave)
            key_tramo = (est_actual.id, id_prox_parada)
            tiempo_tramo_s = self.tiempos_viaje.get(key_tramo, 300)  # Default 5 min

            # 4. Programar la LLEGADA a la próxima parada
            self.programar_evento(
                self.tiempo_actual + tiempo_tramo_s,
                'LLEGADA_BUS',
                {'bus_id': bus.id, 'id_estacion': id_prox_parada}
            )
        else:
            # Bus terminó su ruta, desaparece (o vuelve al patio)
            del self.buses[bus.id]

    # ------------------------------------------------------------------
    # --- 4. EJECUCIÓN ---
    # ------------------------------------------------------------------

    def run(self, tiempo_fin_simulacion):
        """ Ejecuta la simulación. """
        print(f"Iniciando simulación... Eventos en cola: {len(self.cola_eventos)}")
        start_time = time.time()

        while self.cola_eventos:
            # Obtener próximo evento
            # <<< --- [MODIFICACIÓN 3] Desempacar el contador (con _) ---
            timestamp, prioridad, _, tipo_evento, data = heapq.heappop(self.cola_eventos)

            if timestamp > tiempo_fin_simulacion:
                break  # Fin de la simulación

            self.tiempo_actual = timestamp

            # Dispatch (enviar al manejador correcto)
            if tipo_evento == 'VALIDACION':
                self._manejar_validacion(data)
            elif tipo_evento == 'SALIDA_BUS_INICIAL':
                self._manejar_salida_bus_inicial(data)
            elif tipo_evento == 'LLEGADA_BUS':
                self._manejar_llegada_bus(data)
            elif tipo_evento == 'SALIDA_BUS_TRAMO':
                self._manejar_salida_bus_tramo(data)

        end_time = time.time()
        print(f"Simulación finalizada en {end_time - start_time:.2f} segundos.")

        return self.calcular_fitness()

    def calcular_fitness(self):
        """
        Calcula el valor de fitness basado en las métricas recolectadas.
        EL OBJETIVO DEL GA es MINIMIZAR este valor.
        """
        if not self.max_aglomeracion_por_estacion:
            return float('inf')  # Simulación fallida

        fitness_total = 0.0

        for id_est, max_personas in self.max_aglomeracion_por_estacion.items():
            estacion = self.estaciones[id_est]
            capacidad = estacion.capacidad_max

            # Evitar división por cero (seguridad)
            if capacidad <= 0: capacidad = 1

            # Calcular Ratio de Ocupación (ej: 0.5, 1.0, 1.5)
            ratio_ocupacion = max_personas / capacidad

            # --- LÓGICA DE PENALIZACIÓN ---
            # Si ratio <= 1.0 (Bajo control):
            # Sumamos el ratio linealmente. Queremos que sea bajo, pero no es crítico.
            if ratio_ocupacion <= 1.0:
                fitness_total += ratio_ocupacion

            # Si ratio > 1.0 (Colapso / Sobrepoblación):
            # Penalizamos CUADRÁTICAMENTE el exceso.
            # Esto le grita al GA: "¡EVITA ESTO A TODA COSTA!"
            else:
                exceso = ratio_ocupacion - 1.0
                # Factor de castigo alto (ej: 100) * exceso al cuadrado
                penalizacion = 1.0 + (100 * (exceso ** 2))
                fitness_total += penalizacion

        return fitness_total

    def imprimir_reporte_aglomeracion(self):
        """
        Imprime un reporte detallado de la aglomeración por estación.
        Muestra pax absolutos y % de ocupación.
        """
        print("\n" + "=" * 60)
        print(f"{'ID':<5} | {'ESTACIÓN':<25} | {'CAPACIDAD':<10} | {'MAX PAX':<10} | {'% OCUPACIÓN':<10}")
        print("-" * 60)

        # Ordenar por % de ocupación descendente (para ver los problemas arriba)
        datos_reporte = []
        for id_est, max_pax in self.max_aglomeracion_por_estacion.items():
            est = self.estaciones[id_est]
            cap = est.capacidad_max
            if cap <= 0: cap = 1
            ratio = max_pax / cap
            datos_reporte.append((id_est, est.nombre, cap, max_pax, ratio))

        # Ordenar: Mayor ratio primero
        datos_reporte.sort(key=lambda x: x[0], reverse=False)

        for id, nombre, cap, max_pax, ratio in datos_reporte:
            porcentaje = ratio * 100
            # Marcar con "!!!" si excede el 100%
            alerta = " !!!" if ratio > 1.0 else ""
            print(f"{id:<5} | {nombre:<25} | {cap:<10} | {int(max_pax):<10} | {porcentaje:6.2f}%{alerta}")

        print("=" * 60 + "\n")
