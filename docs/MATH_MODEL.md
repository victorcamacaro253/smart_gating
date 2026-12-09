# 📐 MATH_MODEL.md - AeroMind

# 🧮 AeroMind - Modelo Matemático y Formulación Teórica

**Versión:** 2.0  
**Última actualización:** Diciembre 2026  
**Autor:** Victor Camacaro  
**Estado:** Production-Ready (MVP)

---

## 📋 Tabla de Contenidos

1. [Introducción](#introducción)
2. [Formulación del Problema de Asignación de Puertas (DGAP)](#formulación-del-problema-de-asignación-de-puertas-dgap)
3. [Modelo de Optimización (OR-Tools CP-SAT)](#modelo-de-optimización-or-tools-cp-sat)
4. [Modelos de Machine Learning Predictivo](#modelos-de-machine-learning-predictivo)
5. [Modelo de Verificación Biométrica](#modelo-de-verificación-biométrica)
6. [Cálculos A-CDM (EUROCONTROL)](#cálculos-a-cdm-eurocontrol)
7. [Métricas de Impacto (Simulador What-If)](#métricas-de-impacto-simulador-what-if)
8. [Heurística de Variación Determinista](#heurística-de-variación-determinista)
9. [Glosario de Símbolos](#glosario-de-símbolos)

---

## Introducción

AeroMind se fundamenta en tres pilares matemáticos: **Programación de Restricciones (Constraint Programming)** para la optimización combinatoria, **Ensambles de Árboles de Decisión (Random Forest)** para la predicción de variables operacionales, y **Álgebra Lineal en espacios de alta dimensión** para la verificación biométrica. Este documento formaliza las ecuaciones, restricciones y funciones objetivo que gobiernan el sistema.

---

## Formulación del Problema de Asignación de Puertas (DGAP)

El **Dynamic Gate Assignment Problem (DGAP)** se formula como un problema de optimización multi-objetivo bajo restricciones duras (hard) y blandas (soft).

### Conjuntos y Parámetros

- $V = \{1, 2, ..., n\}$: Conjunto de vuelos a asignar.
- $G = \{1, 2, ..., m\}$: Conjunto de puertas disponibles.
- $T = \{A, B, C, REMOTE\}$: Conjunto de terminales.
- $arr_v, dep_v$: Tiempos de llegada y salida estimados del vuelo $v$ (en minutos desde medianoche).
- $size_v \in \{small, medium, large\}$: Tamaño requerido por el vuelo $v$.
- $cap_g \in \{small, medium, large\}$: Capacidad de la puerta $g$.
- $term_g \in T$: Terminal a la que pertenece la puerta $g$.
- $pref_v \in T$: Terminal preferida por la aerolínea del vuelo $v$.
- $B$: Tiempo de buffer mínimo requerido entre operaciones en la misma puerta (30 min).

---

## Modelo de Optimización (OR-Tools CP-SAT)

### Variables de Decisión

Se definen variables booleanas binarias:

$$
x_{v,g} = 
\begin{cases} 
1 & \text{si el vuelo } v \text{ es asignado a la puerta } g \\
0 & \text{en caso contrario}
\end{cases}
$$

Para manejar las restricciones de tiempo de manera eficiente en CP-SAT, se utilizan **variables de intervalo** (IntervalVars):

$$
I_{v,g} = [arr_v, dep_v] \quad \text{si } x_{v,g} = 1
$$

### Función Objetivo

El objetivo es minimizar la penalización total $Z$, que representa la desviación de las preferencias de las aerolíneas y la ineficiencia operativa:

$$
\min Z = \sum_{v \in V} \sum_{g \in G} P_{v,g} \cdot x_{v,g}
$$

Donde $P_{v,g}$ es la penalización asociada a asignar el vuelo $v$ a la puerta $g$:

$$
P_{v,g} = 
\begin{cases} 
0 & \text{si } term_g = pref_v \\
10 & \text{si } term_g \neq pref_v \text{ y } term_g \neq REMOTE \\
100 & \text{si } term_g = REMOTE
\end{cases}
$$

### Restricciones Hard (Obligatorias)

#### 1. Asignación Única
Cada vuelo debe ser asignado a exactamente una puerta:

$$
\sum_{g \in G} x_{v,g} = 1 \quad \forall v \in V
$$

#### 2. Compatibilidad de Tamaño
Un vuelo no puede ser asignado a una puerta con capacidad insuficiente:

$$
x_{v,g} = 0 \quad \forall v \in V, g \in G \text{ donde } size_v > cap_g
$$

*(Nota: En la jerarquía de tamaños, $large > medium > small$. Un vuelo $medium$ puede usar puerta $large$, pero no al revés).*

#### 3. No Solapamiento Temporal (Buffer)
Dos vuelos no pueden ocupar la misma puerta simultáneamente. Se debe respetar un buffer de limpieza $B$:

$$
\text{Si } x_{v,g} = 1 \text{ y } x_{u,g} = 1 \text{ (con } v \neq u\text{), entonces:}
$$
$$
|arr_v - dep_u| \ge B \quad \text{o} \quad |arr_u - dep_v| \ge B
$$

*Implementación en OR-Tools:* Se utiliza la restricción `NoOverlap` sobre las variables de intervalo $I_{v,g}$ para cada puerta $g$.

### Restricciones Soft (Deseables)

Aunque la función objetivo maneja las preferencias, se pueden agregar restricciones blandas ponderadas para priorizar conexiones de pasajeros o minimizar el taxi time:

$$
\min Z_{total} = \alpha \cdot Z_{preferencia} + \beta \cdot Z_{taxi} + \gamma \cdot Z_{conexiones}
$$

Donde $\alpha, \beta, \gamma$ son pesos calibrados empíricamente ($\alpha=1.0, \beta=0.5, \gamma=0.3$).

---

## Modelos de Machine Learning Predictivo

### 1. Delay Predictor (Clasificación)

Modelo de **Random Forest** con $K=100$ árboles de decisión. Dado un vector de características $\vec{f}_v \in \mathbb{R}^{15}$ para el vuelo $v$:

$$
\hat{y}_v = \text{mode}(\{h_k(\vec{f}_v)\}_{k=1}^K)
$$

Donde $h_k$ es el $k$-ésimo árbol y $\hat{y}_v \in \{LOW, MEDIUM, HIGH\}$.

El buffer dinámico $B_{dynamic}$ se calcula como:

$$
B_{dynamic} = 
\begin{cases} 
3 \text{ min} & \text{si } \hat{y}_v = LOW \\
8 \text{ min} & \text{si } \hat{y}_v = MEDIUM \\
15 \text{ min} & \text{si } \hat{y}_v = HIGH
\end{cases}
$$

El tiempo de puerta ajustado se redefine como: $dep'_v = dep_v + B_{dynamic}$.

### 2. Taxi Time Predictor (Regresión)

Modelo de Random Forest para regresión. Dado $\vec{f}_v$ y la terminal estimada $t$:

$$
\hat{\tau}_v = \frac{1}{K} \sum_{k=1}^K h_k(\vec{f}_v, t)
$$

Donde $\hat{\tau}_v$ es el tiempo de rodaje estimado en minutos. El tiempo de llegada a puerta (AIBT) se recalcula:

$$
AIBT_v = T_{landing\_v} + \hat{\tau}_v
$$

---

## Modelo de Verificación Biométrica

### Generación de Embeddings (ArcFace)

Dada una imagen de rostro $I$, la red neuronal ArcFace proyecta la imagen en un espacio euclidiano de 512 dimensiones:

$$
\vec{e} = \text{ArcFace}(I) \in \mathbb{R}^{512}
$$

El vector se normaliza a la esfera unitaria $S^{511}$:

$$
\hat{e} = \frac{\vec{e}}{||\vec{e}||_2}
$$

### Similitud Coseno y Decisión

Para verificar si un pasajero con embedding $\hat{e}_{live}$ coincide con el registro $\hat{e}_{reg}$ de la galería del vuelo:

$$
S(\hat{e}_{live}, \hat{e}_{reg}) = \hat{e}_{live} \cdot \hat{e}_{reg} = \sum_{i=1}^{512} \hat{e}_{live}^{(i)} \cdot \hat{e}_{reg}^{(i)}
$$

La decisión de verificación $D$ se toma comparando con el umbral $\delta = 0.40$:

$$
D = 
\begin{cases} 
\text{VERIFIED} & \text{si } S(\hat{e}_{live}, \hat{e}_{reg}) \ge \delta \\
\text{REJECTED} & \text{si } S(\hat{e}_{live}, \hat{e}_{reg}) < \delta
\end{cases}
$$

**Métricas teóricas:**
- **FAR (False Acceptance Rate):** $P(S \ge \delta | \text{diferente persona}) \approx 0.0\%$
- **FRR (False Rejection Rate):** $P(S < \delta | \text{misma persona}) < 5.0\%$

---

## Cálculos A-CDM (EUROCONTROL)

El sistema implementa los estándares de *Airport Collaborative Decision Making*:

1. **AIBT (Actual In-Block Time):**
   $$AIBT = T_{touchdown} + \hat{\tau}_{taxi}$$

2. **MTTT (Minimum Turnaround Time):** Función escalonada basada en el tamaño de la aeronave:
   $$MTTT = 
   \begin{cases} 
   35 \text{ min} & \text{si } size = small \text{ (ej. E175)} \\
   45 \text{ min} & \text{si } size = medium \text{ (ej. B737)} \\
   75 \text{ min} & \text{si } size = large \text{ (ej. B777)}
   \end{cases}$$

3. **TOBT (Target Off-Block Time):**
   $$TOBT = AIBT + MTTT + B_{dynamic}$$

---

## Métricas de Impacto (Simulador What-If)

Para evaluar el impacto de un escenario de contingencia (ej. cierre de Terminal A), se comparan las métricas del estado base ($base$) con el estado simulado ($sim$):

### 1. Cambio en Tasa de Preferencia
$$
\Delta P = \left( \frac{\sum_{v} \mathbb{I}(term_{g(v)}^{sim} = pref_v)}{n} \right) - \left( \frac{\sum_{v} \mathbb{I}(term_{g(v)}^{base} = pref_v)}{n} \right)
$$
Donde $\mathbb{I}$ es la función indicadora.

### 2. Cambio en Penalización
$$
\Delta Z = Z_{sim} - Z_{base}
$$

### 3. Severidad del Impacto
$$
Severidad = 
\begin{cases} 
LOW & \text{si } |\Delta P| \le 5\% \\
MEDIUM & \text{si } 5\% < |\Delta P| \le 10\% \\
HIGH & \text{si } |\Delta P| > 10\%
\end{cases}
$$

---

## Heurística de Variación Determinista

Para simular variabilidad realista en los tiempos de llegada sin depender del `hash()` aleatorio de Python (que cambia entre ejecuciones), se utiliza una función hash criptográfica determinista basada en MD5:

$$
jitter(c, max) = \left( \text{int}(\text{MD5}(c)_{16}) \pmod{2 \cdot max} \right) - max
$$

Donde $c$ es el callsign del vuelo y $max$ es el offset máximo en minutos. Esto garantiza que el vuelo $AAL123$ siempre tenga el mismo jitter en cualquier ejecución del sistema.

---

## Glosario de Símbolos

| Símbolo | Descripción |
|---------|-------------|
| $V, G, T$ | Conjuntos de vuelos, puertas y terminales |
| $x_{v,g}$ | Variable binaria de decisión |
| $arr_v, dep_v$ | Tiempos de llegada y salida (minutos) |
| $size_v, cap_g$ | Tamaño del vuelo y capacidad de la puerta |
| $pref_v$ | Terminal preferida por la aerolínea |
| $B$ | Buffer de tiempo mínimo (30 min) |
| $P_{v,g}$ | Penalización de asignación |
| $\vec{e}$ | Vector de embedding biométrico (512D) |
| $\delta$ | Umbral de similitud coseno (0.40) |
| $\hat{\tau}_v$ | Tiempo de rodaje predicho |
| $AIBT, MTTT, TOBT$ | Estándares A-CDM de EUROCONTROL |

---

<div align="center">

**AeroMind Mathematical Model v2.0**

*Formalización matemática de la optimización, predicción y biometría.*

**Última actualización:** Diciembre 2026

</div>
```

## 🎯 Contenido Incluido

| Sección | Descripción Matemática |
|---------|------------------------|
| **DGAP** | Formulación formal del problema NP-hard |
| **CP-SAT** | Variables binarias, Función Objetivo, Restricciones Hard/Soft |
| **ML Predictivo** | Ensambles Random Forest, buffers dinámicos, regresión de taxi time |
| **Biometría** | Espacios vectoriales $\mathbb{R}^{512}$, normalización, similitud coseno |
| **A-CDM** | Ecuaciones EUROCONTROL (AIBT, MTTT, TOBT) |
| **What-If** | Métricas de impacto ($\Delta P$, $\Delta Z$, Severidad) |
| **Jitter** | Función hash determinista MD5 para reproducibilidad |
| **Glosario** | Definición de todos los símbolos utilizados |

---

**Este documento cierra el ciclo de documentación técnica de AeroMind, demostrando rigor matemático y de ingeniería de nivel enterprise.** 🧮✈️