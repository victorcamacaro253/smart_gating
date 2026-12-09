"""
AeroMind - Orquestador Principal del Sistema.

Ejecuta el pipeline completo:
    1. Cargar datos reales (FlightLoader)
    2. Cargar configuración de puertas (GateLoader)
    3. Preprocesar y muestrear (DataPreprocessor)
    4. Enriquecer con ML (Taxi Time + Retrasos)
    5. Optimizar asignación (gate_assigner)
    6. Calcular A-CDM (AIBT/MTTT/TOBT)
    7. Guardar resultados enriquecidos para el dashboard

Uso:
    python main.py
"""

import sys
import os
import logging
import json
from datetime import datetime

# Configurar logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Agregar rutas de módulos
current_dir = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(current_dir, 'src', 'data_loader'))
sys.path.insert(0, os.path.join(current_dir, 'src', 'optimizer'))
sys.path.insert(0, os.path.join(current_dir, 'src', 'integration'))
sys.path.insert(0, os.path.join(current_dir, 'src', 'simulation'))

from src.data_loader.flight_loader import FlightLoader
from src.data_loader.gate_loader import GateLoader
from src.data_loader.preprocessor import DataPreprocessor
from src.optimizer.gate_assigner import assign_gates, print_assignment
from src.integration.taxi_model import TaxiTimePredictor
from src.simulation.acdm_service import enrich_flights_with_tobt


def main():
    """Ejecuta el pipeline completo de AeroMind."""
    
    print("=" * 80)
    print("🛫 AEROFLOW - Sistema Inteligente de Asignación de Puertas")
    print("=" * 80)
    print(f"⏰ Inicio: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
    
    # ==========================================
    # PASO 1: CARGAR DATOS REALES
    # ==========================================
    print("📂 PASO 1: Cargando datos reales...")
    
    flights_csv = os.path.join(current_dir, 'data', 'raw', 'flights.csv')
    gates_config = os.path.join(current_dir, 'config', 'airport_config.json')
    
    try:
        flight_loader = FlightLoader(flights_csv)
        raw_flights = flight_loader.load()
        print(f"   ✅ {len(raw_flights):,} vuelos cargados desde CSV")
        
        gate_loader = GateLoader(gates_config)
        gates = gate_loader.load()
        print(f"   ✅ {len(gates)} puertas cargadas desde configuración")
        
    except FileNotFoundError as e:
        print(f"   ❌ Error: {e}")
        return
    except Exception as e:
        print(f"   ❌ Error inesperado: {e}")
        return
    
    # ==========================================
    # PASO 2: PREPROCESAR DATOS
    # ==========================================
    print("\n🔧 PASO 2: Preprocesando datos...")
    
    try:
        dfw_flights = flight_loader.filter_by_airport('DFW', year=2015, month=3, day=15)
        print(f"   ✅ {len(dfw_flights):,} vuelos de DFW filtrados")
        
        preprocessor = DataPreprocessor(dfw_flights)
        flights_optimized = preprocessor.process(target=80)
        print(f"   ✅ {len(flights_optimized)} vuelos listos para optimizar")
        
    except Exception as e:
        print(f"   ❌ Error en preprocesamiento: {e}")
        return
    
    # ==========================================
    # PASO 3: ENRIQUECER CON ML (TAXI TIME)
    # ==========================================
    print("\n🤖 PASO 3: Enriqueciendo con ML de Taxi Time...")
    
    try:
        taxi_predictor = TaxiTimePredictor()
        
        for flight in flights_optimized:
            arrival_str = flight.get('arrival_time', '08:00')
            arrival_h = int(arrival_str.split(':')[0])
            airline = flight.get('airline', '')
            size = flight.get('size_required', 'medium')
            
            features = {
                "HOUR": arrival_h, "DAY_OF_WEEK": 2, "MONTH": 3,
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
                "AIRLINE_TOP_EV": 1 if "Envoy" in airline else 0,
                "AIRLINE_TOP_MQ": 1 if "Eagle" in airline else 0,
                "AIRLINE_OTHER": 0,
                "MONTH_1": 0, "MONTH_3": 1, "MONTH_6": 0,
                "MONTH_7": 0, "MONTH_8": 0, "MONTH_12": 0,
            }
            
            estimated_terminal = flight.get('estimated_terminal', 'A')
            runway, taxi_min = taxi_predictor.predict(features, estimated_terminal)
            
            flight['taxi_time_minutes'] = taxi_min
            flight['assigned_runway'] = runway
        
        print(f"   ✅ Taxi time predicho para {len(flights_optimized)} vuelos")
        
    except Exception as e:
        print(f"   ⚠️ No se pudo enriquecer con taxi time: {e}")
    
    # ==========================================
    # PASO 4: OPTIMIZAR ASIGNACIÓN
    # ==========================================
    print("\n🧮 PASO 4: Ejecutando optimizador...")
    
    try:
        assignment, solve_time, total_penalty = assign_gates(flights_optimized, gates)
        
        if assignment is None:
            print("   ❌ No se encontró solución válida")
            return
        
        print(f"   ✅ Solución encontrada en {solve_time:.3f} segundos")
        print(f"   ✅ {len(assignment)} vuelos asignados")
        print(f"   ✅ Penalización total: {total_penalty}")
        
    except Exception as e:
        print(f"   ❌ Error en optimización: {e}")
        return
    
    # ==========================================
    # PASO 5: ENRIQUECER CON A-CDM (AIBT/MTTT/TOBT)
    # ==========================================
    print("\n✈️ PASO 5: Calculando A-CDM (AIBT/MTTT/TOBT)...")
    
    try:
        import pandas as pd
        df_assignment = pd.DataFrame(assignment)
        df_enriched = enrich_flights_with_tobt(df_assignment)
        assignment = df_enriched.to_dict('records')
        print(f"   ✅ TOBT calculado para {len(assignment)} vuelos")
        
    except Exception as e:
        print(f"   ⚠️ No se pudo calcular TOBT: {e}")

    # ==========================================
    # PASO 6: MOSTRAR ASIGNACIÓN COMPLETA
    # ==========================================
    print("\n" + "=" * 120)
    print("📋 ASIGNACIÓN FINAL CON TODOS LOS DATOS ENRIQUECIDOS")
    print("=" * 120)

    # 🆕 Ahora pasamos el diccionario 'gates' para que reporting.py funcione sin variables globales
    print_assignment(assignment, solve_time, total_penalty, len(flights_optimized), gates)
    
    # ==========================================
    # PASO 7: GUARDAR RESULTADOS
    # ==========================================
    print("\n💾 PASO 7: Guardando resultados...")
    
    output_file = os.path.join(current_dir, 'gate_assignment_result.json')
    
    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(assignment, f, indent=2, ensure_ascii=False)
    
    print(f"   ✅ Resultados guardados en: {output_file}")
    
    # ==========================================
    # RESUMEN FINAL
    # ==========================================
    print("\n" + "=" * 80)
    print("🎉 PIPELINE COMPLETADO EXITOSAMENTE")
    print("=" * 80)
    print(f"📊 Total de vuelos procesados: {len(assignment)}")
    print(f"⏱️  Tiempo de optimización: {solve_time:.3f} segundos")
    print(f"📈 Penalización total: {total_penalty}")
    print(f"💾 Archivo de salida: {output_file}")
    print("\n🚀 Ahora puedes ejecutar el dashboard:")
    print("   streamlit run dashboard/app.py")
    print("=" * 80)


if __name__ == "__main__":
    main()