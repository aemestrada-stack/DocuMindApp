import os
import shutil
import threading

try:
    import cv2
except ImportError:
    cv2 = None

from kivy.clock import Clock
from kivy.graphics.texture import Texture
from kivy.uix.camera import Camera
from kivy.uix.image import Image
from kivy.utils import platform
from kivymd.app import MDApp
from kivymd.uix.screen import MDScreen
from kivymd.uix.screenmanager import MDScreenManager
from kivymd.uix.boxlayout import MDBoxLayout
from kivymd.uix.relativelayout import MDRelativeLayout
from kivymd.uix.gridlayout import MDGridLayout
from kivymd.uix.scrollview import MDScrollView
from kivymd.uix.card import MDCard
from kivymd.uix.label import MDLabel, MDIcon
from kivymd.uix.textfield import MDTextField
from kivymd.uix.button import MDRaisedButton, MDFlatButton, MDIconButton
from kivymd.uix.toolbar import MDTopAppBar
from kivymd.uix.progressbar import MDProgressBar
from kivymd.uix.bottomnavigation import MDBottomNavigation, MDBottomNavigationItem
from kivymd.uix.dialog import MDDialog
from kivymd.uix.filemanager import MDFileManager
from kivymd.uix.fitimage import FitImage

if platform == "android":
    from android.permissions import request_permissions, Permission
    from android.storage import primary_external_storage_path

from auth_views import LoginScreen, RegisterScreen
from database import (
    obtener_datos_usuario_actual,
    guardar_resultado_documento,
    cerrar_sesion_actual,
    actualizar_perfil_usuario,
    eliminar_documento_historial,
    limpiar_historial_documentos
)
from processor import procesar_documento
from camera_ocr import abrir_camara, extraer_texto_de_frame, extraer_texto_de_archivo

TEAL = "#0D9488"
TEAL_DARK = (0.05, 0.45, 0.42, 1)
TEAL_SOFT = (0.85, 0.96, 0.94, 1)
AMBER = "#F59E0B"
AMBER_SOFT = (1.0, 0.95, 0.84, 1)
EMERALD = "#10B981"
EMERALD_SOFT = (0.86, 0.98, 0.92, 1)
ROSE = "#F43F5E"
ROSE_SOFT = (1.0, 0.90, 0.92, 1)

BG_LIGHT = (0.94, 0.96, 0.98, 1)
BG_DARK = (0.06, 0.09, 0.16, 1)
CARD_LIGHT = (1, 1, 1, 1)
CARD_DARK = (0.12, 0.16, 0.24, 1)

AVATARES_DISPONIBLES = [
    ("account-circle", "Clásico"),
    ("brain", "Mente"),
    ("rocket-launch", "Cohete"),
    ("school", "Académico"),
    ("owl", "Búho"),
    ("code-tags", "Dev")
]


def obtener_carpeta_avatares():
    """Devuelve la carpeta segura donde guardar fotos de perfil en Android o PC."""
    if platform == "android":
        app = MDApp.get_running_app()
        if app and app.user_data_dir:
            ruta = os.path.join(app.user_data_dir, "avatares_usuarios")
            os.makedirs(ruta, exist_ok=True)
            return ruta
    os.makedirs("avatares_usuarios", exist_ok=True)
    return "avatares_usuarios"


def solicitar_permisos_android():
    """Solicita permisos de cámara y almacenamiento en Android."""
    if platform == "android":
        try:
            permisos = [
                Permission.CAMERA,
                Permission.READ_EXTERNAL_STORAGE,
                Permission.WRITE_EXTERNAL_STORAGE,
            ]
            if hasattr(Permission, "READ_MEDIA_IMAGES"):
                permisos.append(Permission.READ_MEDIA_IMAGES)
            request_permissions(permisos)
        except Exception:
            pass


def seleccionar_archivo_dispositivo(titulo, filtros_tk, ext_kivy, callback_exito):
    """Abre el explorador nativo en escritorio o el selector nativo de Android (plyer)."""
    if platform != "android":
        try:
            import tkinter as tk
            from tkinter import filedialog
            root = tk.Tk()
            root.withdraw()
            root.attributes("-topmost", True)
            ruta = filedialog.askopenfilename(title=titulo, filetypes=filtros_tk)
            root.destroy()
            if ruta:
                callback_exito(ruta)
            return
        except Exception:
            pass

    def mostrar_aviso(titulo_dlg, mensaje):
        def _abrir(dt):
            MDDialog(title=titulo_dlg, text=str(mensaje)).open()
        Clock.schedule_once(_abrir, 0)

    def entregar_ruta(ruta_raw):
        if not ruta_raw:
            mostrar_aviso("Aviso", "No se recibió ningún archivo del selector.")
            return

        ruta_str = str(ruta_raw)

        # Si Android / HyperOS devuelve una URI content://, copiarla con Java InputStream
        if ruta_str.startswith("content://"):
            try:
                from jnius import autoclass
                PythonActivity = autoclass("org.kivy.android.PythonActivity")
                Uri = autoclass("android.net.Uri")
                context = PythonActivity.mActivity
                uri = Uri.parse(ruta_str)
                resolver = context.getContentResolver()
                stream = resolver.openInputStream(uri)
                if stream is None:
                    mostrar_aviso("Error PDF", "Android no permitió abrir el archivo (stream nulo).")
                    return

                app = MDApp.get_running_app()
                carpeta = app.user_data_dir if (app and app.user_data_dir) else os.getcwd()
                os.makedirs(carpeta, exist_ok=True)

                mime = (resolver.getType(uri) or "").lower()
                if "png" in mime:
                    ext = ".png"
                elif "jpeg" in mime or "jpg" in mime:
                    ext = ".jpg"
                elif "pdf" in mime:
                    ext = ".pdf"
                else:
                    ext = ".pdf" if "pdf" in ruta_str.lower() else ".png"

                destino = os.path.join(carpeta, f"documento_subido{ext}")

                # Lectura segura via Java ByteArrayOutputStream
                ByteArrayOutputStream = autoclass("java.io.ByteArrayOutputStream")
                FileOutputStream = autoclass("java.io.FileOutputStream")
                baos = ByteArrayOutputStream()
                while True:
                    b = stream.read()
                    if b == -1:
                        break
                    baos.write(b)
                stream.close()

                fos = FileOutputStream(destino)
                fos.write(baos.toByteArray())
                fos.flush()
                fos.close()

                ruta_str = destino
            except Exception as e:
                mostrar_aviso("Error copiando PDF", f"{e}\n\nURI: {ruta_str}")
                return

        if os.path.isfile(ruta_str):
            callback_exito(ruta_str)
        else:
            mostrar_aviso("Ruta no encontrada", f"No se pudo acceder a:\n{ruta_str}")

    try:
        from plyer import filechooser

        def al_seleccionar_android(seleccion):
            if seleccion:
                Clock.schedule_once(lambda dt: entregar_ruta(seleccion[0]), 0.1)

        filechooser.open_file(on_selection=al_seleccionar_android)
        return
    except Exception as e:
        mostrar_aviso("Error del selector", str(e))


def crear_badge_centrado(icono, color_icono, color_fondo, tamano_caja="46dp", tamano_icono="24sp", radio=14):
    """Crea un contenedor con el ícono centrado con precisión."""
    caja = MDCard(
        size_hint=(None, None),
        size=(tamano_caja, tamano_caja),
        radius=[radio],
        md_bg_color=color_fondo,
        elevation=0,
        pos_hint={"center_y": 0.5}
    )
    rel = MDRelativeLayout()
    ic = MDIcon(
        icon=icono,
        theme_text_color="Custom",
        text_color=color_icono,
        font_size=tamano_icono,
        adaptive_size=True,
        pos_hint={"center_x": 0.5, "center_y": 0.5}
    )
    rel.add_widget(ic)
    caja.add_widget(rel)
    return caja, ic


