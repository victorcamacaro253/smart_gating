"""
Página 3: Simulador What-If (Versión Production-Ready)
Incluye: Escenarios personalizados, Comparación multi-escenario y Exportación CSV.
"""

import streamlit as st
import pandas as pd
from pathlib import Path

from src.simulation.what_if_engine import WhatIfEngine

# ==========================================
# VALIDACIÓN DE DATOS
# ==========================================
if 'df' not in st.session_state or 'gates_config' not in st.session_state:
    st.error("⚠️ No hay datos cargados.")
    st.stop()

df = st.session_state['df']
gates_config = st.session_state['gates_config']

st.title("🔮 Simulador What-If - Planificación de Contingencias")
st.markdown("Simula escenarios operativos complejos y analiza el impacto en tiempo real.")

# ==========================================
# PREPARACIÓN DE VUELOS PARA SIMULACIÓN
# ==========================================
def prepare_flights_for_sim(dataframe):
    flights = []
    for _, row in dataframe.iterrows():
        size = row.get('size_required', 'medium')
        if 'size_required' not in row:
            aircraft = str(row.get('aircraft', '')).lower()
            if any(x in aircraft for x in ['777', '747', '787', '380']): size = 'large'
            elif any(x in aircraft for x in ['319', '175', '190', 'crj']): size = 'small'
            else: size = 'medium'
        
        flights.append({
            "flight_id": row['flight_id'], "aircraft_type": row.get('aircraft_type', 'Boeing 737'),
            "size_required": size,
            "arrival_time": row.get('arrival_time', row.get('arrival', '08:00')),
            "departure_time": row.get('departure_time', row.get('departure', '10:00')),
            "airline": row['airline'], "passengers": int(row.get('passengers', 100)),
            "connections": int(row.get('connections', 10)),
            "risk_level": row.get('risk_level', 'low'), "buffer_extension": row.get('buffer_extension', 0)
        })
    return flights

flights_for_sim = prepare_flights_for_sim(df)

# ==========================================
# SECCIÓN 1: SIMULADOR DE ESCENARIOS
# ==========================================
col_sim1, col_sim2 = st.columns([1, 2])

with col_sim1:
    scenario = st.selectbox("Selecciona un Escenario:", [
        "🚪 Cerrar puerta específica", 
        "🏢 Cerrar terminal completa", 
        "⏱️ Pico de retrasos general",
        "⚙️ Escenario Personalizado (Combinado)"
    ])
    
    # Inputs dinámicos según el escenario
    closed_gates = []
    closed_terminals = []
    delay_minutes = 0
    
    if scenario == "🚪 Cerrar puerta específica":
        closed_gates = [st.selectbox("Puerta a cerrar:", options=sorted(gates_config.keys()))]
    elif scenario == "🏢 Cerrar terminal completa":
        closed_terminals = [st.selectbox("Terminal a cerrar:", options=["A", "B", "C"])]
    elif scenario == "⏱️ Pico de retrasos general":
        delay_minutes = st.slider("Minutos de retraso para todos los vuelos:", 0, 120, 30)
    elif scenario == "⚙️ Escenario Personalizado (Combinado)":
        st.markdown("**Configura tu escenario de contingencia:**")
        closed_gates = st.multiselect("Puertas a cerrar:", options=sorted(gates_config.keys()))
        closed_terminals = st.multiselect("Terminales a cerrar:", options=["A", "B", "C"])
        delay_minutes = st.slider("Retraso general (minutos):", 0, 120, 0)

    run_sim = st.button("🚀 Ejecutar Simulación", type="primary", use_container_width=True)

with col_sim2:
    st.info("💡 El motor recalcula la asignación óptima considerando todas las restricciones combinadas.")

