from kivymd.uix.screen import MDScreen
from kivymd.uix.boxlayout import MDBoxLayout
from kivymd.uix.card import MDCard
from kivymd.uix.label import MDLabel, MDIcon
from kivymd.uix.textfield import MDTextField
from kivymd.uix.button import MDRaisedButton, MDFlatButton

from database import validar_login, registrar_nuevo_usuario

BG_LIGHT = (0.95, 0.96, 0.98, 1)
CARD_WHITE = (1, 1, 1, 1)
PRIMARY = "#4F46E5"
PRIMARY_SOFT = (0.93, 0.94, 1, 1)
CORAL = "#F97316"
CORAL_SOFT = (1, 0.95, 0.91, 1)
ERROR_RED = "#EF4444"


class LoginScreen(MDScreen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.md_bg_color = BG_LIGHT

        layout = MDBoxLayout(orientation="vertical", padding=[24, 32, 24, 24], spacing=18)

        # Cabecera con badge circular
        header = MDBoxLayout(orientation="vertical", size_hint_y=None, height="155dp", spacing=8)
        badge = MDCard(
            size_hint=(None, None),
            size=("72dp", "72dp"),
            radius=[22],
            md_bg_color=PRIMARY_SOFT,
            elevation=0,
            pos_hint={"center_x": 0.5}
        )
        badge.add_widget(MDIcon(icon="brain", theme_text_color="Custom", text_color=PRIMARY, font_size="38sp", halign="center", pos_hint={"center_y": 0.5}))
        header.add_widget(badge)

        header.add_widget(MDLabel(text="DocuMind", font_style="H4", bold=True, halign="center", size_hint_y=None, height="38dp"))
        header.add_widget(MDLabel(text="Tu asistente inteligente de estudio", font_style="Body2", theme_text_color="Secondary", halign="center", size_hint_y=None, height="22dp"))
        layout.add_widget(header)

        # Tarjeta de formulario
        form_card = MDCard(orientation="vertical", padding=[20, 22, 20, 20], spacing=14, radius=[22], elevation=2, md_bg_color=CARD_WHITE, size_hint_y=None, height="275dp")
        self.email_input = MDTextField(hint_text="Correo electrónico", icon_right="email-outline", mode="rectangle", size_hint_y=None, height="56dp")
        self.pass_input = MDTextField(hint_text="Contraseña", icon_right="lock-outline", password=True, mode="rectangle", size_hint_y=None, height="56dp")
        self.lbl_error = MDLabel(text="", font_style="Caption", theme_text_color="Custom", text_color=ERROR_RED, halign="center", size_hint_y=None, height="18dp")

        btn_login = MDRaisedButton(
            text="INICIAR SESIÓN",
            size_hint_x=1,
            size_hint_y=None,
            height="48dp",
            md_bg_color=PRIMARY,
            elevation=1,
            on_release=self.evento_login
        )

        form_card.add_widget(self.email_input)
        form_card.add_widget(self.pass_input)
        form_card.add_widget(self.lbl_error)
        form_card.add_widget(btn_login)
        layout.add_widget(form_card)

        layout.add_widget(MDFlatButton(
            text="¿No tienes cuenta? Regístrate gratis",
            theme_text_color="Custom",
            text_color=CORAL,
            pos_hint={"center_x": 0.5},
            size_hint_y=None,
            height="40dp",
            on_release=lambda x: setattr(self.manager, "current", "register")
        ))
        layout.add_widget(MDBoxLayout())
        self.add_widget(layout)

    def evento_login(self, *args):
        email = self.email_input.text.strip().lower()
        password = self.pass_input.text.strip()

        if not email or not password:
            self.lbl_error.text = "Completa todos los campos."
            return

        exito, mensaje = validar_login(email, password)
        if not exito:
            self.lbl_error.text = mensaje
            return

        self.lbl_error.text = ""
        self.email_input.text = ""
        self.pass_input.text = ""
        self.manager.current = "main"


class RegisterScreen(MDScreen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.md_bg_color = BG_LIGHT

        layout = MDBoxLayout(orientation="vertical", padding=[24, 24, 24, 24], spacing=16)

        header = MDBoxLayout(orientation="vertical", size_hint_y=None, height="130dp", spacing=6)
        badge = MDCard(
            size_hint=(None, None),
            size=("64dp", "64dp"),
            radius=[20],
            md_bg_color=CORAL_SOFT,
            elevation=0,
            pos_hint={"center_x": 0.5}
        )
        badge.add_widget(MDIcon(icon="account-plus", theme_text_color="Custom", text_color=CORAL, font_size="34sp", halign="center", pos_hint={"center_y": 0.5}))
        header.add_widget(badge)

        header.add_widget(MDLabel(text="Crear Cuenta", font_style="H5", bold=True, halign="center", size_hint_y=None, height="34dp"))
        header.add_widget(MDLabel(text="Organiza tus apuntes y mide tu progreso", font_style="Caption", theme_text_color="Secondary", halign="center", size_hint_y=None, height="18dp"))
        layout.add_widget(header)

        form_card = MDCard(orientation="vertical", padding=[20, 20, 20, 18], spacing=12, radius=[22], elevation=2, md_bg_color=CARD_WHITE, size_hint_y=None, height="335dp")
        self.name_input = MDTextField(hint_text="Nombre completo", icon_right="account-outline", mode="rectangle", size_hint_y=None, height="54dp")
        self.email_input = MDTextField(hint_text="Correo electrónico", icon_right="email-outline", mode="rectangle", size_hint_y=None, height="54dp")
        self.pass_input = MDTextField(hint_text="Contraseña", icon_right="lock-outline", password=True, mode="rectangle", size_hint_y=None, height="54dp")
        self.lbl_error = MDLabel(text="", font_style="Caption", theme_text_color="Custom", text_color=ERROR_RED, halign="center", size_hint_y=None, height="18dp")

        btn_register = MDRaisedButton(
            text="CREAR MI CUENTA",
            size_hint_x=1,
            size_hint_y=None,
            height="48dp",
            md_bg_color=CORAL,
            elevation=1,
            on_release=self.evento_registro
        )

        form_card.add_widget(self.name_input)
        form_card.add_widget(self.email_input)
        form_card.add_widget(self.pass_input)
        form_card.add_widget(self.lbl_error)
        form_card.add_widget(btn_register)
        layout.add_widget(form_card)

        layout.add_widget(MDFlatButton(
            text="¿Ya tienes cuenta? Inicia sesión",
            theme_text_color="Custom",
            text_color=PRIMARY,
            pos_hint={"center_x": 0.5},
            size_hint_y=None,
            height="40dp",
            on_release=lambda x: setattr(self.manager, "current", "login")
        ))
        layout.add_widget(MDBoxLayout())
        self.add_widget(layout)

    def evento_registro(self, *args):
        nombre = self.name_input.text.strip()
        email = self.email_input.text.strip().lower()
        password = self.pass_input.text.strip()

        if not nombre or not email or not password:
            self.lbl_error.text = "Todos los campos son obligatorios."
            return

        exito, mensaje = registrar_nuevo_usuario(nombre, email, password)
        if not exito:
            self.lbl_error.text = mensaje
            return

        self.lbl_error.text = ""
        self.name_input.text = ""
        self.email_input.text = ""
        self.pass_input.text = ""
        self.manager.current = "main"
