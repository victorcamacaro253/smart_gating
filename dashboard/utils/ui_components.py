"""
Componentes UI reutilizables para el dashboard.
"""

import streamlit as st
import plotly.graph_objects as go
import plotly.express as px
import pandas as pd
from typing import Dict, List


def render_metrics_cards(df: pd.DataFrame, airport_layout: Dict):
    """Renderiza las tarjetas de métricas principales."""
    col1, col2, col3, col4, col5 = st.columns(5)
    
    with col1:
        st.metric("🛫 Total Vuelos", len(df))
    with col2:
        pref_pct = (int(df['in_preferred_terminal'].sum()) / len(df)) * 100
        st.metric("✅ Terminal Preferida", f"{pref_pct:.1f}%")
    with col3:
        st.metric("👥 Pasajeros", f"{int(df['passengers'].sum()):,}")
    with col4:
        st.metric("🔄 Conexiones", int(df['connections'].sum()))
    with col5:
        st.metric("🚪 Puertas Usadas", f"{df['gate'].nunique()}/{len(airport_layout)}")
    
    # Métricas adicionales
    col6, col7 = st.columns(2)
    with col6:
        if 'taxi_time_minutes' in df.columns and df['taxi_time_minutes'].sum() > 0:
            avg_taxi = df['taxi_time_minutes'].mean()
            st.metric("🛬 Taxi Time Promedio", f"{avg_taxi:.1f} min")
        else:
            st.metric("🛬 Taxi Time Promedio", "N/A")
    
    with col7:
        if 'taxi_time_minutes' in df.columns and df['taxi_time_minutes'].sum() > 0:
            avg_taxi = df['taxi_time_minutes'].mean()
            worst_case_taxi = 20
            savings = max(0, worst_case_taxi - avg_taxi)
            st.metric("⛽ Ahorro vs Peor Caso", f"{savings:.1f} min/vuelo")
        else:
            st.metric("⛽ Ahorro vs Peor Caso", "N/A")


def render_airport_map(airport_layout: Dict, df: pd.DataFrame, selected_time: str, time_to_minutes_func):
    """Renderiza el mapa del aeropuerto."""
    selected_time_minutes = time_to_minutes_func(selected_time)
    map_data = []
    
    for gate_id, layout in airport_layout.items():
        if layout.get('terminal') == 'REMOTE':
            continue
        
        from utils.data_manager import get_gate_status_at_time
        status, flight_info = get_gate_status_at_time(gate_id, selected_time_minutes, df)
        
        if status == 'occupied':
            color, symbol, size = '#ff6b6b', 'square', 40
            text = f"🔴 {flight_info['flight_id']}<br>{flight_info['airline']}<br>{flight_info['aircraft']}<br>Pax: {flight_info['passengers']}"
        elif status == 'buffer':
            color, symbol, size = '#ffd93d', 'square', 35
            text = f"🟡 Limpieza<br>Próximo vuelo <30 min"
        else:
            color, symbol, size = '#51cf66', 'square', 30
            text = f"🟢 Libre<br>Disponible"
        
        map_data.append({
            'gate': gate_id, 'x': layout['x'], 'y': layout['y'],
            'terminal': layout['terminal'], 'status': status,
            'color': color, 'text': text, 'symbol': symbol, 'marker_size': size
        })
    
    map_df = pd.DataFrame(map_data)
    fig_map = go.Figure()
    
    terminal_colors = {
        'A': 'rgba(31, 119, 180, 0.1)',
        'B': 'rgba(255, 127, 14, 0.1)',
        'C': 'rgba(44, 160, 44, 0.1)'
    }
    
    for terminal in ['A', 'B', 'C']:
        terminal_gates = [g for g, l in airport_layout.items() if l['terminal'] == terminal]
        if not terminal_gates:
            continue
        min_x = min(airport_layout[g]['x'] for g in terminal_gates) - 1
        max_x = max(airport_layout[g]['x'] for g in terminal_gates) + 1
        y_pos = airport_layout[terminal_gates[0]]['y']
        
        fig_map.add_shape(
            type="rect", x0=min_x, y0=y_pos - 0.8, x1=max_x, y1=y_pos + 0.8,
            fillcolor=terminal_colors[terminal], line=dict(color="gray", width=2, dash="dash"),
            layer="below"
        )
        fig_map.add_annotation(
            x=min_x - 0.5, y=y_pos, text=f"<b>Terminal {terminal}</b>",
            showarrow=False, font=dict(size=14, color="black"), xanchor="right"
        )
    
    for _, gate in map_df.iterrows():
        fig_map.add_trace(go.Scatter(
            x=[gate['x']], y=[gate['y']], mode='markers+text',
            marker=dict(
                size=gate['marker_size'], color=gate['color'],
                symbol=gate['symbol'], line=dict(color='black', width=2)
            ),
            text=[gate['gate']], textposition='middle center',
            textfont=dict(size=12, color='white', family='Arial Black'),
            hovertext=gate['text'], hoverinfo='text', showlegend=False
        ))
    
    fig_map.update_layout(
        title=f"<b>Ocupación a las {selected_time}</b>",
        xaxis=dict(showgrid=False, zeroline=False, showticklabels=False, range=[0, 22]),
        yaxis=dict(showgrid=False, zeroline=False, showticklabels=False, range=[0, 10]),
        plot_bgcolor='rgba(240, 240, 240, 0.5)', height=600
    )
    
    fig_map.add_annotation(
        x=0.98, y=0.02, xref="paper", yref="paper",
        text="<b>Leyenda:</b><br>🔴 Ocupada<br>🟡 Limpieza<br>🟢 Libre",
        showarrow=False, bgcolor="white", bordercolor="black", borderwidth=1, align="left"
    )
    
    st.plotly_chart(fig_map, width="stretch")
    
    return map_df


