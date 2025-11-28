from collections import defaultdict

class Bus:
    """ Representa un bus y su estado de carga. """

    def __init__(self, id_bus, ruta_id, paquete_rutas, capacidad_max_bus):
        self.id = id_bus
        self.ruta_id = ruta_id
        self.paradas = paquete_rutas[ruta_id] # (El 'paquete_rutas' es un dict: {'Ruta_01': ['A', 'C', 'D', 'F']})
        self.capacidad_max = capacidad_max_bus

        # ----- Estado Dinámico -----
        # Pasajeros abordo, clave = destino FINAL, valor = (cantidad, estacion_bajada)
        # {'F': (10.0, 'D'), 'M': (5.0, 'M')}
        # El de 'F' se baja en 'D' (transbordo)
        # El de 'M' se baja en 'M' (directo)
        self.pasajeros_abordo = defaultdict(lambda: (0.0, None))
        self.ocupacion_actual = 0.0
        self.sentido_actual = 'NS'

    def get_capacidad_disponible(self):
        #print(f"Capacidad bus solicitada: {self.capacidad_max} - {self.ocupacion_actual}")
        return self.capacidad_max - self.ocupacion_actual

    def get_proxima_parada(self, parada_actual):
        """ Devuelve la siguiente parada en la ruta, o None si es la última. """
        try:
            idx_actual = self.paradas.index(parada_actual)
            if idx_actual + 1 < len(self.paradas):
                #print(f"Proxima parada: {self.paradas[idx_actual + 1]}")
                return self.paradas[idx_actual + 1]
        except ValueError:
            pass  # El bus no debería estar aquí
        #print(f"Proxima parada: NONE")
        return None

    def bajar_pasajeros(self, estacion_actual):
        """
        Baja pasajeros cuyo destino o transbordo es esta estación.
        Retorna un dict de pasajeros que bajaron PARA TRANSBORDO.
        """
        pasajeros_que_bajan_total = 0.0
        destinos_a_eliminar = []

        # --- [NUEVA LÓGICA] ---
        # Dict: {destino_final: cantidad}
        pasajeros_para_transbordo = defaultdict(float)

        a = self.pasajeros_abordo.items()

        for dest_final, (cantidad, est_bajada) in self.pasajeros_abordo.items():
            if str(est_bajada) == (estacion_actual):
                pasajeros_que_bajan_total += cantidad
                destinos_a_eliminar.append(dest_final)
                # Si la estación de bajada NO es su destino final,
                # es un transbordo.
                if est_bajada != dest_final:
                    pasajeros_para_transbordo[dest_final] += cantidad
        # --- [FIN NUEVA LÓGICA] ---

        for dest in destinos_a_eliminar:
            del self.pasajeros_abordo[dest]

        self.ocupacion_actual -= pasajeros_que_bajan_total

        # Retorna los pasajeros que deben volver a encolarse
        #print(pasajeros_para_transbordo.items())
        return pasajeros_para_transbordo

    def subir_pasajeros(self, cantidad, dest_final, estacion_bajada):
        """ Sube un grupo de pasajeros. """
        self.ocupacion_actual += cantidad

        # Suma la cantidad a los pasajeros que ya van a ese destino
        cant_actual, _ = self.pasajeros_abordo[dest_final]
        self.pasajeros_abordo[dest_final] = (cant_actual + cantidad, estacion_bajada)

