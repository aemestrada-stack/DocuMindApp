import os
import requests

try:
    import cv2
except ImportError:
    cv2 = None

from pypdf import PdfReader

# Reemplaza "helloworld" por la clave gratuita que te llegó a tu correo
OCR_SPACE_API_KEY = "helloworld"


def abrir_camara():
    if cv2 is None:
        return None
    cap = cv2.VideoCapture(0)
    return cap if cap.isOpened() else None


def extraer_texto_ocr_nube(ruta_imagen):
    """Envía la imagen a OCR.space y devuelve el texto extraído en español."""
    if not os.path.exists(ruta_imagen):
        return False, "No se encontró la imagen capturada."

    url = "https://api.ocr.space/parse/image"
    try:
        with open(ruta_imagen, "rb") as f:
            respuesta = requests.post(
                url,
                files={"file": f},
                data={
                    "apikey": OCR_SPACE_API_KEY,
                    "language": "spa",
                    "OCREngine": "2",  # Motor 2 es mucho más preciso con fotos de celular
                },
                timeout=30,
            )

        if respuesta.status_code != 200:
            return False, f"Error del servidor OCR (HTTP {respuesta.status_code})."

        datos = respuesta.json()
        if datos.get("IsErroredOnProcessing"):
            errores = datos.get("ErrorMessage", ["Error desconocido en OCR"])
            return False, f"Error OCR: {errores[0]}"

        resultados = datos.get("ParsedResults", [])
        if not resultados:
            return False, "No se detectó texto en la imagen."

        texto = "\n".join(r.get("ParsedText", "").strip() for r in resultados).strip()
        if not texto:
            return False, "La imagen no contiene texto legible. Intenta con mejor luz."

        return True, texto

    except requests.exceptions.Timeout:
        return False, "Tiempo de espera agotado. Revisa tu conexión a internet."
    except Exception as e:
        return False, f"No se pudo conectar al servicio OCR: {e}"


def extraer_texto_de_archivo(ruta):
    """Extrae texto de un PDF (local) o de una imagen (OCR en la nube)."""
    ext = os.path.splitext(ruta)[1].lower()

    # 1. Si es PDF, leer localmente con pypdf
    if ext == ".pdf":
        try:
            reader = PdfReader(ruta)
            texto_paginas = []
            for pagina in reader.pages:
                t = pagina.extract_text()
                if t:
                    texto_paginas.append(t.strip())
            texto_final = "\n\n".join(texto_paginas).strip()
            if not texto_final:
                return False, "El PDF no contiene texto seleccionable (puede ser un PDF escaneado)."
            return True, texto_final
        except Exception as e:
            return False, f"Error al leer PDF: {e}"

    # 2. Si es imagen, enviarla a OCR.space
    if ext in (".png", ".jpg", ".jpeg", ".webp", ".bmp"):
        return extraer_texto_ocr_nube(ruta)

    return False, "Formato de archivo no soportado."


def extraer_texto_de_frame(frame):
    """Para modo escritorio (PC con OpenCV): guarda el frame y lo lee con OCR.space."""
    if cv2 is None or frame is None:
        return False, "Cámara no disponible."
    ruta_temp = "captura_pc_temp.jpg"
    cv2.imwrite(ruta_temp, frame)
    return extraer_texto_ocr_nube(ruta_temp)
