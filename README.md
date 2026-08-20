# Generador PFX

Aplicación de escritorio con interfaz gráfica (Tkinter + ttkbootstrap) que guía al usuario en la generación de certificados **PFX (PKCS#12)** a partir de un certificado y una clave privada existentes.

Python desktop app (Tkinter + ttkbootstrap) that walks you through generating PFX (PKCS#12) certificates from an existing certificate and private key.

## Características

- Combina un certificado (`.crt` / `.pem` / `.cer`) y una clave privada (`.key` / `.pem`) en un archivo `.pfx`.
- Soporte opcional para incluir un certificado de CA intermedio.
- Detección automática del nombre común (CN/dominio) del certificado para sugerir el nombre del archivo de salida.
- Generador de contraseñas aleatorias configurable (longitud y tipos de carácter) para proteger el `.pfx`.
- Si la clave privada está protegida con contraseña, se solicita mediante un cuadro de diálogo solo cuando es necesario.
- Validación de que la clave privada corresponde al certificado seleccionado antes de generar el archivo.
- Mensajes de error claros ante archivos inválidos, contraseñas incorrectas o claves que no coinciden con el certificado.
- Guarda automáticamente la contraseña generada en un archivo `.txt` junto al `.pfx`.
- Instala automáticamente las dependencias necesarias (`cryptography`, `ttkbootstrap`) si no están presentes al iniciar.

## Requisitos

- Python 3.9 o superior
- Dependencias listadas en [`requirements.txt`](requirements.txt) (se instalan automáticamente al ejecutar la app si faltan)

## Uso

```bash
python main.py
```

1. Selecciona el certificado, la clave privada y, opcionalmente, el certificado de CA.
2. Configura y genera (o escribe manualmente) la contraseña que protegerá el `.pfx`.
3. Elige dónde guardar el archivo de salida.
4. Pulsa **Generar Certificado PFX**.

## Nota

Este proyecto fue desarrollado con la asistencia de [Claude](https://claude.ai) (Anthropic).

## Autor

Creado por **Jose Luis Romera**.
