from kivymd.uix.screen import MDScreen
from kivymd.uix.boxlayout import MDBoxLayout
from kivymd.uix.relativelayout import MDRelativeLayout
from kivymd.uix.scrollview import MDScrollView
from kivymd.uix.card import MDCard
from kivymd.uix.label import MDLabel, MDIcon
from kivymd.uix.textfield import MDTextField
from kivymd.uix.button import MDRaisedButton, MDFlatButton, MDIconButton
from kivymd.app import MDApp

from database import registrar_usuario, verificar_login

TEAL = "#0D9488"
TEAL_DARK = (0.04, 0.36, 0.34, 1)
TEAL_SOFT = (0.85, 0.96, 0.94, 1)
AMBER = "#F59E0B"
ROSE = "#F43F5E"
BG_LIGHT = (0.94, 0.96, 0.98, 1)
BG_DARK = (0.06, 0.09, 0.16, 1)
CARD_LIGHT = (1, 1, 1, 1)
CARD_DARK = (0.12, 0.16, 0.24, 1)


def crear_logo_badge(icono="brain", tamano="68dp", tamano_icono="36sp", fondo=TEAL_SOFT, color_icono=TEAL):
    caja = MDCard(
        size_hint=(None, None),
        size=(tamano, tamano),
        radius=[22],
        md_bg_color=fondo,
        elevation=0,
        pos_hint={"center_x": 0.5}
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
    return caja


class LoginScreen(MDScreen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.md_bg_color = BG_LIGHT

        scroll = MDScrollView()
        contenedor = MDBoxLayout(
            orientation="vertical",
            padding=[24, 48, 24, 32],
            spacing=20,
            size_hint_y=None
        )
        contenedor.bind(minimum_height=contenedor.setter("height"))

        # --- ENCABEZADO / LOGO ---
        header = MDBoxLayout(orientation="vertical", spacing=10, size_hint_y=None, height="150dp")
        header.add_widget(crear_logo_badge("brain", "72dp", "38sp", TEAL_DARK, (1, 1, 1, 1)))
        header.add_widget(MDLabel(
            text="DocuMind",
            font_style="H4",
            bold=True,
            halign="center",
            theme_text_color="Custom",
            text_color=TEAL,
            size_hint_y=None,
            height="38dp"
        ))
        header.add_widget(MDLabel(
            text="Tu asistente de estudio inteligente",
            font_style="Subtitle2",
            theme_text_color="Secondary",
            halign="center",
            size_hint_y=None,
            height="22dp"
        ))
        contenedor.add_widget(header)

        # --- TARJETA DE FORMULARIO ---
        self.card = MDCard(
            orientation="vertical",
            padding=[20, 24, 20, 20],
            spacing=16,
            radius=[24],
            elevation=2,
            md_bg_color=CARD_LIGHT,
            size_hint_y=None,
            height="330dp"
        )

        self.card.add_widget(MDLabel(
            text="Iniciar Sesión",
            font_style="H6",
            bold=True,
            size_hint_y=None,
            height="28dp"
        ))

        self.input_email = MDTextField(
            hint_text="Correo electrónico",
            icon_left="email-outline",
            mode="fill",
            fill_color_normal=(0.95, 0.97, 0.99, 1),
            size_hint_y=None,
            height="56dp"
        )

        # Fila para contraseña + botón de ver/ocultar bien alineado
        fila_pass = MDRelativeLayout(size_hint_y=None, height="56dp")
        self.input_pass = MDTextField(
            hint_text="Contraseña",
            icon_left="lock-outline",
            password=True,
            mode="fill",
            fill_color_normal=(0.95, 0.97, 0.99, 1),
            size_hint=(1, None),
            height="56dp",
            pos_hint={"center_y": 0.5}
        )
        self.btn_ver_pass = MDIconButton(
            icon="eye-off-outline",
            pos_hint={"right": 0.98, "center_y": 0.5},
            theme_text_color="Secondary",
            on_release=self.alternar_visibilidad_pass
        )
        fila_pass.add_widget(self.input_pass)
        fila_pass.add_widget(self.btn_ver_pass)

        self.lbl_error = MDLabel(
            text="",
            font_style="Caption",
            theme_text_color="Custom",
            text_color=ROSE,
            halign="center",
            size_hint_y=None,
            height="20dp"
        )

        self.btn_login = MDRaisedButton(
            text="ENTRAR",
            size_hint_x=1,
            height="48dp",
            md_bg_color=TEAL,
            elevation=0,
            radius=[14],
            on_release=self.intentar_login
        )

        self.card.add_widget(self.input_email)
        self.card.add_widget(fila_pass)
        self.card.add_widget(self.lbl_error)
        self.card.add_widget(self.btn_login)
        contenedor.add_widget(self.card)

        # --- PIE DE PÁGINA ---
        fila_registro = MDBoxLayout(
            orientation="horizontal",
            spacing=4,
            size_hint=(None, None),
            height="40dp",
            pos_hint={"center_x": 0.5}
        )
        fila_registro.bind(minimum_width=fila_registro.setter("width"))
        fila_registro.add_widget(MDLabel(
            text="¿No tienes cuenta?",
            font_style="Body2",
            theme_text_color="Secondary",
            adaptive_width=True,
            pos_hint={"center_y": 0.5}
        ))
        fila_registro.add_widget(MDFlatButton(
            text="Regístrate aquí",
            theme_text_color="Custom",
            text_color=TEAL,
            pos_hint={"center_y": 0.5},
            on_release=lambda x: setattr(self.manager, "current", "register")
        ))
        contenedor.add_widget(fila_registro)

        scroll.add_widget(contenedor)
        self.add_widget(scroll)

    def on_pre_enter(self):
        app = MDApp.get_running_app()
        es_oscuro = (app.theme_cls.theme_style == "Dark") if app else False
        self.md_bg_color = BG_DARK if es_oscuro else BG_LIGHT
        self.card.md_bg_color = CARD_DARK if es_oscuro else CARD_LIGHT
        self.lbl_error.text = ""

    def alternar_visibilidad_pass(self, *args):
        self.input_pass.password = not self.input_pass.password
        self.btn_ver_pass.icon = "eye-off-outline" if self.input_pass.password else "eye-outline"

    def intentar_login(self, *args):
        email = self.input_email.text.strip()
        password = self.input_pass.text.strip()
        if not email or not password:
            self.lbl_error.text = "Completa tu correo y contraseña."
            return

        exito, mensaje = verificar_login(email, password)
        if exito:
            self.lbl_error.text = ""
            self.input_pass.text = ""
            self.manager.current = "main"
        else:
            self.lbl_error.text = mensaje


class RegisterScreen(MDScreen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.md_bg_color = BG_LIGHT

        scroll = MDScrollView()
        contenedor = MDBoxLayout(
            orientation="vertical",
            padding=[24, 36, 24, 32],
            spacing=18,
            size_hint_y=None
        )
        contenedor.bind(minimum_height=contenedor.setter("height"))

        # --- ENCABEZADO ---
        header = MDBoxLayout(orientation="vertical", spacing=8, size_hint_y=None, height="128dp")
        header.add_widget(crear_logo_badge("account-plus-outline", "64dp", "32sp", TEAL_SOFT, TEAL))
        header.add_widget(MDLabel(
            text="Crear Cuenta",
            font_style="H5",
            bold=True,
            halign="center",
            size_hint_y=None,
            height="32dp"
        ))
        header.add_widget(MDLabel(
            text="Empieza a resumir tus apuntes en segundos",
            font_style="Caption",
            theme_text_color="Secondary",
            halign="center",
            size_hint_y=None,
            height="20dp"
        ))
        contenedor.add_widget(header)

        # --- TARJETA DE FORMULARIO ---
        self.card = MDCard(
            orientation="vertical",
            padding=[20, 22, 20, 20],
            spacing=14,
            radius=[24],
            elevation=2,
            md_bg_color=CARD_LIGHT,
            size_hint_y=None,
            height="390dp"
        )

        self.input_nombre = MDTextField(
            hint_text="Nombre completo",
            icon_left="account-outline",
            mode="fill",
            fill_color_normal=(0.95, 0.97, 0.99, 1),
            size_hint_y=None,
            height="56dp"
        )

        self.input_email = MDTextField(
            hint_text="Correo electrónico",
            icon_left="email-outline",
            mode="fill",
            fill_color_normal=(0.95, 0.97, 0.99, 1),
            size_hint_y=None,
            height="56dp"
        )

        fila_pass = MDRelativeLayout(size_hint_y=None, height="56dp")
        self.input_pass = MDTextField(
            hint_text="Contraseña (mín. 4 caracteres)",
            icon_left="lock-outline",
            password=True,
            mode="fill",
            fill_color_normal=(0.95, 0.97, 0.99, 1),
            size_hint=(1, None),
            height="56dp",
            pos_hint={"center_y": 0.5}
        )
        self.btn_ver_pass = MDIconButton(
            icon="eye-off-outline",
            pos_hint={"right": 0.98, "center_y": 0.5},
            theme_text_color="Secondary",
            on_release=self.alternar_visibilidad_pass
        )
        fila_pass.add_widget(self.input_pass)
        fila_pass.add_widget(self.btn_ver_pass)

        self.lbl_error = MDLabel(
            text="",
            font_style="Caption",
            theme_text_color="Custom",
            text_color=ROSE,
            halign="center",
            size_hint_y=None,
            height="22dp"
        )

        self.btn_register = MDRaisedButton(
            text="REGISTRARME",
            size_hint_x=1,
            height="48dp",
            md_bg_color=TEAL,
            elevation=0,
            radius=[14],
            on_release=self.intentar_registro
        )

        self.card.add_widget(self.input_nombre)
        self.card.add_widget(self.input_email)
        self.card.add_widget(fila_pass)
        self.card.add_widget(self.lbl_error)
        self.card.add_widget(self.btn_register)
        contenedor.add_widget(self.card)

        # --- VOLVER A LOGIN ---
        fila_volver = MDBoxLayout(
            orientation="horizontal",
            spacing=4,
            size_hint=(None, None),
            height="40dp",
            pos_hint={"center_x": 0.5}
        )
        fila_volver.bind(minimum_width=fila_volver.setter("width"))
        fila_volver.add_widget(MDLabel(
            text="¿Ya tienes cuenta?",
            font_style="Body2",
            theme_text_color="Secondary",
            adaptive_width=True,
            pos_hint={"center_y": 0.5}
        ))
        fila_volver.add_widget(MDFlatButton(
            text="Inicia sesión",
            theme_text_color="Custom",
            text_color=TEAL,
            pos_hint={"center_y": 0.5},
            on_release=lambda x: setattr(self.manager, "current", "login")
        ))
        contenedor.add_widget(fila_volver)

        scroll.add_widget(contenedor)
        self.add_widget(scroll)

    def on_pre_enter(self):
        app = MDApp.get_running_app()
        es_oscuro = (app.theme_cls.theme_style == "Dark") if app else False
        self.md_bg_color = BG_DARK if es_oscuro else BG_LIGHT
        self.card.md_bg_color = CARD_DARK if es_oscuro else CARD_LIGHT
        self.lbl_error.text = ""

    def alternar_visibilidad_pass(self, *args):
        self.input_pass.password = not self.input_pass.password
        self.btn_ver_pass.icon = "eye-off-outline" if self.input_pass.password else "eye-outline"

    def intentar_registro(self, *args):
        nombre = self.input_nombre.text.strip()
        email = self.input_email.text.strip()
        password = self.input_pass.text.strip()

        if not nombre or not email or not password:
            self.lbl_error.text = "Todos los campos son obligatorios."
            return
        if len(password) < 4:
            self.lbl_error.text = "La contraseña debe tener al menos 4 caracteres."
            return

        exito, mensaje = registrar_usuario(nombre, email, password)
        if exito:
            self.lbl_error.text = ""
            self.input_nombre.text = ""
            self.input_email.text = ""
            self.input_pass.text = ""
            self.manager.current = "main"
        else:
            self.lbl_error.text = mensaje
