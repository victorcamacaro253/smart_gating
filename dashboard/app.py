"""
AeroMind Dashboard 2.0 - Centro de Control Aeroportuario
Entry point principal con navegación multi-página y UI profesional.
"""

import streamlit as st
import pandas as pd
from pathlib import Path
from typing import Optional
from datetime import datetime
from dotenv import load_dotenv

# ==========================================
# CONFIGURACIÓN INICIAL
# ==========================================
PROJECT_ROOT = Path(__file__).parent.parent
load_dotenv(PROJECT_ROOT / '.env')

import os
print(f"🔐 OPENSKY_USERNAME cargado: {bool(os.getenv('OPENSKY_USERNAME'))}")

from utils.config import GATES_CONFIG_PATH, GATE_ASSIGNMENT_RESULT
from utils.data_manager import load_gates_config, load_batch_data, load_live_data
from utils.state import init_session_state

ASSETS_DIR = Path(__file__).parent / "assets"


# ==========================================
# CSS PROFESIONAL
# ==========================================
PROFESSIONAL_CSS = """
<style>
    /* Reset y base */
    .stApp {
        background: linear-gradient(135deg, #0d1117 0%, #161b22 50%, #0d1117 100%);
    }
    
    /* Header principal */
    .main-header {
        background: linear-gradient(135deg, #1a2332 0%, #2d3748 100%);
        padding: 2rem;
        border-radius: 15px;
        border: 1px solid rgba(255,255,255,0.1);
        box-shadow: 0 8px 32px rgba(0,0,0,0.3);
        margin-bottom: 2rem;
    }
    
    .main-header h1 {
        color: #ffffff;
        font-size: 2.5rem;
        font-weight: 700;
        margin: 0;
        text-shadow: 0 2px 4px rgba(0,0,0,0.5);
    }
    
    .main-header .subtitle {
        color: #a0aec0;
        font-size: 1.1rem;
        margin-top: 0.5rem;
    }
    
    .main-header .version-badge {
        display: inline-block;
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        color: white;
        padding: 0.3rem 0.8rem;
        border-radius: 20px;
        font-size: 0.85rem;
        font-weight: 600;
        margin-top: 0.5rem;
    }
    
    /* Status indicators */
    .status-indicator {
        display: inline-flex;
        align-items: center;
        gap: 0.5rem;
        padding: 0.4rem 0.8rem;
        border-radius: 20px;
        font-size: 0.85rem;
        font-weight: 600;
        margin-right: 0.5rem;
    }
    
    .status-online {
        background: rgba(0, 200, 83, 0.15);
        color: #00C853;
        border: 1px solid rgba(0, 200, 83, 0.3);
    }
    
    .status-warning {
        background: rgba(255, 165, 0, 0.15);
        color: #FFA500;
        border: 1px solid rgba(255, 165, 0, 0.3);
    }
    
    /* Mode badges */
    .mode-badge {
        padding: 0.6rem 1.2rem;
        border-radius: 25px;
        font-weight: 700;
        text-align: center;
        margin: 1rem 0;
        font-size: 0.95rem;
        box-shadow: 0 4px 12px rgba(0,0,0,0.2);
    }
    
    .mode-hist {
        background: linear-gradient(135deg, #3182ce 0%, #2c5282 100%);
        color: white;
        border: 1px solid rgba(66, 153, 225, 0.5);
    }
    
    .mode-live {
        background: linear-gradient(135deg, #e53e3e 0%, #c53030 100%);
        color: white;
        border: 1px solid rgba(245, 101, 101, 0.5);
        animation: pulse-live 2s infinite;
    }
    
    @keyframes pulse-live {
        0%, 100% { box-shadow: 0 0 0 0 rgba(229, 62, 62, 0.7); }
        50% { box-shadow: 0 0 0 10px rgba(229, 62, 62, 0); }
    }
    
    /* Navigation cards */
    .nav-card {
        background: linear-gradient(135deg, #1e293b 0%, #334155 100%);
        border: 1px solid rgba(255,255,255,0.1);
        border-radius: 12px;
        padding: 1.5rem;
        margin: 0.5rem 0;
        transition: all 0.3s ease;
        cursor: pointer;
    }
    
    .nav-card:hover {
        transform: translateY(-5px);
        box-shadow: 0 12px 24px rgba(0,0,0,0.4);
        border-color: rgba(102, 126, 234, 0.5);
    }
    
    .nav-card h3 {
        color: #ffffff;
        font-size: 1.3rem;
        margin: 0 0 0.5rem 0;
    }
    
    .nav-card p {
        color: #a0aec0;
        font-size: 0.95rem;
        margin: 0;
    }
    
    .nav-card .icon {
        font-size: 2.5rem;
        margin-bottom: 0.5rem;
    }
    
    /* KPI Cards */
    .kpi-card {
        background: linear-gradient(135deg, #1e293b 0%, #334155 100%);
        border: 1px solid rgba(255,255,255,0.1);
        border-radius: 12px;
        padding: 1.5rem;
        text-align: center;
        box-shadow: 0 4px 12px rgba(0,0,0,0.2);
    }
    
    .kpi-card .value {
        font-size: 2.5rem;
        font-weight: 700;
        color: #ffffff;
        margin: 0.5rem 0;
    }
    
    .kpi-card .label {
        color: #a0aec0;
        font-size: 0.9rem;
        font-weight: 600;
        text-transform: uppercase;
        letter-spacing: 1px;
    }
    
    .kpi-card .delta {
        font-size: 0.85rem;
        margin-top: 0.5rem;
        font-weight: 600;
    }
    
    .delta-positive { color: #00C853; }
    .delta-negative { color: #FF4444; }
    .delta-neutral { color: #FFA500; }
    
    /* Sidebar styling */
    .sidebar-section {
        background: rgba(30, 41, 59, 0.5);
        border-radius: 10px;
        padding: 1rem;
        margin: 1rem 0;
        border: 1px solid rgba(255,255,255,0.05);
    }
    
    .sidebar-section h4 {
        color: #ffffff;
        margin: 0 0 0.5rem 0;
        font-size: 1rem;
    }
    
    /* Footer */
    .footer {
        background: linear-gradient(135deg, #1a2332 0%, #2d3748 100%);
        padding: 2rem;
        border-radius: 15px;
        border: 1px solid rgba(255,255,255,0.1);
        margin-top: 3rem;
        text-align: center;
    }
    
    .footer p {
        color: #a0aec0;
        margin: 0.3rem 0;
    }
    
    .footer .standards {
        display: flex;
        justify-content: center;
        gap: 1rem;
        margin-top: 1rem;
        flex-wrap: wrap;
    }
    
    .footer .standard-badge {
        background: rgba(102, 126, 234, 0.2);
        color: #667eea;
        padding: 0.3rem 0.8rem;
        border-radius: 15px;
        font-size: 0.8rem;
        font-weight: 600;
        border: 1px solid rgba(102, 126, 234, 0.3);
    }
    
    /* Custom radio buttons */
    .custom-radio {
        background: rgba(30, 41, 59, 0.5);
        border-radius: 10px;
        padding: 1rem;
        margin: 0.5rem 0;
        border: 2px solid transparent;
        transition: all 0.3s ease;
    }
    
    .custom-radio:hover {
        border-color: rgba(102, 126, 234, 0.5);
    }
    
    /* Hide default Streamlit elements */
    div[data-testid="stSidebar"] {
        background: linear-gradient(180deg, #0d1117 0%, #161b22 100%);
    }
    
    div[data-testid="stSidebar"] .stRadio > label {
        color: #ffffff;
    }
</style>
"""


