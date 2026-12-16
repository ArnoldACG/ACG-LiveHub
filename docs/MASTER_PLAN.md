# ACG LIVEHUB
## DOCUMENTO MAESTRO DE DESARROLLO
### Versión 1.0 — Especificación funcional y técnica

---

# 1. DESCRIPCIÓN DEL PROYECTO

Nombre: ACG LIVEHUB.

Tipo: Aplicación de escritorio para Windows.

Categoría: Herramienta de notificaciones e interacción para transmisiones en vivo.

Plataforma inicial: TikTok LIVE.

Referencia funcional: TikFinity.

Objetivo: desarrollar una aplicación independiente que permita recibir eventos de TikTok LIVE, gestionar comentarios, leer mensajes mediante voces sintéticas, reproducir alertas, ejecutar automatizaciones y mostrar notificaciones visuales.

ACG LIVEHUB debe ser un producto propio, con identidad visual, código, arquitectura y funcionalidades originales.

No se debe asumir que el desarrollador conoce TikFinity. Todas las características necesarias se encuentran especificadas en este documento.

## 1.1. FILOSOFÍA DEL PRODUCTO

El producto debe ser:

- Fácil de instalar.
- Fácil de configurar.
- Ligero.
- Estable.
- Moderno.
- Modular.
- Personalizable.
- Compatible con diferentes programas de transmisión.
- Preparado para futuras versiones comerciales.

La prioridad es conseguir que las notificaciones y la lectura de comentarios funcionen correctamente en transmisiones reales.

---

# 2. ALCANCE Y LIMITACIONES

ACG LIVEHUB NO es un programa de streaming.

El usuario seguirá transmitiendo desde TikTok LIVE Studio, OBS Studio u otro software compatible.

ACG LIVEHUB solamente recibirá y procesará los eventos de la transmisión.

## 2.1. FUNCIONES INCLUIDAS

- Conexión con TikTok LIVE.
- Recepción de comentarios.
- Lectura TTS.
- Múltiples voces.
- Alertas de seguidores.
- Alertas de regalos.
- Alertas de likes.
- Alertas de compartidos.
- Sistema de sonidos.
- Filtros de comentarios.
- Cola inteligente de mensajes.
- Automatizaciones.
- Comandos personalizados.
- Notificaciones visuales.
- Overlays.
- Integración opcional con OBS.
- Compatibilidad objetivo con TikTok LIVE Studio.
- Estadísticas.
- Historial de eventos.
- Perfiles personalizados.
- Configuración de audio.
- Configuración general.

## 2.2. FUNCIONES EXCLUIDAS

No desarrollar:

- Emisión de vídeo.
- RTMP.
- Captura de cámaras.
- Codificación de vídeo.
- Transmisión en directo.
- Mezclador de vídeo.
- Gestión de escenas.
- Sustitución de OBS.
- Sustitución de TikTok LIVE Studio.
- Plataforma propia de streaming.

No introducir funcionalidades ajenas al objetivo principal.

---

# 3. TECNOLOGÍAS

Utilizar las siguientes tecnologías como base:

| Tecnología | Función |
|---|---|
| Python 3.12 | Lenguaje principal |
| PySide6 | Interfaz gráfica |
| asyncio | Procesamiento asíncrono |
| SQLite | Base de datos |
| WebSockets | Comunicación en tiempo real |
| Piper TTS | Síntesis de voz local |
| OBS WebSocket 5.x | Integración con OBS |
| pytest | Pruebas |
| PyInstaller | Ejecutable de Windows |
| Git | Control de versiones |

Se permite evaluar tecnologías adicionales cuando exista una justificación técnica.

No introducir dependencias innecesarias.

No cambiar la arquitectura principal sin justificarlo.

---

# 4. ARQUITECTURA DEL PROYECTO

El sistema debe dividirse en módulos independientes.

## 4.1. CORE

Responsable de:

- Gestión de eventos.
- Estado de la aplicación.
- Administración de conexiones.
- Comunicación entre módulos.
- Configuración global.
- Sistema de logs.
- Gestión de errores.

