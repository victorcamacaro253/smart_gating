"""
Módulo de Biometría para AeroFlow.

Arquitectura modular inspirada en sistemas eGate reales (DFW, Dubai, Singapur):
- face_detector: Detección de rostros con InsightFace/ArcFace
- face_encoder: Extracción de embeddings de 512D con caché
- face_matcher: Verificación 1:1 y métricas biométricas (FAR/FRR)
- boarding_gate: Motor de simulación de embarque
"""

from .face_detector import FaceDetector
from .face_encoder import FaceEncoder
from .face_matcher import FaceMatcher, cosine_similarity
from .boarding_gate import BiometricBoardingEngine

__all__ = [
    "FaceDetector",
    "FaceEncoder",
    "FaceMatcher",
    "cosine_similarity",
    "BiometricBoardingEngine",
]