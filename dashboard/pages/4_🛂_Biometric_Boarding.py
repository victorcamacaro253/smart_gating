"""
Página 4: Simulación de Embarque Biométrico
"""

import streamlit as st
import pandas as pd
import os
from pathlib import Path


from utils.config import PHOTO_DIR_REGISTRO, PHOTO_DIR_LIVE, BIOMETRIC_THRESHOLD
from src.biometrics import BiometricBoardingEngine

if 'df' not in st.session_state:
    st.error("⚠️ No hay datos cargados.")
    st.stop()

df = st.session_state['df']

st.title("🛂 Simulación de Embarque Biométrico")
st.markdown("Simula el flujo de pasajeros usando reconocimiento facial con InsightFace (ArcFace).")

col_sim_bio1, col_sim_bio2 = st.columns([1, 2])

with col_sim_bio1:
    available_flights = df['flight_id'].unique().tolist()
    selected_flight = st.selectbox("Seleccionar Vuelo:", available_flights)
    
    flight_info = df[df['flight_id'] == selected_flight].iloc[0]
    st.info(f"**Puerta:** {flight_info['gate']} ({flight_info['terminal']})\n\n**Aerolínea:** {flight_info['airline']}")
    
    num_scans = st.slider("Número de escaneos:", 20, 100, 50)
    
    run_bio_sim = st.button("▶️ Iniciar Simulación", type="primary", use_container_width=True)

with col_sim_bio2:
    st.info("💡 Verificación 1:1 con embeddings de 512D. Tiempo de match <1ms.")

if run_bio_sim:
    with st.spinner("🔄 Procesando flujo de pasajeros..."):
        engine = BiometricBoardingEngine(threshold=BIOMETRIC_THRESHOLD)
        
        bio_events = engine.run_simulation(
            flight_id=selected_flight,
            photo_dir=str(PHOTO_DIR_REGISTRO),
            live_photo_dir=str(PHOTO_DIR_LIVE),
            total_scans=num_scans
        )
        
        mode_info = engine.get_mode_info()
        
        if mode_info["is_real_ml"]:
            st.success(
                f"🧠 **MODO: InsightFace (ArcFace)** | "
                f"{mode_info['passengers_loaded']} pasajeros | "
                f"Threshold: {mode_info['threshold']}"
            )
        else:
            st.warning("🎲 **MODO: Sintético (Fallback)**")
        
        # Métricas
        total_scans = len(bio_events)
        successes = len(bio_events[bio_events['Estado'] == "✅ ÉXITO"])
        alerts = len(bio_events[bio_events['Estado'].str.contains("ALERTA")])
        avg_time = bio_events['Tiempo'].apply(lambda x: float(x.replace(' ms', ''))).mean()
        
        met_col1, met_col2, met_col3, met_col4 = st.columns(4)
        met_col1.metric("Total Escaneos", total_scans)
        met_col2.metric("✅ Éxitos", successes)
        met_col3.metric("🚨 Alertas", alerts, delta=f"{(alerts/total_scans)*100:.1f}%")
        met_col4.metric("⏱️ Tiempo Match", f"{avg_time:.2f} ms")
        
        # Métricas biométricas
        bio_metrics = engine.get_biometric_metrics()
        met_far, met_frr = st.columns(2)
        with met_far:
            st.metric("🛡️ FAR", f"{bio_metrics['FAR']*100:.1f}%", help="False Acceptance Rate")
        with met_frr:
            st.metric("🚫 FRR", f"{bio_metrics['FRR']*100:.1f}%", help="False Rejection Rate")
        
        # Tabla de eventos
        def color_events(val):
            if "✅" in val:
                return 'background-color: #d4edda; color: #155724'
            if "🚨" in val:
                return 'background-color: #f8d7da; color: #721c24; font-weight: bold'
            if "⚠️" in val:
                return 'background-color: #fff3cd; color: #856404; font-weight: bold'
            if "❌" in val:
                return 'background-color: #f8d7da; color: #721c24'
            return ''
        
        styled_df = bio_events.style.map(color_events, subset=['Estado'])
        st.dataframe(styled_df, height=300, width="stretch", hide_index=True)
        
        if alerts > 0:
            st.warning(f"⚠️ **Acción Requerida:** {alerts} anomalías detectadas en puerta {flight_info['gate']}.")