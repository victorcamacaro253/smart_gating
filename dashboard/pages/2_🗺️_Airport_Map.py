"""
Página 1: Mapa del Aeropuerto - Control Tower View 2.0 (Ultra Realista)
"""

import math
from typing import Dict, List, Tuple

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from utils.data_manager import get_gate_status_at_time, time_to_minutes
from utils.state import init_session_state

# ==========================================
# CONFIGURACIÓN DE COLORES
# ==========================================
AIRLINE_COLORS = {
    "American Airlines": "#0078D2",
    "United Airlines": "#005DAA",
    "Delta Air Lines": "#E31837",
    "Southwest Airlines": "#FFD700",
    "JetBlue Airways": "#003876",
    "Spirit Airlines": "#FFC500",
    "Frontier Airlines": "#00A651",
    "Alaska Airlines": "#0059A8",
    "British Airways": "#075AAA",
    "Lufthansa": "#05164D",
    "Air France": "#002157",
    "Emirates": "#D71920",
    "Envoy Air": "#0078D2",
    "SkyWest Airlines": "#005DAA",
    "PSA Airlines": "#0078D2",
    "Piedmont Airlines": "#0078D2",
    "Mesa Airlines": "#0078D2",
    "Regional/Charter": "#888888",
}

STATUS_COLORS = {
    "occupied": "#FF4444",
    "buffer": "#FFA500",
    "free": "#00C853",
}

X_RANGE = [-2.5, 31.5]
Y_RANGE = [-0.5, 18.0]

# ==========================================
# COORDENADAS DEL AEROPUERTO (Sin solapes)
# ==========================================
TERMINAL_CONFIG = {
    "C": {
        "main_body": {"x": (5.0, 16.0), "y": (14.2, 15.0)},
        "fingers": [
            {"x": (6.5, 7.3), "y": (12.6, 14.2)},
            {"x": (9.5, 10.3), "y": (12.6, 14.2)},
            {"x": (12.5, 13.3), "y": (12.6, 14.2)},
        ],
        "color": "rgba(255, 215, 0, 0.25)",
        "border": "rgba(255, 215, 0, 0.85)",
        "name": "Terminal C",
        "airlines": "Otras Aerolíneas",
    },
    "B": {
        "main_body": {"x": (5.0, 20.0), "y": (10.0, 10.8)},
        "fingers": [
            {"x": (6.5, 7.3), "y": (8.4, 10.0)},
            {"x": (9.5, 10.3), "y": (8.4, 10.0)},
            {"x": (12.5, 13.3), "y": (8.4, 10.0)},
            {"x": (15.5, 16.3), "y": (8.4, 10.0)},
        ],
        "color": "rgba(0, 93, 170, 0.28)",
        "border": "rgba(0, 93, 170, 0.85)",
        "name": "Terminal B",
        "airlines": "United / Delta",
    },
    "A": {
        "main_body": {"x": (5.0, 25.0), "y": (5.6, 6.4)},
        "fingers": [
            {"x": (6.5, 7.3), "y": (4.0, 5.6)},
            {"x": (9.5, 10.3), "y": (4.0, 5.6)},
            {"x": (12.5, 13.3), "y": (4.0, 5.6)},
            {"x": (15.5, 16.3), "y": (4.0, 5.6)},
            {"x": (18.5, 19.3), "y": (4.0, 5.6)},
            {"x": (21.5, 22.3), "y": (4.0, 5.6)},
        ],
        "color": "rgba(0, 120, 210, 0.28)",
        "border": "rgba(0, 120, 210, 0.85)",
        "name": "Terminal A",
        "airlines": "American Airlines",
    },
}

RUNWAYS = [
    {"name": "17L/35R", "x": (2, 24), "y": 0.6, "width": 0.35},
    {"name": "17C/35C", "x": (2, 24), "y": 1.6, "width": 0.35},
    {"name": "17R/35L", "x": (2, 24), "y": 2.6, "width": 0.35},
    {"name": "18L/36R", "x": (2, 28), "y": 16.2, "width": 0.35},
    {"name": "18R/36L", "x": (2, 28), "y": 17.1, "width": 0.35},
]

