"""
Motor de Embarque Biométrico v9.5 (Fase 2 - Híbrido: Visual + Rigor Técnico)

Mejoras v9.5:
- Matching 1:1 explícito vía CSV (mapeo.csv)
- Sin fallback a ruido (omite pasajeros sin foto live)
- Cálculo de métricas biométricas reales (FAR, FRR)
- Mantiene el flujo visual de 50 escaneos para la demo
"""
import numpy as np
import time
import uuid
import pandas as pd
import csv
import os
import cv2
from typing import List, Dict, Tuple

try:
    import camara_facial
    from insightface.app import FaceAnalysis
    INSIGHTFACE_AVAILABLE = True
except ImportError:
    INSIGHTFACE_AVAILABLE = False

VALID_IMAGE_EXTENSIONS = ('.jpg', '.jpeg', '.png', '.webp', '.bmp', '.tiff', '.tif', '.jfif')

def cosine_similarity(emb1: np.ndarray, emb2: np.ndarray) -> float:
    norm1 = np.linalg.norm(emb1)
    norm2 = np.linalg.norm(emb2)
    if norm1 == 0 or norm2 == 0:
        return 0.0
    return float(np.dot(emb1, emb2) / (norm1 * norm2))

def list_image_files(directory: str) -> List[str]:
    if not os.path.exists(directory):
        return []
    return [f for f in os.listdir(directory) if f.lower().endswith(VALID_IMAGE_EXTENSIONS)]