# ==========================================
# EJECUCIÓN Y RESULTADOS
# ==========================================
if run_sim:
    with st.spinner("⏳ Simulando escenario..."):
        engine = WhatIfEngine(flights_for_sim, gates_config)
        
        if scenario == "🚪 Cerrar puerta específica":
            result = engine.simulate_gate_closure(closed_gates[0])
        elif scenario == "🏢 Cerrar terminal completa":
            result = engine.simulate_terminal_closure(closed_terminals[0])
        elif scenario == "⏱️ Pico de retrasos general":
            result = engine.simulate_delay_spike(delay_minutes)
        else:
            result = engine.simulate_custom_scenario(closed_gates, closed_terminals, delay_minutes)
        
        # Guardar en session state para exportar
        st.session_state['last_sim_result'] = result
        
        if result['success']:
            st.success(f"✅ Simulación completada en **{result['solve_time']:.3f}s**")
            
            changes = result['changes']
            impact = result['impact_analysis']
            
            # Métricas de impacto
            res_col1, res_col2, res_col3 = st.columns(3)
            with res_col1:
                st.metric("Vuelos Reasignados", len(changes))
            with res_col2:
                pref_change = impact.get('preference_rate_change', 0)
                st.metric("Impacto en Preferencia", f"{pref_change:+.1f}%", delta=f"{pref_change:+.1f}%")
            with res_col3:
                pen_change = impact.get('penalty_change', 0)
                st.metric("Cambio en Penalización", f"{pen_change:+.1f}")
            
            # Tabla de cambios
            if changes:
                st.markdown("#### 📋 Detalle de Vuelos Afectados")
                changes_df = pd.DataFrame(changes)
                st.dataframe(
                    changes_df[['flight_id', 'old_gate', 'new_gate', 'old_terminal', 'new_terminal']],
                    width="stretch", hide_index=True
                )
            else:
                st.success("🎉 El sistema absorbió el impacto sin necesidad de reasignaciones masivas.")
        else:
            st.error("❌ **Escenario Infactible**")
            st.warning(f"El optimizador no encontró solución válida. Detalle: {result.get('error', 'Desconocido')}")

# Botón de Exportar (aparece si hay un resultado)
if 'last_sim_result' in st.session_state and st.session_state['last_sim_result'].get('success'):
    result = st.session_state['last_sim_result']
    if result['changes']:
        csv = pd.DataFrame(result['changes']).to_csv(index=False).encode('utf-8')
        st.download_button(
            label="⬇️ Descargar Reporte de Reasignación (CSV)",
            data=csv,
            file_name=f"what_if_report_{pd.Timestamp.now().strftime('%Y%m%d_%H%M')}.csv",
            mime="text/csv",
        )

# ==========================================
# SECCIÓN 2: COMPARACIÓN MULTI-ESCENARIO
# ==========================================
st.markdown("---")
st.subheader("📊 Comparación de Escenarios Críticos")
st.markdown("Ejecuta y compara automáticamente los 3 escenarios de contingencia más comunes.")

if st.button("🔄 Ejecutar Comparación Multi-Escenario", use_container_width=True):
    with st.spinner("Ejecutando 3 escenarios en paralelo..."):
        engine = WhatIfEngine(flights_for_sim, gates_config)
        
        # Escenario 1: Cierre Terminal A
        res1 = engine.simulate_terminal_closure("A")
        # Escenario 2: Cierre de 3 puertas críticas
        res2 = engine.simulate_custom_scenario(closed_gates=["A1", "A2", "B1"])
        # Escenario 3: Retraso masivo de 45 min
        res3 = engine.simulate_delay_spike(45)
        
        comparison_data = []
        for res in [res1, res2, res3]:
            if res['success']:
                comparison_data.append({
                    "Escenario": res['scenario'],
                    "Tiempo (s)": f"{res['solve_time']:.2f}",
                    "Vuelos Reasignados": len(res['changes']),
                    "Impacto Preferencia": f"{res['impact_analysis'].get('preference_rate_change', 0):+.1f}%",
                    "Cambio Penalización": f"{res['impact_analysis'].get('penalty_change', 0):+.1f}",
                    "Severidad": res['impact_analysis'].get('severity', 'N/A').upper()
                })
        
        comp_df = pd.DataFrame(comparison_data)
        st.dataframe(comp_df, use_container_width=True, hide_index=True)
        
        st.info("💡 **Análisis:** Esta tabla permite a los operadores evaluar rápidamente qué contingencia tiene el menor impacto operativo.")