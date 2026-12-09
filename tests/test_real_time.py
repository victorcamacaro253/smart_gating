import os, sys
from dotenv import load_dotenv
load_dotenv()

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src', 'integration'))
from aodb_adapter import AODBAdapter

print("🔌 Probando conexión + enriquecimiento en tiempo real...")
adapter = AODBAdapter(airport_code="DFW", provider="opensky")
adapter.connect()

flights = adapter.get_live_flights()

print(f"\n📊 {len(flights)} vuelos enriquecidos listos para optimizar:\n")
print(f"{'Flight':<12} {'Airline':<22} {'Aircraft':<15} {'Size':<8} {'Arr':<6} {'Dep':<6} {'Pax':<5} {'Conn':<5}")
print("-" * 95)
for f in flights[:15]:
    print(f"{f['flight_id']:<12} {f['airline']:<22} {f['aircraft_type']:<15} "
          f"{f['size_required']:<8} {f['arrival_time']:<6} {f['departure_time']:<6} "
          f"{f['passengers']:<5} {f['connections']:<5}")

adapter.disconnect()