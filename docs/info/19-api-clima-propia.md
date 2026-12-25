# 19. API propia centralizada de meteorología y mareas (Contrato genérico)

Este documento define el **contrato HTTP genérico** que soporta `Models/OfficialWeatherClient.py` para centralizar la consulta de datos meteorológicos, avisos adversos, boletín marítimo, mareas y narrativas provinciales en tu propio backend o servidor intermedio, evitando distribuir claves externas (como `AEMET_API_KEY`) en cada Raspberry Pi y reduciendo peticiones duplicadas.

> **Retrocompatibilidad:** Este modo es completamente **opcional**. Si `WEATHER_API_ENABLED = False` (valor por defecto en `env.example.py`) o no se configuran `WEATHER_API_URL` y `WEATHER_API_TOKEN`, el bot continúa utilizando el flujo directo clásico con AEMET OpenData y Open-Meteo Marine.

---

## 1. Configuración en `env.py`

```python
WEATHER_API_ENABLED = True
WEATHER_API_URL = 'https://tu-api.ejemplo.com/api/v2/weather-station-official'
WEATHER_API_TOKEN = 'tu_bearer_token_de_lectura'
WEATHER_API_CITY = 'chipiona'       # Slug de municipio en tu servidor
WEATHER_API_PROVINCE = 'cadiz'      # Slug de provincia por defecto
WEATHER_API_TIMEOUT = 15            # Timeout HTTP (segundos)
WEATHER_API_FAST_SYNC_MIN = 10      # Cadencia en minutos para observación + avisos + terremotos
WEATHER_API_FULL_SYNC_MIN = 180     # Cadencia en minutos para parte completo + narrativas

# Alertas sísmicas automáticas por radio (opcionales)
EARTHQUAKE_ALERTS_ENABLED = True
EARTHQUAKE_ALERT_CHANNELS = []      # Si vacío, reutiliza AEMET_CHANNELS
EARTHQUAKE_ALERT_MIN_MAGNITUDE = 3.5
EARTHQUAKE_ALERT_LEVELS = ['high']
EARTHQUAKE_ALERT_MAX_DISTANCE_KM = 120
EARTHQUAKE_ALERT_MAX_AGE_HOURS = 12
```

---

## 2. Convenciones HTTP y autenticación

- **URL base:** configurable íntegramente por `WEATHER_API_URL` (sin URL fijada en el código fuente).
- **Cabeceras enviadas por el cliente:**
  - `Authorization: Bearer <WEATHER_API_TOKEN>`
  - `Accept: application/json`
  - `User-Agent: meshassistant/1.0`
- **Envelope JSON esperado:**
  ```json
  {
    "success": true,
    "message": "Operación exitosa",
    "data": { ... }
  }
  ```

---

## 3. Endpoints requeridos por el bot

### 3.1 `GET {WEATHER_API_URL}/cities/{city}`

Devuelve el parte completo para el municipio configurado. Admite el parámetro de consulta opcional `?sections=` (lista separada por comas) para pedir solo subconjuntos ligeros en la sincronización rápida (por ejemplo `?sections=observation,warnings`).

Secciones reconocidas por `OfficialWeatherClient`:
- `weather`: resumen del día (`current_temp`, `temp_max`, `temp_min`, `sky_state`, `wind_direction`, `wind_speed_kmh`, `uv_max`, `rain_prob`, `sea_temp`).
- `observation`: observación real en estación (`station_id`, `station_zone`, `station_name`, `observed_at`, `temp`, `temp_min`, `temp_max`, `wind_speed_kmh`, `wind_gust_kmh`, `humidity`, `precipitation_mm`, `pressure_hpa`, `pressure_source`).
- `warnings`: lista de avisos adversos vigentes (sin caducados, sin nivel verde/`Minor` ni `Test`). Cada objeto incluye:
  - `identifier`, `geocode`, `area_name`, `event`, `level` (`amarillo`/`naranja`/`rojo`), `severity`, `probability`, `parameter`, `headline`, `description`, `onset_at`, `expires_at` (ISO 8601 con zona horaria).
