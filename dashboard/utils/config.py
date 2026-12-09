"""
Configuración centralizada del dashboard AeroFlow.
"""

import os
from pathlib import Path

# Rutas del proyecto
PROJECT_ROOT = Path(__file__).parent.parent.parent
DASHBOARD_DIR = Path(__file__).parent.parent
CONFIG_DIR = PROJECT_ROOT / 'config'
DATA_DIR = PROJECT_ROOT / 'data'
PHOTOS_DIR = PROJECT_ROOT / 'photos'

# Archivos de configuración
GATES_CONFIG_PATH = CONFIG_DIR / 'airport_config.json'
GATE_ASSIGNMENT_RESULT = PROJECT_ROOT / 'gate_assignment_result.json'
LIVE_ASSIGNMENT_RESULT = PROJECT_ROOT / 'live_assignment_result.json'

# Configuración de OpenSky
OPENSKY_USERNAME = os.getenv('OPENSKY_USERNAME', '')
OPENSKY_PASSWORD = os.getenv('OPENSKY_PASSWORD', '')

# Configuración biométrica
BIOMETRIC_THRESHOLD = 0.40
PHOTO_DIR_REGISTRO = PHOTOS_DIR / 'registro'
PHOTO_DIR_LIVE = PHOTOS_DIR / 'live'

# Configuración de visualización
AIRPORT_CODE = "DFW"
WINDOW_SIZE_LIVE = 15
TIME_OPTIONS = [f"{hour:02d}:{minute:02d}" for hour in range(0, 24) for minute in [0, 15, 30, 45]]