class AvatarUsuarioWidget(MDCard):
    """Muestra la foto subida por el usuario o el ícono elegido centrado."""
    def __init__(self, tamano="60dp", tamano_icono="36sp", radio=18, **kwargs):
        super().__init__(
            size_hint=(None, None),
            size=(tamano, tamano),
            radius=[radio],
            md_bg_color=TEAL_SOFT,
            elevation=0,
            pos_hint={"center_y": 0.5},
            **kwargs
        )
        self.rel = MDRelativeLayout()
        self.foto = FitImage(source="", opacity=0)
        self.icono = MDIcon(
            icon="account-circle",
            theme_text_color="Custom",
            text_color=TEAL,
            font_size=tamano_icono,
            adaptive_size=True,
            pos_hint={"center_x": 0.5, "center_y": 0.5}
        )
        self.rel.add_widget(self.foto)
        self.rel.add_widget(self.icono)
        self.add_widget(self.rel)

    def actualizar(self, icono_nombre, ruta_foto):
        if ruta_foto and os.path.exists(ruta_foto):
            self.foto.source = ruta_foto
            self.foto.reload()
            self.foto.opacity = 1
            self.icono.opacity = 0
        else:
            self.foto.source = ""
            self.foto.opacity = 0
            self.icono.icon = icono_nombre or "account-circle"
            self.icono.opacity = 1


def crear_vista_base(contenedor, titulo, volver_a=None, sm=None, accion_derecha=None):
    app = MDApp.get_running_app()
    es_oscuro = (app.theme_cls.theme_style == "Dark") if app else False
    contenedor.md_bg_color = BG_DARK if es_oscuro else BG_LIGHT

    layout = MDBoxLayout(orientation="vertical")
    btn_izq = [["arrow-left", lambda x: setattr(sm, "current", volver_a)]] if (volver_a and sm) else []
    btn_der = accion_derecha if accion_derecha else []

    toolbar = MDTopAppBar(
        title=titulo,
        elevation=1,
        md_bg_color=TEAL,
        left_action_items=btn_izq,
        right_action_items=btn_der
    )
    layout.add_widget(toolbar)

    body = MDBoxLayout(orientation="vertical", padding=[16, 12, 16, 12], spacing=12)
    layout.add_widget(body)
    contenedor.add_widget(layout)
    return body, toolbar


