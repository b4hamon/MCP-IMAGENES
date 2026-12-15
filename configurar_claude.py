# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""
Agrega el servidor "generador-imagenes" a la configuración de Claude Desktop.

Uso (desde la carpeta donde está servidor_imagenes.py):
    uv run configurar_claude.py

Pide el Account ID y el token de Cloudflare (el token no se ve al escribirlo),
hace una copia de seguridad de la configuración y agrega el servidor sin borrar
lo que ya tenías. IMPORTANTE: Claude Desktop debe estar CERRADO mientras corre.
"""

import getpass
import json
import os
import platform
import shutil
import sys
from datetime import datetime
from pathlib import Path


def ruta_config() -> Path:
    sistema = platform.system()
    if sistema == "Windows":
        return Path(os.environ["APPDATA"]) / "Claude" / "claude_desktop_config.json"
    if sistema == "Darwin":
        return Path.home() / "Library" / "Application Support" / "Claude" / "claude_desktop_config.json"
    return Path.home() / ".config" / "Claude" / "claude_desktop_config.json"


def ruta_uv() -> str:
    encontrado = shutil.which("uv")
    if encontrado:
        return str(Path(encontrado).resolve())
    nombre = "uv.exe" if platform.system() == "Windows" else "uv"
    candidato = Path.home() / ".local" / "bin" / nombre
    if candidato.exists():
        return str(candidato)
    sys.exit("No encontré 'uv'. Instálalo primero (ver README) y abre una terminal nueva.")


def main() -> None:
    carpeta = Path(__file__).resolve().parent
    servidor = carpeta / "servidor_imagenes.py"
    if not servidor.exists():
        sys.exit(f"No encontré {servidor}. Pon este script en la misma carpeta que servidor_imagenes.py.")
    salida = carpeta / "imagenes"
    salida.mkdir(exist_ok=True)

    print("=== Configurar generador-imagenes en Claude Desktop ===\n")
    if input("¿Ya cerraste Claude Desktop por completo (menú → Salir)? [s/n]: ").strip().lower() not in ("s", "si", "sí", "y"):
        sys.exit("Ciérralo primero: si está abierto, la app borra los cambios al guardar su configuración.")

    cuenta = input("Pega tu Cloudflare Account ID y presiona Enter: ").strip()
    token = getpass.getpass("Pega tu token de Workers AI (no se verá) y presiona Enter: ").strip()
    if not cuenta or not token:
        sys.exit("Faltó el Account ID o el token.")

    config = ruta_config()
    config.parent.mkdir(parents=True, exist_ok=True)
    datos = {}
    if config.exists() and config.read_text(encoding="utf-8").strip():
        copia = config.with_name(f"claude_desktop_config.backup_{datetime.now():%Y%m%d_%H%M%S}.json")
        shutil.copy2(config, copia)
        print(f"Copia de seguridad: {copia}")
        try:
            datos = json.loads(config.read_text(encoding="utf-8"))
        except json.JSONDecodeError as e:
            sys.exit(f"Tu configuración actual tiene un error de JSON ({e}). Corrígelo o restaura una copia.")

    datos.setdefault("mcpServers", {})["generador-imagenes"] = {
        "command": ruta_uv(),
        "args": ["run", str(servidor)],
        "env": {
            "CLOUDFLARE_ACCOUNT_ID": cuenta,
            "CLOUDFLARE_API_TOKEN": token,
            "OUTPUT_DIR": str(salida),
        },
    }
    config.write_text(json.dumps(datos, indent=2, ensure_ascii=False), encoding="utf-8")

    print(f"\nListo. Configuración guardada en: {config}")
    print(f"Las imágenes se guardarán en:    {salida}")
    print("Ahora abre Claude Desktop y revisa Settings → Desktop app → Extensions → Local MCP servers.")


if __name__ == "__main__":
    main()
