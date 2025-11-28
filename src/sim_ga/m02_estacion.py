from collections import defaultdict, deque

#wa
class Estacion:
    def __init__(self, id_estacion, nombre, capacidad_max_aglomeracion, andenes_ns, andenes_sn):
        self.id = id_estacion
        self.nombre = nombre
        self.capacidad_max = capacidad_max_aglomeracion
        self.capacidad_andenes = {'NS':andenes_ns, 'SN':andenes_sn}
        self.cola_espera_por_destino = defaultdict(float)
        self.pasajeros_en_estacion = 0.0

        # Recurso: Andenes
        self.andenes_ocupados = {'NS': 0, 'SN': 0}  # Simple contador
        self.cola_buses_esperando = {'NS': deque(), 'SN': deque()}  # Buses esperando andén

    def agregar_pasajeros(self, pasajeros_por_destino):
        """ Añade pasajeros que llegan por validación. """
        for dest, cant in pasajeros_por_destino.items():
            self.cola_espera_por_destino[dest] += cant
            self.pasajeros_en_estacion += cant

    def intentar_ocupar_anden(self, bus):
        sentido = 'NS'
        if '_SN' in bus.ruta_id: sentido = 'SN'
        bus.sentido_actual = sentido

        if self.andenes_ocupados[sentido] < self.capacidad_andenes[sentido]:
            self.andenes_ocupados[sentido] += 1
            return True  # Hay espacio
        else:
            self.cola_buses_esperando[sentido].append(bus)
            return False  # Debe esperar

    def liberar_anden(self, sentido):
        if self.andenes_ocupados[sentido] > 0:
            self.andenes_ocupados[sentido] -= 1
        else:
            # Esto no debería pasar, es un warning
            print(f"ADVERTENCIA (t={self.tiempo_actual}): Se intentó liberar andén en {self.id} con 0 ocupados.")

        # Revisar SIEMPRE la cola del MISMO sentido
        if self.cola_buses_esperando[sentido]:
            # Retorna el siguiente bus de la cola DE ESTE SENTIDO
            return self.cola_buses_esperando[sentido].popleft()
        return None

    def ocupar_anden_directo(self, sentido):
        self.andenes_ocupados[sentido] += 1