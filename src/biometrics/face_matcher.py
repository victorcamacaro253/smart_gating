"""
Matcher facial: verificación 1:1 y métricas biométricas.

Responsabilidad única: Comparar embeddings y calcular métricas
de rendimiento del sistema (FAR, FRR).
"""

import numpy as np
import logging
from typing import Dict, Tuple

logger = logging.getLogger(__name__)


def cosine_similarity(emb1: np.ndarray, emb2: np.ndarray) -> float:
    """
    Calcula la similitud coseno entre dos embeddings.
    Resultado acotado a [-1.0, 1.0].
    
    Args:
        emb1: Primer vector (512D)
        emb2: Segundo vector (512D)
        
    Returns:
        Similitud coseno entre -1.0 y 1.0
    """
    norm1 = np.linalg.norm(emb1)
    norm2 = np.linalg.norm(emb2)
    
    if norm1 == 0 or norm2 == 0:
        return 0.0
    
    return float(np.dot(emb1, emb2) / (norm1 * norm2))


class FaceMatcher:
    """
    Matcher facial para verificación 1:1.
    
    En un eGate real:
    1. Recibe embedding del pasajero (de su pase de abordar)
    2. Recibe embedding de la cámara en vivo
    3. Compara ambos y decide si es la misma persona
    """
    
    def __init__(self, threshold: float = 0.40):
        """
        Args:
            threshold: Umbral de decisión (0.40 estándar para ArcFace)
        """
        self.threshold = threshold
        self.metrics = {
            "total_comparisons": 0,
            "true_positives": 0,
            "true_negatives": 0,
            "false_positives": 0,
            "false_negatives": 0,
        }
        logger.info(f"✅ FaceMatcher inicializado (threshold={threshold})")
    
    def verify_1to1(self, emb_registered: np.ndarray, emb_live: np.ndarray) -> Dict:
        """
        Verificación 1:1 entre embedding registrado y en vivo.
        
        Args:
            emb_registered: Embedding de la foto de registro (pasaporte)
            emb_live: Embedding de la foto en vivo (cámara)
            
        Returns:
            Dict con: verified, similarity, message
        """
        similarity = cosine_similarity(emb_registered, emb_live)
        verified = similarity >= self.threshold
        
        self.metrics["total_comparisons"] += 1
        
        return {
            "verified": verified,
            "similarity": similarity,
            "message": f"Similitud: {similarity:.3f}"
        }
    
    def update_metrics(self, is_same_person: bool, is_verified: bool):
        """
        Actualiza las métricas FAR/FRR después de una verificación.
        
        Args:
            is_same_person: True si es la misma persona (ground truth)
            is_verified: True si el sistema dijo que era válido
        """
        if is_same_person and is_verified:
            self.metrics["true_positives"] += 1
        elif is_same_person and not is_verified:
            self.metrics["false_negatives"] += 1
        elif not is_same_person and is_verified:
            self.metrics["false_positives"] += 1
        else:
            self.metrics["true_negatives"] += 1
    
    def get_far(self) -> float:
        """
        False Acceptance Rate: Proporción de intrusos aceptados.
        Objetivo: < 0.1%
        """
        impostors = self.metrics["false_positives"] + self.metrics["true_negatives"]
        if impostors == 0:
            return 0.0
        return self.metrics["false_positives"] / impostors
    
    def get_frr(self) -> float:
        """
        False Rejection Rate: Proporción de usuarios válidos rechazados.
        Objetivo: < 5%
        """
        genuine = self.metrics["true_positives"] + self.metrics["false_negatives"]
        if genuine == 0:
            return 0.0
        return self.metrics["false_negatives"] / genuine
    
    def get_metrics_summary(self) -> Dict:
        """Retorna resumen completo de métricas biométricas."""
        return {
            "FAR": self.get_far(),
            "FRR": self.get_frr(),
            "total_comparisons": self.metrics["total_comparisons"],
            "true_positives": self.metrics["true_positives"],
            "true_negatives": self.metrics["true_negatives"],
            "false_positives": self.metrics["false_positives"],
            "false_negatives": self.metrics["false_negatives"],
        }
    
    def reset_metrics(self):
        """Reinicia las métricas."""
        self.metrics = {
            "total_comparisons": 0,
            "true_positives": 0,
            "true_negatives": 0,
            "false_positives": 0,
            "false_negatives": 0,
        }