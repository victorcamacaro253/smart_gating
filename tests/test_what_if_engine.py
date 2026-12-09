"""
Tests para el simulador What-If.
"""
import pytest
from src.simulation.what_if_engine import WhatIfEngine

@pytest.fixture
def sample_flights():
    return [
        {"flight_id": "AA1", "airline": "American Airlines", "aircraft_type": "Boeing 737",
         "size_required": "medium", "arrival_time": "08:00", "departure_time": "09:30",
         "passengers": 150, "connections": 20, "risk_level": "low", "buffer_extension": 0},
        {"flight_id": "UA1", "airline": "United Airlines", "aircraft_type": "Boeing 777",
         "size_required": "large", "arrival_time": "08:30", "departure_time": "10:00",
         "passengers": 300, "connections": 45, "risk_level": "medium", "buffer_extension": 8},
    ]

@pytest.fixture
def sample_gates():
    return {
        "A1": {"size": "large", "terminal": "A", "preferred_airlines": ["American Airlines"]},
        "A2": {"size": "medium", "terminal": "A", "preferred_airlines": ["American Airlines"]},
        "B1": {"size": "large", "terminal": "B", "preferred_airlines": ["United Airlines"]},
        "B2": {"size": "medium", "terminal": "B", "preferred_airlines": ["United Airlines"]},
        "REMOTE_1": {"size": "large", "terminal": "REMOTE", "preferred_airlines": []},
    }

@pytest.fixture
def engine(sample_flights, sample_gates):
    return WhatIfEngine(sample_flights, sample_gates)

class TestWhatIfEngine:
    def test_gate_closure(self, engine):
        result = engine.simulate_gate_closure("A1")
        assert result["success"] is True
        assert "assignment" in result
        assert result["solve_time"] > 0
    
    def test_terminal_closure(self, engine):
        result = engine.simulate_terminal_closure("A")
        assert result["success"] is True
        for flight in result["assignment"]:
            assert flight["terminal"] != "A"
    
    def test_delay_spike(self, engine):
        result = engine.simulate_delay_spike(30)
        assert result["success"] is True
    
    def test_custom_scenario(self, engine):
        result = engine.simulate_custom_scenario(
            closed_gates=["A1"],
            closed_terminals=[],
            delay_minutes=10
        )
        assert result["success"] is True
        assert "Escenario Personalizado" in result["scenario"]
    
    def test_impact_analysis(self, engine):
        result = engine.simulate_gate_closure("A1")
        assert "impact_analysis" in result
        impact = result["impact_analysis"]
        assert "preference_rate_change" in impact
        assert "penalty_change" in impact
        assert "severity" in impact
    
    def test_changes_tracking(self, engine):
        result = engine.simulate_gate_closure("A1")
        assert "changes" in result
        for change in result["changes"]:
            assert "flight_id" in change
            assert "old_gate" in change
            assert "new_gate" in change
    
    def test_cache_functionality(self, engine):
        engine.simulate_gate_closure("A1")
        cached = engine.get_cached_result("Cierre de Puerta A1")
        assert cached is not None
        
        engine.clear_cache()
        cached = engine.get_cached_result("Cierre de Puerta A1")
        assert cached is None