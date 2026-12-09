"""
AeroFlow - Entrenamiento del Modelo Predictivo de Taxi Time (ML Real)

Objetivo de negocio:
    Predecir el tiempo de rodaje (TAXI_IN) desde pista de aterrizaje hasta
    la puerta asignada en DFW. Esto alimenta el optimizador de puertas para
    ajustar la hora real de ocupación de puerta (aterrizaje + rodaje),
    alineándose con el objetivo de "Green Taxiing" de American Airlines:
    minimizar rodaje = menos combustible + menos emisiones.

Target:
    TAXI_IN (minutos)

Features (sin data leakage):
    - HOUR, DAY_OF_WEEK, MONTH: calendario/operativos
    - DISTANCE: proxy del tamaño de aeronave (777 rueda más lento que CRJ)
    - SCHEDULED_AIR_TIME: duración programada del vuelo (disponible antes de aterrizar)
    - IS_PEAK / IS_WEEKEND: flags de congestión en tierra
    - AIRLINE_TOP_*: one-hot de aerolíneas principales (cada una tiene
      terminales/pistas preferidas distintas → rodajes distintos)

Artefactos generados en data/models/:
    - taxi_time_model.pkl         (Random Forest Regressor)
    - taxi_feature_columns.pkl    (lista de columnas para el predictor)
    - taxi_model_metrics.json     (MAE, RMSE, R2, feature importance)

Uso:
    python scripts/train_taxi_model.py
    python scripts/train_taxi_model.py --airport DFW --n-estimators 200
"""

import os
import sys
import json
import argparse
import logging
import pandas as pd
import numpy as np
import joblib
from sklearn.ensemble import RandomForestRegressor
from sklearn.model_selection import train_test_split
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score

# ==========================================
# LOGGING
# ==========================================
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)-7s | %(message)s",
    datefmt="%H:%M:%S",
)
logger = logging.getLogger("taxi_model")

# ==========================================
# RUTAS
# ==========================================
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW_CSV = os.path.join(PROJECT_ROOT, "data", "raw", "flights.csv")
MODEL_DIR = os.path.join(PROJECT_ROOT, "data", "models")
MODEL_PATH = os.path.join(MODEL_DIR, "taxi_time_model.pkl")
FEATURES_PATH = os.path.join(MODEL_DIR, "taxi_feature_columns.pkl")
METRICS_PATH = os.path.join(MODEL_DIR, "taxi_model_metrics.json")

# Columnas mínimas que el CSV debe tener para entrenar este modelo
REQUIRED_COLUMNS = [
    "DESTINATION_AIRPORT", "TAXI_IN", "AIRLINE",
    "DISTANCE", "DAY_OF_WEEK",
    "MONTH", "DAY", "YEAR",
]

OPTIONAL_COLUMNS = ["SCHEDULED_TIME", "SCHEDULED_AIR_TIME", 
                    "WHEELS_ON", "WHEELS_OFF"]

# Top aerolíneas por volumen en DFW (para one-hot)
TOP_AIRLINES = ["AA", "DL", "UA", "WN", "B6", "NK", "EV", "MQ"]

# Rango realista de TAXI_IN en DFW (minutos)
TAXI_MIN = 3
TAXI_MAX = 120


# ==========================================
# 1. CARGA
# ==========================================
def load_data() -> pd.DataFrame:
    if not os.path.exists(RAW_CSV):
        raise FileNotFoundError(
            f"❌ No se encontró {RAW_CSV}. Descarga flights.csv de Kaggle (US DOT Flight Delays)."
        )

    cols_needed = REQUIRED_COLUMNS + ["SCHEDULED_ARRIVAL"]  + OPTIONAL_COLUMNS
    header = pd.read_csv(RAW_CSV, nrows=0)
    usecols = [c for c in cols_needed if c in header.columns]
    missing = set(REQUIRED_COLUMNS) - set(usecols)
    if missing:
        raise ValueError(f"❌ Columnas requeridas ausentes en CSV: {missing}")
    
    logger.info(f"📋 Columnas disponibles: {usecols}")

    logger.info(f"📂 Cargando {RAW_CSV} (solo columnas necesarias)...")
    df = pd.read_csv(RAW_CSV, usecols=usecols, low_memory=False)
    logger.info(f"   {len(df):,} registros totales")
    return df


