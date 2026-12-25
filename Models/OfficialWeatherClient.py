from __future__ import annotations

import re
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional, Tuple

import requests

from functions import MADRID_TZ, log_p, now_utc, parse_iso_to_utc, sanitize_text


PROVINCE_CODE_TO_SLUG: Dict[str, str] = {
    "04": "almeria",
    "11": "cadiz",
    "14": "cordoba",
    "18": "granada",
    "21": "huelva",
    "23": "jaen",
    "29": "malaga",
    "41": "sevilla",
}


def is_official_weather_api_enabled() -> bool:
    """Devuelve True si el consumo centralizado vía API propia está habilitado y configurado."""
    try:
        import env
        enabled = bool(getattr(env, "WEATHER_API_ENABLED", False))
        url = str(getattr(env, "WEATHER_API_URL", "") or "").strip()
        token = str(getattr(env, "WEATHER_API_TOKEN", "") or "").strip()
        return enabled and bool(url) and bool(token)
    except Exception:
        return False


def _fmt_madrid_short(iso_str: Optional[str]) -> str:
    if not iso_str:
        return ""
    dt = parse_iso_to_utc(str(iso_str))
    if not dt:
        return str(iso_str)[:16]
    return dt.astimezone(MADRID_TZ).strftime("%d/%m %H:%M")


def _clean_event_with_level(event: str, level: str) -> str:
    """Evita redundancias tipo 'Aviso de costeros de nivel amarillo (amarillo)'."""
    ev = (event or "").strip()
    lv = (level or "").strip()
    if not ev:
        return f"Aviso ({lv})" if lv else "Aviso meteorológico"
    if lv and lv.lower() in ev.lower():
        return ev
    if lv:
        return f"{ev} ({lv})"
    return ev


def format_warning_for_storage(warning: Dict[str, Any]) -> Tuple[Optional[str], Optional[str]]:
    """Convierte un objeto `warning` de la API oficial en `(data_raw, message)` para la tabla `aemet`.

    Descarta avisos ya caducados (`expires_at <= now`), de nivel verde/Minor o sin contenido.
    """
    if not isinstance(warning, dict):
        return None, None

    level = str(warning.get("level") or "").strip()
    severity = str(warning.get("severity") or "").strip()
    event = str(warning.get("event") or "").strip()
    if level.lower() == "verde" or severity.lower() == "minor" or "nivel verde" in event.lower():
        return None, None

    expires_at = warning.get("expires_at")
    if expires_at:
        exp_dt = parse_iso_to_utc(str(expires_at))
        if exp_dt and exp_dt <= now_utc():
            return None, None

    area = str(warning.get("area_name") or "").strip()
    prob = str(warning.get("probability") or "").strip()
    headline = str(warning.get("headline") or "").strip()
    description = str(warning.get("description") or "").strip()
    parameter = str(warning.get("parameter") or "").strip()
    onset_at = warning.get("onset_at")
    identifier = str(warning.get("identifier") or "").strip()
    geocode = str(warning.get("geocode") or "").strip()

    ev_label = _clean_event_with_level(event, level)

    t_on = _fmt_madrid_short(onset_at)
    t_exp = _fmt_madrid_short(expires_at)
    window_txt = ""
    if t_on and t_exp:
        window_txt = f"De {t_on} a {t_exp}"
    elif t_on:
        window_txt = f"Desde {t_on}"
    elif t_exp:
        window_txt = f"Hasta {t_exp}"

    parts_pub: List[str] = [ev_label]
    if area:
        parts_pub.append(area)
    if window_txt:
        parts_pub.append(window_txt)
    if prob:
        parts_pub.append(f"Prob. {prob}")
    if description:
        parts_pub.append(description)
    elif parameter:
        parts_pub.append(parameter)

    publish_text = sanitize_text(" ".join(p for p in parts_pub if p))
    if not publish_text:
        return None, None

    # Clave estable para deduplicación en data_raw (conservando texto legible)
    raw_parts: List[str] = []
    if headline:
        raw_parts.append(headline)
    else:
        raw_parts.append(ev_label)
        if area:
            raw_parts.append(area)
    if description:
        raw_parts.append(description)
    if identifier and geocode:
        raw_parts.append(f"[{identifier}|{geocode}]")
    alert_text = sanitize_text(" ".join(p for p in raw_parts if p))

    return alert_text, publish_text


