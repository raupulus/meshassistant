
DEBUG = False

## Interfaz serial
SERIAL_DEVICE_PATH = '/dev/cu.usbserial-212110'

## Traces (configurables por variables de entorno)
ENABLE_TRACES = False                 # Si es False, el cron no encola traces automáticos
TRACES_HOPS = 2                       # Hops máximos permitidos para traces (<=)
TRACES_RELOAD_INTERVAL = 120          # Horas para repetir nodos normales tras un éxito (5 días)
TRACES_RETRY_INTERVAL = 24            # Horas para reintentar un nodo normal tras un fallo (24h)
TRACES_PEAK_START_HOUR = 8            # Inicio de franja diurna de alta actividad (08:00 AM)
TRACES_PEAK_END_HOUR = 23             # Fin de franja diurna de alta actividad (23:00 PM)
TRACES_INTERVAL_PEAK = 60             # Intervalo diurno entre trazas a clientes (60 min = 1 por hora)
TRACES_INTERVAL_OFFPEAK = 5           # Intervalo nocturno entre trazas a clientes (5 min)
TRACES_TIMEOUT_PEAK = 30.0            # Timeout de radio para traces durante el día (segundos)
TRACES_TIMEOUT_OFFPEAK = 60.0         # Timeout de radio para traces durante la noche (segundos)

## Api para Chistes, habilitado solo si tiene API key
CHISTES_API_ENABLED = False
CHISTES_API_KEY = ''
CHISTES_URL_UPLOAD = 'https://tuweb/chiste/add'
CHISTES_URL_DOWNLOAD = 'https://tuweb/chiste/get'
CHISTES_EXCLUDE_GROUPS = [5]  # Excluye canal 'sos' (índice 5)

## API propia centralizada de meteorología y mareas (opcional).
## Si WEATHER_API_ENABLED = True y se definen URL y TOKEN, el bot obtiene observación,
## avisos, previsión diaria/horaria, boletín marítimo, mareas y narrativas provinciales
## desde tu propio servidor sin necesitar AEMET_API_KEY en la Raspberry Pi.
## Contrato genérico documentado en docs/info/19-api-clima-propia.md
WEATHER_API_ENABLED = False
WEATHER_API_URL = ''              # Ej: 'https://tu-api.ejemplo.com/api/v2/weather-station-official'
WEATHER_API_TOKEN = ''            # Bearer token de lectura (ability: weatherstation:read)
WEATHER_API_CITY = 'chipiona'     # Slug de ciudad/municipio configurado en tu API
WEATHER_API_PROVINCE = 'cadiz'    # Slug de provincia por defecto
WEATHER_API_TIMEOUT = 15          # Timeout HTTP en segundos
WEATHER_API_FAST_SYNC_MIN = 10    # Cadencia (min) para observación + avisos + terremotos (?sections=observation,warnings,earthquakes)
WEATHER_API_FULL_SYNC_MIN = 180   # Cadencia (min) para parte completo + narrativas provinciales

## Alertas sísmicas automáticas por radio (requiere WEATHER_API_ENABLED = True)
EARTHQUAKE_ALERTS_ENABLED = True          # Emite alertas automáticas por radio solo para sismos relevantes cercanos
EARTHQUAKE_ALERT_CHANNELS = []            # Canales destino (si vacío, reutiliza AEMET_CHANNELS)
EARTHQUAKE_ALERT_MIN_MAGNITUDE = 3.5      # Magnitud mínima (>=) para emitir aviso por radio
EARTHQUAKE_ALERT_LEVELS = ['high']        # Niveles de alerta del API que siempre disparan aviso (p. ej. ['high'])
EARTHQUAKE_ALERT_MAX_DISTANCE_KM = 120    # Distancia máxima (km) al municipio de referencia (0 = sin límite)
EARTHQUAKE_ALERT_MAX_AGE_HOURS = 12       # Antigüedad máxima (horas) para evitar avisos históricos tras arranques

## Aemet, habilitado solo si tiene API key (fallback clásico si WEATHER_API_ENABLED = False)
AEMET_API_KEY = ''
AEMET_CHANNELS = [6]
AEMET_PROVINCE = 'Cadiz' # Provincia para la predicción/avisos (nombre o código INE 2 dígitos)
AEMET_CITY = 'Chipiona' # Municipio de fallback si no hay predicción provincial
AEMET_CITY_CODE = '11016' # Código INE (5 dígitos) del municipio; '' para autodetectar por nombre
AEMET_PERIOD = 'Day' # Cadencia de descarga del clima y publicación: Hour, Three_hour, Six_hour, Day
AEMET_HOUR_MIN = 8
AEMET_HOUR_MAX = 22
AEMET_FORECAST_DAYS = 4 # Días de previsión municipal a descargar para /prevision (1-7)
AEMET_EXPIRY_WARNING_DAYS = 10 # Días antes de expirar la API Key para empezar a alertar
AEMET_EXPIRY_WARNING_CHANNELS = ['raupulus'] # Canales por los que avisar de la caducidad (nombres o índices)
AEMET_MARITIME_COAST_CODE = '42' # Código de costa AEMET (42 = Andalucía Occidental y Ceuta / Cádiz)
AEMET_OBSERVATION_STATION = '5972X' # Estación meteorológica física para /tiempo real (5972X Cádiz, 5960X Rota)


