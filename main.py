"""Generador de certificados PFX con interfaz gráfica moderna (ttkbootstrap + Tkinter)."""

import importlib.util
import os
import secrets
import string
import subprocess
import sys

REQUIRED_PACKAGES = {
    "ttkbootstrap": "ttkbootstrap",
    "cryptography": "cryptography",
}


def _ensure_dependencies():
    missing = [
        pip_name
        for module_name, pip_name in REQUIRED_PACKAGES.items()
        if importlib.util.find_spec(module_name) is None
    ]
    if not missing:
        return

    print(f"Instalando dependencias faltantes: {', '.join(missing)} ...")
    subprocess.check_call([sys.executable, "-m", "pip", "install", *missing])


_ensure_dependencies()

import tkinter as tk
from tkinter import filedialog, messagebox, simpledialog

# ttkbootstrap ofrece estilos modernos sin romper la API nativa de Tkinter
import ttkbootstrap as ttk
from ttkbootstrap.constants import *

from cryptography import x509
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.serialization import pkcs12
from cryptography.x509.oid import NameOID


class PfxGenerationError(Exception):
    """Error con un mensaje pensado para mostrarse directamente al usuario."""


class PfxApp(ttk.Window):
    def __init__(self):
        # Selecciona el tema: 'superhero' (oscuro), 'flatly' (claro), 'darkly', 'cosmos'
        super().__init__(title="Generador de Certificados PFX", themename="superhero")
        
        self.resizable(True, True)
        self.geometry("880x420")
        self.minsize(620, 750)

        ConvertTab(self).pack(fill=BOTH, expand=True, padx=20, pady=20)

        footer = ttk.Frame(self)
        footer.pack(fill=X, padx=20, pady=(0, 10))
        ttk.Label(footer, text="Jose Luis Romera", font=("Segoe UI", 9, "bold")).pack(side=RIGHT)
        ttk.Label(footer, text="Creado por: ").pack(side=RIGHT)


