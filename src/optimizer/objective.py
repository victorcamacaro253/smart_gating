"""
Define la función objetivo para minimizar penalizaciones.
"""

# En src/optimizer/objective.py

def calculate_penalty(flight, gate_id, gates):
    """Calcula la penalización de asignar un vuelo a una puerta específica"""
    penalty = 0
    gate_info = gates[gate_id]

     # El solver solo usará esto si es matemáticamente imposible asignar a una puerta real
    if gate_id.startswith("REMOTE"):
        penalty += 500  # Costo altísimo (las penalizaciones normales son de 5 a 15)

     # Si el vuelo tiene un taxi_time estimado, penalizar asignaciones 
    # que no coincidan con su terminal estimada
    estimated_terminal = flight.get('estimated_terminal')
    if estimated_terminal and gate_info.get('terminal') != estimated_terminal:
        # Penalización proporcional al tiempo de rodaje extra
        taxi_time = flight.get('taxi_time_minutes', 15)
        penalty += taxi_time * 3  # 3 puntos por minuto de rodaje "desperdiciado"
    
    # Penalización 1: Aerolínea no preferida
    if flight["airline"] in gate_info.get("preferred_airlines", []):
        penalty -= 10
    else:
        penalty += 5
    
    # Penalización 2: Desperdicio de tamaño de puerta
    size_map = {"small": 1, "medium": 2, "large": 3}
    gate_size_val = size_map.get(gate_info["size"], 2)
    required_size_val = size_map.get(flight["size_required"], 2)
    
    if gate_size_val > required_size_val:
        penalty += (gate_size_val - required_size_val) * 3
        
    # Penalización 3: Vuelos con muchas conexiones en terminal no preferida
    if flight.get("connections", 0) > 30:
        if flight["airline"] not in gate_info.get("preferred_airlines", []):
            penalty += 15
    
    # 🆕 Penalización 4: Vuelos de alto riesgo en puertas con poco margen
    risk_level = flight.get('risk_level', 'low')
    if risk_level == 'high':
        # Penalizar si la puerta tiene muchos vuelos después
        penalty += 8  # Forzar asignación a puertas con más espacio
    
    return penalty

def build_objective(model, x, flights, gates):
    """Construye y establece la función objetivo en el modelo"""
    penalties = {}
    for i, flight in enumerate(flights):
        for gate_id in gates.keys():
            penalties[i, gate_id] = calculate_penalty(flight, gate_id, gates)
    
    total_penalty = sum(
        x[i, gate_id] * penalties[i, gate_id]
        for i in range(len(flights))
        for gate_id in gates.keys()
    )
    
    model.Minimize(total_penalty)
    return penalties