# ==========================================
# 2. FILTRADO + LIMPIEZA
# ==========================================
def clean_data(df: pd.DataFrame, airport: str) -> pd.DataFrame:
    logger.info(f"🔍 Filtrando llegadas a {airport}...")
    df = df[df["DESTINATION_AIRPORT"] == airport].copy()
    logger.info(f"   {len(df):,} llegadas a {airport}")

    # Eliminar TAXI_IN nulos
    df = df.dropna(subset=["TAXI_IN"])

    # Eliminar outliers (0 = cancelado/sin dato, >120 = ruido/cierre de pista)
    before = len(df)
    df = df[(df["TAXI_IN"] >= TAXI_MIN) & (df["TAXI_IN"] <= TAXI_MAX)]
    logger.info(
        f"🧹 Outliers removidos: {before - len(df):,} "
        f"(TAXI_IN fuera de [{TAXI_MIN}, {TAXI_MAX}] min)"
    )

    # Solo eliminar nulos en columnas que realmente existen
    cols_to_check = ["DISTANCE", "DAY_OF_WEEK"]
    if "SCHEDULED_TIME" in df.columns:
      cols_to_check.append("SCHEDULED_TIME")
    elif "SCHEDULED_AIR_TIME" in df.columns:
      cols_to_check.append("SCHEDULED_AIR_TIME")
    df = df.dropna(subset=cols_to_check)

    logger.info(f"   {len(df):,} registros limpios para entrenar")
    return df


# ==========================================
# 3. FEATURE ENGINEERING (sin leakage)
# ==========================================
def build_features(df: pd.DataFrame) -> pd.DataFrame:
    logger.info("✨ Construyendo features (sin data leakage)...")
    df = df.copy()

    # Hora de llegada programada (disponible ANTES de aterrizar → seguro)
    df["HOUR"] = (df["SCHEDULED_ARRIVAL"] // 100).clip(0, 23)

    # Flags de congestión en tierra
    df["IS_PEAK"] = df["HOUR"].between(6, 9) | df["HOUR"].between(16, 20)
    df["IS_WEEKEND"] = df["DAY_OF_WEEK"].isin([6, 7])

    # One-hot de aerolíneas top + OTHER
    df["AIRLINE"] = df["AIRLINE"].astype(str)
    for al in TOP_AIRLINES:
        df[f"AIRLINE_TOP_{al}"] = (df["AIRLINE"] == al).astype(int)
    df["AIRLINE_OTHER"] = (~df["AIRLINE"].isin(TOP_AIRLINES)).astype(int)

    # One-hot de mes (estacionalidad de rodaje)
    for m in [1, 3, 6, 7, 8, 12]:
        df[f"MONTH_{m}"] = (df["MONTH"] == m).astype(int)

        # Detectar qué columna de tiempo programado existe
    time_col = None
    if "SCHEDULED_TIME" in df.columns:
        time_col = "SCHEDULED_TIME"
        logger.info("   📏 Usando SCHEDULED_TIME (nombre Kaggle)")
    elif "SCHEDULED_AIR_TIME" in df.columns:
        time_col = "SCHEDULED_AIR_TIME"
        logger.info("   📏 Usando SCHEDULED_AIR_TIME")
    
    else:
        # Fallback: usar DISTANCE como proxy (correlación ~0.7 con tiempo de vuelo)
        logger.warning("   ⚠️ No hay columna de tiempo de vuelo. Usando DISTANCE como proxy.")
        time_col = None
    
    feature_cols = [
        "HOUR", "DAY_OF_WEEK", "MONTH",
        "DISTANCE",
        "IS_PEAK", "IS_WEEKEND",
        *[f"AIRLINE_TOP_{al}" for al in TOP_AIRLINES], "AIRLINE_OTHER",
        *[f"MONTH_{m}" for m in [1, 3, 6, 7, 8, 12]],
    ]
    
    if time_col:
        feature_cols.insert(3, time_col)

    # Convertir bool a int para sklearn
    df[feature_cols] = df[feature_cols].astype(int)
    logger.info(f"   {len(feature_cols)} features construidas")
    return df, feature_cols


# ==========================================
# 4. ENTRENAR
# ==========================================
def train_model(df: pd.DataFrame, feature_cols: list, n_estimators: int):
    X = df[feature_cols]
    y = df["TAXI_IN"]

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42
    )

    logger.info(f"🤖 Entrenando RandomForest (n_estimators={n_estimators})...")
    model = RandomForestRegressor(
        n_estimators=n_estimators,
        max_depth=15,
        min_samples_leaf=5,
        n_jobs=-1,
        random_state=42,
    )
    model.fit(X_train, y_train)
    return model, X_test, y_test


