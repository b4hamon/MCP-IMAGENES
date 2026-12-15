# 🎨 generador-imagenes: MCP gratuito para generar imágenes con Claude Desktop

Servidor **MCP** (Model Context Protocol) que le da a **Claude Desktop** la capacidad de **generar imágenes gratis**.
Claude escribe el prompt, el servidor le pide la imagen a **Cloudflare Workers AI** (modelo **FLUX.1 schnell**),
la guarda en tu computador y se la muestra a Claude en el chat.

- ✅ **Gratis y sin tarjeta de crédito**: Cloudflare regala 10.000 "neuronas" al día (~130 imágenes diarias).
- ✅ **Respaldo automático**: si se acaba la cuota del día, usa **Pollinations.ai** (gratis, sin cuenta).
- ✅ Funciona en **Linux (Ubuntu/Debian)**, **Windows** y **macOS**.

---

## 📑 Contenido

1. [¿Qué es un MCP y para qué sirve este?](#1-qué-es-un-mcp-y-para-qué-sirve-este)
2. [¿Cómo funciona? (flujo)](#2-cómo-funciona-flujo)
3. [Archivos del repositorio](#3-archivos-del-repositorio)
4. [Requisitos](#4-requisitos)
5. [Paso 1: crear la cuenta de Cloudflare y sacar el Account ID y el token](#5-paso-1-crear-la-cuenta-de-cloudflare-y-sacar-el-account-id-y-el-token)
6. [Paso 2: instalación en Linux (Ubuntu / Debian)](#6-paso-2-instalación-en-linux-ubuntu--debian)
7. [Paso 2 (alternativo): instalación en Windows](#7-paso-2-alternativo-instalación-en-windows)
8. [Paso 2 (alternativo): instalación en macOS](#8-paso-2-alternativo-instalación-en-macos)
9. [Paso 3: probarlo en Claude Desktop](#9-paso-3-probarlo-en-claude-desktop)
10. [¿Cuántas imágenes alcanzo a hacer gratis?](#10-cuántas-imágenes-alcanzo-a-hacer-gratis)
11. [Explicación del código (`servidor_imagenes.py`) por bloques](#11-explicación-del-código-servidor_imagenespy-por-bloques)
12. [Errores que nos salieron y cómo se solucionan](#12-errores-que-nos-salieron-y-cómo-se-solucionan)
13. [Seguridad: cuida tu token](#13-seguridad-cuida-tu-token)

---

## 1. ¿Qué es un MCP y para qué sirve este?

Claude **no genera imágenes por sí solo** (solo puede dibujar cosas vectoriales tipo SVG).
Un **MCP** es un pequeño programa que corre en tu computador y le "presta" herramientas nuevas a Claude.

Este MCP le agrega a Claude tres herramientas:

| Herramienta | Qué hace |
|---|---|
| `generar_imagen` | Crea una imagen a partir de un texto, en la proporción que pidas (1:1, 16:9, 9:16…) |
| `carpeta_de_imagenes` | Muestra dónde se guardan las imágenes y las últimas creadas |
| `estado_del_generador` | Dice qué proveedor está activo y cuánta cuota gratis hay |

Tú le escribes a Claude en español (*"hazme una imagen de…"*) y él se encarga de todo: mejora el prompt,
lo traduce al inglés (FLUX entiende mejor el inglés), llama la herramienta y te muestra el resultado.

---

## 2. ¿Cómo funciona? (flujo)

```mermaid
flowchart LR
    A[Tú: pides la imagen] --> B[Claude Desktop: escribe el prompt]
    B -->|llama la herramienta| C[servidor_imagenes.py<br/>en tu computador]
    C -->|petición| D[Cloudflare Workers AI<br/>FLUX.1 schnell]
    D -->|imagen| C
    C -.->|si Cloudflare falla| E[Pollinations.ai<br/>respaldo]
    E -.-> C
    C --> F[Carpeta imagenes/<br/>guarda el PNG]
    C -->|muestra la imagen| B
```

1. Le pides la imagen a Claude en la app de escritorio.
2. Claude escribe un prompt detallado y llama a `generar_imagen`.
3. El servidor (`servidor_imagenes.py`) le pide la imagen a Cloudflare.
4. Si Cloudflare falla o se acabó la cuota, prueba con Pollinations.
5. Recorta la imagen a la proporción pedida, la guarda como PNG y se la devuelve a Claude.
6. Claude te la muestra; si no te gusta, le pides cambios y se repite.

---

## 3. Archivos del repositorio

```
mcp-imagenes/
├── servidor_imagenes.py   ← el servidor MCP (el "cerebro")
├── configurar_claude.py   ← script que conecta el servidor con Claude Desktop
├── README.md              ← este archivo
└── imagenes/              ← aquí se guardan las imágenes (se crea sola)
```

---

## 4. Requisitos

- **Claude Desktop** instalado e iniciado con tu cuenta.
  - Linux: la app oficial está en **beta** para **Ubuntu 22.04+** y **Debian 12+**.
    Instálala desde [claude.com/download](https://claude.com/download) (te lleva a la guía para Linux).
  - Windows y macOS: descárgala de [claude.com/download](https://claude.com/download).
- **uv**: un programa que ejecuta Python y descarga solo las librerías (se instala en el paso 2).
- Una **cuenta gratuita de Cloudflare** (paso 1).
- Conexión a internet.

> ⚠️ El MCP solo funciona en la **app de escritorio** de Claude. No aparece en claude.ai en el navegador ni en el celular.

---

## 5. Paso 1: crear la cuenta de Cloudflare y sacar el Account ID y el token

Necesitas dos datos: el **Account ID** (identifica tu cuenta) y un **token de API** (la "llave" para usar la IA).

### 5.1 Crear la cuenta
1. Entra a **https://dash.cloudflare.com/sign-up**.
2. Regístrate con tu correo (o con Google). **No pide tarjeta.**
3. Verifica tu correo si te lo pide.

### 5.2 Sacar el Account ID
1. En el panel de Cloudflare, en el menú de la izquierda, entra a **AI → Workers AI**.
2. Busca la opción **"REST API"** (*"Call Workers AI from any deployment using the REST API"*) y ábrela.
3. En la sección **"Get Account ID"** aparece tu Account ID. Cópialo.

> 💡 Truco: el Account ID también aparece en la dirección del navegador:
> `https://dash.cloudflare.com/`**`ESTE_ES_TU_ACCOUNT_ID`**`/home`

### 5.3 Crear el token (la "API key")
1. En esa misma página (**Workers AI → REST API**), pulsa **"Create a Workers AI API Token"**.
2. Deja los permisos que trae por defecto: **Workers AI → Read** y **Workers AI → Edit**, solo para tu cuenta.
3. Pulsa **"Create API Token"**.
4. **Copia el token** (empieza por `cfut_…`). ⚠️ **Cloudflare lo muestra UNA sola vez.**
   Guárdalo en un lugar seguro hasta el paso 2. No lo pegues en chats ni lo subas a GitHub.

---

## 6. Paso 2: instalación en Linux (Ubuntu / Debian)

Todo se hace en la **Terminal** (`Ctrl + Alt + T`).

### 6.1 Crear la carpeta en el escritorio y poner los archivos
```bash
mkdir -p "$(xdg-user-dir DESKTOP)/mcp-imagenes/imagenes"
```
> `xdg-user-dir DESKTOP` encuentra tu escritorio, se llame `Escritorio` o `Desktop`.

Copia `servidor_imagenes.py` y `configurar_claude.py` dentro de esa carpeta. Si los descargaste:
```bash
mv "$(xdg-user-dir DOWNLOAD)"/servidor_imagenes.py "$(xdg-user-dir DOWNLOAD)"/configurar_claude.py \
   "$(xdg-user-dir DESKTOP)/mcp-imagenes/"
```

### 6.2 Instalar uv
```bash
sudo apt install -y curl
curl -LsSf https://astral.sh/uv/install.sh | sh
```
**Cierra la Terminal y ábrela de nuevo**, y comprueba:
```bash
which uv      # debe mostrar algo como /home/TU_USUARIO/.local/bin/uv
```

### 6.3 Probar que el servidor arranca
```bash
uv run "$(xdg-user-dir DESKTOP)/mcp-imagenes/servidor_imagenes.py"
```
La primera vez descarga las librerías (`Installed XX packages…`). **Si se queda quieto sin errores, funciona**:
está esperando a que Claude le hable. Ciérralo con **`Ctrl + C`**.

### 6.4 Cerrar Claude Desktop por completo
Menú de la app (tres rayas, arriba a la izquierda) → **Archivo → Salir**.
Si el icono sigue en el dock, clic derecho → **Salir**. **Cerrar la ventana con la X no basta.**

### 6.5 Conectar el servidor a Claude Desktop
```bash
cd "$(xdg-user-dir DESKTOP)/mcp-imagenes"
uv run configurar_claude.py
```
El script te pregunta el **Account ID** y el **token** (el token no se ve mientras lo pegas; es normal).
Hace una copia de seguridad de tu configuración y agrega el servidor sin borrar nada.

<details>
<summary>¿Prefieres hacerlo a mano? (click aquí)</summary>

El archivo de configuración en Linux es `~/.config/Claude/claude_desktop_config.json`.
Con Claude Desktop **cerrado**, agrega el bloque `mcpServers` al final del JSON (sin borrar lo que ya tiene):

```json
{
  "...lo que ya tenía el archivo...": "...",
  "mcpServers": {
    "generador-imagenes": {
      "command": "/home/TU_USUARIO/.local/bin/uv",
      "args": ["run", "/home/TU_USUARIO/Desktop/mcp-imagenes/servidor_imagenes.py"],
      "env": {
        "CLOUDFLARE_ACCOUNT_ID": "TU_ACCOUNT_ID",
        "CLOUDFLARE_API_TOKEN": "TU_TOKEN",
        "OUTPUT_DIR": "/home/TU_USUARIO/Desktop/mcp-imagenes/imagenes"
      }
    }
  }
}
```
- Las rutas deben ser **completas** (empezar por `/home/…`). **No** uses `~` ni `$HOME`.
- Comprueba que el JSON quedó bien:
  `python3 -m json.tool ~/.config/Claude/claude_desktop_config.json > /dev/null && echo "JSON OK"`
</details>

### 6.6 Abrir Claude Desktop y verificar
Abre la app → **Settings → Desktop app → Extensions** → sección **Local MCP servers**.
Debe aparecer **`generador-imagenes`** con el estado **Running**. ✅

Sigue al [Paso 3](#9-paso-3-probarlo-en-claude-desktop).

---

## 7. Paso 2 (alternativo): instalación en Windows

Usa **PowerShell** (búscalo en el menú Inicio).

1. **Carpeta:** en el escritorio crea la carpeta `mcp-imagenes` y pon dentro los dos `.py`.
   - ⚠️ En muchos PC el escritorio está dentro de OneDrive (`C:\Users\TU_USUARIO\OneDrive\Escritorio`).
     Abre la carpeta y copia la ruta desde la barra de direcciones del Explorador.
   - Activa *Vista → Mostrar → Extensiones de nombre de archivo* y revisa que no quedó como `servidor_imagenes.py.txt`.
2. **Instalar uv:**
   ```powershell
   powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
   ```
   Cierra y abre PowerShell. Comprueba con **`where.exe uv`** (en PowerShell, `where` solo hace otra cosa).
3. **Probar el servidor:** `uv run "RUTA\mcp-imagenes\servidor_imagenes.py"`. Si se queda quieto, funciona. `Ctrl + C`.
4. **Cerrar Claude Desktop por completo:** icono de Claude junto al reloj → clic derecho → **Salir**.
5. **Conectar:**
   ```powershell
   cd "RUTA\mcp-imagenes"
   uv run configurar_claude.py
   ```
   (La configuración de Windows está en `%APPDATA%\Claude\claude_desktop_config.json`; si la editas a mano, las `\` van dobles: `C:\\Users\\…`).
6. Abre Claude Desktop y verifica en **Settings → Developer / Extensions → Local MCP servers**.

---

## 8. Paso 2 (alternativo): instalación en macOS

1. Crea `~/Desktop/mcp-imagenes` y pon dentro los dos `.py`.
2. Instala uv: `curl -LsSf https://astral.sh/uv/install.sh | sh` y abre una Terminal nueva.
3. Prueba: `uv run ~/Desktop/mcp-imagenes/servidor_imagenes.py` → `Ctrl + C`.
4. Cierra Claude Desktop (**Cmd + Q**).
5. `cd ~/Desktop/mcp-imagenes && uv run configurar_claude.py`
   (configuración en `~/Library/Application Support/Claude/claude_desktop_config.json`).
6. Abre Claude Desktop y verifica que el servidor esté en **Running**.

---

## 9. Paso 3: probarlo en Claude Desktop

Abre un **chat nuevo en la app de escritorio** y escribe:

> Usa generador-imagenes para crear una taza de café sobre una mesa de madera, formato 16:9.

- La primera vez Claude pide permiso para usar la herramienta → **Permitir** (o "Permitir siempre").
- La imagen sale en el chat y queda guardada en `mcp-imagenes/imagenes/`.
- En la respuesta debe decir **"Proveedor: Cloudflare Workers AI"**.
  Si dice *Pollinations*, revisa la sección de errores.

**Tips para pedir:**
- Di siempre el formato: `1:1`, `16:9`, `9:16`, `4:3`, `3:4`, `3:2`, `2:3`, `4:5`, `5:4`, `21:9`.
- Pide **"calidad 4"** para pruebas rápidas y **"calidad 8"** para la imagen final.
- Si tienes otros conectores de imágenes (por ejemplo Canva), di explícitamente **"usa generador-imagenes"**.

---

## 10. ¿Cuántas imágenes alcanzo a hacer gratis?

Cloudflare regala **10.000 neuronas al día**. Una imagen de 1024×1024 gasta 4,8 neuronas por cada cuadro
de 512×512 (son 4) + 9,6 neuronas por cada paso de calidad:

| Calidad (pasos) | Neuronas por imagen | Imágenes al día (aprox.) |
|---|---|---|
| 4 (rápida) | ~58 | ~170 |
| **6 (por defecto)** | **~77** | **~130** |
| 8 (máximo detalle) | ~96 | ~104 |

- La **proporción no cambia el costo**: el 16:9 o 9:16 se recorta de una imagen cuadrada.
- La cuota **se reinicia a las 00:00 UTC** (7:00 p. m. en Colombia) y no se acumula.
- Si se acaba, **no te cobran**: el servidor pasa solo a **Pollinations** (más lento y con marca de agua)
  hasta que Cloudflare se reinicie.

---

## 11. Explicación del código (`servidor_imagenes.py`) por bloques

### Bloque 1: Cabecera de dependencias
```python
# /// script
# requires-python = ">=3.10"
# dependencies = ["mcp>=1.2,<2", "pillow>=10"]
# ///
```
Le dice a **uv** qué librerías necesita el script. Con `uv run` se descargan solas, sin `pip install`.
- `mcp` → la librería oficial para crear servidores MCP. Se fija `<2` porque la versión 2 cambió los nombres.
- `pillow` → para abrir, recortar y guardar imágenes.

### Bloque 2: Importaciones
Trae lo necesario: `json` y `base64` (leer las respuestas de la API), `urllib` (hacer peticiones a internet
sin librerías extra), `pathlib` y `datetime` (rutas y nombres de archivo), `FastMCP` e `Image` (crear el servidor
y devolver imágenes a Claude) y `PIL` (procesar la imagen).

### Bloque 3: Configuración
```python
CF_ACCOUNT = os.environ.get("CLOUDFLARE_ACCOUNT_ID", "")
CF_TOKEN   = os.environ.get("CLOUDFLARE_API_TOKEN", "")
CF_MODEL   = "@cf/black-forest-labs/flux-1-schnell"
CARPETA    = OUTPUT_DIR o ~/Imagenes_Claude
PROPORCIONES = {"1:1": (1, 1), "16:9": (16, 9), ...}
```
Lee los datos **desde variables de entorno** (las que pone `configurar_claude.py` en la sección `env`),
así el token **no queda escrito dentro del código**. También define el modelo, la carpeta de salida y la lista
de proporciones permitidas. `mcp = FastMCP("generador-imagenes")` crea el servidor con ese nombre.

### Bloque 4: Utilidades (funciones de apoyo)
| Función | Qué hace |
|---|---|
| `_ruta_salida()` | Arma el nombre del archivo a partir del prompt + fecha y hora (ej. `taza_cafe_20261215_123737.png`) |
| `_recortar()` | Recorta la imagen **desde el centro** para lograr la proporción pedida (FLUX entrega cuadrada) |
| `_http()` | Hace la petición a internet y, si falla, devuelve un error claro con el código (401, 429, etc.) |

### Bloque 5: Proveedores (de dónde sale la imagen)
- **`_cloudflare()`** → manda un `POST` a
  `https://api.cloudflare.com/client/v4/accounts/{ACCOUNT_ID}/ai/run/@cf/black-forest-labs/flux-1-schnell`
  con el token en el encabezado `Authorization: Bearer …` y el cuerpo `{"prompt": …, "steps": …}`.
  Cloudflare responde un JSON con la imagen en **base64**, que se decodifica a bytes.
- **`_pollinations()`** → plan B gratuito sin cuenta: pide la imagen por URL
  (`https://image.pollinations.ai/prompt/...`) con el ancho y alto según la proporción.

### Bloque 6: Herramientas MCP (lo que Claude puede usar)
Cada función con el decorador **`@mcp.tool()`** se convierte en una herramienta para Claude.
El texto entre `"""…"""` (docstring) es **lo que Claude lee** para saber cuándo y cómo usarla.

- **`generar_imagen(prompt, proporcion, nombre_archivo, calidad)`**
  1. Valida la proporción y limita la calidad entre 1 y 8.
  2. Intenta con Cloudflare; si falla (o no está configurado), intenta con Pollinations.
  3. Recorta, guarda el PNG en la carpeta y crea una vista previa JPEG.
  4. Devuelve a Claude un texto (proveedor, tamaño, ruta) **y la imagen** para que la vea.
- **`carpeta_de_imagenes()`** → lista las últimas 20 imágenes guardadas.
- **`estado_del_generador()`** → dice si Cloudflare está configurado y cuánta cuota hay.

### Bloque 7: Arranque
```python
if __name__ == "__main__":
    mcp.run()
```
Inicia el servidor en modo **stdio**: se queda escuchando lo que Claude Desktop le manda por la entrada estándar.
Por eso, al probarlo en la terminal, "se queda quieto": **está esperando a Claude**, no está colgado.

### ¿Y `configurar_claude.py`?
Detecta tu sistema operativo y la ruta del archivo de configuración de Claude Desktop, encuentra `uv`,
te pide el Account ID y el token, **hace una copia de seguridad** y agrega el bloque `mcpServers`
sin borrar las preferencias que la app ya tenía guardadas.

---

## 12. Errores que nos salieron y cómo se solucionan

| Síntoma | Causa | Solución |
|---|---|---|
| `ModuleNotFoundError: No module named 'mcp.server.fastmcp'` | La librería `mcp` versión 2 cambió los nombres | El script ya fija `mcp>=1.2,<2`. No quites ese `<2`. |
| Al correr el servidor en la terminal "se queda quieto" | Es normal: espera a Claude | Si no hay error, funciona. `Ctrl + C` para salir. |
| Busqué el conector en **Plugins** y no aparece | Los MCP locales no salen en la tienda | Míralo en **Settings → Desktop app → Extensions → Local MCP servers**. |
| Dice **"No servers added"** aunque edité la configuración | Claude Desktop estaba abierto y **sobrescribió el archivo** al guardar sus preferencias | **Cierra la app por completo (Salir)** antes de editar, vuelve a correr `configurar_claude.py` y luego ábrela. |
| El servidor no arranca / no aparece | Ruta con `~` o `$HOME`, ruta mal copiada o coma de más en el JSON | Usa rutas completas. Valida el JSON (ver sección 6.5). Revisa **View logs** o `~/.config/Claude/logs/mcp*.log`. |
| En PowerShell `where uv` no muestra nada | `where` en PowerShell es otro comando | Usa **`where.exe uv`**. |
| Error **429 "limit: 0"** con Gemini | La API de Gemini **no tiene cuota gratis para imágenes** (ni con Google AI Pro; los créditos exigen prepago) | Por eso este proyecto usa **Cloudflare**. |
| Claude usó **Canva** u otro conector en vez de este | Tenía varias herramientas de imágenes | Escribe "**usa generador-imagenes**" o apaga los otros conectores en **+ → Conectores**. |
| La imagen sale con **marca de agua de Pollinations** | Cloudflare falló (token o ID mal, cuota agotada) y entró el respaldo | Revisa el mensaje "Cloudflare falló (…)" en el resultado. Si es cuota, espera a las 7 p. m. (Colombia). |
| Cloudflare responde error por el parámetro `seed` | El modelo no acepta `seed` | Ya está corregido: el servidor solo envía `prompt` y `steps`. |

**Ver los registros (logs):**
- Linux: `tail -n 40 ~/.config/Claude/logs/mcp*.log`
- Windows: `%APPDATA%\Claude\logs\`
- macOS: `~/Library/Logs/Claude/`
- O en la app: **Settings → Desktop app → Extensions → generador-imagenes → View logs**.

---

## 13. Seguridad: cuida tu token

- **Nunca subas tu token ni tu `claude_desktop_config.json` a GitHub**, ni lo pegues en chats compartidos.
  Este repositorio no incluye ningún token: cada persona usa el suyo.
- Si tu token quedó expuesto, **renuévalo**: Cloudflare → tu perfil → **API Tokens** → token de Workers AI →
  **Roll** (anula el viejo y te da uno nuevo). Luego cierra Claude Desktop y vuelve a correr `configurar_claude.py`.
- El token creado con el botón de Workers AI **solo tiene permisos de Workers AI**, no puede tocar el resto de tu cuenta.

---

### Créditos
Hecho con Claude Desktop + MCP. Modelo de imágenes **FLUX.1 [schnell]** de Black Forest Labs,
servido por **Cloudflare Workers AI**; respaldo con **Pollinations.ai**.
# MCP-IMAGENES
