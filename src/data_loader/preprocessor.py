"""
Preprocesador de datos de vuelos para el optimizador.

Responsabilidades:
    1. Limpieza (nulls, duplicados, outliers)
    2. Transformación de horarios a formato del optimizador
    3. Feature engineering (size_required, connections)
    4. Muestreo estratificado para control de volumen
    5. Resolución de operadores regionales a aerolínea matriz (3 capas)

Patrón: Service Layer / Pipeline Pattern
"""

import logging
from typing import List, Dict, Optional
import pandas as pd
import numpy as np

logger = logging.getLogger(__name__)


# ==========================================
# MAPEO DE AEROLÍNEAS REGIONALES (3 CAPAS)
# ==========================================
# Capa 1: Operador regional → Marca comercial
# Capa 2: Marca comercial → Aerolínea matriz (la que vende el ticket)
# Capa 3: Operador regional → Aerolínea matriz (resolución directa)
#
# Nota: American Eagle es una MARCA COMERCIAL que agrupa a Envoy, PSA y
# Piedmont. Por regulación DOT, la aerolínea debe informar al pasajero
# "Operated by X as American Eagle" antes de la compra, pero el ticket se
# vende bajo código AA. Para el solver de puertas, lo que importa es la
# aerolínea comercial (la que vende), no el operador regional (el que vuela).

OPERATOR_TO_BRAND = {
    # American Eagle (marca de American Airlines)
    'American Eagle': 'American Eagle',
    'Envoy Air': 'American Eagle',
    'PSA Airlines': 'American Eagle',
    'Piedmont Airlines': 'American Eagle',
    # United Express (marca de United Airlines)
    'ExpressJet': 'United Express',
    'CommutAir': 'United Express',
    'Mesa Airlines': 'United Express',
    'GoJet Airlines': 'United Express',
    'Republic Airways': 'United Express',   # aproximación
    # Delta Connection (marca de Delta Air Lines)
    'SkyWest Airlines': 'Delta Connection',  # aproximación
}

BRAND_TO_MAIN = {
    'American Eagle': 'American Airlines',
    'United Express': 'United Airlines',
    'Delta Connection': 'Delta Air Lines',
}

# Mapeo directo operador → aerolínea matriz (explícito, sin comprehension)
OPERATOR_TO_MAIN = {
    # American Eagle
    'American Eagle': 'American Airlines',
    'Envoy Air': 'American Airlines',
    'PSA Airlines': 'American Airlines',
    'Piedmont Airlines': 'American Airlines',
    # United Express
    'ExpressJet': 'United Airlines',
    'CommutAir': 'United Airlines',
    'Mesa Airlines': 'United Airlines',
    'GoJet Airlines': 'United Airlines',
    'Republic Airways': 'United Airlines',
    # Delta Connection
    'SkyWest Airlines': 'Delta Air Lines',
}


