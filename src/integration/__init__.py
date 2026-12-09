"""
Capa de integración con sistemas externos de aeropuerto.

Arquitectura dual:
- Modo MOCK: Funciona sin credenciales, ideal para demo y tests
- Modo REAL: Se conecta a APIs/MQTT públicos gratuitos

Fuentes reales gratuitas soportadas:
- OpenSky Network (MQTT): Posiciones ADS-B en tiempo real
- OpenWeatherMap (REST): Clima en aeropuertos
- AviationStack (REST): Vuelos en tiempo real (limitado)
"""

from .aodb_adapter import AODBAdapter
from .dcs_adapter import DCSAdapter
from .mqtt_bridge import MQTTBridge

__all__ = ['AODBAdapter', 'DCSAdapter', 'MQTTBridge']
__version__ = '2.0.0'