"""
Gestión centralizada del estado de la sesión (Session State).
Evita KeyErrors en aplicaciones multi-página de Streamlit.
"""
import streamlit as st

DEFAULT_MODE = "📊 Histórico (Kaggle 2015)"

def init_session_state() -> None:
    """Garantiza que las variables globales existan sin importar qué página cargue primero."""
    if "operation_mode" not in st.session_state:
        st.session_state["operation_mode"] = DEFAULT_MODE
    
    if "df" not in st.session_state:
        st.session_state["df"] = None
        
    if "airport_layout" not in st.session_state:
        st.session_state["airport_layout"] = {}