## 4.2. PROVIDERS

Responsable de recibir información de las plataformas.

Crear una interfaz base denominada BaseProvider.

Implementar inicialmente TikTokProvider.

La arquitectura debe permitir añadir otros proveedores posteriormente sin modificar el resto de la aplicación.

## 4.3. TTS

Responsable de:

- Motores de voz.
- Cola de reproducción.
- Perfiles.
- Configuración.
- Priorización.
- Gestión de audio.

## 4.4. ALERTS

Responsable de:

- Alertas.
- Sonidos.
- Notificaciones.
- Reglas.
- Animaciones.

## 4.5. AUTOMATION

Responsable de:

- Comandos.
- Reglas.
- Condiciones.
- Acciones.
- Automatizaciones.

## 4.6. INTEGRATIONS

Responsable de:

- OBS WebSocket.
- Servidor local de overlays.
- Comunicación con aplicaciones externas.

## 4.7. DATABASE

Responsable de:

- Configuraciones.
- Perfiles.
- Historial.
- Reglas.
- Preferencias.
- Datos locales.

## 4.8. UI

Responsable de toda la interfaz gráfica.

Separar completamente la interfaz de la lógica de negocio.

---

# 5. CONEXIÓN CON TIKTOK LIVE

Este módulo es la base de todo el proyecto.

Investigar e implementar un proveedor capaz de conectarse a transmisiones de TikTok LIVE y recibir eventos.

Investigar:

- TikTokLive.
- TikTok Live Events.
- Otros proveedores compatibles.

Antes de seleccionar una solución:

1. Revisar documentación.
2. Revisar mantenimiento.
3. Comprobar compatibilidad con Python.
4. Revisar licencias.
5. Revisar condiciones de distribución comercial.
6. Evaluar estabilidad.
7. Probar conexión real.
8. Documentar limitaciones.

No asumir que TikTok dispone de una API pública oficial que permita recibir todos los eventos LIVE.

No solicitar la contraseña de TikTok.

No utilizar métodos inseguros para almacenar sesiones.

Si un proveedor necesita autenticación adicional, documentar claramente el procedimiento y sus riesgos.

## 5.1. FUNCIONES DE CONEXIÓN

- Introducir nombre de usuario de la transmisión.
- Conectar.
- Desconectar.
- Mostrar estado.
- Detectar errores.
- Reconectar automáticamente.
- Configurar límite de reconexiones.
- Detectar transmisión finalizada.
- Mostrar información de conexión.
- Registrar actividad.
- Permitir cambiar de proveedor.

Estados:

- Desconectado.
- Conectando.
- Conectado.
- Reconectando.
- Error.
- Transmisión finalizada.

## 5.2. EVENTOS

Procesar los eventos que el proveedor realmente soporte:

- Comentarios.
- Seguidores.
- Regalos.
- Likes.
- Compartidos.
- Entrada de espectadores.
- Suscripciones, cuando estén disponibles.
- Eventos PK, cuando estén disponibles.

No inventar eventos ni datos que no entregue el proveedor.

Crear un sistema de normalización para que todos los proveedores entreguen eventos con una estructura interna uniforme.

---

# 6. LECTOR DE COMENTARIOS

Crear un módulo completo para recibir, mostrar y leer comentarios.

## 6.1. INTERFAZ

Mostrar:

- Nombre del usuario.
- Avatar cuando esté disponible.
- Mensaje.
- Hora.
- Estado de lectura.
- Información relevante del usuario.

## 6.2. FUNCIONES

- Leer comentarios automáticamente.
- Activar y desactivar lectura.
- Pausar.
- Reanudar.
- Repetir último mensaje.
- Vaciar cola.
- Eliminar mensajes individuales.
- Configurar longitud máxima.
- Filtrar palabras.
- Ignorar usuarios.
- Priorizar usuarios.
- Ignorar mensajes repetidos.
- Configurar tiempo entre mensajes.
- Activar lectura solamente para usuarios seleccionados.
- Mostrar mensajes omitidos.