TAXIWAYS = [
    {"x": (2, 28), "y": 1.1, "name": "TWY Alpha"},
    {"x": (2, 28), "y": 2.1, "name": "TWY Bravo"},
    {"x": (2, 28), "y": 3.4, "name": "TWY Charlie"},
    {"x": (2, 28), "y": 15.4, "name": "TWY Delta"},
    {"x": (8.0, 8.0), "y": (3.4, 5.6), "name": "TWY A1"},
    {"x": (14.0, 14.0), "y": (3.4, 5.6), "name": "TWY A2"},
    {"x": (20.0, 20.0), "y": (3.4, 5.6), "name": "TWY A3"},
    {"x": (11.0, 11.0), "y": (10.8, 12.6), "name": "TWY B1"},
    {"x": (17.0, 17.0), "y": (10.8, 12.6), "name": "TWY B2"},
]

# ==========================================
# INICIALIZACIÓN
# ==========================================
init_session_state()

df = st.session_state.get("df")
airport_layout = st.session_state.get("airport_layout", {})
gates_config = st.session_state.get("gates_config", {})

if df is None or not isinstance(df, pd.DataFrame) or df.empty or not airport_layout:
    st.warning("⚠️ No hay datos cargados.")
    st.info("💡 Vuelve a la página principal y espera a que carguen los datos.")
    st.stop()

# ==========================================
# HEADER Y SLIDER DE TIEMPO
# ==========================================
st.title("🗺️ AeroMind - Control Tower View 2.0")
st.markdown("*Mapa de operaciones con pistas, taxiways, jet bridges y animación de rodaje*")

min_arrival = str(df["arrival"].min())
max_departure = str(df["departure"].max())
arr_min = time_to_minutes(min_arrival)
dep_min = time_to_minutes(max_departure)
mid_min = (arr_min + dep_min) // 2
mid_time = f"{(mid_min // 60) % 24:02d}:{mid_min % 60:02d}"

time_options = [f"{h:02d}:{m:02d}" for h in range(0, 24) for m in [0, 15, 30, 45]]


def get_closest_time(target: str, options: list) -> str:
    target_mins = int(target.split(":")[0]) * 60 + int(target.split(":")[1])
    return min(
        options,
        key=lambda o: abs((int(o.split(":")[0]) * 60 + int(o.split(":")[1])) - target_mins),
    )


default_slider_time = get_closest_time(mid_time, time_options)

col1, col2 = st.columns([3, 1])
with col1:
    selected_time = st.select_slider(
        "Selecciona la hora:", options=time_options, value=default_slider_time
    )
with col2:
    st.info(f"⏰ **{selected_time}**")

# ==========================================
# ASIGNAR COORDENADAS ÚNICAS POR PUERTA
# ==========================================
selected_time_minutes = time_to_minutes(selected_time)


def sort_gate_key(gate_id: str) -> int:
    digits = "".join(filter(str.isdigit, gate_id))
    return int(digits) if digits else 0


gates_by_terminal: Dict[str, List[str]] = {"A": [], "B": [], "C": []}
for gate_id, layout in airport_layout.items():
    if layout.get("terminal") == "REMOTE":
        continue
    terminal = layout.get("terminal", "Unknown")
    if terminal in gates_by_terminal:
        gates_by_terminal[terminal].append(gate_id)

for terminal in gates_by_terminal:
    gates_by_terminal[terminal].sort(key=sort_gate_key)

# Construye puntos espaciados a lo largo de los dedos y cuerpos de cada terminal
terminal_gate_slots: Dict[str, List[Tuple[float, float]]] = {}
for term_id, t_cfg in TERMINAL_CONFIG.items():
    slots: List[Tuple[float, float]] = []
    for finger in t_cfg["fingers"]:
        fx = (finger["x"][0] + finger["x"][1]) / 2.0
        fy_min, fy_max = min(finger["y"]), max(finger["y"])
        # Punta exterior del dedo y punto intermedio para evitar solapes
        tip_y = fy_min - 0.35 if term_id == "A" else fy_max + 0.35
        mid_y = fy_min + 0.35 if term_id == "A" else fy_max - 0.35
        slots.append((fx, tip_y))
        slots.append((fx + 0.85, mid_y))
    terminal_gate_slots[term_id] = slots