- `daily_forecast`: array de hasta 7 días con `date` (`YYYY-MM-DD`), `temp_min`, `temp_max`, `sky_state`, `rain_prob`, `wind_direction`, `wind_speed_kmh`, `uv_max`, `elaborated_at`.
- `hourly_forecast`: array de hasta 24 tramos horarios consecutivos futuros con `starts_at` (ISO 8601 con zona horaria), `ends_at`, `temp`, `sky_state`, `rain_prob`, `rain_mm`, `humidity`.
- `maritime`: boletín marítimo costero (`coast_code`, `zone_id`, `zone_name`, `subzone_id`, `subzone_name`, `sea_state`, `text`, `valid_from`, `valid_until`, `is_valid`).
- `tides`: objeto con `source`, `attribution`, `reference_datum`, `coefficient`, `is_aguaje`, `events` (hoy) y `upcoming_events` (≥ 4 extremos futuros con `type`: `pleamar`/`bajamar`, `happens_at` ISO 8601 con zona horaria y `height_m`).
- `narrative`: texto narrativo provincial (`province_code`, `province_name`, `today`: `{ text, elaborated_at, ... }`, `tomorrow`: `{ text, ... } | null`).
- `earthquakes`: resumen sísmico oficial (p. ej. catálogo IGN) para la provincia consultada (`window_days`, `total`, `counts_by_level`, `highest_alert_level`, `max_magnitude`, `last_synced_at`, `latest` y `events`: lista de sismos con `event_id`, `occurred_at` UTC ISO 8601, `magnitude`, `magnitude_type`, `alert_level` `low`/`medium`/`high`, `depth_km`, `max_intensity`, `is_felt`, `is_offshore`, `location`, `affected_provinces`, `lat`, `lon`, `distance_km`, `detail_url`, `source`).
- `attribution`: metadatos legales obligatorios de las fuentes subyacentes (p. ej. AEMET, Open-Meteo e IGN CC BY 4.0).

### 3.2 `GET {WEATHER_API_URL}/provinces/narratives?per_page=25`

Colección con la narrativa provincial de todas las provincias soportadas (`data: [ { province_slug, province_code, province_name, today, tomorrow } ]`). El bot la usa en su sincronización completa para poblar `/tiempo <provincia>` en una única petición HTTP.

### 3.3 `GET {WEATHER_API_URL}/provinces/{province}/narrative`

Consulta bajo demanda de la narrativa de una provincia concreta (por slug o código INE) si el comando `/tiempo <provincia>` no encuentra un dato reciente en la base de datos local.

### 3.4 `GET {WEATHER_API_URL}/earthquakes` y `GET {WEATHER_API_URL}/provinces/{province}/earthquakes` (opcionales)

Listados paginados de eventos sísmicos con filtros (`days`, `min_alert_level`, `min_magnitude`, `offshore`, `felt_only`, `lat/lon/radius_km`, `per_page`). Los sismos se persisten localmente en la tabla SQLite `ign_earthquakes` deduplicados por `event_id` para responder `/sismos` (`/terremotos`) y el panel web sin depender de red en vivo.

---

## 4. Agrupación y anti-spam de avisos y alertas sísmicas en radio

### 4.1 Avisos meteorológicos (AEMET)
Independientemente de si los avisos llegan desde tu API propia o directamente desde AEMET OpenData:
1. Todo aviso ya caducado (`expires_at <= now`) o de nivel verde/`Minor` se descarta.
2. Cada aviso individual se conserva en la tabla `aemet` para `/avisos` y el panel web.
3. Antes de emitir por radio LoRa (`main.py`), `compact_alerts_for_radio()` agrupa la tanda pendiente por `(fenómeno, nivel)`, fusiona áreas contiguas y une tramos horarios continuos (p. ej. `24/12 04:00–23:59` + `25/12 00:00–09:59` -> `24/12 04:00–25/12 09:59`), eliminando redundancias de texto para evitar ráfagas de mensajes en canales comunitarios.

### 4.2 Alertas sísmicas (IGN)
Para evitar saturar la red LoRa con micro-sismos frecuentes o lejanos, la emisión automática por radio aplica un triple filtro configurable en `env.py`:
1. **Radio máximo (`EARTHQUAKE_ALERT_MAX_DISTANCE_KM`, defecto `120` km):** descarta eventos cuya distancia al municipio de referencia supere el umbral.
2. **Umbral de severidad (`EARTHQUAKE_ALERT_MIN_MAGNITUDE = 3.5` o `alert_level` en `EARTHQUAKE_ALERT_LEVELS = ['high']`):** los sismos leves se almacenan silenciosamente para `/sismos` y la web, sin emitir por radio.
3. **Antigüedad máxima (`EARTHQUAKE_ALERT_MAX_AGE_HOURS = 12`) y deduplicación por `event_id`:** impide emitir eventos históricos tras reinicios o re-emitir cuando el catálogo oficial refina parámetros de un sismo ya avisado.
4. **Compactación de lote ante enjambres (`compact_earthquakes_for_radio`):** si entran varios sismos elegibles en el mismo ciclo de 10 minutos, se emiten resumidos en **1 único mensaje** (destacando el de mayor magnitud y resumiendo el resto, ej. `+2 más M3.5-3.8`), marcando todo el lote como publicado.