class DataPreprocessor:
    """
    Pipeline de preprocesamiento de datos de vuelos.
    
    Ejemplo:
        preprocessor = DataPreprocessor(raw_df)
        flights = (
            preprocessor
            .clean()
            .add_features()
            .sample(target=80, stratify_by=['AIRLINE', 'size_required'])
            .to_optimized_format()
        )
    """
    
    # Mapeo de códigos IATA a nombres de aerolíneas (operador real)
    AIRLINE_MAP = {
        'AA': 'American Airlines',
        'DL': 'Delta Air Lines',
        'UA': 'United Airlines',
        'WN': 'Southwest Airlines',
        'B6': 'JetBlue Airways',
        'EV': 'ExpressJet',
        'NK': 'Spirit Airlines',
        'MQ': 'American Eagle',
    }
    
    # Mapeo de tamaño a tipo de aeronave (para el dashboard)
    AIRCRAFT_BY_SIZE = {
        'large': 'Boeing 777',
        'medium': 'Boeing 737',
        'small': 'Embraer E175',
    }
    
    PASSENGERS_BY_SIZE = {'large': 280, 'medium': 160, 'small': 80}
    
    def __init__(self, df: pd.DataFrame, random_seed: int = 42):
        """
        Args:
            df: DataFrame crudo del FlightLoader
            random_seed: Semilla para reproducibilidad
        """
        self._df = df.copy()
        self.seed = random_seed
        np.random.seed(random_seed)
        logger.info(f"🔧 Preprocesador inicializado con {len(df):,} vuelos")
    
    def clean(self) -> 'DataPreprocessor':
        """
        Limpieza: elimina nulos críticos, duplicados y outliers.
        Retorna self para encadenamiento (fluent API).
        """
        initial_count = len(self._df)
        
        # Eliminar nulos en columnas críticas
        critical_cols = ['SCHEDULED_DEPARTURE', 'SCHEDULED_ARRIVAL', 'DISTANCE', 'AIRLINE']
        existing_critical = [c for c in critical_cols if c in self._df.columns]
        self._df = self._df.dropna(subset=existing_critical)
        
        # Eliminar duplicados
        self._df = self._df.drop_duplicates()
        
        # Eliminar horarios inválidos (ej: 2499)
        self._df = self._df[
            (self._df['SCHEDULED_DEPARTURE'] >= 0) & 
            (self._df['SCHEDULED_DEPARTURE'] <= 2400)
        ]
        
        removed = initial_count - len(self._df)
        logger.info(f"🧹 Limpieza completada: {removed:,} registros eliminados, {len(self._df):,} restantes")
        return self
    
    def filter_airlines(self, allowed: Optional[List[str]] = None) -> 'DataPreprocessor':
        """
        Filtra por aerolíneas permitidas y resuelve operadores regionales
        a su aerolínea matriz (la que vende el ticket).
        
        Ejemplo:
            'American Eagle'   → 'American Airlines'
            'ExpressJet'       → 'United Airlines'
            'SkyWest Airlines' → 'Delta Air Lines'
        """
        if allowed is None:
            allowed = list(self.AIRLINE_MAP.keys())
        
        self._df = self._df[self._df['AIRLINE'].isin(allowed)]
        
        # Mapeo IATA → nombre del operador real
        self._df['AIRLINE'] = self._df['AIRLINE'].map(self.AIRLINE_MAP)
        
        # 🆕 Trazabilidad: guardar el operador original antes de reasignar
        self._df['operating_airline'] = self._df['AIRLINE']
        
        # 🆕 Resolver operador regional → marca → aerolínea matriz
        self._df['marketing_brand'] = self._df['AIRLINE'].map(
            OPERATOR_TO_BRAND
        ).fillna(self._df['AIRLINE'])
        
        self._df['marketing_airline'] = self._df['AIRLINE'].map(
            OPERATOR_TO_MAIN
        ).fillna(self._df['AIRLINE'])
        
        # 🆕 El solver ve la aerolínea comercial (matriz), no el operador
        self._df['airline_for_solver'] = self._df['marketing_airline']
        
        # Log de cuántos vuelos fueron reagrupados
        regrouped = (self._df['operating_airline'] != self._df['airline_for_solver']).sum()
        if regrouped > 0:
            logger.info(
                f"🔗 Operadores regionales reagrupados: {regrouped} vuelos "
                f"(ej. American Eagle → American Airlines)"
            )
        
        logger.info(f"✈️  Filtrado por aerolíneas: {len(self._df):,} vuelos")
        return self
    
    def add_features(self) -> 'DataPreprocessor':
        """
        Feature engineering:
            - size_required: inferido de distancia
            - arrival_time / departure_time: en formato HH:MM
            - connections: simulado basado en tamaño
        """
        # Tamaño por distancia (proxy razonable)
        def size_from_distance(d):
            if d > 1500: return 'large'
            elif d > 500: return 'medium'
            return 'small'
        
        self._df['size_required'] = self._df['DISTANCE'].apply(size_from_distance)
        
        # Formatear horarios
        def to_hhmm(t):
            try:
                t = int(t)
                if t == 2400: return "23:59"
                return f"{t//100:02d}:{t%100:02d}"
            except (ValueError, TypeError):
                return None
        
        self._df['departure_time'] = self._df['SCHEDULED_DEPARTURE'].apply(to_hhmm)
        
        # Calcular arrival_time (45 min antes de departure = tiempo de embarque)
        def calc_gate_arrival(dep_str):
            if dep_str is None: return None
            h, m = map(int, dep_str.split(':'))
            total = h * 60 + m - 45
            if total < 0: return None
            return f"{total//60:02d}:{total%60:02d}"
        
        self._df['arrival_time'] = self._df['departure_time'].apply(calc_gate_arrival)
        self._df = self._df.dropna(subset=['arrival_time', 'departure_time'])
        
        # Pasajeros y conexiones
        self._df['passengers'] = self._df['size_required'].map(self.PASSENGERS_BY_SIZE)
        self._df['connections'] = np.where(
            self._df['size_required'] == 'large',
            np.random.randint(30, 80, len(self._df)),
            np.random.randint(5, 25, len(self._df))
        )
        
        logger.info(f"✨ Features creadas: size_required, arrival_time, passengers, connections")
        return self
    
    def sample(self, target: int = 80, stratify_by: Optional[List[str]] = None) -> 'DataPreprocessor':
        """
        Muestreo estratificado para mantener proporciones reales.
        
        Args:
            target: Número de vuelos a mantener
            stratify_by: Columnas para estratificar (ej: ['AIRLINE', 'size_required'])
        """
        if len(self._df) <= target:
            logger.info(f"📊 Muestreo omitido: {len(self._df)} ≤ target {target}")
            return self
        
        if stratify_by is None:
            stratify_by = ['AIRLINE', 'size_required']
        
        # Muestreo estratificado simple
        sampled = []
        groups = self._df.groupby(stratify_by, group_keys=False)
        group_sizes = groups.size()
        proportions = group_sizes / group_sizes.sum()
        
        for name, proportion in proportions.items():
            group = groups.get_group(name)
            n = max(1, int(target * proportion))
            n = min(n, len(group))
            sampled.append(group.sample(n=n, random_state=self.seed))
        
        self._df = pd.concat(sampled).drop_duplicates(subset=['FLIGHT_NUMBER'])
        logger.info(f"🎯 Muestreo estratificado: {len(self._df)} vuelos seleccionados")
        return self
    
    def to_optimized_format(self) -> List[Dict]:
        """
        Convierte el DataFrame al formato exacto que espera el optimizador.
        
        Returns:
            Lista de diccionarios con claves:
                flight_id, airline, aircraft_type, size_required,
                arrival_time, departure_time, passengers, connections,
                operating_airline, marketing_brand, marketing_airline
        """
        result = []
        for _, row in self._df.iterrows():
            result.append({
                'flight_id': str(row['FLIGHT_NUMBER']),
                'airline': row['airline_for_solver'],        # Aerolínea matriz (para el solver)
                'aircraft_type': self.AIRCRAFT_BY_SIZE.get(row['size_required'], 'Boeing 737'),
                'size_required': row['size_required'],
                'arrival_time': row['arrival_time'],
                'departure_time': row['departure_time'],
                'passengers': int(row['passengers']),
                'connections': int(row['connections']),
                # Trazabilidad (para el dashboard)
                'operating_airline': row['operating_airline'],
                'marketing_brand': row['marketing_brand'],
                'marketing_airline': row['marketing_airline'],
            })
        
        logger.info(f"📦 Formato listo para optimizador: {len(result)} vuelos")
        return result
    
    def process(self, target: int = 80) -> List[Dict]:
        """Pipeline completo: clean → filter → features → sample → format."""
        return (
            self
            .clean()
            .filter_airlines()
            .add_features()
            .sample(target=target)
            .to_optimized_format()
        )