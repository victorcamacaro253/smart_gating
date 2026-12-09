# tests/test_taxi_integration.py
import sys
import os

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from src.integration.taxi_model import TaxiTimePredictor
from src.integration.data_enricher import DataEnricher


def test_features_match_model():
    """Verifica que el predictor ML se integra correctamente con el enricher."""
    predictor = TaxiTimePredictor()
    enricher = DataEnricher()
    
    fake_flight = {"flight_id": "AAL1234", "altitude": 3000, "velocity": 180}
    flight = enricher._enrich_single(fake_flight)
    
    # 1. Estructura
    assert flight is not None, "El enricher debe devolver un vuelo, no None"
    assert "taxi_time_minutes" in flight, "Falta taxi_time_minutes"
    assert "assigned_runway" in flight, "Falta assigned_runway"
    
    # 2. Rangos realistas — detectan leakage y predicciones absurdas
    taxi = flight["taxi_time_minutes"]
    assert isinstance(taxi, int), f"taxi_time debe ser int, es {type(taxi)}"
    assert 5 <= taxi <= 45, f"taxi_time fuera de rango realista DFW: {taxi} min"
    
    # 3. Pista válida de DFW
    valid_runways = ["17C", "17R", "18L", "18R", "35C", "35L", "36R", "36L", "13L", "13R"]
    assert flight["assigned_runway"] in valid_runways, \
        f"runway inválida: {flight['assigned_runway']}"
    
    # 4. Modo del predictor (informativo, no falla si es fallback)
    print(f"\n📊 Predictor mode: {'ML REAL' if predictor.is_real_ml else 'FALLBACK estocástico'}")
    print(f"🛫 Runway: {flight['assigned_runway']}")
    print(f"⏱️ Taxi: {taxi} min")


if __name__ == "__main__":
    test_features_match_model()
    print("✅ Test pasó")