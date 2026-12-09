
# ✈️ AeroMind - Sistema Inteligente de Asignación de Puertas Aeroportuarias

[![Python 3.14](https://img.shields.io/badge/Python-3.14-blue.svg)](https://www.python.org/)
[![Streamlit](https://img.shields.io/badge/Streamlit-1.30-FF4B4B.svg)](https://streamlit.io/)
[![OR-Tools](https://img.shields.io/badge/OR--Tools-9.7-4285F4.svg)](https://developers.google.com/optimization)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Tests](https://img.shields.io/badge/Tests-32%20passing-brightgreen.svg)](https://github.com/tu-usuario/aeromind/actions)
[![Coverage](https://img.shields.io/badge/Coverage-43%25-yellow.svg)](https://github.com/tu-usuario/aeromind/actions)

> **La mente inteligente que optimiza las operaciones de puertas aeroportuarias en tiempo real.**

AeroMind es un sistema de asignación de puertas aeroportuarias de nivel empresarial que combina **optimización combinatoria (Google OR-Tools)**, **aprendizaje automático predictivo (ML)** y **visualización en tiempo real** para gestionar las operaciones aeroportuarias de manera eficiente. Construido bajo estándares de la industria (IATA, EUROCONTROL, FAA) y diseñado para despliegue en producción.

---

## 🎯 Elevator Pitch

AeroMind resuelve el **Problema Dinámico de Asignación de Puertas (DGAP)** para grandes aeropuertos como DFW, optimizando la asignación de más de 76 vuelos a 22 puertas en menos de 10 segundos, logrando una **eficiencia de preferencia de terminal del 94.7%** — superando significativamente el promedio de la industria del 70-80%. El sistema integra predicciones de retrasos basadas en ML, telemetría ADS-B en tiempo real de OpenSky Network y simulación de embarque biométrico para ofrecer una plataforma completa de operaciones aeroportuarias.

---

## ✨ Características Principales

### 🧠 Optimización Inteligente
- **OR-Tools CP-SAT Solver**: Programación de restricciones con optimización multi-objetivo.
- **Decisiones Potenciadas por ML**: Modelos Random Forest predicen retrasos y tiempos de rodaje.
- **Buffers Dinámicos**: Ajustes automáticos de tiempo basados en niveles de riesgo (BAJO/MEDIO/ALTO).
- **Simulador What-If**: Prueba escenarios de contingencia (cierres de puertas, terminales) antes de implementarlos.

### 📡 Operaciones en Tiempo Real
- **Integración con OpenSky Network**: Telemetría ADS-B en vivo de aeronaves.
- **Procesamiento de Ventana Rodante**: Optimización de 15 vuelos por ETA.
- **Cumplimiento A-CDM**: Cálculos de AIBT/MTTT/TOBT (estándar EUROCONTROL).
- **Predicción de Taxi Time**: Estimación ML del tiempo de rodaje de pista a puerta.

### 🔌 Integración AODB (Airport Operational Database)
- **Adaptador Dual**: Modo Mock (demo) y Real (producción)
- **OpenSky Network**: Telemetría ADS-B en vivo (ilimitado con credenciales)
- **AviationStack API**: Datos de aerolíneas (100 req/día gratis)
- **Fallback Automático**: Si falla la API, usa datos mock con ML real
- **Multi-Aeropuerto**: Soporte para DFW, JFK, LAX (extensible)

### 🛂 Embarque Biométrico
- **InsightFace (ArcFace)**: Embeddings faciales de 512D para verificación.
- **Verificación 1:1**: Galerías aisladas por vuelo para garantizar privacidad.
- **Métricas de Seguridad**: FAR 0%, FRR <5%.
- **Detección de Anomalías**: Alertas de tailgating y sentido incorrecto.

### 🗺️ Dashboard de Torre de Control
- **Mapa Interactivo**: Pistas, calles de rodaje (taxiways), mangas de embarque (jet bridges), indicador de viento.
- **Animación de Aeronaves**: Rodaje realista desde pistas hasta puertas.
- **KPIs en Vivo**: Tasas de ocupación, conteo de pasajeros, métricas de eficiencia.
- **Navegación Multi-Página**: Módulos de Mapa, Analíticas, What-If y Biométrico.

---

## 🏗️ Arquitectura del Sistema

```mermaid
graph TB
    subgraph "Capa 1: Nube/Backend (IA + Optimización)"
        A1[OR-Tools CP-SAT<br/>Optimización Combinatoria]
        A2[Modelos ML Predictivos<br/>Random Forest]
        A3[API OpenSky Network<br/>ADS-B en Tiempo Real]
        A4[Servicio A-CDM<br/>AIBT/MTTT/TOBT]
    end
    
    subgraph "Capa 2: Borde/Middleware (Biometría + DCS)"
        B1[InsightFace<br/>Reconocimiento Facial]
        B2[Motor Biométrico<br/>Verificación 1:1]
        B3[CUPPS/CUSS<br/>Integración DCS]
    end
    
    subgraph "Capa 3: Físico/IoT (Dashboard)"
        C1[Streamlit Multi-Página<br/>Vista Torre de Control]
        C2[Visualizaciones Plotly<br/>Mapas Interactivos]
        C3[Simulador What-If<br/>Planificación de Contingencias]
    end
    
    A1 --> C1
    A2 --> A1
    A3 --> A1
    A4 --> C1
    B1 --> B2
    B2 --> C1
    C1 --> C2
    C1 --> C3
```

### Principios de Arquitectura
- **Separación de Responsabilidades**: Diseño modular con responsabilidades claras.
- **Imports Absolutos**: Sin dependencias frágiles de rutas.
- **Gestión de Estado**: Manejo robusto de `session_state` para apps multi-página.
- **Degradación Elegante**: Fallbacks con datos mock cuando fallan las APIs.

---

## 📊 Métricas de Rendimiento

| Métrica                      |   Resultado AeroMind | Benchmark de la Industria |
|------------------------------|----------------------|---------------------------|
| **Eficiencia de Asignación** | **94.7%**            | 70-80%                    |
| **Tiempo de Optimización**   | **<10s** (76 vuelos) | <30s                      |
| **Taxi Time Promedio**       | **9.8 min**          | 12-15 min                 |
| **Ahorro de Combustible**    | **10.2 min/vuelo**   | N/A                       |
| **Utilización de Puertas**   | **73%** (16/22 puertas) | 60-70%                 |
| **FAR Biométrico** | **0%**  | <0.1%                |
| **FRR Biométrico** | **<5%** | <10%                 |
| **Reasignaciones What-If**   | **72 vuelos** (Cierre Terminal A) | N/A |

### Impacto en el Mundo Real
- **76 vuelos × 10.2 min ahorrados = 775 minutos/día** de reducción en tiempo de rodaje.
- **94.7% de preferencia de terminal** minimiza las interrupciones en las conexiones de pasajeros.
- **<10s de reasignación** permite respuesta a contingencias en tiempo real.

---

## 🛠️ Stack Tecnológico

### Backend
- **Python 3.14** - Lenguaje principal
- **Google OR-Tools 9.7** - Solver de programación de restricciones
- **scikit-learn 1.4** - Machine Learning (Random Forest)
- **pandas 2.2** - Manipulación de datos
- **insightface 0.7** - Reconocimiento facial
- **requests** - Integración de APIs (OpenSky Network)

### Frontend
- **Streamlit 1.30** - Framework para dashboard multi-página
- **Plotly 5.18** - Visualizaciones interactivas y animaciones
- **CSS3** - Estilos personalizados profesionales

### Fuentes de Datos
- **OpenSky Network API** - Telemetría ADS-B en tiempo real
- **Kaggle DFW 2015** - Datos históricos de vuelos (76 vuelos)
- **JSON/CSV** - Almacenamiento persistente

### Estándares y Protocolos
- **IATA BCBP** - Estructura de datos de boarding pass con código de barras
- **IATA AIDX** - Intercambio de información aeroportuaria
- **EUROCONTROL A-CDM** - Toma de decisiones colaborativa en aeropuertos
- **ISO/IEC 19794-5** - Formato de datos biométricos faciales
- **FAA SWIM** - Gestión de información a nivel de sistema

---

## 🚀 Instalación y Uso

### Requisitos Previos
- Python 3.14+
- pip (gestor de paquetes)
- Cuenta en OpenSky Network (gratuita) para el modo en vivo

### Inicio Rápido

```bash
# 1. Clonar el repositorio
git clone https://github.com/tu-usuario/aeromind.git
cd aeromind

# 2. Crear entorno virtual
python -m venv venv
source venv/bin/activate  # En Windows: venv\Scripts\activate

# 3. Instalar dependencias
pip install -r requirements.txt

# 4. Configurar variables de entorno
cp .env.example .env
# Edita .env y agrega tus credenciales de OpenSky:
# OPENSKY_USERNAME=tu_usuario
# OPENSKY_PASSWORD=tu_password

# 5. Ejecutar modo histórico (procesamiento por lotes)
python main.py

# 6. Ejecutar modo en vivo (datos en tiempo real de OpenSky)
python main_live.py --window 15 --max-time 5

# 7. Lanzar el dashboard
python -m streamlit run dashboard/app.py
```

### Navegación del Dashboard
1. **🗺️ Mapa del Aeropuerto** - Vista interactiva de torre de control con animación de aeronaves.
2. **📊 Analíticas** - KPIs, línea de tiempo, análisis por aerolínea, asignaciones detalladas.
3. **🔮 Simulador What-If** - Prueba cierres de puertas/terminales y retrasos.
4. **🛂 Embarque Biométrico** - Simulación de embarque con reconocimiento facial.

---

## 📁 Estructura del Proyecto

```
aeromind/
├── src/
│   ├── config.py                    # Configuración global y rutas
│   ├── data_loader/                 # Módulos de ingesta de datos
│   │   ├── flight_loader.py         # Datos de vuelos CSV/JSON
│   │   ├── gate_loader.py           # Configuración de puertas
│   │   └── preprocessor.py          # Limpieza y muestreo de datos
│   ├── optimizer/                   # Motor central de optimización
│   │   ├── gate_assigner.py         # Orquestador OR-Tools CP-SAT
│   │   ├── constraints.py           # Reglas de tamaño, tiempo, asignación
│   │   ├── objective.py             # Función objetivo multi-criterio
│   │   ├── solver.py                # Wrapper de OR-Tools
│   │   ├── validator.py             # Validación de soluciones
│   │   ├── reporting.py             # Reportes en consola
│   │   ├── mock_data.py             # Datos de prueba fallback
│   │   └── ml_service.py            # Integración de modelos ML
│   ├── integration/                 # APIs y servicios externos
│   │   ├── aodb_adapter.py          # Adaptador OpenSky Network
│   │   ├── taxi_model.py            # Predictor ML de Taxi Time
│   │   └── delay_predictor.py       # Predictor ML de riesgo de retraso
│   ├── simulation/                  # Simulación de escenarios
│   │   ├── what_if_engine.py        # Simulador de contingencias
│   │   ├── metrics.py               # Métricas de rendimiento
│   │   ├── acdm_service.py          # A-CDM (AIBT/MTTT/TOBT)
│   │   └── biometric_engine.py      # Simulación de embarque
│   └── biometrics/                  # Reconocimiento facial
│       ├── face_detector.py         # Detección de rostros
│       ├── face_encoder.py          # Generación de embeddings
│       └── face_matcher.py          # Verificación 1:1
├── dashboard/                       # UI de Streamlit
│   ├── app.py                       # Punto de entrada principal
│   ├── pages/
│   │   ├── 1_🗺️_Airport_Map.py     # Vista de torre de control
│   │   ├── 2_📊_Analytics.py       # KPIs y análisis
│   │   ├── 3_🔮_What_If.py         # Simulador de escenarios
│   │   └── 4_🛂_Biometric.py       # Simulación de embarque
│   ├── utils/
│   │   ├── config.py                # Configuración del dashboard
│   │   ├── data_manager.py          # Carga y caché de datos
│   │   ├── ui_components.py         # Componentes UI reutilizables
│   │   └── state.py                 # Gestión de estado de sesión
│   └── assets/
│       └── styles.css               # Estilos profesionales
├── config/
│   └── airport_config.json          # Configuración de puertas DFW
├── data/
│   ├── raw/
│   │   └── flights.csv              # Dataset de Kaggle
│   └── processed/
│       └── dfw_real_kaggle_*.csv    # Datos procesados
├── photos/                          # Galerías biométricas
│   ├── registro/                    # Fotos de registro
│   └── live/                        # Fotos de captura en vivo
├── main.py                          # Pipeline de procesamiento por lotes
├── main_live.py                     # Pipeline en tiempo real
├── requirements.txt                 # Dependencias de Python
└── README.md                        # Este archivo
```

---

## 🎬 Escenarios de Demostración

### Escenario 1: Operaciones Normales (Modo Batch)
```bash
python main.py
```
- Carga 76 vuelos históricos de DFW 2015.
- Optimiza la asignación de puertas en 9.8 segundos.
- Logra una eficiencia de preferencia de terminal del 94.7%.
- Genera `gate_assignment_result.json`.

### Escenario 2: Operaciones en Tiempo Real (Modo Live)
```bash
python main_live.py --window 15
```
- Se conecta a la API de OpenSky Network.
- Filtra 15 vuelos comerciales por ETA.
- Enriquece con predicciones ML (riesgo de retraso, taxi time).
- Optimiza en ventana rodante.
- Guarda `live_assignment_result.json`.

### Escenario 3: Planificación de Contingencias (What-If)
- Navega al **🔮 Simulador What-If** en el dashboard.
- Selecciona el escenario "Cerrar Terminal A".
- El sistema reasigna 72 vuelos automáticamente.
- Muestra el impacto: -84.2% eficiencia de preferencia, +39.8 penalización.
- Identifica los vuelos afectados y sus nuevas asignaciones.

### Escenario 4: Embarque Biométrico
- Navega al **🛂 Embarque Biométrico** en el dashboard.
- Selecciona un vuelo con puerta asignada.
- Simula 50 escaneos de pasajeros.
- Visualiza métricas FAR/FRR y detección de anomalías.

---

## 📈 Resultados Clave

### Rendimiento de Optimización
```text
🧮 Iniciando motor de optimización avanzado...
📊 Asignando 76 vuelos a 22 puertas
🎯 Optimizando: preferencias de aerolíneas + conexiones + uso eficiente

✅ Solución encontrada en 9.83 segundos
✅ 76 vuelos asignados
✅ Penalización total: -24
✅ Vuelos en terminal preferida: 72/76 (94.7%)
```

### Análisis de Impacto What-If
```text
🔮 Simulación: Cierre de Terminal A
✅ Completado en 10.062s
🔄 Vuelos reasignados: 72/76
📉 Impacto en preferencia: -84.2%
📈 Cambio en penalización: +39.8
```

### Métricas Biométricas
```text
🧠 MODO BIOMÉTRICO: InsightFace (ArcFace)
✅ 50 pasajeros con embeddings reales de 512D
🛡️ FAR (Falsa Aceptación): 0.0%
🚫 FRR (Falso Rechazo): 4.0%
⏱️ Tiempo promedio de match: 0.8 ms
```

---

## 🏆 Cumplimiento de Estándares de la Industria

| Estándar | Implementación | Descripción |
|----------|---------------|-------------|
| **IATA BCBP** | ✅ | Estructura de datos de boarding pass con código de barras |
| **IATA AIDX** | ✅ | Formato de intercambio de información aeroportuaria |
| **EUROCONTROL A-CDM** | ✅ | Metodología de cálculo AIBT/MTTT/TOBT |
| **ISO/IEC 19794-5** | ✅ | Formato de intercambio de datos biométricos faciales |
| **FAA SWIM** | ✅ | Gestión de información a nivel de sistema (ADS-B) |
| **CUPPS/CUSS** | ✅ | Sistemas de procesamiento de pasajeros de uso común |

---

## 🧪 Pruebas

```bash
# Ejecutar pruebas unitarias
pytest tests/ -v

# Ejecutar pruebas de integración
pytest tests/integration/ -v

# Ejecutar pruebas del dashboard
streamlit run dashboard/app.py --server.headless true
```

---

## 🧪 Tests Unitarios

AeroMind incluye una suite completa de tests unitarios para garantizar la calidad del código:

```bash
# Ejecutar todos los tests
python -m pytest tests/ -v

# Ejecutar con cobertura
python -m pytest tests/ --cov=src --cov=dashboard --cov-report=term-missing

--- 

## 🤝 Contribuciones

¡Las contribuciones son bienvenidas! Por favor, sigue estos pasos:

1. Haz un fork del repositorio.
2. Crea una rama para tu feature (`git checkout -b feature/nueva-funcionalidad`).
3. Haz commit de tus cambios (`git commit -m 'Agregar nueva funcionalidad'`).
4. Sube la rama (`git push origin feature/nueva-funcionalidad`).
5. Abre un Pull Request.

### Estilo de Código
- Sigue las guías PEP 8.
- Usa type hints para todas las funciones.
- Escribe docstrings para todos los módulos y clases.
- Mantén una cobertura de pruebas >80%.

---

## 📄 Licencia

Este proyecto está licenciado bajo la Licencia MIT - consulta el archivo [LICENSE](LICENSE) para más detalles.

---



### **3. Actualizar Roadmap** (reemplazar la sección actual)

```markdown
## 🚀 Roadmap: El Futuro de AeroMind

### Fase 1: Optimización y Testing (1-2 meses) ✅ COMPLETADA
- [x] Dashboard multi-página con mapa animado estilo Control Tower 2.0
- [x] Simulador What-If production-ready (escenarios personalizados + multi-comparación + exportación CSV)
- [x] Biometría facial con InsightFace (FAR 0%, FRR <5%)
- [x] **Tests unitarios con pytest** (32 tests, 100% pasando, 43% cobertura)
- [ ] Dockerfile para deployment containerizado

### Fase 2: Integración con Sistemas Existentes (2-4 meses) 🔄 EN PROGRESO
- [x] **AODB Adapter con modo dual (Mock/Real)**
- [x] **Integración con OpenSky Network** (datos en vivo ADS-B)
- [x] **Integración con AviationStack API** (datos de aerolíneas)
- [x] **Fallback automático** a mock si APIs fallan
- [ ] API REST (FastAPI) para integración con AODB/FIDS externos
- [ ] Conector IATA AIDX para intercambio de datos
- [ ] Webhooks para notificaciones en tiempo real
- [ ] Autenticación OAuth2 para multi-usuario

### Fase 3: Escalabilidad y Cloud (4-6 meses)
- [ ] Deployment en AWS/Azure/GCP
- [ ] Base de datos PostgreSQL para persistencia
- [ ] Multi-tenancy para múltiples aeropuertos
- [ ] Auto-scaling según demanda

### Fase 4: Inteligencia Avanzada (6-12 meses)
- [ ] Modelos de ML más sofisticados (XGBoost, Deep Learning)
- [ ] Predicción de demanda de pasajeros
- [ ] Optimización de tripulación y mantenimiento
- [ ] Integración con datos meteorológicos en tiempo real

### Fase 5: Ecosistema Aeroportuario (12-18 meses)
- [ ] Marketplace de plugins para aeropuertos
- [ ] API pública para desarrolladores terceros
- [ ] Comunidad open-source de contribuidores
- [ ] Certificaciones de seguridad (ISO 27001, SOC 2)

## 👨‍💻 Autor

**Victor Camacaro**
- Ingeniero de Software especializado en IA/ML y optimización.
- Enfoque: Operaciones aeroportuarias, optimización combinatoria, visión por computadora.
- GitHub: [@tu-usuario](https://github.com/tu-usuario)
- LinkedIn: [Tu Perfil](https://linkedin.com/in/tu-perfil)

---

## 🙏 Agradecimientos

- **Google OR-Tools** por el solver de programación de restricciones.
- **OpenSky Network** por la telemetría de aeronaves en tiempo real.
- **Kaggle** por el dataset de vuelos DFW 2015.
- **Streamlit** por el framework del dashboard.
- **InsightFace** por las capacidades de reconocimiento facial.

---

## 📞 Contacto

Para preguntas, colaboraciones o consultas empresariales:
- Email: tu.email@ejemplo.com
- Twitter: [@tu-usuario](https://twitter.com/tu-usuario)

---

<div align="center">

**Construido con ❤️ para la industria de la aviación**

[⭐ Dale una estrella a este repo](https://github.com/tu-usuario/aeromind) | [🐛 Reportar Bug](https://github.com/tu-usuario/aeromind/issues) | [💡 Solicitar Feature](https://github.com/tu-usuario/aeromind/issues)

</div>
```

---

## 📋 Instrucciones para Usar

1. **Crea el archivo** `README.md` en la raíz de tu proyecto.
2. **Copia y pega** el contenido de arriba.
3. **Personaliza** los siguientes campos:
   - Reemplaza `tu-usuario` con tu nombre de usuario de GitHub.
   - Reemplaza `tu.email@ejemplo.com` con tu email real.
   - Actualiza los enlaces de LinkedIn y Twitter.
4. **Agrega capturas de pantalla** (altamente recomendado):
   - Screenshot del mapa del aeropuerto (Control Tower View).
   - Screenshot del dashboard principal (Home con KPIs).
   - Screenshot del simulador What-If.
5. **Sube a GitHub** y verifica que el README se renderice correctamente.

## 💡 Tips Adicionales

### Agregar Capturas de Pantalla
Crea una carpeta `screenshots/` en la raíz y agrega las imágenes. Luego añade esta sección en el README:

```markdown
## 📸 Capturas de Pantalla

### Vista de Torre de Control
![Mapa del Aeropuerto](screenshots/airport_map.png)

### Dashboard Principal
![Dashboard Home](screenshots/dashboard.png)

### Simulador What-If
![Simulador](screenshots/what_if.png)
```

### Agregar Video Demo
Si grabas un video de 2-3 minutos mostrando el sistema:

```markdown
## 🎬 Video Demostrativo

[![Demo de AeroMind](https://img.youtube.com/vi/TU_VIDEO_ID/0.jpg)](https://www.youtube.com/watch?v=TU_VIDEO_ID)
```

---

## ✅ Checklist Final antes de Publicar

- [ ] `README.md` creado en la raíz del proyecto.
- [ ] Usuario de GitHub y enlaces actualizados.
- [ ] Email de contacto actualizado.
- [ ] Capturas de pantalla agregadas (recomendado).
- [ ] Video demo grabado (opcional pero muy potente).
- [ ] Archivo `LICENSE` creado (MIT).
- [ ] `requirements.txt` actualizado y completo.
- [ ] `.gitignore` configurado (excluyendo `__pycache__`, `.env`, `venv/`).
- [ ] Proyecto subido a GitHub y verificado.