## Comandos con fallback en vivo (/marea, /prevision): cada cuántos minutos como
## mucho se permite una petición a Internet desde el propio comando. Evita
## bloquear el hilo de recepción en cada uso; entre medias se sirve lo que haya
## en BD o, para mareas, la estimación offline.
ONDEMAND_REFRESH_MIN = 10

## Ubicación geográfica (para /sol, /luna y /marea). Por defecto: Chipiona
LOCATION_NAME = 'Chipiona'
LOCATION_LAT = 36.7361
LOCATION_LON = -6.4358
LOCATION_TZ = 'Europe/Madrid'  # zona horaria IANA (gestiona el horario de verano)

## Nodo local del bot (conectado por UART/Serial).
## Opcional: si se deja vacío se autodetecta automáticamente al conectar por puerto serie.
## Permite especificar un ID ('!xxxxxxxx') o varios separados por comas / lista (ej. tras cambios de firmware).
LOCAL_NODE_ID = ''
LOCAL_NODE_SHORT_NAME = ''  # Opcional: nombre corto del nodo local (ej. 'BOT0')

## Nodo pasarela propio (azotea) por el que el bot sale a la malla.
## /snr muestra la señal de este nodo (nombre corto) como referencia principal.
MESH_GATEWAY_SHORT_NAME = 'RAU0'

## Nodo base para descontar salto en /ping (cuando el paquete entra repetido desde azotea)
BASE_NODE_SHORT_NAME = 'RAU0'
BASE_NODE_ID = ''  # Opcional: '!xxxxxxxx'

## Lista de routers/repetidores a vigilar con el comando /routers (nombres cortos o IDs)
ROUTER_NODES = ['RAU0', 'CA12', 'CA13', 'CA01', 'CA02', 'CA03', 'CA04', 'CA05', 'CA16', 'CA23']
ROUTER_MAX_HOPS = 2  # Hops máximos de referencia desde el bot para considerar un router cercano prioritario (0 directos, 1 o 2)
ROUTER_TRACE_START_HOUR = 6           # Hora de inicio preferente para trazas diarias a routers (06:00 AM)
ROUTER_TRACE_INTERVAL_HOURS = 24      # Cadencia diaria tras éxito (24 horas)
ROUTER_TRACE_INTERVAL_SECONDS = 40    # Intervalo entre trazas a routers en la rutina matinal (40 segundos)
ROUTER_TELEMETRY_START_HOUR = 7       # Hora para solicitar telemetría de batería a routers cercanos (07:00 AM)
TRACES_MAX_INACTIVE_DAYS = 7          # Días sin señales cercanas para descartar un nodo de la cola automática
ROUTER_RETRY_SHORT_HOURS = 2          # Reintento rápido ante fallo puntual (horas)
ROUTER_MAX_RETRIES = 3                # Máximo de reintentos rápidos (2h) antes de penalizar
ROUTER_RETRY_LONG_HOURS = 24          # Enfriamiento tras 3 fallos consecutivos (horas)
ROUTERS_MAX_PARTS = 5                 # Límite máximo de mensajes para la respuesta de /routers (def. 5)

## Nodos descartados completamente (nombres cortos, nombres largos o IDs).
## Todo el tráfico entrante de estos nodos (paquetes, telemetría, posiciones, mensajes)
## se descarta en memoria y nunca se almacena en la base de datos local.
DISCARDED_NODES = ['Ben4', 'mesh']

## Mareas (/marea)
## Fuente de descarga vía cron: si TIDES_API_KEY está vacío se usa Open-Meteo
## Marine (gratis, sin key). Si no hay Internet, el comando estima con la Luna.
TIDES_API_KEY = ''        # Opcional: clave de WorldTides (https://www.worldtides.info)
TIDES_PERIOD_MIN = 360    # Cadencia de descarga de mareas en minutos (6 h por defecto)
TIDES_DAYS = 2            # Días de predicción de marea a descargar
TIDES_HWI_MIN = 60        # Solo para la estimación offline: intervalo de establecimiento
                          # del puerto (lunitidal interval) en minutos. Aprox. Cádiz.

