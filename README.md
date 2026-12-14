# ACG Live Studio

Aplicación de escritorio para notificaciones e interacción de transmisiones en vivo de TikTok LIVE.

## Estado Actual (Fase 1)

✅ Estructura de proyecto creada
✅ Ventana principal básica con PySide6
✅ Dependencias definidas
✅ Tests básicos preparados

## próximas Fases

- **Fase 2**: Interfaz principal y distribución
- **Fase 3**: Conexión con TikTok LIVE (proveedor)
- **Fase 4**: Recepción y normalización de eventos
- **Fase 5**: Lector de comentarios
- **Fase 6**: Motor TTS y múltiples voces
- **Fase 7**: Alertas y sonidos
- **Fase 8**: Filtros y automatizaciones
- **Fase 9**: Overlays
- **Fase 10**: Integración con OBS y TikTok LIVE Studio
- **Fase 11**: Estadísticas y configuraciones
- **Fase 12**: Optimización y estabilidad
- **Fase 13**: Distribución e instalador

## Requisitos

- Python 3.12
- PySide6
- pytest (para pruebas)

## Instalación

```bash
# Clonar o descargar este repositorio
# Ejecutar instalación de dependencias
pip install -r requirements.txt

# Ejecutar la aplicación
python main.py

# Ejecutar tests
pytest
```

## Advertencias Importantes

- No incluye funcionalidades de streaming, emisión de video o captura
- Solo recibe y procesa eventos de TikTok LIVE
- Modo de conexión simulado disponible para desarrollo

## Licencia

Consultar LICENSE para derechos de uso.