gate_data = []
for terminal, gate_ids in gates_by_terminal.items():
    slots = terminal_gate_slots.get(terminal, [])
    if not slots:
        continue

    for idx, gate_id in enumerate(gate_ids):
        if idx < len(slots):
            new_x, new_y = slots[idx]
        else:
            # Si hay más puertas que slots predefinidos, colocarlas en fila limpia extra
            extra_idx = idx - len(slots)
            main_x0, main_x1 = TERMINAL_CONFIG[terminal]["main_body"]["x"]
            new_x = min(main_x0 + 1.0 + extra_idx * 1.4, main_x1 - 0.5)
            new_y = TERMINAL_CONFIG[terminal]["main_body"]["y"][1] + 0.55

        status, flight_info = get_gate_status_at_time(gate_id, selected_time_minutes, df)

        airline = "Libre"
        flight_id = ""
        aircraft = ""
        color = STATUS_COLORS[status]
        passengers = 0
        connections = 0
        arrival = ""
        departure = ""

        if status == "occupied" and flight_info is not None:
            airline = flight_info.get("airline", "Unknown")
            flight_id = flight_info.get("flight_id", "")
            aircraft = flight_info.get("aircraft", "")
            color = AIRLINE_COLORS.get(airline, STATUS_COLORS["occupied"])
            passengers = flight_info.get("passengers", 0)
            connections = flight_info.get("connections", 0)
            arrival = flight_info.get("arrival", "")
            departure = flight_info.get("departure", "")

        gate_data.append(
            {
                "gate_id": gate_id,
                "terminal": terminal,
                "x": new_x,
                "y": new_y,
                "status": status,
                "airline": airline,
                "flight_id": flight_id,
                "aircraft": aircraft,
                "color": color,
                "passengers": passengers,
                "connections": connections,
                "arrival": arrival,
                "departure": departure,
            }
        )

gate_df = pd.DataFrame(gate_data)


# ==========================================
# FUNCIONES DE DIBUJO
# ==========================================
def draw_runways(fig: go.Figure) -> None:
    for runway in RUNWAYS:
        x_start, x_end = runway["x"]
        y = runway["y"]
        width = runway["width"]

        fig.add_shape(
            type="rect",
            x0=x_start,
            y0=y - width / 2,
            x1=x_end,
            y1=y + width / 2,
            fillcolor="#3a3a3a",
            line=dict(color="#666666", width=1),
            layer="below",
        )

        fig.add_trace(
            go.Scatter(
                x=[x_start + 1.2, x_end - 1.2],
                y=[y, y],
                mode="lines",
                line=dict(color="white", width=1.8, dash="dash"),
                showlegend=False,
                hoverinfo="skip",
            )
        )

        for offset in [1.8, 2.2, 2.6]:
            for end_x in [x_start + offset, x_end - offset]:
                fig.add_trace(
                    go.Scatter(
                        x=[end_x, end_x],
                        y=[y - width / 3, y + width / 3],
                        mode="lines",
                        line=dict(color="white", width=2.5),
                        showlegend=False,
                        hoverinfo="skip",
                    )
                )

        parts = runway["name"].split("/")
        fig.add_annotation(
            x=x_start + 0.3,
            y=y,
            text=f"<b>{parts[0]}</b>",
            showarrow=False,
            font=dict(size=11, color="white", family="Arial Black"),
            xanchor="left",
        )
        fig.add_annotation(
            x=x_end - 0.3,
            y=y,
            text=f"<b>{parts[1]}</b>",
            showarrow=False,
            font=dict(size=11, color="white", family="Arial Black"),
            xanchor="right",
        )


