import os
from kivy.utils import platform

os.environ["OPENCV_LOG_LEVEL"] = "SILENT"

# Importación segura de OpenCV y NumPy (opcionales en Android ligero)
try:
    import cv2
    import numpy as np
except ImportError:
    cv2 = None
    np = None

# Carga segura del motor OCR (evita que la app cierre si onnxruntime no está en ARM64)
ocr_engine = None
try:
    from rapidocr_onnxruntime import RapidOCR
    ocr_engine = RapidOCR()
except Exception:
    ocr_engine = None


def abrir_camara():
    """Abre la cámara según el sistema operativo."""
    if cv2 is None or np is None:
        return None

    if platform == "win":
        cap = cv2.VideoCapture(0, cv2.CAP_MSMF)
    else:
        cap = cv2.VideoCapture(0)

    if cap and cap.isOpened():
        ret, frame = cap.read()
        if ret and frame is not None and np.mean(frame) > 2.0:
            return cap
        cap.release()
    return None


def extraer_texto_de_frame(frame):
    """Extrae texto de un frame BGR o imagen cargada."""
    if ocr_engine is None:
        return False, "El motor OCR de imagen no está disponible en este dispositivo. Usa un archivo PDF o pega el texto."

    try:
        resultado, _ = ocr_engine(frame)
        if not resultado:
            return False, "No se detectó texto legible en la imagen."

        lineas = [bloque[1] for bloque in resultado if bloque[1].strip()]
        texto_final = "\n".join(lineas).strip()

        if len(texto_final) < 5:
            return False, "Texto insuficiente. Intenta con una imagen más nítida."

        return True, texto_final
    except Exception as e:
        return False, f"Error al procesar OCR: {e}"


def extraer_texto_de_pdf(ruta_pdf):
    """Extrae texto de un archivo PDF (funciona en Android y PC)."""
    try:
        from pypdf import PdfReader
    except ImportError:
        return False, "Falta instalar 'pypdf'."

    try:
        lector = PdfReader(ruta_pdf)
        paginas_texto = []

        for pagina in lector.pages:
            texto_pag = (pagina.extract_text() or "").strip()
            if texto_pag:
                paginas_texto.append(texto_pag)

        texto_completo = "\n\n".join(paginas_texto).strip()
        if len(texto_completo) >= 15:
            return True, texto_completo

        # Respaldo OCR si el PDF contiene imágenes escaneadas y OpenCV/OCR están disponibles
        if ocr_engine is not None and cv2 is not None and np is not None:
            texto_ocr_paginas = []
            for pagina in lector.pages:
                for imagen_obj in getattr(pagina, "images", []):
                    arr = np.frombuffer(imagen_obj.data, np.uint8)
                    img = cv2.imdecode(arr, cv2.IMREAD_COLOR)
                    if img is not None:
                        exito, txt = extraer_texto_de_frame(img)
                        if exito:
                            texto_ocr_paginas.append(txt)

            if texto_ocr_paginas:
                return True, "\n\n".join(texto_ocr_paginas).strip()

        return False, "No se pudo extraer texto del PDF (puede estar vacío o protegido)."
    except Exception as e:
        return False, f"Error al leer el PDF: {e}"


def extraer_texto_de_archivo(ruta_archivo):
    """Detecta si el archivo es PDF o imagen y extrae su texto."""
    if not ruta_archivo or not os.path.exists(ruta_archivo):
        return False, "No se encontró el archivo seleccionado."

    extension = os.path.splitext(ruta_archivo)[1].lower()
    if extension == ".pdf":
        return extraer_texto_de_pdf(ruta_archivo)

    if cv2 is None:
        return False, "En este dispositivo sube un archivo PDF o pega el texto directamente."

    img = cv2.imread(ruta_archivo)
    if img is None:
        return False, "Formato no soportado. Usa PDF, PNG, JPG o WEBP."
    return extraer_texto_de_frame(img)
