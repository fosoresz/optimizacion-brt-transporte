import numpy as np

# --- 1. Simulación de tus Matrices OD (40x40) ---
# Creamos dos matrices 40x40.
# M1: Matriz Base con números aleatorios para simular flujos de viajes.
RUTA_M1 = r'matriz_UTEC.csv'
RUTA_M2 = r'matriz_UNI.csv'

M1_base = np.genfromtxt(
        RUTA_M1,
        delimiter=',',
        dtype=int # Asume que los flujos son números enteros
    )
M2_base = np.genfromtxt(
        RUTA_M2,
        delimiter=',',
        dtype=int # Asume que los flujos son números enteros
    )

# --- 2. Cálculo del Coeficiente de Pearson (ρ) ---

# Paso A: Vectorización (Aplanar las matrices de 40x40 a vectores de 1600 elementos)
V1 = M1_base.flatten()
V2 = M2_base.flatten()

# Paso B: Calcular la matriz de correlación.
# np.corrcoef devuelve una matriz de 2x2. Queremos el valor de correlación entre V1 y V2,
# que es el elemento [0, 1] o [1, 0].
matriz_correlacion = np.corrcoef(V1, V2)
rho = matriz_correlacion[0, 1]

# --- 3. Resultados y Conclusión ---

print("-" * 30)
print(f"Matriz M1 cargada. Dimensiones: {M1_base.shape}")
print(f"Matriz M2 cargada. Dimensiones: {M2_base.shape}")
print("-" * 30)
print(f"Coeficiente de Correlación de Pearson (ρ): {rho:.4f}")

if rho > 0.95:
    evaluacion = "Similitud de patrón **extremadamente alta**."
elif rho > 0.90:
    evaluacion = "Similitud de patrón **fuerte**."
else:
    evaluacion = "Similitud de patrón moderada o baja."

print(f"Evaluación: {evaluacion}")