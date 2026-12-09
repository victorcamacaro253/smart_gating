"""
Calculadora de métricas y KPIs para operaciones aeroportuarias.

Centraliza todos los cálculos de rendimiento para mantener consistencia
entre el optimizador, el dashboard y los reportes.
"""

from typing import List, Dict, Any
from datetime import datetime


class MetricsCalculator:
    """Calcula métricas de rendimiento para asignación de puertas."""
    
    def __init__(self, assignment: List[Dict[str, Any]], gates: Dict[str, Dict]):
        """
        Args:
            assignment: Lista de vuelos asignados con sus puertas
            gates: Configuración de puertas del aeropuerto
        """
        self.assignment = assignment
        self.gates = gates
        self.total_flights = len(assignment)
        
    def calculate_preference_rate(self) -> Dict[str, Any]:
        """Calcula la tasa de asignación en terminal preferida."""
        if self.total_flights == 0:
            return {'count': 0, 'percentage': 0.0}
            
        preferred_count = sum(
            1 for f in self.assignment 
            if f.get('in_preferred_terminal', False)
        )
        
        return {
            'count': preferred_count,
            'percentage': (preferred_count / self.total_flights) * 100,
            'total': self.total_flights
        }
    
    def calculate_gate_utilization(self) -> Dict[str, Any]:
        """Calcula la utilización de puertas."""
        if not self.assignment:
            return {'used': 0, 'total': len(self.gates), 'percentage': 0.0}
            
        used_gates = set(f['gate'] for f in self.assignment)
        
        return {
            'used': len(used_gates),
            'total': len(self.gates),
            'percentage': (len(used_gates) / len(self.gates)) * 100,
            'gates': list(used_gates)
        }
    
    def calculate_penalty_metrics(self) -> Dict[str, Any]:
        """Calcula métricas de penalización."""
        if not self.assignment:
            return {'total': 0, 'average': 0.0, 'min': 0, 'max': 0}
            
        penalties = [f.get('penalty', 0) for f in self.assignment]
        
        return {
            'total': sum(penalties),
            'average': sum(penalties) / len(penalties),
            'min': min(penalties),
            'max': max(penalties)
        }
    
    def calculate_passenger_metrics(self) -> Dict[str, Any]:
        """Calcula métricas relacionadas con pasajeros."""
        total_passengers = sum(f.get('passengers', 0) for f in self.assignment)
        total_connections = sum(f.get('connections', 0) for f in self.assignment)
        
        return {
            'total_passengers': total_passengers,
            'total_connections': total_connections,
            'average_passengers_per_flight': total_passengers / max(1, self.total_flights),
            'average_connections_per_flight': total_connections / max(1, self.total_flights)
        }
    
    def get_all_metrics(self) -> Dict[str, Any]:
        """Retorna todas las métricas en un solo diccionario."""
        return {
            'preference_rate': self.calculate_preference_rate(),
            'gate_utilization': self.calculate_gate_utilization(),
            'penalty_metrics': self.calculate_penalty_metrics(),
            'passenger_metrics': self.calculate_passenger_metrics(),
            'timestamp': datetime.now().isoformat()
        }
    
    def generate_report(self) -> str:
        """Genera un reporte de texto formateado con todas las métricas."""
        metrics = self.get_all_metrics()
        
        report = []
        report.append("=" * 80)
        report.append("📊 REPORTE DE MÉTRICAS - AEROMIND")
        report.append("=" * 80)
        report.append(f"Fecha: {metrics['timestamp']}")
        report.append("")
        
        # Tasa de preferencia
        pref = metrics['preference_rate']
        report.append(f"✅ Vuelos en terminal preferida: {pref['count']}/{pref['total']} ({pref['percentage']:.1f}%)")
        
        # Utilización de puertas
        util = metrics['gate_utilization']
        report.append(f"✅ Puertas utilizadas: {util['used']}/{util['total']} ({util['percentage']:.1f}%)")
        
        # Penalización
        pen = metrics['penalty_metrics']
        report.append(f"✅ Penalización total: {pen['total']}")
        report.append(f"✅ Penalización promedio: {pen['average']:.2f}")
        
        # Pasajeros
        pax = metrics['passenger_metrics']
        report.append(f"✅ Total pasajeros: {pax['total_passengers']:,}")
        report.append(f"✅ Total conexiones: {pax['total_connections']:,}")
        
        report.append("=" * 80)
        
        return "\n".join(report)