def draw_taxiways(fig: go.Figure) -> None:
    for taxiway in TAXIWAYS:
        if isinstance(taxiway["y"], tuple):
            y_start, y_end = taxiway["y"]
            x = taxiway["x"][0]
            xs, ys = [x, x], [y_start, y_end]
            label_x, label_y, anchor = x + 0.15, (y_start + y_end) / 2, "left"
        else:
            x_start, x_end = taxiway["x"]
            y = taxiway["y"]
            xs, ys = [x_start, x_end], [y, y]
            label_x, label_y, anchor = x_end + 0.3, y, "left"

        fig.add_trace(
            go.Scatter(
                x=xs,
                y=ys,
                mode="lines",
                line=dict(color="#264361", width=5),
                showlegend=False,
                hoverinfo="skip",
            )
        )
        fig.add_trace(
            go.Scatter(
                x=xs,
                y=ys,
                mode="lines",
                line=dict(color="#FFD700", width=1, dash="dot"),
                showlegend=False,
                hoverinfo="skip",
            )
        )
        fig.add_annotation(
            x=label_x,
            y=label_y,
            text=f"<span style='font-size:8px;color:#999'>{taxiway['name']}</span>",
            showarrow=False,
            xanchor=anchor,
        )


def draw_terminals(fig: go.Figure) -> None:
    for _, term_info in TERMINAL_CONFIG.items():
        main = term_info["main_body"]
        fig.add_shape(
            type="rect",
            x0=main["x"][0],
            y0=main["y"][0],
            x1=main["x"][1],
            y1=main["y"][1],
            fillcolor=term_info["color"],
            line=dict(color=term_info["border"], width=2),
            layer="below",
        )

        for finger in term_info["fingers"]:
            fig.add_shape(
                type="rect",
                x0=finger["x"][0],
                y0=min(finger["y"]),
                x1=finger["x"][1],
                y1=max(finger["y"]),
                fillcolor=term_info["color"],
                line=dict(color=term_info["border"], width=1.5),
                layer="below",
            )

        # Etiqueta a la izquierda del edificio principal para no tapar puertas
        fig.add_annotation(
            x=main["x"][0] - 0.35,
            y=(main["y"][0] + main["y"][1]) / 2,
            text=f"<b>{term_info['name']}</b><br><span style='font-size:8px'>{term_info['airlines']}</span>",
            showarrow=False,
            font=dict(size=10, color="white"),
            xanchor="right",
            bgcolor="rgba(13,17,23,0.85)",
            bordercolor=term_info["border"],
            borderwidth=1,
            borderpad=4,
        )


def draw_jet_bridges(fig: go.Figure) -> None:
    for _, gate in gate_df.iterrows():
        terminal = gate["terminal"]
        if terminal not in TERMINAL_CONFIG:
            continue

        main_y = TERMINAL_CONFIG[terminal]["main_body"]["y"]
        bridge_end_y = main_y[0] if terminal == "A" else main_y[1]

        fig.add_trace(
            go.Scatter(
                x=[gate["x"], gate["x"]],
                y=[gate["y"], bridge_end_y],
                mode="lines",
                line=dict(color="#9aa5b1", width=2.5),
                showlegend=False,
                hoverinfo="skip",
            )
        )


def draw_gates(fig: go.Figure) -> None:
    for _, gate in gate_df.iterrows():
        status = gate["status"]
        size = 30 if status == "occupied" else 24

        label_text = (
            f"{gate['gate_id']}<br><span style='font-size:7px;color:#FFD700'>{gate['flight_id']}</span>"
            if status == "occupied"
            else f"{gate['gate_id']}"
        )

        fig.add_trace(
            go.Scatter(
                x=[gate["x"]],
                y=[gate["y"]],
                mode="markers+text",
                marker=dict(
                    size=size,
                    color=gate["color"],
                    symbol="circle",
                    line=dict(color="white", width=1.8),
                ),
                text=[label_text],
                textposition="middle center",
                textfont=dict(size=9, color="white", family="Arial Black"),
                hovertemplate=(
                    f"<b>🚪 {gate['gate_id']}</b><br>"
                    f"🏢 Terminal: {gate['terminal']}<br>"
                    f"📊 Estado: {status}<br>"
                    f"🏷️ {gate['airline']}<br>"
                    f"✈️ {gate['flight_id']}<br>"
                    f"🛩️ {gate['aircraft']}<br>"
                    f"👥 {gate['passengers']} pax · 🔄 {gate['connections']} conex<br>"
                    f"🛬 {gate['arrival']} → 🛫 {gate['departure']}<br>"
                    "<extra></extra>"
                ),
                showlegend=False,
            )
        )


