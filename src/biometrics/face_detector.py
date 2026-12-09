"""
Detector de rostros basado en InsightFace (ArcFace).

Responsabilidad única: Detectar y localizar rostros en imágenes.
No extrae embeddings, solo encuentra las caras.
"""

import cv2
import numpy as np
import logging
from typing import List, Optional

logger = logging.getLogger(__name__)

try:
    from insightface.app import FaceAnalysis
    INSIGHTFACE_AVAILABLE = True
except ImportError:
    INSIGHTFACE_AVAILABLE = False
    logger.warning("⚠️ InsightFace no instalado. pip install insightface onnxruntime")


class FaceDetector:
    """
    Detector de rostros usando InsightFace.
    
    En un eGate real, este módulo se conecta a la cámara y detecta
    rostros en tiempo real. Aquí simulamos ese comportamiento.
    """
    
    def __init__(self, model_name: str = "buffalo_l", det_size: tuple = (640, 640)):
        """
        Args:
            model_name: Modelo de InsightFace (buffalo_l = preciso, antelopev2 = rápido)
            det_size: Tamaño de detección (640x640 balance, 1024x1024 preciso)
        """
        if not INSIGHTFACE_AVAILABLE:
            raise ImportError("InsightFace no disponible. pip install insightface onnxruntime")
        
        logger.info(f"⏳ Inicializando FaceDetector ({model_name})...")
        self.app = FaceAnalysis(name=model_name, providers=['CPUExecutionProvider'])
        self.app.prepare(ctx_id=0, det_size=det_size)
        logger.info("✅ FaceDetector listo")
    
    def detect_faces(self, image_path: str) -> List[dict]:
        """
        Detecta todos los rostros en una imagen.
        
        Args:
            image_path: Ruta a la imagen (jpg, png, webp)
            
        Returns:
            Lista de dicts con: bbox, det_score, landmark, embedding
        """
        img = cv2.imread(image_path, cv2.IMREAD_COLOR)
        if img is None:
            raise ValueError(f"No se pudo leer la imagen: {image_path}")
        
        faces = self.app.get(img)
        
        if len(faces) == 0:
            return []
        
        # Retornar información de cada rostro detectado
        results = []
        for face in faces:
            results.append({
                "bbox": face.bbox.tolist(),
                "det_score": float(face.det_score),
                "landmark": face.landmark.tolist() if face.landmark is not None else None,
                "embedding": face.embedding  # 512D vector
            })
        
        return results
    
    def detect_best_face(self, image_path: str) -> Optional[dict]:
        """
        Detecta el rostro con mayor confianza en una imagen.
        
        Returns:
            Dict con la información del mejor rostro, o None si no hay rostros.
        """
        faces = self.detect_faces(image_path)
        if not faces:
            return None
        
        # Retornar el rostro con mayor det_score
        return max(faces, key=lambda f: f["det_score"])
    
    def detect_embedding(self, image_path: str) -> Optional[np.ndarray]:
        """
        Detecta el mejor rostro y retorna su embedding de 512D.
        
        Returns:
            Vector de 512D o None si no hay rostro.
        """
        face = self.detect_best_face(image_path)
        if face is None:
            return None
        return face["embedding"]