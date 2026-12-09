"""
AeroMind - Orquestador Principal del Optimizador de Puertas.
Integra ML, Restricciones, Objetivo y Solver.
"""

from ortools.sat.python import cp_model
import pandas as pd
import json
import os
import glob
from pathlib import Path
from typing import List, Dict, Tuple, Optional

from src.config import (
    PROJECT_ROOT,
    AIRPORT_CONFIG_PATH,
    GATE_ASSIGNMENT_RESULT,
    PROCESSED_DATA_DIR,
   
)

# Importaciones de nuestros módulos modulares
from ml_service import load_ml_model, apply_ml_adjustments
from constraints import (
    add_assignment_constraints, 
    add_size_constraints, 
    add_time_constraints
)
from reporting import print_assignment 
from objective import build_objective
from solver import solve_model
 #from src.optimizer.mock_data import FlightDict, GateDict
from validator import validate_assignment
from utils import minutes_to_time
from src.optimizer.mock_data import FlightDict, GateDict, MOCK_GATES, MOCK_FLIGHTS

 # Cargar ML
load_ml_model()


FlightDict = Dict[str, any]
GateDict = Dict[str, Dict[str, any]]
AssignmentResult = Tuple[Optional[List[FlightDict]], float, float]


def load_gates_config() -> GateDict:
    """
    Carga la configuración de puertas desde JSON.
    Retorna MOCK_GATES si el archivo no existe.
    """
    if not AIRPORT_CONFIG_PATH.exists():
        print(f"⚠️ No se encontró {AIRPORT_CONFIG_PATH}. Usando MOCK_GATES.")
        return MOCK_GATES
    
    with open(AIRPORT_CONFIG_PATH, "r", encoding="utf-8") as f:
        return json.load(f)



def load_flights_from_csv() -> Optional[List[FlightDict]]:
    """
    Intenta cargar vuelos reales desde el CSV procesado más reciente.
    Retorna None si no encuentra ningún CSV.
    """
    csv_files = list(PROCESSED_DATA_DIR.glob("dfw_real_kaggle_*.csv"))
    
    if not csv_files:
        return None
    
    latest_csv = max(csv_files, key=lambda p: p.stat().st_ctime)
    print(f"📂 Cargando datos REALES desde: {latest_csv.name}")
    
    df = pd.read_csv(latest_csv)
    return df.to_dict("records")

# ==========================================
# MOTOR DE OPTIMIZACIÓN (ORQUESTADOR)
# ==========================================

def assign_gates(flights, gates_config,max_time=10.0)-> AssignmentResult:
    print("🧮 Iniciando motor de optimización avanzado...")
    print(f"📊 Asignando {len(flights)} vuelos a {len(gates_config)} puertas")
    print("🎯 Optimizando: preferencias de aerolíneas + conexiones + uso eficiente\n")
    
    # 1. Ajuste Predictivo con ML
    flights = apply_ml_adjustments(flights)
    
    # 2. Crear Modelo y Variables
    model = cp_model.CpModel()
    x = {
        (i, gate_id): model.NewBoolVar(f"x_{i}_{gate_id}")
        for i in range(len(flights))
        for gate_id in gates_config.keys()
    }
            
    # 3. Agregar Restricciones (Módulo Constraints)
    add_assignment_constraints(model, x, flights, gates_config)
    add_size_constraints(model, x, flights, gates_config)
    add_time_constraints(model, x, flights, gates_config, buffer_time=30)
    
    # 4. Construir Función Objetivo (Módulo Objective)
    penalties = build_objective(model, x, flights, gates_config)
    
    # 5. Resolver (Módulo Solver)
    solver, status = solve_model(model, max_time=max_time)
    
    # 6. Extraer Resultados
    if status in (cp_model.OPTIMAL, cp_model.FEASIBLE):
        print("✅ Solución encontrada!\n")
        assignment = []
        total_penalty_value = 0
        
        for i, flight in enumerate(flights):
            for gate_id in gates_config.keys():
                if solver.Value(x[i, gate_id]) == 1:
                    penalty = penalties[i, gate_id]
                    total_penalty_value += penalty
                    assignment.append({
                        "flight_id": flight["flight_id"], "airline": flight["airline"],
                        "aircraft": flight["aircraft_type"], "passengers": flight["passengers"],
                        "connections": flight.get("connections", 0),"size_required": flight["size_required"],
                        "arrival": flight["arrival_time"], "departure": flight["departure_time"],
                        "gate": gate_id, "gate_size": gates_config[gate_id]["size"],
                        "terminal": gates_config[gate_id]["terminal"],
                        "penalty": penalty, "in_preferred_terminal": flight["airline"] in gates_config[gate_id].get("preferred_airlines", []),
                        "risk_level": flight.get("risk_level", "low"),
                        "buffer_extension": flight.get("buffer_extension", 0),
                         "assigned_runway": flight.get("assigned_runway", "N/A"),
                        "taxi_time_minutes": flight.get("taxi_time_minutes", 0),
                        "estimated_terminal": flight.get("estimated_terminal", gate_info_terminal(gates_config[gate_id]))

                    })
                    break
        return assignment, float(solver.WallTime()), float(total_penalty_value)
    else:
        print("❌ No se encontró solución válida")
        return None, 0, 0

def gate_info_terminal(gate_info):
    """Devuelve la terminal de la puerta asignada (fallback para estimated_terminal)."""
    return gate_info.get("terminal", "A")




# ==========================================
# EJECUCIÓN PRINCIPAL
# ==========================================
if __name__ == "__main__":
    """Ejecuta el pipeline completo de optimización."""
    print("=" * 80)
    print("🛫 AeroMind - Optimizador Avanzado de Puertas")
    print("=" * 80)
    print(f"📂 PROJECT_ROOT: {PROJECT_ROOT}\n")
    
   

    gates = load_gates_config()
    
     # 3. Cargar vuelos (reales o mock)
    flights = load_flights_from_csv()
    if flights is None:
        print("⚠️ No hay CSV disponibles. Usando MOCK_FLIGHTS.")
        flights = MOCK_FLIGHTS

    # Ejecutar
    assignment, solve_time, total_penalty = assign_gates(flights, gates)
    
    if assignment:
        # Validar antes de mostrar
        validate_assignment(assignment, flights, gates)
        print_assignment(assignment, solve_time, total_penalty, len(flights),gates)
        
        # 7. Guardar resultado
        with open(GATE_ASSIGNMENT_RESULT, "w", encoding="utf-8") as f:
          json.dump(assignment, f, indent=2, ensure_ascii=False)
    
        print(f"\n💾 Resultado guardado en: {GATE_ASSIGNMENT_RESULT}")
        print("=" * 80)