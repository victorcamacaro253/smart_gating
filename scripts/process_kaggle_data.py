"""
Procesa datos reales de Kaggle (BTS) para usarlos en AeroFlow.
Versión corregida: considera que los vuelos son de SALIDA desde DFW,
y calcula el tiempo de uso de puerta correctamente.
"""

import pandas as pd
import numpy as np
import os
from datetime import datetime, timedelta

def process_kaggle_data(target_flights=80):
    print("📥 Cargando dataset real de Kaggle...")
    
    raw_file = "data/raw/flights.csv"
    
    if not os.path.exists(raw_file):
        print(f"❌ Error: No se encontró {raw_file}.")
        return

    cols_to_use = ['YEAR', 'MONTH', 'DAY', 'AIRLINE', 'FLIGHT_NUMBER', 
                   'ORIGIN_AIRPORT', 'DESTINATION_AIRPORT',
                   'SCHEDULED_DEPARTURE', 'SCHEDULED_ARRIVAL', 
                   'DISTANCE', 'CANCELLED']
    
    df = pd.read_csv(raw_file, usecols=cols_to_use, low_memory=False)
    print(f"✅ Dataset cargado. Filas totales: {len(df):,}")

    # 1. FILTRAR: Solo vuelos de SALIDA desde DFW en un día específico
    print("🔍 Filtrando vuelos de SALIDA desde DFW...")
    df_dfw = df[
        (df['ORIGIN_AIRPORT'] == 'DFW') &
        (df['YEAR'] == 2015) & (df['MONTH'] == 3) & (df['DAY'] == 15) &
        (df['CANCELLED'] == 0)
    ].copy()

    print(f"✅ Vuelos de salida desde DFW ese día: {len(df_dfw)}")

    # 2. MAPEO DE AEROLÍNEAS
    airline_map = {
        'AA': 'American Airlines',
        'DL': 'Delta Air Lines',
        'UA': 'United Airlines',
        'WN': 'Southwest Airlines',
        'B6': 'JetBlue Airways'
    }
    df_dfw['AIRLINE'] = df_dfw['AIRLINE'].map(airline_map)
    df_dfw = df_dfw.dropna(subset=['AIRLINE'])
    print(f"✅ Vuelos de nuestras aerolíneas objetivo: {len(df_dfw)}")

    # 3. FORMATO DE HORAS
    def format_time(t):
        if pd.isna(t): return None
        try:
            t = int(t)
            if t == 2400: return "23:59"
            if t < 0 or t > 2400: return None
            return f"{t//100:02d}:{t%100:02d}"
        except:
            return None

    df_dfw['departure_time'] = df_dfw['SCHEDULED_DEPARTURE'].apply(format_time)
    df_dfw = df_dfw.dropna(subset=['departure_time'])
    
    # 4. 🆕 CÁLCULO CORRECTO: Tiempo de uso de puerta
    # Para vuelos de salida, el avión ocupa la puerta desde (departure - 45min) hasta departure
    def calculate_gate_time(departure_str):
        """Calcula llegada a puerta y salida de puerta para un vuelo de salida"""
        try:
            h, m = map(int, departure_str.split(':'))
            dep_minutes = h * 60 + m
            
            # El avión llega a la puerta 45 min antes de la salida (embarque)
            gate_arrival_minutes = dep_minutes - 45
            
            # Manejar vuelos que "llegan a la puerta" antes de medianoche
            # pero salen después de medianoche (muy raro, pero posible)
            if gate_arrival_minutes < 0:
                return None, None  # Descartar estos casos raros
            
            gate_arrival = f"{gate_arrival_minutes//60:02d}:{gate_arrival_minutes%60:02d}"
            
            return gate_arrival, departure_str
        except:
            return None, None
    
    # Aplicar el cálculo
    gate_times = df_dfw['departure_time'].apply(
        lambda x: pd.Series(calculate_gate_time(x), index=['arrival_time', 'departure_time_final'])
    )
    df_dfw['arrival_time'] = gate_times['arrival_time']
    df_dfw['departure_time'] = gate_times['departure_time_final']
    
    # Eliminar vuelos con horarios inválidos
    df_dfw = df_dfw.dropna(subset=['arrival_time'])
    print(f"✅ Vuelos con horarios válidos: {len(df_dfw)}")

    # 5. HEURÍSTICA DE TAMAÑO: Basada en distancia (proxy razonable)
    def get_size(dist):
        if pd.isna(dist): return 'medium'
        if dist > 1500: return 'large'      # Transcontinentales/internacionales
        elif dist > 500: return 'medium'    # Nacionales
        else: return 'small'                # Regionales

    df_dfw['size_required'] = df_dfw['DISTANCE'].apply(get_size)

    # 6. DATOS COMPLEMENTARIOS
    passengers_map = {'large': 280, 'medium': 160, 'small': 80}
    df_dfw['passengers'] = df_dfw['size_required'].map(passengers_map)
    
    np.random.seed(42)  # Para reproducibilidad
    df_dfw['connections'] = np.where(
        df_dfw['size_required'] == 'large', 
        np.random.randint(30, 80, size=len(df_dfw)),
        np.random.randint(5, 25, size=len(df_dfw))
    )

    # 7. 🆕 FILTRADO INTELIGENTE: Muestreo estratificado
    print(f"\n🎯 Seleccionando {target_flights} vuelos representativos...")
    
    sampled_dfs = []
    airline_counts = df_dfw['AIRLINE'].value_counts(normalize=True)
    
    for airline, proportion in airline_counts.items():
        airline_flights = df_dfw[df_dfw['AIRLINE'] == airline]
        n_airline = max(1, int(target_flights * proportion))
        
        for size in ['large', 'medium', 'small']:
            size_flights = airline_flights[airline_flights['size_required'] == size]
            if len(size_flights) > 0:
                size_proportion = len(size_flights) / len(airline_flights)
                n_size = max(1, int(n_airline * size_proportion))
                sampled = size_flights.sample(n=min(n_size, len(size_flights)), random_state=42)
                sampled_dfs.append(sampled)
    
    df_final = pd.concat(sampled_dfs).drop_duplicates(subset=['FLIGHT_NUMBER'])
    print(f"✅ Subconjunto final: {len(df_final)} vuelos")

    # 8. PREPARAR FORMATO FINAL
    final_df = df_final[[
        'AIRLINE', 'FLIGHT_NUMBER', 'size_required', 
        'arrival_time', 'departure_time', 'passengers', 'connections', 'DISTANCE'
    ]].copy()

    final_df.rename(columns={
        'AIRLINE': 'airline',
        'FLIGHT_NUMBER': 'flight_id'
    }, inplace=True)

    aircraft_map = {'large': 'Boeing 777', 'medium': 'Boeing 737', 'small': 'Embraer E175'}
    final_df['aircraft_type'] = final_df['size_required'].map(aircraft_map)

    # Guardar resultado
    os.makedirs("data/processed", exist_ok=True)
    output_file = "data/processed/dfw_real_kaggle_2015_03_15.csv"
    final_df.to_csv(output_file, index=False)
    
    print("\n" + "="*60)
    print("🎉 ¡PROCESAMIENTO COMPLETADO!")
    print("="*60)
    print(f"📂 Archivo guardado en: {output_file}")
    print(f"✈️  Total de vuelos reales listos: {len(final_df)}")
    print("\n📊 Distribución por aerolínea:")
    print(final_df['airline'].value_counts())
    print("\n📊 Distribución por tamaño:")
    print(final_df['size_required'].value_counts())
    print("\n📊 Rango de horarios:")
    print(f"   Primer vuelo en puerta: {final_df['arrival_time'].min()}")
    print(f"   Último vuelo en puerta: {final_df['departure_time'].max()}")

if __name__ == "__main__":
    process_kaggle_data(target_flights=80)