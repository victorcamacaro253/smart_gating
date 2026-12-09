"""
Cargador de datos de vuelos con validación de schema.

Responsabilidades:
    1. Cargar archivos CSV/Parquet de vuelos
    2. Validar que el schema cumpla con los requisitos del sistema
    3. Manejar errores de forma granular (archivo no existe, schema inválido, etc.)
    4. Proveer acceso por aeropuertos y fechas específicas

Patrón: Repository Pattern
"""

import os
import logging
import pandas as pd
from typing import List, Optional, Dict, Any

logger = logging.getLogger(__name__)


class FlightSchemaError(Exception):
    """Excepción lanzada cuando el schema del CSV no cumple requisitos."""
    pass


class FlightLoader:
    """
    Cargador profesional de datos de vuelos.
    
    Ejemplo:
        loader = FlightLoader("data/raw/flights.csv")
        flights = loader.load()
        dfw_flights = loader.filter_by_airport('DFW', year=2015, month=3, day=15)
    """
    
    # Columnas mínimas requeridas para que el sistema funcione
    REQUIRED_COLUMNS = [
        'AIRLINE', 'FLIGHT_NUMBER', 'ORIGIN_AIRPORT', 'DESTINATION_AIRPORT',
        'SCHEDULED_DEPARTURE', 'SCHEDULED_ARRIVAL', 'DISTANCE', 'CANCELLED'
    ]
    
    # Columnas opcionales que enriquecen el análisis
    OPTIONAL_COLUMNS = [
        'YEAR', 'MONTH', 'DAY', 'DAY_OF_WEEK', 'DEPARTURE_DELAY',
        'ARRIVAL_DELAY', 'TAXI_OUT', 'WHEELS_OFF', 'WHEELS_ON', 'TAXI_IN'
    ]
    
    def __init__(self, filepath: str, auto_validate: bool = True):
        """
        Args:
            filepath: Ruta al archivo CSV de vuelos
            auto_validate: Si True, valida schema al cargar
        """
        self.filepath = filepath
        self.auto_validate = auto_validate
        self._df: Optional[pd.DataFrame] = None
        self._loaded = False
    
    def load(self) -> pd.DataFrame:
        """
        Carga el archivo CSV en memoria.
        
        Returns:
            DataFrame con los vuelos
            
        Raises:
            FileNotFoundError: Si el archivo no existe
            FlightSchemaError: Si el schema es inválido
        """
        if self._loaded:
            return self._df
        
        if not os.path.exists(self.filepath):
            raise FileNotFoundError(
                f"❌ Archivo de vuelos no encontrado: {self.filepath}\n"
                f"   Descarga el dataset de Kaggle: https://www.kaggle.com/datasets/usdot/flight-delays"
            )
        
        logger.info(f"📂 Cargando archivo de vuelos: {self.filepath}")
        
        # Determinar qué columnas usar (solo las que existen)
        columns_to_use = self._detect_available_columns()
        
        try:
            self._df = pd.read_csv(
                self.filepath,
                usecols=columns_to_use,
                low_memory=False
            )
        except Exception as e:
            raise FlightSchemaError(f"❌ Error al leer CSV: {e}")
        
        logger.info(f"✅ Cargados {len(self._df):,} registros")
        
        if self.auto_validate:
            self._validate_schema()
        
        self._loaded = True
        return self._df
    
    def _detect_available_columns(self) -> List[str]:
        """Detecta qué columnas del CSV están disponibles (evita errores)."""
        # Leer solo la primera fila para obtener columnas
        try:
            header = pd.read_csv(self.filepath, nrows=0)
            available = set(header.columns)
            return [c for c in self.REQUIRED_COLUMNS + self.OPTIONAL_COLUMNS if c in available]
        except Exception:
            return self.REQUIRED_COLUMNS
    
    def _validate_schema(self):
        """
        Valida que el DataFrame cumpla con los requisitos mínimos.
        
        Raises:
            FlightSchemaError: Si faltan columnas obligatorias
        """
        missing_required = set(self.REQUIRED_COLUMNS) - set(self._df.columns)
        
        if missing_required:
            raise FlightSchemaError(
                f"❌ Schema inválido. Columnas faltantes: {missing_required}\n"
                f"   Columnas disponibles: {list(self._df.columns)}"
            )
        
        # Validar tipos de datos básicos
        if self._df['SCHEDULED_DEPARTURE'].isna().all():
            raise FlightSchemaError("❌ Columna SCHEDULED_DEPARTURE está completamente vacía")
        
        logger.info("✅ Schema validado correctamente")
    
    def filter_by_airport(
        self,
        airport_code: str,
        year: Optional[int] = None,
        month: Optional[int] = None,
        day: Optional[int] = None,
        exclude_cancelled: bool = True
    ) -> pd.DataFrame:
        """
        Filtra vuelos por aeropuerto (origen o destino) y fecha.
        
        Args:
            airport_code: Código IATA (ej: 'DFW')
            year, month, day: Filtros de fecha opcionales
            exclude_cancelled: Si True, excluye vuelos cancelados
            
        Returns:
            DataFrame filtrado
        """
        df = self.load().copy()
        
        # Filtrar por aeropuerto (origen o destino)
        mask = (df['ORIGIN_AIRPORT'] == airport_code) | (df['DESTINATION_AIRPORT'] == airport_code)
        df = df[mask]
        
        # Filtros de fecha (solo si las columnas existen)
        if year is not None and 'YEAR' in df.columns:
            df = df[df['YEAR'] == year]
        if month is not None and 'MONTH' in df.columns:
            df = df[df['MONTH'] == month]
        if day is not None and 'DAY' in df.columns:
            df = df[df['DAY'] == day]
        
        # Excluir cancelados
        if exclude_cancelled and 'CANCELLED' in df.columns:
            df = df[df['CANCELLED'] == 0]
        
        logger.info(
            f"🔍 Filtrado: {airport_code} "
            f"({year or '*'}-{month or '*'}-{day or '*'}) → {len(df):,} vuelos"
        )
        
        return df
    
    def get_summary(self) -> Dict[str, Any]:
        """Retorna un resumen de los datos cargados."""
        df = self.load()
        return {
            'total_flights': len(df),
            'columns': list(df.columns),
            'airlines': df['AIRLINE'].nunique() if 'AIRLINE' in df.columns else 0,
            'airports': (
                pd.concat([df['ORIGIN_AIRPORT'], df['DESTINATION_AIRPORT']]).nunique()
                if 'ORIGIN_AIRPORT' in df.columns else 0
            ),
            'nulls': int(df.isna().sum().sum()),
        }