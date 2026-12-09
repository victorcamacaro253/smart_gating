"""
Entrena un modelo de ML para predecir retrasos de vuelos.
Versión 3.0: Con features de congestión horaria y días festivos.
"""

import pandas as pd
import numpy as np
from sklearn.model_selection import train_test_split
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_absolute_error, r2_score, accuracy_score, classification_report
import joblib
import os
from datetime import datetime

def train_delay_predictor():
    print("📥 Cargando dataset de Kaggle para entrenamiento de ML...")
    
    raw_file = "data/raw/flights.csv"
    if not os.path.exists(raw_file):
        print(f"❌ Error: No se encontró {raw_file}")
        return
    
    cols_to_use = [
        'YEAR', 'MONTH', 'DAY', 'DAY_OF_WEEK',
        'AIRLINE', 'ORIGIN_AIRPORT', 'DESTINATION_AIRPORT',
        'SCHEDULED_DEPARTURE', 'SCHEDULED_ARRIVAL',
        'DEPARTURE_DELAY', 'ARRIVAL_DELAY', 
        'DISTANCE', 'CANCELLED'
    ]
    
    df = pd.read_csv(raw_file, usecols=cols_to_use, low_memory=False)
    print(f"✅ Dataset cargado: {len(df):,} vuelos")
    
    # 1. FILTRAR: Solo vuelos de DFW
    print("\n🔍 Filtrando vuelos de DFW...")
    df = df[(df['ORIGIN_AIRPORT'] == 'DFW') | (df['DESTINATION_AIRPORT'] == 'DFW')]
    print(f"✅ Vuelos de DFW: {len(df):,}")
    
    # 2. LIMPIEZA
    print("\n🧹 Limpiando datos...")
    df = df[df['CANCELLED'] == 0]
    df = df.dropna(subset=['ARRIVAL_DELAY', 'DEPARTURE_DELAY', 'DISTANCE', 
                           'SCHEDULED_DEPARTURE', 'SCHEDULED_ARRIVAL', 'YEAR', 'MONTH', 'DAY'])
    print(f"✅ Vuelos válidos: {len(df):,}")
    
    # 3. MUESTREO
    SAMPLE_SIZE = 500000
    if len(df) > SAMPLE_SIZE:
        print(f"\n📊 Tomando muestra de {SAMPLE_SIZE:,} vuelos...")
        df = df.sample(n=SAMPLE_SIZE, random_state=42)
    
    # 4. FEATURE ENGINEERING AVANZADO
    print("\n🔧 Creando features avanzadas (con congestión y festivos)...")
    
    # === FEATURE 1: Hora del día ===
    df['HOUR'] = (df['SCHEDULED_DEPARTURE'] // 100).astype(int)
    
    # === FEATURE 2: SCHEDULED_AIR_TIME (sin data leakage) ===
    def calc_scheduled_air_time(row):
        try:
            dep_h, dep_m = divmod(int(row['SCHEDULED_DEPARTURE']), 100)
            arr_h, arr_m = divmod(int(row['SCHEDULED_ARRIVAL']), 100)
            
            dep_minutes = dep_h * 60 + dep_m
            arr_minutes = arr_h * 60 + arr_m
            
            air_time = arr_minutes - dep_minutes
            if air_time < 0:
                air_time += 24 * 60
            
            return air_time
        except:
            return np.nan
    
    df['SCHEDULED_AIR_TIME'] = df.apply(calc_scheduled_air_time, axis=1)
    df = df.dropna(subset=['SCHEDULED_AIR_TIME'])
    
    # === FEATURE 3: CONGESTIÓN HORARIA (bins de horas pico) ===
    print("   📊 Creando feature de congestión horaria...")
    
    def get_congestion_level(hour):
        """
        Clasifica las horas en niveles de congestión basado en patrones de DFW:
        - Muy Alta: 06:00-09:00 (morning rush) y 16:00-19:00 (evening rush)
        - Alta: 09:00-12:00 y 12:00-16:00
        - Media: 19:00-22:00
        - Baja: 22:00-06:00 (red-eye flights)
        """
        if 6 <= hour < 9:
            return 'very_high'  # Morning rush
        elif 16 <= hour < 19:
            return 'very_high'  # Evening rush
        elif 9 <= hour < 16:
            return 'high'       # Mid-day
        elif 19 <= hour < 22:
            return 'medium'     # Evening
        else:
            return 'low'        # Red-eye
    
    df['CONGESTION_LEVEL'] = df['HOUR'].apply(get_congestion_level)
    
    # === FEATURE 4: DÍAS FESTIVOS DE EE.UU. (2015) ===
    print("   🎄 Creando feature de días festivos...")
    
    # Días festivos federales de EE.UU. en 2015
    us_holidays_2015 = [
        (1, 1),    # Año Nuevo
        (1, 19),   # Martin Luther King Jr. Day
        (2, 16),   # Presidents' Day
        (5, 25),   # Memorial Day
        (7, 4),    # Independence Day
        (9, 7),    # Labor Day
        (10, 12),  # Columbus Day
        (11, 11),  # Veterans Day
        (11, 26),  # Thanksgiving
        (12, 25),  # Christmas
    ]
    
    # Días cercanos a festivos (±1 día) también tienen impacto
    def is_holiday_or_nearby(month, day):
        """Detecta si es día festivo o está a ±1 día de un festivo"""
        for h_month, h_day in us_holidays_2015:
            if month == h_month:
                if abs(day - h_day) <= 1:
                    return 1
        return 0
    
    df['IS_HOLIDAY'] = df.apply(lambda row: is_holiday_or_nearby(row['MONTH'], row['DAY']), axis=1)
    
    # === FEATURE 5: TEMPORADA ALTA ===
    print("   ☀️ Creando feature de temporada alta...")
    
    def is_peak_season(month):
        """
        Temporada alta en aviación:
        - Verano: Junio-Agosto (vacaciones)
        - Noviembre-Diciembre: Thanksgiving + Navidad
        """
        if month in [6, 7, 8]:  # Verano
            return 'summer'
        elif month in [11, 12]:  # Holiday season
            return 'holiday'
        else:
            return 'regular'
    
    df['PEAK_SEASON'] = df['MONTH'].apply(is_peak_season)
    
    # === FEATURE 6: Fin de semana ===
    print("   📅 Creando feature de fin de semana...")
    df['IS_WEEKEND'] = (df['DAY_OF_WEEK'] >= 6).astype(int)  # 6=Sábado, 7=Domingo
    
    # === Combinar todas las features ===
    features_numeric = ['HOUR', 'DAY_OF_WEEK', 'DISTANCE', 'MONTH', 'SCHEDULED_AIR_TIME', 
                        'IS_HOLIDAY', 'IS_WEEKEND']
    
    features_categorical = ['CONGESTION_LEVEL', 'PEAK_SEASON']
    
    # Top aerolíneas
    top_airlines = df['AIRLINE'].value_counts().head(10).index.tolist()
    df['AIRLINE_TOP'] = df['AIRLINE'].apply(lambda x: x if x in top_airlines else 'OTHER')
    features_categorical.append('AIRLINE_TOP')
    
    # Top destinos
    top_dest = df['DESTINATION_AIRPORT'].value_counts().head(20).index.tolist()
    df['DEST_TOP'] = df['DESTINATION_AIRPORT'].apply(lambda x: x if x in top_dest else 'OTHER')
    features_categorical.append('DEST_TOP')
    
    X = df[features_numeric + features_categorical].copy()
    y = df['ARRIVAL_DELAY']
    
    # One-hot encoding
    X = pd.get_dummies(X, columns=features_categorical, drop_first=False)
    
    print(f"✅ Features creadas: {X.shape[1]} columnas")
    print(f"   - Numéricas: {len(features_numeric)}")
    print(f"   - Categóricas (one-hot): {X.shape[1] - len(features_numeric)}")
    print(f"   - NUEVAS: CONGESTION_LEVEL, IS_HOLIDAY, PEAK_SEASON, IS_WEEKEND")
    
    # 5. DIVIDIR EN TRAIN/TEST
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42
    )
    
    print(f"✅ Train: {len(X_train):,} vuelos | Test: {len(X_test):,} vuelos")
    
    # 6. ENTRENAR MODELO
    print("\n🤖 Entrenando modelo con features avanzadas...")
    
    regressor = RandomForestRegressor(
        n_estimators=50,
        max_depth=10,
        random_state=42,
        n_jobs=-1
    )
    
    regressor.fit(X_train, y_train)
    
    y_pred = regressor.predict(X_test)
    mae = mean_absolute_error(y_test, y_pred)
    r2 = r2_score(y_test, y_pred)
    
    print(f"✅ MAE: {mae:.2f} minutos")
    print(f"✅ R² Score: {r2:.4f} ({r2*100:.2f}%)")
    
    # Clasificación derivada
    y_pred_delayed = (y_pred > 15).astype(int)
    y_true_delayed = (y_test > 15).astype(int)
    
    accuracy = accuracy_score(y_true_delayed, y_pred_delayed)
    
    print(f"\n📊 Clasificación derivada (retraso > 15 min):")
    print(f"   Accuracy: {accuracy:.2%}")
    print(classification_report(y_true_delayed, y_pred_delayed, 
                                target_names=['A Tiempo', 'Retrasado']))
    
    # 7. GUARDAR MODELO
    print("\n💾 Guardando modelo...")
    
    os.makedirs("data/models", exist_ok=True)
    
    joblib.dump(regressor, "data/models/delay_regressor.pkl")
    feature_columns = X.columns.tolist()
    joblib.dump(feature_columns, "data/models/feature_columns.pkl")
    
    print("✅ Modelo guardado en data/models/")
    
    # 8. ANÁLISIS DE IMPORTANCIA
    print("\n📊 Top 15 features más importantes:")
    
    feature_importance = pd.DataFrame({
        'feature': X.columns,
        'importance': regressor.feature_importances_
    }).sort_values('importance', ascending=False)
    
    print(feature_importance.head(15).to_string(index=False))
    
    # 9. EJEMPLO DE PREDICCIÓN
    print("\n🎯 Ejemplo de predicción con features avanzadas:")
    print("   Vuelo: AA desde DFW a LAX, 14:00, Martes, 1,200 millas, Temporada Regular")
    
    sample = pd.DataFrame([{
        'HOUR': 14,
        'DAY_OF_WEEK': 2,
        'DISTANCE': 1200,
        'MONTH': 3,
        'SCHEDULED_AIR_TIME': 180,
        'IS_HOLIDAY': 0,
        'IS_WEEKEND': 0,
        'CONGESTION_LEVEL_high': 1,
        'PEAK_SEASON_regular': 1,
        'AIRLINE_TOP_AA': 1,
        'DEST_TOP_LAX': 1
    }])
    
    for col in feature_columns:
        if col not in sample.columns:
            sample[col] = 0
    
    sample = sample[feature_columns]
    
    pred_minutes = regressor.predict(sample)[0]
    pred_delayed = pred_minutes > 15
    
    print(f"   Predicción de retraso: {pred_minutes:.1f} minutos")
    print(f"   ¿Llegará tarde (>15 min)? {'Sí' if pred_delayed else 'No'}")
    
    # Ejemplo 2: Día festivo
    print("\n🎄 Ejemplo 2: Mismo vuelo pero en Thanksgiving")
    sample_holiday = sample.copy()
    sample_holiday['IS_HOLIDAY'] = 1
    sample_holiday['MONTH'] = 11
    sample_holiday['PEAK_SEASON_regular'] = 0
    sample_holiday['PEAK_SEASON_holiday'] = 1
    
    for col in feature_columns:
        if col not in sample_holiday.columns:
            sample_holiday[col] = 0
    
    sample_holiday = sample_holiday[feature_columns]
    
    pred_holiday = regressor.predict(sample_holiday)[0]
    print(f"   Predicción de retraso: {pred_holiday:.1f} minutos")
    print(f"   ¿Llegará tarde? {'Sí' if pred_holiday > 15 else 'No'}")
    print(f"   📈 Impacto del día festivo: +{pred_holiday - pred_minutes:.1f} minutos")
    
    print("\n" + "="*60)
    print("🎉 ¡ENTRENAMIENTO COMPLETADO CON FEATURES AVANZADAS!")
    print("="*60)
    print("\n📊 Comparación de features:")
    print("   ✅ CONGESTION_LEVEL: Captura horas pico de tráfico aéreo")
    print("   ✅ IS_HOLIDAY: Detecta días festivos y días cercanos")
    print("   ✅ PEAK_SEASON: Identifica verano y temporada de fiestas")
    print("   ✅ IS_WEEKEND: Diferencia entre días laborales y fines de semana")

if __name__ == "__main__":
    train_delay_predictor()