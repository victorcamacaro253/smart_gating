"""
Datos de ejemplo (Mock) para pruebas y desarrollo.

Este módulo contiene datos ficticios que se usan como fallback
cuando no hay datos reales disponibles (CSV, API en vivo, etc.).
Mantiene el orquestador limpio y enfocado solo en la lógica.
"""

from typing import List, Dict, Any,TypeAlias

# Alias de tipos para legibilidad
FlightDict: TypeAlias = Dict[str, Any]
GateDict: TypeAlias = Dict[str, Any]


# ==========================================
# PUERTAS DE EJEMPLO (Fallback si no hay config)
# ==========================================
MOCK_GATES: Dict[str, GateDict] = {
    # Terminal A (American Airlines / British Airways)
    "A1": {"size": "large", "terminal": "A", "preferred_airlines": ["American Airlines", "British Airways"]},
    "A2": {"size": "large", "terminal": "A", "preferred_airlines": ["American Airlines", "British Airways"]},
    "A3": {"size": "medium", "terminal": "A", "preferred_airlines": ["American Airlines"]},
    "A4": {"size": "medium", "terminal": "A", "preferred_airlines": ["American Airlines"]},
    "A5": {"size": "medium", "terminal": "A", "preferred_airlines": ["American Airlines"]},
    "A6": {"size": "small", "terminal": "A", "preferred_airlines": ["American Airlines"]},
    
    # Terminal B (United / Delta)
    "B1": {"size": "large", "terminal": "B", "preferred_airlines": ["United Airlines", "Delta Air Lines"]},
    "B2": {"size": "medium", "terminal": "B", "preferred_airlines": ["United Airlines", "Delta Air Lines"]},
    "B3": {"size": "medium", "terminal": "B", "preferred_airlines": ["United Airlines", "Delta Air Lines"]},
    "B4": {"size": "medium", "terminal": "B", "preferred_airlines": ["United Airlines", "Delta Air Lines"]},
    "B5": {"size": "small", "terminal": "B", "preferred_airlines": ["United Airlines", "Delta Air Lines"]},
    
    # Terminal C (Southwest / JetBlue)
    "C1": {"size": "medium", "terminal": "C", "preferred_airlines": ["Southwest Airlines", "JetBlue Airways"]},
    "C2": {"size": "medium", "terminal": "C", "preferred_airlines": ["Southwest Airlines", "JetBlue Airways"]},
    "C3": {"size": "medium", "terminal": "C", "preferred_airlines": ["Southwest Airlines", "JetBlue Airways"]},
    "C4": {"size": "small", "terminal": "C", "preferred_airlines": ["Southwest Airlines", "JetBlue Airways"]},
    
    # 🆕 Puertas remotas de contingencia (Soft Constraints)
    "REMOTE_1": {"size": "large", "terminal": "REMOTE", "preferred_airlines": []},
    "REMOTE_2": {"size": "large", "terminal": "REMOTE", "preferred_airlines": []},
    "REMOTE_3": {"size": "large", "terminal": "REMOTE", "preferred_airlines": []},
}


# ==========================================
# VUELOS DE EJEMPLO (Mock de 12 vuelos variados)
# ==========================================
MOCK_FLIGHTS: List[FlightDict] = [
    {
        "flight_id": "AA1234",
        "aircraft_type": "Boeing 777",
        "size_required": "large",
        "arrival_time": "08:00",
        "departure_time": "09:30",
        "airline": "American Airlines",
        "passengers": 300,
        "connections": 45,
    },
    {
        "flight_id": "UA5678",
        "aircraft_type": "Airbus A320",
        "size_required": "medium",
        "arrival_time": "08:30",
        "departure_time": "10:00",
        "airline": "United Airlines",
        "passengers": 180,
        "connections": 20,
    },
    {
        "flight_id": "DL9012",
        "aircraft_type": "Boeing 737",
        "size_required": "medium",
        "arrival_time": "09:00",
        "departure_time": "10:30",
        "airline": "Delta Air Lines",
        "passengers": 150,
        "connections": 15,
    },
    {
        "flight_id": "SW3456",
        "aircraft_type": "Boeing 737",
        "size_required": "medium",
        "arrival_time": "09:30",
        "departure_time": "11:00",
        "airline": "Southwest Airlines",
        "passengers": 143,
        "connections": 5,
    },
    {
        "flight_id": "AA7890",
        "aircraft_type": "Airbus A321",
        "size_required": "medium",
        "arrival_time": "10:00",
        "departure_time": "11:30",
        "airline": "American Airlines",
        "passengers": 190,
        "connections": 35,
    },
    {
        "flight_id": "JB2345",
        "aircraft_type": "Embraer E175",
        "size_required": "small",
        "arrival_time": "10:30",
        "departure_time": "12:00",
        "airline": "JetBlue Airways",
        "passengers": 70,
        "connections": 8,
    },
    {
        "flight_id": "UA6789",
        "aircraft_type": "Boeing 787",
        "size_required": "large",
        "arrival_time": "11:00",
        "departure_time": "13:00",
        "airline": "United Airlines",
        "passengers": 250,
        "connections": 60,
    },
    {
        "flight_id": "DL1357",
        "aircraft_type": "Airbus A319",
        "size_required": "small",
        "arrival_time": "11:30",
        "departure_time": "13:00",
        "airline": "Delta Air Lines",
        "passengers": 120,
        "connections": 12,
    },
    {
        "flight_id": "AA2468",
        "aircraft_type": "Boeing 737",
        "size_required": "medium",
        "arrival_time": "12:00",
        "departure_time": "13:30",
        "airline": "American Airlines",
        "passengers": 160,
        "connections": 25,
    },
    {
        "flight_id": "SW9753",
        "aircraft_type": "Boeing 737",
        "size_required": "medium",
        "arrival_time": "12:30",
        "departure_time": "14:00",
        "airline": "Southwest Airlines",
        "passengers": 143,
        "connections": 10,
    },
    {
        "flight_id": "BA456",
        "aircraft_type": "Boeing 777",
        "size_required": "large",
        "arrival_time": "14:00",
        "departure_time": "16:00",
        "airline": "British Airways",
        "passengers": 280,
        "connections": 90,
    },
    {
        "flight_id": "UA1122",
        "aircraft_type": "Boeing 737",
        "size_required": "medium",
        "arrival_time": "14:30",
        "departure_time": "16:00",
        "airline": "United Airlines",
        "passengers": 150,
        "connections": 18,
    },
]