## 6.3. COLA INTELIGENTE

Crear una cola de reproducción.

Debe:

- Evitar voces simultáneas.
- Respetar prioridades.
- Permitir descartar mensajes antiguos.
- Evitar saturación.
- Permitir pausar y continuar.
- Permitir limpiar la cola.
- Gestionar errores de reproducción.

Implementar límites configurables para evitar que la lectura se acumule indefinidamente.

---

# 7. MOTOR MULTIVOZ

Crear un sistema independiente de síntesis de voz.

Motor inicial: Piper TTS.

No depender de un único motor.

Preparar una arquitectura de adaptadores para incorporar otros motores en futuras versiones.

## 7.1. FUNCIONES

- Seleccionar voz.
- Seleccionar idioma.
- Seleccionar motor.
- Velocidad.
- Volumen.
- Tono cuando sea compatible.
- Prueba de voz.
- Importar voces.
- Detectar voces instaladas.
- Descargar voces compatibles.
- Eliminar voces.
- Guardar perfiles.
- Asignar voces por usuario.
- Asignar voces por evento.

## 7.2. PERFILES DE VOZ

Ejemplos:

- Voz predeterminada.
- Voz femenina.
- Voz masculina.
- Voz personalizada.
- Voz VIP.
- Voz para regalos.
- Voz para usuarios seleccionados.

Las capacidades deben depender del motor utilizado.

## 7.3. GESTIÓN DE AUDIO

- Control de volumen.
- Cola de audio.
- Interrupción.
- Pausa.
- Reanudación.
- Prueba de dispositivos.
- Selección de dispositivo de salida.
- Prevención de reproducción duplicada.

---

# 8. SISTEMA DE ALERTAS

Crear un sistema configurable de notificaciones.

## 8.1. EVENTOS SOPORTADOS

- Nuevo seguidor.
- Regalo recibido.
- Cantidad de regalos.
- Likes.
- Objetivos de likes.
- Compartidos.
- Otros eventos disponibles del proveedor.

## 8.2. CONFIGURACIÓN INDIVIDUAL

Cada alerta debe permitir:

- Activar.
- Desactivar.
- Seleccionar sonido.
- Seleccionar voz.
- Personalizar texto.
- Configurar volumen.
- Configurar duración.
- Seleccionar animación.
- Configurar prioridad.
- Probar alerta.

## 8.3. PLANTILLAS

Crear plantillas personalizables.

Ejemplos:

"¡Gracias {username} por seguirme!"

"{username} envió {gift_name}."

"¡Hemos alcanzado {likes} likes!"

Las variables deben validarse antes de reproducirse.

---

# 9. CENTRO DE SONIDOS

Crear una biblioteca de sonidos.

Funciones:

- Importar archivos de audio.
- Reproducir.
- Detener.
- Previsualizar.
- Ajustar volumen.
- Crear categorías.
- Asignar sonidos a eventos.
- Reproducción aleatoria.
- Configurar concurrencia.
- Crear listas de reproducción.
- Administrar archivos.

Aceptar formatos compatibles como WAV, MP3 y otros que admita el motor de audio seleccionado.

---

# 10. AUTOMATIZACIONES Y COMANDOS

Crear un sistema visual de reglas.

Ejemplo:

Evento: Nuevo seguidor.

Acciones:

1. Mostrar alerta.
2. Reproducir sonido.
3. Reproducir voz.
4. Registrar evento.

Otro ejemplo:

Evento: Usuario envía un regalo.

Condición: Regalo de determinado tipo.

Acción: Reproducir una alerta especial.

Funciones:

- Crear reglas.
- Editar reglas.
- Eliminar reglas.
- Activar y desactivar.
- Configurar condiciones.
- Configurar acciones.
- Asignar prioridades.
- Probar reglas.

No ejecutar código arbitrario enviado por espectadores.

Todas las acciones deben pertenecer a una lista segura de operaciones permitidas.

---

# 11. OVERLAYS Y NOTIFICACIONES VISUALES

Crear un sistema de overlays independiente.

