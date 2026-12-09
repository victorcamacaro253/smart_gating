"""
Bridge MQTT con soporte para OpenSky Network en tiempo real.

Broker público de OpenSky:
- Host: mqtt.opensky-network.org
- Puerto: 1883 (sin auth) o 8883 (TLS)
- Tópicos: /opensky/states/{lamin}/{lomin}/{lamax}/{lomax}

Requiere: pip install paho-mqtt
Registro gratis: https://opensky-network.org/
"""

import os
import json
import logging
import threading
from typing import Callable, Optional, Dict
from datetime import datetime

logger = logging.getLogger(__name__)

try:
    import paho.mqtt.client as mqtt
    MQTT_AVAILABLE = True
except ImportError:
    MQTT_AVAILABLE = False
    logger.warning("⚠️ paho-mqtt no instalado. Solo modo mock disponible.")


class MQTTBridge:
    """
    Bridge MQTT dual (Mock + Real).
    
    Uso con OpenSky real:
        bridge = MQTTBridge("DFW", provider="opensky")
        bridge.connect()
        bridge.subscribe("flight_updates", callback)
    
    Uso mock (demo):
        bridge = MQTTBridge("DFW")  # provider="mock" por defecto
    """
    
    # Coordenadas de aeropuertos para suscripción OpenSky
    AIRPORT_BOUNDS = {
        "DFW": (32.7, -97.2, 33.1, -96.8),
        "JFK": (40.5, -73.9, 40.8, -73.6),
        "LAX": (33.8, -118.5, 34.1, -118.2),
    }
    
    def __init__(self, airport_code: str = "DFW", 
                 provider: str = "mock",
                 username: Optional[str] = None,
                 password: Optional[str] = None):
        self.airport_code = airport_code
        self.provider = provider
        self.username = username or os.getenv("OPENSKY_USERNAME")
        self.password = password or os.getenv("OPENSKY_PASSWORD")
        self._connected = False
        self._client = None
        self._subscribers: Dict[str, Callable] = {}
        self._listener_thread = None
        
        if not MQTT_AVAILABLE and provider != "mock":
            logger.error("❌ paho-mqtt no disponible. Usando mock.")
            self.provider = "mock"
        
        logger.info(f"🔌 MQTT Bridge inicializado: provider={provider}")
    
    def connect(self, timeout: int = 10) -> bool:
        """Conecta al broker MQTT."""
        if self.provider == "mock":
            self._connected = True
            logger.info("✅ MQTT Bridge en modo MOCK")
            return True
        
        if not MQTT_AVAILABLE:
            return False
        
        try:
            self._client = mqtt.Client(
                client_id=f"aeroflow_{self.airport_code}",
                protocol=mqtt.MQTTv311
            )
            
            if self.username:
                self._client.username_pw_set(self.username, self.password)
            
            self._client.on_connect = self._on_connect
            self._client.on_message = self._on_message
            self._client.on_disconnect = self._on_disconnect
            
            self._client.connect("mqtt.opensky-network.org", 1883, timeout)
            self._client.loop_start()
            
            # Esperar conexión
            import time
            start = time.time()
            while not self._connected and time.time() - start < timeout:
                time.sleep(0.1)
            
            return self._connected
        except Exception as e:
            logger.error(f"❌ Error conectando MQTT: {e}")
            return False
    
    def _on_connect(self, client, userdata, flags, rc):
        if rc == 0:
            self._connected = True
            logger.info(f"✅ Conectado a OpenSky MQTT")
            
            # Suscribirse al bounding box del aeropuerto
            bounds = self.AIRPORT_BOUNDS.get(self.airport_code)
            if bounds:
                lamin, lomin, lamax, lomax = bounds
                topic = f"/opensky/states/{lamin}/{lomin}/{lamax}/{lomax}"
                client.subscribe(topic, qos=0)
                logger.info(f"📡 Suscrito a: {topic}")
        else:
            logger.error(f"❌ Error de conexión MQTT: rc={rc}")
    
    def _on_message(self, client, userdata, msg):
        """Procesa mensajes MQTT de OpenSky."""
        try:
            # OpenSky envía datos en formato JSON con array de estados
            data = json.loads(msg.payload.decode())
            states = data.get("states", [])
            
            for state in states:
                callsign = state[1].strip()
                if callsign:
                    flight_update = {
                        "flight_id": callsign,
                        "latitude": state[6],
                        "longitude": state[5],
                        "altitude": state[7],
                        "velocity": state[9],
                        "heading": state[10],
                        "timestamp": datetime.now().isoformat()
                    }
                    
                    # Notificar a todos los subscribers
                    for callback in self._subscribers.values():
                        try:
                            callback("flight_position", flight_update)
                        except Exception as e:
                            logger.error(f"Error en callback: {e}")
        except Exception as e:
            logger.error(f"Error procesando mensaje MQTT: {e}")
    
    def _on_disconnect(self, client, userdata, rc):
        self._connected = False
        logger.warning(f"⚠️ Desconectado de MQTT (rc={rc})")
    
    def subscribe(self, event_type: str, callback: Callable):
        """Registra un callback para un tipo de evento."""
        self._subscribers[event_type] = callback
        logger.info(f"📡 Subscriber registrado: {event_type}")
    
    def simulate_real_time_update(self):
        """Simula una actualización en tiempo real (modo mock)."""
        if self.provider != "mock":
            return
        
        update = {
            "flight_id": "AA1234",
            "event": "DELAY",
            "new_departure": "10:45",
            "reason": "WEATHER",
            "timestamp": datetime.now().isoformat()
        }
        
        for callback in self._subscribers.values():
            try:
                callback("flight_update", update)
            except Exception as e:
                logger.error(f"Error en callback mock: {e}")
    
    def disconnect(self):
        if self._client:
            self._client.loop_stop()
            self._client.disconnect()
        self._connected = False
        logger.info("🔌 MQTT Bridge desconectado")