def draw_support_buildings(fig: go.Figure) -> None:
    # Torre de control
    fig.add_shape(
        type="circle",
        x0=26.2,
        y0=7.2,
        x1=27.6,
        y1=8.6,
        fillcolor="rgba(255, 100, 100, 0.35)",
        line=dict(color="#FF6464", width=2),
        layer="below",
    )
    fig.add_annotation(
        x=26.9,
        y=7.9,
        text="🗼<br><span style='font-size:8px'>TWR</span>",
        showarrow=False,
        font=dict(size=13, color="white"),
    )

    # Hangares
    for i, x in enumerate([25.5, 27.0, 28.5]):
        fig.add_shape(
            type="rect",
            x0=x,
            y0=9.6,
            x1=x + 1.1,
            y1=10.5,
            fillcolor="rgba(128, 128, 128, 0.28)",
            line=dict(color="#888", width=1),
            layer="below",
        )
        fig.add_annotation(
            x=x + 0.55,
            y=10.05,
            text=f"<span style='font-size:8px;color:#ccc'>H{i+1}</span>",
            showarrow=False,
        )

    # Estacionamiento (ubicado en zona libre superior derecha)
    fig.add_shape(
        type="rect",
        x0=18.0,
        y0=13.5,
        x1=23.5,
        y1=14.3,
        fillcolor="rgba(100, 100, 100, 0.28)",
        line=dict(color="#777", width=1),
        layer="below",
    )
    fig.add_annotation(
        x=20.75,
        y=13.9,
        text="<span style='font-size:9px;color:#ccc'>🅿️ Parking</span>",
        showarrow=False,
    )


