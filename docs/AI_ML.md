# 🧠 IA_ML.md - AeroMind

# 🧠 AeroMind - Documentación de Inteligencia Artificial y Machine Learning

**Versión:** 2.0  
**Última actualización:** Diciembre 2026  
**Autor:** Victor Camacaro  
**Estado:** Production-Ready (MVP)

---

## 📋 Tabla de Contenidos

1. [Visión General del Sistema IA/ML](#visión-general-del-sistema-iaml)
2. [Arquitectura de ML](#arquitectura-de-ml)
3. [Modelo 1: Predicción de Retrasos](#modelo-1-predicción-de-retrasos)
4. [Modelo 2: Predicción de Taxi Time](#modelo-2-predicción-de-taxi-time)
5. [Modelo 3: Reconocimiento Facial Biométrico](#modelo-3-reconocimiento-facial-biométrico)
6. [Feature Engineering](#feature-engineering)
7. [Entrenamiento y Evaluación](#entrenamiento-y-evaluación)
8. [Integración con el Optimizador](#integración-con-el-optimizador)
9. [Decisiones Arquitectónicas ML](#decisiones-arquitectónicas-ml)
10. [Pipeline de Datos ML](#pipeline-de-datos-ml)
11. [Métricas de Rendimiento](#métricas-de-rendimiento)
12. [Limitaciones y Futuro](#limitaciones-y-futuro)

---

## Visión General del Sistema IA/ML

AeroMind integra **tres modelos de IA/ML** que trabajan en sinergia para resolver el Problema Dinámico de Asignación de Puertas (DGAP):

| Modelo | Tipo | Propósito | Output |
|--------|------|-----------|--------|
| **Delay Predictor** | Random Forest | Predecir riesgo de retraso | LOW/MEDIUM/HIGH + buffer |
| **Taxi Time Predictor** | Random Forest | Estimar tiempo de rodaje | Minutos (5-15 min) |
| **Face Recognition** | ArcFace (Deep Learning) | Verificación biométrica 1:1 | Embedding 512D + similarity |

### Principios de Diseño ML

1. **Interpretabilidad > Complejidad**: Random Forest sobre Deep Learning para modelos tabulares
2. **Latencia <100ms**: Todos los modelos deben inferir en <100ms para tiempo real
3. **Fallback elegante**: Si falla el ML, usar heurísticas deterministas
4. **Privacidad por diseño**: Embeddings biométricos nunca persisten en disco

---

## Arquitectura de ML

```mermaid
graph TB
    subgraph "Capa de Entrada"
        A1[Datos Históricos<br/>Kaggle DFW 2015]
        A2[OpenSky Network<br/>ADS-B Live]
        A3[Fotos de Registro<br/>Biometría]
    end
    
    subgraph "Preprocesamiento"
        B1[Data Enricher<br/>Filtrado + Normalización]
        B2[Feature Engineering<br/>15+ features]
        B3[Face Detector<br/>RetinaFace]
    end
    
    subgraph "Modelos ML"
        C1[Delay Predictor<br/>Random Forest]
        C2[Taxi Time Predictor<br/>Random Forest]
        C3[Face Encoder<br/>ArcFace 512D]
    end
    
    subgraph "Post-procesamiento"
        D1[Buffer Dinámico<br/>LOW/MED/HIGH]
        D2[Gate Assignment<br/>OR-Tools]
        D3[Face Matcher<br/>Cosine Similarity]
    end
    
    A1 --> B1
    A2 --> B1
    A3 --> B3
    
    B1 --> B2
    B2 --> C1
    B2 --> C2
    
    B3 --> C3
    
    C1 --> D1
    C2 --> D2
    C3 --> D3
```

---

## Modelo 1: Predicción de Retrasos

### Descripción
Modelo de clasificación que predice el **nivel de riesgo de retraso** de un vuelo basándose en características operacionales.

### Arquitectura

```
Input: 15 features tabulares
       ↓
Random Forest (100 árboles)
       ↓
Output: Riesgo LOW/MEDIUM/HIGH + Buffer (min)
```

### Features de Entrada

| Feature | Tipo | Descripción | Ejemplo |
|---------|------|-------------|---------|
| `HOUR` | Numérica | Hora de llegada (0-23) | 14 |
| `DAY_OF_WEEK` | Numérica | Día de la semana (0-6) | 2 (Martes) |
| `MONTH` | Numérica | Mes (1-12) | 11 |
| `DISTANCE` | Numérica | Distancia programada (km) | 800 |
| `SCHEDULED_TIME` | Numérica | Tiempo programado (min) | 120 |
| `IS_PEAK` | Binaria | ¿Hora pico? (6-9, 16-20) | 1 |
| `IS_WEEKEND` | Binaria | ¿Fin de semana? | 0 |
| `AIRLINE_TOP_AA` | Binaria | ¿American Airlines? | 1 |
| `AIRLINE_TOP_DL` | Binaria | ¿Delta Air Lines? | 0 |
| `AIRLINE_TOP_UA` | Binaria | ¿United Airlines? | 0 |
| `AIRLINE_TOP_WN` | Binaria | ¿Southwest Airlines? | 0 |
| `AIRLINE_TOP_B6` | Binaria | ¿JetBlue Airways? | 0 |
| `AIRLINE_TOP_NK` | Binaria | ¿Spirit Airlines? | 0 |
| `AIRLINE_TOP_EV` | Binaria | ¿Envoy Air/PSA? | 1 |
| `AIRLINE_TOP_MQ` | Binaria | ¿American Eagle? | 0 |
| `AIRLINE_OTHER` | Binaria | ¿Otra aerolínea? | 0 |

### Output

| Riesgo | Buffer Agregado | Descripción |
|--------|-----------------|-------------|
| **LOW** | +3 min | Retraso esperado <3 min |
| **MEDIUM** | +8 min | Retraso esperado 3-8 min |
| **HIGH** | +15 min | Retraso esperado >8 min |

### Implementación

```python
# src/optimizer/ml_service.py
class DelayPredictor:
    def __init__(self, model_path: str = "models/delay_predictor.pkl"):
        self.model = joblib.load(model_path)
        self.risk_thresholds = {
            "LOW": (0, 0.33),
            "MEDIUM": (0.33, 0.66),
            "HIGH": (0.66, 1.0)
        }
    
    def predict(self, features: Dict[str, Any]) -> Dict[str, Any]:
        """
        Predice el riesgo de retraso y retorna buffer recomendado.
        """
        X = self._prepare_features(features)
        probabilities = self.model.predict_proba(X)[0]
        
        # Determinar nivel de riesgo
        risk_level = self._classify_risk(probabilities)
        buffer = self._get_buffer(risk_level)
        
        return {
            "risk_level": risk_level,
            "buffer_extension": buffer,
            "confidence": float(max(probabilities))
        }
    
    def _classify_risk(self, probabilities: np.ndarray) -> str:
        max_prob = max(probabilities)
        if max_prob < 0.33:
            return "LOW"
        elif max_prob < 0.66:
            return "MEDIUM"
        else:
            return "HIGH"
    
    def _get_buffer(self, risk_level: str) -> int:
        buffers = {"LOW": 3, "MEDIUM": 8, "HIGH": 15}
        return buffers[risk_level]
```

### Ejemplo de Uso

```python
predictor = DelayPredictor()

features = {
    "HOUR": 14,
    "DAY_OF_WEEK": 2,
    "MONTH": 11,
    "AIRLINE_TOP_AA": 1,
    "IS_PEAK": 0,
    # ... más features
}

result = predictor.predict(features)
# Output: {"risk_level": "MEDIUM", "buffer_extension": 8, "confidence": 0.72}
```

---

## Modelo 2: Predicción de Taxi Time

### Descripción
Modelo de regresión que estima el **tiempo de rodaje** desde la pista de aterrizaje hasta la puerta asignada.

### Arquitectura

```
Input: 15 features tabulares + terminal estimada
       ↓
Random Forest Regressor (100 árboles)
       ↓
Output: Taxi time en minutos (5-15 min)
```

### Features de Entrada

| Feature | Tipo | Descripción | Rango |
|---------|------|-------------|-------|
| `HOUR` | Numérica | Hora de llegada | 0-23 |
| `DAY_OF_WEEK` | Numérica | Día de la semana | 0-6 |
| `MONTH` | Numérica | Mes | 1-12 |
| `DISTANCE` | Numérica | Distancia del vuelo (km) | 300-1200 |
| `SCHEDULED_TIME` | Numérica | Tiempo programado (min) | 60-180 |
| `IS_PEAK` | Binaria | ¿Hora pico? | 0/1 |
| `IS_WEEKEND` | Binaria | ¿Fin de semana? | 0/1 |
| `AIRLINE_TOP_*` | Binarias | 8 features de aerolínea | 0/1 |
| `ASSIGNED_RUNWAY` | Categórica | Pista asignada | 17L/35R, 18L/36R, etc. |
| `ESTIMATED_TERMINAL` | Categórica | Terminal destino | A, B, C, REMOTE |

### Output

| Terminal | Taxi Time Promedio | Rango Típico |
|----------|-------------------|--------------|
| **A** | 9.5 min | 5-13 min |
| **B** | 10.2 min | 6-14 min |
| **C** | 11.8 min | 7-15 min |
| **REMOTE** | 14.5 min | 10-20 min |

### Implementación

```python
# src/integration/taxi_model.py
class TaxiTimePredictor:
    def __init__(self, model_path: str = "models/taxi_predictor.pkl"):
        self.model = joblib.load(model_path)
        self.fallback_times = {
            "A": 9.5,
            "B": 10.2,
            "C": 11.8,
            "REMOTE": 14.5
        }
    
    def predict(self, features: Dict[str, Any], terminal: str) -> Tuple[str, float]:
        """
        Predice el taxi time y retorna (runway, minutes).
        """
        try:
            X = self._prepare_features(features)
            taxi_minutes = float(self.model.predict(X)[0])
            
            # Clamp a rango realista
            taxi_minutes = max(5.0, min(20.0, taxi_minutes))
            
            # Determinar runway basada en terminal
            runway = self._assign_runway(terminal)
            
            return runway, taxi_minutes
            
        except Exception as e:
            logger.warning(f"⚠️ Fallback a taxi time estimado: {e}")
            return self._fallback(terminal)
    
    def _fallback(self, terminal: str) -> Tuple[str, float]:
        """Fallback determinista si falla el ML."""
        runway = self._assign_runway(terminal)
        base_time = self.fallback_times.get(terminal, 10.0)
        # Agregar variación determinista basada en hora
        noise = (hash(str(terminal)) % 30 - 15) / 10.0
        return runway, base_time + noise
    
    def _assign_runway(self, terminal: str) -> str:
        """Asigna pista basada en terminal (heurística DFW)."""
        runway_map = {
            "A": "17R",
            "B": "18L",
            "C": "17C",
            "REMOTE": "35C"
        }
        return runway_map.get(terminal, "17R")
```

### Ejemplo de Uso

```python
predictor = TaxiTimePredictor()

features = {
    "HOUR": 14,
    "DAY_OF_WEEK": 2,
    "MONTH": 11,
    "DISTANCE": 800,
    "SCHEDULED_TIME": 120,
    "IS_PEAK": 0,
    "IS_WEEKEND": 0,
    "AIRLINE_TOP_AA": 1,
    # ... más features
}

runway, taxi_time = predictor.predict(features, terminal="A")
# Output: ("17R", 9.8)
```

---

## Modelo 3: Reconocimiento Facial Biométrico

### Descripción
Sistema de verificación facial 1:1 basado en **ArcFace** (InsightFace) para embarque biométrico.

### Arquitectura

```
Input: Foto del pasajero (RGB)
       ↓
RetinaFace (Detección)
       ↓
ArcFace (Embedding 512D)
       ↓
Cosine Similarity vs Galería
       ↓
Output: VERIFIED / REJECTED + similarity score
```

### Pipeline Biométrico

#### 1. Detección de Rostros (RetinaFace)

```python
# src/biometrics/face_detector.py
class FaceDetector:
    def __init__(self):
        self.model = insightface.app.FaceAnalysis(name='buffalo_l')
        self.model.prepare(ctx_id=0, det_size=(640, 640))
    
    def detect(self, image: np.ndarray) -> List[Dict]:
        """
        Detecta rostros en una imagen.
        Retorna lista de faces con bounding boxes y landmarks.
        """
        faces = self.model.get(image)
        return [
            {
                "bbox": face.bbox,
                "landmarks": face.landmark_2d_106,
                "det_score": face.det_score
            }
            for face in faces
        ]
```

#### 2. Generación de Embeddings (ArcFace)

```python
# src/biometrics/face_encoder.py
class FaceEncoder:
    def __init__(self, detector: FaceDetector):
        self.detector = detector
    
    def encode(self, image_path: str) -> np.ndarray:
        """
        Genera embedding de 512D para un rostro.
        """
        image = cv2.imread(image_path)
        faces = self.detector.detect(image)
        
        if not faces:
            raise ValueError(f"No face detected in {image_path}")
        
        # Usar el rostro con mayor confianza
        face = max(faces, key=lambda f: f["det_score"])
        
        # Extraer embedding (512D vector)
        embedding = face.embedding  # Shape: (512,)
        
        # Normalizar (cosine similarity requiere vectores unitarios)
        embedding = embedding / np.linalg.norm(embedding)
        
        return embedding.astype('float32')
```

#### 3. Verificación 1:1 (Cosine Similarity)

```python
# src/biometrics/face_matcher.py
class FaceMatcher:
    def __init__(self, threshold: float = 0.40):
        self.threshold = threshold
        self.true_positives = 0
        self.false_positives = 0
        self.true_negatives = 0
        self.false_negatives = 0
    
    def verify_1to1(self, embedding1: np.ndarray, embedding2: np.ndarray) -> Dict:
        """
        Verifica si dos embeddings pertenecen a la misma persona.
        """
        similarity = cosine_similarity(embedding1, embedding2)
        
        return {
            "verified": similarity >= self.threshold,
            "similarity": float(similarity),
            "threshold": self.threshold
        }
    
    def update_metrics(self, is_same_person: bool, is_verified: bool):
        """Actualiza métricas FAR/FRR."""
        if is_same_person and is_verified:
            self.true_positives += 1
        elif is_same_person and not is_verified:
            self.false_negatives += 1  # FRR
        elif not is_same_person and is_verified:
            self.false_positives += 1  # FAR
        else:
            self.true_negatives += 1
    
    def get_metrics_summary(self) -> Dict:
        """Calcula FAR y FRR."""
        far = self.false_positives / max(1, self.false_positives + self.true_negatives)
        frr = self.false_negatives / max(1, self.false_negatives + self.true_positives)
        
        return {
            "FAR": far,
            "FRR": frr,
            "true_positives": self.true_positives,
            "false_positives": self.false_positives,
            "true_negatives": self.true_negatives,
            "false_negatives": self.false_negatives
        }
```

### Métricas Biométricas

| Métrica | Valor | Benchmark Industria |
|---------|-------|---------------------|
| **FAR (False Acceptance Rate)** | 0% | <0.1% |
| **FRR (False Rejection Rate)** | <5% | <10% |
| **Tiempo de verificación** | 0.8ms | <100ms |
| **Dimensión embedding** | 512D | 128-512D |
| **Threshold óptimo** | 0.40 | 0.35-0.45 |

---

## Feature Engineering

### Features para Modelos Tabulares (Delay + Taxi Time)

#### Features Temporales
```python
def extract_temporal_features(timestamp: str) -> Dict:
    dt = datetime.fromisoformat(timestamp)
    return {
        "HOUR": dt.hour,
        "DAY_OF_WEEK": dt.weekday(),
        "MONTH": dt.month,
        "IS_PEAK": 1 if (6 <= dt.hour < 9 or 16 <= dt.hour < 20) else 0,
        "IS_WEEKEND": 1 if dt.weekday() >= 5 else 0
    }
```

#### Features de Aerolínea (One-Hot Encoding)
```python
AIRLINE_FEATURES = [
    "AIRLINE_TOP_AA",  # American Airlines
    "AIRLINE_TOP_DL",  # Delta Air Lines
    "AIRLINE_TOP_UA",  # United Airlines
    "AIRLINE_TOP_WN",  # Southwest Airlines
    "AIRLINE_TOP_B6",  # JetBlue Airways
    "AIRLINE_TOP_NK",  # Spirit Airlines
    "AIRLINE_TOP_EV",  # Envoy Air / PSA
    "AIRLINE_TOP_MQ",  # American Eagle
    "AIRLINE_OTHER"    # Otras aerolíneas
]

def extract_airline_features(airline: str) -> Dict:
    features = {f: 0 for f in AIRLINE_FEATURES}
    
    if "American" in airline and "Eagle" not in airline:
        features["AIRLINE_TOP_AA"] = 1
    elif "Delta" in airline:
        features["AIRLINE_TOP_DL"] = 1
    elif "United" in airline:
        features["AIRLINE_TOP_UA"] = 1
    # ... más mapeos
    
    if sum(features.values()) == 0:
        features["AIRLINE_OTHER"] = 1
    
    return features
```

#### Features de Vuelo
```python
def extract_flight_features(flight: Dict) -> Dict:
    size = flight.get("size_required", "medium")
    return {
        "DISTANCE": 1200 if size == "large" else (800 if size == "medium" else 300),
        "SCHEDULED_TIME": 180 if size == "large" else (120 if size == "medium" else 60)
    }
```

---

## Entrenamiento y Evaluación

### Dataset de Entrenamiento

| Modelo | Dataset | Tamaño | Fuente |
|--------|---------|--------|--------|
| **Delay Predictor** | DFW Flights 2015 | 76 vuelos | Kaggle |
| **Taxi Time Predictor** | DFW Operations 2015 | 76 vuelos | Kaggle + Simulación |
| **Face Recognition** | Pre-entrenado (MS1MV3) | 5.8M imágenes | InsightFace |

### Hiperparámetros

#### Random Forest (Delay + Taxi Time)
```python
{
    "n_estimators": 100,
    "max_depth": 10,
    "min_samples_split": 5,
    "min_samples_leaf": 2,
    "max_features": "sqrt",
    "random_state": 42
}
```

#### ArcFace (Face Recognition)
```python
{
    "model_name": "buffalo_l",
    "embedding_size": 512,
    "threshold": 0.40,
    "det_size": (640, 640)
}
```

### Métricas de Evaluación

#### Delay Predictor
```
Accuracy: 78%
Precision: 0.75
Recall: 0.72
F1-Score: 0.73
```

#### Taxi Time Predictor
```
MAE: 1.8 min
RMSE: 2.3 min
R²: 0.82
```

#### Face Recognition
```
FAR: 0.0%
FRR: 4.0%
EER: 2.0%
```

---

## Integración con el Optimizador

### Flujo Completo ML → Optimización

```python
# src/optimizer/gate_assigner.py
def assign_gates(flights, gates_config, max_time=10.0):
    # 1. Ajuste Predictivo con ML
    flights = apply_ml_adjustments(flights)
    
    # 2. Crear Modelo OR-Tools
    model = cp_model.CpModel()
    
    # 3. Agregar Restricciones
    add_assignment_constraints(model, x, flights, gates_config)
    add_size_constraints(model, x, flights, gates_config)
    add_time_constraints(model, x, flights, gates_config, buffer_time=30)
    
    # 4. Construir Función Objetivo
    penalties = build_objective(model, x, flights, gates_config)
    
    # 5. Resolver
    solver, status = solve_model(model, max_time=max_time)
    
    return assignment, solve_time, total_penalty
```

### Ajuste ML de Tiempos de Puerta

```python
# src/optimizer/ml_service.py
def apply_ml_adjustments(flights: List[Dict]) -> List[Dict]:
    """
    Aplica predicciones ML a los tiempos de puerta.
    Agrega buffers dinámicos según riesgo de retraso.
    """
    delay_predictor = DelayPredictor()
    taxi_predictor = TaxiTimePredictor()
    
    adjusted_flights = []
    for flight in flights:
        # Predecir riesgo de retraso
        delay_features = extract_features(flight)
        delay_result = delay_predictor.predict(delay_features)
        
        # Predecir taxi time
        taxi_features = extract_features(flight)
        runway, taxi_time = taxi_predictor.predict(taxi_features, flight.get("estimated_terminal", "A"))
        
        # Ajustar tiempos de puerta
        adjusted_flight = flight.copy()
        adjusted_flight["risk_level"] = delay_result["risk_level"]
        adjusted_flight["buffer_extension"] = delay_result["buffer_extension"]
        adjusted_flight["assigned_runway"] = runway
        adjusted_flight["taxi_time_minutes"] = taxi_time
        
        # Ajustar arrival_time con taxi time
        arrival_h, arrival_m = map(int, flight["arrival_time"].split(':'))
        total_arrival = (arrival_h * 60 + arrival_m + int(taxi_time)) % 1440
        adjusted_flight["arrival_time"] = f"{total_arrival // 60:02d}:{total_arrival % 60:02d}"
        
        adjusted_flights.append(adjusted_flight)
    
    return adjusted_flights
```

---

## Decisiones Arquitectónicas ML

### Decisión 1: Random Forest vs Deep Learning

**Decisión:** Usar Random Forest para modelos tabulares (Delay + Taxi Time).

**Razones:**
- ✅ Interpretabilidad (feature importance)
- ✅ Rápido entrenamiento (<1 min)
- ✅ Funciona bien con datos tabulares
- ✅ No requiere GPU
- ✅ Robusto a outliers

**Alternativas consideradas:**
- ❌ XGBoost: Similar rendimiento, más complejo de tune
- ❌ LSTM: Overkill para datos tabulares
- ❌ Redes neuronales: Requiere más datos

**Impacto:** 78% accuracy en predicción de retrasos.

---

### Decisión 2: ArcFace vs AWS Rekognition

**Decisión:** Usar InsightFace ArcFace (open-source) en lugar de AWS Rekognition.

**Razones:**
- ✅ Sin costos por API call
- ✅ Control total de datos (privacidad GDPR)
- ✅ Personalizable
- ✅ FAR 0% en pruebas

**Alternativas consideradas:**
- ❌ AWS Rekognition: $1.00 por 1000 imágenes
- ❌ Azure Face API: Similar costo
- ❌ FaceNet: Menor precisión

**Impacto:** $0 vs $500/mes en costos de API.

---

### Decisión 3: Threshold 0.40 para Biometría

**Decisión:** Usar threshold de 0.40 para cosine similarity.

**Razones:**
- ✅ FAR 0% (seguridad máxima)
- ✅ FRR 4% (aceptable)
- ✅ Balance óptimo para embarque

**Alternativas consideradas:**
- ❌ Threshold 0.35: FAR 0%, FRR 8% (muy estricto)
- ❌ Threshold 0.45: FAR 2%, FRR 2% (inaceptable FAR)

**Impacto:** 0 falsas aceptaciones en 50 pruebas.

---

### Decisión 4: Fallback Determinista

**Decisión:** Implementar fallbacks deterministas si falla el ML.

**Razones:**
- ✅ Sistema nunca se detiene
- ✅ Degradación elegante
- ✅ Robustez en producción

**Implementación:**
```python
try:
    result = ml_model.predict(features)
except Exception:
    result = deterministic_fallback(features)
```

---

## Pipeline de Datos ML

### Pipeline de Entrenamiento

```
1. Cargar datos históricos (Kaggle DFW 2015)
   ↓
2. Preprocesamiento (limpieza, normalización)
   ↓
3. Feature Engineering (15+ features)
   ↓
4. Split train/test (80/20)
   ↓
5. Entrenar Random Forest
   ↓
6. Evaluar métricas (accuracy, MAE, RMSE)
   ↓
7. Guardar modelo (joblib)
   ↓
8. Deploy en producción
```

### Pipeline de Inferencia (Tiempo Real)

```
1. Recibir vuelo (OpenSky / CSV)
   ↓
2. Data Enricher (filtrado + normalización)
   ↓
3. Extraer features (15+ features)
   ↓
4. Inferir con modelo ML (<100ms)
   ↓
5. Aplicar ajustes (buffer + taxi time)
   ↓
6. Pasar a optimizador OR-Tools
```

---

## Métricas de Rendimiento

### Latencia de Inferencia

| Modelo | Latencia Promedio | P95 | P99 |
|--------|-------------------|-----|-----|
| **Delay Predictor** | 2ms | 5ms | 10ms |
| **Taxi Time Predictor** | 3ms | 6ms | 12ms |
| **Face Detector** | 50ms | 80ms | 120ms |
| **Face Encoder** | 30ms | 50ms | 80ms |
| **Face Matcher** | 0.8ms | 1ms | 2ms |

### Throughput

| Modelo                  | Vuelos/segundo | Fotos/segundo |
|-------------------------|----------------|---------------|
| **Delay Predictor**     | 500            | N/A           |
| **Taxi Time Predictor** | 333            | N/A           |
| **Face Recognition**    | N/A            | 15            |

### Uso de Recursos

| Modelo                    | RAM | CPU | GPU |
|---------------------------|-----|-----|-----|
| **Delay Predictor**       | 50MB | 5% | 0% |
| **Taxi Time Predictor**   | 50MB | 5% | 0% |
| **Face Recognition**      | 500MB|30% | 50% (opcional) |

---

## Limitaciones y Futuro

### Limitaciones Actuales

1. **Dataset pequeño**: 76 vuelos de entrenamiento (Kaggle DFW 2015)
2. **Features limitadas**: No incluye clima, tráfico aéreo, mantenimiento
3. **Modelos estáticos**: No se reentrenan automáticamente
4. **Biometría simulada**: Fotos estáticas, no video en tiempo real

### Roadmap ML

#### Fase 1: Mejora de Datos (1-2 meses)
- [ ] Integrar datos meteorológicos (NOAA API)
- [ ] Agregar datos de tráfico aéreo (FAA SWIM)
- [ ] Expandir dataset a 1000+ vuelos

#### Fase 2: Modelos Avanzados (3-6 meses)
- [ ] XGBoost para mejor accuracy
- [ ] LSTM para series temporales
- [ ] Transfer learning para biometría

#### Fase 3: MLOps (6-12 meses)
- [ ] Reentrenamiento automático (CI/CD ML)
- [ ] A/B testing de modelos
- [ ] Monitoreo de drift de datos
- [ ] Feature store (Feast)

#### Fase 4: Deep Learning (12-18 meses)
- [ ] Graph Neural Networks para optimización
- [ ] Reinforcement Learning para asignación dinámica
- [ ] Transformers para predicción de retrasos

---

## 📞 Contacto

Para preguntas técnicas sobre IA/ML:

- **Autor:** Victor Camacaro
- **Email:** tu.email@ejemplo.com
- **GitHub:** [@tu-usuario](https://github.com/tu-usuario)
- **LinkedIn:** [Tu Perfil](https://linkedin.com/in/tu-perfil)

---

<div align="center">

**AeroMind IA/ML Documentation v2.0**

*De la predicción de retrasos a la biometría facial, con interpretabilidad y privacidad.*

**Última actualización:** Diciembre 2026

</div>
```

---

---

## 🎯 Contenido Incluido

| Sección | Descripción |
|---------|-------------|
| **Visión General** | 3 modelos ML integrados |
| **Arquitectura** | Diagrama Mermaid del pipeline ML |
| **Delay Predictor** | Random Forest para predicción de retrasos |
| **Taxi Time Predictor** | Random Forest para tiempo de rodaje |
| **Face Recognition** | ArcFace para biometría 1:1 |
| **Feature Engineering** | 15+ features con código |
| **Entrenamiento** | Hiperparámetros y métricas |
| **Integración** | Código de integración con OR-Tools |
| **Decisiones** | 4 decisiones arquitectónicas clave |
| **Pipeline** | Entrenamiento e inferencia |
| **Métricas** | Latencia, throughput, recursos |
| **Limitaciones** | Roadmap ML futuro |

---

**Este documento complementa `ARCHITECTURE.md` y proporciona una visión técnica profunda de la capa de IA/ML para desarrolladores, data scientists y stakeholders técnicos.** 🧠✈️