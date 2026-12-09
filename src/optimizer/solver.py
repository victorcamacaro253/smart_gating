"""
Wrapper para el solver de Google OR-Tools (CP-SAT).
"""
from ortools.sat.python import cp_model

def solve_model(model, max_time=30.0):
    """Configura y ejecuta el solver"""
    solver = cp_model.CpSolver()
    solver.parameters.max_time_in_seconds = max_time
    
    print("⏳ Resolviendo problema de optimización...")
    status = solver.Solve(model)
    
    return solver, status