def draw_wind_indicator(fig: go.Figure, time_str: str) -> None:
    hour = int(time_str.split(":")[0])
    wind_direction = (hour * 15) % 360
    wind_speed = 5 + (hour % 10) * 1.5

    angle_rad = math.radians(wind_direction)
    arrow_length = 1.0
    dx = arrow_length * math.sin(angle_rad)
    dy = arrow_length * math.cos(angle_rad)

    base_x, base_y = 29.5, 13.5

    fig.add_shape(
        type="circle",
        x0=base_x - 1.1,
        y0=base_y - 1.1,
        x1=base_x + 1.1,
        y1=base_y + 1.1,
        fillcolor="rgba(0, 0, 0, 0.65)",
        line=dict(color="#555", width=1),
        layer="below",
    )

    fig.add_trace(
        go.Scatter(
            x=[base_x, base_x + dx],
            y=[base_y, base_y + dy],
            mode="lines+markers",
            line=dict(color="#00FF88", width=2.5),
            marker=dict(size=8, symbol="arrow", color="#00FF88"),
            showlegend=False,
            hoverinfo="skip",
        )
    )

    fig.add_annotation(
        x=base_x,
        y=base_y + 0.85,
        text="<b>N</b>",
        showarrow=False,
        font=dict(size=9, color="white"),
    )

    directions = ["N", "NE", "E", "SE", "S", "SW", "W", "NW"]
    compass = directions[int(((wind_direction + 22.5) % 360) // 45)]

    fig.add_annotation(
        x=base_x,
        y=base_y - 1.4,
        text=f"<b>🌬️ {wind_speed:.0f}kt {compass}</b>",
        showarrow=False,
        font=dict(size=8, color="#00FF88"),
        bgcolor="rgba(0,0,0,0.75)",
        bordercolor="#00FF88",
        borderwidth=1,
        borderpad=2,
    )


def add_taxi_animation(fig: go.Figure, occupied_gates: pd.DataFrame) -> None:
    if occupied_gates.empty:
        return

    trajectories = []
    for _, gate in occupied_gates.iterrows():
        terminal = gate["terminal"]
        origin = (2.5, 2.6) if terminal in ("A", "B") else (2.5, 15.4)
        waypoints = [
            origin,
            (gate["x"], origin[1]),
            (gate["x"], gate["y"]),
        ]
        trajectories.append(
            {
                "gate_id": gate["gate_id"],
                "flight_id": gate["flight_id"],
                "airline": gate["airline"],
                "color": gate["color"],
                "waypoints": waypoints,
            }
        )

    plane_trace_indices: List[int] = []
    for traj in trajectories:
        plane_trace_indices.append(len(fig.data))
        start_x, start_y = traj["waypoints"][0]
        fig.add_trace(
            go.Scatter(
                x=[start_x],
                y=[start_y],
                mode="markers",
                marker=dict(
                    size=14,
                    color=traj["color"],
                    symbol="triangle-up",
                    line=dict(color="white", width=1),
                ),
                name=traj["flight_id"],
                showlegend=False,
                hovertemplate=(
                    f"<b>{traj['flight_id']}</b><br>"
                    f"{traj['airline']}<br>"
                    f"Destino: {traj['gate_id']}<extra></extra>"
                ),
            )
        )

    num_frames = 25
    frames: List[go.Frame] = []
    for frame_idx in range(num_frames):
        progress = frame_idx / (num_frames - 1)
        frame_data = []

        for traj in trajectories:
            total_segments = len(traj["waypoints"]) - 1
            seg_prog = progress * total_segments
            seg_idx = min(int(seg_prog), total_segments - 1)
            t = seg_prog - seg_idx

            p1 = traj["waypoints"][seg_idx]
            p2 = traj["waypoints"][seg_idx + 1]

            cur_x = p1[0] + (p2[0] - p1[0]) * t
            cur_y = p1[1] + (p2[1] - p1[1]) * t
            dx = p2[0] - p1[0]
            dy = p2[1] - p1[1]
            angle = math.degrees(math.atan2(dy, dx)) - 90

            frame_data.append(
                go.Scatter(
                    x=[cur_x],
                    y=[cur_y],
                    marker=dict(
                        size=14,
                        color=traj["color"],
                        symbol="triangle-up",
                        angle=angle,
                        line=dict(color="white", width=1),
                    ),
                )
            )

        frames.append(
            go.Frame(
                data=frame_data,
                traces=plane_trace_indices,
                name=f"frame{frame_idx}",
            )
        )

    fig.frames = frames


# ==========================================
# CONSTRUCCIÓN DEL FIGURE
# ==========================================
fig = go.Figure()

draw_runways(fig)
draw_taxiways(fig)
draw_terminals(fig)
draw_support_buildings(fig)
draw_jet_bridges(fig)
draw_gates(fig)
draw_wind_indicator(fig, selected_time)

occupied_gates = gate_df[gate_df["status"] == "occupied"]
add_taxi_animation(fig, occupied_gates)

# Botones de zoom y animación
zoom_buttons = [
    dict(
        label="🔍 Vista Completa",
        method="relayout",
        args=[{"xaxis.range": X_RANGE, "yaxis.range": Y_RANGE}],
    )
]

for term_id, term_info in TERMINAL_CONFIG.items():
    main = term_info["main_body"]
    x_start, x_end = main["x"]
    y_start, y_end = main["y"]
    zoom_buttons.append(
        dict(
            label=f"🏢 Terminal {term_id}",
            method="relayout",
            args=[
                {
                    "xaxis.range": [x_start - 3.5, x_end + 1.5],
                    "yaxis.range": [min(y_start, y_end) - 2.5, max(y_start, y_end) + 2.5],
                }
            ],
        )
    )

zoom_buttons.append(
    dict(
        label="🎯 Pistas",
        method="relayout",
        args=[{"xaxis.range": [0, 30], "yaxis.range": [-0.5, 4.5]}],
    )
)

fig.update_layout(
    updatemenus=[
        {
            "type": "buttons",
            "showactive": False,
            "x": 0.0,
            "y": 1.11,
            "xanchor": "left",
            "yanchor": "top",
            "direction": "right",
            "pad": {"t": 4, "r": 6},
            "bgcolor": "#161b22",
            "bordercolor": "rgba(255,255,255,0.25)",
            "font": {"color": "white", "size": 10},
            "buttons": zoom_buttons,
        },
        {
            "type": "buttons",
            "showactive": False,
            "x": 0.0,
            "y": -0.05,
            "xanchor": "left",
            "yanchor": "top",
            "direction": "right",
            "pad": {"t": 4, "r": 6},
            "bgcolor": "#161b22",
            "bordercolor": "rgba(255,255,255,0.25)",
            "font": {"color": "white", "size": 10},
            "buttons": [
                {
                    "label": "▶️ Rodaje",
                    "method": "animate",
                    "args": [None, {"frame": {"duration": 150, "redraw": True}, "fromcurrent": True}],
                },
                {
                    "label": "⏸️ Pausar",
                    "method": "animate",
                    "args": [[None], {"frame": {"duration": 0, "redraw": False}, "mode": "immediate"}],
                },
            ],
        },
    ]
)

fig.add_annotation(
    x=0.99,
    y=0.02,
    xref="paper",
    yref="paper",
    xanchor="right",
    yanchor="bottom",
    text=(
        "<b>🎯 LEYENDA</b><br>"
        "🔴 Ocupada · 🟠 Limpieza · 🟢 Libre<br>"
        "<b>Terminales:</b> A (AA) · B (UA/DL) · C (Otras)<br>"
        "<b>Infraestructura:</b> Pistas · TWY · Jet bridges · TWR · H · P"
    ),
    showarrow=False,
    bgcolor="rgba(13,17,23,0.9)",
    font=dict(size=9, color="white"),
    align="left",
    bordercolor="rgba(255,255,255,0.35)",
    borderwidth=1,
    borderpad=6,
)

fig.update_layout(
    title=dict(
        text=f"<b>AeroMind Control Tower — {selected_time}</b>",
        y=0.98,
        x=0.0,
        xanchor="left",
    ),
    xaxis=dict(
        showgrid=True,
        gridcolor="rgba(255,255,255,0.05)",
        zeroline=False,
        showticklabels=False,
        range=X_RANGE,
    ),
    yaxis=dict(
        showgrid=True,
        gridcolor="rgba(255,255,255,0.05)",
        zeroline=False,
        showticklabels=False,
        range=Y_RANGE,
    ),
    plot_bgcolor="#0d1117",
    paper_bgcolor="#0d1117",
    font=dict(color="white", family="Arial"),
    height=820,
    margin=dict(l=25, r=25, t=120, b=70),
    transition={"duration": 150},
    hovermode="closest",
)

st.plotly_chart(fig, use_container_width=True)

# ==========================================
# PANEL DE ESTADÍSTICAS Y TABLA
# ==========================================
st.subheader(f"📊 Estado Operacional a las {selected_time}")

occupied = gate_df[gate_df["status"] == "occupied"]
buffer = gate_df[gate_df["status"] == "buffer"]
free = gate_df[gate_df["status"] == "free"]

col1, col2, col3, col4 = st.columns(4)
with col1:
    st.metric("🔴 Ocupadas", len(occupied), delta=f"{(len(occupied)/len(gate_df)*100):.1f}%")
with col2:
    st.metric("🟠 Limpieza", len(buffer), delta="Buffer 30min")
with col3:
    st.metric("🟢 Libres", len(free), delta=f"{(len(free)/len(gate_df)*100):.1f}%")
with col4:
    total_pax = int(occupied["passengers"].sum()) if len(occupied) > 0 else 0
    st.metric("👥 Pasajeros Activos", f"{total_pax:,}", delta="En puertas")

st.subheader("✈️ Vuelos en Puerta (Tiempo Real)")

if len(occupied) > 0:
    active_flights = occupied[
        [
            "gate_id",
            "terminal",
            "flight_id",
            "airline",
            "aircraft",
            "arrival",
            "departure",
            "passengers",
            "connections",
        ]
    ].copy()
    active_flights.columns = [
        "🚪 Puerta",
        "🏢 Terminal",
        "✈️ Vuelo",
        "🏷️ Aerolínea",
        "🛩️ Avión",
        "🛬 Llegada",
        "🛫 Salida",
        "👥 Pax",
        "🔄 Conex",
    ]

    st.dataframe(
        active_flights.sort_values(["🏢 Terminal", "🚪 Puerta"]),
        use_container_width=True,
        hide_index=True,
    )
else:
    st.info("No hay vuelos activos en este momento.")

st.markdown("---")
st.caption(
    "🛠️ **Motor:** OR-Tools CP-SAT | **ML:** RandomForest | "
    "**Datos:** OpenSky Network + Kaggle DFW 2015 | "
    "**Estándares:** IATA AIDX, EUROCONTROL A-CDM, ISO/IEC 19794-5"
)