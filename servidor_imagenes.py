# /// script
# requires-python = ">=3.10"
# dependencies = ["mcp>=1.2,<2", "pillow>=10"]
# ///
"""
Servidor MCP GRATUITO para generar imágenes desde Claude Desktop.

Proveedor principal: Cloudflare Workers AI (modelo FLUX.1 schnell).
  - Gratis sin tarjeta: 10.000 "neuronas" al día (~170 imágenes diarias),
    se reinicia todos los días a las 7:00 p. m. hora Colombia (00:00 UTC).
Respaldo automático: Pollinations.ai (sin cuenta, más lento, 1 imagen cada ~15 s).
  - Se usa si no configuraste Cloudflare o si se acabó la cuota del día.

Variables de entorno (en claude_desktop_config.json → "env"):
  CLOUDFLARE_ACCOUNT_ID   ID de tu cuenta de Cloudflare
  CLOUDFLARE_API_TOKEN    token con permiso "Workers AI"
  OUTPUT_DIR              carpeta donde se guardan las imágenes
  POLLINATIONS_API_KEY    (opcional) clave gratuita de enter.pollinations.ai
"""

import base64
import io
import json
import os
import random
import re
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime
from pathlib import Path

from mcp.server.fastmcp import FastMCP, Image
from PIL import Image as PILImage

CF_ACCOUNT = os.environ.get("CLOUDFLARE_ACCOUNT_ID", "").strip()
CF_TOKEN = os.environ.get("CLOUDFLARE_API_TOKEN", "").strip()
CF_MODEL = os.environ.get("CLOUDFLARE_MODEL", "@cf/black-forest-labs/flux-1-schnell")
POLL_KEY = os.environ.get("POLLINATIONS_API_KEY", "").strip()
CARPETA = Path(os.environ.get("OUTPUT_DIR", Path.home() / "Imagenes_Claude")).expanduser()
TIMEOUT = 120

PROPORCIONES = {
    "1:1": (1, 1), "16:9": (16, 9), "9:16": (9, 16), "4:3": (4, 3), "3:4": (3, 4),
    "3:2": (3, 2), "2:3": (2, 3), "4:5": (4, 5), "5:4": (5, 4), "21:9": (21, 9),
}

mcp = FastMCP("generador-imagenes")


# ---------- utilidades ----------

def _ruta_salida(nombre: str | None, prompt: str) -> Path:
    slug = re.sub(r"[^a-zA-Z0-9]+", "_", nombre or prompt).strip("_")[:40] or "imagen"
    CARPETA.mkdir(parents=True, exist_ok=True)
    return CARPETA / f"{slug}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.png"


def _recortar(img: PILImage.Image, proporcion: str) -> PILImage.Image:
    """Recorta al centro para lograr la proporción pedida."""
    w, h = img.size
    a, b = PROPORCIONES[proporcion]
    objetivo = a / b
    if abs(w / h - objetivo) < 0.01:
        return img
    if w / h > objetivo:  # sobra ancho
        nuevo_w = round(h * objetivo)
        x = (w - nuevo_w) // 2
        return img.crop((x, 0, x + nuevo_w, h))
    nuevo_h = round(w / objetivo)
    y = (h - nuevo_h) // 2
    return img.crop((0, y, w, y + nuevo_h))


def _http(req: urllib.request.Request) -> bytes:
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT) as r:
            return r.read()
    except urllib.error.HTTPError as e:
        cuerpo = e.read().decode("utf-8", "ignore")[:400]
        raise RuntimeError(f"HTTP {e.code}: {cuerpo}") from None


# ---------- proveedores ----------

def _cloudflare(prompt: str, pasos: int) -> bytes:
    url = f"https://api.cloudflare.com/client/v4/accounts/{CF_ACCOUNT}/ai/run/{CF_MODEL}"
    cuerpo = json.dumps({"prompt": prompt, "steps": pasos}).encode()
    req = urllib.request.Request(url, data=cuerpo, method="POST", headers={
        "Authorization": f"Bearer {CF_TOKEN}", "Content-Type": "application/json"})
    datos = json.loads(_http(req))
    if not datos.get("success", True):
        raise RuntimeError(f"Cloudflare: {datos.get('errors')}")
    img_b64 = (datos.get("result") or {}).get("image") or datos.get("image")
    if not img_b64:
        raise RuntimeError(f"Cloudflare no devolvió imagen: {str(datos)[:300]}")
    return base64.b64decode(img_b64)


