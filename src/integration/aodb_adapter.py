"""
Adaptador para AODB (Airport Operational Database).

Modo dual:
- MOCK: Datos simulados para demo
- REAL: Conecta a AviationStack API (100 req/día gratis)
        o OpenSky Network (ilimitado, solo posiciones)

APIs gratuitas soportadas:
- AviationStack: https://aviationstack.com/ (registro gratis)
- OpenSky: https://opensky-network.org/ (registro gratis)
"""

import os
import logging
import requests
from typing import List, Dict, Optional
from datetime import datetime, timedelta

try:
    from src.integration.taxi_model import TaxiTimePredictor
except ImportError:
    from taxi_model import TaxiTimePredictor  # Fallback para ejecución directa de scripts

logger = logging.getLogger(__name__)


class AODBAdapter:
    """
    Adaptador AODB con modo dual (Mock/Real).
    """
    
    def __init__(self, airport_code: str = "DFW", 
                 provider: str = "mock",
                 api_key: Optional[str] = None,
                 username: Optional[str] = None,
                 password: Optional[str] = None):
        self.airport_code = airport_code
        self.provider = provider
        self.api_key = api_key or os.getenv("AVIATIONSTACK_API_KEY")
        self.username = username or os.getenv("OPENSKY_USERNAME")
        self.password = password or os.getenv("OPENSKY_PASSWORD")
        self._connected = False
        
        # 🆕 Usamos el nuevo Predictor con fallback estocástico
        self.taxi_predictor = TaxiTimePredictor()
        
        if provider == "mock":
            logger.info(f"🔌 AODB Adapter inicializado en modo MOCK para {airport_code}")
        else:
            logger.info(f"🔌 AODB Adapter inicializado en modo REAL ({provider}) para {airport_code}")
    
    def connect(self) -> bool:
        """Establece conexión según el provider."""
        if self.provider == "mock":
            self._connected = True
            return True
        
        if self.provider == "aviationstack":
            if not self.api_key:
                logger.warning("⚠️ No hay API key para AviationStack. Usando mock.")
                self.provider = "mock"
                return self.connect()
            self._connected = True
            logger.info("✅ Conectado a AviationStack API")
            return True
        
        if self.provider == "opensky":
            if not self.username:
                logger.warning("⚠️ No hay credenciales OpenSky. Usando mock.")
                self.provider = "mock"
                return self.connect()
            self._connected = True
            logger.info("✅ Conectado a OpenSky Network")
            return True
        
        return False
    
    def get_live_flights(self) -> List[Dict]:
        """Obtiene vuelos en vivo según el provider."""
        if not self._connected:
            self.connect()
        
        if self.provider == "mock":
            return self._mock_flights()
        elif self.provider == "aviationstack":
            return self._fetch_aviationstack()
        elif self.provider == "opensky":
            return self._fetch_opensky()
        return []
    
    def _fetch_aviationstack(self) -> List[Dict]:
        """Obtiene vuelos desde AviationStack API."""
        try:
            url = "http://api.aviationstack.com/v1/flights"
            params = {
                "access_key": self.api_key,
                "dep_iata": self.airport_code,
                "limit": 50
            }
            response = requests.get(url, params=params, timeout=10)
            response.raise_for_status()
            data = response.json()
            
            flights = []
            for item in data.get("data", []):
                dep = item.get("departure", {})
                arr = item.get("arrival", {})
                flights.append({
                    "flight_id": item.get("flight", {}).get("iata", "UNK"),
                    "airline": item.get("airline", {}).get("name", "Unknown"),
                    "aircraft_type": "Boeing 737",
                    "size_required": "medium",
                    "arrival_time": arr.get("scheduled", "00:00")[11:16] if arr.get("scheduled") else "00:00",
                    "departure_time": dep.get("scheduled", "00:00")[11:16] if dep.get("scheduled") else "00:00",
                    "status": dep.get("status", "scheduled"),
                    "origin": dep.get("iata", ""),
                    "destination": arr.get("iata", ""),
                    "timestamp": datetime.now().isoformat()
                })
            logger.info(f"✈️ Obtenidos {len(flights)} vuelos reales de AviationStack")
            return flights
        except Exception as e:
            logger.error(f"❌ Error con AviationStack: {e}. Fallback a mock.")
            return self._mock_flights()
    
    def _fetch_opensky(self) -> List[Dict]:
        """Obtiene posiciones de aviones cerca del aeropuerto desde OpenSky."""
        try:
            airport_coords = {
                "DFW": (32.8968, -97.0380),
                "JFK": (40.6413, -73.7781),
                "LAX": (33.9416, -118.4085),
            }
            lat, lon = airport_coords.get(self.airport_code, (0, 0))
            
            url = "https://opensky-network.org/api/states/all"
            params = {
                "lamin": lat - 0.5, "lomin": lon - 0.5,
                "lamax": lat + 0.5, "lomax": lon + 0.5
            }
            response = requests.get(url, params=params, timeout=10,
                                    auth=(self.username, self.password))
            response.raise_for_status()
            data = response.json()
            
            raw_states = []
            for state in data.get("states", []):
                callsign = (state[1] or "").strip()
                if not callsign:
                    continue
                raw_states.append({
                    "flight_id": callsign,
                    "latitude": state[6],
                    "longitude": state[5],
                    "altitude": state[7],
                    "velocity": state[9],
                    "heading": state[10],
                })
            
            # Enriquecer con información de dominio (aquí se usa el ML real)
            from data_enricher import DataEnricher
            enricher = DataEnricher(self.airport_code)
            enriched_flights = enricher.enrich(raw_states)
            
            logger.info(f"✈️ OpenSky: {len(raw_states)} crudos → {len(enriched_flights)} enriquecidos")
            return enriched_flights
            
        except Exception as e:
            logger.error(f"❌ Error con OpenSky: {e}. Fallback a mock.")
            return self._mock_flights()
    
    def _mock_flights(self) -> List[Dict]:
        """Datos mock realistas, con taxi time estimado vía Predictor."""
        now = datetime.now()
        airlines = [
            ("American Airlines", "A", "medium", "Boeing 737", 160),
            ("Envoy Air", "A", "small", "Embraer E175", 80),
            ("United Airlines", "B", "medium", "Boeing 737", 160),
            ("Delta Air Lines", "B", "medium", "Boeing 737", 160),
            ("Southwest Airlines", "C", "medium", "Boeing 737", 160),
        ]
        flights = []
        for i in range(5):
            airline, terminal, size, aircraft, pax = airlines[i % len(airlines)]
            
            # 🆕 Usar el predictor para el mock también (ML real o fallback estocástico)
            mock_features = {
                "HOUR": now.hour, "DAY_OF_WEEK": now.weekday(), "MONTH": now.month,
                "DISTANCE": 800, "SCHEDULED_TIME": 120, "IS_PEAK": 1, "IS_WEEKEND": 0,
                "AIRLINE_TOP_AA": 1 if "American" in airline else 0,
                "AIRLINE_TOP_DL": 1 if "Delta" in airline else 0,
                "AIRLINE_TOP_UA": 1 if "United" in airline else 0,
                "AIRLINE_TOP_WN": 1 if "Southwest" in airline else 0,
                "AIRLINE_TOP_B6": 0, "AIRLINE_TOP_NK": 0, "AIRLINE_TOP_EV": 1 if "Envoy" in airline else 0,
                "AIRLINE_TOP_MQ": 0, "AIRLINE_OTHER": 0,
                "MONTH_1": 0, "MONTH_3": 0, "MONTH_6": 0, "MONTH_7": 0, "MONTH_8": 0, "MONTH_12": 0,
            }
            runway, taxi_time = self.taxi_predictor.predict(mock_features, terminal)
            
            arrival_dt = now + timedelta(minutes=15 + taxi_time)
            departure_dt = arrival_dt + timedelta(minutes=90)
            
            flights.append({
                "flight_id": f"AA{1000 + i}",
                "airline": airline,
                "aircraft_type": aircraft,
                "size_required": size,
                "arrival_time": arrival_dt.strftime("%H:%M"),       # 🆕 Nombre de campo consistente
                "departure_time": departure_dt.strftime("%H:%M"),   # 🆕 Nombre de campo consistente
                "status": "ON_TIME",
                "passengers": pax,
                "connections": 20 + i * 5,
                "origin": "LAX",
                "destination": "JFK",
                "estimated_terminal": terminal,
                "assigned_runway": runway,
                "taxi_time_minutes": taxi_time,
                "timestamp": now.isoformat(),
            })
        return flights
    
    def disconnect(self):
        self._connected = False