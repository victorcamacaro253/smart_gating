"""
Capa de acceso a datos para AeroFlow.

Proporciona una abstracción profesional sobre la carga, validación y
preprocesamiento de datos de vuelos y configuración de puertas.

Diseño:
    FlightLoader      → Carga y valida CSV de vuelos (Repository Pattern)
    GateLoader        → Carga configuración de puertas (Config Loader)
    DataPreprocessor  → Limpieza, filtrado y feature engineering (Service Layer)

Uso típico:
    from data_loader import FlightLoader, GateLoader, DataPreprocessor

    flights = FlightLoader("data/raw/flights.csv").load()
    gates   = GateLoader("config/airport_config.json").load()
    processed = DataPreprocessor(flights).process(target=80)
"""

from .flight_loader import FlightLoader, FlightSchemaError
from .gate_loader import GateLoader, GateConfigError
from .preprocessor import DataPreprocessor

__all__ = [
    'FlightLoader',
    'FlightSchemaError',
    'GateLoader',
    'GateConfigError',
    'DataPreprocessor',
]

__version__ = '1.0.0'