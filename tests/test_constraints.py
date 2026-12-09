"""
Tests para el servicio A-CDM (Cálculo de TOBT y conversión de tiempos).
"""
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from src.simulation.acdm_service import calculate_tobt, time_str_to_minutes, minutes_to_time_str

def test_time_str_to_minutes():
    """Prueba la conversión de HH:MM a minutos."""
    assert time_str_to_minutes("00:00") == 0
    assert time_str_to_minutes("01:30") == 90
    assert time_str_to_minutes("23:59") == 1439

def test_minutes_to_time_str_midnight_wrap():
    """Prueba el cruce de medianoche (ej. 24:10 -> 00:10)."""
    assert minutes_to_time_str(24 * 60 + 10) == "00:10"
    assert minutes_to_time_str(25 * 60) == "01:00"

def test_tobt_calculation_basic():
    """Prueba el cálculo básico de TOBT (AIBT + MTTT)."""
    # Boeing 737 = 45 min de MTTT
    result = calculate_tobt("10:00", "Boeing 737")
    assert result['aibt'] == "10:00"
    assert result['mttt'] == "45"
    assert result['tobt'] == "10:45"

def test_tobt_calculation_widebody():
    """Prueba el cálculo para aeronaves widebody (75 min)."""
    result = calculate_tobt("23:30", "Boeing 777")
    assert result['mttt'] == "75"
    assert result['tobt'] == "00:45" # Cruce de medianoche correcto