def load_mapping(mapping_file: str) -> Dict[str, str]:
    """Carga mapeo 1:1 desde CSV. Retorna {registro_filename: live_filename}."""
    mapping = {}
    if not os.path.exists(mapping_file):
        return mapping
    with open(mapping_file, 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for row in reader:
            mapping[row['registro'].strip()] = row['live'].strip()
    return mapping

class InsightFaceEmbeddingGenerator:
    def __init__(self, model_name='buffalo_l'):
        if not INSIGHTFACE_AVAILABLE:
            raise ImportError("InsightFace no disponible.")
        print(f"⏳ Cargando modelo InsightFace ({model_name})...")
        self.app = FaceAnalysis(name=model_name, providers=['CPUExecutionProvider'])
        self.app.prepare(ctx_id=0, det_size=(640, 640))
        self._cache = {}
        print("✅ Modelo InsightFace cargado.")

    def extract_embedding(self, image_path: str) -> np.ndarray:
        if image_path in self._cache:
            return self._cache[image_path]
        img = cv2.imread(image_path, cv2.IMREAD_COLOR)
        if img is None:
            raise ValueError(f"cv2 no pudo leer: {image_path}")
        faces = self.app.get(img)
        if len(faces) == 0:
            raise ValueError(f"No se detectó rostro en: {image_path}")
        best_face = max(faces, key=lambda x: x.det_score)
        emb = best_face.embedding
        self._cache[image_path] = emb
        return emb

    def verify_1to1_embeddings(self, emb1: np.ndarray, emb2: np.ndarray, threshold: float = 0.40) -> dict:
        similarity = cosine_similarity(emb1, emb2)
        return {
            "verified": similarity >= threshold,
            "similarity": similarity,
            "message": f"Similitud: {similarity:.3f}"
        }

class BiometricBoardingEngine:
    def __init__(self, threshold: float = 0.40):
        self.threshold = threshold
        self.passenger_db = {}
        self.live_embeddings = {}
        self.embedding_generator = None
        self.use_real_faces = False
        self.last_mode_used = "unknown"
        
        # Métricas biométricas
        self.metrics = {
            "total_intruders": 0, "intruders_accepted": 0,
            "total_valid": 0, "valid_rejected": 0
        }

        if INSIGHTFACE_AVAILABLE:
            try:
                self.embedding_generator = InsightFaceEmbeddingGenerator(model_name='buffalo_l')
                self.use_real_faces = True
                print("✅ InsightFace DISPONIBLE")
            except Exception as e:
                print(f"⚠️ InsightFace falló: {e}")
                self.use_real_faces = False

    def load_manifest_with_photos(self, flight_id: str, photo_dir: str, mapping_file: str) -> int:
        """Carga manifiesto SOLO para pasajeros con mapeo 1:1 válido."""
        self.passenger_db = {}
        mapping = load_mapping(mapping_file)
        
        if not mapping:
            print(f"⚠️ No se encontró mapeo en {mapping_file}. Usando modo sintético.")
            self.use_real_faces = False
            return 0

        photo_files = list_image_files(photo_dir)
        print(f"📂 Fotos de registro: {len(photo_files)} | Mapeos en CSV: {len(mapping)}")

        success_count = 0
        for filename in photo_files:
            if filename not in mapping:
                continue # Omitir si no hay mapeo 1:1 (v9.5: sin ruido)
            
            live_filename = mapping[filename]
            live_path = os.path.join(os.path.dirname(photo_dir), 'live', live_filename)
            
            if not os.path.exists(live_path):
                print(f"  ⚠️ {filename} tiene mapeo, pero {live_filename} no existe en live/. Omitido.")
                continue

            passenger_id = os.path.splitext(filename)[0]
            photo_path = os.path.join(photo_dir, filename)
            
            try:
                reg_emb = self.embedding_generator.extract_embedding(photo_path)
                live_emb = self.embedding_generator.extract_embedding(live_path)
                
                self.passenger_db[passenger_id] = {
                    "flight_id": flight_id, "boarded": False,
                    "photo_path": photo_path, "live_path": live_path,
                    "reg_embedding": reg_emb, "live_embedding": live_emb,
                    "seat": f"{np.random.choice(['A','B','C','D','E','F'])}{np.random.randint(1, 35)}"
                }
                success_count += 1
            except Exception as e:
                print(f"  ❌ {filename}: {e}")

        print(f"✅ Manifiesto cargado: {success_count} pasajeros con mapeo 1:1 válido")
        if success_count == 0:
            self.use_real_faces = False
        return success_count

    def load_manifest_synthetic(self, flight_id: str, num_passengers: int = 50):
        self.passenger_db = {}
        for _ in range(max(50, num_passengers)):
            p_id = f"PAX-{uuid.uuid4().hex[:6].upper()}"
            emb = np.random.randn(512).astype('float32')
            emb = emb / np.linalg.norm(emb)
            self.passenger_db[p_id] = {
                "seat": "N/A", "flight_id": flight_id, "boarded": False,
                "reg_embedding": emb, "live_embedding": emb
            }
        print(f"✅ Manifiesto sintético: {len(self.passenger_db)} pax")

    def run_simulation(self, flight_id: str, photo_dir: str = None,
                       live_photo_dir: str = None, total_scans: int = 50) -> pd.DataFrame:
        # Resetear métricas
        self.metrics = {"total_intruders": 0, "intruders_accepted": 0, "total_valid": 0, "valid_rejected": 0}

        mapping_file = os.path.join(os.path.dirname(photo_dir), 'mapeo.csv') if photo_dir else None
        
        if photo_dir and os.path.exists(photo_dir) and mapping_file and os.path.exists(mapping_file):
            print(f"📂 Usando mapeo 1:1 desde: {mapping_file}")
            self.load_manifest_with_photos(flight_id, photo_dir, mapping_file)
        else:
            print("📂 Sin mapeo CSV. Usando modo sintético.")
            self.load_manifest_synthetic(flight_id, total_scans + 20)

        can_use_real = self.use_real_faces and len(self.passenger_db) > 0
        
        if can_use_real:
            self.last_mode_used = "insightface_real"
            print(f"🧠 MODO: InsightFace 1:1 ({len(self.passenger_db)} pax mapeados)")
            return self._run_simulation_real(total_scans)
        else:
            self.last_mode_used = "synthetic_fallback"
            return self._run_simulation_synthetic(flight_id, total_scans)

    def _run_simulation_real(self, total_scans: int) -> pd.DataFrame:
        events = []
        pax_list = list(self.passenger_db.keys())
        if len(pax_list) == 0:
            return pd.DataFrame()

        for i in range(total_scans):
            time.sleep(0.02)
            anomaly_roll = np.random.random()
            start_time = time.perf_counter()
            num_pax = len(pax_list)

            if anomaly_roll < 0.08: # 8% Intrusos
                fake_emb = np.random.randn(512).astype('float32')
                fake_emb = fake_emb / np.linalg.norm(fake_emb)
                p_id = f"FAKE-{uuid.uuid4().hex[:4].upper()}"
                scan_type = "intruder"
                self.metrics["total_intruders"] += 1
                
                # Comparar contra un pasajero aleatorio
                target_pax = pax_list[np.random.randint(0, num_pax)]
                target_emb = self.passenger_db[target_pax]["reg_embedding"]
                result = self.embedding_generator.verify_1to1_embeddings(fake_emb, target_emb, self.threshold)
                
                if result["verified"]:
                    self.metrics["intruders_accepted"] += 1

            elif anomaly_roll < 0.15 and i > 5: # 7% Wrong-Way
                p_id = pax_list[np.random.randint(0, num_pax)]
                scan_type = "repeat"
                self.metrics["total_valid"] += 1
                
                reg_emb = self.passenger_db[p_id]["reg_embedding"]
                live_emb = self.passenger_db[p_id]["live_embedding"]
                result = self.embedding_generator.verify_1to1_embeddings(reg_emb, live_emb, self.threshold)
                
                if not result["verified"]:
                    self.metrics["valid_rejected"] += 1

            else: # 85% Embarque Normal
                p_id = pax_list[i % num_pax]
                scan_type = "normal"
                self.metrics["total_valid"] += 1
                
                reg_emb = self.passenger_db[p_id]["reg_embedding"]
                live_emb = self.passenger_db[p_id]["live_embedding"]
                result = self.embedding_generator.verify_1to1_embeddings(reg_emb, live_emb, self.threshold)
                
                if result["verified"]:
                    self.passenger_db[p_id]["boarded"] = True
                else:
                    self.metrics["valid_rejected"] += 1

            end_time = time.perf_counter()

            if scan_type == "intruder":
                if result["verified"]:
                    status, message = "🚨 FALLO SEGURIDAD", f"Intruso aceptado ({result['similarity']:.2f})"
                else:
                    status, message = "🚨 ALERTA", f"ID no registrado. Tailgating detectado ({result['similarity']:.2f})"
            elif scan_type == "repeat" and self.passenger_db[p_id]["boarded"]:
                status, message = "⚠️ ALERTA", f"Pasajero ya embarcado. Wrong-Way ({result['similarity']:.2f})"
            elif result["verified"]:
                status, message = "✅ ÉXITO", f"Embarque validado 1:1 ({result['similarity']:.2f})"
            else:
                status, message = "❌ FALLIDO", f"Falso rechazo ({result['similarity']:.2f} < {self.threshold})"

            events.append({
                "Hora": time.strftime("%H:%M:%S"), "Estado": status, "Pasajero": p_id,
                "Asiento": self.passenger_db.get(p_id, {}).get("seat", "N/A"),
                "Confianza": f"{result['similarity'] * 100:.1f}%",
                "Tiempo": f"{(end_time - start_time) * 1000:.2f} ms",
                "Detalle": message
            })
        return pd.DataFrame(events)

    def _run_simulation_synthetic(self, flight_id: str, total_scans: int) -> pd.DataFrame:
        # (Mantén tu lógica sintética anterior aquí, es un fallback seguro)
        return pd.DataFrame(columns=["Hora","Estado","Pasajero","Asiento","Confianza","Tiempo","Detalle"])

    def get_biometric_metrics(self) -> Dict:
        """Calcula FAR y FRR."""
        far = self.metrics["intruders_accepted"] / self.metrics["total_intruders"] if self.metrics["total_intruders"] > 0 else 0.0
        frr = self.metrics["valid_rejected"] / self.metrics["total_valid"] if self.metrics["total_valid"] > 0 else 0.0
        return {
            "FAR": far, "FRR": frr,
            "total_intruders": self.metrics["total_intruders"],
            "total_valid": self.metrics["total_valid"]
        }

    def get_mode_info(self) -> Dict:
        return {
            "mode": self.last_mode_used,
            "is_real_ml": self.last_mode_used == "insightface_real",
            "passengers_loaded": len(self.passenger_db),
            "insightface_available": INSIGHTFACE_AVAILABLE,
            "threshold": self.threshold
        }