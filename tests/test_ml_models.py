"""
Tests para los modelos de Machine Learning (Taxi Time).
"""
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from src.integration.taxi_model import TaxiTimePredictor

def test_taxi_predictor_output_range():
    """Verifica que el modelo prediga tiempos de rodaje realistas (entre 5 y 30 min)."""
    predictor = TaxiTimePredictor()
    
    # Features dummy para un vuelo de American Airlines a las 8 AM (Hora Pico)
    features = {
        "HOUR": 8, "DAY_OF_WEEK": 2, "MONTH": 3, "DISTANCE": 1200,
        "SCHEDULED_TIME": 180, "IS_PEAK": 1, "IS_WEEKEND": 0,
        "AIRLINE_TOP_AA": 1, "AIRLINE_TOP_DL": 0, "AIRLINE_TOP_UA": 0,
        "AIRLINE_TOP_WN": 0, "AIRLINE_TOP_B6": 0, "AIRLINE_TOP_NK": 0,
        "AIRLINE_TOP_EV": 0, "AIRLINE_TOP_MQ": 0, "AIRLINE_OTHER": 0,
        "MONTH_1": 0, "MONTH_3": 1, "MONTH_6": 0, "MONTH_7": 0, "MONTH_8": 0, "MONTH_12": 0
    }
    
    runway, taxi_minutes = predictor.predict(features, "A")
    
    # El taxi time en DFW rara vez es menor a 5 o mayor a 30
    assert 5 <= taxi_minutes <= 30, f"Taxi time {taxi_minutes} fuera de rango realista"
    assert isinstance(runway, str)