# ==========================================
# FUNCIONES DE RENDERIZADO
# ==========================================

def configure_page() -> None:
    """Configura los metadatos y el layout inicial de Streamlit."""
    st.set_page_config(
        page_title="AeroMind - Centro de Control Aeroportuario",
        page_icon="✈️",
        layout="wide",
        initial_sidebar_state="expanded",
    )


def render_header() -> None:
    """Renderiza el header profesional del dashboard."""
    now = datetime.now()
    
    st.markdown("""
    <div class="main-header">
        <div style="display: flex; justify-content: space-between; align-items: center;">
            <div>
                <h1>✈️ AeroMind</h1>
                <p class="subtitle">Centro de Control Aeroportuario Inteligente</p>
                <span class="version-badge">v2.0 Production</span>
            </div>
            <div style="text-align: right;">
                <div style="color: #a0aec0; font-size: 0.9rem;">
                    🕐 {time}<br>
                    📅 {date}
                </div>
            </div>
        </div>
    </div>
    """.format(
        time=now.strftime("%H:%M:%S"),
        date=now.strftime("%d/%m/%Y")
    ), unsafe_allow_html=True)


def render_status_indicators() -> None:
    """Renderiza indicadores de estado del sistema."""
    col1, col2, col3 = st.columns(3)
    
    with col1:
        st.markdown("""
        <div class="status-indicator status-online style='margin-bottom: 1rem;'">
            <span>🟢</span>
            <span>ML Engine</span>
        </div>
        """, unsafe_allow_html=True)
    
    with col2:
        st.markdown("""
        <div class="status-indicator status-online  style='margin-bottom: 1rem;'">
            <span>🟢</span>
            <span>OR-Tools Solver</span>
        </div>
        """, unsafe_allow_html=True)
    
    with col3:
        st.markdown("""
        <div class="status-indicator status-online  style='margin-bottom: 1rem;'">
            <span>🟢</span>
            <span>Dashboard</span>
        </div>
        """, unsafe_allow_html=True)


