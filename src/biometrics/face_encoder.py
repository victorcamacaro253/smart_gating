"""
Encoder facial: extrae embeddings de 512D con caché en memoria.

Responsabilidad única: Convertir imágenes en vectores numéricos
y mantenerlos en caché para evitar recálculos.
"""

import numpy as np
import logging
from typing import Dict, Optional

from .face_detector import FaceDetector

logger = logging.getLogger(__name__)


class FaceEncoder:
    """
    Encoder facial con caché de embeddings.
    
    En producción, este módulo se encargaría de:
    1. Recibir imágenes de la cámara
    2. Extraer embeddings de 512D
    3. Almacenarlos en caché para verificación rápida
    """
    
    def __init__(self, detector: Optional[FaceDetector] = None):
        """
        Args:
            detector: Instancia de FaceDetector. Si es None, crea una nueva.
        """
        self.detector = detector or FaceDetector()
        self._cache: Dict[str, np.ndarray] = {}
        logger.info("✅ FaceEncoder inicializado con caché vacío")
    
    def encode(self, image_path: str) -> np.ndarray:
        """
        Extrae el embedding de 512D de una imagen.
        Usa caché si ya fue procesada antes.
        
        Args:
            image_path: Ruta a la imagen
            
        Returns:
            Vector de 512D normalizado
            
        Raises:
            ValueError: Si no se detecta ningún rostro
        """
        # Verificar caché primero
        if image_path in self._cache:
            return self._cache[image_path]
        
        # Extraer embedding del detector
        embedding = self.detector.detect_embedding(image_path)
        
        if embedding is None:
            raise ValueError(f"No se detectó ningún rostro en: {image_path}")
        
        # Normalizar para similitud coseno
        embedding = embedding / np.linalg.norm(embedding)
        
        # Guardar en caché
        self._cache[image_path] = embedding
        
        return embedding
    
    def encode_batch(self, image_paths: list) -> Dict[str, np.ndarray]:
        """
        Extrae embeddings de múltiples imágenes.
        
        Args:
            image_paths: Lista de rutas a imágenes
            
        Returns:
            Dict {image_path: embedding}
        """
        results = {}
        for path in image_paths:
            try:
                results[path] = self.encode(path)
            except ValueError as e:
                logger.warning(f"⚠️ {e}")
        
        logger.info(f"✅ {len(results)}/{len(image_paths)} imágenes codificadas")
        return results
    
    def clear_cache(self):
        """Limpia el caché de embeddings."""
        self._cache.clear()
        logger.info("🗑️ Caché de embeddings limpiado")
    
    def get_cache_size(self) -> int:
        """Retorna el número de embeddings en caché."""
        return len(self._cache)