def render_timeline(df: pd.DataFrame, selected_time: str):
    """Renderiza el timeline de vuelos."""
    from datetime import datetime
    
    gantt_data = [{
        'Gate': row['gate'], 'Flight': row['flight_id'],
        'Airline': row['airline'], 'Start': row['arrival'],
        'Finish': row['departure'], 'Terminal': row['terminal'],
        'Preferred': row['in_preferred_terminal']
    } for _, row in df.iterrows()]
    
    gantt_df = pd.DataFrame(gantt_data)
    
    fig_gantt = px.timeline(
        gantt_df, x_start='Start', x_end='Finish', y='Gate',
        color='Terminal', hover_data=['Flight', 'Airline', 'Preferred'],
        category_orders={'Gate': sorted(df['gate'].unique())}
    )
    
    vline_dt = datetime.strptime(f"2024-01-01 {selected_time}", "%Y-%m-%d %H:%M")
    fig_gantt.add_vline(
        x=vline_dt, line_width=3, line_dash="dash", line_color="red",
        annotation_text=f"Vista: {selected_time}", annotation_position="top"
    )
    fig_gantt.update_yaxes(autorange="reversed")
    fig_gantt.update_layout(height=500)
    
    st.plotly_chart(fig_gantt, width="stretch")


def render_airline_analysis(df: pd.DataFrame):
    """Renderiza análisis por aerolínea."""
    col1, col2 = st.columns(2)
    
    with col1:
        fig_airlines = px.pie(
            df.groupby('airline').size().reset_index(name='count'),
            values='count', names='airline', hole=0.3
        )
        st.plotly_chart(fig_airlines, width="stretch")
    
    with col2:
        fig_pax = px.bar(
            df.groupby('airline')['passengers'].sum().reset_index(),
            x='airline', y='passengers'
        )
        st.plotly_chart(fig_pax, width="stretch")


def render_detailed_table(df: pd.DataFrame):
    """Renderiza la tabla detallada con filtros."""
    st.subheader("📋 Asignación Detallada")
    
    col1, col2, col3 = st.columns(3)
    with col1:
        sel_terminal = st.multiselect(
            "Terminal", options=df['terminal'].unique(),
            default=df['terminal'].unique()
        )
    with col2:
        sel_airline = st.multiselect(
            "Aerolínea", options=df['airline'].unique(),
            default=df['airline'].unique()
        )
    with col3:
        show_non_pref = st.checkbox("Solo NO preferidos")
    
    filtered = df[(df['terminal'].isin(sel_terminal)) & (df['airline'].isin(sel_airline))]
    if show_non_pref:
        filtered = filtered[~filtered['in_preferred_terminal']]
    
    display_cols = [
        'flight_id', 'airline', 'assigned_runway', 'taxi_time_minutes',
        'estimated_terminal', 'arrival', 'aibt', 'mttt', 'tobt',
        'departure', 'gate', 'terminal', 'in_preferred_terminal'
    ]
    
    cols_to_show = [col for col in display_cols if col in filtered.columns]
    
    st.dataframe(
        filtered[cols_to_show].sort_values(['terminal', 'gate', 'arrival']),
        width="stretch", hide_index=True,
        column_config={
            "flight_id": "Vuelo",
            "airline": "Aerolínea",
            "assigned_runway": st.column_config.TextColumn("Pista Llegada"),
            "taxi_time_minutes": st.column_config.NumberColumn("Taxi (min)", format="%.1f"),
            "estimated_terminal": "Terminal Est.",
            "arrival": "Llegada",
            "aibt": st.column_config.TextColumn("AIBT"),
            "mttt": st.column_config.TextColumn("MTTT (min)"),
            "tobt": st.column_config.TextColumn("TOBT"),
            "departure": "Salida",
            "gate": "Puerta",
            "terminal": "Terminal Asignada",
            "in_preferred_terminal": st.column_config.CheckboxColumn("¿Preferida?", default=False)
        }
    )