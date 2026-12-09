"""
Gestor de datos centralizado con caché.
Evita recargar datos en cada navegación entre páginas.
"""

import streamlit as st
import pandas as pd
import json
from pathlib import Path
from typing import Optional, Dict, List
import sys
import os

# Agregar rutas de módulos
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))
sys.path.insert(0, str(project_root / 'src' / 'data_loader'))
sys.path.insert(0, str(project_root / 'src' / 'optimizer'))
sys.path.insert(0, str(project_root / 'src' / 'integration'))
sys.path.insert(0, str(project_root / 'src' / 'simulation'))

from src.data_loader.gate_loader import GateLoader
from src.integration.aodb_adapter import AODBAdapter


@st.cache_data(ttl=300)  # Caché por 5 minutos
def load_gates_config(config_path: str) -> Dict:
    """Carga la configuración de puertas."""
    gate_loader = GateLoader(config_path)
    return {
        'config': gate_loader.load(),
        'layout': gate_loader.get_visual_layout()
    }


@st.cache_data(ttl=600)  # Caché por 10 minutos
def load_batch_data(result_path: str) -> Optional[pd.DataFrame]:
    """Carga datos del modo histórico."""
    try:
        with open(result_path, 'r') as f:
            assignment_data = json.load(f)
        return pd.DataFrame(assignment_data)
    except FileNotFoundError:
        return None


@st.cache_data(ttl=60)  # Caché por 1 minuto (datos en vivo)
def load_live_data(airport_code: str = "DFW", window_size: int = 15) -> Optional[pd.DataFrame]:
    """Carga datos en vivo desde OpenSky."""
    try:
        adapter = AODBAdapter(airport_code=airport_code, provider="opensky")
        adapter.connect()
        live_flights = adapter.get_live_flights()
        adapter.disconnect()
        
        if not live_flights:
            return None
        
        # Ordenar por ETA y tomar ventana rodante
        live_flights.sort(key=lambda x: x.get('arrival_time', '23:59'))
        live_flights = live_flights[:window_size]
        
        return pd.DataFrame(live_flights)
    except Exception as e:
        st.error(f"Error cargando datos en vivo: {e}")
        return None


def time_to_minutes(time_str: str) -> int:
    """Convierte 'HH:MM' a minutos desde medianoche."""
    h, m = map(int, time_str.split(':'))
    return h * 60 + m


def get_gate_status_at_time(gate_id: str, time_minutes: int, df: pd.DataFrame) -> tuple:
    """Obtiene el estado de una puerta en un momento específico."""
    gate_flights = df[df['gate'] == gate_id].copy()
    for _, flight in gate_flights.iterrows():
        arrival_min = time_to_minutes(flight['arrival'])
        departure_min = time_to_minutes(flight['departure'])
        if arrival_min <= time_minutes <= departure_min:
            return 'occupied', flight
        if departure_min < time_minutes <= departure_min + 30:
            return 'buffer', None
    return 'free', None