Implementar un servidor local HTTP/WebSocket.

Los overlays deben poder mostrar:

- Seguidores.
- Regalos.
- Likes.
- Compartidos.
- Mensajes seleccionados.
- Objetivos.
- Notificaciones personalizadas.

Permitir:

- Cambiar textos.
- Cambiar imágenes.
- Personalizar colores.
- Configurar animaciones.
- Configurar duración.
- Ocultar elementos.
- Crear diferentes plantillas.

Los overlays deben funcionar mediante direcciones locales y comunicación en tiempo real.

---

# 12. COMPATIBILIDAD CON PROGRAMAS DE TRANSMISIÓN

La aplicación debe ser independiente del software de transmisión.

Compatibilidad objetivo:

1. TikTok LIVE Studio.
2. OBS Studio.

## 12.1. OBS STUDIO

Integración mediante OBS WebSocket 5.x.

Funciones:

- Conectar.
- Desconectar.
- Configurar dirección.
- Configurar puerto.
- Autenticación.
- Comprobar conexión.
- Utilizar Browser Source.
- Mostrar notificaciones visuales.

## 12.2. TIKTOK LIVE STUDIO

Investigar y comprobar los mecanismos de integración disponibles en la versión de TikTok LIVE Studio utilizada.

Evaluar:

- Fuentes web o enlaces disponibles.
- Posibilidad de utilizar overlays locales.
- Compatibilidad de reproducción de audio.
- Comportamiento de las notificaciones.
- Limitaciones de seguridad y red.

No asumir que todas las funciones de Browser Source de OBS están disponibles en TikTok LIVE Studio.

Si existe una limitación, documentarla y ofrecer una alternativa.

## 12.3. AUDIO

La lectura TTS y los sonidos deben poder reproducirse directamente desde ACG LIVEHUB, sin depender de OBS.

Evitar reproducción duplicada si se habilitan fuentes de audio adicionales.

---

# 13. ESTADÍSTICAS E HISTORIAL

Crear un panel de estadísticas.

Mostrar:

- Comentarios recibidos.
- Comentarios leídos.
- Comentarios omitidos.
- Regalos.
- Likes.
- Seguidores.
- Compartidos.
- Eventos.
- Usuarios activos cuando se disponga de información.
- Errores.

Permitir:

- Filtrar por fecha.
- Consultar sesiones anteriores.
- Exportar datos.
- Limpiar historial.
- Configurar retención.

No presentar estimaciones como datos reales.

---

# 14. INTERFAZ GRÁFICA

Utilizar PySide6.

Crear una interfaz moderna, profesional y coherente.

## 14.1. DISEÑO

Tema oscuro predeterminado.

Paleta:

- Fondo gris oscuro.
- Paneles ligeramente más claros.
- Acentos violeta y azul.
- Verde para estados correctos.
- Rojo para errores.

No utilizar coronas ni elementos decorativos innecesarios.

## 14.2. DISTRIBUCIÓN

Barra lateral:

- Inicio.
- Conexión.
- Chat.
- Voces.
- Alertas.
- Sonidos.
- Automatizaciones.
- Overlays.
- Estadísticas.
- Configuración.

Panel superior:

- Estado de conexión.
- Usuario conectado.
- Controles principales.

Panel central:

- Contenido del módulo seleccionado.

Panel auxiliar:

- Actividad reciente.
- Estado de reproducción.
- Cola TTS.

## 14.3. RESOLUCIONES

Optimizar para:

- 1366 × 768.
- 1920 × 1080.

La interfaz debe adaptarse correctamente.

No crear ventanas de prueba como sustituto de la interfaz definitiva.

Todos los botones deben tener acciones funcionales.

---

# 15. BASE DE DATOS

Utilizar SQLite.

Crear tablas para:

- Configuraciones.
- Perfiles.
- Voces.
- Reglas.
- Sonidos.
- Historial.
- Eventos.
- Preferencias.

Guardar datos de forma persistente.

Permitir realizar copias de seguridad.

Evitar almacenar información personal innecesaria.

