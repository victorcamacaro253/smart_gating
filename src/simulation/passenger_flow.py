"""
Modelo de flujo de pasajeros y cálculo de caminatas entre terminales.

Simula el movimiento de pasajeros dentro del aeropuerto para:
- Calcular tiempos de conexión
- Estimar distancias de caminata
- Identificar cuellos de botella
"""

from typing import Any, Dict, List, Tuple
import math


class PassengerFlowModel:
    """Modela el flujo de pasajeros entre puertas y terminales."""
    
    # Velocidad promedio de caminata en aeropuertos (metros/segundo)
    WALKING_SPEED = 1.2  # ~4.3 km/h
    
    # Tiempo promedio de espera en security/checkpoint (segundos)
    SECURITY_WAIT_TIME = 300  # 5 minutos
    
    def __init__(self, airport_layout: Dict[str, Dict]):
        """
        Args:
            airport_layout: Layout del aeropuerto con coordenadas de puertas
        """
        self.layout = airport_layout
        self._calculate_distances()
    
    def _calculate_distances(self):
        """Pre-calcula la matriz de distancias entre todas las puertas."""
        self.distance_matrix = {}
        
        gates = list(self.layout.keys())
        for i, gate1 in enumerate(gates):
            for gate2 in gates[i+1:]:
                dist = self._calculate_distance(gate1, gate2)
                self.distance_matrix[(gate1, gate2)] = dist
                self.distance_matrix[(gate2, gate1)] = dist
    
    def _calculate_distance(self, gate1: str, gate2: str) -> float:
        """Calcula la distancia euclidiana entre dos puertas."""
        pos1 = self.layout[gate1]
        pos2 = self.layout[gate2]
        
        # Coordenadas (asumimos que x,y están en metros o unidades proporcionales)
        x1, y1 = pos1.get('x', 0), pos1.get('y', 0)
        x2, y2 = pos2.get('x', 0), pos2.get('y', 0)
        
        return math.sqrt((x2 - x1)**2 + (y2 - y1)**2)
    
    def get_walking_time(self, gate1: str, gate2: str) -> float:
        """
        Calcula el tiempo de caminata entre dos puertas en minutos.
        
        Args:
            gate1: Puerta de origen
            gate2: Puerta de destino
            
        Returns:
            Tiempo en minutos
        """
        if gate1 == gate2:
            return 0.0
            
        distance = self.distance_matrix.get((gate1, gate2), 0)
        walking_seconds = distance / self.WALKING_SPEED
        return walking_seconds / 60  # Convertir a minutos
    
    def get_connection_feasibility(self, arrival_gate: str, departure_gate: str, 
                                   connection_time_minutes: float) -> Dict[str, Any]:
        """
        Evalúa si una conexión entre vuelos es factible.
        
        Args:
            arrival_gate: Puerta de llegada del primer vuelo
            departure_gate: Puerta de salida del segundo vuelo
            connection_time_minutes: Tiempo disponible para la conexión
            
        Returns:
            Diccionario con análisis de factibilidad
        """
        walking_time = self.get_walking_time(arrival_gate, departure_gate)
        
        # Tiempo total necesario (caminata + buffer de seguridad)
        buffer_time = 5  # minutos de margen
        required_time = walking_time + buffer_time
        
        is_feasible = connection_time_minutes >= required_time
        slack_time = connection_time_minutes - required_time
        
        return {
            'feasible': is_feasible,
            'walking_time_minutes': walking_time,
            'required_time_minutes': required_time,
            'available_time_minutes': connection_time_minutes,
            'slack_time_minutes': slack_time,
            'risk_level': 'low' if slack_time > 10 else ('medium' if slack_time > 5 else 'high')
        }
    
    def calculate_terminal_transfer_time(self, terminal1: str, terminal2: str) -> float:
        """
        Calcula el tiempo promedio de transferencia entre terminales.
        
        Args:
            terminal1: Terminal de origen
            terminal2: Terminal de destino
            
        Returns:
            Tiempo promedio en minutos
        """
        if terminal1 == terminal2:
            return 0.0
            
        # Calcular promedio de todas las puertas entre las dos terminales
        gates_t1 = [g for g, info in self.layout.items() if info.get('terminal') == terminal1]
        gates_t2 = [g for g, info in self.layout.items() if info.get('terminal') == terminal2]
        
        if not gates_t1 or not gates_t2:
            return 0.0
        
        total_time = 0
        count = 0
        
        for g1 in gates_t1:
            for g2 in gates_t2:
                total_time += self.get_walking_time(g1, g2)
                count += 1
        
        return total_time / count if count > 0 else 0.0
    
    def identify_bottlenecks(self, assignment: List[Dict]) -> List[Dict]:
        """
        Identifica puertas con alta congestión de pasajeros.
        
        Args:
            assignment: Lista de vuelos asignados
            
        Returns:
            Lista de puertas ordenadas por congestión
        """
        gate_load = {}
        
        for flight in assignment:
            gate = flight['gate']
            passengers = flight.get('passengers', 0)
            connections = flight.get('connections', 0)
            
            if gate not in gate_load:
                gate_load[gate] = {'passengers': 0, 'connections': 0, 'flights': 0}
            
            gate_load[gate]['passengers'] += passengers
            gate_load[gate]['connections'] += connections
            gate_load[gate]['flights'] += 1
        
        # Calcular score de congestión
        for gate, data in gate_load.items():
            data['congestion_score'] = (data['passengers'] * 0.6 + data['connections'] * 0.4)
        
        # Ordenar por congestión
        sorted_gates = sorted(gate_load.items(), key=lambda x: x[1]['congestion_score'], reverse=True)
        
        return [
            {
                'gate': gate,
                **data
            }
            for gate, data in sorted_gates
        ]