def _parse_alert_for_grouping(alert_row: Dict[str, Any]) -> Dict[str, Any]:
    """Extrae metadatos estructurados de un texto de alerta guardado en la tabla `aemet`."""
    msg = str(alert_row.get("message") or alert_row.get("data_raw") or "").strip()
    # Normalizar redundancia antigua "de nivel amarillo (amarillo)"
    msg = re.sub(r"(de\s+nivel\s+(amarillo|naranja|rojo))\s*\(\s*\2\s*\)", r"\1", msg, flags=re.IGNORECASE)

    # Extraer ventana "De DD/MM HH:MM a DD/MM HH:MM"
    m_win = re.search(r"De\s+(\d{2}/\d{2}\s+\d{2}:\d{2})\s+a\s+(\d{2}/\d{2}\s+\d{2}:\d{2})", msg)
    onset_str = m_win.group(1) if m_win else ""
    expires_str = m_win.group(2) if m_win else ""

    prefix = msg[: m_win.start()].strip() if m_win else msg
    suffix = msg[m_win.end() :].strip() if m_win else ""

    # Eliminar probabilidad del sufijo para extraer la descripción limpia
    m_prob = re.search(r"Prob\.\s*([^\s]+)", suffix)
    prob = m_prob.group(1) if m_prob else ""
    desc = re.sub(r"^Prob\.\s*[^\s]+\s*", "", suffix).strip() if suffix else ""

    # Separar evento/nivel y área en el prefijo
    # Ej: "Aviso de costeros de nivel amarillo Costa - Litoral gaditano"
    m_ev = re.match(
        r"^(Aviso\s+de\s+.+?\s+de\s+nivel\s+(?:amarillo|naranja|rojo)|Aviso\s+.+?\((?:amarillo|naranja|rojo)\))(?:\s+(.*))?$",
        prefix,
        flags=re.IGNORECASE,
    )
    if m_ev:
        event_full = m_ev.group(1).strip()
        area = (m_ev.group(2) or "").strip()
    else:
        event_full = prefix
        area = ""

    # Detectar nivel
    level = ""
    for lv in ("rojo", "naranja", "amarillo"):
        if lv in event_full.lower() or lv in msg.lower():
            level = lv
            break

    # Extraer fenómeno corto: "Aviso de costeros de nivel amarillo" -> "costeros"
    m_phen = re.search(r"Aviso\s+(?:de\s+)?(.+?)\s+(?:de\s+nivel|\()", event_full, flags=re.IGNORECASE)
    phenomenon = m_phen.group(1).strip() if m_phen else event_full

    return {
        "id": alert_row.get("id"),
        "raw_msg": msg,
        "event_full": event_full,
        "phenomenon": phenomenon,
        "level": level,
        "area": area,
        "onset_str": onset_str,
        "expires_str": expires_str,
        "prob": prob,
        "desc": desc,
    }


def _parse_ddmm_hhmm(val: str, ref_year: int) -> Optional[datetime]:
    if not val:
        return None
    try:
        dt = datetime.strptime(f"{val} {ref_year}", "%d/%m %H:%M %Y")
        return dt.replace(tzinfo=MADRID_TZ)
    except Exception:
        return None


def compact_alerts_for_radio(alerts: List[Dict[str, Any]]) -> List[str]:
    """Agrupa y compacta una tanda de alertas pendientes para evitar spam en radio LoRa.

    - Agrupa avisos del mismo fenómeno y nivel (ej. Costeros amarillo).
    - Fusiona zonas afectadas (ej. 'Costa - Litoral gaditano, Estrecho').
    - Une ventanas temporales contiguas o solapadas (ej. 24/12 04:00-23:59 + 25/12 00:00-09:59 -> 24/12 04:00-25/12 09:59).
    - Selecciona la descripción más completa/severa (para no repetir textos casi idénticos).
    - Elimina redundancias como 'nivel amarillo (amarillo)'.

    Devuelve una lista de textos compactos listos para trocear y emitir por radio.
    """
    if not alerts:
        return []

    parsed = [_parse_alert_for_grouping(a) for a in alerts]
    ref_year = now_utc().astimezone(MADRID_TZ).year

    # Agrupar por (phenomenon.lower(), level.lower())
    groups: Dict[Tuple[str, str], List[Dict[str, Any]]] = {}
    order: List[Tuple[str, str]] = []
    for p in parsed:
        key = (p["phenomenon"].lower(), p["level"].lower())
        if key not in groups:
            groups[key] = []
            order.append(key)
        groups[key].append(p)

    # Ordenar grupos por severidad (rojo > naranja > amarillo > otro)
    sev_rank = {"rojo": 1, "naranja": 2, "amarillo": 3}
    order.sort(key=lambda k: sev_rank.get(k[1], 4))

    compacted: List[str] = []
    for key in order:
        items = groups[key]
        if len(items) == 1:
            it = items[0]
            compacted.append(it["raw_msg"])
            continue

        phen = items[0]["phenomenon"]
        level = items[0]["level"]
        header = f"Aviso {phen} ({level})" if level else f"Aviso {phen}"

        # Fusionar áreas sin duplicados y compactando prefijo común "Costa - "
        areas: List[str] = []
        for it in items:
            a = it["area"].strip()
            if a and a not in areas:
                areas.append(a)
        if areas:
            if len(areas) > 1 and all(a.startswith("Costa - ") for a in areas):
                areas_txt = "Costa " + "/".join(a[len("Costa - "):] for a in areas)
            else:
                areas_txt = ", ".join(areas)
        else:
            areas_txt = ""

        # Fusionar ventanas temporales
        windows: List[Tuple[datetime, datetime, str, str]] = []
        for it in items:
            dt_on = _parse_ddmm_hhmm(it["onset_str"], ref_year)
            dt_ex = _parse_ddmm_hhmm(it["expires_str"], ref_year)
            if dt_on and dt_ex:
                # Manejo cambio de año (31/12 -> 01/01)
                if dt_ex < dt_on:
                    dt_ex = dt_ex.replace(year=dt_ex.year + 1)
                windows.append((dt_on, dt_ex, it["onset_str"], it["expires_str"]))

        merged_win_strs: List[str] = []
        if windows:
            windows.sort(key=lambda w: w[0])
            cur_on, cur_ex, cur_on_s, cur_ex_s = windows[0]
            for dt_on, dt_ex, on_s, ex_s in windows[1:]:
                # Contiguas si el hueco es <= 15 minutos (p. ej. 23:59 -> 00:00) o solapadas
                if dt_on <= cur_ex + timedelta(minutes=15):
                    if dt_ex > cur_ex:
                        cur_ex = dt_ex
                        cur_ex_s = ex_s
                else:
                    merged_win_strs.append(f"{cur_on_s}-{cur_ex_s}")
                    cur_on, cur_ex, cur_on_s, cur_ex_s = dt_on, dt_ex, on_s, ex_s
            merged_win_strs.append(f"{cur_on_s}-{cur_ex_s}")

        win_txt = ", ".join(merged_win_strs)

        # Elegir la descripción más informativa (si todas son prefijo/variante de la más larga, usar solo la más larga)
        descs: List[str] = []
        for it in items:
            d = it["desc"].strip()
            if d and d not in descs:
                descs.append(d)
        descs.sort(key=len, reverse=True)
        chosen_descs: List[str] = []
        for d in descs:
            d_clean = d.rstrip(".").lower()
            if any(d_clean in existing.lower() for existing in chosen_descs):
                continue
            chosen_descs.append(d)
        desc_txt = " ".join(chosen_descs[:2])

        parts: List[str] = [header]
        if areas_txt:
            parts.append(areas_txt)
        if win_txt:
            parts.append(win_txt)
        prefix_line = " ".join(parts)
        if desc_txt:
            compacted.append(f"{prefix_line}: {desc_txt}")
        else:
            compacted.append(prefix_line)

    return compacted