---

# 16. CONFIGURACIÓN GENERAL

Funciones:

- Tema claro y oscuro.
- Inicio automático opcional.
- Minimizar a bandeja.
- Selección de dispositivo de audio.
- Configuración TTS.
- Configuración de conexión.
- Configuración de overlays.
- Importar perfiles.
- Exportar perfiles.
- Restaurar valores.
- Diagnóstico.
- Logs.
- Actualizaciones.

---

# 17. SEGURIDAD Y PRIVACIDAD

- No solicitar contraseñas de TikTok.
- No incluir claves API en el código.
- No guardar credenciales innecesariamente.
- Validar entradas.
- Evitar ejecución arbitraria.
- Gestionar errores.
- Proteger datos locales.
- Permitir eliminar historial.
- No enviar comentarios a servicios externos sin autorización.
- Informar de las comunicaciones externas.
- Revisar las condiciones de cada proveedor.

---

# 18. ESTRUCTURA DE CARPETAS

Crear una arquitectura modular.

ACG-Live-Studio/

    main.py
    requirements.txt
    README.md
    LICENSE
    .gitignore
    .env.example

    app/

        core/
            event_bus.py
            event_manager.py
            connection_manager.py
            settings_manager.py
            application_state.py

        providers/
            base_provider.py
            tiktok/
                tiktok_provider.py
                event_mapper.py

        tts/
            tts_manager.py
            tts_queue.py
            base_engine.py
            engines/
                piper_engine.py

        alerts/
            alert_manager.py
            sound_manager.py
            alert_rules.py

        automation/
            command_manager.py
            action_manager.py

        integrations/
            obs/
                obs_manager.py

        overlays/
            overlay_server.py
            overlay_manager.py
            templates/

        database/
            database.py
            models.py

        ui/
            main_window.py
            components/
            pages/
            styles/

        utils/
            logger.py
            paths.py

    assets/
        icons/
        sounds/
        voices/

    tests/
        test_events.py
        test_tts.py
        test_alerts.py
        test_database.py

    docs/
        MASTER_PLAN.md
        ARCHITECTURE.md
        FEATURES.md
        ROADMAP.md
        CHANGELOG.md

La estructura puede ampliarse si existe una justificación técnica.

No crear todos los archivos vacíos de forma innecesaria.

---

# 19. PRUEBAS

Utilizar pytest.

Crear pruebas para:

- Recepción de eventos.
- Normalización.
- Conexión.
- Desconexión.
- Reconexión.
- Cola TTS.
- Motores de voz.
- Alertas.
- Sonidos.
- Automatizaciones.
- Base de datos.
- Configuraciones.

Crear un modo de simulación de eventos.

IMPORTANTE:

El modo de simulación sirve exclusivamente para desarrollo y pruebas.

Debe estar claramente identificado y nunca presentarse como conexión real.

Probar eventos reales cuando el proveedor esté disponible.

---

# 20. METODOLOGÍA DE DESARROLLO

Desarrollar por fases.

FASE 1: Preparación del entorno y estructura.

FASE 2: Interfaz principal.

FASE 3: Conexión con TikTok LIVE.

FASE 4: Recepción y normalización de eventos.

FASE 5: Lector de comentarios.

FASE 6: Motor TTS y múltiples voces.

FASE 7: Alertas y sonidos.

FASE 8: Filtros y automatizaciones.

FASE 9: Overlays.

FASE 10: Integración con OBS y pruebas de TikTok LIVE Studio.

FASE 11: Estadísticas y configuraciones.

FASE 12: Optimización y estabilidad.

FASE 13: Distribución e instalador.

No avanzar automáticamente cuando existan errores críticos en la fase actual.

---

# 21. REGLAS OBLIGATORIAS PARA EL AGENTE DE PROGRAMACIÓN

El agente de programación debe respetar estas reglas durante todo el proyecto.

