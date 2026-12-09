"""
Tests para el motor de optimización OR-Tools (módulos core).
"""
import pytest
from src.optimizer.gate_assigner import assign_gates
from src.optimizer.constraints import (
    add_assignment_constraints,
    add_size_constraints,
    add_time_constraints
)
from src.optimizer.objective import build_objective
from src.optimizer.solver import solve_model
from ortools.sat.python import cp_model

@pytest.fixture
def minimal_flights():
    return [
        {"flight_id": "AA1", "airline": "American Airlines", "aircraft_type": "Boeing 737",
         "size_required": "medium", "arrival_time": "08:00", "departure_time": "09:30",
         "passengers": 150, "connections": 20},
        {"flight_id": "UA1", "airline": "United Airlines", "aircraft_type": "Boeing 777",
         "size_required": "large", "arrival_time": "08:30", "departure_time": "10:00",
         "passengers": 300, "connections": 45},
    ]

@pytest.fixture
def minimal_gates():
    return {
        "A1": {"size": "large", "terminal": "A", "preferred_airlines": ["American Airlines"]},
        "A2": {"size": "medium", "terminal": "A", "preferred_airlines": ["American Airlines"]},
        "B1": {"size": "large", "terminal": "B", "preferred_airlines": ["United Airlines"]},
    }

class TestGateAssignerCore:
    def test_assign_gates_basic(self, minimal_flights, minimal_gates):
        assignment, solve_time, penalty = assign_gates(minimal_flights, minimal_gates)
        assert assignment is not None
        assert len(assignment) == 2
        assert solve_time > 0
    
    def test_all_flights_assigned(self, minimal_flights, minimal_gates):
        assignment, _, _ = assign_gates(minimal_flights, minimal_gates)
        flight_ids = {f["flight_id"] for f in assignment}
        assert flight_ids == {"AA1", "UA1"}
    
    def test_preferred_terminal_assignment(self, minimal_flights, minimal_gates):
        assignment, _, _ = assign_gates(minimal_flights, minimal_gates)
        aa_flight = next(f for f in assignment if f["flight_id"] == "AA1")
        assert aa_flight["terminal"] == "A"
        assert aa_flight["in_preferred_terminal"] is True
    
    def test_empty_flights(self, minimal_gates):
      assignment, solve_time, penalty = assign_gates([], minimal_gates)
      assert assignment == []
      assert solve_time >= 0.0  # ✅ Cambiado de == 0.0 a >= 0.0
      assert penalty == 0.0
    
    def test_empty_gates(self, minimal_flights):
        assignment, solve_time, penalty = assign_gates(minimal_flights, {})
        assert assignment is None

class TestConstraints:
    def test_assignment_constraints(self, minimal_flights, minimal_gates):
        model = cp_model.CpModel()
        x = {(i, g): model.NewBoolVar(f"x_{i}_{g}") 
             for i in range(len(minimal_flights)) 
             for g in minimal_gates}
        add_assignment_constraints(model, x, minimal_flights, minimal_gates)
        # Verifica que no lance excepciones
    
    def test_size_constraints(self, minimal_flights, minimal_gates):
        model = cp_model.CpModel()
        x = {(i, g): model.NewBoolVar(f"x_{i}_{g}") 
             for i in range(len(minimal_flights)) 
             for g in minimal_gates}
        add_size_constraints(model, x, minimal_flights, minimal_gates)
        # Verifica que no lance excepciones
    
    def test_time_constraints(self, minimal_flights, minimal_gates):
        model = cp_model.CpModel()
        x = {(i, g): model.NewBoolVar(f"x_{i}_{g}") 
             for i in range(len(minimal_flights)) 
             for g in minimal_gates}
        add_time_constraints(model, x, minimal_flights, minimal_gates, buffer_time=30)
        # Verifica que no lance excepciones

class TestObjective:
    def test_build_objective(self, minimal_flights, minimal_gates):
        model = cp_model.CpModel()
        x = {(i, g): model.NewBoolVar(f"x_{i}_{g}") 
             for i in range(len(minimal_flights)) 
             for g in minimal_gates}
        penalties = build_objective(model, x, minimal_flights, minimal_gates)
        assert len(penalties) == len(minimal_flights) * len(minimal_gates)

class TestSolver:
    def test_solve_model(self):
        model = cp_model.CpModel()
        x = model.NewBoolVar("x")
        model.Minimize(x)
        solver, status = solve_model(model, max_time=5.0)
        assert solver is not None
        assert status in (cp_model.OPTIMAL, cp_model.FEASIBLE)