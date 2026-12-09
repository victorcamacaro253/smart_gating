"""
Motor de Embarque Biométrico (Boarding Gate).

Responsabilidad única: Orquestar el flujo completo de embarque
biométrico, desde la carga del manifiesto hasta la simulación
de escaneos con detección de anomalías.
"""

import csv

import numpy as np
import time
import uuid
import pandas as pd
import logging
import os
from typing import Dict, List, Optional

from .face_detector import FaceDetector
from .face_encoder import FaceEncoder
from .face_matcher import FaceMatcher, cosine_similarity

logger = logging.getLogger(__name__)

VALID_IMAGE_EXTENSIONS = ('.jpg', '.jpeg', '.png', '.webp', '.bmp', '.tiff', '.tif', '.jfif')


def list_image_files(directory: str) -> List[str]:
    """Lista todos los archivos de imagen válidos en un directorio."""
    if not os.path.exists(directory):
        return []
    return [f for f in os.listdir(directory) if f.lower().endswith(VALID_IMAGE_EXTENSIONS)]


class BiometricBoardingEngine:
    """
    Motor de simulación de embarque biométrico.
    
    Replica el flujo de un eGate real:
    1. Cargar manifiesto con fotos de registro
    2. Precargar embeddings de fotos live
    3. Simular flujo de pasajeros con verificación 1:1
    4. Detectar anomalías (Tailgating, Wrong-Way)
    5. Calcular métricas biométricas (FAR, FRR)
    """
    
    def __init__(self, threshold: float = 0.40):
        self.threshold = threshold
        
        # Componentes modulares
        self.detector = FaceDetector()
        self.encoder = FaceEncoder(self.detector)
        self.matcher = FaceMatcher(threshold)
        
        # Estado del sistema
        self.passenger_db: Dict[str, Dict] = {}
        self.live_embeddings: Dict[str, np.ndarray] = {}
        self.live_photos: List[str] = []
        self.use_real_faces = True
        self.last_mode_used = "unknown"
        
        logger.info(f"✅ BiometricBoardingEngine inicializado (threshold={threshold})")
    
    def load_manifest_with_photos(self, flight_id: str, photo_dir: str, mapping_file: Optional[str] = None) -> int:
        """
        Carga el manifiesto desde fotos de registro.
        
        Args:
            flight_id: ID del vuelo
            photo_dir: Directorio con fotos de registro
            
        Returns:
            Número de pasajeros cargados exitosamente
        """
        self.passenger_db = {}
        photo_files = list_image_files(photo_dir)
        logger.info(f"📂 Fotos de registro: {len(photo_files)}")
        
        if not photo_files:
            self.use_real_faces = False
            return 0

        # Cargar mapeo si existe
        mapping = {}
        if mapping_file and os.path.exists(mapping_file):
           with open(mapping_file, 'r', encoding='utf-8') as f:
             reader = csv.DictReader(f)
             for row in reader:
                mapping[row['registro'].strip()] = row['live'].strip()
           logger.info(f"📋 Mapeo 1:1 cargado: {len(mapping)} entradas")
        
        success_count = 0
        fail_count = 0
        
        for filename in photo_files:

            if mapping and filename not in mapping:
              continue
            passenger_id = os.path.splitext(filename)[0]
            photo_path = os.path.join(photo_dir, filename)
            
            try:
                reg_emb = self.encoder.encode(photo_path)
            
                # Buscar foto live correspondiente
                live_emb = None
                if mapping:
                  live_filename = mapping[filename]
                  live_path = os.path.join(os.path.dirname(photo_dir), 'live', live_filename)
                  if os.path.exists(live_path):
                    live_emb = self.encoder.encode(live_path)

                self.passenger_db[passenger_id] = {
                    "flight_id": flight_id,
                    "boarded": False,
                    "photo_path": photo_path,
                    "reg_embedding": reg_emb,
                    "live_embedding": live_emb,
                    "seat": f"{np.random.choice(['A','B','C','D','E','F'])}{np.random.randint(1, 35)}"
                }
                success_count += 1
            except Exception as e:
                logger.warning(f"⚠️ Falló extracción de {filename}: {e}")
                fail_count += 1
        
        logger.info(f"✅ Manifiesto: {success_count} válidos, {fail_count} fallidos")
        
        if success_count == 0:
            self.use_real_faces = False
        
        return success_count
    
    def preload_live_embeddings(self, live_photo_dir: str) -> int:
        """
        Precarga todos los embeddings de fotos live en caché.
        
        Args:
            live_photo_dir: Directorio con fotos live
            
        Returns:
            Número de fotos live cargadas
        """
        self.live_embeddings = {}
        self.live_photos = []
        
        if not live_photo_dir or not os.path.exists(live_photo_dir):
            return 0
        
        for filename in list_image_files(live_photo_dir):
            photo_path = os.path.join(live_photo_dir, filename)
            try:
                emb = self.encoder.encode(photo_path)
                self.live_embeddings[photo_path] = emb
                self.live_photos.append(photo_path)
            except Exception as e:
                logger.warning(f"⚠️ live/{filename}: {e}")
        
        logger.info(f"✅ Embeddings live precargados: {len(self.live_photos)}")
        return len(self.live_photos)
    
    def load_manifest_synthetic(self, flight_id: str, num_passengers: int = 50):
        """Fallback: genera manifiesto sintético si no hay fotos reales."""
        self.passenger_db = {}
        num_passengers = max(50, int(num_passengers))
        
        for _ in range(num_passengers):
            p_id = f"PAX-{uuid.uuid4().hex[:6].upper()}"
            seat = f"{np.random.choice(['A','B','C','D','E','F'])}{np.random.randint(1, 35)}"
            emb = np.random.randn(512).astype('float32')
            emb = emb / np.linalg.norm(emb)
            
            self.passenger_db[p_id] = {
                "seat": seat,
                "flight_id": flight_id,
                "boarded": False,
                "photo_path": None,
                "embedding": emb
            }
        
        logger.info(f"✅ Manifiesto sintético: {len(self.passenger_db)} pax")
    
    def run_simulation(self, flight_id: str, photo_dir: str = None,
                       live_photo_dir: str = None, total_scans: int = 50) -> pd.DataFrame:
        """
        Ejecuta la simulación completa de embarque.
        
        Args:
            flight_id: ID del vuelo
            photo_dir: Directorio con fotos de registro
            live_photo_dir: Directorio con fotos live
            total_scans: Número de escaneos a simular
            
        Returns:
            DataFrame con los eventos de la simulación
        """
        # Resetear métricas
        self.matcher.reset_metrics()
        
        # 1. Cargar manifiesto
        if photo_dir and os.path.exists(photo_dir):
            mapping_file = os.path.join(os.path.dirname(photo_dir), 'mapeo.csv')
            self.load_manifest_with_photos(flight_id, photo_dir, mapping_file)
        else:
            self.load_manifest_synthetic(flight_id, total_scans + 20)
        
        # 2. Precargar embeddings live
        live_loaded = 0
        if self.use_real_faces and live_photo_dir:
            live_loaded = self.preload_live_embeddings(live_photo_dir)
        
        # 3. Decidir modo
        can_use_real = (
            self.use_real_faces
            and len(self.passenger_db) > 0
            and live_loaded > 0
        )
        
        if can_use_real:
            self.last_mode_used = "insightface_real"
            logger.info(f"🧠 MODO: InsightFace real ({len(self.passenger_db)} pax, {live_loaded} live)")
            return self._run_simulation_real(total_scans)
        else:
            self.last_mode_used = "synthetic_fallback"
            logger.info(f"🎲 MODO: Sintético (fallback)")
            if len(self.passenger_db) == 0:
                self.load_manifest_synthetic(flight_id, total_scans + 20)
            return self._run_simulation_synthetic(flight_id, total_scans)
    
    def _run_simulation_real(self, total_scans: int) -> pd.DataFrame:
        """Simulación con fotos reales y verificación 1:1."""
        events = []
        pax_list = list(self.passenger_db.keys())
        
        if len(pax_list) == 0 or len(self.live_photos) == 0:
            self.load_manifest_synthetic("FALLBACK", total_scans + 20)
            return self._run_simulation_synthetic("FALLBACK", total_scans)
        
        for i in range(total_scans):
            time.sleep(0.02)
            anomaly_roll = np.random.random()
            start_time = time.perf_counter()
            
            if anomaly_roll < 0.05:
                # 🚨 INTRUSO: embedding aleatorio
                fake_emb = np.random.randn(512).astype('float32')
                fake_emb = fake_emb / np.linalg.norm(fake_emb)
                p_id = f"FAKE-{uuid.uuid4().hex[:4].upper()}"
                scan_type = "intruder"
                
                target_emb = self.passenger_db[pax_list[0]]["reg_embedding"]
                result = self.matcher.verify_1to1(fake_emb, target_emb)
                self.matcher.update_metrics(is_same_person=False, is_verified=result["verified"])
                
            elif anomaly_roll < 0.10 and i > 5:
                # ⚠️ WRONG-WAY: pasajero que ya embarcó
                p_id = pax_list[np.random.randint(0, min(5, len(pax_list)))]
                scan_type = "repeat"
                
                registered_emb = self.passenger_db[p_id]["reg_embedding"]
                live_emb = self.passenger_db[p_id].get("live_embedding")
    
                if live_emb is not None:
                # Usar foto live real
                   result = self.matcher.verify_1to1(registered_emb, live_emb)
                else:
                # Fallback: usar el mismo embedding (simula re-intento inmediato)
                   result = self.matcher.verify_1to1(registered_emb, registered_emb)
    
                self.matcher.update_metrics(is_same_person=True, is_verified=result["verified"])
                
            else:
                # ✅ EMBARQUE NORMAL
                p_id = pax_list[i % len(pax_list)]
                scan_type = "normal"
                
                registered_emb = self.passenger_db[p_id]["reg_embedding"]
                live_emb = self.passenger_db[p_id].get("live_embedding")

                if live_emb is not None:
                # Usar foto live real (mapeo 1:1)
                  result = self.matcher.verify_1to1(registered_emb, live_emb)
                else:
                # Fallback: simular foto en vivo con ruido
                  noise = np.random.normal(0, 0.15, 512).astype('float32')
                  live_emb = registered_emb + noise
                  live_emb = live_emb / np.linalg.norm(live_emb)
                  result = self.matcher.verify_1to1(registered_emb, live_emb)
                
                self.matcher.update_metrics(is_same_person=True, is_verified=result["verified"])
                
                if result["verified"]:
                    self.passenger_db[p_id]["boarded"] = True
            
            end_time = time.perf_counter()
            
            # Determinar estado
            if scan_type == "intruder":
                status, message = "🚨 ALERTA", "ID no registrado. Posible Tailgating."
            elif scan_type == "repeat" and self.passenger_db[p_id]["boarded"]:
                status, message = "⚠️ ALERTA", "Pasajero ya embarcado. Posible Wrong-Way."
            elif result["verified"]:
                status, message = "✅ ÉXITO", "Embarque validado (verificación 1:1)"
            else:
                status, message = "❌ FALLIDO", f"Baja confianza ({result['similarity']:.2f} < {self.threshold})."
            
            events.append({
                "Hora": time.strftime("%H:%M:%S"),
                "Estado": status,
                "Pasajero": p_id,
                "Asiento": self.passenger_db.get(p_id, {}).get("seat", "N/A"),
                "Confianza": f"{result['similarity'] * 100:.1f}%",
                "Tiempo": f"{(end_time - start_time) * 1000:.2f} ms",
                "Detalle": message
            })
        
        return pd.DataFrame(events)
    
    def _run_simulation_synthetic(self, flight_id: str, total_scans: int) -> pd.DataFrame:
        """Simulación sintética (fallback si no hay fotos reales)."""
        events = []
        pax_list = list(self.passenger_db.keys())
        
        if len(pax_list) == 0:
            self.load_manifest_synthetic(flight_id, total_scans + 20)
            pax_list = list(self.passenger_db.keys())
        
        num_pax = len(pax_list)
        
        for i in range(total_scans):
            time.sleep(0.02)
            anomaly_roll = np.random.random()
            start_time = time.perf_counter()
            
            if anomaly_roll < 0.05:
                query = np.random.randn(512).astype('float32')
                query = query / np.linalg.norm(query)
                scan_type, p_id = "intruder", f"FAKE-{uuid.uuid4().hex[:4].upper()}"
                similarity = np.random.uniform(0.1, 0.3)
            elif anomaly_roll < 0.10 and i > 5:
                idx = np.random.randint(0, min(5, num_pax))
                p_id = pax_list[idx]
                query = self.passenger_db[p_id]["embedding"].copy()
                scan_type = "repeat"
                similarity = float(np.dot(query, self.passenger_db[p_id]["embedding"]))
            else:
                idx = i % num_pax
                p_id = pax_list[idx]
                noise = np.random.normal(0, 0.05, 512).astype('float32')
                query = self.passenger_db[p_id]["embedding"] + noise
                query = query / np.linalg.norm(query)
                self.passenger_db[p_id]["boarded"] = True
                scan_type = "normal"
                similarity = float(np.dot(query, self.passenger_db[p_id]["embedding"]))
            
            end_time = time.perf_counter()
            
            if scan_type == "intruder":
                status, message = "🚨 ALERTA", "ID no registrado. Posible Tailgating."
            elif scan_type == "repeat" and self.passenger_db[p_id]["boarded"]:
                status, message = "⚠️ ALERTA", "Pasajero ya embarcado. Posible Wrong-Way."
            elif similarity >= 0.80:
                status, message = "✅ ÉXITO", "Embarque validado (simulación)"
            else:
                status, message = "❌ FALLIDO", "Baja confianza en coincidencia"
            
            events.append({
                "Hora": time.strftime("%H:%M:%S"),
                "Estado": status,
                "Pasajero": p_id,
                "Asiento": self.passenger_db.get(p_id, {}).get("seat", "N/A"),
                "Confianza": f"{similarity * 100:.1f}%",
                "Tiempo": f"{(end_time - start_time) * 1000:.2f} ms",
                "Detalle": message
            })
        
        return pd.DataFrame(events)
    
    def get_biometric_metrics(self) -> Dict:
        """Retorna métricas biométricas (FAR, FRR)."""
        return self.matcher.get_metrics_summary()
    
    def get_mode_info(self) -> Dict:
        from .face_detector import INSIGHTFACE_AVAILABLE
        """Retorna información del modo usado."""
        return {
            "mode": self.last_mode_used,
            "is_real_ml": self.last_mode_used == "insightface_real",
            "passengers_loaded": len(self.passenger_db),
            "live_photos_loaded": len(self.live_photos),
            "insightface_available": INSIGHTFACE_AVAILABLE,
            "threshold": self.threshold
        }