1. Analizar la documentación antes de implementar.
2. No inventar APIs.
3. No inventar métodos.
4. No utilizar funciones ficticias.
5. No marcar funcionalidades simuladas como terminadas.
6. No dejar botones sin funcionamiento.
7. No duplicar código.
8. No introducir dependencias innecesarias.
9. No crear archivos gigantes.
10. Mantener la modularidad.
11. No bloquear la interfaz.
12. Utilizar manejo adecuado de errores.
13. Registrar errores.
14. Escribir pruebas.
15. Ejecutar pruebas.
16. Documentar cambios.
17. Actualizar README.
18. Mantener actualizado CHANGELOG.
19. Utilizar Git.
20. Crear commits en hitos importantes.
21. No eliminar archivos sin autorización.
22. No modificar módulos estables sin verificar sus dependencias.
23. No avanzar a otra fase sin validar la actual.
24. Informar claramente de limitaciones técnicas.
25. Solicitar aprobación cuando una decisión cambie significativamente la arquitectura.

El agente debe actuar como desarrollador profesional, no como generador de código sin supervisión.

---

# 22. DISTRIBUCIÓN

Crear una aplicación instalable para Windows.

Utilizar PyInstaller.

Incluir:

- Ejecutable.
- Recursos.
- Iconos.
- Dependencias.
- Configuración inicial.
- Documentación.
- Instalador.
- Desinstalador.

El programa debe funcionar sin VS Code ni Python instalado en el ordenador del usuario.

Probar en un entorno limpio.

No incluir claves privadas ni credenciales en el ejecutable.

---

# 23. COMERCIALIZACIÓN FUTURA

No desarrollar pagos ni licencias durante las primeras fases.

Primero conseguir una aplicación completamente funcional.

Preparar la arquitectura para futuras ediciones.

EDICIÓN GRATUITA:

- Conexión básica.
- Lector de comentarios.
- Voces básicas.
- Alertas básicas.

EDICIÓN PREMIUM:

- Perfiles avanzados.
- Más opciones de voces.
- Automatizaciones.
- Alertas personalizadas.
- Opciones avanzadas de personalización.
- Estadísticas ampliadas.

Precio inicial objetivo: entre 1 y 2 dólares, sujeto a evaluación.

Preferencia inicial: licencia de pago único.

Evaluar posteriormente costes de mantenimiento, distribución y posibles servicios externos.

No implementar pagos antes de validar el producto.

Revisar las licencias de todas las dependencias, especialmente las que puedan afectar a una distribución comercial cerrada.

---

# 24. CRITERIOS DE ACEPTACIÓN

El proyecto no estará terminado simplemente porque la interfaz se vea bien.

Debe demostrar:

1. Conexión real con TikTok LIVE.
2. Recepción real de comentarios.
3. Recepción de eventos soportados.
4. Lectura correcta mediante TTS.
5. Selección de diferentes voces.
6. Cola inteligente funcional.
7. Alertas funcionales.
8. Sonidos personalizados.
9. Filtros.
10. Persistencia de configuraciones.
11. Overlays funcionales.
12. Integración probada con OBS.
13. Compatibilidad evaluada con TikTok LIVE Studio.
14. Manejo de desconexiones.
15. Pruebas automatizadas.
16. Instalador funcional.
17. Ejecución independiente de VS Code.

Una función solamente puede considerarse terminada después de su implementación y validación.

---

# 25. OBJETIVO FINAL

Construir ACG LIVEHUB como una aplicación de escritorio especializada en notificaciones e interacción de TikTok LIVE.

Debe permitir que cualquier creador pueda conectar su transmisión, recibir comentarios, escuchar mensajes mediante diferentes voces, configurar alertas, reproducir sonidos y automatizar eventos.

El producto debe ser independiente de OBS y TikTok LIVE Studio.

Debe poder utilizarse junto a ellos, sin sustituir sus funciones de transmisión.

PRIORIDADES:

1. Funcionamiento real.
2. Estabilidad.
3. Facilidad de uso.
4. Interfaz profesional.
5. Optimización.
6. Distribución.
7. Comercialización.

No sacrificar calidad por velocidad.

FIN DEL DOCUMENTO MAESTRO.
