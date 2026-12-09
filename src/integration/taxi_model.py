"""
Taxi Time Predictor for DFW Airport.

Arquitectura Dual:
- MODO ML REAL: Carga taxi_time_model.pkl (Random Forest entrenado con 232k vuelos reales).
- MODO FALLBACK: Si el modelo no existe, usa un estimador estocástico calibrado 
  con las pistas reales de DFW y tiempos de rodaje realistas.

Pistas reales de DFW (configuración Sur/Norte):
Sur (70%): 18L, 18R, 17C, 17R
Norte (30%): 36R, 35C, 13R

Para producción: Este módulo se conecta directamente al DataEnricher 
para ajustar la hora de llegada a la puerta (aterrizaje + rodaje).
"""

import os
import joblib
import random
import logging
import pandas as pd
from typing import Tuple, Dict, Optional

logger = logging.getLogger(__name__)

# ==========================================
# RUTAS Y CONFIGURACIÓN
# ==========================================
# Navega desde src/integration/ hasta la raíz del proyecto
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
MODEL_DIR = os.path.join(PROJECT_ROOT, "data", "models")

# Tiempos de rodaje estocásticos de fallback (min, max) basados en topología de DFW
STOCHASTIC_TAXI = {
    "18L": (10, 15), "18R": (15, 22), "17R": (8, 14), "17C": (12, 18),
    "35C": (18, 25), "36R": (18, 25), "13R": (20, 28),
}

# Probabilidad de configuración de viento (70% Sur, 30% Norte)
WIND_CONFIG_PROB = 0.70 


class TaxiTimePredictor:
    """
    Predictor de tiempo de rodaje (Taxi-In) con fallback estocástico.
    """
    
    def __init__(self):
        self.model = None
        self.feature_cols = None
        self.is_real_ml = False
        
        # Intentar cargar el modelo de ML real
        model_path = os.path.join(MODEL_DIR, "taxi_time_model.pkl")
        features_path = os.path.join(MODEL_DIR, "taxi_feature_columns.pkl")
        
        if os.path.exists(model_path) and os.path.exists(features_path):
            try:
                self.model = joblib.load(model_path)
                self.feature_cols = joblib.load(features_path)
                self.is_real_ml = True
                logger.info("✅ Taxi Time Predictor cargado con ML real (RandomForest)")
            except Exception as e:
                logger.warning(f"⚠️ Error cargando modelo de Taxi ML: {e}. Usando fallback estocástico.")
        
        if not self.is_real_ml:
            logger.info("🎲 Taxi Time Predictor en modo estocástico (fallback)")

    def predict(self, features: Dict, terminal_hint: str = "A") -> Tuple[str, int]:
        """
        Predice la pista de aterrizaje y el tiempo de rodaje.
        
        Args:
            features: Diccionario con las features (HOUR, DISTANCE, AIRLINE_TOP_*, etc.)
            terminal_hint: Terminal estimada (A, B, C) para elegir la pista más lógica.
            
        Returns:
            Tuple de (pista_asignada, tiempo_taxi_en_minutos)
        """
        # 1. Elegir pista basada en terminal y configuración de viento
        runway = self._choose_runway(terminal_hint)
        
        # 2. Predecir tiempo de rodaje
        if self.is_real_ml:
            try:

                missing = set(self.feature_cols) - set(features.keys())
                if missing:
                    logger.warning(f"⚠️ Features faltantes en predicción: {missing}. Se rellenarán con 0.")
                    
                # Asegurar que el DataFrame tenga exactamente las columnas del modelo
                row = {col: features.get(col, 0) for col in self.feature_cols}
                X = pd.DataFrame([row])[self.feature_cols]
                
                taxi_min = int(max(5, self.model.predict(X)[0])) # Mínimo 5 min por seguridad
                return runway, taxi_min
            except Exception as e:
                logger.warning(f"⚠️ Predicción ML falló ({e}). Usando fallback estocástico.")
        
        # 3. Fallback estocástico
        lo, hi = STOCHASTIC_TAXI.get(runway, (10, 20))
        return runway, random.randint(lo, hi)

    def _choose_runway(self, terminal: str) -> str:
        """
        Elige una pista basada en la terminal y la configuración de viento predominante.
        """
        south_runways = ["18L", "18R", "17C", "17R"]
        north_runways = ["36R", "35C", "13R"]
        
        # Simular configuración de viento (70% Sur)
        config = "south" if random.random() < WIND_CONFIG_PROB else "north"
        pool = south_runways if config == "south" else north_runways
        
        # Heurística simple: si la terminal es C, preferir 17C/35C si están disponibles
        if terminal == "C" and "17C" in pool:
            return random.choice(["17C", "35C", *pool])
            
        return random.choice(pool)