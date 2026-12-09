"""
AeroMind - Orquestador del Modo Live (OpenSky).

Ejecuta el pipeline en tiempo real:
    1. Conectar a OpenSky Network
    2. Enriquecer datos ADS-B con DataEnricher + ML taxi time
    3. Seleccionar ventana rodante de N vuelos por ETA
    4. Optimizar asignación con OR-Tools
    5. Calcular A-CDM (AIBT/MTTT/TOBT)
    6. Mostrar asignación completa
    7. Guardar resultado enriquecido

Uso:
    python main_live.py
    python main_live.py --window 15
    python main_live.py --window 20 --max-time 5
"""

import sys
import os
import json
import argparse
import logging
from datetime import datetime

from dotenv import load_dotenv
load_dotenv()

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

from src.data_loader.gate_loader import GateLoader
from src.optimizer.gate_assigner import assign_gates, print_assignment
from src.integration.aodb_adapter import AODBAdapter
from src.simulation.acdm_service import enrich_flights_with_tobt


def main():
    parser = argparse.ArgumentParser(description="AeroMind - Modo Live (OpenSky)")
    parser.add_argument("--window", type=int, default=15, help="Ventana rodante (nº de vuelos por ETA)")
    parser.add_argument("--max-time", type=float, default=5.0, help="Tiempo máximo del solver (segundos)")
    parser.add_argument("--output", type=str, default="live_assignment_result.json", help="Archivo de salida")
    args = parser.parse_args()

    print("=" * 80)
    print("🛫 AEROFLOW - Modo Live (OpenSky Network)")
    print("=" * 80)
    print(f"⏰ Inicio: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"📊 Ventana rodante: {args.window} vuelos")
    print(f"⏱️  Tiempo máximo solver: {args.max_time}s\n")

    # ==========================================
    # PASO 1: CONECTAR A OPENSKY
    # ==========================================
    print("📡 PASO 1: Conectando a OpenSky Network...")
    try:
        adapter = AODBAdapter(airport_code="DFW", provider="opensky")
        adapter.connect()
        raw_flights = adapter.get_live_flights()
        adapter.disconnect()
    except Exception as e:
        print(f"   ❌ Error conectando a OpenSky: {e}")
        return

    if not raw_flights:
        print("   ❌ No se obtuvieron vuelos en vivo.")
        return

    print(f"   ✅ {len(raw_flights)} vuelos enriquecidos desde OpenSky")

    # ==========================================
    # PASO 2: VENTANA RODANTE POR ETA
    # ==========================================
    print(f"\n🔄 PASO 2: Seleccionando ventana rodante de {args.window} vuelos por ETA...")
    raw_flights.sort(key=lambda x: x.get('arrival_time', '23:59'))
    window_size = min(args.window, len(raw_flights))
    live_flights = raw_flights[:window_size]

    if live_flights:
        print(f"   ✅ Ventana: {live_flights[0]['arrival_time']} → {live_flights[-1]['arrival_time']}")
        print(f"   ✅ {len(live_flights)} vuelos seleccionados")

    # ==========================================
    # PASO 3: CARGAR PUERTAS
    # ==========================================
    print("\n🚪 PASO 3: Cargando configuración de puertas...")
    gates_config_path = os.path.join(current_dir, 'config', 'airport_config.json')
    gate_loader = GateLoader(gates_config_path)
    gates = gate_loader.load()
    print(f"   ✅ {len(gates)} puertas cargadas")

    # ==========================================
    # PASO 4: OPTIMIZAR
    # ==========================================
    print("\n🧮 PASO 4: Ejecutando optimizador...")
    try:
        assignment, solve_time, total_penalty = assign_gates(live_flights, gates, max_time=args.max_time)
    except Exception as e:
        print(f"   ❌ Error en optimización: {e}")
        return

    if assignment is None:
        print("   ❌ No se encontró solución válida")
        return

    print(f"   ✅ Solución encontrada en {solve_time:.2f}s")
    print(f"   ✅ {len(assignment)} vuelos asignados")
    print(f"   ✅ Penalización total: {total_penalty}")
    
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
    print_assignment(assignment, solve_time, total_penalty, len(live_flights), gates)

    # ==========================================
    # PASO 7: GUARDAR RESULTADO
    # ==========================================
    output_path = os.path.join(current_dir, args.output)
    with open(output_path, 'w', encoding='utf-8') as f:
        json.dump(assignment, f, indent=2, ensure_ascii=False)

    print(f"\n💾 Resultado guardado en: {output_path}")
    print("=" * 80)
    print("🎉 MODO LIVE COMPLETADO EXITOSAMENTE")
    print("=" * 80)


if __name__ == "__main__":
    main()