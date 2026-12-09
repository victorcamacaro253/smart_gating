"""
Cargador de configuración de puertas del aeropuerto.

Responsabilidades:
    1. Cargar configuración desde JSON/YAML
    2. Validar estructura de puertas (tamaño, terminal, preferencias)
    3. Proveer acceso a layouts y preferencias de terminales
    
Patrón: Configuration Loader
"""

import os
import json
import logging
from typing import Dict, Any, List

logger = logging.getLogger(__name__)


class GateConfigError(Exception):
    """Excepción lanzada cuando la configuración de puertas es inválida."""
    pass


class GateLoader:
    """
    Cargador profesional de configuración de puertas.
    
    Ejemplo:
        loader = GateLoader("config/airport_config.json")
        gates = loader.load()
        layout = loader.get_visual_layout()
    """
    
    VALID_SIZES = {'small', 'medium', 'large'}
    REQUIRED_GATE_FIELDS = {'size', 'terminal', 'preferred_airlines'}
    
    def __init__(self, config_path: str):
        """
        Args:
            config_path: Ruta al archivo JSON de configuración
        """
        self.config_path = config_path
        self._config: Dict[str, Any] = {}
    
    def load(self) -> Dict[str, Dict]:
        """
        Carga la configuración de puertas.
        
        Returns:
            Diccionario de puertas con sus propiedades
            
        Raises:
            FileNotFoundError: Si no existe el archivo
            GateConfigError: Si la estructura es inválida
        """
        if not os.path.exists(self.config_path):
            raise FileNotFoundError(
                f"❌ Archivo de configuración no encontrado: {self.config_path}\n"
                f"   Crea uno con el formato esperado (ver docs/CONFIG.md)"
            )
        
        with open(self.config_path, 'r', encoding='utf-8') as f:
            self._config = json.load(f)
        
        self._validate()
        logger.info(f"✅ Configuración de puertas cargada: {len(self._config['gates'])} puertas")
        
        return self._config['gates']
    
    def _validate(self):
        """Valida la estructura de la configuración."""
        if 'gates' not in self._config:
            raise GateConfigError("❌ La configuración debe tener una clave 'gates'")
        
        for gate_id, gate_info in self._config['gates'].items():
            # Campos obligatorios
            missing = self.REQUIRED_GATE_FIELDS - set(gate_info.keys())
            if missing:
                raise GateConfigError(
                    f"❌ Puerta {gate_id}: campos faltantes {missing}"
                )
            
            # Tamaño válido
            if gate_info['size'] not in self.VALID_SIZES:
                raise GateConfigError(
                    f"❌ Puerta {gate_id}: tamaño '{gate_info['size']}' inválido. "
                    f"Valores permitidos: {self.VALID_SIZES}"
                )
            
            # preferred_airlines debe ser lista
            if not isinstance(gate_info['preferred_airlines'], list):
                raise GateConfigError(
                    f"❌ Puerta {gate_id}: 'preferred_airlines' debe ser una lista"
                )
        
        logger.info("✅ Estructura de configuración validada")
    
    def get_visual_layout(self) -> Dict[str, Dict]:
        """
        Retorna el layout visual con coordenadas para el dashboard.
        
        Si la configuración no tiene coordenadas, las genera automáticamente
        agrupando por terminal.
        """
        gates = self.load()
        layout = {}
        
        # Agrupar por terminal para generar coordenadas
        terminals = {}
        for gate_id, info in gates.items():
            t = info['terminal']
            terminals.setdefault(t, []).append(gate_id)
        
        # Posiciones Y por terminal
        terminal_y = {'A': 8, 'B': 5, 'C': 2, 'D': -1, 'E': -4}
        
        for terminal, gate_ids in terminals.items():
            y = terminal_y.get(terminal, 0)
            for i, gate_id in enumerate(sorted(gate_ids)):
                layout[gate_id] = {
                    'x': 1 + i * 2,
                    'y': y,
                    'terminal': terminal,
                    'size': gates[gate_id]['size'],
                    'preferred_airlines': gates[gate_id]['preferred_airlines']
                }
        
        return layout
    
    def get_terminal_preferences(self) -> Dict[str, List[str]]:
        """Extrae las aerolíneas preferidas por terminal."""
        gates = self.load()
        prefs = {}
        for gate_id, info in gates.items():
            t = info['terminal']
            prefs.setdefault(t, set()).update(info['preferred_airlines'])
        return {t: sorted(list(p)) for t, p in prefs.items()}
    
    def get_gates_by_size(self, size: str) -> List[str]:
        """Retorna IDs de puertas de un tamaño específico."""
        gates = self.load()
        return [gid for gid, info in gates.items() if info['size'] == size]