def render_kpi_cards(df: pd.DataFrame) -> None:
    """Renderiza tarjetas KPI con métricas clave."""
    if df is None or df.empty:
        return
    
    total_flights = len(df)
    total_pax = int(df['passengers'].sum()) if 'passengers' in df.columns else 0
    total_connections = int(df['connections'].sum()) if 'connections' in df.columns else 0
    preferred_pct = (df['in_preferred_terminal'].sum() / total_flights * 100) if 'in_preferred_terminal' in df.columns else 0
    gates_used = df['gate'].nunique() if 'gate' in df.columns else 0
    
    avg_taxi = df['taxi_time_minutes'].mean() if 'taxi_time_minutes' in df.columns else 0
    savings = max(0, 20 - avg_taxi) if avg_taxi > 0 else 0
    
    col1, col2, col3, col4, col5, col6 = st.columns(6)
    
    with col1:
        st.markdown(f"""
        <div class="kpi-card">
            <div class="label">✈️ Vuelos Activos</div>
            <div class="value">{total_flights}</div>
            <div class="delta delta-neutral">En operación</div>
        </div>
        """, unsafe_allow_html=True)
    
    with col2:
        st.markdown(f"""
        <div class="kpi-card">
            <div class="label">👥 Pasajeros</div>
            <div class="value">{total_pax:,}</div>
            <div class="delta delta-neutral">Total en puertas</div>
        </div>
        """, unsafe_allow_html=True)
    
    with col3:
        st.markdown(f"""
        <div class="kpi-card">
            <div class="label">🎯 Eficiencia</div>
            <div class="value">{preferred_pct:.1f}%</div>
            <div class="delta {'delta-positive' if preferred_pct > 80 else 'delta-warning'}">Terminal preferida</div>
        </div>
        """, unsafe_allow_html=True)
    
    with col4:
        st.markdown(f"""
        <div class="kpi-card">
            <div class="label">🚪 Puertas Usadas</div>
            <div class="value">{gates_used}</div>
            <div class="delta delta-neutral">De 22 disponibles</div>
        </div>
        """, unsafe_allow_html=True)
    
    with col5:
        st.markdown(f"""
        <div class="kpi-card">
            <div class="label">🛬 Taxi Time</div>
            <div class="value">{avg_taxi:.1f}m</div>
            <div class="delta delta-positive">Promedio</div>
        </div>
        """, unsafe_allow_html=True)
    
    with col6:
        st.markdown(f"""
        <div class="kpi-card">
            <div class="label">⛽ Ahorro</div>
            <div class="value">{savings:.1f}m</div>
            <div class="delta delta-positive">Por vuelo</div>
        </div>
        """, unsafe_allow_html=True)


