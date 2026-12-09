"""
Configuración global del proyecto AeroMind.

Este módulo centraliza todas las rutas y constantes del proyecto,
evitando el uso de paths relativos frágiles (os.path.dirname anidados).
"""

from pathlib import Path

# ==========================================
# RUTAS DEL PROYECTO (Single Source of Truth)
# ==========================================

# src/config.py -> parent = src -> parent = smart-gating (raíz)
PROJECT_ROOT = Path(__file__).parent.parent

SRC_DIR = PROJECT_ROOT / "src"
DATA_DIR = PROJECT_ROOT / "data"
CONFIG_DIR = PROJECT_ROOT / "config"
PHOTOS_DIR = PROJECT_ROOT / "photos"
DASHBOARD_DIR = PROJECT_ROOT / "dashboard"

# Subdirectorios de datos
RAW_DATA_DIR = DATA_DIR / "raw"
PROCESSED_DATA_DIR = DATA_DIR / "processed"
MODELS_DIR = DATA_DIR / "models"

# Subdirectorios de fotos (biometría)
PHOTO_REGISTRO_DIR = PHOTOS_DIR / "registro"
PHOTO_LIVE_DIR = PHOTOS_DIR / "live"

# ==========================================
# ARCHIVOS DE CONFIGURACIÓN
# ==========================================
AIRPORT_CONFIG_PATH = CONFIG_DIR / "airport_config.json"
GATE_ASSIGNMENT_RESULT = PROJECT_ROOT / "gate_assignment_result.json"
LIVE_ASSIGNMENT_RESULT = PROJECT_ROOT / "live_assignment_result.json"
BIOMETRIC_MAPPING_FILE = PHOTOS_DIR / "mapeo.csv"


def ensure_directories_exist() -> None:
    """
    Crea los directorios necesarios si no existen.
    Útil en el primer arranque del proyecto.
    """
    for directory in [RAW_DATA_DIR, PROCESSED_DATA_DIR, MODELS_DIR, 
                      PHOTO_REGISTRO_DIR, PHOTO_LIVE_DIR]:
        directory.mkdir(parents=True, exist_ok=True)