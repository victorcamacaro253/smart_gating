"""
Define las restricciones del problema de asignación de puertas (Gate Assignment Problem).
"""
from utils import time_to_minutes

def add_assignment_constraints(model, x, flights, gates):
    """Restricción 1: Cada vuelo debe asignarse a EXACTAMENTE una puerta"""
    for i in range(len(flights)):
        model.Add(sum(x[i, gate_id] for gate_id in gates.keys()) == 1)

def add_size_constraints(model, x, flights, gates):
    """Restricción 2: Compatibilidad de tamaño de aeronave"""
    for i, flight in enumerate(flights):
        required_size = flight["size_required"]
        for gate_id, gate_info in gates.items():
            gate_size = gate_info["size"]
            if required_size == "large" and gate_size != "large":
                model.Add(x[i, gate_id] == 0)
            elif required_size == "medium" and gate_size == "small":
                model.Add(x[i, gate_id] == 0)

def add_time_constraints(model, x, flights, gates, buffer_time=30):
    """Restricción 3: No solapamiento de tiempos con buffer de limpieza"""
    for gate_id in gates.keys():
        for i in range(len(flights)):
            for j in range(i + 1, len(flights)):
                flight_i = flights[i]
                flight_j = flights[j]
                
                arr_i = time_to_minutes(flight_i["arrival_time"])
                dep_i = time_to_minutes(flight_i["departure_time"])
                arr_j = time_to_minutes(flight_j["arrival_time"])
                dep_j = time_to_minutes(flight_j["departure_time"])
                
                # 🆕 FIX CRÍTICO: Manejar vuelos que cruzan medianoche (ej: llegada 23:30, salida 01:00)
                # Si la salida es menor que la llegada, asumimos que es al día siguiente (+24h)
                if dep_i < arr_i:
                    dep_i += 24 * 60
                if dep_j < arr_j:
                    dep_j += 24 * 60
                
                # Ajuste adicional: si un vuelo es claramente de la noche (> 20:00) y el otro de la madrugada (< 04:00)
                # Forzamos al de la madrugada a estar en el "día siguiente" en la línea de tiempo del solver
                if arr_i > 20 * 60 and arr_j < 4 * 60:
                    arr_j += 24 * 60
                    dep_j += 24 * 60
                elif arr_j > 20 * 60 and arr_i < 4 * 60:
                    arr_i += 24 * 60
                    dep_i += 24 * 60

                both_in_gate = model.NewBoolVar(f"both_{i}_{j}_{gate_id}")
                model.Add(both_in_gate <= x[i, gate_id])
                model.Add(both_in_gate <= x[j, gate_id])
                model.Add(both_in_gate >= x[i, gate_id] + x[j, gate_id] - 1)
                
                i_before_j = model.NewBoolVar(f"i_before_{i}_{j}_{gate_id}")
                j_before_i = model.NewBoolVar(f"j_before_{i}_{j}_{gate_id}")
                
                model.Add(i_before_j + j_before_i >= both_in_gate)
                model.Add(dep_i + buffer_time <= arr_j).OnlyEnforceIf(i_before_j)
                model.Add(dep_j + buffer_time <= arr_i).OnlyEnforceIf(j_before_i)