def render_navigation_cards() -> None:
    """Renderiza tarjetas de navegación interactivas."""
    st.markdown("<h2 style='color: #ffffff; margin-top: 3rem;'>🧭 Módulos del Sistema</h2>", unsafe_allow_html=True)
    st.markdown("<p style='color: #a0aec0;'>Selecciona un módulo para explorar sus funcionalidades:</p>", unsafe_allow_html=True)
    
    col1, col2 = st.columns(2)
    
    with col1:
        st.markdown("""
        <div class="nav-card">
            <div class="icon">🗺️</div>
            <h3>Airport Map</h3>
            <p>Mapa interactivo en tiempo real con animación de rodaje, taxiways, jet bridges e indicador de viento. Visualiza la ocupación de puertas y el flujo de operaciones.</p>
        </div>
        """, unsafe_allow_html=True)
        
        st.markdown("""
        <div class="nav-card">
            <div class="icon">🔮</div>
            <h3>What-If Simulator</h3>
            <p>Simula escenarios de contingencia: cierre de puertas, terminales, retrasos masivos. Analiza el impacto en reasignaciones y métricas operacionales.</p>
        </div>
        """, unsafe_allow_html=True)
    
    with col2:
        st.markdown("""
        <div class="nav-card">
            <div class="icon">📊</div>
            <h3>Analytics</h3>
            <p>Análisis detallado de métricas, timeline de operaciones, distribución por aerolínea y tabla completa de asignaciones con filtros avanzados.</p>
        </div>
        """, unsafe_allow_html=True)
        
        st.markdown("""
        <div class="nav-card">
            <div class="icon">🛂</div>
            <h3>Biometric Boarding</h3>
            <p>Simulación de embarque biométrico con reconocimiento facial (InsightFace). Métricas FAR/FRR, detección de tailgating y wrong-way.</p>
        </div>
        """, unsafe_allow_html=True)


def render_sidebar(operation_mode: str) -> None:
    """Renderiza el sidebar con controles y estado."""
    st.sidebar.markdown("""
    <div style="text-align: center; padding: 1rem;">
        <h2 style="color: #ffffff; margin: 0;">⚙️ Control Panel</h2>
        <p style="color: #a0aec0; font-size: 0.9rem;">Configuración del sistema</p>
    </div>
    """, unsafe_allow_html=True)
    
    st.sidebar.markdown("---")
    
    # Selector de modo
    st.sidebar.markdown("<h4 style='color: #ffffff;'>📡 Fuente de Datos</h4>", unsafe_allow_html=True)
    mode = st.sidebar.radio(
        "",
        ["📊 Histórico (Kaggle 2015)", "🔴 Tiempo Real (OpenSky Live)"],
        key="operation_mode",
        label_visibility="collapsed"
    )
    
    if mode == "📊 Histórico (Kaggle 2015)":
        st.sidebar.markdown("""
        <div class="mode-badge mode-hist">
            MODO HISTÓRICO
        </div>
        """, unsafe_allow_html=True)
        st.sidebar.info("📂 Datos pre-calculados de DFW 2015", icon="ℹ️")
    else:
        st.sidebar.markdown("""
        <div class="mode-badge mode-live">
            🔴 TIEMPO REAL
        </div>
        """, unsafe_allow_html=True)
        st.sidebar.success("🛰️ Conectado a OpenSky Network", icon="✅")
    
    st.sidebar.markdown("---")
    
    # Información del sistema
    st.sidebar.markdown("""
    <div class="sidebar-section">
        <h4>🔧 Motor de Optimización</h4>
        <p style="color: #a0aec0; font-size: 0.85rem; margin: 0;">
            <b>Algorithm:</b> OR-Tools CP-SAT<br>
            <b>Objective:</b> Multi-criteria<br>
            <b>Constraints:</b> Size, Time, Preference<br>
            <b>ML Integration:</b> RandomForest
        </p>
    </div>
    """, unsafe_allow_html=True)
    
    st.sidebar.markdown("""
    <div class="sidebar-section">
        <h4>📊 Estándares</h4>
        <p style="color: #a0aec0; font-size: 0.85rem; margin: 0;">
            ✈️ IATA AIDX<br>
            🕐 EUROCONTROL A-CDM<br>
            🔐 ISO/IEC 19794-5<br>
            📡 FAA SWIM
        </p>
    </div>
    """, unsafe_allow_html=True)


