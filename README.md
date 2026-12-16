# ACG LiveHub

Herramienta de escritorio para Windows que recibe eventos de TikTok LIVE, lee comentarios con voz (TTS), reproduce alertas, ejecuta automatizaciones y muestra overlays para OBS/TikTok LIVE Studio.

**Gratis y de código abierto.** Si te gusta, considera [apoyar el proyecto](https://ko-fi.com/arnoldacg) ☕

---

## Requisitos del sistema

- **Sistema operativo**: Windows 10 o Windows 11 (64-bit)
- **Procesador**: Intel Core i3 / AMD Ryzen 3 o superior (recomendado i5 / Ryzen 5)
- **RAM**: 4 GB mínimo, 8 GB recomendado
- **Disco**: ~500 MB libres (más ~100 MB por cada voz de Piper que importes)
- **Conexión a internet**: necesaria para conectar con TikTok LIVE y descargar voces
- **Audio**: cualquier dispositivo de salida (altavoces, auriculares)
- **No necesita Python instalado** (el ejecutable incluye Python y las dependencias)

### Requisitos opcionales

- **OBS Studio** o **TikTok LIVE Studio** (para mostrar los overlays)
- **Piper TTS** (para la lectura de voz; ver [Instalación de Piper](#instalación-de-piper))
- **Una cuenta de TikTok con LIVE habilitado** (para transmitir)

---

## Instalación

1. Descarga el último `.zip` desde [Releases](https://github.com/TU_USUARIO/ACG-LiveHub/releases)
2. Descomprime la carpeta `ACG LiveHub` en cualquier lugar (ej. `C:\Program Files\ACG LiveHub`)
3. Ejecuta `ACG LiveHub.exe`
4. (Opcional) Crea un acceso directo en el escritorio

No requiere instalador. No requiere Python. No requiere permisos de administrador (salvo que quieras instalarlo en `Program Files`).

---

## Instalación de Piper (para TTS)

ACG LiveHub usa **Piper TTS** para la lectura de comentarios con voz. Piper es un binario externo que no se incluye en el ejecutable.

1. Descarga Piper para Windows desde [GitHub Releases de Piper](https://github.com/rhasspy/piper/releases)
2. Extrae `piper.exe` y las DLLs a una carpeta (ej. `C:\Piper`)
3. Añade esa carpeta al **PATH** de Windows:
   - Busca "Variables de entorno" en el menú Inicio
   - Edita la variable `Path` del sistema y añade `C:\Piper`
4. Verifica que funciona abriendo una terminal nueva y ejecutando `piper --help`

### Voces de Piper

Las voces (`.onnx` + `.onnx.json`) se importan desde la app:
- Ve a **VOCES** → **Importar voz**
- Selecciona el `.onnx` y el `.onnx.json` correspondiente

Voces recomendadas (español):
- `es_AR-daniela-high` (argentina, femenina, calidad alta)
- `es_MX-claude-high` (mexicana, femenina, calidad alta)
- `es_ES-sharvard-medium` (española, masculina/femenina, calidad media)
- `es_ES-davefx-medium` (española, masculina, CC0)

Descárgalas desde [Hugging Face - rhasspy/piper-voices](https://huggingface.co/rhasspy/piper-voices).

---

## Uso básico

### 1. Conectar a un LIVE

1. Ve a **CONEXIÓN**
2. Introduce el username de la transmisión (sin `@`)
3. Pulsa **Conectar**

### 2. Configurar la voz (TTS)

1. Ve a **VOCES**
2. Selecciona una voz, ajusta velocidad/tono/volumen
3. Pulsa **Probar voz**

### 3. Configurar alertas

1. Ve a **SONIDOS** → importa tus sonidos (`.mp3`, `.wav`, `.ogg`, `.flac`)
2. Ve a **ALERTAS** → activa las alertas que quieras y selecciona el sonido

### 4. Configurar overlays (para OBS/TikTok LIVE Studio)

1. Ve a **OVERLAYS**
2. Marca las zonas que quieres mostrar (follower, gift, share)
3. Copia la URL del overlay
4. En OBS: **Fuentes** → **+** → **Browser Source** → pega la URL
5. En TikTok LIVE Studio: añade una fuente web con la URL

### 5. Automatizaciones

1. Ve a **AUTOMATIZACIONES**
2. Crea reglas visuales: evento + condición + acciones (sonido, voz, alerta, log)

---

## Comandos y variables disponibles

En las plantillas de texto de alertas y automatizaciones puedes usar:

| Variable | Descripción |
|---|---|
| `{username}` | Nombre del usuario |
| `{message}` | Mensaje del comentario |
| `{gift_name}` | Nombre del regalo |
| `{gift_count}` | Cantidad del regalo |
| `{likes_count}` | Cantidad de likes |

---

## Tecnologías

- **Python 3.10+**
- **PySide6** (interfaz gráfica)
- **qasync** (asyncio + Qt)
- **TikTokLive** (conexión con TikTok LIVE)
- **Piper TTS** (síntesis de voz local)
- **sounddevice** (reproducción de audio TTS)
- **QMediaPlayer** (reproducción de sonidos de alerta)
- **aiohttp** (servidor de overlays HTTP + WebSocket)
- **SQLite** (persistencia local)

---

## Créditos y licencias

### Dependencias

- **PySide6** — LGPL v3
- **qasync** — MIT
- **TikTokLive** — AGPL-3.0 (con excepciones)
- **Piper TTS** — MIT (el motor); las voces tienen sus propias licencias
- **sounddevice** — MIT
- **aiohttp** — Apache 2.0
- **NumPy** — BSD

### Voces de Piper

- **es_AR-daniela-high** — CC BY-SA 4.0 (dataset OpenSLR 61)
- **es_MX-claude-high** — ver MODEL_CARD
- **es_ES-sharvard-medium** — CC BY 3.0
- **es_ES-davefx-medium** — CC0

---

## Licencia

ACG LiveHub se distribuye bajo la licencia **AGPL-3.0**. Ver [LICENSE](LICENSE) para más detalles.

---

## Apoya el proyecto

ACG LiveHub es gratis y de código abierto. Si te gusta y quieres apoyar el desarrollo:

☕ [Ko-fi](https://ko-fi.com/arnoldacg)

---

## Contribuir

¿Encontraste un bug? ¿Quieres añadir una funcionalidad? Abre un [issue](https://github.com/TU_USUARIO/ACG-LiveHub/issues) o un [pull request](https://github.com/TU_USUARIO/ACG-LiveHub/pulls).