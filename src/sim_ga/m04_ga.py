import random
import copy
import time
import math
import m01_simulador as simulador_eventos


class AlgoritmoGenetico:
    def __init__(self, tamano_poblacion, genes_rutas, limites_frecuencia,
                 paquete_rutas, cfg_est, od, cfg_bus_base, t_viaje, validaciones, t_simulacion):

        self.tamano_poblacion = tamano_poblacion
        self.genes_rutas = genes_rutas
        self.limites = limites_frecuencia

        # --- RESTRICCIÓN DE FLOTA (Vital para tu tesis) ---
        self.MAX_BUSES_OPERATIVOS = 280

        self.paquete_rutas = paquete_rutas
        self.cfg_est = cfg_est
        self.matriz_od = od
        self.cfg_bus_base = cfg_bus_base
        self.tiempos_viaje = t_viaje
        self.validaciones = validaciones
        self.t_simulacion = t_simulacion

        self.poblacion = []
        self.mejor_solucion_global = None
        self.mejor_fitness_global = float('inf')
        self.historial_fitness = []

        # Pre-calcular duración de rutas para saber cuántos buses gastan
        self.duracion_rutas = self._calcular_duracion_rutas()

    def _calcular_duracion_rutas(self):
        """ Estima el tiempo de vuelta de cada ruta para calcular flota """
        duraciones = {}
        DWELL_TIME = 30

        for ruta_id, paradas in self.paquete_rutas.items():
            tiempo_total = 0
            for i in range(len(paradas) - 1):
                origen = paradas[i]
                destino = paradas[i + 1]
                t_tramo = self.tiempos_viaje.get((origen, destino), 300)
                tiempo_total += t_tramo + DWELL_TIME

            # +10% de buffer operativo
            duraciones[ruta_id] = int(tiempo_total * 1.1)
        return duraciones

    def calcular_flota_requerida(self, individuo):
        """ Buses = Tiempo Vuelta / Frecuencia """
        total_buses = 0
        for ruta, freq in individuo.items():
            duracion = self.duracion_rutas.get(ruta, 3600)
            buses_ruta = math.ceil(duracion / freq)
            total_buses += buses_ruta
        return total_buses

    def generar_poblacion_inicial(self):
        print(f"Generando población inicial de {self.tamano_poblacion} individuos...")
        intentos = 0
        while len(self.poblacion) < self.tamano_poblacion:
            individuo = {}
            for ruta in self.genes_rutas:
                freq = random.randint(self.limites[0], self.limites[1])
                # Forzar múltiplos de 30s
                freq = round(freq / 30) * 30
                if freq == 0: freq = 30
                individuo[ruta] = freq

            # Solo aceptamos individuos que respeten (o casi) la flota máxima
            buses = self.calcular_flota_requerida(individuo)
            if buses <= self.MAX_BUSES_OPERATIVOS * 1.15:  # Tolerancia inicial del 15%
                self.poblacion.append(individuo)

            intentos += 1
            if intentos > self.tamano_poblacion * 200:
                # Si es muy difícil encontrar válidos, aceptamos cualquiera para no trabarnos
                self.poblacion.append(individuo)

    def evaluar_individuo(self, individuo):
        # 1. PENALIZACIÓN POR FLOTA
        buses_usados = self.calcular_flota_requerida(individuo)
        penalizacion_flota = 0

        if buses_usados > self.MAX_BUSES_OPERATIVOS:
            exceso = buses_usados - self.MAX_BUSES_OPERATIVOS
            # Castigo exponencial: Si te pasas por 1 bus duele, si te pasas por 10 duele mucho más
            penalizacion_flota = (exceso ** 2) * 50

            # 2. SIMULACIÓN
        cfg_buses_actual = copy.deepcopy(self.cfg_bus_base)
        for ruta, freq in individuo.items():
            cfg_buses_actual[ruta]['frecuencia_s'] = freq

        sim = simulador_eventos.Simulador(
            self.paquete_rutas, self.cfg_est, self.matriz_od,
            cfg_buses_actual, self.tiempos_viaje, debug_mode=False
        )

        sim.cargar_eventos_validaciones(self.validaciones)
        sim.cargar_eventos_salida_buses(self.t_simulacion)

        fitness_operativo = sim.run(self.t_simulacion)

        # Fitness Total = Aglomeración + Costo de Buses Extra
        return fitness_operativo + penalizacion_flota

    def seleccion_torneo(self, fitness_pop):
        """ Elige al mejor de 2 candidatos al azar """
        padre_a = random.choice(fitness_pop)
        padre_b = random.choice(fitness_pop)
        return padre_a[0] if padre_a[1] < padre_b[1] else padre_b[0]

    def cruce(self, p1, p2):
        """ Cruce de un punto """
        h1, h2 = {}, {}
        pt = random.randint(1, len(self.genes_rutas) - 1)
        rutas = list(self.genes_rutas)

        for i, r in enumerate(rutas):
            if i < pt:
                h1[r], h2[r] = p1[r], p2[r]
            else:
                h1[r], h2[r] = p2[r], p1[r]
        return h1, h2

    def mutacion(self, ind, prob=0.2):
        """ Intenta mejorar la flota al mutar """
        mut = ind.copy()
        if random.random() < prob:
            r = random.choice(self.genes_rutas)
            # Cambio pequeño (+/- 30s) o mediano (+/- 60s)
            delta = random.choice([-60, -30, 30, 60])
            nueva = max(self.limites[0], min(mut[r] + delta, self.limites[1]))
            mut[r] = nueva

            # Truco de balanceo: Si subí frecuencia (gasté bus), intento bajar otra
            if delta < 0:
                r2 = random.choice(self.genes_rutas)
                if r2 != r:
                    mut[r2] = min(mut[r2] + 30, self.limites[1])
        return mut

    def ejecutar(self, generaciones):
        print(f"\n--- GA INICIADO: MÁX {self.MAX_BUSES_OPERATIVOS} BUSES ---")
        start = time.time()
        self.generar_poblacion_inicial()

        for gen in range(generaciones):
            print(f"\n🧬 Gen {gen + 1}/{generaciones}")
            fit_pop = []

            # Evaluar
            for ind in self.poblacion:
                fit = self.evaluar_individuo(ind)
                fit_pop.append((ind, fit))

                if fit < self.mejor_fitness_global:
                    self.mejor_fitness_global = fit
                    self.mejor_solucion_global = copy.deepcopy(ind)
                    b = self.calcular_flota_requerida(ind)
                    print(f"   ★ ¡Nuevo récord! Fit: {fit:.1f} | Buses: {b}")

            # Estadísticas del gen
            fit_pop.sort(key=lambda x: x[1])
            best_gen = fit_pop[0][1]
            self.historial_fitness.append(best_gen)

            buses_best = self.calcular_flota_requerida(fit_pop[0][0])
            print(f"   Mejor del Gen: {best_gen:.1f} (Usando {buses_best} buses)")

            # Reproducción (Elitismo = 2)
            nueva_pop = [fit_pop[0][0], fit_pop[1][0]]

            while len(nueva_pop) < self.tamano_poblacion:
                p1 = self.seleccion_torneo(fit_pop)
                p2 = self.seleccion_torneo(fit_pop)
                h1, h2 = self.cruce(p1, p2)
                nueva_pop.append(self.mutacion(h1))
                if len(nueva_pop) < self.tamano_poblacion:
                    nueva_pop.append(self.mutacion(h2))

            self.poblacion = nueva_pop

        print(f"\nFIN. Mejor Fitness: {self.mejor_fitness_global}")
        return self.mejor_solucion_global, self.historial_fitness