class ConvertTab(ttk.Frame):
    """Guía al usuario para combinar un certificado (.crt/.pem) y una clave privada (.key) en un PFX."""

    def __init__(self, parent):
        super().__init__(parent)

        self.cert_path = tk.StringVar()
        self.key_path = tk.StringVar()
        self.ca_path = tk.StringVar()
        self.output_path = tk.StringVar()

        self._build_ui()

    def _build_ui(self):
        # ---------------------------------------------------------
        # PASO 1: Archivos
        # ---------------------------------------------------------
        card1 = ttk.Labelframe(self, text=" 1. Archivos de Origen ", padding=15)
        card1.pack(fill=X, pady=(0, 15))

        self._file_row(card1, "Certificado (.crt / .pem / .cer) *", self.cert_path, self._choose_cert, 0)
        self._file_row(card1, "Clave privada (.key / .pem) *", self.key_path, self._choose_key, 1)
        self._file_row(card1, "Certificado CA (Opcional)", self.ca_path, self._choose_ca, 2)

        # ---------------------------------------------------------
        # PASO 2: Generación y Configuración del PFX
        # ---------------------------------------------------------
        card3 = ttk.Labelframe(self, text=" 2. Contraseña de Protección del PFX ", padding=15)
        card3.pack(fill=X, pady=(0, 15))

        # Fila Longitud & Generador
        len_frame = ttk.Frame(card3)
        len_frame.pack(fill=X, pady=(0, 10))

        ttk.Label(len_frame, text="Longitud del generador:").pack(side=LEFT, padx=(0, 10))
        self.password_length_var = tk.IntVar(value=20)
        ttk.Spinbox(len_frame, from_=8, to=64, textvariable=self.password_length_var, width=6).pack(side=LEFT)

        # Opciones Checkbox
        self.use_uppercase_var = tk.BooleanVar(value=True)
        self.use_lowercase_var = tk.BooleanVar(value=True)
        self.use_digits_var = tk.BooleanVar(value=True)
        self.use_symbols_var = tk.BooleanVar(value=True)

        opts_frame = ttk.Frame(card3)
        opts_frame.pack(fill=X, pady=(0, 10))

        ttk.Checkbutton(opts_frame, text="Mayúsculas (A-Z)", variable=self.use_uppercase_var, bootstyle="square-toggle").pack(side=LEFT, padx=(0, 15))
        ttk.Checkbutton(opts_frame, text="Minúsculas (a-z)", variable=self.use_lowercase_var, bootstyle="square-toggle").pack(side=LEFT, padx=(0, 15))
        ttk.Checkbutton(opts_frame, text="Números (0-9)", variable=self.use_digits_var, bootstyle="square-toggle").pack(side=LEFT, padx=(0, 15))
        ttk.Checkbutton(opts_frame, text="Símbolos (!@#$)", variable=self.use_symbols_var, bootstyle="square-toggle").pack(side=LEFT)

        # Inputs de Contraseña
        pass_grid = ttk.Frame(card3)
        pass_grid.pack(fill=X)
        pass_grid.columnconfigure(1, weight=1)

        ttk.Label(pass_grid, text="Contraseña PFX *").grid(row=0, column=0, sticky=W, pady=4)
        self.pfx_password_entry = ttk.Entry(pass_grid, show="*")
        self.pfx_password_entry.grid(row=0, column=1, sticky=EW, padx=10, pady=4)

        ttk.Button(pass_grid, text="🎲 Autogenerar", command=self._generate_password, bootstyle="secondary-outline").grid(row=0, column=2, pady=4)

        ttk.Label(pass_grid, text="Confirmar PFX *").grid(row=1, column=0, sticky=W, pady=4)
        self.pfx_password_confirm_entry = ttk.Entry(pass_grid, show="*")
        self.pfx_password_confirm_entry.grid(row=1, column=1, sticky=EW, padx=10, pady=4)

        self.show_password_var = tk.BooleanVar(value=False)
        ttk.Checkbutton(
            pass_grid, text="Mostrar caracteres", variable=self.show_password_var, command=self._toggle_password_visibility, bootstyle="round-toggle"
        ).grid(row=2, column=1, sticky=W, padx=10, pady=(5, 0))

        # ---------------------------------------------------------
        # PASO 3: Destino
        # ---------------------------------------------------------
        card4 = ttk.Labelframe(self, text=" 3. Archivo PFX de Salida ", padding=15)
        card4.pack(fill=X, pady=(0, 15))
        card4.columnconfigure(0, weight=1)

        ttk.Entry(card4, textvariable=self.output_path, state="readonly").grid(row=0, column=0, sticky=EW, padx=(0, 10))
        ttk.Button(card4, text="Guardar como...", command=self._choose_output, bootstyle="info-outline").grid(row=0, column=1)

        # ---------------------------------------------------------
        # BOTÓN ACCIÓN PRINCIPAL
        # ---------------------------------------------------------
        ttk.Button(
            self, 
            text="⚡ GENERAR CERTIFICADO PFX", 
            command=self.generate, 
            bootstyle="success", 
            padding=12
        ).pack(fill=X, pady=(10, 0))

    def _file_row(self, parent, label_text, var, command, row):
        parent.columnconfigure(1, weight=1)
        ttk.Label(parent, text=label_text).grid(row=row, column=0, sticky=W, pady=4)
        ttk.Entry(parent, textvariable=var, state="readonly").grid(row=row, column=1, sticky=EW, padx=10, pady=4)
        ttk.Button(parent, text="Examinar", command=command, bootstyle="secondary-outline").grid(row=row, column=2, pady=4)

    # ---------------------------------------------------------
    # LÓGICA DE NEGOCIO Y MANEJO DE ARCHIVOS (INTACTA)
    # ---------------------------------------------------------
    def _choose_cert(self):
        path = filedialog.askopenfilename(
            title="Selecciona el certificado",
            filetypes=[
                ("Certificados", "*.crt *.pem *.cer *.txt"),
                ("Todos los archivos", "*.*"),
            ],
        )
        if path:
            self.cert_path.set(path)
            self._suggest_output_path(path)

    def _choose_key(self):
        path = filedialog.askopenfilename(
            title="Selecciona la clave privada",
            filetypes=[
                ("Claves privadas", "*.key *.pem *.txt"),
                ("Todos los archivos", "*.*"),
            ],
        )
        if path:
            self.key_path.set(path)

    def _choose_ca(self):
        path = filedialog.askopenfilename(
            title="Selecciona el certificado CA (opcional)",
            filetypes=[
                ("Certificados", "*.crt *.pem *.cer *.txt"),
                ("Todos los archivos", "*.*"),
            ],
        )
        if path:
            self.ca_path.set(path)

    def _suggest_output_path(self, cert_path):
        common_name = self._detect_common_name(cert_path)
        if not common_name:
            return

        safe_name = "".join(c if c.isalnum() or c in "-._" else "_" for c in common_name)
        suggested_path = os.path.join(os.path.dirname(cert_path), f"{safe_name}.pfx")
        self.output_path.set(suggested_path)

    def _detect_common_name(self, cert_path):
        try:
            with open(cert_path, "rb") as f:
                data = f.read()
            try:
                cert = x509.load_pem_x509_certificate(data)
            except ValueError:
                cert = x509.load_der_x509_certificate(data)
            attrs = cert.subject.get_attributes_for_oid(NameOID.COMMON_NAME)
            return attrs[0].value if attrs else None
        except Exception:  # noqa: BLE001
            return None

    def _choose_output(self):
        path = filedialog.asksaveasfilename(
            title="Guardar certificado PFX",
            defaultextension=".pfx",
            filetypes=[("Certificado PFX", "*.pfx")],
        )
        if path:
            self.output_path.set(path)

    def _generate_password(self):
        alphabet = ""
        if self.use_uppercase_var.get():
            alphabet += string.ascii_uppercase
        if self.use_lowercase_var.get():
            alphabet += string.ascii_lowercase
        if self.use_digits_var.get():
            alphabet += string.digits
        if self.use_symbols_var.get():
            alphabet += "!@#$%^&*()-_=+"

        if not alphabet:
            messagebox.showerror("Error", "Selecciona al menos un tipo de caracter para la contraseña.")
            return

        length = self.password_length_var.get()
        password = "".join(secrets.choice(alphabet) for _ in range(length))
        self.pfx_password_entry.delete(0, tk.END)
        self.pfx_password_entry.insert(0, password)
        self.pfx_password_confirm_entry.delete(0, tk.END)
        self.pfx_password_confirm_entry.insert(0, password)
        self.show_password_var.set(True)
        self._toggle_password_visibility()

    def _toggle_password_visibility(self):
        show = "" if self.show_password_var.get() else "*"
        self.pfx_password_entry.config(show=show)
        self.pfx_password_confirm_entry.config(show=show)

    def generate(self):
        cert_path = self.cert_path.get()
        key_path = self.key_path.get()
        ca_path = self.ca_path.get()
        out_path = self.output_path.get()
        pfx_password = self.pfx_password_entry.get()
        pfx_password_confirm = self.pfx_password_confirm_entry.get()

        if not cert_path or not key_path:
            messagebox.showerror("Error", "Debes seleccionar el certificado y la clave privada.")
            return
        if not pfx_password:
            messagebox.showerror("Error", "Debes indicar una contraseña para proteger el PFX.")
            return
        if pfx_password != pfx_password_confirm:
            messagebox.showerror("Error", "Las contraseñas del PFX no coinciden.")
            return
        if not out_path:
            messagebox.showerror("Error", "Debes elegir dónde guardar el archivo PFX.")
            return

        try:
            self._build_pfx(cert_path, key_path, ca_path, pfx_password, out_path)
            password_txt_path = self._save_password_file(out_path, pfx_password)
        except PfxGenerationError as exc:
            messagebox.showerror("Error al generar el certificado", str(exc))
            return
        except Exception as exc:  # noqa: BLE001
            messagebox.showerror("Error inesperado", f"Ha ocurrido un error inesperado:\n{exc}")
            return

        messagebox.showinfo(
            "Éxito",
            f"Certificado PFX generado correctamente en:\n{out_path}\n\n"
            f"La contraseña se ha guardado en:\n{password_txt_path}",
        )

    def _build_pfx(self, cert_path, key_path, ca_path, pfx_password, out_path):
        cert = self._load_certificate(cert_path, "certificado")
        key = self._load_private_key(key_path)
        self._verify_key_matches_cert(key, cert)

        cas = None
        if ca_path:
            cas = [self._load_certificate(ca_path, "certificado CA")]

        common_name = cert.subject.get_attributes_for_oid(NameOID.COMMON_NAME)
        friendly_name = common_name[0].value if common_name else "certificate"

        try:
            pfx_bytes = pkcs12.serialize_key_and_certificates(
                name=friendly_name.encode("utf-8"),
                key=key,
                cert=cert,
                cas=cas,
                encryption_algorithm=serialization.BestAvailableEncryption(pfx_password.encode("utf-8")),
            )
        except Exception as exc:  # noqa: BLE001
            raise PfxGenerationError(f"No se pudo construir el archivo PFX:\n{exc}") from exc

        try:
            with open(out_path, "wb") as f:
                f.write(pfx_bytes)
        except OSError as exc:
            raise PfxGenerationError(f"No se pudo escribir el archivo PFX en:\n{out_path}\n\n{exc}") from exc

    def _load_certificate(self, path, label):
        try:
            with open(path, "rb") as f:
                data = f.read()
        except OSError as exc:
            raise PfxGenerationError(f"No se pudo leer el archivo del {label}:\n{path}\n\n{exc}") from exc

        try:
            return x509.load_pem_x509_certificate(data)
        except ValueError:
            pass

        try:
            return x509.load_der_x509_certificate(data)
        except ValueError as exc:
            raise PfxGenerationError(
                f"El archivo del {label} no es un certificado válido (se esperaba PEM o DER):\n{path}"
            ) from exc

    def _load_private_key(self, path):
        try:
            with open(path, "rb") as f:
                data = f.read()
        except OSError as exc:
            raise PfxGenerationError(f"No se pudo leer el archivo de la clave privada:\n{path}\n\n{exc}") from exc

        try:
            return serialization.load_pem_private_key(data, password=None)
        except TypeError:
            pass
        except ValueError as exc:
            raise PfxGenerationError(
                f"El archivo de la clave privada no es válido o está corrupto:\n{path}"
            ) from exc

        while True:
            password = simpledialog.askstring(
                "Clave privada protegida",
                "Esta clave privada esta protegida con contraseña.\nIntroduce la contraseña para desbloquearla:",
                show="*",
                parent=self,
            )
            if password is None:
                raise PfxGenerationError("Se cancelo la introduccion de la contraseña de la clave privada.")

            try:
                return serialization.load_pem_private_key(data, password=password.encode("utf-8"))
            except ValueError:
                messagebox.showerror("Error", "La contraseña de la clave privada es incorrecta.")

    def _verify_key_matches_cert(self, key, cert):
        public_format = serialization.PublicFormat.SubjectPublicKeyInfo
        key_public_bytes = key.public_key().public_bytes(
            encoding=serialization.Encoding.DER, format=public_format
        )
        cert_public_bytes = cert.public_key().public_bytes(
            encoding=serialization.Encoding.DER, format=public_format
        )
        if key_public_bytes != cert_public_bytes:
            raise PfxGenerationError(
                "La clave privada seleccionada no corresponde a este certificado.\n"
                "Verifica que ambos archivos pertenezcan al mismo par certificado/clave."
            )

    def _save_password_file(self, out_path, pfx_password):
        base, _ = os.path.splitext(out_path)
        password_txt_path = f"{base}_password.txt"
        with open(password_txt_path, "w", encoding="utf-8") as f:
            f.write(pfx_password)
        return password_txt_path


if __name__ == "__main__":
    app = PfxApp()
    app.mainloop()
