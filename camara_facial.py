import cv2
from insightface.app import FaceAnalysis

# 1. Inicializar InsightFace
app = FaceAnalysis(name='buffalo_l', providers=['CPUExecutionProvider'])
app.prepare(ctx_id=0, det_size=(640, 640))

# 2. Ruta de tu imagen (cambia 'persona1.jpg' por el nombre real de tu archivo)
ruta_imagen = "photos/registro/jlaw.jfif"
img = cv2.imread(ruta_imagen)

# Verificar que la imagen se haya cargado correctamente
if img is None:
    print(f"Error: No se encontró la imagen en '{ruta_imagen}'. Revisa el nombre y la extensión.")
    exit()

# 3. Analizar los rostros
rostros = app.get(img)
print(f"Rostros detectados: {len(rostros)}")

for rostro in rostros:
    pitch, yaw, roll = rostro.pose
    print(f"Confianza de detección: {rostro.det_score:.2f}")
    print(f"Ángulos (Arriba/Abajo, Izq/Der, Inclinación): {pitch:.1f}°, {yaw:.1f}°, {roll:.1f}°")
    print(f"Puntos 2D detallados: {len(rostro.landmark_2d_106)} puntos")


# 4. Dibujar los resultados sobre la imagen
for i, rostro in enumerate(rostros):
    bbox = rostro.bbox.astype(int)
    x1, y1, x2, y2 = bbox[0], bbox[1], bbox[2], bbox[3]
    
    genero = "Hombre" if rostro.gender == 1 else "Mujer"
    etiqueta = f"{genero}, {rostro.age} anios"

    print(f"Rostro {i+1}: {etiqueta}")

    # Dibujar rectángulo y texto
    cv2.rectangle(img, (x1, y1), (x2, y2), (0, 255, 0), 2)
    cv2.putText(img, etiqueta, (x1, y1 - 10), 
                cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)

# 5. Mostrar la imagen en pantalla hasta presionar cualquier tecla
cv2.imshow("Resultado del Analisis", img)
cv2.waitKey(0)
cv2.destroyAllWindows()
