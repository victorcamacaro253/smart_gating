"""
Servicio A-CDM: Cálculo de hitos y tiempos clave.

Implementa el cálculo de TOBT (Target Off-Block Time) según la especificación
EUROCONTROL, basado en AIBT (Actual In-Block Time) + MTTT (Minimum Turnaround Time).
"""

from typing import Dict, Optional
from datetime import datetime, timedelta
import logging

logger = logging.getLogger(__name__)


# Tiempos mínimos de rotación (MTTT) por tipo de aeronave (minutos)
# Fuente: valores típicos de la industria (EUROCONTROL A-CDM Manual)
MTTT_BY_AIRCRAFT = {
    "Boeing 737": 45,
    "Boeing 777": 75,
    "Boeing 787": 70,
    "Airbus A320": 45,
    "Airbus A321": 50,
    "Embraer E175": 35,
    "CRJ-900": 30,
}
# MTTT por defecto basado en la flota típica de cada aerolínea en DFW
# Fuente: Flotas publicadas de aerolíneas (2024)
MTTT_BY_AIRLINE = {
    "American Airlines": 45,      # Boeing 737, A320 (flota mixta, promedio 45)
    "Envoy Air": 35,              # Embraer E175 (regional)
    "SkyWest Airlines": 35,       # CRJ-900, E175 (regional)
    "United Airlines": 45,        # Boeing 737, A320
    "Delta Air Lines": 45,        # Boeing 737, A320
    "Southwest Airlines": 45,     # Boeing 737 (toda su flota)
    "JetBlue Airways": 45,        # A320, A321
    "Frontier Airlines": 45,      # A320, A321
    "Spirit Airlines": 45,        # A320, A321
    "Air France": 50,             # A330, A350 (widebody, más pasajeros)
    "British Airways": 75,        # Boeing 777, A380 (widebody largo)
    "Lufthansa": 75,              # A340, A350 (widebody)
    "Emirates": 90,               # A380, Boeing 777 (widebody muy largo)
}


# MTTT por defecto si no se conoce el tipo de aeronave
MTTT_DEFAULT = 45

# Tiempo estimado de boarding (minutos)
BOARDING_TIME_ESTIMATED = 30


def calculate_mttt(aircraft_type: str,airline: str = None) -> int:
    """
    Retorna el MTTT basado en tipo de aeronave O aerolínea.
    Prioridad: aircraft_type > airline > default
    """
    # 1. Intentar por tipo de aeronave (si está disponible)
    if aircraft_type and aircraft_type in MTTT_BY_AIRCRAFT:
        return MTTT_BY_AIRCRAFT[aircraft_type]
    
    # 2. Fallback: usar aerolínea (si está disponible)
    if airline and airline in MTTT_BY_AIRLINE:
        return MTTT_BY_AIRLINE[airline]
    
    # 3. Default
    return MTTT_DEFAULT


def time_str_to_minutes(time_str: str) -> int:
    """Convierte 'HH:MM' a minutos desde medianoche."""
    h, m = map(int, time_str.split(':'))
    return h * 60 + m


def minutes_to_time_str(total_minutes: int) -> str:
    """Convierte minutos desde medianoche a 'HH:MM' (maneja cruce de medianoche)."""
    total_minutes = total_minutes % (24 * 60)
    return f"{total_minutes // 60:02d}:{total_minutes % 60:02d}"


def calculate_tobt(
    arrival_time: str,
    aircraft_type: str,
    airline: str = None,
    boarding_duration_minutes: Optional[int] = None,
    boarding_delay_minutes: int = 0,
) -> Dict[str, str]:
    """
    Calcula el TOBT (Target Off-Block Time) basado en AIBT + MTTT.

    Args:
        arrival_time: Hora de llegada a la puerta (AIBT) en formato "HH:MM".
        aircraft_type: Tipo de aeronave (ej. "Boeing 737").
        boarding_duration_minutes: Duración real del boarding (si se conoce).
        boarding_delay_minutes: Retraso adicional por boarding tardío.

    Returns:
        Dict con:
            - aibt: Hora de entrada en calzos (arrival_time).
            - mttt: Minimum Turnaround Time en minutos.
            - tob: Target Off-Block Time calculado.
            - boarding_adjustment: Ajuste por boarding (minutos).
    """
    aibt_minutes = time_str_to_minutes(arrival_time)
    mttt = calculate_mttt(aircraft_type,airline)

    # TOBT base = AIBT + MTTT
    tob_minutes = aibt_minutes + mttt

    # Ajuste por boarding (si el boarding se retrasó más de lo esperado)
    boarding_adjustment = 0
    if boarding_duration_minutes is not None:
        if boarding_duration_minutes > BOARDING_TIME_ESTIMATED:
            boarding_adjustment = boarding_duration_minutes - BOARDING_TIME_ESTIMATED
            tob_minutes += boarding_adjustment

    tob_minutes += boarding_delay_minutes

    return {
        "aibt": arrival_time,
        "mttt": str(mttt),
        "tobt": minutes_to_time_str(tob_minutes),
        "boarding_adjustment": str(boarding_adjustment),
    }


def calculate_tobt_for_flight(flight: Dict, boarding_data: Optional[Dict] = None) -> Dict[str, str]:
    """
    Calcula el TOBT para un vuelo del DataFrame del dashboard.

    Args:
        flight: Diccionario con datos del vuelo (del DataFrame).
        boarding_data: Datos de boarding (si están disponibles del eGate).

    Returns:
        Dict con AIBT, MTTT, TOBT y ajuste por boarding.
    """
    arrival = flight.get("arrival", "00:00")
    aircraft = flight.get("aircraft_type") or flight.get("aircraft", "Boeing 737")
    airline = flight.get("airline", None) 

    boarding_duration = None
    boarding_delay = 0

    if boarding_data:
        boarding_duration = boarding_data.get("boarding_duration_minutes")
        boarding_delay = boarding_data.get("boarding_delay_minutes", 0)

    return calculate_tobt(
        arrival_time=arrival,
        aircraft_type=aircraft,
        airline=airline,
        boarding_duration_minutes=boarding_duration,
        boarding_delay_minutes=boarding_delay,
    )


def enrich_flights_with_tobt(flights_df, boarding_data_map: Optional[Dict[str, Dict]] = None):
    """
    Enriquece un DataFrame de vuelos con columnas AIBT, MTTT y TOBT.

    Args:
        flights_df: DataFrame con columnas 'arrival', 'aircraft', 'flight_id'.
        boarding_data_map: Dict opcional {flight_id: boarding_data}.

    Returns:
        DataFrame enriquecido con columnas 'aibt', 'mttt', 'tobt'.
    """
    import pandas as pd

    if flights_df.empty:
        return flights_df

    aibts = []
    mttts = []
    tobts = []
    adjustments = []

    for _, row in flights_df.iterrows():
        flight = row.to_dict()
        boarding_data = None
        if boarding_data_map:
            boarding_data = boarding_data_map.get(flight.get("flight_id"))

        result = calculate_tobt_for_flight(flight, boarding_data)
        aibts.append(result["aibt"])
        mttts.append(result["mttt"])
        tobts.append(result["tobt"])
        adjustments.append(result["boarding_adjustment"])

    flights_df = flights_df.copy()
    flights_df["aibt"] = aibts
    flights_df["mttt"] = mttts
    flights_df["tobt"] = tobts
    flights_df["boarding_adjustment"] = adjustments

    logger.info(f"✅ TOBT calculado para {len(flights_df)} vuelos")
    return flights_df