class MainTabsScreen(MDScreen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.cap = None
        self.camara_android = None
        self.evento_reloj = None
        self.ultimo_frame = None
        self.tarjetas_dinamicas = []
        self.fondos_pantallas = []
        self.dialogo_borrar = None

        self.nav = MDBottomNavigation(
            panel_color=CARD_LIGHT,
            selected_color_background=TEAL_SOFT,
            text_color_active=TEAL
        )

        # --- PESTAÑA 1: INICIO ---
        tab_home = MDBottomNavigationItem(name="tab_home", text="Inicio", icon="compass-outline")
        body_home, _ = crear_vista_base(tab_home, "DocuMind")
        self.fondos_pantallas.append(tab_home)

        hero = MDCard(
            orientation="horizontal",
            size_hint_y=None,
            height="94dp",
            padding=16,
            spacing=14,
            radius=[20],
            elevation=2,
            md_bg_color=TEAL_DARK
        )
        badge_hero, _ = crear_badge_centrado("brain", (1, 1, 1, 1), (1, 1, 1, 0.18), "52dp", "28sp", 16)
        hero.add_widget(badge_hero)

        textos = MDBoxLayout(orientation="vertical", pos_hint={"center_y": 0.5}, spacing=2)
        textos.add_widget(MDLabel(text="Estudio Inteligente", theme_text_color="Custom", text_color=(1, 1, 1, 1), font_style="H6", bold=True, size_hint_y=None, height="26dp"))
        textos.add_widget(MDLabel(text="Digitaliza apuntes, fotos o PDFs.", theme_text_color="Custom", text_color=(0.85, 0.96, 0.94, 1), font_style="Caption"))
        hero.add_widget(textos)
        body_home.add_widget(hero)

        fila_cabecera_docs = MDBoxLayout(orientation="horizontal", size_hint_y=None, height="32dp")
        fila_cabecera_docs.add_widget(MDLabel(
            text="Documentos Recientes",
            font_style="Subtitle1",
            bold=True,
            pos_hint={"center_y": 0.5}
        ))
        self.btn_limpiar_historial = MDFlatButton(
            text="Borrar todo",
            theme_text_color="Custom",
            text_color=ROSE,
            pos_hint={"center_y": 0.5},
            on_release=self.confirmar_vaciar_historial
        )
        fila_cabecera_docs.add_widget(self.btn_limpiar_historial)
        body_home.add_widget(fila_cabecera_docs)

        scroll = MDScrollView()
        self.lista_docs = MDBoxLayout(orientation="vertical", size_hint_y=None, spacing=10, padding=[2, 2, 2, 6])
        self.lista_docs.bind(minimum_height=self.lista_docs.setter("height"))
        scroll.add_widget(self.lista_docs)
        body_home.add_widget(scroll)

        body_home.add_widget(MDRaisedButton(
            text="NUEVO DOCUMENTO",
            icon="plus-circle-outline",
            size_hint_x=1,
            height="48dp",
            md_bg_color=AMBER,
            elevation=1,
            on_release=lambda x: self.nav.switch_tab("tab_scan")
        ))

        # --- PESTAÑA 2: ESCANEAR ---
        tab_scan = MDBottomNavigationItem(name="tab_scan", text="Escanear", icon="camera-iris")
        body_scan, _ = crear_vista_base(
            tab_scan,
            "Digitalizar Apunte",
            accion_derecha=[
                ["lightbulb-on-outline", self.cargar_demo],
                ["eraser", self.limpiar_campos_scan]
            ]
        )
        self.fondos_pantallas.append(tab_scan)

        self.scan_card = MDCard(
            orientation="vertical",
            padding=12,
            spacing=10,
            radius=[20],
            elevation=2,
            md_bg_color=CARD_LIGHT,
            size_hint_y=0.46
        )
        self.tarjetas_dinamicas.append(self.scan_card)

        self.visor_rel = MDRelativeLayout()
        visor_fondo = MDCard(radius=[16], elevation=0, md_bg_color=(0.08, 0.11, 0.17, 1))
        self.visor_rel.add_widget(visor_fondo)

        self.img_camara = Image(allow_stretch=True, keep_ratio=True, opacity=0)
        self.visor_rel.add_widget(self.img_camara)

        self.placeholder_cam = MDBoxLayout(
            orientation="vertical",
            spacing=6,
            adaptive_height=True,
            pos_hint={"center_x": 0.5, "center_y": 0.5},
            padding=[16, 0, 16, 0]
        )
        self.badge_cam, self.icono_visor_scan = crear_badge_centrado("file-document-outline", TEAL, (0.05, 0.58, 0.53, 0.18), "52dp", "28sp", 16)
        self.badge_cam.pos_hint = {"center_x": 0.5}
        self.placeholder_cam.add_widget(self.badge_cam)
        self.lbl_visor_titulo = MDLabel(
            text="Escáner de Cámara, Foto o PDF",
            font_style="Subtitle2",
            bold=True,
            halign="center",
            theme_text_color="Custom",
            text_color=(1, 1, 1, 1),
            size_hint_y=None,
            height="22dp"
        )
        self.placeholder_cam.add_widget(self.lbl_visor_titulo)
        self.lbl_visor_sub = MDLabel(
            text="Usa la cámara en vivo o sube una imagen / archivo PDF desde tu dispositivo",
            font_style="Caption",
            halign="center",
            theme_text_color="Custom",
            text_color=(0.72, 0.78, 0.86, 1),
            size_hint_y=None,
            height="32dp"
        )
        self.placeholder_cam.add_widget(self.lbl_visor_sub)
        self.visor_rel.add_widget(self.placeholder_cam)
        self.scan_card.add_widget(self.visor_rel)

        fila_cam = MDBoxLayout(orientation="horizontal", spacing=8, size_hint_y=None, height="40dp")
        self.btn_subir_archivo = MDRaisedButton(
            text="SUBIR FOTO / PDF",
            icon="file-upload-outline",
            size_hint_x=0.38,
            md_bg_color=TEAL,
            elevation=0,
            on_release=self.abrir_selector_documento
        )
        self.btn_toggle_cam = MDRaisedButton(
            text="CÁMARA",
            icon="camera",
            size_hint_x=0.31,
            md_bg_color=AMBER,
            elevation=0,
            on_release=self.alternar_camara
        )
        self.btn_capturar = MDRaisedButton(
            text="CAPTURAR",
            icon="text-recognition",
            size_hint_x=0.31,
            md_bg_color=EMERALD,
            elevation=0,
            disabled=True,
            on_release=self.capturar_y_procesar_ocr
        )
        fila_cam.add_widget(self.btn_subir_archivo)
        fila_cam.add_widget(self.btn_toggle_cam)
        fila_cam.add_widget(self.btn_capturar)
        self.scan_card.add_widget(fila_cam)
        body_scan.add_widget(self.scan_card)

        self.doc_editor_card = MDCard(
            orientation="vertical",
            padding=[14, 12, 14, 10],
            spacing=8,
            radius=[20],
            elevation=2,
            md_bg_color=CARD_LIGHT,
            size_hint_y=0.44
        )
        self.tarjetas_dinamicas.append(self.doc_editor_card)

        self.input_titulo = MDTextField(
            hint_text="Título del tema (ej. Redes de Computadoras)",
            icon_right="bookmark-outline",
            mode="rectangle",
            size_hint_y=None,
            height="48dp"
        )
        self.doc_editor_card.add_widget(self.input_titulo)

        self.input_texto = MDTextField(
            hint_text="Aquí aparecerá el texto del PDF, foto o cámara...",
            mode="rectangle",
            multiline=True,
            size_hint_y=1
        )
        self.input_texto.bind(text=self.actualizar_contador_texto)
        self.doc_editor_card.add_widget(self.input_texto)

        self.lbl_contador_texto = MDLabel(
            text="0 palabras • Listo para subir PDF, foto o escribir",
            font_style="Caption",
            theme_text_color="Secondary",
            halign="right",
            size_hint_y=None,
            height="18dp"
        )
        self.doc_editor_card.add_widget(self.lbl_contador_texto)
        body_scan.add_widget(self.doc_editor_card)

        body_scan.add_widget(MDRaisedButton(
            text="GENERAR RESUMEN Y TEST",
            icon="auto-fix",
            size_hint_x=1,
            size_hint_y=None,
            height="48dp",
            md_bg_color=TEAL,
            elevation=1,
            on_release=self.analizar_y_continuar
        ))

        # --- PESTAÑA 3: PERFIL CON BOTÓN DE TEMA CLARO / OSCURO ---
        tab_profile = MDBottomNavigationItem(name="tab_profile", text="Perfil", icon="account-circle-outline")
        body_prof, self.toolbar_perfil = crear_vista_base(
            tab_profile,
            "Mi Perfil",
            accion_derecha=[["weather-night", self.alternar_tema_oscuro]]
        )
        self.fondos_pantallas.append(tab_profile)

        self.user_card = MDCard(orientation="vertical", padding=16, spacing=10, radius=[20], elevation=2, md_bg_color=CARD_LIGHT, size_hint_y=None, height="142dp")
        self.tarjetas_dinamicas.append(self.user_card)

        fila_top_user = MDBoxLayout(orientation="horizontal", spacing=14)
        self.avatar_perfil_widget = AvatarUsuarioWidget(tamano="60dp", tamano_icono="36sp", radio=18)
        fila_top_user.add_widget(self.avatar_perfil_widget)

        u_info = MDBoxLayout(orientation="vertical", pos_hint={"center_y": 0.5}, spacing=2)
        self.lbl_nombre_usuario = MDLabel(text="Usuario", font_style="H6", bold=True, size_hint_y=None, height="26dp")
        self.lbl_apodo_usuario = MDLabel(text="@usuario", font_style="Subtitle2", bold=True, theme_text_color="Custom", text_color=AMBER, size_hint_y=None, height="20dp")
        self.lbl_correo_usuario = MDLabel(text="", font_style="Caption", theme_text_color="Secondary", size_hint_y=None, height="18dp")
        u_info.add_widget(self.lbl_nombre_usuario)
        u_info.add_widget(self.lbl_apodo_usuario)
        u_info.add_widget(self.lbl_correo_usuario)
        fila_top_user.add_widget(u_info)

        btn_edit_icon = MDIconButton(
            icon="pencil-outline",
            theme_text_color="Custom",
            text_color=TEAL,
            pos_hint={"center_y": 0.5},
            on_release=lambda x: setattr(self.manager, "current", "edit_profile")
        )
        fila_top_user.add_widget(btn_edit_icon)
        self.user_card.add_widget(fila_top_user)

        self.lbl_bio_usuario = MDLabel(text="\"Aprendiendo un documento a la vez.\"", font_style="Caption", theme_text_color="Secondary", italic=True)
        self.user_card.add_widget(self.lbl_bio_usuario)
        body_prof.add_widget(self.user_card)

        self.meta_card = MDCard(orientation="vertical", padding=16, spacing=10, radius=[18], elevation=2, md_bg_color=CARD_LIGHT, size_hint_y=None, height="88dp")
        self.tarjetas_dinamicas.append(self.meta_card)

        fila_meta = MDBoxLayout(orientation="horizontal")
        self.lbl_meta_titulo = MDLabel(text="Meta de Estudio: 0 / 3 docs", font_style="Subtitle2", bold=True)
        self.lbl_nivel = MDLabel(text="Nivel: Novato", font_style="Caption", bold=True, theme_text_color="Custom", text_color=TEAL, halign="right")
        fila_meta.add_widget(self.lbl_meta_titulo)
        fila_meta.add_widget(self.lbl_nivel)
        self.meta_card.add_widget(fila_meta)

        self.barra_meta = MDProgressBar(value=0, color=EMERALD, size_hint_y=None, height="8dp")
        self.meta_card.add_widget(self.barra_meta)
        body_prof.add_widget(self.meta_card)

        grid = MDGridLayout(cols=2, spacing=12, size_hint_y=0.38)

        self.m1 = MDCard(orientation="vertical", padding=14, spacing=4, radius=[18], elevation=2, md_bg_color=CARD_LIGHT)
        self.tarjetas_dinamicas.append(self.m1)
        badge_m1, _ = crear_badge_centrado("file-check-outline", TEAL, TEAL_SOFT, "44dp", "24sp", 14)
        badge_m1.pos_hint = {"center_x": 0.5}
        self.m1.add_widget(badge_m1)
        self.lbl_stat_docs = MDLabel(text="0", font_style="H5", bold=True, halign="center")
        self.m1.add_widget(self.lbl_stat_docs)
        self.m1.add_widget(MDLabel(text="Documentos", font_style="Caption", theme_text_color="Secondary", halign="center"))

        self.m2 = MDCard(orientation="vertical", padding=14, spacing=4, radius=[18], elevation=2, md_bg_color=CARD_LIGHT)
        self.tarjetas_dinamicas.append(self.m2)
        badge_m2, _ = crear_badge_centrado("target", EMERALD, EMERALD_SOFT, "44dp", "24sp", 14)
        badge_m2.pos_hint = {"center_x": 0.5}
        self.m2.add_widget(badge_m2)
        self.lbl_stat_score = MDLabel(text="0%", font_style="H5", bold=True, halign="center")
        self.m2.add_widget(self.lbl_stat_score)
        self.m2.add_widget(MDLabel(text="Comprensión", font_style="Caption", theme_text_color="Secondary", halign="center"))

        grid.add_widget(self.m1)
        grid.add_widget(self.m2)
        body_prof.add_widget(grid)

        body_prof.add_widget(MDFlatButton(
            text="CERRAR SESIÓN",
            theme_text_color="Custom",
            text_color=ROSE,
            pos_hint={"center_x": 0.5},
            size_hint_y=None,
            height="42dp",
            on_release=self.evento_cerrar_sesion
        ))

        self.nav.add_widget(tab_home)
        self.nav.add_widget(tab_scan)
        self.nav.add_widget(tab_profile)
        self.add_widget(self.nav)

    # --- SUBIR FOTO O PDF PARA LEER ---
    def abrir_selector_documento(self, *args):
        self.detener_camara()
        seleccionar_archivo_dispositivo(
            titulo="Selecciona una foto o documento PDF",
            filtros_tk=[
                ("Documentos e Imágenes", "*.pdf *.png *.jpg *.jpeg *.webp *.bmp"),
                ("Archivos PDF", "*.pdf"),
                ("Imágenes", "*.png *.jpg *.jpeg *.webp *.bmp")
            ],
            ext_kivy=[".pdf", ".png", ".jpg", ".jpeg", ".webp", ".bmp"],
            callback_exito=self.procesar_archivo_subido
        )

    def procesar_archivo_subido(self, ruta):
        try:
            nombre_archivo = os.path.basename(ruta)
            nombre_sin_ext, ext = os.path.splitext(nombre_archivo)

            self.lbl_visor_titulo.text = "Procesando archivo..."
            self.lbl_visor_sub.text = "Extrayendo texto, espera un momento."

            exito, resultado = extraer_texto_de_archivo(ruta)
            if exito:
                self.input_texto.error = False
                self.input_texto.text = resultado
                if not self.input_titulo.text.strip():
                    self.input_titulo.text = nombre_sin_ext.replace("_", " ").replace("-", " ").title()

                if ext.lower() == ".pdf":
                    self.img_camara.opacity = 0
                    self.placeholder_cam.opacity = 1
                    self.icono_visor_scan.icon = "file-pdf-box"
                    self.lbl_visor_titulo.text = f"PDF Cargado: {nombre_archivo}"
                    self.lbl_visor_sub.text = "Texto extraído correctamente. Revisa abajo y genera tu resumen."
                else:
                    self.placeholder_cam.opacity = 0
                    self.img_camara.source = ruta
                    self.img_camara.reload()
                    self.img_camara.opacity = 1
            else:
                self.input_texto.error = True
                self.input_texto.helper_text = str(resultado)
                MDDialog(
                    title="Aviso al leer archivo",
                    text=str(resultado),
                ).open()
        except Exception as e:
            self.input_texto.error = True
            self.input_texto.helper_text = f"Error: {e}"
            MDDialog(
                title="Error al procesar archivo",
                text=str(e),
            ).open()

    # --- ELIMINAR DOCUMENTOS DEL HISTORIAL ---
    def borrar_un_documento(self, indice_real):
        if eliminar_documento_historial(indice_real):
            self.actualizar_interfaz()

    def confirmar_vaciar_historial(self, *args):
        if self.dialogo_borrar:
            self.dialogo_borrar.dismiss()

        self.dialogo_borrar = MDDialog(
            title="¿Borrar todo el historial?",
            text="Se eliminarán todos los documentos escaneados y sus puntajes de tu cuenta.",
            buttons=[
                MDFlatButton(
                    text="CANCELAR",
                    theme_text_color="Custom",
                    text_color=TEAL,
                    on_release=lambda x: self.dialogo_borrar.dismiss()
                ),
                MDRaisedButton(
                    text="BORRAR TODO",
                    md_bg_color=ROSE,
                    on_release=self.ejecutar_vaciar_historial
                ),
            ],
        )
        self.dialogo_borrar.open()

    def ejecutar_vaciar_historial(self, *args):
        if self.dialogo_borrar:
            self.dialogo_borrar.dismiss()
        if limpiar_historial_documentos():
            self.actualizar_interfaz()

    # --- CAMBIO DE TEMA CLARO / OSCURO ---
    def alternar_tema_oscuro(self, *args):
        app = MDApp.get_running_app()
        if app.theme_cls.theme_style == "Light":
            app.theme_cls.theme_style = "Dark"
            self.toolbar_perfil.right_action_items = [["white-balance-sunny", self.alternar_tema_oscuro]]
        else:
            app.theme_cls.theme_style = "Light"
            self.toolbar_perfil.right_action_items = [["weather-night", self.alternar_tema_oscuro]]

        self.aplicar_colores_tema()
        self.actualizar_interfaz()

    def aplicar_colores_tema(self):
        app = MDApp.get_running_app()
        es_oscuro = (app.theme_cls.theme_style == "Dark")
        bg = BG_DARK if es_oscuro else BG_LIGHT
        card_bg = CARD_DARK if es_oscuro else CARD_LIGHT

        for pantalla in self.fondos_pantallas:
            pantalla.md_bg_color = bg

        for tarjeta in self.tarjetas_dinamicas:
            tarjeta.md_bg_color = card_bg

        self.nav.panel_color = card_bg

    # --- LÓGICA DE CÁMARA INTEGRADA EN KIVY (ANDROID NATIVO + PC OPENCV) ---
    def alternar_camara(self, *args):
        solicitar_permisos_android()

        # Modo Android: usa el widget nativo Camera de Kivy
        if platform == "android":
            if self.camara_android is None:
                try:
                    self.camara_android = Camera(play=True, resolution=(640, 480))
                    self.visor_rel.add_widget(self.camara_android)
                    self.input_texto.error = False
                    self.placeholder_cam.opacity = 0
                    self.img_camara.opacity = 0
                    self.btn_toggle_cam.text = "APAGAR"
                    self.btn_toggle_cam.md_bg_color = ROSE
                    self.btn_capturar.disabled = False
                except Exception:
                    self.camara_android = None
                    self.input_texto.error = True
                    self.input_texto.helper_text = "No se pudo abrir la cámara en Android. Verifica los permisos."
            else:
                self.detener_camara()
            return

        # Modo PC: usa OpenCV
        if self.cap is None:
            self.cap = abrir_camara()
            if not self.cap or not self.cap.isOpened():
                self.cap = None
                self.input_texto.error = True
                self.input_texto.helper_text = "Cámara no disponible. Usa 'Subir Foto / PDF'."
                return

            self.input_texto.error = False
            self.placeholder_cam.opacity = 0
            self.img_camara.source = ""
            self.img_camara.opacity = 1
            self.btn_toggle_cam.text = "APAGAR"
            self.btn_toggle_cam.md_bg_color = ROSE
            self.btn_capturar.disabled = False
            self.evento_reloj = Clock.schedule_interval(self.actualizar_frame_camara, 1.0 / 24.0)
        else:
            self.detener_camara()

    def actualizar_frame_camara(self, dt):
        if cv2 is not None and self.cap and self.cap.isOpened():
            ret, frame = self.cap.read()
            if ret:
                self.ultimo_frame = frame
                frame_volteado = cv2.flip(frame, 0)
                buffer = frame_volteado.tobytes()
                textura = Texture.create(size=(frame.shape[1], frame.shape[0]), colorfmt="bgr")
                textura.blit_buffer(buffer, colorfmt="bgr", bufferfmt="ubyte")
                self.img_camara.texture = textura

    def capturar_y_procesar_ocr(self, *args):
        def _procesar_en_segundo_plano(ruta_img=None, frame_cv=None):
            if ruta_img is not None:
                exito, resultado = extraer_texto_de_archivo(ruta_img)
            else:
                exito, resultado = extraer_texto_de_frame(frame_cv)

            def _actualizar_ui(dt):
                if exito:
                    self.input_texto.error = False
                    self.input_texto.text = resultado
                    self.lbl_visor_titulo.text = "Texto extraído"
                    self.lbl_visor_sub.text = "Revisa el texto abajo y genera tu resumen."
                else:
                    self.input_texto.error = True
                    self.input_texto.helper_text = str(resultado)
                    self.lbl_visor_titulo.text = "No se pudo leer el texto"
                    self.lbl_visor_sub.text = str(resultado)
                    MDDialog(
                        title="Aviso de escaneo OCR",
                        text=str(resultado),
                    ).open()

            Clock.schedule_once(_actualizar_ui, 0)

        if platform == "android" and self.camara_android is not None:
            app = MDApp.get_running_app()
            carpeta = app.user_data_dir if (app and app.user_data_dir) else os.getcwd()
            os.makedirs(carpeta, exist_ok=True)
            ruta_captura = os.path.join(carpeta, "captura_temp.png")
            try:
                self.camara_android.export_to_png(ruta_captura)
            except Exception as e:
                self.detener_camara()
                self.input_texto.error = True
                self.input_texto.helper_text = f"No se pudo capturar: {e}"
                return

            self.detener_camara()

            if os.path.exists(ruta_captura):
                self.placeholder_cam.opacity = 0
                self.img_camara.source = ruta_captura
                self.img_camara.reload()
                self.img_camara.opacity = 1

            self.lbl_visor_titulo.text = "Leyendo texto de la foto..."
            self.lbl_visor_sub.text = "Procesando con OCR, espera unos segundos."
            threading.Thread(
                target=_procesar_en_segundo_plano,
                kwargs={"ruta_img": ruta_captura},
                daemon=True
            ).start()
        else:
            if self.ultimo_frame is None:
                return
            frame_a_leer = self.ultimo_frame.copy()
            self.detener_camara()
            self.lbl_visor_titulo.text = "Leyendo texto..."
            threading.Thread(
                target=_procesar_en_segundo_plano,
                kwargs={"frame_cv": frame_a_leer},
                daemon=True
            ).start()

    def detener_camara(self):
        if self.evento_reloj:
            self.evento_reloj.cancel()
            self.evento_reloj = None
        if self.cap:
            self.cap.release()
            self.cap = None
        if self.camara_android is not None:
            self.camara_android.play = False
            if self.camara_android.parent:
                self.visor_rel.remove_widget(self.camara_android)
            self.camara_android = None
        self.ultimo_frame = None
        self.img_camara.texture = None
        self.img_camara.opacity = 0
        self.placeholder_cam.opacity = 1
        self.btn_toggle_cam.text = "CÁMARA"
        self.btn_toggle_cam.md_bg_color = AMBER
        self.btn_capturar.disabled = True

    def actualizar_contador_texto(self, instancia, valor):
        palabras = len(valor.strip().split()) if valor.strip() else 0
        if palabras == 0:
            self.lbl_contador_texto.text = "0 palabras • Listo para subir PDF, foto o escribir"
        elif palabras == 1:
            self.lbl_contador_texto.text = "1 palabra detectada"
        else:
            self.lbl_contador_texto.text = f"{palabras} palabras detectadas"

    def limpiar_campos_scan(self, *args):
        self.detener_camara()
        self.input_titulo.text = ""
        self.input_texto.text = ""
        self.input_texto.error = False
        self.img_camara.source = ""
        self.img_camara.opacity = 0
        self.placeholder_cam.opacity = 1
        self.icono_visor_scan.icon = "file-document-outline"
        self.lbl_visor_titulo.text = "Escáner de Cámara, Foto o PDF"
        self.lbl_visor_sub.text = "Usa la cámara en vivo o sube una imagen / archivo PDF desde tu dispositivo"

    def on_pre_leave(self):
        self.detener_camara()

    # --- LÓGICA GENERAL DE LA VISTA ---
    def on_pre_enter(self):
        solicitar_permisos_android()
        self.aplicar_colores_tema()
        self.actualizar_interfaz()

    def actualizar_interfaz(self):
        app = MDApp.get_running_app()
        es_oscuro = (app.theme_cls.theme_style == "Dark")
        card_bg = CARD_DARK if es_oscuro else CARD_LIGHT

        email, usuario = obtener_datos_usuario_actual()
        if not usuario:
            return

        self.lbl_nombre_usuario.text = usuario["nombre"]
        self.lbl_apodo_usuario.text = usuario.get("apodo", "@" + email.split("@")[0])
        self.lbl_correo_usuario.text = email
        self.avatar_perfil_widget.actualizar(
            usuario.get("avatar", "account-circle"),
            usuario.get("foto_perfil", "")
        )
        self.lbl_bio_usuario.text = f"\"{usuario.get('bio', 'Aprendiendo un documento a la vez.')}\""

        docs = usuario.get("documentos", [])
        total_docs = len(docs)
        self.lbl_stat_docs.text = str(total_docs)

        self.btn_limpiar_historial.opacity = 1 if total_docs > 0 else 0
        self.btn_limpiar_historial.disabled = (total_docs == 0)

        meta = usuario.get("meta_diaria", 3)
        self.lbl_meta_titulo.text = f"Meta de Estudio: {total_docs} / {meta} docs"
        progreso_pct = min(100, int((total_docs / max(1, meta)) * 100))
        self.barra_meta.value = progreso_pct

        if total_docs >= 10:
            self.lbl_nivel.text = "Nivel: Maestro"
        elif total_docs >= 5:
            self.lbl_nivel.text = "Nivel: Avanzado"
        elif total_docs >= 1:
            self.lbl_nivel.text = "Nivel: Aprendiz"
        else:
            self.lbl_nivel.text = "Nivel: Novato"

        if docs:
            promedio = int(sum((d["aciertos"] / 3) * 100 for d in docs) / total_docs)
            self.lbl_stat_score.text = f"{promedio}%"
        else:
            self.lbl_stat_score.text = "0%"

        self.lista_docs.clear_widgets()
        if not docs:
            vacio_card = MDCard(orientation="vertical", size_hint_y=None, height="170dp", padding=20, spacing=8, radius=[18], elevation=1, md_bg_color=card_bg)
            vacio_badge, _ = crear_badge_centrado("folder-open-outline", TEAL, TEAL_SOFT, "52dp", "28sp", 16)
            vacio_badge.pos_hint = {"center_x": 0.5}
            vacio_card.add_widget(vacio_badge)
            vacio_card.add_widget(MDLabel(text="Aún no tienes documentos analizados", font_style="Subtitle2", bold=True, halign="center"))
            vacio_card.add_widget(MDLabel(text="Toca el botón ámbar de abajo para comenzar", font_style="Caption", theme_text_color="Secondary", halign="center"))
            self.lista_docs.add_widget(vacio_card)
        else:
            for indice_real in range(len(docs) - 1, -1, -1):
                doc = docs[indice_real]
                card = MDCard(orientation="horizontal", size_hint_y=None, height="74dp", padding=[14, 10, 8, 10], spacing=12, radius=[16], elevation=1, md_bg_color=card_bg)
                aprobado = doc["aciertos"] >= 2
                badge, _ = crear_badge_centrado(
                    "check-decagram",
                    EMERALD if aprobado else AMBER,
                    EMERALD_SOFT if aprobado else AMBER_SOFT,
                    "44dp",
                    "24sp",
                    12
                )
                card.add_widget(badge)

                info = MDBoxLayout(orientation="vertical", pos_hint={"center_y": 0.5}, spacing=2)
                info.add_widget(MDLabel(text=doc["titulo"], font_style="Subtitle2", bold=True))
                info.add_widget(MDLabel(text=f"Comprensión: {doc['aciertos']}/3 aciertos", font_style="Caption", theme_text_color="Secondary"))
                card.add_widget(info)

                btn_borrar_doc = MDIconButton(
                    icon="trash-can-outline",
                    theme_text_color="Custom",
                    text_color=ROSE,
                    pos_hint={"center_y": 0.5},
                    on_release=lambda x, idx=indice_real: self.borrar_un_documento(idx)
                )
                card.add_widget(btn_borrar_doc)

                self.lista_docs.add_widget(card)

    def cargar_demo(self, *args):
        self.input_titulo.text = "Arquitectura de Software"
        self.input_texto.text = (
            "La arquitectura de software define la estructura fundamental de un sistema complejo. "
            "El patrón Modelo Vista Controlador separa la interfaz gráfica de la lógica de negocio. "
            "La modularidad permite mantener y escalar cada componente de forma independiente."
        )

    def analizar_y_continuar(self, *args):
        texto = self.input_texto.text.strip()
        if len(texto) < 15:
            self.input_texto.error = True
            self.input_texto.helper_text = "Sube un PDF/foto o escribe al menos una oración para analizar"
            return

        self.detener_camara()
        self.input_texto.error = False
        app = MDApp.get_running_app()
        app.documento_en_curso = procesar_documento(self.input_titulo.text.strip(), texto)

        self.limpiar_campos_scan()
        self.manager.current = "summary"

    def evento_cerrar_sesion(self, *args):
        self.detener_camara()
        cerrar_sesion_actual()
        self.manager.current = "login"


# ==========================================
# PANTALLA: EDITAR PERFIL (CON FOTO DESDE DISPOSITIVO)
# ==========================================
class EditProfileScreen(MDScreen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.avatar_seleccionado = "account-circle"
        self.foto_perfil_ruta = ""
        self.meta_seleccionada = 3
        self.botones_avatar = {}
        self.botones_meta = {}

        body, _ = crear_vista_base(self, "Editar Perfil", volver_a="main", sm=self.manager)

        self.avatar_card = MDCard(
            orientation="vertical",
            padding=[16, 14, 16, 12],
            spacing=8,
            radius=[20],
            elevation=2,
            md_bg_color=CARD_LIGHT,
            size_hint_y=None,
            height="205dp"
        )

        self.preview_avatar_widget = AvatarUsuarioWidget(tamano="68dp", tamano_icono="40sp", radio=20)
        self.preview_avatar_widget.pos_hint = {"center_x": 0.5}
        self.avatar_card.add_widget(self.preview_avatar_widget)

        self.fila_foto_btns = MDBoxLayout(
            orientation="horizontal",
            spacing=10,
            size_hint=(None, None),
            height="36dp",
            pos_hint={"center_x": 0.5}
        )
        self.fila_foto_btns.bind(minimum_width=self.fila_foto_btns.setter("width"))

        self.btn_subir_foto = MDRaisedButton(
            text="SUBIR FOTO",
            icon="image-plus",
            md_bg_color=TEAL,
            elevation=0,
            pos_hint={"center_y": 0.5},
            on_release=self.subir_foto_perfil
        )
        self.btn_quitar_foto = MDFlatButton(
            text="Usar ícono",
            theme_text_color="Custom",
            text_color=ROSE,
            pos_hint={"center_y": 0.5},
            on_release=self.quitar_foto_perfil
        )
        self.fila_foto_btns.add_widget(self.btn_subir_foto)
        self.avatar_card.add_widget(self.fila_foto_btns)

        self.avatar_card.add_widget(MDLabel(
            text="O elige un ícono:",
            font_style="Caption",
            theme_text_color="Secondary",
            halign="center",
            size_hint_y=None,
            height="16dp"
        ))

        fila_avatares = MDBoxLayout(
            orientation="horizontal",
            spacing=6,
            size_hint=(None, None),
            height="40dp",
            pos_hint={"center_x": 0.5}
        )
        fila_avatares.bind(minimum_width=fila_avatares.setter("width"))
        for icono_nombre, _ in AVATARES_DISPONIBLES:
            btn = MDIconButton(
                icon=icono_nombre,
                theme_text_color="Custom",
                text_color=TEAL,
                pos_hint={"center_y": 0.5},
                on_release=lambda x, ic=icono_nombre: self.seleccionar_avatar(ic)
            )
            self.botones_avatar[icono_nombre] = btn
            fila_avatares.add_widget(btn)
        self.avatar_card.add_widget(fila_avatares)
        body.add_widget(self.avatar_card)

        self.form_card = MDCard(
            orientation="vertical",
            padding=16,
            spacing=10,
            radius=[20],
            elevation=2,
            md_bg_color=CARD_LIGHT,
            size_hint_y=None,
            height="250dp"
        )
        self.edit_nombre = MDTextField(hint_text="Nombre completo", icon_right="account-outline", mode="rectangle", size_hint_y=None, height="48dp")
        self.edit_apodo = MDTextField(hint_text="Apodo (ej. @elias_dev)", icon_right="at", mode="rectangle", size_hint_y=None, height="48dp")
        self.edit_bio = MDTextField(hint_text="Frase o estado de estudio", icon_right="text-short", mode="rectangle", size_hint_y=None, height="48dp")

        fila_meta = MDBoxLayout(orientation="horizontal", spacing=8, size_hint_y=None, height="38dp")
        fila_meta.add_widget(MDLabel(text="Meta de docs:", font_style="Subtitle2", size_hint_x=0.45))
        for cantidad in [1, 3, 5]:
            btn_m = MDRaisedButton(
                text=f"{cantidad} docs",
                size_hint_x=0.18,
                elevation=0,
                md_bg_color=TEAL if cantidad == 3 else (0.85, 0.87, 0.92, 1),
                on_release=lambda x, c=cantidad: self.seleccionar_meta(c)
            )
            self.botones_meta[cantidad] = btn_m
            fila_meta.add_widget(btn_m)

        self.form_card.add_widget(self.edit_nombre)
        self.form_card.add_widget(self.edit_apodo)
        self.form_card.add_widget(self.edit_bio)
        self.form_card.add_widget(fila_meta)
        body.add_widget(self.form_card)

        body.add_widget(MDRaisedButton(
            text="GUARDAR CAMBIOS",
            icon="content-save",
            size_hint_x=1,
            height="48dp",
            md_bg_color=EMERALD,
            elevation=1,
            on_release=self.guardar_cambios
        ))

    def on_pre_enter(self):
        app = MDApp.get_running_app()
        es_oscuro = (app.theme_cls.theme_style == "Dark")
        self.md_bg_color = BG_DARK if es_oscuro else BG_LIGHT
        card_bg = CARD_DARK if es_oscuro else CARD_LIGHT
        self.avatar_card.md_bg_color = card_bg
        self.form_card.md_bg_color = card_bg

        email, usuario = obtener_datos_usuario_actual()
        if not usuario:
            return
        self.edit_nombre.text = usuario.get("nombre", "")
        self.edit_apodo.text = usuario.get("apodo", "@" + email.split("@")[0])
        self.edit_bio.text = usuario.get("bio", "Aprendiendo un documento a la vez.")
        self.avatar_seleccionado = usuario.get("avatar", "account-circle")
        self.foto_perfil_ruta = usuario.get("foto_perfil", "")

        self.refrescar_preview_avatar()
        self.seleccionar_meta(usuario.get("meta_diaria", 3))

    def refrescar_preview_avatar(self):
        self.preview_avatar_widget.actualizar(self.avatar_seleccionado, self.foto_perfil_ruta)
        tiene_foto = bool(self.foto_perfil_ruta and os.path.exists(self.foto_perfil_ruta))

        if tiene_foto and self.btn_quitar_foto.parent is None:
            self.fila_foto_btns.add_widget(self.btn_quitar_foto)
        elif not tiene_foto and self.btn_quitar_foto.parent is not None:
            self.fila_foto_btns.remove_widget(self.btn_quitar_foto)

        for ic, btn in self.botones_avatar.items():
            btn.text_color = AMBER if (not tiene_foto and ic == self.avatar_seleccionado) else TEAL

    def subir_foto_perfil(self, *args):
        seleccionar_archivo_dispositivo(
            titulo="Selecciona tu foto de perfil",
            filtros_tk=[("Imágenes", "*.png *.jpg *.jpeg *.webp *.bmp")],
            ext_kivy=[".png", ".jpg", ".jpeg", ".webp", ".bmp"],
            callback_exito=self.guardar_copia_foto_perfil
        )

    def guardar_copia_foto_perfil(self, ruta_origen):
        email, _ = obtener_datos_usuario_actual()
        if not email:
            return
        carpeta = obtener_carpeta_avatares()
        ext = os.path.splitext(ruta_origen)[1].lower() or ".png"
        nombre_seguro = email.replace("@", "_").replace(".", "_") + ext
        ruta_destino = os.path.join(carpeta, nombre_seguro)
        try:
            shutil.copy2(ruta_origen, ruta_destino)
            self.foto_perfil_ruta = ruta_destino
            self.refrescar_preview_avatar()
        except OSError:
            pass

    def quitar_foto_perfil(self, *args):
        self.foto_perfil_ruta = ""
        self.refrescar_preview_avatar()

    def seleccionar_avatar(self, icono_nombre):
        self.avatar_seleccionado = icono_nombre
        self.foto_perfil_ruta = ""
        self.refrescar_preview_avatar()

    def seleccionar_meta(self, cantidad):
        self.meta_seleccionada = cantidad
        for c, btn in self.botones_meta.items():
            btn.md_bg_color = AMBER if c == cantidad else (0.75, 0.78, 0.85, 1)

    def guardar_cambios(self, *args):
        actualizar_perfil_usuario(
            nombre=self.edit_nombre.text,
            apodo=self.edit_apodo.text,
            avatar=self.avatar_seleccionado,
            bio=self.edit_bio.text,
            meta_diaria=self.meta_seleccionada,
            foto_perfil=self.foto_perfil_ruta
        )
        self.manager.current = "main"


# ==========================================
# PANTALLA: RESUMEN INTELIGENTE
# ==========================================
class SummaryScreen(MDScreen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        body, _ = crear_vista_base(self, "Resumen Inteligente", volver_a="main", sm=self.manager)
        self.card_resumen = MDCard(orientation="vertical", padding=20, spacing=14, radius=[20], elevation=2, md_bg_color=CARD_LIGHT)

        header_res = MDBoxLayout(orientation="horizontal", size_hint_y=None, height="42dp", spacing=12)
        badge_res, _ = crear_badge_centrado("text-box-check-outline", TEAL, TEAL_SOFT, "40dp", "22sp", 12)
        header_res.add_widget(badge_res)

        self.lbl_titulo_doc = MDLabel(text="Puntos Clave", font_style="H6", bold=True, theme_text_color="Custom", text_color=TEAL, pos_hint={"center_y": 0.5})
        header_res.add_widget(self.lbl_titulo_doc)
        self.card_resumen.add_widget(header_res)

        scroll_res = MDScrollView()
        self.lbl_resumen = MDLabel(text="", font_style="Body1", size_hint_y=None)
        self.lbl_resumen.bind(texture_size=self.lbl_resumen.setter("size"))
        scroll_res.add_widget(self.lbl_resumen)
        self.card_resumen.add_widget(scroll_res)

        body.add_widget(self.card_resumen)
        body.add_widget(MDRaisedButton(
            text="INICIAR TEST DE COMPRENSIÓN",
            icon="help-circle-outline",
            size_hint_x=1,
            height="50dp",
            md_bg_color=AMBER,
            elevation=1,
            on_release=lambda x: setattr(self.manager, "current", "quiz")
        ))

    def on_pre_enter(self):
        app = MDApp.get_running_app()
        es_oscuro = (app.theme_cls.theme_style == "Dark")
        self.md_bg_color = BG_DARK if es_oscuro else BG_LIGHT
        self.card_resumen.md_bg_color = CARD_DARK if es_oscuro else CARD_LIGHT

        doc = getattr(app, "documento_en_curso", None)
        if doc:
            self.lbl_titulo_doc.text = doc["titulo"]
            self.lbl_resumen.text = doc["resumen"]


# ==========================================
# PANTALLA: TEST DE COMPRENSIÓN
# ==========================================
class QuizScreen(MDScreen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.indice = 0
        self.aciertos = 0
        self.preguntas = []
        self.historial_respuestas = []

        body, _ = crear_vista_base(self, "Test de Comprensión", volver_a="summary", sm=self.manager)

        self.lbl_progreso = MDLabel(
            text="Pregunta 1 de 3",
            font_style="Subtitle2",
            bold=True,
            theme_text_color="Custom",
            text_color=TEAL,
            size_hint_y=None,
            height="24dp"
        )
        body.add_widget(self.lbl_progreso)

        self.q_card = MDCard(
            orientation="vertical",
            padding=20,
            radius=[20],
            elevation=2,
            md_bg_color=CARD_LIGHT,
            size_hint_y=0.34
        )
        self.lbl_pregunta = MDLabel(text="", font_style="H6", bold=True, halign="center")
        self.q_card.add_widget(self.lbl_pregunta)
        body.add_widget(self.q_card)

        self.botones_opciones = []
        for _ in range(3):
            opcion_card = MDCard(
                orientation="vertical",
                size_hint_x=1,
                size_hint_y=None,
                height="62dp",
                padding=[16, 8, 16, 8],
                radius=[16],
                elevation=2,
                md_bg_color=TEAL,
                ripple_behavior=True
            )
            lbl_opcion = MDLabel(
                text="",
                font_style="Body2",
                bold=True,
                halign="center",
                valign="center",
                theme_text_color="Custom",
                text_color=(1, 1, 1, 1)
            )
            opcion_card.add_widget(lbl_opcion)
            opcion_card.lbl_opcion = lbl_opcion
            opcion_card.bind(on_release=self.verificar_respuesta)

            self.botones_opciones.append(opcion_card)
            body.add_widget(opcion_card)

    def on_pre_enter(self):
        app = MDApp.get_running_app()
        es_oscuro = (app.theme_cls.theme_style == "Dark")
        self.md_bg_color = BG_DARK if es_oscuro else BG_LIGHT
        self.q_card.md_bg_color = CARD_DARK if es_oscuro else CARD_LIGHT

        doc = getattr(app, "documento_en_curso", None)
        if doc:
            self.preguntas = doc["preguntas"]
            self.indice = 0
            self.aciertos = 0
            self.historial_respuestas = []
            self.mostrar_pregunta()

    def mostrar_pregunta(self):
        actual = self.preguntas[self.indice]
        self.lbl_progreso.text = f"Pregunta {self.indice + 1} de {len(self.preguntas)}  •  Aciertos: {self.aciertos}"
        self.lbl_pregunta.text = actual["pregunta"]

        for i, tarjeta in enumerate(self.botones_opciones):
            tarjeta.lbl_opcion.text = actual["opciones"][i]
            tarjeta.md_bg_color = TEAL

    def verificar_respuesta(self, tarjeta_presionada):
        pregunta_actual = self.preguntas[self.indice]
        elegida = tarjeta_presionada.lbl_opcion.text
        correcta = pregunta_actual["correcta"]
        es_correcta = (elegida == correcta)

        if es_correcta:
            self.aciertos += 1

        self.historial_respuestas.append({
            "pregunta": pregunta_actual["pregunta"],
            "elegida": elegida,
            "correcta": correcta,
            "es_correcta": es_correcta
        })

        self.indice += 1
        if self.indice < len(self.preguntas):
            self.mostrar_pregunta()
        else:
            app = MDApp.get_running_app()
            guardar_resultado_documento(app.documento_en_curso["titulo"], self.aciertos)
            app.ultimo_resultado_test = {
                "titulo": app.documento_en_curso["titulo"],
                "aciertos": self.aciertos,
                "total": len(self.preguntas),
                "detalles": self.historial_respuestas
            }
            self.manager.current = "results"


# ==========================================
# PANTALLA: RESULTADOS Y ERRORES DEL TEST
# ==========================================
class ResultsScreen(MDScreen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        body, _ = crear_vista_base(self, "Resultados del Test")

        self.resumen_card = MDCard(orientation="horizontal", size_hint_y=None, height="88dp", padding=16, spacing=14, radius=[20], elevation=2, md_bg_color=CARD_LIGHT)
        self.badge_res, self.icono_resultado = crear_badge_centrado("trophy", EMERALD, EMERALD_SOFT, "54dp", "30sp", 16)
        self.resumen_card.add_widget(self.badge_res)

        info_score = MDBoxLayout(orientation="vertical", pos_hint={"center_y": 0.5}, spacing=2)
        self.lbl_puntaje = MDLabel(text="Puntaje: 0/3", font_style="H6", bold=True, size_hint_y=None, height="26dp")
        self.lbl_mensaje = MDLabel(text="", font_style="Caption", theme_text_color="Secondary")
        info_score.add_widget(self.lbl_puntaje)
        info_score.add_widget(self.lbl_mensaje)
        self.resumen_card.add_widget(info_score)
        body.add_widget(self.resumen_card)

        body.add_widget(MDLabel(text="Revisión de Respuestas:", font_style="Subtitle2", bold=True, size_hint_y=None, height="24dp"))

        scroll = MDScrollView()
        self.contenedor_detalles = MDBoxLayout(orientation="vertical", size_hint_y=None, spacing=12, padding=[2, 2, 2, 6])
        self.contenedor_detalles.bind(minimum_height=self.contenedor_detalles.setter("height"))
        scroll.add_widget(self.contenedor_detalles)
        body.add_widget(scroll)

        body.add_widget(MDRaisedButton(
            text="VOLVER AL INICIO",
            icon="home",
            size_hint_x=1,
            size_hint_y=None,
            height="48dp",
            md_bg_color=TEAL,
            elevation=1,
            on_release=lambda x: setattr(self.manager, "current", "main")
        ))

    def on_pre_enter(self):
        app = MDApp.get_running_app()
        es_oscuro = (app.theme_cls.theme_style == "Dark")
        self.md_bg_color = BG_DARK if es_oscuro else BG_LIGHT
        card_bg = CARD_DARK if es_oscuro else CARD_LIGHT
        self.resumen_card.md_bg_color = card_bg

        res = getattr(app, "ultimo_resultado_test", None)
        if not res:
            return

        aciertos = res["aciertos"]
        total = res["total"]
        self.lbl_puntaje.text = f"Puntaje Final: {aciertos} de {total}"

        if aciertos == total:
            self.icono_resultado.icon = "trophy"
            self.icono_resultado.text_color = EMERALD
            self.badge_res.md_bg_color = EMERALD_SOFT
            self.lbl_mensaje.text = "¡Excelente! No tuviste ningún error."
        elif aciertos > 0:
            self.icono_resultado.icon = "alert-circle-outline"
            self.icono_resultado.text_color = AMBER
            self.badge_res.md_bg_color = AMBER_SOFT
            self.lbl_mensaje.text = "Revisa abajo en qué preguntas te equivocaste."
        else:
            self.icono_resultado.icon = "close-circle-outline"
            self.icono_resultado.text_color = ROSE
            self.badge_res.md_bg_color = ROSE_SOFT
            self.lbl_mensaje.text = "Repasa el resumen e inténtalo de nuevo."

        self.contenedor_detalles.clear_widgets()

        for i, item in enumerate(res["detalles"], start=1):
            card = MDCard(
                orientation="vertical",
                size_hint_y=None,
                height="140dp" if not item["es_correcta"] else "108dp",
                padding=14,
                spacing=6,
                radius=[16],
                elevation=1,
                md_bg_color=card_bg
            )

            fila_estado = MDBoxLayout(orientation="horizontal", size_hint_y=None, height="24dp", spacing=6)
            icono = "check-circle" if item["es_correcta"] else "close-circle"
            color = EMERALD if item["es_correcta"] else ROSE
            estado_texto = f"Pregunta {i} • Correcta" if item["es_correcta"] else f"Pregunta {i} • Te equivocaste"

            fila_estado.add_widget(MDIcon(icon=icono, theme_text_color="Custom", text_color=color, font_size="20sp", size_hint_x=None, width="24dp"))
            fila_estado.add_widget(MDLabel(text=estado_texto, font_style="Subtitle2", bold=True, theme_text_color="Custom", text_color=color))
            card.add_widget(fila_estado)

            card.add_widget(MDLabel(text=item["pregunta"], font_style="Caption", theme_text_color="Secondary"))

            card.add_widget(MDLabel(
                text=f"Tu respuesta: {item['elegida']}",
                font_style="Body2",
                bold=True,
                theme_text_color="Custom",
                text_color=EMERALD if item["es_correcta"] else ROSE
            ))

            if not item["es_correcta"]:
                card.add_widget(MDLabel(
                    text=f"Respuesta correcta: {item['correcta']}",
                    font_style="Body2",
                    bold=True,
                    theme_text_color="Custom",
                    text_color=EMERALD
                ))

            self.contenedor_detalles.add_widget(card)


class DocuMindApp(MDApp):
    def build(self):
        self.theme_cls.primary_palette = "Teal"
        self.theme_cls.theme_style = "Light"
        self.documento_en_curso = None
        self.ultimo_resultado_test = None

        solicitar_permisos_android()

        sm = MDScreenManager()
        sm.add_widget(LoginScreen(name="login"))
        sm.add_widget(RegisterScreen(name="register"))
        sm.add_widget(MainTabsScreen(name="main"))
        sm.add_widget(EditProfileScreen(name="edit_profile"))
        sm.add_widget(SummaryScreen(name="summary"))
        sm.add_widget(QuizScreen(name="quiz"))
        sm.add_widget(ResultsScreen(name="results"))

        sm.current = "login"
        return sm

    def on_stop(self):
        main_screen = self.root.get_screen("main")
        main_screen.detener_camara()


if __name__ == "__main__":
    DocuMindApp().run()
