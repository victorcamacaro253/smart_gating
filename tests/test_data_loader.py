"""
Tests para las utilidades de carga y preprocesamiento de datos.
"""
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from src.data_loader.preprocessor import DataPreprocessor
import pandas as pd


def test_preprocessor_initialization():
    """Verifica que el preprocesador acepta un DataFrame vacío sin romperse."""
    empty_df = pd.DataFrame(columns=[
        'flight_id', 'AIRLINE', 'arrival_time', 'departure_time',
        'connections', 'SCHEDULED_DEPARTURE'
    ])
    preprocessor = DataPreprocessor(empty_df)
    assert preprocessor is not None


def test_preprocessor_sampling():
    """Verifica que el muestreo estratificado no devuelve más vuelos de los solicitados."""
    # 🆕 Columnas en MAYÚSCULAS (como en el dataset real de Kaggle)
    data = {
        'flight_id': range(10),
        'AIRLINE': ['American Airlines'] * 10,  # ✅ MAYÚSCULAS
        'arrival_time': ['08:00'] * 10,
        'departure_time': ['09:00'] * 10,
        'connections': [10] * 10,
        'SCHEDULED_DEPARTURE': [480] * 10,
        'SCHEDULED_ARRIVAL': [540] * 10,
        'DEP_DELAY': [0] * 10,
        'ARR_DELAY': [0] * 10,
        'DISTANCE': [1000] * 10,
        'ORIGIN': ['DFW'] * 10,
        'DEST': ['LAX'] * 10,
    }
    df = pd.DataFrame(data)
    preprocessor = DataPreprocessor(df)
    
    sampled = preprocessor.process(target=5)
    assert len(sampled) <= 5


def test_preprocessor_with_realistic_data():
    """Verifica que el preprocesador maneja datos realistas con múltiples aerolíneas."""
    # 🆕 Columnas en MAYÚSCULAS
    data = {
        'flight_id': range(20),
        'AIRLINE': ['American Airlines'] * 10 + ['United Airlines'] * 10,  # ✅ MAYÚSCULAS
        'arrival_time': ['08:00'] * 10 + ['10:00'] * 10,
        'departure_time': ['09:00'] * 10 + ['11:00'] * 10,
        'connections': [10] * 20,
        'SCHEDULED_DEPARTURE': [480] * 10 + [600] * 10,
        'SCHEDULED_ARRIVAL': [540] * 10 + [660] * 10,
        'DEP_DELAY': [0] * 20,
        'ARR_DELAY': [0] * 20,
        'DISTANCE': [1000] * 20,
        'ORIGIN': ['DFW'] * 20,
        'DEST': ['LAX'] * 10 + ['ORD'] * 10,
    }
    df = pd.DataFrame(data)
    preprocessor = DataPreprocessor(df)
    
    sampled = preprocessor.process(target=10)
    assert len(sampled) <= 10