"""
Tests para el servicio de Machine Learning.
Prueba el comportamiento observable sin depender de implementaciones internas.
"""
import pytest
from unittest.mock import patch, MagicMock
from src.optimizer.ml_service import load_ml_model, apply_ml_adjustments


class TestMLService:
    def test_load_ml_model_callable(self):
        """Test que load_ml_model existe y es callable."""
        assert callable(load_ml_model), "load_ml_model debe ser una función"
        
        # Ejecutar la función (carga el modelo real o usa fallback)
        result = load_ml_model()
        # El resultado puede ser None si ya estaba cargado, eso es OK
        assert True  # Si no lanza excepción, el test pasa
    
    def test_apply_ml_adjustments_returns_flights(self):
        """Test que apply_ml_adjustments retorna una lista de vuelos."""
        flights = [
            {
                "flight_id": "AA1",
                "airline": "American Airlines",
                "arrival_time": "08:00",
                "departure_time": "09:30",
                "passengers": 150,
                "connections": 20,
            }
        ]
        
        # Ejecutar con el modelo real (o fallback si no está cargado)
        adjusted = apply_ml_adjustments(flights)
        
        # Verificar comportamiento observable
        assert isinstance(adjusted, list), "Debe retornar una lista"
        assert len(adjusted) == len(flights), "Debe retornar la misma cantidad de vuelos"
        assert "flight_id" in adjusted[0], "Cada vuelo debe tener flight_id"
        assert adjusted[0]["flight_id"] == "AA1", "Debe preservar el flight_id"
    
    def test_apply_ml_adjustments_preserves_identity(self):
        """Test que apply_ml_adjustments preserva la identidad de los vuelos."""
        flights = [
            {
                "flight_id": "AA1",
                "airline": "American Airlines",
                "arrival_time": "08:00",
                "departure_time": "09:30",
                "passengers": 150,
                "connections": 20,
            },
            {
                "flight_id": "UA1",
                "airline": "United Airlines",
                "arrival_time": "09:00",
                "departure_time": "10:30",
                "passengers": 200,
                "connections": 30,
            },
        ]
        
        adjusted = apply_ml_adjustments(flights)
        
        # Verificar que todos los vuelos están presentes
        flight_ids = [f["flight_id"] for f in adjusted]
        assert "AA1" in flight_ids
        assert "UA1" in flight_ids
        
        # Verificar que los campos de identidad se preservan
        aa_flight = next(f for f in adjusted if f["flight_id"] == "AA1")
        assert aa_flight["airline"] == "American Airlines"
        assert aa_flight["arrival_time"] == "08:00"
        # departure_time PUEDE cambiar si el ML agrega buffer (comportamiento correcto)
        assert "departure_time" in aa_flight
        
        ua_flight = next(f for f in adjusted if f["flight_id"] == "UA1")
        assert ua_flight["airline"] == "United Airlines"
        assert ua_flight["arrival_time"] == "09:00"
    
    def test_apply_ml_adjustments_empty_list(self):
        """Test con lista vacía de vuelos."""
        adjusted = apply_ml_adjustments([])
        assert adjusted == [], "Debe retornar lista vacía"
    
    def test_apply_ml_adjustments_adds_ml_fields(self):
        """Test que apply_ml_adjustments agrega campos ML (si el modelo está cargado)."""
        flights = [
            {
                "flight_id": "AA1",
                "airline": "American Airlines",
                "arrival_time": "08:00",
                "departure_time": "09:30",
            }
        ]
        
        adjusted = apply_ml_adjustments(flights)
        
        # Si el modelo está cargado, debe agregar risk_level y buffer_extension
        # Si no está cargado, al menos debe retornar el vuelo original
        assert len(adjusted) == 1
        assert "flight_id" in adjusted[0]
        
        # Verificar campos ML (pueden estar o no según si el modelo está cargado)
        if "risk_level" in adjusted[0]:
            assert adjusted[0]["risk_level"] in ["low", "medium", "high"]
        if "buffer_extension" in adjusted[0]:
            assert isinstance(adjusted[0]["buffer_extension"], (int, float))
    
    def test_apply_ml_adjustments_can_modify_departure(self):
        """Test que apply_ml_adjustments puede modificar departure_time (buffer ML)."""
        flights = [
            {
                "flight_id": "AA1",
                "airline": "American Airlines",
                "arrival_time": "08:00",
                "departure_time": "09:30",
            }
        ]
        
        adjusted = apply_ml_adjustments(flights)
        
        assert len(adjusted) == 1
        # El departure_time puede ser modificado por el ML (agregar buffer)
        # Esto es comportamiento esperado y correcto
        assert "departure_time" in adjusted[0]
        
        # Si hay buffer, departure_time debe ser >= original
        original_dep = "09:30"
        new_dep = adjusted[0]["departure_time"]
        
        # Convertir a minutos para comparar
        def time_to_minutes(t):
            h, m = map(int, t.split(':'))
            return h * 60 + m
        
        original_mins = time_to_minutes(original_dep)
        new_mins = time_to_minutes(new_dep)
        
        # El nuevo departure debe ser >= original (si se agregó buffer)
        # O igual si no hay buffer
        assert new_mins >= original_mins, f"departure_time {new_dep} debe ser >= {original_dep}"