"""
Servicio de predicción de retrasos usando Machine Learning.
"""
import joblib
import os
import pandas as pd

# Configuración global del modelo
MODEL_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "data", "models")
ML_LOADED = False
regressor = None
feature_columns = []

def load_ml_model():
    """Carga el modelo de ML al iniciar el servicio"""
    global ML_LOADED, regressor, feature_columns
    try:
        if os.path.exists(MODEL_DIR):
            regressor = joblib.load(os.path.join(MODEL_DIR, "delay_regressor.pkl"))
            feature_columns = joblib.load(os.path.join(MODEL_DIR, "feature_columns.pkl"))
            ML_LOADED = True
            print("✅ Modelo de ML de retrasos cargado exitosamente.")
        else:
            print("⚠️ Modelo de ML no encontrado. Ejecuta train_delay_model.py primero.")
    except Exception as e:
        print(f"⚠️ Error cargando modelo de ML: {e}")

def predict_delay(flight):
    """Predice el retraso en minutos para un vuelo dado"""
    if not ML_LOADED or regressor is None:
        return 0.0
    
    dep_time_str = flight.get('departure_time', '12:00')
    try:
        dep_h, dep_m = map(int, dep_time_str.split(':'))
    except:
        dep_h, dep_m = 12, 0
        
    size = flight.get('size_required', 'medium')
    airline = flight.get('airline', '').upper()
    
    # Lógica de congestión horaria
    if 6 <= dep_h < 9 or 16 <= dep_h < 19: congestion = 'very_high'
    elif 9 <= dep_h < 16: congestion = 'high'
    elif 19 <= dep_h < 22: congestion = 'medium'
    else: congestion = 'low'
        
    month = 3 # Asumido para el dataset de demo
    if month in [6, 7, 8]: peak_season = 'summer'
    elif month in [11, 12]: peak_season = 'holiday'
    else: peak_season = 'regular'
        
    features = {
        'HOUR': dep_h, 'DAY_OF_WEEK': 2, 'DISTANCE': 1200 if size == 'large' else (800 if size == 'medium' else 300),
        'MONTH': month, 'SCHEDULED_AIR_TIME': 180 if size == 'large' else (120 if size == 'medium' else 60),
        'IS_HOLIDAY': 0, 'IS_WEEKEND': 0,
        f'CONGESTION_LEVEL_{congestion}': 1, f'PEAK_SEASON_{peak_season}': 1,
        'AIRLINE_TOP_AA': 1 if 'AMERICAN' in airline else 0, 'AIRLINE_TOP_DL': 1 if 'DELTA' in airline else 0,
        'AIRLINE_TOP_UA': 1 if 'UNITED' in airline else 0, 'AIRLINE_TOP_WN': 1 if 'SOUTHWEST' in airline else 0,
        'AIRLINE_TOP_EV': 1 if 'EXPRESSJET' in airline else 0, 'AIRLINE_TOP_MQ': 1 if 'ENVOY' in airline else 0,
        'AIRLINE_TOP_NK': 1 if 'SPIRIT' in airline else 0,
        'DEST_TOP_DFW': 1, 'DEST_TOP_LAX': 0, 'DEST_TOP_OTHER': 1
    }
    
    for col in feature_columns:
        if col not in features: features[col] = 0
            
    X_pred = pd.DataFrame([features])[feature_columns]
    
    try:
        return max(0.0, float(regressor.predict(X_pred)[0]))
    except Exception:
        return 0.0

def apply_ml_adjustments(flights):
    """Aplica las predicciones de ML a la lista de vuelos con 3 niveles de riesgo"""
    if not ML_LOADED:
        print("⚠️ Modelo ML no cargado. Omitiendo ajustes predictivos.")
        return flights
        
    print("🤖 Aplicando predicciones de retraso a los tiempos de puerta...")
    adjusted_flights = []
    
    for flight in flights:
        predicted_delay = predict_delay(flight)
        flight['predicted_delay_ml'] = round(predicted_delay, 1)
        
        # Clasificar nivel de riesgo y asignar buffer extra
        if predicted_delay > 10:
            risk_level = 'high'
            buffer_extension = 15  # Extender 15 minutos
        elif predicted_delay > 5:
            risk_level = 'medium'
            buffer_extension = 8   # Extender 8 minutos
        else:
            risk_level = 'low'
            buffer_extension = 3   # Extender 3 minutos (mínimo de seguridad)
        
        flight['risk_level'] = risk_level
        flight['buffer_extension'] = buffer_extension
        
        # Aplicar extensión al tiempo de salida
        from utils import time_to_minutes, minutes_to_time
        dep_min = time_to_minutes(flight['departure_time'])
        new_dep_min = dep_min + buffer_extension
        flight['departure_time'] = minutes_to_time(new_dep_min % (24*60))
        
        print(f"   🔮 {flight['flight_id']}: {predicted_delay:.1f} min → Riesgo {risk_level.upper()} (+{buffer_extension} min buffer)")
        
        adjusted_flights.append(flight)
    
    print("✅ Tiempos de puerta ajustados dinámicamente con ML.\n")
    return adjusted_flights