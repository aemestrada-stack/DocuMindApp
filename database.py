import json
import os
from kivy.utils import platform


def _obtener_ruta_db():
    """Devuelve una ruta escribible tanto en Android (user_data_dir) como en PC."""
    if platform == "android":
        try:
            from kivymd.app import MDApp
            app = MDApp.get_running_app()
            if app and app.user_data_dir:
                os.makedirs(app.user_data_dir, exist_ok=True)
                return os.path.join(app.user_data_dir, "documind_db.json")
        except Exception:
            pass
    return "documind_db.json"


def _cargar_db():
    ruta = _obtener_ruta_db()
    if not os.path.exists(ruta):
        return {"sesion_actual": None, "usuarios": {}}
    try:
        with open(ruta, "r", encoding="utf-8") as archivo:
            datos = json.load(archivo)
            datos.setdefault("usuarios", {})
            datos.setdefault("sesion_actual", None)
            return datos
    except (json.JSONDecodeError, OSError):
        return {"sesion_actual": None, "usuarios": {}}


def _guardar_db(datos):
    ruta = _obtener_ruta_db()
    with open(ruta, "w", encoding="utf-8") as archivo:
        json.dump(datos, archivo, indent=4, ensure_ascii=False)


def registrar_nuevo_usuario(nombre, email, password):
    datos = _cargar_db()
    email_limpio = email.strip().lower()

    if email_limpio in datos["usuarios"]:
        return False, "Este correo ya está registrado."

    datos["usuarios"][email_limpio] = {
        "nombre": nombre.strip(),
        "password": password,
        "apodo": "@" + email_limpio.split("@")[0],
        "avatar": "account-circle",
        "foto_perfil": "",
        "bio": "Aprendiendo un documento a la vez.",
        "meta_diaria": 3,
        "documentos": []
    }
    datos["sesion_actual"] = email_limpio
    _guardar_db(datos)
    return True, "Registro exitoso."


def validar_login(email, password):
    datos = _cargar_db()
    email_limpio = email.strip().lower()
    usuario = datos["usuarios"].get(email_limpio)

    if not usuario:
        return False, "No existe una cuenta con ese correo."
    if usuario.get("password") != password:
        return False, "Contraseña incorrecta."

    datos["sesion_actual"] = email_limpio
    _guardar_db(datos)
    return True, "Inicio de sesión exitoso."


def cerrar_sesion_actual():
    datos = _cargar_db()
    datos["sesion_actual"] = None
    _guardar_db(datos)


def obtener_datos_usuario_actual():
    datos = _cargar_db()
    email = datos.get("sesion_actual")
    if not email or email not in datos["usuarios"]:
        return None, None
    return email, datos["usuarios"][email]


def actualizar_perfil_usuario(nombre, apodo, avatar, bio, meta_diaria, foto_perfil=None):
    datos = _cargar_db()
    email = datos.get("sesion_actual")
    if not email or email not in datos["usuarios"]:
        return False

    usuario = datos["usuarios"][email]
    if nombre and nombre.strip():
        usuario["nombre"] = nombre.strip()
    if apodo and apodo.strip():
        apodo_limpio = apodo.strip()
        if not apodo_limpio.startswith("@"):
            apodo_limpio = "@" + apodo_limpio
        usuario["apodo"] = apodo_limpio
    if avatar:
        usuario["avatar"] = avatar
    if foto_perfil is not None:
        usuario["foto_perfil"] = foto_perfil
    if bio is not None:
        usuario["bio"] = bio.strip() if bio.strip() else "Aprendiendo un documento a la vez."
    if isinstance(meta_diaria, int) and meta_diaria > 0:
        usuario["meta_diaria"] = meta_diaria

    _guardar_db(datos)
    return True


def guardar_resultado_documento(titulo, aciertos):
    datos = _cargar_db()
    email = datos.get("sesion_actual")
    if not email or email not in datos["usuarios"]:
        return False

    docs = datos["usuarios"][email].setdefault("documentos", [])
    docs.append({
        "titulo": titulo if titulo else "Apunte sin título",
        "aciertos": int(aciertos)
    })
    _guardar_db(datos)
    return True


def eliminar_documento_historial(indice_real):
    datos = _cargar_db()
    email = datos.get("sesion_actual")
    if not email or email not in datos["usuarios"]:
        return False

    docs = datos["usuarios"][email].get("documentos", [])
    if 0 <= indice_real < len(docs):
        docs.pop(indice_real)
        _guardar_db(datos)
        return True
    return False


def limpiar_historial_documentos():
    datos = _cargar_db()
    email = datos.get("sesion_actual")
    if not email or email not in datos["usuarios"]:
        return False

    datos["usuarios"][email]["documentos"] = []
    _guardar_db(datos)
    return True