def _pollinations(prompt: str, proporcion: str) -> bytes:
    a, b = PROPORCIONES[proporcion]
    escala = 1024 / max(a, b)
    ancho, alto = int(a * escala) // 8 * 8, int(b * escala) // 8 * 8
    params = {"width": ancho, "height": alto, "nologo": "true", "model": "flux",
              "seed": random.randint(1, 2**31 - 1)}
    texto = urllib.parse.quote(prompt, safe="")
    if POLL_KEY:
        params["key"] = POLL_KEY
        url = f"https://gen.pollinations.ai/image/{texto}?{urllib.parse.urlencode(params)}"
    else:
        url = f"https://image.pollinations.ai/prompt/{texto}?{urllib.parse.urlencode(params)}"
    req = urllib.request.Request(url, headers={"User-Agent": "generador-imagenes-mcp/2.0"})
    return _http(req)


# ---------- herramientas MCP ----------

@mcp.tool()
def generar_imagen(prompt: str, proporcion: str = "1:1", nombre_archivo: str | None = None,
                   calidad: int = 6) -> list:
    """Genera una imagen GRATIS a partir de un texto y la guarda en el computador.

    Args:
        prompt: Descripción detallada EN INGLÉS de la imagen (sujeto, estilo, luz, encuadre,
                colores). El modelo entiende mucho mejor el inglés: traduce el pedido del usuario.
        proporcion: 1:1, 16:9, 9:16, 4:3, 3:4, 3:2, 2:3, 4:5, 5:4 o 21:9. Por defecto 1:1.
        nombre_archivo: Opcional. Nombre base del archivo (sin extensión).
        calidad: Pasos del modelo, de 1 a 8. Más alto = más detalle pero más lento y gasta más
                 cuota. Por defecto 6.
    """
    if proporcion not in PROPORCIONES:
        raise ValueError(f"Proporción no válida. Usa una de: {', '.join(PROPORCIONES)}")
    pasos = max(1, min(8, int(calidad)))

    notas, crudo, proveedor = [], None, None
    if CF_ACCOUNT and CF_TOKEN:
        try:
            crudo, proveedor = _cloudflare(prompt, pasos), "Cloudflare Workers AI (FLUX.1 schnell)"
        except Exception as e:
            notas.append(f"Cloudflare falló ({e}). Probando con Pollinations…")
    else:
        notas.append("Cloudflare no está configurado; uso Pollinations (más lento).")

    if crudo is None:
        try:
            crudo, proveedor = _pollinations(prompt, proporcion), "Pollinations.ai (FLUX)"
        except Exception as e:
            notas.append(f"Pollinations también falló ({e}).")
            raise RuntimeError("\n".join(notas + ["No se pudo generar la imagen. "
                                                  "Si dice 429, espera un momento y reintenta."]))

    img = PILImage.open(io.BytesIO(crudo)).convert("RGB")
    img = _recortar(img, proporcion)
    ruta = _ruta_salida(nombre_archivo, prompt)
    img.save(ruta, "PNG")

    buf = io.BytesIO()
    vista = img.copy()
    vista.thumbnail((1024, 1024))
    vista.save(buf, "JPEG", quality=88)

    notas += [f"Proveedor: {proveedor}", f"Tamaño: {img.size[0]}x{img.size[1]}",
              f"Imagen guardada en: {ruta}"]
    return ["\n".join(notas), Image(data=buf.getvalue(), format="jpeg")]


@mcp.tool()
def carpeta_de_imagenes() -> str:
    """Muestra la carpeta donde se guardan las imágenes y las últimas 20 creadas."""
    if not CARPETA.exists():
        return f"Carpeta: {CARPETA} (todavía vacía)"
    archivos = sorted(CARPETA.glob("*.png"), key=lambda p: p.stat().st_mtime, reverse=True)[:20]
    return f"Carpeta: {CARPETA}\n" + "\n".join(f"- {a.name}" for a in archivos)


@mcp.tool()
def estado_del_generador() -> str:
    """Dice qué proveedor está configurado y cuánta cuota gratis hay."""
    if CF_ACCOUNT and CF_TOKEN:
        return ("Proveedor principal: Cloudflare Workers AI, configurado. Cuota gratis: 10.000 "
                "neuronas al día (~170 imágenes 1024x1024 con calidad 4, menos con calidad 8). "
                "Se reinicia a las 00:00 UTC (7:00 p. m. Colombia). Respaldo: Pollinations.")
    return ("Cloudflare NO está configurado (faltan CLOUDFLARE_ACCOUNT_ID / CLOUDFLARE_API_TOKEN). "
            "Usando solo Pollinations: gratis, sin cuenta, pero más lento y limitado.")


if __name__ == "__main__":
    mcp.run()