def render_footer() -> None:
    """Renderiza el footer profesional."""
    st.markdown("""
    <div class="footer">
        <p style="color: #ffffff; font-size: 1.1rem; font-weight: 600;">
            ✈️ AeroMind - Sistema Inteligente de Asignación de Puertas
        </p>
        <p style="color: #a0aec0; font-size: 0.9rem;">
            Optimizado con Google OR-Tools | ML Predictivo | Arquitectura Multi-Página
        </p>
        <p style="color: #a0aec0; font-size: 0.85rem; margin-top: 1rem;">
            Desarrollado por <b style="color: #667eea;">Victor Camacaro</b> | 2026
        </p>
        <div class="standards">
            <span class="standard-badge">IATA BCBP</span>
            <span class="standard-badge">IATA AIDX</span>
            <span class="standard-badge">EUROCONTROL A-CDM</span>
            <span class="standard-badge">ISO/IEC 19794-5</span>
            <span class="standard-badge">FAA SWIM</span>
        </div>
    </div>
    """, unsafe_allow_html=True)


# ==========================================
# LÓGICA DE NEGOCIO
# ==========================================

def load_data(operation_mode: str, gates_config: dict) -> Optional[pd.DataFrame]:
    """Carga y prepara los datos según el modo de operación."""
    if operation_mode == "📊 Histórico (Kaggle 2015)":
        df = load_batch_data(str(GATE_ASSIGNMENT_RESULT))
        
        if df is None:
            st.warning("⚠️ No se encontró 'gate_assignment_result.json'. Ejecuta `python main.py` primero.")
            return None
        
        if 'tobt' not in df.columns:
            try:
                from src.simulation.acdm_service import enrich_flights_with_tobt
                df = enrich_flights_with_tobt(df)
            except Exception as e:
                st.sidebar.warning(f"⚠️ No se pudo calcular TOBT: {e}")
        
        return df
    
    else:
        with st.spinner("🛰️ Conectando a OpenSky Network..."):
            df = load_live_data("DFW", 15)
            
            if df is None or df.empty:
                st.error("❌ No se pudieron obtener vuelos en vivo.")
                return None
            
            from src.optimizer.gate_assigner import assign_gates
            assignment_data, solve_time, total_penalty = assign_gates(
                df.to_dict('records'), gates_config
            )
            
            if assignment_data is None:
                st.error("❌ No se encontró solución óptima.")
                return None
            
            df = pd.DataFrame(assignment_data)
            
            try:
                from src.simulation.acdm_service import enrich_flights_with_tobt
                df = enrich_flights_with_tobt(df)
            except Exception as e:
                st.sidebar.warning(f"⚠️ No se pudo calcular TOBT: {e}")
            
            st.sidebar.success(f"✅ Optimización: {solve_time:.2f}s", icon="⚡")
            return df


# ==========================================
# FUNCIÓN PRINCIPAL
# ==========================================

def main() -> None:
    """Orquesta la ejecución completa del dashboard."""
    init_session_state()
    
    # 1. Inyectar CSS profesional
    st.markdown(PROFESSIONAL_CSS, unsafe_allow_html=True)
    
    # 2. Configurar página
    configure_page()
    
    # 3. Renderizar header
    render_header()
    
    # 4. Indicadores de estado
    render_status_indicators()
    
    # 5. Sidebar con controles
    render_sidebar(st.session_state.get('operation_mode', "📊 Histórico (Kaggle 2015)"))
    
    # 6. Cargar configuración y datos
    gates_data = load_gates_config(str(GATES_CONFIG_PATH))
    gates_config = gates_data['config']
    airport_layout = gates_data['layout']
    
    operation_mode = st.session_state.get('operation_mode', "📊 Histórico (Kaggle 2015)")
    df = load_data(operation_mode, gates_config)
    
    if df is None:
        st.stop()
    
    # 7. Guardar en session_state
    st.session_state['df'] = df
    st.session_state['airport_layout'] = airport_layout
    st.session_state['gates_config'] = gates_config
    
    # 8. KPI Cards
    render_kpi_cards(df)
    
    # 9. Navigation Cards
    render_navigation_cards()
    
    # 10. Footer
    render_footer()


# ==========================================
# ENTRY POINT
# ==========================================

if __name__ == "__main__":
    main()