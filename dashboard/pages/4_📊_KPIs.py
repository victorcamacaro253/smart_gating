"""
Página 2: Análisis Detallado y Métricas
"""

import streamlit as st
import pandas as pd
from pathlib import Path

from utils.data_manager import time_to_minutes
from utils.ui_components import render_metrics_cards, render_timeline, render_airline_analysis, render_detailed_table

if 'df' not in st.session_state or st.session_state['df'] is None:
    st.error("⚠️ No hay datos cargados.")
    st.info("💡 **Solución:** Vuelve a la página principal (**Home**), selecciona un modo y espera a que carguen los datos.")
    st.stop()

df = st.session_state['df']
airport_layout = st.session_state.get('airport_layout', {})

st.title("📊 Análisis Detallado y Métricas")

# Métricas principales
render_metrics_cards(df,airport_layout)

st.markdown("---")

# ==========================================
# 🆕 TIMELINE CON SLIDER DINÁMICO (Nivel Senior)
# ==========================================
st.subheader("⏰ Timeline del Día")

try:
    # Obtener los límites reales de los datos
    min_arrival = str(df['arrival'].min())
    max_departure = str(df['departure'].max())
    
    # Calcular el punto medio exacto de la actividad aérea
    arr_min = time_to_minutes(min_arrival)
    dep_min = time_to_minutes(max_departure)
    mid_min = (arr_min + dep_min) // 2
    mid_time = f"{(mid_min // 60) % 24:02d}:{mid_min % 60:02d}"
    
except Exception:
    # Fallback de emergencia solo si las columnas no existen
    mid_time = "12:00"

time_options = [f"{hour:02d}:{minute:02d}" for hour in range(0, 24) for minute in [0, 15, 30, 45]]

def get_closest_time(target_time_str: str, options_list: list) -> str:
    """Encuentra la opción de tiempo más cercana en la lista."""
    target_mins = int(target_time_str.split(':')[0]) * 60 + int(target_time_str.split(':')[1])
    return min(
        options_list,
        key=lambda opt: abs((int(opt.split(':')[0]) * 60 + int(opt.split(':')[1])) - target_mins)
    )

# El slider siempre iniciará en el punto medio de la actividad real
default_slider_time = get_closest_time(mid_time, time_options)

selected_time = st.select_slider(
    "Selecciona la hora:",
    options=time_options,
    value=default_slider_time  # 🆕 Ya no es "12:00" hardcodeado
)

# Renderizar el timeline con la hora calculada
render_timeline(df, selected_time)

st.markdown("---")

# Análisis por aerolínea
st.subheader("🏷️ Análisis por Aerolínea")
render_airline_analysis(df)

st.markdown("---")

# Tabla detallada
render_detailed_table(df)