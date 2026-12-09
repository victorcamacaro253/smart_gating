"""
Utilidades compartidas del dashboard AeroFlow.
Exponer funciones para que otros módulos puedan importarlas.
"""

from .data_manager import time_to_minutes, get_gate_status_at_time
from .config import *


def minutes_to_time(total_minutes: int) -> str:
    """
    Convierte minutos desde medianoche a formato 'HH:MM'.
    Maneja cruce de medianoche (ej: 1440 -> '00:00').
    """
    total_minutes = total_minutes % (24 * 60)
    return f"{total_minutes // 60:02d}:{total_minutes % 60:02d}"


__all__ = [
    'time_to_minutes',
    'minutes_to_time',
    'get_gate_status_at_time',
]