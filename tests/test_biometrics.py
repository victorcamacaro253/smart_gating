import os
from src.biometrics import BiometricBoardingEngine

# Inicializar motor
engine = BiometricBoardingEngine(threshold=0.40)

# Rutas a las fotos
photo_dir = os.path.join('photos', 'registro')
live_photo_dir = os.path.join('photos', 'live')

# Verificar que existan las carpetas
if os.path.exists(photo_dir) and os.path.exists(live_photo_dir):
    print(f'Fotos de registro: {len(os.listdir(photo_dir))}')
    print(f'Fotos live: {len(os.listdir(live_photo_dir))}')
    
    # Ejecutar simulación pequeña (10 escaneos)
    events = engine.run_simulation('TEST-001', photo_dir, live_photo_dir, total_scans=10)
    
    print(f'Simulación completada: {len(events)} eventos')
    print(f'Éxitos: {len(events[events["Estado"].str.contains("ÉXITO")])}')
    print(f'Alertas: {len(events[events["Estado"].str.contains("ALERTA")])}')
    
    # Mostrar métricas
    metrics = engine.get_biometric_metrics()
    print(f'FAR: {metrics["FAR"]*100:.1f}%')
    print(f'FRR: {metrics["FRR"]*100:.1f}%')
else:
    print('Carpetas de fotos no encontradas')