# ==========================================
# 5. EVALUAR + FEATURE IMPORTANCE
# ==========================================
def evaluate(model, X_test, y_test, feature_cols: list) -> dict:
    preds = model.predict(X_test)
    mae = mean_absolute_error(y_test, preds)
    rmse = float(np.sqrt(mean_squared_error(y_test, preds)))
    r2 = r2_score(y_test, preds)

    logger.info("📊 Métricas en conjunto de test:")
    logger.info(f"   MAE : {mae:.2f} min  (error promedio de predicción)")
    logger.info(f"   RMSE: {rmse:.2f} min")
    logger.info(f"   R²  : {r2:.3f}")

    # Feature importance (top 10)
    imp = sorted(
        zip(feature_cols, model.feature_importances_),
        key=lambda t: t[1], reverse=True,
    )[:10]
    logger.info("🔝 Top 10 features por importancia:")
    for name, score in imp:
        logger.info(f"   {name:<22} {score:.4f}")

    return {
        "mae_minutes": round(mae, 2),
        "rmse_minutes": round(rmse, 2),
        "r2": round(r2, 4),
        "n_samples": int(len(y_test)),
        "feature_importance_top10": {n: round(s, 4) for n, s in imp},
    }


# ==========================================
# 6. GUARDAR ARTEFACTOS
# ==========================================
def save_artifacts(model, feature_cols: list, metrics: dict):
    os.makedirs(MODEL_DIR, exist_ok=True)
    joblib.dump(model, MODEL_PATH)
    joblib.dump(feature_cols, FEATURES_PATH)
    with open(METRICS_PATH, "w", encoding="utf-8") as f:
        json.dump(metrics, f, indent=2, ensure_ascii=False)
    logger.info(f"💾 Modelo guardado: {MODEL_PATH}")
    logger.info(f"💾 Features guardadas: {FEATURES_PATH}")
    logger.info(f"💾 Métricas guardadas: {METRICS_PATH}")


# ==========================================
# MAIN
# ==========================================
def main():
    parser = argparse.ArgumentParser(description="Entrena el modelo de Taxi Time (DFW)")
    parser.add_argument("--airport", default="DFW", help="Código IATA del aeropuerto")
    parser.add_argument("--n-estimators", type=int, default=150, help="Árboles del RF")
    args = parser.parse_args()

    logger.info("=" * 70)
    logger.info("🛫 AEROFLOW - Entrenamiento de Taxi Time Model (ML Real)")
    logger.info("=" * 70)

    df = load_data()
    df = clean_data(df, args.airport)
    df, feature_cols = build_features(df)
    model, X_test, y_test = train_model(df, feature_cols, args.n_estimators)
    metrics = evaluate(model, X_test, y_test, feature_cols)
    save_artifacts(model, feature_cols, metrics)

    logger.info("=" * 70)
    logger.info("✅ ENTRENAMIENTO COMPLETADO")
    logger.info(f"   MAE: {metrics['mae_minutes']} min | R²: {metrics['r2']}")
    logger.info("=" * 70)


if __name__ == "__main__":
    main()