"""
Enriquecedor de datos v2: Convierte posiciones ADS-B (OpenSky) 
en formato utilizable por el optimizador de puertas.

Mejoras v2:
- Mapeo ICAO extendido y consolidado.
- Filtrado robusto de aviación general y carga.
- Inferencia de tamaño basada en aerolínea (fallback a física).
- Heurística de tiempos corregida (matemática de fechas robusta con módulo 1440).
- Normalización de callsigns (AA0013 → AAL0013).
- Hash determinista (hashlib) para variación realista reproducible.
"""

import logging
import re
import hashlib
from typing import List, Dict, Any, Optional, Tuple
from datetime import datetime

# Importación absoluta estándar (asumiendo ejecución desde la raíz del proyecto)
try:
    from src.integration.taxi_model import TaxiTimePredictor
except ImportError:
    # Fallback solo para ejecución directa de scripts fuera del paquete
    from taxi_model import TaxiTimePredictor

logger = logging.getLogger(__name__)


class DataEnricher:
    """
    Enriquece datos ADS-B crudos con información de dominio aeronáutico.
    Aplica reglas de negocio de DFW (KDFW) para filtrar y preparar datos.
    """
    
    # ==========================================
    # CONSTANTES DE DOMINIO (DFW)
    # ==========================================
    
    # Whitelist estricta de aerolíneas comerciales que operan puertas en DFW
    COMMERCIAL_AIRLINES_DFW = {
        "AAL", "JIA", "ENY", "PDT", "ASH", "SKW",  # American Group / Regionales
        "DAL", "UAL", "FFT", "NKS", "ASA",         # Otras nacionales
        "BAW", "CPA", "ACA", "AFR", "DLH", "KLM",  # Internacionales
        "QFA", "UAE", "JAL", "KAL"
    }
    
    CARGO_AIRLINES = {"FDX", "UPS", "GTI"}  # FedEx, UPS, Atlas Air

    # Mapeo ICAO a Nombre de Aerolínea y Tamaño Típico
    AIRLINE_METADATA = {
        "AAL": {"name": "American Airlines", "size": "medium"},
        "UAL": {"name": "United Airlines", "size": "medium"},
        "DAL": {"name": "Delta Air Lines", "size": "medium"},
        "SWA": {"name": "Southwest Airlines", "size": "medium"},
        "JBU": {"name": "JetBlue Airways", "size": "medium"},
        "NKS": {"name": "Spirit Airlines", "size": "medium"},
        "FFT": {"name": "Frontier Airlines", "size": "medium"},
        "ASA": {"name": "Alaska Airlines", "size": "medium"},
        "ENY": {"name": "Envoy Air", "size": "small"},
        "SKW": {"name": "SkyWest Airlines", "size": "small"},
        "RPA": {"name": "Republic Airways", "size": "small"},
        "JIA": {"name": "PSA Airlines", "size": "small"},
        "PDT": {"name": "Piedmont Airlines", "size": "small"},
        "ASH": {"name": "Mesa Airlines", "size": "small"},
        "BAW": {"name": "British Airways", "size": "large"},
        "DLH": {"name": "Lufthansa", "size": "large"},
        "AFR": {"name": "Air France", "size": "large"},
        "UAE": {"name": "Emirates", "size": "large"},
        "KAL": {"name": "Korean Air", "size": "large"},
    }
    
    HUB_AIRLINES = {"American Airlines", "Envoy Air", "SkyWest Airlines", "PSA Airlines", "Piedmont Airlines", "Mesa Airlines"}
    
    PASSENGERS_BY_SIZE = {"large": 280, "medium": 160, "small": 80}
    AIRCRAFT_BY_SIZE = {"large": "Boeing 777", "medium": "Boeing 737", "small": "Embraer E175"}
    
    # Mapeo IATA (2 letras) a ICAO (3 letras) para normalización
    IATA_TO_ICAO = {
        "AA": "AAL", "UA": "UAL", "DL": "DAL", "WN": "SWA",
        "B6": "JBU", "NK": "NKS", "F9": "FFT", "AS": "ASA",
        "BA": "BAW", "AC": "ACA", "AF": "AFR", "LH": "DLH",
        "KL": "KLM", "SK": "SAS", "FR": "RYR", "U2": "EZY", "IB": "IBE", "AZ": "AZA",
    }

    def __init__(self, airport_code: str = "DFW"):
        self.airport_code = airport_code
        self.taxi_predictor = TaxiTimePredictor()
        self.stats = {
            "total_received": 0,
            "filtered_general_aviation": 0,
            "filtered_cargo": 0,
            "filtered_non_commercial": 0,
            "enriched": 0,
            "skipped": 0
        }
    
    def enrich(self, raw_states: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        Enriquece una lista de estados ADS-B crudos.
        Filtra aviación general y carga automáticamente.
        """
        enriched = []
        self.stats["total_received"] = len(raw_states)
        
        for state in raw_states:
            try:
                callsign = state.get("flight_id", "").strip()
                
                # Paso 1: Filtrar aviación general (ej. N123AB)
                if self._is_general_aviation(callsign):
                    self.stats["filtered_general_aviation"] += 1
                    continue
                
                # Paso 2: Enriquecer datos individuales
                flight = self._enrich_single(state)
                if not flight:
                    self.stats["skipped"] += 1
                    continue

                # Paso 3: Filtrar carga
                prefix = callsign[:3].upper()
                if prefix in self.CARGO_AIRLINES:
                    self.stats["filtered_cargo"] += 1
                    continue

                # Paso 4: Filtrar no comerciales de DFW
                if not self._is_commercial_dfw(callsign):
                    self.stats["filtered_non_commercial"] += 1
                    continue
                
                enriched.append(flight)
                self.stats["enriched"] += 1
                
            except Exception as e:
                logger.warning(f"⚠️ Error enriqueciendo {state.get('flight_id', 'UNKNOWN')}: {e}")
                self.stats["skipped"] += 1
        
        logger.info(
            f"✨ Enriquecimiento: {self.stats['total_received']} recibidos → "
            f"{self.stats['filtered_general_aviation']} GA filtrados → "
            f"{self.stats['filtered_cargo']} carga filtrados → "
            f"{self.stats['filtered_non_commercial']} no comerciales → "
            f"{self.stats['enriched']} enriquecidos"
        )
        return enriched
    
    # ==========================================
    # MÉTODOS DE FILTRADO Y VALIDACIÓN
    # ==========================================

    def _is_general_aviation(self, callsign: str) -> bool:
        """Detecta aviación general por patrón de matrícula (ej. N500SA)."""
        if not callsign:
            return True
        if re.match(r'^N[A-Z0-9]{1,5}$', callsign.upper()):
            return True
        if len(callsign) < 4:
            return True
        return False

    def _is_commercial_dfw(self, callsign: str) -> bool:
        """Verifica si el callsign pertenece a una aerolínea comercial en DFW."""
        if not callsign or len(callsign) < 3:
            return False
        
        prefix = callsign[:3].upper()
        if prefix not in self.COMMERCIAL_AIRLINES_DFW:
            return False
        
        # Formato válido: 3 letras + números
        return bool(re.match(r'^[A-Z]{3}\d+$', callsign.upper()))
    
    # ==========================================
    # MÉTODOS DE ENRIQUECIMIENTO
    # ==========================================

    def _normalize_callsign(self, callsign: str) -> str:
        """Normaliza callsigns mal formateados (ej. AA0013 → AAL0013)."""
        match = re.match(r'^([A-Z]{2})(\d+)$', callsign.upper())
        if match:
            iata, number = match.groups()
            if iata in self.IATA_TO_ICAO:
                return f"{self.IATA_TO_ICAO[iata]}{number.zfill(4)}"
        return callsign.upper()
    
    def _get_deterministic_jitter(self, seed_str: str, max_offset: int) -> int:
        """
        Genera un offset determinista (mismo resultado en cada ejecución) 
        para simular variabilidad realista sin usar hash() aleatorio de Python.
        """
        hash_hex = hashlib.md5(seed_str.encode()).hexdigest()
        return (int(hash_hex, 16) % (max_offset * 2)) - max_offset

    def _estimate_terminal(self, airline: str) -> str:
        """Infiere la terminal más probable según la aerolínea."""
        terminal_map = {
            "American Airlines": "A", "Envoy Air": "A", "SkyWest Airlines": "A",
            "PSA Airlines": "A", "Piedmont Airlines": "A", "Mesa Airlines": "A",
            "United Airlines": "B", "Delta Air Lines": "B",
            "Southwest Airlines": "C", "JetBlue Airways": "C", "Spirit Airlines": "C",
            "British Airways": "D", "Lufthansa": "D", "Air France": "D",
        }
        return terminal_map.get(airline, "A")
    
    def _infer_size_by_physics(self, velocity: float, altitude: float) -> str:
        """Infiere tamaño por física de vuelo (fallback si no hay metadata)."""
        if velocity >= 220 and altitude >= 35000:
            return "large"
        elif velocity >= 180 and altitude >= 25000:
            return "medium"
        return "small"

    def _build_ml_features(self, size: str, arrival_h: int, airline: str, terminal: str) -> Dict[str, Any]:
        """Construye el diccionario de features para el modelo de Taxi Time."""
        return {
            "HOUR": arrival_h,
            "DAY_OF_WEEK": 2,
            "MONTH": 11,
            "DISTANCE": 1200 if size == "large" else (800 if size == "medium" else 300),
            "SCHEDULED_TIME": 180 if size == "large" else (120 if size == "medium" else 60),
            "IS_PEAK": 1 if (6 <= arrival_h < 9 or 16 <= arrival_h < 20) else 0,
            "IS_WEEKEND": 0,
            "AIRLINE_TOP_AA": 1 if "American" in airline else 0,
            "AIRLINE_TOP_DL": 1 if "Delta" in airline else 0,
            "AIRLINE_TOP_UA": 1 if "United" in airline else 0,
            "AIRLINE_TOP_WN": 1 if "Southwest" in airline else 0,
            "AIRLINE_TOP_B6": 1 if "JetBlue" in airline else 0,
            "AIRLINE_TOP_NK": 1 if "Spirit" in airline else 0,
            "AIRLINE_TOP_EV": 1 if "Envoy" in airline or "PSA" in airline else 0,
            "AIRLINE_TOP_MQ": 1 if "Eagle" in airline else 0,
            "AIRLINE_OTHER": 1 if airline == "Regional/Charter" else 0,
            "MONTH_1": 0, "MONTH_3": 0, "MONTH_6": 0,
            "MONTH_7": 0, "MONTH_8": 0, "MONTH_12": 0,
        }

    def _estimate_gate_times(self, state: Dict[str, Any]) -> Tuple[str, str]:
        """
        Estima arrival/departure basado en fase de vuelo.
        🆕 CORREGIDO: Matemática robusta para cruce de medianoche y jitter determinista.
        """
        now = datetime.now()
        altitude = state.get("altitude") or 0
        callsign = state.get("flight_id", "UNKNOWN")
        
        # 1. Determinar tiempo base según fase de vuelo
        if altitude < 5000:
            base_arrival_min = 15      # Aterrizando
        elif altitude < 20000:
            base_arrival_min = 45      # Aproximación/Ascenso
        elif altitude < 35000:
            base_arrival_min = 75      # Descenso/Ascenso medio
        else:
            base_arrival_min = 90      # Crucero
        
        # 2. Agregar variación realista DETERMINISTA (mismo vuelo = mismo jitter siempre)
        jitter = self._get_deterministic_jitter(callsign, max_offset=60)
        final_arrival_min = max(15, base_arrival_min + jitter)
        
        # La duración en puerta es de 90 minutos + variación pequeña
        gate_time = 90 + self._get_deterministic_jitter(callsign + "gate", max_offset=15)
        final_departure_min = final_arrival_min + gate_time
        
        # 3. 🆕 MATEMÁTICA ROBUSTA: Convertir todo a minutos totales del día
        now_minutes = (now.hour * 60) + now.minute
        
        # Sumar y aplicar módulo 1440 (24h * 60m) para manejar cruce de medianoche perfectamente
        arr_total = (now_minutes + final_arrival_min) % 1440
        dep_total = (now_minutes + final_departure_min) % 1440
        
        # Convertir de vuelta a formato HH:MM
        arrival_str = f"{arr_total // 60:02d}:{arr_total % 60:02d}"
        departure_str = f"{dep_total // 60:02d}:{dep_total % 60:02d}"
        
        return arrival_str, departure_str

    def _enrich_single(self, state: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Enriquece un solo vuelo con reglas de negocio y ML."""
        raw_callsign = state.get("flight_id", "").strip()
        if not raw_callsign:
            return None
        
        callsign = self._normalize_callsign(raw_callsign)
        prefix = callsign[:3]
        
        # 1. Metadata de aerolínea
        metadata = self.AIRLINE_METADATA.get(prefix, {"name": "Regional/Charter", "size": "medium"})
        airline = metadata["name"]
        size = metadata["size"]
        
        # Fallback a física si no hay metadata
        if airline == "Regional/Charter":
            size = self._infer_size_by_physics(
                velocity=state.get("velocity") or 0,
                altitude=state.get("altitude") or 0
            )
        
        # 2. Estimación de tiempos (llamando al método corregido)
        arrival_str, departure_str = self._estimate_gate_times(state)
        arrival_h = int(arrival_str.split(':')[0])
        
        # 3. ML: Predicción de Taxi Time
        estimated_terminal = self._estimate_terminal(airline)
        features = self._build_ml_features(size, arrival_h, airline, estimated_terminal)
        runway, taxi_minutes = self.taxi_predictor.predict(features, estimated_terminal)
        
        # Ajustar hora de llegada a la PUERTA (aterrizaje + rodaje)
        # Convertimos arrival_str a minutos totales, sumamos taxi, y volvemos a formato HH:MM
        arr_h, arr_m = map(int, arrival_str.split(':'))
        gate_arrival_total = ((arr_h * 60 + arr_m) + taxi_minutes) % 1440
        gate_arrival_str = f"{gate_arrival_total // 60:02d}:{gate_arrival_total % 60:02d}"
        
        # 4. Conexiones
        connections = (35 + self._get_deterministic_jitter(callsign, 40)) if airline in self.HUB_AIRLINES else (5 + self._get_deterministic_jitter(callsign, 25))

        return {
            "flight_id": callsign,
            "airline": airline,
            "aircraft_type": self.AIRCRAFT_BY_SIZE[size],
            "size_required": size,
            "arrival_time": gate_arrival_str,
            "departure_time": departure_str,
            "passengers": self.PASSENGERS_BY_SIZE[size],
            "connections": connections,
            "estimated_terminal": estimated_terminal,
            "assigned_runway": runway,
            "taxi_time_minutes": taxi_minutes,
            "source": "opensky_adsb",
            "latitude": state.get("latitude"),
            "longitude": state.get("longitude"),
            "altitude_ft": state.get("altitude"),
            "ground_speed_kts": state.get("velocity"),
            "heading": state.get("heading"),
        }
    
    def get_stats(self) -> Dict[str, int]:
        return self.stats.copy()