class OfficialWeatherClient:
    """Cliente HTTP para una API propia centralizada compatible con el contrato
    `/weather-station-official` (ver docs/info/19-api-clima-propia.md).

    No fija ninguna URL por defecto en el código: lee `WEATHER_API_URL`,
    `WEATHER_API_TOKEN`, `WEATHER_API_CITY`, `WEATHER_API_PROVINCE` y
    `WEATHER_API_TIMEOUT` desde `env.py`.
    """

    def __init__(
        self,
        base_url: Optional[str] = None,
        token: Optional[str] = None,
        city: Optional[str] = None,
        province: Optional[str] = None,
        timeout: Optional[float] = None,
    ) -> None:
        import env

        self.base_url: str = str(
            base_url if base_url is not None else getattr(env, "WEATHER_API_URL", "") or ""
        ).strip().rstrip("/")
        self.token: str = str(
            token if token is not None else getattr(env, "WEATHER_API_TOKEN", "") or ""
        ).strip()
        self.city: str = str(
            city if city is not None else getattr(env, "WEATHER_API_CITY", "") or getattr(env, "AEMET_CITY", "chipiona") or "chipiona"
        ).strip().lower()
        self.province: str = str(
            province if province is not None else getattr(env, "WEATHER_API_PROVINCE", "") or getattr(env, "AEMET_PROVINCE", "cadiz") or "cadiz"
        ).strip().lower()
        self.timeout: float = float(
            timeout if timeout is not None else getattr(env, "WEATHER_API_TIMEOUT", 15) or 15
        )
        self.session = requests.Session()
        self.session.headers.update(
            {
                "Accept": "application/json",
                "User-Agent": "meshassistant/1.0",
            }
        )
        if self.token:
            self.session.headers["Authorization"] = f"Bearer {self.token}"

    @property
    def is_configured(self) -> bool:
        return bool(self.base_url and self.token)

    def _get(self, path: str, params: Optional[Dict[str, Any]] = None) -> Optional[Dict[str, Any]]:
        if not self.is_configured:
            log_p("[weather_api] Cliente no configurado (WEATHER_API_URL o WEATHER_API_TOKEN vacíos)", level="WARN")
            return None
        url = f"{self.base_url}/{path.lstrip('/')}"
        try:
            resp = self.session.get(url, params=params, timeout=self.timeout)
            if resp.status_code != 200:
                log_p(f"[weather_api] GET {path} -> HTTP {resp.status_code}", level="WARN")
                return None
            payload = resp.json()
            if not isinstance(payload, dict) or not payload.get("success"):
                log_p(f"[weather_api] Respuesta no exitosa en {path}", level="WARN")
                return None
            return payload
        except Exception as e:
            log_p(f"[weather_api] Error en GET {path}: {e.__class__.__name__}: {e}", level="WARN")
            return None

    def fetch_city(
        self,
        city: Optional[str] = None,
        sections: Optional[List[str]] = None,
    ) -> Optional[Dict[str, Any]]:
        slug = (city or self.city).strip().lower()
        params = {"sections": ",".join(sections)} if sections else None
        payload = self._get(f"cities/{slug}", params=params)
        if payload and isinstance(payload.get("data"), dict):
            return payload["data"]
        return None

    def fetch_province_narrative(self, province_slug_or_code: str) -> Optional[Dict[str, Any]]:
        ident = str(province_slug_or_code or self.province).strip().lower()
        ident = PROVINCE_CODE_TO_SLUG.get(ident, ident)
        payload = self._get(f"provinces/{ident}/narrative")
        if payload and isinstance(payload.get("data"), dict):
            return payload["data"]
        return None

    def fetch_all_narratives(self) -> Optional[List[Dict[str, Any]]]:
        payload = self._get("provinces/narratives", params={"per_page": 25})
        if payload and isinstance(payload.get("data"), list):
            return payload["data"]
        return None

    def fetch_earthquakes(
        self,
        province: Optional[str] = None,
        per_page: int = 15,
        days: int = 10,
        min_alert_level: Optional[str] = None,
        min_magnitude: Optional[float] = None,
    ) -> Optional[List[Dict[str, Any]]]:
        """Consulta el listado paginado de terremotos del IGN (por provincia o general)."""
        params: Dict[str, Any] = {
            "per_page": max(1, min(100, int(per_page))),
            "days": max(1, int(days)),
        }
        if min_alert_level:
            params["min_alert_level"] = str(min_alert_level).strip().lower()
        if min_magnitude is not None:
            params["min_magnitude"] = float(min_magnitude)

        if province:
            ident = str(province).strip().lower()
            ident = PROVINCE_CODE_TO_SLUG.get(ident, ident)
            path = f"provinces/{ident}/earthquakes"
        else:
            path = "earthquakes"

        payload = self._get(path, params=params)
        if payload and isinstance(payload.get("data"), list):
            return payload["data"]
        return None

    # ------------------------------------------------------------------
    # Adaptadores al esquema interno de meshassistant (comandos + web UI)
    # ------------------------------------------------------------------

    @staticmethod
    def adapt_daily_forecast(api_data: Dict[str, Any]) -> Tuple[Optional[Dict[str, Any]], Optional[str], Optional[str]]:
        """Adapta `daily_forecast` al JSON dual compatible con `Aemet.format_daily_forecast` y `web/app.js`."""
        items = api_data.get("daily_forecast")
        if not isinstance(items, list) or not items:
            return None, None, None

        city_name = (api_data.get("municipality") or "Municipio").split("(")[0].strip()
        aemet_dias: List[Dict[str, Any]] = []
        web_dias: List[Dict[str, Any]] = []

        for d in items[:7]:
            if not isinstance(d, dict):
                continue
            fecha = str(d.get("date") or "")[:10]
            tmin = d.get("temp_min")
            tmax = d.get("temp_max")
            sky = d.get("sky_state") or ""
            rain_prob = d.get("rain_prob")
            w_dir = d.get("wind_direction") or ""
            w_spd = d.get("wind_speed_kmh")
            uv = d.get("uv_max")

            aemet_dias.append(
                {
                    "fecha": fecha,
                    "temperatura": {"minima": tmin, "maxima": tmax},
                    "estadoCielo": [{"descripcion": sky}] if sky else [],
                    "probPrecipitacion": [{"value": rain_prob}] if rain_prob is not None else [],
                    "viento": [{"direccion": w_dir, "velocidad": w_spd}] if (w_dir or w_spd is not None) else [],
                    "uvMax": uv,
                }
            )
            web_dias.append(
                {
                    "fecha": fecha,
                    "estado_cielo_desc": sky or "Despejado",
                    "temp_min": tmin,
                    "temp_max": tmax,
                    "prob_precipitacion": rain_prob if rain_prob is not None else 0,
                    "viento_velocidad": w_spd,
                    "viento_direccion": w_dir,
                    "uv_max": uv,
                }
            )

        if not aemet_dias:
            return None, None, None

        adapted = {
            "nombre": city_name,
            "prediccion": {"dia": aemet_dias},
            "dias": web_dias,
            "attribution": (api_data.get("attribution") or {}).get("aemet"),
        }

        from Models.Aemet import Aemet

        aemet = Aemet()
        sum_3d = aemet.format_daily_forecast(adapted, days=3)
        sum_7d = aemet.format_daily_forecast(adapted, days=7)
        return adapted, sum_3d, sum_7d

    @staticmethod
    def adapt_hourly_forecast(api_data: Dict[str, Any]) -> Tuple[Optional[Dict[str, Any]], Optional[str]]:
        """Adapta `hourly_forecast` al JSON dual compatible con `Aemet.format_hourly_forecast` y `web/app.js`."""
        items = api_data.get("hourly_forecast")
        if not isinstance(items, list) or not items:
            return None, None

        city_name = (api_data.get("municipality") or "Municipio").split("(")[0].strip()
        by_day: Dict[str, Dict[str, List[Dict[str, Any]]]] = {}
        web_horas: List[Dict[str, Any]] = []

        for h in items[:24]:
            if not isinstance(h, dict):
                continue
            starts_at = str(h.get("starts_at") or "")
            dt = parse_iso_to_utc(starts_at)
            if not dt:
                continue
            dt_local = dt.astimezone(MADRID_TZ)
            day_str = dt_local.strftime("%Y-%m-%d")
            hour_str = dt_local.strftime("%H")
            hhmm = dt_local.strftime("%H:%M")

            bucket = by_day.setdefault(
                day_str,
                {"temperatura": [], "estadoCielo": [], "probPrecipitacion": []},
            )
            if h.get("temp") is not None:
                bucket["temperatura"].append({"periodo": hour_str, "value": h["temp"]})
            if h.get("sky_state"):
                bucket["estadoCielo"].append({"periodo": hour_str, "descripcion": h["sky_state"]})
            if h.get("rain_prob") is not None:
                bucket["probPrecipitacion"].append({"periodo": hour_str, "value": h["rain_prob"]})

            web_horas.append(
                {
                    "hora": hhmm,
                    "starts_at": starts_at,
                    "temperatura": h.get("temp"),
                    "prob_precipitacion": h.get("rain_prob"),
                    "rain_mm": h.get("rain_mm"),
                    "estado_cielo_desc": h.get("sky_state") or "",
                    "humedad": h.get("humidity"),
                }
            )

        if not web_horas:
            return None, None

        aemet_dias = [
            {
                "fecha": day_str,
                "temperatura": vals["temperatura"],
                "estadoCielo": vals["estadoCielo"],
                "probPrecipitacion": vals["probPrecipitacion"],
            }
            for day_str, vals in sorted(by_day.items())
        ]

        adapted = {
            "nombre": city_name,
            "prediccion": {"dia": aemet_dias},
            "horas": web_horas,
            "attribution": (api_data.get("attribution") or {}).get("aemet"),
        }

        from Models.Aemet import Aemet

        aemet = Aemet()
        summary_24h = aemet.format_hourly_forecast(adapted, hours=12)
        return adapted, summary_24h

    @staticmethod
    def adapt_observation(api_data: Dict[str, Any]) -> Tuple[Optional[str], Optional[str], Optional[List[Dict[str, Any]]], Optional[str]]:
        """Adapta `observation` a `(station_id, station_name, data_json, summary)` para `aemet_observation`."""
        obs = api_data.get("observation")
        if not isinstance(obs, dict) or obs.get("temp") is None:
            return None, None, None, None

        station_id = str(obs.get("station_id") or "N/A")
        station_name = str(obs.get("station_name") or obs.get("station_zone") or "Estación")
        temp = obs.get("temp")
        wind_kmh = obs.get("wind_speed_kmh")
        gust_kmh = obs.get("wind_gust_kmh")
        humidity = obs.get("humidity")
        prec = obs.get("precipitation_mm")
        pres = obs.get("pressure_hpa")

        # Resumen formateado directamente con km/h ya convertidos por la API
        partes = [f"🌡️ {station_name}"]
        if temp is not None:
            partes.append(f"{temp}°C")
        if wind_kmh is not None:
            partes.append(f"viento {round(float(wind_kmh), 1)}km/h")
        if gust_kmh is not None:
            partes.append(f"racha {round(float(gust_kmh), 1)}km/h")
        if humidity is not None:
            partes.append(f"HR {int(round(float(humidity)))}%")
        if prec is not None and float(prec) > 0:
            partes.append(f"precipitación {prec}mm")
        if pres is not None:
            partes.append(f"{pres}hPa")

        summary = (", ".join(partes[:2]) + ". " + ", ".join(partes[2:])).strip(". ") + "."

        # Guardar estructura compatible con formato AEMET + campos originales
        data_json = [
            {
                "idema": station_id,
                "ubi": station_name,
                "fint": obs.get("observed_at"),
                "ta": temp,
                "tamin": obs.get("temp_min"),
                "tamax": obs.get("temp_max"),
                "vv": round(float(wind_kmh) / 3.6, 2) if wind_kmh is not None else None,
                "vmax": round(float(gust_kmh) / 3.6, 2) if gust_kmh is not None else None,
                "wind_speed_kmh": wind_kmh,
                "wind_gust_kmh": gust_kmh,
                "hr": humidity,
                "prec": prec,
                "pres": pres,
                "pressure_source": obs.get("pressure_source"),
            }
        ]
        return station_id, station_name, data_json, summary

    @staticmethod
    def adapt_maritime(api_data: Dict[str, Any]) -> Tuple[Optional[str], Optional[str], Optional[Dict[str, Any]], Optional[str]]:
        """Adapta `maritime` a `(costa_code, costa_name, data_json, summary)` para `aemet_maritime`."""
        mar = api_data.get("maritime")
        if not isinstance(mar, dict) or not mar.get("text"):
            return None, None, None, None

        costa_code = str(mar.get("coast_code") or "42")
        zone_name = str(mar.get("zone_name") or "Costa")
        subzone_name = str(mar.get("subzone_name") or zone_name)
        text = str(mar.get("text") or "").strip()

        summary = f"🌊 Mar ({subzone_name}): {text}"
        data_json = {
            "coast_code": costa_code,
            "prediccion": {
                "zona": [
                    {
                        "id": mar.get("zone_id"),
                        "nombre": zone_name,
                        "subzona": [
                            {
                                "id": mar.get("subzone_id"),
                                "nombre": subzone_name,
                                "texto": text,
                            }
                        ],
                    }
                ]
            },
            "sea_state": mar.get("sea_state"),
            "valid_from": mar.get("valid_from"),
            "valid_until": mar.get("valid_until"),
            "is_valid": mar.get("is_valid"),
        }
        return costa_code, zone_name, data_json, summary

    @staticmethod
    def adapt_tides(api_data: Dict[str, Any]) -> Tuple[Optional[str], Optional[str], Optional[List[Dict[str, Any]]]]:
        """Adapta `tides` (combinando `events` + `upcoming_events`) al formato de la tabla `tides`."""
        tides = api_data.get("tides")
        if not isinstance(tides, dict):
            return None, None, None

        location = (api_data.get("municipality") or "Chipiona").split("(")[0].strip()
        source = str(tides.get("source") or "Open-Meteo Marine")

        seen: set[str] = set()
        extremes: List[Dict[str, Any]] = []
        raw_list = list(tides.get("events") or []) + list(tides.get("upcoming_events") or [])
        for ev in raw_list:
            if not isinstance(ev, dict):
                continue
            happens = ev.get("happens_at")
            if not happens or str(happens) in seen:
                continue
            seen.add(str(happens))
            ev_type = str(ev.get("type") or "").strip().lower()
            if ev_type in ("pleamar", "high"):
                norm_type = "high"
            elif ev_type in ("bajamar", "low"):
                norm_type = "low"
            else:
                continue
            extremes.append(
                {
                    "time": str(happens),
                    "type": norm_type,
                    "height": ev.get("height_m"),
                }
            )

        if not extremes:
            return None, None, None

        extremes.sort(key=lambda e: e["time"])
        return location, source, extremes

    @staticmethod
    def clean_narrative_text(text: Optional[str], province_name: Optional[str] = None) -> Optional[str]:
        """Limpia el texto narrativo oficial de AEMET quitando encabezados repetitivos para radio LoRa."""
        if not text:
            return None
        lines = [ln.strip() for ln in str(text).splitlines() if ln.strip()]
        cleaned: List[str] = []
        skip_prefixes = (
            "AGENCIA ESTATAL DE METEOROLOG",
            "PREDICCION PARA LA PROVINCIA",
            "PREDICCIÓN PARA LA PROVINCIA",
            "DIA ",
            "DÍA ",
            "PREDICCION VALIDA",
            "PREDICCIÓN VÁLIDA",
            "A.- FENOMENOS SIGNIFICATIVOS",
            "A.- FENÓMENOS SIGNIFICATIVOS",
            "B.- PREDICCION",
            "B.- PREDICCIÓN",
        )
        for ln in lines:
            up = ln.upper()
            if any(up.startswith(p) for p in skip_prefixes):
                continue
            if up in ("NO SE ESPERAN.", "NO SE ESPERAN"):
                continue
            cleaned.append(ln)

        body = " ".join(cleaned).strip()
        if not body:
            body = " ".join(lines).strip()
        if not body:
            return None

        if province_name and not body.upper().startswith(province_name.upper()):
            return f"{province_name}: {body}"
        return body

    @staticmethod
    def adapt_earthquakes(api_data: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Extrae la lista normalizada de eventos sísmicos del bloque `earthquakes`."""
        eq_block = api_data.get("earthquakes")
        if not isinstance(eq_block, dict):
            return []

        raw_events: List[Dict[str, Any]] = []
        seen_ids: set[str] = set()

        def _add(item: Any) -> None:
            if not isinstance(item, dict):
                return
            eid = str(item.get("event_id") or "").strip()
            if not eid or eid in seen_ids:
                return
            seen_ids.add(eid)
            raw_events.append(item)

        _add(eq_block.get("latest"))
        for ev in (eq_block.get("events") or []):
            _add(ev)

        return raw_events


def resolve_channel_indices(raw_channels: Any) -> List[int]:
    """Resuelve una lista de índices o nombres de canales (según `data.channels`) a índices enteros."""
    if not raw_channels:
        return []
    items = list(raw_channels) if isinstance(raw_channels, (list, tuple, set)) else [raw_channels]
    try:
        from data import channels as channels_map
    except Exception:
        channels_map = {}

    name_to_idx = {
        str(info.get("name") or "").strip().lower(): int(idx)
        for idx, info in channels_map.items()
        if isinstance(info, dict) and info.get("name")
    }

    resolved: List[int] = []
    for item in items:
        if isinstance(item, bool):
            continue
        if isinstance(item, int):
            if item not in resolved:
                resolved.append(item)
            continue
        s = str(item).strip()
        if not s:
            continue
        if s.isdigit():
            idx = int(s)
            if idx not in resolved:
                resolved.append(idx)
            continue
        low = s.lower().lstrip("#")
        if low in name_to_idx and name_to_idx[low] not in resolved:
            resolved.append(name_to_idx[low])
    return resolved


def get_earthquake_alert_config() -> Dict[str, Any]:
    """Lee la configuración de alertas sísmicas por radio desde env.py con valores seguros."""
    try:
        import env
    except Exception:
        env = None

    enabled = bool(getattr(env, "EARTHQUAKE_ALERTS_ENABLED", True)) if env else True
    channels = getattr(env, "EARTHQUAKE_ALERT_CHANNELS", None) if env else None
    if isinstance(channels, (list, tuple)):
        channels_list = list(channels)
    elif channels:
        channels_list = [channels]
    else:
        channels_list = []

    try:
        min_mag = float(getattr(env, "EARTHQUAKE_ALERT_MIN_MAGNITUDE", 3.5)) if env else 3.5
    except (TypeError, ValueError):
        min_mag = 3.5

    raw_levels = getattr(env, "EARTHQUAKE_ALERT_LEVELS", ["high"]) if env else ["high"]
    if isinstance(raw_levels, str):
        levels = [x.strip().lower() for x in raw_levels.split(",") if x.strip()]
    elif isinstance(raw_levels, (list, tuple, set)):
        levels = [str(x).strip().lower() for x in raw_levels if str(x).strip()]
    else:
        levels = ["high"]

    try:
        max_dist = float(getattr(env, "EARTHQUAKE_ALERT_MAX_DISTANCE_KM", 120.0)) if env else 120.0
    except (TypeError, ValueError):
        max_dist = 120.0

    try:
        max_age_h = int(getattr(env, "EARTHQUAKE_ALERT_MAX_AGE_HOURS", 12)) if env else 12
    except (TypeError, ValueError):
        max_age_h = 12

    return {
        "enabled": enabled,
        "channels": channels_list,
        "min_magnitude": min_mag,
        "alert_levels": levels,
        "max_distance_km": max_dist,
        "max_age_hours": max_age_h,
    }


def earthquake_should_alert_radio(
    ev: Dict[str, Any],
    *,
    min_magnitude: float = 3.5,
    alert_levels: Optional[List[str]] = None,
    max_distance_km: float = 120.0,
    max_age_hours: int = 12,
    now_ref: Optional[datetime] = None,
) -> bool:
    """Evalúa si un terremoto cumple todos los criterios para emitirse por radio LoRa.

    Reglas:
    1. Si `max_distance_km > 0` y `distance_km` está presente, debe ser <= `max_distance_km`.
    2. Debe haber ocurrido en las últimas `max_age_hours` horas (evita avisos históricos).
    3. Debe cumplir magnitud >= `min_magnitude` o tener `alert_level` en `alert_levels` (ej. `high`).
    """
    if not isinstance(ev, dict):
        return False

    try:
        mag = float(ev.get("magnitude"))
    except (TypeError, ValueError):
        return False

    dist = ev.get("distance_km")
    if max_distance_km and max_distance_km > 0 and dist is not None:
        try:
            if float(dist) > float(max_distance_km):
                return False
        except (TypeError, ValueError):
            pass

    if max_age_hours and max_age_hours > 0:
        dt_occ = parse_iso_to_utc(ev.get("occurred_at"))
        if dt_occ is not None:
            ref = now_ref or now_utc()
            if (ref - dt_occ) > timedelta(hours=int(max_age_hours)):
                return False

    levels = {str(lv).strip().lower() for lv in (alert_levels or ["high"]) if str(lv).strip()}
    ev_level = str(ev.get("alert_level") or "").strip().lower()
    return (mag >= float(min_magnitude)) or (ev_level in levels)


def format_earthquake_radio_alert(ev: Dict[str, Any], max_bytes: int = 200) -> str:
    """Formatea una alerta sísmica del IGN compacta (1 único paquete LoRa <= 200 bytes)."""
    mag = ev.get("magnitude")
    mag_str = f"{float(mag):.1f}" if mag is not None else "?"
    level = str(ev.get("alert_level") or "low").lower()
    icon = "🔴" if level == "high" or (mag is not None and float(mag) >= 4.0) else "🟠"

    loc = sanitize_text(str(ev.get("location") or "Zona sísmica")).strip()
    dt_occ = parse_iso_to_utc(ev.get("occurred_at"))
    when = dt_occ.astimezone(MADRID_TZ).strftime("%d/%m %H:%M") if dt_occ else ""

    extras: List[str] = []
    if ev.get("distance_km") is not None:
        try:
            extras.append(f"{int(round(float(ev['distance_km'])))}km")
        except (TypeError, ValueError):
            pass
    if ev.get("depth_km") is not None:
        try:
            extras.append(f"Prof {int(round(float(ev['depth_km'])))}km")
        except (TypeError, ValueError):
            pass
    if ev.get("is_felt"):
        inten = str(ev.get("max_intensity") or "").strip()
        extras.append(f"Sentido ({inten})" if inten else "Sentido")

    head = f"{icon} SISMO M{mag_str} {loc}"
    if when:
        head += f" ({when})"

    tail_parts = extras + ["IGN"]
    msg = f"{head} | {' · '.join(tail_parts)}"

    if len(msg.encode("utf-8")) <= max_bytes:
        return msg

    # Recorte limpio si la localización fuera muy larga
    while len(msg.encode("utf-8")) > max_bytes and len(loc) > 12:
        loc = loc[:-2].rstrip()
        head = f"{icon} SISMO M{mag_str} {loc}…" + (f" ({when})" if when else "")
        msg = f"{head} | {' · '.join(tail_parts)}"

    if len(msg.encode("utf-8")) > max_bytes:
        raw = msg.encode("utf-8")[: max_bytes - 1].decode("utf-8", errors="ignore").rstrip()
        msg = raw + "…"
    return msg


def compact_earthquakes_for_radio(events: List[Dict[str, Any]], max_bytes: int = 200) -> str:
    """Compacta uno o varios terremotos elegibles en un único mensaje LoRa (<= 200 bytes).

    - Si llega 1 evento: devuelve `format_earthquake_radio_alert(ev)`.
    - Si llegan varios en el mismo ciclo (enjambre / réplicas): destaca el de mayor magnitud
      (desempatando por el más reciente) y resume el resto en el mismo paquete
      (ej. '+2 más M3.5-3.8'), evitando ráfagas de mensajes en radio.
    """
    if not events:
        return ""
    if len(events) == 1:
        return format_earthquake_radio_alert(events[0], max_bytes=max_bytes)

    def _sort_key(e: Dict[str, Any]) -> Tuple[float, str]:
        try:
            m = float(e.get("magnitude") or 0.0)
        except (TypeError, ValueError):
            m = 0.0
        return (m, str(e.get("occurred_at") or ""))

    ordered = sorted(events, key=_sort_key, reverse=True)
    primary = ordered[0]
    others = ordered[1:]

    other_mags: List[float] = []
    for ev in others:
        try:
            other_mags.append(float(ev.get("magnitude")))
        except (TypeError, ValueError):
            continue

    n_more = len(others)
    if other_mags:
        lo = min(other_mags)
        hi = max(other_mags)
        if abs(hi - lo) < 0.05:
            more_txt = f"+{n_more} más M{lo:.1f}"
        else:
            more_txt = f"+{n_more} más M{lo:.1f}-{hi:.1f}"
    else:
        more_txt = f"+{n_more} más"

    mag = primary.get("magnitude")
    mag_str = f"{float(mag):.1f}" if mag is not None else "?"
    level = str(primary.get("alert_level") or "low").lower()
    icon = "🔴" if level == "high" or (mag is not None and float(mag) >= 4.0) else "🟠"

    loc = sanitize_text(str(primary.get("location") or "Zona sísmica")).strip()
    dt_occ = parse_iso_to_utc(primary.get("occurred_at"))
    when = dt_occ.astimezone(MADRID_TZ).strftime("%d/%m %H:%M") if dt_occ else ""

    extras: List[str] = []
    if primary.get("distance_km") is not None:
        try:
            extras.append(f"{int(round(float(primary['distance_km'])))}km")
        except (TypeError, ValueError):
            pass
    if primary.get("depth_km") is not None:
        try:
            extras.append(f"Prof {int(round(float(primary['depth_km'])))}km")
        except (TypeError, ValueError):
            pass
    if primary.get("is_felt"):
        inten = str(primary.get("max_intensity") or "").strip()
        extras.append(f"Sentido ({inten})" if inten else "Sentido")
    extras.append(more_txt)
    extras.append("IGN")

    head = f"{icon} SISMO M{mag_str} {loc}" + (f" ({when})" if when else "")
    msg = f"{head} | {' · '.join(extras)}"

    if len(msg.encode("utf-8")) <= max_bytes:
        return msg

    while len(msg.encode("utf-8")) > max_bytes and len(loc) > 12:
        loc = loc[:-2].rstrip()
        head = f"{icon} SISMO M{mag_str} {loc}…" + (f" ({when})" if when else "")
        msg = f"{head} | {' · '.join(extras)}"

    if len(msg.encode("utf-8")) > max_bytes:
        raw = msg.encode("utf-8")[: max_bytes - 1].decode("utf-8", errors="ignore").rstrip()
        msg = raw + "…"
    return msg


def format_earthquake_short_line(ev: Dict[str, Any]) -> str:
    """Línea compacta de un terremoto para la respuesta del comando /sismos."""
    mag = ev.get("magnitude")
    mag_str = f"M{float(mag):.1f}" if mag is not None else "M?"
    level = str(ev.get("alert_level") or "low").lower()
    badge = "🔴" if level == "high" else ("🟠" if level == "medium" else "🟡")

    dt_occ = parse_iso_to_utc(ev.get("occurred_at"))
    when = dt_occ.astimezone(MADRID_TZ).strftime("%d/%m %H:%M") if dt_occ else "--"
    loc = sanitize_text(str(ev.get("location") or "?")).strip()

    meta: List[str] = []
    if ev.get("distance_km") is not None:
        try:
            meta.append(f"{int(round(float(ev['distance_km'])))}km")
        except (TypeError, ValueError):
            pass
    if ev.get("depth_km") is not None:
        try:
            meta.append(f"p.{int(round(float(ev['depth_km'])))}km")
        except (TypeError, ValueError):
            pass
    if ev.get("is_felt"):
        inten = str(ev.get("max_intensity") or "").strip()
        meta.append(f"EMS {inten}" if inten else "sentido")

    suffix = f" ({', '.join(meta)})" if meta else ""
    return f"{badge} {when} {mag_str} {loc}{suffix}"
