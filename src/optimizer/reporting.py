"""
Módulo de Reporteo del Optimizador de Puertas.

Responsabilidad única: Formatear e imprimir en consola los resultados
de la optimización de asignación de puertas, incluyendo:
- Tabla de asignación completa
- Estadísticas por puerta (timeline, pasajeros, conexiones)
- Métricas de calidad (eficiencia, penalización)
- Métricas A-CDM (EUROCONTROL)
- Impacto del Machine Learning (buffers, taxi time)

Este módulo NO contiene lógica de negocio, solo presentación.
"""

from typing import List, Dict, Any

import pandas as pd

# Alias de tipos para legibilidad
FlightDict = Dict[str, Any]
GateDict = Dict[str, Dict[str, Any]]


def print_assignment(
    assignment: List[FlightDict],
    solve_time: float,
    total_penalty: float,
    total_flights: int,
    gates: GateDict,
) -> None:
    """
    Imprime en consola un reporte completo de la asignación óptima.
    
    Args:
        assignment: Lista de diccionarios con los vuelos asignados.
        solve_time: Tiempo de resolución del solver en segundos.
        total_penalty: Penalización total de la solución.
        total_flights: Número total de vuelos a asignar.
        gates: Diccionario de configuración de puertas.
    """
    if not assignment:
        print("❌ No hay asignación para mostrar.")
        return
    
    # ==========================================
    # 1. TABLA DE ASIGNACIÓN
    # ==========================================
    print("=" * 120)
    print("🎯 ASIGNACIÓN ÓPTIMA DE PUERTAS (Con Reglas de Negocio)")
    print("=" * 120)
    print(f"⏱️  Tiempo de resolución: {solve_time:.3f} segundos")
    print(f"📊 Penalización total: {total_penalty} (menor = mejor)\n")
    
    df = pd.DataFrame(assignment).sort_values(by=["terminal", "gate", "arrival"])
    
    # Columnas base
    display_cols = [
        "flight_id", "airline", "aircraft", "passengers", "connections",
        "arrival", "departure", "gate", "terminal", "in_preferred_terminal",
    ]
    
    # Columnas enriquecidas (ML + A-CDM)
    enriched_cols = [
        "assigned_runway", "taxi_time_minutes",
        "aibt", "mttt", "tobt",
    ]
    
    cols_to_show = [c for c in display_cols if c in df.columns]
    enriched_to_show = [c for c in enriched_cols if c in df.columns]
    final_cols = cols_to_show + enriched_to_show
    
    print(df[final_cols].to_string(index=False))
    
    # ==========================================
    # 2. ESTADÍSTICAS POR PUERTA
    # ==========================================
    print("\n" + "=" * 120)
    print("📊 ESTADÍSTICAS POR PUERTA")
    print("=" * 120)
    
    for gate_id in sorted(gates.keys()):
        gate_flights = [f for f in assignment if f["gate"] == gate_id]
        if not gate_flights:
            continue
        
        gate_info = gates[gate_id]
        total_passengers = sum(f["passengers"] for f in gate_flights)
        total_connections = sum(f["connections"] for f in gate_flights)
        preferred_count = sum(1 for f in gate_flights if f["in_preferred_terminal"])
        
        print(f"\n🚪 Puerta {gate_id} ({gate_info['size']}, Terminal {gate_info['terminal']}):")
        print(f"   Preferida para: {', '.join(gate_info.get('preferred_airlines', []))}")
        print(f"   Vuelos asignados: {len(gate_flights)}")
        print(f"   Vuelos en terminal preferida: {preferred_count}/{len(gate_flights)}")
        print(f"   Total pasajeros: {total_passengers}")
        print(f"   Total conexiones: {total_connections}")
        print("   Timeline:")
        
        gate_flights_sorted = sorted(gate_flights, key=lambda f: f["arrival"])
        for f in gate_flights_sorted:
            pref_marker = "✅" if f["in_preferred_terminal"] else "⚠️"
            tobt_info = f" | TOBT: {f['tobt']}" if "tobt" in f else ""
            print(
                f"      {pref_marker} {f['arrival']} - {f['departure']}{tobt_info} "
                f"| {f['flight_id']} ({f['aircraft']}) | {f['connections']} conex"
            )
    
    # ==========================================
    # 3. MÉTRICAS DE CALIDAD
    # ==========================================
    print("\n" + "=" * 120)
    print("📈 MÉTRICAS DE CALIDAD")
    print("=" * 120)
    
    preferred_count = sum(1 for f in assignment if f["in_preferred_terminal"])
    print(f"✅ Total de vuelos asignados: {len(assignment)}/{total_flights}")
    print(f"✅ Puertas utilizadas: {len(set(f['gate'] for f in assignment))}")
    print(
        f"✅ Vuelos en terminal preferida: {preferred_count}/{len(assignment)} "
        f"({(preferred_count / len(assignment)) * 100:.1f}%)"
    )
    print(f"✅ Penalización promedio por vuelo: {total_penalty / len(assignment):.2f}")
    
    # ==========================================
    # 4. MÉTRICAS A-CDM (EUROCONTROL)
    # ==========================================
    if "tobt" in df.columns:
        print("\n" + "=" * 120)
        print("✈️ MÉTRICAS A-CDM (EUROCONTROL)")
        print("=" * 120)
        print(f"✅ AIBT/MTTT/TOBT calculados para {len(assignment)} vuelos")
        
        if "mttt" in df.columns:
            mttt_counts = df["mttt"].value_counts().to_dict()
            print("📊 Distribución de MTTT:")
            for mttt_val, count in sorted(mttt_counts.items()):
                aircraft_hint = _get_aircraft_hint(str(mttt_val))
                print(f"   • {mttt_val} min{aircraft_hint}: {count} vuelos")
    
    # ==========================================
    # 5. IMPACTO DEL MACHINE LEARNING
    # ==========================================
    print("\n" + "=" * 120)
    print("🤖 IMPACTO DEL MACHINE LEARNING")
    print("=" * 120)
    
    risk_counts = {"high": 0, "medium": 0, "low": 0}
    total_buffer_added = 0
    
    for flight in assignment:
        risk = flight.get("risk_level", "low")
        risk_counts[risk] += 1
        total_buffer_added += flight.get("buffer_extension", 0)
    
    print("📊 Distribución de riesgo:")
    print(f"   🔴 Alto riesgo: {risk_counts['high']} vuelos")
    print(f"   🟡 Riesgo medio: {risk_counts['medium']} vuelos")
    print(f"   🟢 Bajo riesgo: {risk_counts['low']} vuelos")
    print(
        f"\n⏱️  Buffer total agregado: {total_buffer_added} minutos "
        f"({total_buffer_added / 60:.1f} horas)"
    )
    print(f"   Promedio por vuelo: {total_buffer_added / len(assignment):.1f} minutos")
    
    # Resumen de Taxi Time
    if "taxi_time_minutes" in df.columns:
        avg_taxi = df["taxi_time_minutes"].mean()
        min_taxi = df["taxi_time_minutes"].min()
        max_taxi = df["taxi_time_minutes"].max()
        print(f"\n🛬 Taxi Time promedio: {avg_taxi:.1f} min")
        print(f"   Rango: {min_taxi:.0f} - {max_taxi:.0f} min")
    
    print("=" * 120)


# ==========================================
# FUNCIONES AUXILIARES PRIVADAS
# ==========================================

def _get_aircraft_hint(mttt_value: str) -> str:
    """
    Retorna una descripción del tipo de aeronave basado en el MTTT.
    
    Args:
        mttt_value: Valor del MTTT como string.
        
    Returns:
        String descriptivo del tipo de aeronave.
    """
    hints = {
        "35": " (Regional/E175)",
        "45": " (Narrowbody/737/A320)",
        "50": " (Widebody/A330)",
        "75": " (Widebody/777)",
        "90": " (Ultra Widebody/A380)",
    }
    return hints.get(mttt_value, "")