## Pasarela Gateway WiFi (WebSockets / IPC en tiempo real)
GATEWAY_WS_HOST = '0.0.0.0'                      # Escucha en red local
GATEWAY_WS_PORT = 8680                           # Puerto WebSocket (868 MHz)
GATEWAY_EVENTS_SOCKET = '/tmp/meshassistant_events.sock'  # Socket Unix DGRAM
GATEWAY_API_TOKEN = ''                           # Opcional: token de autenticación en handshake

## API de Inteligencia Artificial (Asistente de Emergencias RAG en RPi 5)
IA_API_ENABLED = True                            # Si es True, activa el comando /ia
IA_API_URL = 'http://172.18.1.121:8870'          # URL de la API del Asistente de Emergencias
IA_API_TOKEN = ''                                # Bearer token precompartido (API_AUTH_TOKEN)
IA_TIMEOUT = 120                                 # Timeout en segundos para la inferencia del LLM
IA_MAX_QUEUE = 10                                # Máximo de consultas de IA encoladas concurrentemente
IA_CHANNELS = ['Cadiz', 'Chipiona', 'bots', 'raupulus', 'Frikidevs']  # Canales permitidos en grupo (además de privado)

## Control Anti-Abuso y Rate Limiting (Módulo 06)
RATE_LIMIT_MAX_PER_MINUTE = 10                   # Máximo de comandos por nodo en ventana de 60s
RATE_LIMIT_BAN_MINUTES = 15                      # Duración en minutos del primer auto-bloqueo

## Watchdog y Vigilancia del Enlace Serie UART (Módulo 04)
SERIAL_WATCHDOG_ENABLED = True                   # Activa la vigilancia continua del flujo de recepción (RX) serie
SERIAL_WATCHDOG_TIMEOUT_MINUTES = 20             # Minutos sin recibir ningún paquete por serie para forzar reconexión (0 para desactivar)
SERIAL_WATCHDOG_MAX_TRACE_TIMEOUTS = 5           # Traces consecutivos con timeout antes de forzar reconexión preventiva (0 para desactivar)

## Puente MQTT Solo-Uplink desde Python (opcional, no bloqueante, documentado en docs/info/20-mqtt-uplink.md)
## Permite subir a tu propio broker MQTT los paquetes LoRa recibidos por UART sin activar
## el Wi-Fi interno del nodo ni el flag lora.config_ok_to_mqtt hacia terceros.
MQTT_UPLINK_ENABLED = False                      # Activar solo si quieres subir a tu broker MQTT propio
MQTT_UPLINK_HOST = ''                            # Ej: 'mqtt.tu-dominio.ejemplo'
MQTT_UPLINK_PORT = 8883                          # 8883 (TLS) o 1883 (TCP plano)
MQTT_UPLINK_TLS = True                           # True para conexión cifrada TLS (recomendado en puerto 8883)
MQTT_UPLINK_TLS_INSECURE = False                 # Solo True si usas certificado autofirmado en laboratorio
MQTT_UPLINK_USERNAME = ''                        # Usuario MQTT del gateway (ej. '!a1b2c3d4')
MQTT_UPLINK_PASSWORD = ''                        # Contraseña MQTT del gateway
MQTT_UPLINK_ROOT = 'msh/EU_868'                  # Topic raíz Meshtastic
MQTT_UPLINK_GATEWAY_ID = ''                      # Vacío = autodetecta ID del nodo local ('!xxxxxxxx')
MQTT_UPLINK_CHANNELS = ['SFNarrow', 'Andalucia', 'Cadiz', 'sos']  # Lista blanca de canales públicos a subir
MQTT_UPLINK_QUEUE_MAX = 256                      # Tamaño máximo de la cola en RAM (nunca bloquea el bot)
MQTT_UPLINK_MAX_ITEM_AGE_SEC = 300               # Descarta paquetes con más de N s en cola tras un corte largo
MQTT_UPLINK_CONNECT_TIMEOUT = 5                  # Timeout TCP/TLS por intento de conexión (segundos)
MQTT_UPLINK_KEEPALIVE = 30                       # Keepalive MQTT (segundos)
MQTT_UPLINK_BACKOFF_MIN = 2                      # Espera inicial ante caída de red/broker (segundos)
MQTT_UPLINK_BACKOFF_MAX = 60                     # Espera máxima ante caída sostenida (segundos)
MQTT_UPLINK_LOG_INTERVAL_SEC = 300               # Cadencia mínima de logs de aviso mientras el broker está caído