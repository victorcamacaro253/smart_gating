"""
Simulador de operaciones completas de aeropuerto.

Simula un día completo de operaciones incluyendo:
- Llegadas y salidas de vuelos
- Asignación dinámica de puertas
- Eventos inesperados (retrasos, cierres)
- Generación de reportes
"""

from typing import Dict, List, Any, Optional
from datetime import datetime, timedelta
import random

from what_if_engine import WhatIfEngine
from metrics import MetricsCalculator
from passenger_flow import PassengerFlowModel


class AirportSimulator:
    """Simula operaciones completas de un aeropuerto."""
    
    def __init__(self, flights: List[Dict], gates: Dict[str, Dict]):
        """
        Args:
            flights: Lista de vuelos del día
            gates: Configuración de puertas
        """
        self.flights = flights
        self.gates = gates
        self.what_if_engine = WhatIfEngine(flights, gates)
        self.passenger_flow = PassengerFlowModel(gates)
        
        # Estado de la simulación
        self.current_time = None
        self.events_log = []
        self.active_assignments = []
    
    def run_full_day_simulation(self, start_hour: int = 5, end_hour: int = 23,
                                 inject_random_events: bool = False) -> Dict[str, Any]:
        """
        Ejecuta una simulación completa del día.
        
        Args:
            start_hour: Hora de inicio (default: 5 AM)
            end_hour: Hora de fin (default: 11 PM)
            inject_random_events: Si True, inyecta eventos aleatorios
            
        Returns:
            Diccionario con resultados completos de la simulación
        """
        print(f"🛫 Iniciando simulación del día ({start_hour}:00 - {end_hour}:00)")
        
        # 1. Asignación inicial
        print("📋 Paso 1: Asignación inicial de puertas...")
        initial_result = self.what_if_engine._run_simulation(
            "Asignación Inicial",
            self.flights,
            self.gates
        )
        
        if not initial_result['success']:
            return {
                'success': False,
                'error': 'Fallo en asignación inicial',
                'details': initial_result
            }
        
        self.active_assignments = initial_result['assignment']
        
        # 2. Simular operación hora por hora
        print("⏰ Paso 2: Simulación de operaciones...")
        hourly_metrics = []
        
        for hour in range(start_hour, end_hour):
            hour_flights = [
                f for f in self.active_assignments
                if int(f['arrival'].split(':')[0]) == hour
            ]
            
            hour_metrics = {
                'hour': hour,
                'flights_arriving': len(hour_flights),
                'passengers': sum(f.get('passengers', 0) for f in hour_flights),
                'connections': sum(f.get('connections', 0) for f in hour_flights)
            }
            
            hourly_metrics.append(hour_metrics)
            
            # Inyectar eventos aleatorios si está habilitado
            if inject_random_events and random.random() < 0.1:  # 10% probabilidad
                event = self._generate_random_event(hour)
                self.events_log.append(event)
        
        # 3. Calcular métricas finales
        print("📊 Paso 3: Cálculo de métricas...")
        calculator = MetricsCalculator(self.active_assignments, self.gates)
        final_metrics = calculator.get_all_metrics()
        
        # 4. Identificar cuellos de botella
        print("🔍 Paso 4: Análisis de congestión...")
        bottlenecks = self.passenger_flow.identify_bottlenecks(self.active_assignments)
        
        # 5. Generar reporte
        report = calculator.generate_report()
        
        return {
            'success': True,
            'initial_assignment': initial_result,
            'hourly_metrics': hourly_metrics,
            'final_metrics': final_metrics,
            'bottlenecks': bottlenecks[:5],  # Top 5
            'events_log': self.events_log,
            'report': report,
            'timestamp': datetime.now().isoformat()
        }
    
    def run_what_if_scenario(self, scenario_type: str, **kwargs) -> Dict[str, Any]:
        """
        Ejecuta un escenario What-If específico.
        
        Args:
            scenario_type: Tipo de escenario ('gate_closure', 'terminal_closure', etc.)
            **kwargs: Argumentos específicos del escenario
            
        Returns:
            Resultados de la simulación
        """
        if scenario_type == 'gate_closure':
            return self.what_if_engine.simulate_gate_closure(kwargs.get('gate_id'))
        elif scenario_type == 'terminal_closure':
            return self.what_if_engine.simulate_terminal_closure(kwargs.get('terminal_id'))
        elif scenario_type == 'delay_spike':
            return self.what_if_engine.simulate_delay_spike(
                kwargs.get('delay_minutes', 30),
                kwargs.get('affected_flights')
            )
        elif scenario_type == 'airline_preference_change':
            return self.what_if_engine.simulate_airline_preference_change(
                kwargs.get('airline'),
                kwargs.get('new_terminal')
            )
        else:
            return {'success': False, 'error': f'Escenario desconocido: {scenario_type}'}
    
    def _generate_random_event(self, hour: int) -> Dict[str, Any]:
        """Genera un evento aleatorio para la simulación."""
        event_types = [
            'gate_closure',
            'delay_spike',
            'weather_alert'
        ]
        
        event_type = random.choice(event_types)
        
        if event_type == 'gate_closure':
            gate_id = random.choice(list(self.gates.keys()))
            return {
                'type': 'gate_closure',
                'hour': hour,
                'gate_id': gate_id,
                'description': f"Puerta {gate_id} cerrada por mantenimiento"
            }
        elif event_type == 'delay_spike':
            delay = random.randint(15, 60)
            return {
                'type': 'delay_spike',
                'hour': hour,
                'delay_minutes': delay,
                'description': f"Retraso masivo de {delay} minutos"
            }
        else:
            return {
                'type': 'weather_alert',
                'hour': hour,
                'description': "Alerta climática: tormentas eléctricas"
            }
    
    def get_simulation_summary(self) -> str:
        """Genera un resumen de texto de la simulación."""
        summary = []
        summary.append("=" * 80)
        summary.append("🛫 RESUMEN DE SIMULACIÓN - AEROMIND")
        summary.append("=" * 80)
        summary.append(f"Total de vuelos: {len(self.flights)}")
        summary.append(f"Total de puertas: {len(self.gates)}")
        summary.append(f"Eventos registrados: {len(self.events_log)}")
        summary.append("")
        
        if self.events_log:
            summary.append("📋 Eventos durante la simulación:")
            for event in self.events_log:
                summary.append(f"   - [{event['hour']}:00] {event['description']}")
        
        summary.append("=" * 80)
        
        return "\n".join(summary)