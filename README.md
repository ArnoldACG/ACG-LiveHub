# ACG LiveHub

Herramienta de escritorio para Windows que recibe eventos de **TikTok LIVE**, **Twitch** y **Kick** al mismo tiempo, lee comentarios con voz (TTS), reproduce alertas, ejecuta automatizaciones, muestra overlays para OBS/TikTok LIVE Studio y gestiona un cronómetro extensible (Subathon Timer).

**Gratis y de código abierto.** Si te gusta, considera [apoyar el proyecto](https://ko-fi.com/arnoldacg) ☕

---

## Requisitos del sistema

- **Sistema operativo**: Windows 10 o Windows 11 (64-bit)
- **Procesador**: Intel Core i3 / AMD Ryzen 3 o superior (recomendado i5 / Ryzen 5)
- **RAM**: 4 GB mínimo, 8 GB recomendado
- **Disco**: ~1 GB libres (el `.exe` incluye Piper, Kokoro, y los recursos)
- **Conexión a internet**: necesaria para conectar con las plataformas
- **Audio**: cualquier dispositivo de salida (altavoces, auriculares)
- **No necesita Python instalado** (el ejecutable incluye Python y las dependencias)

### Requisitos opcionales

- **OBS Studio** o **TikTok LIVE Studio** (para mostrar los overlays)
- **Una cuenta de TikTok con LIVE habilitado** (para transmitir)
- **Cuenta de Twitch** (para conectar con Twitch)
- **Cuenta de Kick** (para conectar con Kick)

---

## Instalación

1. Descarga el último `.zip` desde [Releases](https://github.com/ArnoldACG/ACG-LiveHub/releases)
2. Descomprime la carpeta `ACG LiveHub` en cualquier lugar (ej. `C:\Program Files\ACG LiveHub`)
3. Ejecuta `ACG LiveHub.exe`
4. (Opcional) Crea un acceso directo en el escritorio

No requiere instalador. No requiere Python. No requiere permisos de administrador (salvo que quieras instalarlo en `Program Files`).

---

## Plataformas soportadas

### TikTok LIVE
- **Campo**: nombre de usuario sin `@` (ej. `midonadofan`)
- **Requiere**: que el streamer esté en vivo
- **Nota**: TikTokLive usa reverse engineering. Si TikTok bloquea la conexión (`DEVICE_BLOCKED`), espera unos minutos y reintenta.

### Twitch
- **Campo**: nombre del canal (ej. `ibai`)
- **Conexión anónima** (no requiere OAuth para leer chat público)
- **Eventos**: chat, suscripciones, bits (cheer), raids

### Kick
- **Campo**: `chatroom_id` numérico (o `chatroom_id:channel_id`)
- **Cómo obtener el `chatroom_id`**:
  1. Abre `https://kick.com/api/v2/channels/NOMBRE_DEL_CANAL` en tu navegador
  2. Busca `"chatroom":{"id":` en el JSON
  3. Copia el número que sigue
- **Nota**: Kick cambió su sistema de chat en octubre de 2026 (de Pusher a Centrifugo). Usa `kicksdk-py`. La API pública de Kick está protegida por Cloudflare, por eso necesitas el `chatroom_id` numérico.

### Conexión simultánea
Puedes conectar las 3 plataformas a la vez. Los eventos se normalizan y se procesan juntos (chat, alertas, cronómetro, overlays).

---

## Motores TTS

ACG LiveHub incluye dos motores de voz:

- **Piper** (por defecto): ligero y rápido. Usa las voces `.onnx` que tengas en `assets/voices/`.
- **Kokoro**: mejor calidad de voz. Incluye 3 voces en español (`ef_dora`, `em_alex`, `em_santa`).

**Kokoro viene incluido en el ejecutable.** No necesitas instalar nada adicional: el modelo, las voces y todas las dependencias van dentro del `.exe`. Solo tienes que seleccionar "Kokoro" en la página de **VOCES** y elegir una voz.

### Voces de Piper

Las voces (`.onnx` + `.onnx.json`) se importan desde la app:
- Ve a **VOCES** → **Importar voz** (solo disponible si el motor es Piper)
- Selecciona el `.onnx` y el `.onnx.json` correspondiente

Voces recomendadas (español):
- `es_AR-daniela-high` (argentina, femenina, calidad alta)
- `es_MX-claude-high` (mexicana, femenina, calidad alta)
- `es_ES-sharvard-medium` (española, masculina/femenina, calidad media)
- `es_ES-davefx-medium` (española, masculina, CC0)

Descárgalas desde [Hugging Face - rhasspy/piper-voices](https://huggingface.co/rhasspy/piper-voices).

### Voces por plataforma

Puedes configurar una voz diferente para cada plataforma (TikTok, Twitch, Kick):
- Ve a **VOCES** → **Perfil de plataforma** → selecciona la plataforma
- Configura la voz y parámetros para esa plataforma
- Marca "Usar configuración global" si quieres que use la global

---

## Uso básico

### 1. Conectar a una o varias plataformas

1. Ve a **CONEXIÓN**
2. Introduce el usuario/canal en cada plataforma que quieras conectar
3. Pulsa **Conectar** en cada una

### 2. Configurar la voz (TTS)

1. Ve a **VOCES**
2. Selecciona el motor (Piper o Kokoro)
3. Selecciona una voz, ajusta velocidad/tono/volumen
4. Pulsa **Probar voz**

### 3. Configurar el filtro de lectura por rol

En **CHAT** → **Leer solo**:
- **Todos**: lee todos los comentarios
- **Solo subs**: solo lee comentarios de suscriptores
- **Solo subs + mods**: solo lee comentarios de suscriptores o moderadores

### 4. Configurar alertas

1. Ve a **SONIDOS** → importa tus sonidos (`.mp3`, `.wav`, `.ogg`, `.flac`)
2. Ve a **ALERTAS** → activa las alertas que quieras y selecciona el sonido
3. Si una alerta está activada y no tiene sonido configurado, suena el `bip` por defecto

### 5. Configurar overlays (para OBS/TikTok LIVE Studio)

1. Ve a **OVERLAYS**
2. Marca las zonas que quieres mostrar (follower, gift, share)
3. Copia la URL del overlay
4. En OBS: **Fuentes** → **+** → **Browser Source** → pega la URL
5. En TikTok LIVE Studio: añade una fuente web con la URL

Overlays disponibles:
- `/overlay/notifications?show=follower,gift,share&duration=3000`
- `/overlay/like`
- `/overlay/chat`
- `/overlay/timer`

### 6. Cronómetro extensible (Subathon Timer)

1. Ve a **CRONÓMETRO**
2. Configura el tiempo inicial, tope máximo, y las reglas por plataforma
3. Pulsa **Iniciar**
4. Los eventos (regalos, subs, bits, follows) suman tiempo automáticamente
5. Overlay: `http://127.0.0.1:8080/overlay/timer`

### 7. Automatizaciones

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
- **PySide6 6.8.3** (interfaz gráfica)
- **qasync** (asyncio + Qt)
- **TikTokLive** (conexión con TikTok LIVE)
- **kicksdk-py** (conexión con Kick vía Centrifugo)
- **aiohttp** (Twitch IRC sobre WebSocket + servidor de overlays)
- **Piper TTS** (síntesis de voz local, ligero)
- **Kokoro TTS** (síntesis de voz local, mejor calidad)
- **onnxruntime** (motor de inferencia para Kokoro)
- **sounddevice** (reproducción de audio TTS)
- **QMediaPlayer** (reproducción de sonidos de alerta)
- **SQLite** (persistencia local)

---

## Créditos y licencias

### Dependencias

- **PySide6** — LGPL v3
- **qasync** — MIT
- **TikTokLive** — AGPL-3.0 (con excepciones)
- **kicksdk-py** — MIT
- **aiohttp** — Apache 2.0
- **Piper TTS** — MIT (el motor); las voces tienen sus propias licencias
- **Kokoro TTS** — Apache 2.0
- **onnxruntime** — MIT
- **sounddevice** — MIT
- **NumPy** — BSD

### Voces de Piper

- **es_AR-daniela-high** — CC BY-SA 4.0 (dataset OpenSLR 61)
- **es_MX-claude-high** — ver MODEL_CARD
- **es_ES-sharvard-medium** — CC BY 3.0
- **es_ES-davefx-medium** — CC0

### Voces de Kokoro

- **ef_dora**, **em_alex**, **em_santa** — Apache 2.0 (incluidas en el modelo)

---

## Limitaciones conocidas

- **TikTok `DEVICE_BLOCKED`**: TikTokLive puede ser bloqueado por TikTok si conectas/desconectas muy rápido. Espera unos minutos.
- **Kick**: necesitas el `chatroom_id` numérico (la API pública está protegida por Cloudflare).
- **MP3 con cover JPEG adjunta**: el `QMediaPlayer` de Qt 6.8.x a veces no reproduce MP3 con imagen adjunta. Conviértelo a `.wav` o `.ogg` si no suena.
- **RR y Ñ en Piper**: algunas voces de Piper no tienen los fonemas `rr` y `ñ` en su mapa. Suenan como `r` y `n`. Kokoro no tiene este problema.

---

## Licencia

ACG LiveHub se distribuye bajo la licencia **AGPL-3.0**. Ver [LICENSE](LICENSE) para más detalles.

---

## Apoya el proyecto

ACG LiveHub es gratis y de código abierto. Si te gusta y quieres apoyar el desarrollo:

☕ [Ko-fi](https://ko-fi.com/arnoldacg)

---

## Contribuir

¿Encontraste un bug? ¿Quieres añadir una funcionalidad? Abre un [issue](https://github.com/ArnoldACG/ACG-LiveHub/issues) o un [pull request](https://github.com/ArnoldACG/ACG-LiveHub/pulls).
