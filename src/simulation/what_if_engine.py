"""
Motor de simulación What-If para análisis de escenarios.

Permite evaluar el impacto de cambios operativos antes de implementarlos:
- Cierre de puertas o terminales
- Retrasos masivos
- Cambios en preferencias de aerolíneas
- Variaciones en la demanda
"""

from typing import Dict, List, Any, Optional
import copy

# 🆕 Imports absolutos consistentes con el resto del proyecto
from src.optimizer.gate_assigner import assign_gates
from src.simulation.metrics import MetricsCalculator


class WhatIfEngine:
    """Motor de simulación para escenarios What-If."""
    
    def __init__(self, flights: List[Dict], gates: Dict[str, Dict]):
        """
        Args:
            flights: Lista de vuelos a simular
            gates: Configuración COMPLETA y ORIGINAL de puertas del aeropuerto
        """
        self.original_flights = flights
        self.original_gates = gates
        self.results_cache = {}
    
    def simulate_gate_closure(self, gate_id: str) -> Dict[str, Any]:
        """Simula el cierre de una puerta específica."""
        simulated_gates = {k: v for k, v in self.original_gates.items() if k != gate_id}
        
        return self._run_simulation(
            scenario_name=f"Cierre de Puerta {gate_id}",
            flights=self.original_flights,
            gates=simulated_gates
        )
    
    def simulate_terminal_closure(self, terminal_id: str) -> Dict[str, Any]:
        """Simula el cierre de una terminal completa."""
        simulated_gates = {
            k: v for k, v in self.original_gates.items() 
            if v.get('terminal') != terminal_id
        }
        
        return self._run_simulation(
            scenario_name=f"Cierre de Terminal {terminal_id}",
            flights=self.original_flights,
            gates=simulated_gates
        )
    
    def simulate_delay_spike(self, delay_minutes: int, affected_flights: Optional[List[str]] = None) -> Dict[str, Any]:
        """Simula un pico de retrasos."""
        simulated_flights = copy.deepcopy(self.original_flights)
        
        for flight in simulated_flights:
            if affected_flights is None or flight['flight_id'] in affected_flights:
                arr_h, arr_m = map(int, flight['arrival_time'].split(':'))
                dep_h, dep_m = map(int, flight['departure_time'].split(':'))
                
                total_dep = dep_h * 60 + dep_m + delay_minutes
                new_dep_h = (total_dep // 60) % 24
                new_dep_m = total_dep % 60
                
                flight['departure_time'] = f"{new_dep_h:02d}:{new_dep_m:02d}"
        
        return self._run_simulation(
            scenario_name=f"Retraso de {delay_minutes} minutos",
            flights=simulated_flights,
            gates=self.original_gates
        )
    
    def simulate_airline_preference_change(self, airline: str, new_terminal: str) -> Dict[str, Any]:
        """Simula un cambio en las preferencias de terminal de una aerolínea."""
        simulated_gates = copy.deepcopy(self.original_gates)
        
        for gate_id, gate_info in simulated_gates.items():
            if 'preferred_airlines' in gate_info:
                if airline in gate_info['preferred_airlines']:
                    gate_info['preferred_airlines'].remove(airline)
                
                if gate_info.get('terminal') == new_terminal:
                    if airline not in gate_info['preferred_airlines']:
                        gate_info['preferred_airlines'].append(airline)
        
        return self._run_simulation(
            scenario_name=f"Cambio de preferencia: {airline} → Terminal {new_terminal}",
            flights=self.original_flights,
            gates=simulated_gates
        )
    
    def simulate_custom_scenario(
        self, 
        closed_gates: Optional[List[str]] = None,
        closed_terminals: Optional[List[str]] = None,
        delay_minutes: int = 0
    ) -> Dict[str, Any]:
        """
        Simula un escenario personalizado combinando múltiples factores.
        """
        import copy
        
        # 1. Modificar Puertas
        simulated_gates = copy.deepcopy(self.original_gates)
        if closed_gates:
            for gate in closed_gates:
                simulated_gates.pop(gate, None)
        if closed_terminals:
            simulated_gates = {
                k: v for k, v in simulated_gates.items() 
                if v.get('terminal') not in closed_terminals
            }
        
        # 2. Modificar Vuelos (Retrasos)
        simulated_flights = copy.deepcopy(self.original_flights)
        if delay_minutes > 0:
            for flight in simulated_flights:
                dep_h, dep_m = map(int, flight['departure_time'].split(':'))
                total_dep = dep_h * 60 + dep_m + delay_minutes
                new_dep_h = (total_dep // 60) % 24
                new_dep_m = total_dep % 60
                flight['departure_time'] = f"{new_dep_h:02d}:{new_dep_m:02d}"
        
        # 3. Construir nombre del escenario
        scenario_parts = []
        if closed_gates: scenario_parts.append(f"Cierre {len(closed_gates)} puertas")
        if closed_terminals: scenario_parts.append(f"Cierre Terminal {','.join(closed_terminals)}")
        if delay_minutes > 0: scenario_parts.append(f"Retraso +{delay_minutes}min")
        scenario_name = "Escenario Personalizado: " + " + ".join(scenario_parts)
        
        return self._run_simulation(
            scenario_name=scenario_name,
            flights=simulated_flights,
            gates=simulated_gates
        )
    
    def _run_simulation(self, scenario_name: str, flights: List[Dict], 
                       gates: Dict[str, Dict]) -> Dict[str, Any]:
        """Ejecuta una simulación con los parámetros dados."""
        print(f"🔮 Ejecutando simulación: {scenario_name}")
        
        assignment, solve_time, total_penalty = assign_gates(flights, gates)
        
        if assignment is None:
            return {
                'scenario': scenario_name,
                'success': False,
                'error': 'No se encontró solución válida (Infeasible)',
                'solve_time': solve_time
            }
        
        calculator = MetricsCalculator(assignment, gates)
        metrics = calculator.get_all_metrics()
        
        # Comparar con el original (ahora sí funcionará porque original_gates es el completo)
        original_assignment, _, original_penalty = assign_gates(self.original_flights, self.original_gates)
        original_metrics = None
        
        if original_assignment:
            original_calc = MetricsCalculator(original_assignment, self.original_gates)
            original_metrics = original_calc.get_all_metrics()
        
        changes = self._identify_changes(original_assignment or [], assignment)
        
        result = {
            'scenario': scenario_name,
            'success': True,
            'assignment': assignment,
            'solve_time': solve_time,
            'total_penalty': total_penalty,
            'metrics': metrics,
            'original_metrics': original_metrics,
            'changes': changes,
            'impact_analysis': self._analyze_impact(metrics, original_metrics)
        }
        
        self.results_cache[scenario_name] = result
        return result
    
    def _identify_changes(self, original: List[Dict], new: List[Dict]) -> List[Dict]:
        """Identifica vuelos que cambiaron de puerta."""
        original_map = {f['flight_id']: f for f in original}
        new_map = {f['flight_id']: f for f in new}
        
        changes = []
        for flight_id, new_flight in new_map.items():
            if flight_id in original_map:
                old_flight = original_map[flight_id]
                if old_flight['gate'] != new_flight['gate']:
                    changes.append({
                        'flight_id': flight_id,
                        'old_gate': old_flight['gate'],
                        'new_gate': new_flight['gate'],
                        'old_terminal': old_flight.get('terminal'),
                        'new_terminal': new_flight.get('terminal')
                    })
        return changes
    
    def _analyze_impact(self, new_metrics: Dict, original_metrics: Optional[Dict]) -> Dict[str, Any]:
        """Analiza el impacto del cambio comparando métricas."""
        if original_metrics is None:
            return {'message': 'No hay datos originales para comparar (Base infeasible)'}
        
        impact = {}
        
        new_pref = new_metrics['preference_rate']['percentage']
        orig_pref = original_metrics['preference_rate']['percentage']
        impact['preference_rate_change'] = new_pref - orig_pref
        
        new_pen = new_metrics['penalty_metrics']['average']
        orig_pen = original_metrics['penalty_metrics']['average']
        impact['penalty_change'] = new_pen - orig_pen
        
        if abs(impact['preference_rate_change']) > 10:
            impact['severity'] = 'high'
        elif abs(impact['preference_rate_change']) > 5:
            impact['severity'] = 'medium'
        else:
            impact['severity'] = 'low'
        
        return impact
    
    def get_cached_result(self, scenario_name: str) -> Optional[Dict]:
        return self.results_cache.get(scenario_name)
    
    def clear_cache(self):
        self.results_cache.clear()