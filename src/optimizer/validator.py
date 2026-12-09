"""
Valida que la solución encontrada cumpla todas las restricciones de negocio.
"""
from utils import time_to_minutes

def validate_assignment(assignment, flights, gates):
    """Verifica integridad de la solución"""
    errors = []
    
    # Crear un lookup de vuelos originales por flight_id (por si necesitamos datos extra)
    flights_lookup = {f['flight_id']: f for f in flights}
    
    # 1. Validar tamaño de aeronave vs puerta
    for flight in assignment:
        gate_info = gates.get(flight['gate'], {})
        
        # Obtener size_required del assignment o del vuelo original
        size_required = flight.get('size_required')
        if size_required is None:
            original = flights_lookup.get(flight['flight_id'], {})
            size_required = original.get('size_required', 'medium')
        
        gate_size = gate_info.get('size', 'medium')
        
        if size_required == 'large' and gate_size != 'large':
            errors.append(f"❌ {flight['flight_id']} (Large) asignado a puerta {flight['gate']} ({gate_size})")
        elif size_required == 'medium' and gate_size == 'small':
            errors.append(f"❌ {flight['flight_id']} (Medium) asignado a puerta {flight['gate']} (Small)")
            
    # 2. Validar solapamientos por puerta
    gate_flights = {}
    for flight in assignment:
        gate_id = flight['gate']
        if gate_id not in gate_flights: 
            gate_flights[gate_id] = []
        gate_flights[gate_id].append(flight)
        
    for gate_id, f_list in gate_flights.items():
        f_list.sort(key=lambda x: time_to_minutes(x['arrival']))
        for i in range(len(f_list) - 1):
            dep_i = time_to_minutes(f_list[i]['departure'])
            arr_j = time_to_minutes(f_list[i+1]['arrival'])
            if dep_i + 30 > arr_j:
                errors.append(f"❌ Solapamiento en puerta {gate_id} entre {f_list[i]['flight_id']} y {f_list[i+1]['flight_id']}")
                
    if errors:
        print("⚠️ ERRORES DE VALIDACIÓN DETECTADOS:")
        for e in errors: 
            print(f"   {e}")
    else:
        print("✅ Validación de restricciones completada: 0 errores.")
        
    return len(errors) == 0