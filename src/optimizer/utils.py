"""
Utilidades compartidas para el módulo de optimización.
"""

def time_to_minutes(time_str):
    """Convierte 'HH:MM' a minutos desde medianoche"""
    try:
        h, m = map(int, time_str.split(':'))
        return h * 60 + m
    except ValueError:
        return 0

def minutes_to_time(minutes):
    """Convierte minutos desde medianoche a 'HH:MM'"""
    h = minutes // 60
    m = minutes % 60
    return f"{h:02d}:{m:02d}"