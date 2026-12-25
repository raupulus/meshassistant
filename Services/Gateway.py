from __future__ import annotations

import asyncio
import json
import os
import socket
from collections import deque
from datetime import datetime, timezone
from typing import Any, Dict, Optional, Set
import time
import websockets

import sys
from pathlib import Path

# Asegurar raíz del proyecto en sys.path al ejecutarse directamente como servicio
BASE_DIR = Path(__file__).resolve().parent.parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

import env
from functions import log_p, now_utc, now_utc_iso, parse_iso_to_utc
from Models.Database import Database

# Constantes y configuración por defecto
DEFAULT_HOST = "0.0.0.0"
DEFAULT_PORT = 8680
DEFAULT_SOCKET_PATH = "/tmp/meshassistant_events.sock"
MAX_RECENT_MESSAGES = 20


class UnixSocketProtocol(asyncio.DatagramProtocol):
    """Protocolo asíncrono para recibir datagramas JSON desde el Unix Domain Socket."""

    def __init__(self, gateway: GatewayService) -> None:
        self.gateway = gateway

    def datagram_received(self, data: bytes, addr: Any) -> None:
        try:
            raw_text = data.decode("utf-8")
            event_obj = json.loads(raw_text)
            self.gateway.on_ipc_event(event_obj)
        except Exception as e:
            log_p(f"[Gateway IPC] Error procesando datagrama: {e}", level="WARN")

    def error_received(self, exc: Exception) -> None:
        log_p(f"[Gateway IPC] Error en socket: {exc}", level="WARN")


class GatewayService:
    """Servidor de pasarela WebSocket e IPC para Meshassistant."""

    def __init__(
        self,
        host: Optional[str] = None,
        port: Optional[int] = None,
        socket_path: Optional[str] = None,
        db: Optional[Database] = None,
    ) -> None:
        self.host = host or getattr(env, "GATEWAY_WS_HOST", DEFAULT_HOST)
        self.port = int(port or getattr(env, "GATEWAY_WS_PORT", DEFAULT_PORT))
        self.socket_path = socket_path or getattr(
            env, "GATEWAY_EVENTS_SOCKET", DEFAULT_SOCKET_PATH
        )
        self.api_token = getattr(env, "GATEWAY_API_TOKEN", None)

        # Clientes WebSocket conectados
        self.connected_clients: Set[websockets.WebSocketServerProtocol] = set()

        # Buffer circular en memoria RAM para mensajes recientes (cero escrituras en BD)
        self.recent_messages: deque = deque(maxlen=MAX_RECENT_MESSAGES)

        # Último estado conocido en memoria
        serial_path = getattr(env, 'SERIAL_DEVICE_PATH', '/dev/serial0')
        self.last_system_status: Dict[str, Any] = {
            "uart_connected": os.path.exists(serial_path) if isinstance(serial_path, str) else True,
            "serial_port": serial_path,
        }
        try:
            from functions import get_system_telemetry
            self.last_system_telemetry: Dict[str, Any] = get_system_telemetry()
        except Exception:
            self.last_system_telemetry = {}

        self.last_local_node: Dict[str, Any] = {}
        self.last_channel_metrics: Dict[str, Any] = {}
        self._last_broadcast_times: Dict[str, float] = {}

        self.db = db or Database()
        try:
            self.last_channel_metrics = self.db.get_latest_channel_metrics()
        except Exception:
            self.last_channel_metrics = {}

        self._running = False

    def on_ipc_event(self, event_obj: Dict[str, Any]) -> None:
        """Procesa un evento recibido por IPC y lo distribuye a los clientes."""
        event_name = event_obj.get("event")
        data = event_obj.get("data", {})

        # Actualizar estado en memoria RAM
        if event_name == "message_rx":
            self.recent_messages.append(event_obj)
        elif event_name == "system_status":
            self.last_system_status = data
        elif event_name == "system_telemetry":
            self.last_system_telemetry = data
        elif event_name == "local_node_info":
            self.last_local_node = data
            try:
                from Models.MeshWatcher import MeshWatcher
                MeshWatcher.set_local_node(
                    node_id=data.get("my_node_id"),
                    node_name=data.get("name"),
                    short_name=data.get("short_name"),
                )
            except Exception:
                pass
        elif event_name == "channel_metrics":
            self.last_channel_metrics = data

        # Retransmitir a clientes WebSocket conectados si hay un bucle activo
        try:
            loop = asyncio.get_running_loop()
            loop.create_task(self._broadcast_ws(event_obj))
        except RuntimeError:
            pass

    async def _broadcast_ws(self, event_obj: Dict[str, Any]) -> None:
        """Envía el evento JSON a todos los clientes WebSocket conectados."""
        if not self.connected_clients:
            return

        raw_json = json.dumps(event_obj, ensure_ascii=False)
        disconnected = set()

        for ws in list(self.connected_clients):
            try:
                await ws.send(raw_json)
            except websockets.exceptions.ConnectionClosed:
                disconnected.add(ws)
            except Exception as e:
                log_p(f"[Gateway WS] Error enviando a cliente: {e}", level="DEBUG")
                disconnected.add(ws)

        if disconnected:
            self.connected_clients.difference_update(disconnected)

    def _enrich_dashboard_metrics(self, dash: Dict[str, Any]) -> Dict[str, Any]:
        """Enriquece el diccionario de dashboard con métricas de hardware y canal en vivo o BD."""
        from functions import get_system_telemetry
        telem = self.last_system_telemetry
        if not telem:
            try:
                telem = get_system_telemetry()
            except Exception:
                telem = {}
        dash["system_telemetry"] = telem

        chan = self.last_channel_metrics
        if not chan or chan.get("channel_util") is None:
            try:
                chan = self.db.get_latest_channel_metrics()
            except Exception:
                chan = {}
        dash["channel_metrics"] = chan
        dash["system_status"] = self.last_system_status
        dash["local_node"] = self.last_local_node

        # Filtrar recent_nodes para excluir el propio bot local (autodetectado y env.LOCAL_NODE_ID)
        from functions import get_local_node_config
        env_local_ids, env_local_shorts = get_local_node_config()
        local_id = (self.last_local_node.get("my_node_id") or "").strip().lower()
        local_name = (self.last_local_node.get("name") or "").strip().lower()
        excluded_ids = set(env_local_ids)
        if local_id:
            excluded_ids.add(local_id)
            excluded_ids.add(local_id.replace("!", ""))
        if dash.get("recent_nodes"):
            dash["recent_nodes"] = [
                n for n in dash["recent_nodes"]
                if (n.get("node_id") or "").strip().lower() not in excluded_ids
                and (n.get("node_id") or "").strip().lower().replace("!", "") not in excluded_ids
                and (not local_name or (n.get("name") or "").strip().lower() != local_name)
                and (n.get("short_name") or "").strip().lower() not in env_local_shorts
                and "picobot" not in (n.get("name") or "").strip().lower()
            ][:5]

        return dash

    async def _handle_action(
        self,
        ws: websockets.WebSocketServerProtocol,
        request: Dict[str, Any],
    ) -> Dict[str, Any]:
        """Procesa una acción enviada por un cliente WebSocket y devuelve la respuesta."""
        action = request.get("action")
        req_id = request.get("req_id")
        params = request.get("params", {})

        response: Dict[str, Any] = {
            "type": "response",
            "action": action,
            "req_id": req_id,
            "success": True,
            "data": None,
            "error": None,
        }

        try:
            if action == "get_snapshot":
                # Resumen de estado actual
                include = params.get("include", ["nodes", "routers", "recent_messages", "stats", "system_status", "local_node"])
                snapshot_data: Dict[str, Any] = {}

                if "recent_messages" in include:
                    snapshot_data["recent_messages"] = list(self.recent_messages)
                if "system_status" in include:
                    snapshot_data["system_status"] = self.last_system_status
                if "system_telemetry" in include or "system_status" in include:
                    snapshot_data["system_telemetry"] = self.last_system_telemetry
                if "local_node" in include:
                    snapshot_data["local_node"] = self.last_local_node
                if "channel_metrics" in include:
                    snapshot_data["channel_metrics"] = self.last_channel_metrics

                if "nodes" in include:
                    snapshot_data["nodes"] = self.db.get_all_nodes(limit=None)
                    snapshot_data["nodes_summary"] = self.db.nodes_overview()
                if "traces" in include:
                    snapshot_data["traces"] = self.db.get_recent_traces(limit=10)
                if "stats" in include:
                    snapshot_data["stats"] = self.db.stats_summary()
                if "dashboard" in include:
                    from functions import get_local_node_config
                    env_local_ids, _ = get_local_node_config()
                    exclude_ids = set(env_local_ids)
                    local_id = self.last_local_node.get("my_node_id")
                    if local_id:
                        exclude_ids.add(local_id)
                    snapshot_data["dashboard"] = self._enrich_dashboard_metrics(self.db.get_dashboard_metrics(exclude_node_ids=exclude_ids or None))
                snapshot_data["auto_reported_count"] = self.db.count_auto_reported_nodes()
                if "auto_reported" in include or "security" in include:
                    snapshot_data["auto_reported_nodes"] = self.db.get_auto_reported_nodes(limit=50)
                if "routers" in include:
                    router_ids = getattr(env, "ROUTER_NODES", []) or getattr(env, "ROUTERS_LIST", [])
                    if isinstance(router_ids, str):
                        router_ids = [r.strip() for r in router_ids.split(",") if r.strip()]
                    raw_routers = self.db.get_router_nodes(router_ids)
                    
                    # Enriquecer routers con estado online/offline y segundos desde última señal
                    enriched_routers = []
                    now_dt = now_utc()
                    for node in raw_routers:
                        r = dict(node)
                        nid = r.get('node_id') or r.get('identifier') or r.get('id')
                        r['id'] = nid
                        r['name'] = r.get('short_name') or r.get('name') or nid or 'Router'
                        ts = r.get('last_heard') or r.get('updated_at')
                        diff_sec = None
                        if ts:
                            try:
                                if isinstance(ts, (int, float)) or str(ts).isdigit():
                                    dt = datetime.fromtimestamp(float(ts), tz=timezone.utc)
                                else:
                                    dt = parse_iso_to_utc(str(ts))
                                if dt:
                                    diff_sec = max(0, int((now_dt - dt).total_seconds()))
                            except Exception:
                                diff_sec = None
                        r['last_seen_sec'] = diff_sec
                        r['status'] = 'online' if (diff_sec is not None and diff_sec < 86400 and not r.get('offline')) else 'offline'
                        
                        # Enriquecer con información de trace real más reciente vía nodo base configurado
                        if nid:
                            try:
                                from functions import get_base_node_identifiers
                                base_ids = get_base_node_identifiers() or ['RAU0']
                                t_info = self.db.get_latest_trace_route_info(nid, base_identifiers=base_ids)
                                if t_info:
                                    r['trace_hops'] = t_info.get('hops')
                                    r['trace_snr_text'] = t_info.get('snr_text')
                                    r['trace_intermediates'] = t_info.get('intermediates', [])
                            except Exception:
                                pass

                        enriched_routers.append(r)
                    
                    snapshot_data["routers"] = enriched_routers

                # Incluir mapa de canales configurados
                try:
                    from data import channels
                    snapshot_data["channels"] = channels
                except Exception:
                    pass

                response["data"] = snapshot_data

            elif action == "request_trace":
                dest = params.get("dest")
                if not dest:
                    raise ValueError("Parámetro 'dest' obligatorio")
                trace_id = self.db.enqueue_trace(str(dest))
                response["data"] = {"trace_id": trace_id, "status": "queued"}

            elif action == "request_node_info":
                node_id = params.get("node_id") or params.get("dest")
                if not node_id:
                    raise ValueError("Parámetro 'node_id' obligatorio")
                outbox_id = self.db.enqueue_outbox("__REQ_NODEINFO__", dest=str(node_id), channel=0)
                response["data"] = {"queued": True, "outbox_id": outbox_id, "node_id": str(node_id)}

            elif action in ("request_telemetry", "request_battery"):
                node_id = params.get("node_id") or params.get("dest")
                if not node_id:
                    raise ValueError("Parámetro 'node_id' o 'dest' obligatorio")
                telemetry_type = params.get("telemetry_type") or ("power_metrics" if params.get("type") == "pwr" else "device_metrics")
                out_cmd = "__REQ_POWER_TELEMETRY__" if telemetry_type == "power_metrics" else "__REQ_TELEMETRY__"
                outbox_id = self.db.enqueue_outbox(out_cmd, dest=str(node_id), channel=0)
                response["data"] = {"queued": True, "outbox_id": outbox_id, "node_id": str(node_id), "telemetry_type": telemetry_type}

            elif action == "get_polls":
                polls = self.db.encuesta_list_all(limit=100)
                # Enriquecer con resultados de conteo
                for p in polls:
                    res = self.db.encuesta_results(p["id"])
                    p["counts"] = res.get("counts", [])
                    p["total_votes"] = res.get("total", 0)
                    p["results_detailed"] = res.get("results", [])
                response["data"] = {"polls": polls}

            elif action == "create_poll":
                question = params.get("question")
                raw_options = params.get("options")
                if not question or not raw_options:
                    raise ValueError("Parámetros 'question' y 'options' obligatorios")
                
                if isinstance(raw_options, str):
                    options = [o.strip() for o in raw_options.split(",") if o.strip()]
                elif isinstance(raw_options, list):
                    options = [str(o).strip() for o in raw_options if str(o).strip()]
                else:
                    raise ValueError("Formato de 'options' no válido")

                if len(options) < 2:
                    raise ValueError("La encuesta debe tener al menos 2 opciones")

                days = int(params.get("days", 7))
                starts_at = params.get("starts_at")
                ends_at = params.get("ends_at")
                owner_id = params.get("owner_node_id") or "web_admin"

                poll_id = self.db.encuesta_create(
                    owner_node_id=owner_id,
                    question=str(question),
                    options=options,
                    days=days,
                    starts_at=starts_at,
                    ends_at=ends_at,
                )

                # Publicación inicial en canales si se solicita
                publish_channels = params.get("publish_channels") or []
                if isinstance(publish_channels, (int, str)):
                    publish_channels = [int(publish_channels)]
                
                if publish_channels:
                    ops_str = " | ".join([f"{i+1}. {op}" for i, op in enumerate(options)])
                    announce_msg = f"🗳️ [Nueva Encuesta #{poll_id}] {question}\n{ops_str}\n👉 Vota con: /encuesta votar {poll_id} <1-{len(options)}>"
                    for ch in publish_channels:
                        try:
                            self.db.enqueue_outbox(announce_msg, dest="^all", channel=int(ch))
                        except Exception:
                            pass

                response["data"] = {"poll_id": poll_id, "success": True}

            elif action == "close_poll":
                poll_id = params.get("poll_id")
                if poll_id is None:
                    raise ValueError("Parámetro 'poll_id' obligatorio")
                ok = self.db.encuesta_close(int(poll_id), owner_node_id=None)
                response["data"] = {"poll_id": int(poll_id), "closed": ok}

            elif action == "delete_poll":
                poll_id = params.get("poll_id")
                if poll_id is None:
                    raise ValueError("Parámetro 'poll_id' obligatorio")
                ok = self.db.encuesta_delete(int(poll_id), owner_node_id=None)
                response["data"] = {"poll_id": int(poll_id), "deleted": ok}

            elif action == "publish_poll_reminder":
                poll_id = params.get("poll_id")
                channels = params.get("channels") or [0]
                frequency = params.get("frequency") or "once"
                if poll_id is None:
                    raise ValueError("Parámetro 'poll_id' obligatorio")
                if isinstance(channels, (int, str)):
                    channels = [int(channels)]

                poll = self.db.encuesta_get(int(poll_id))
                if not poll:
                    raise ValueError(f"Encuesta #{poll_id} no encontrada")

                options = poll.get("options") or []
                ops_str = " | ".join([f"{i+1}. {op}" for i, op in enumerate(options)])
                reminder_msg = (
                    f"🗳️ [Recordatorio Encuesta #{poll['id']}] {poll['question']}\n"
                    f"{ops_str}\n"
                    f"👉 Vota con: /encuesta votar {poll['id']} <1-{len(options)}>"
                )

                if frequency == "once":
                    for ch in channels:
                        self.db.enqueue_outbox(reminder_msg, dest="^all", channel=int(ch))
                else:
                    freq_map = {
                        "hourly": 3600,
                        "every_6h": 21600,
                        "every_12h": 43200,
                        "daily": 86400,
                        "weekly": 604800,
                    }
                    interval_sec = freq_map.get(frequency, 86400)
                    for ch in channels:
                        sched_name = f"Recordatorio Encuesta #{poll_id} (Ch {ch})"
                        self.db.schedule_message_create(
                            name=sched_name,
                            text=reminder_msg,
                            channel=int(ch),
                            dest="^all",
                            cron_exp=None,
                            interval_seconds=interval_sec,
                            enabled=True,
                        )

                response["data"] = {
                    "success": True,
                    "poll_id": int(poll_id),
                    "channels": channels,
                    "frequency": frequency,
                    "reminder_text": reminder_msg,
                }

            elif action == "vote_poll":
                poll_id = params.get("poll_id")
                option_index = params.get("option_index")
                node_id = params.get("node_id") or "gateway_client"
                if poll_id is None or option_index is None:
                    raise ValueError("Parámetros 'poll_id' y 'option_index' obligatorios")
                result = self.db.encuesta_vote(int(poll_id), str(node_id), int(option_index))
                response["data"] = {"status": result}

            elif action in ("get_weather", "get_weather_full"):
                # 1. Ubicaciones multi-día y textos meteorológicos
                locations = self.db.aemet_forecast_daily_get_all_latest() or []
                if not locations:
                    single = self.db.aemet_forecast_daily_get_latest()
                    if single:
                        locations = [single]

                weather_texts = self.db.aemet_weather_get_all_latest() or []
                if not weather_texts:
                    single_w = self.db.aemet_weather_get_latest()
                    if single_w:
                        weather_texts = [single_w]

                # Unificar en locations cualquier provincia/municipio presente en weather_texts
                known_loc_names = {
                    (loc.get("city_name") or loc.get("province") or "").strip().lower()
                    for loc in locations
                }
                for wt in weather_texts:
                    p_name = (wt.get("city") or wt.get("province") or "").strip()
                    if p_name and p_name.lower() not in known_loc_names:
                        known_loc_names.add(p_name.lower())
                        locations.append({
                            "id": f"wt_{wt.get('id', 0)}",
                            "city_code": wt.get("city_code") or wt.get("province_code"),
                            "city_name": p_name,
                            "province": wt.get("province") or "Andalucía",
                            "summary_7d": wt.get("content") or "",
                            "summary_3d": wt.get("content") or "",
                            "data": {},
                            "created_at": wt.get("created_at"),
                        })

                # 3. Predicción horaria
                hourly = self.db.aemet_forecast_hourly_get_latest() or {}

                # 4. Mareas (cálculo astronómico garantizado y parseo de eventos futuros)
                tides_data = {}
                try:
                    from Models.Tides import next_extremes, compute_tides
                    latest_tides = self.db.tides_get_latest()
                    extremes = []
                    source = None
                    approximate = False
                    name = "Chipiona"
                    if latest_tides:
                        extremes = latest_tides.get('extremes') or []
                        source = latest_tides.get('source')
                        approximate = bool(latest_tides.get('approximate'))
                        name = latest_tides.get('location') or name

                    parsed_extremes = []
                    for e in extremes:
                        t = e.get('time')
                        if isinstance(t, str):
                            try:
                                t = datetime.fromisoformat(t)
                            except Exception:
                                continue
                        if t:
                            parsed_extremes.append({'time': t, 'type': e.get('type'), 'height': e.get('height')})

                    upcoming = next_extremes(parsed_extremes, count=4)
                    if len(upcoming) < 2:
                        res_t = compute_tides(days=2, allow_network=False)
                        parsed_extremes = res_t.get('extremes') or []
                        source = res_t.get('source')
                        approximate = bool(res_t.get('approximate'))
                        name = res_t.get('name') or name
                        upcoming = next_extremes(parsed_extremes, count=4)

                    events = []
                    etiquetas = {'high': 'Pleamar', 'low': 'Bajamar'}
                    for u in upcoming:
                        t_dt = u['time']
                        t_str = t_dt.strftime('%H:%M') if isinstance(t_dt, datetime) else str(t_dt)
                        t_type = etiquetas.get(u.get('type'), 'Marea')
                        events.append({
                            'type': t_type,
                            'time': t_str,
                            'height': u.get('height'),
                        })

                    trozos = [f"{e['type']} {e['time']}" + (f" ({e['height']:.1f}m)" if e.get('height') is not None else "") for e in events]
                    summary_str = f"Marea {name}: " + ", ".join(trozos) if trozos else ""

                    tides_data = {
                        'location': name,
                        'source': source or 'Cálculo astronómico',
                        'approximate': approximate,
                        'events': events,
                        'summary': summary_str,
                        'extremes': [
                            {
                                'time': e['time'].isoformat() if isinstance(e['time'], datetime) else str(e['time']),
                                'type': e.get('type'),
                                'height': e.get('height'),
                            }
                            for e in upcoming
                        ]
                    }
                except Exception as e_t:
                    log_p(f"[Gateway] Error calculando mareas: {e_t}", level="WARN")
                    tides_data = self.db.tides_get_latest() or {}

                # 5. Astronomía: Sol y Luna (cálculo instantáneo offline)
                sun_data = {}
                moon_data = {}
                try:
                    from Models.Astro import sun_info, moon_phase, next_phase_dates
                    s_info = sun_info()
                    sr = s_info.get("sunrise")
                    ss = s_info.get("sunset")
                    sun_len = s_info.get("day_length")
                    sun_data = {
                        "name": s_info.get("name", "Zona Local"),
                        "sunrise": sr.strftime("%H:%M") if sr else "--:--",
                        "sunset": ss.strftime("%H:%M") if ss else "--:--",
                        "day_length": f"{int(sun_len.total_seconds()//3600)}h {int((sun_len.total_seconds()%3600)//60):02d}m" if sun_len else "--",
                    }

                    m_phase = moon_phase()
                    m_nxt = next_phase_dates()
                    nxt_f = m_nxt.get("next_full")
                    nxt_n = m_nxt.get("next_new")
                    moon_data = {
                        "phase_name": m_phase.get("phase_name", "Luna"),
                        "illumination_pct": int(round(m_phase.get("illumination", 0) * 100)),
                        "waxing": bool(m_phase.get("waxing")),
                        "tendency": "creciente" if m_phase.get("waxing") else "menguante",
                        "next_full": nxt_f.strftime("%d/%m") if nxt_f else "--",
                        "next_new": nxt_n.strftime("%d/%m") if nxt_n else "--",
                    }
                except Exception as e:
                    log_p(f"[Gateway] Error calculando sol/luna: {e}", level="DEBUG")

                # 6. Maremoto / Sismología histórica
                from datetime import date
                from calendar import monthrange
                today = date.today()
                ref_date = date(1755, 11, 1)
                years = today.year - ref_date.year
                months = today.month - ref_date.month
                days = today.day - ref_date.day
                if days < 0:
                    months -= 1
                    prev_m = today.month - 1 if today.month > 1 else 12
                    prev_y = today.year if today.month > 1 else today.year - 1
                    days += monthrange(prev_y, prev_m)[1]
                if months < 0:
                    years -= 1
                    months += 12
                tsunami_data = {
                    "last_event_date": "1755-11-01",
                    "location": "Golfo de Cádiz / Chipiona",
                    "years": years,
                    "months": months,
                    "days": days,
                    "status": "Vigilancia normal",
                    "info": f"Han pasado {years} años, {months} meses y {days} días desde el último gran maremoto en Cádiz y Chipiona (1/11/1755).",
                }

                # 7. Alertas AEMET activas
                alerts = self.db.aemet_get_recent_alerts(limit=5, hours=48)

                # 8. Previsión Marítima
                maritime = self.db.aemet_maritime_get_latest() or {}

                # 9. Actividad Sísmica (IGN)
                earthquakes = self.db.earthquakes_get_summary(days=10, limit=10)

                response["data"] = {
                    "locations": locations,
                    "weather_texts": weather_texts,
                    "hourly": hourly,
                    "tides": tides_data,
                    "sun": sun_data,
                    "moon": moon_data,
                    "tsunami": tsunami_data,
                    "alerts": alerts,
                    "maritime": maritime,
                    "earthquakes": earthquakes,
                }

            elif action == "get_tides":
                tides = self.db.tides_get_latest()
                response["data"] = tides or {}

            elif action == "set_node_favorite":
                node_id = params.get("node_id")
                is_fav = bool(params.get("is_favorite", True))
                if not node_id:
                    raise ValueError("Parámetro 'node_id' obligatorio")
                self.db.update_node(str(node_id), {"is_favorite": is_fav})
                response["data"] = {"node_id": node_id, "is_favorite": is_fav}
                try:
                    asyncio.create_task(self._broadcast_ws({
                        "event": "node_favorite_changed",
                        "data": {"node_id": str(node_id), "is_favorite": is_fav}
                    }))
                except Exception:
                    pass

            elif action == "set_node_watched":
                node_id = params.get("node_id")
                is_watched = bool(params.get("is_watched", True))
                if not node_id:
                    raise ValueError("Parámetro 'node_id' obligatorio")
                self.db.set_node_watched(str(node_id), is_watched)
                response["data"] = {"node_id": node_id, "is_watched": is_watched}
                try:
                    asyncio.create_task(self._broadcast_ws({
                        "event": "node_watched_changed",
                        "data": {"node_id": str(node_id), "is_watched": is_watched}
                    }))
                except Exception:
                    pass

            elif action == "send_message":
                text = params.get("text")
                dest = params.get("dest", "^all")
                channel = params.get("channel", 0)
                if not text:
                    raise ValueError("Parámetro 'text' obligatorio")
                
                # Encolar en outbox para que main.py lo transmita por serie/radio
                outbox_id = self.db.enqueue_outbox(str(text), dest=str(dest), channel=int(channel))
                response["data"] = {
                    "queued": True,
                    "outbox_id": outbox_id,
                    "text": text,
                    "dest": dest,
                    "channel": int(channel)
                }

            elif action == "get_commands_audit":
                h_param = params.get("hours", 24)
                hours = None if (h_param in (None, 'all', 'None', 0)) else int(h_param)
                limit = int(params.get("limit", 100))
                offset = int(params.get("offset", 0))
                node_id = params.get("node_id")
                cmd = params.get("command")
                response["data"] = {
                    "ranking": self.db.get_top_command_users(limit=20, hours=hours),
                    "recent_logs": self.db.get_commands_audit(limit=limit, offset=offset, hours=hours, node_id=node_id, command=cmd),
                    "summary": self.db.get_commands_audit_summary(hours=hours),
                    "offset": offset,
                    "limit": limit,
                }

            elif action == "get_scheduled_messages":
                msgs = self.db.get_scheduled_messages(limit=100)
                response["data"] = {"messages": msgs}

            elif action == "create_scheduled_message":
                text = params.get("message")
                if not text:
                    raise ValueError("Parámetro 'message' obligatorio")
                chs = params.get("channels", "all")
                p_type = params.get("period_type", "hours")
                p_val = int(params.get("period_value", 1))
                start_at = params.get("start_at")
                enabled = 1 if params.get("enabled", True) else 0
                msg_id = self.db.create_scheduled_message(
                    message=text,
                    channels=chs,
                    period_type=p_type,
                    period_value=p_val,
                    start_at=start_at,
                    enabled=enabled,
                )
                response["data"] = {"id": msg_id, "created": True}

            elif action == "update_scheduled_message":
                msg_id = params.get("id")
                if not msg_id:
                    raise ValueError("Parámetro 'id' obligatorio")
                data_up = params.get("data")
                if not isinstance(data_up, dict):
                    data_up = {k: v for k, v in params.items() if k not in ("id", "action")}
                ok = self.db.update_scheduled_message(int(msg_id), data_up)
                response["data"] = {"id": msg_id, "updated": ok}

            elif action == "toggle_scheduled_message":
                msg_id = params.get("id")
                if not msg_id:
                    raise ValueError("Parámetro 'id' obligatorio")
                en = 1 if params.get("enabled", True) else 0
                ok = self.db.update_scheduled_message(int(msg_id), {"enabled": en})
                response["data"] = {"id": msg_id, "enabled": bool(en), "success": ok}

            elif action == "delete_scheduled_message":
                msg_id = params.get("id")
                if not msg_id:
                    raise ValueError("Parámetro 'id' obligatorio")
                ok = self.db.delete_scheduled_message(int(msg_id))
                response["data"] = {"id": msg_id, "deleted": ok}

            elif action == "get_blocked_nodes":
                nodes = self.db.get_blocked_nodes(active_only=False)
                response["data"] = {"blocked_nodes": nodes}

            elif action == "block_node_manual":
                node_id = params.get("node_id")
                if not node_id:
                    raise ValueError("Parámetro 'node_id' obligatorio")
                node_name = params.get("node_name")
                reason = params.get("reason") or "Bloqueo manual administrativo"
                expires_at = params.get("expires_at")  # None = permanente
                self.db.block_node(
                    node_id=str(node_id),
                    node_name=node_name,
                    block_type="manual",
                    reason=reason,
                    expires_at=expires_at,
                )
                self.db.log_abuse(
                    node_id=str(node_id),
                    command=None,
                    action_taken="manual_block",
                    reason=reason,
                )
                response["data"] = {"node_id": node_id, "blocked": True}

            elif action == "unblock_node":
                node_id = params.get("node_id")
                if not node_id:
                    raise ValueError("Parámetro 'node_id' obligatorio")
                ok = self.db.unblock_node(str(node_id))
                response["data"] = {"node_id": node_id, "unblocked": ok}

            elif action == "get_abuse_logs":
                limit = int(params.get("limit", 50))
                logs = self.db.get_abuse_logs(limit=limit)
                response["data"] = {"logs": logs}

            elif action == "get_auto_reported_nodes":
                limit = int(params.get("limit", 100))
                offset = int(params.get("offset", 0))
                reason = params.get("reason_code")
                nodes = self.db.get_auto_reported_nodes(limit=limit, offset=offset, reason_code=reason)
                total = self.db.count_auto_reported_nodes(reason_code=reason)
                response["data"] = {"auto_reported_nodes": nodes, "total": total}

            elif action == "set_node_bot_ignored":
                node_id = params.get("node_id")
                if not node_id:
                    raise ValueError("Parámetro 'node_id' obligatorio")
                is_ignored = bool(params.get("is_ignored", True))
                try:
                    from Models.MeshWatcher import MeshWatcher
                    MeshWatcher.set_ignored(str(node_id), is_ignored)
                except Exception:
                    self.db.set_node_bot_ignored(str(node_id), is_ignored)
                response["data"] = {"node_id": node_id, "is_ignored": is_ignored, "success": True}

            elif action == "set_node_fw_blocked":
                node_id = params.get("node_id")
                if not node_id:
                    raise ValueError("Parámetro 'node_id' obligatorio")
                is_blocked = bool(params.get("is_blocked", True))
                ok = self.db.set_node_fw_blocked(str(node_id), is_blocked)
            elif action == "reset_security_stats":
                self.db.reset_security_stats()
                try:
                    from Models.MeshWatcher import MeshWatcher
                    MeshWatcher.reset_stats()
                except Exception:
                    pass
                try:
                    from Models.EventBroadcaster import broadcast_event
                    broadcast_event("security_stats_reset", {})
                except Exception:
                    pass
                response["data"] = {"reset": True, "message": "Estadísticas y alertas de seguridad reiniciadas con éxito."}

            elif action == "get_capture_rules":
                active_only = bool(params.get("active_only", False))
                rules = self.db.get_capture_rules(active_only=active_only)
                response["data"] = {"rules": rules}

            elif action == "save_capture_rule":
                rule_id = self.db.save_capture_rule(
                    name=params.get("name"),
                    to_node_id=params.get("to_node_id"),
                    from_node_id=params.get("from_node_id"),
                    channel_filter=params.get("channel_filter", "all"),
                    only_encrypted=bool(params.get("only_encrypted", False)),
                    save_payload_mode=params.get("save_payload_mode", "full_encrypted"),
                    is_active=bool(params.get("is_active", True)),
                    rule_id=params.get("rule_id"),
                )
                try:
                    from Models.PacketSniffer import PacketSniffer
                    PacketSniffer.reload_rules()
                except Exception:
                    pass
                response["data"] = {"rule_id": rule_id, "saved": True}

            elif action == "toggle_capture_rule":
                r_id = params.get("rule_id")
                if not r_id:
                    raise ValueError("Parámetro 'rule_id' obligatorio")
                is_active = bool(params.get("is_active", True))
                ok = self.db.toggle_capture_rule(int(r_id), is_active)
                try:
                    from Models.PacketSniffer import PacketSniffer
                    PacketSniffer.reload_rules()
                except Exception:
                    pass
                response["data"] = {"success": ok}

            elif action == "delete_capture_rule":
                r_id = params.get("rule_id")
                if not r_id:
                    raise ValueError("Parámetro 'rule_id' obligatorio")
                ok = self.db.delete_capture_rule(int(r_id))
                try:
                    from Models.PacketSniffer import PacketSniffer
                    PacketSniffer.reload_rules()
                except Exception:
                    pass
                response["data"] = {"deleted": ok}

            elif action == "set_node_captured":
                node_id = params.get("node_id")
                if not node_id:
                    raise ValueError("Parámetro 'node_id' obligatorio")
                is_captured = bool(params.get("is_captured", True))
                crit = params.get("criteria")
                ok = self.db.set_node_captured(str(node_id), is_captured=is_captured, criteria=crit)
                try:
                    from Models.PacketSniffer import PacketSniffer
                    PacketSniffer.reload_rules()
                except Exception:
                    pass
                response["data"] = {"success": ok}

            elif action == "get_captured_packets":
                limit = int(params.get("limit", 100))
                offset = int(params.get("offset", 0))
                to_node = params.get("to_node")
                from_node = params.get("from_node")
                is_enc = params.get("is_encrypted")
                if is_enc is not None:
                    is_enc = bool(is_enc)
                is_adm = params.get("is_admin")
                if is_adm is not None:
                    is_adm = bool(is_adm)
                ch = params.get("channel")
                ch_int = int(ch) if ch is not None and str(ch).isdigit() else None

                packets = self.db.get_captured_packets(
                    limit=limit,
                    offset=offset,
                    to_node=to_node,
                    from_node=from_node,
                    is_encrypted=is_enc,
                    is_admin=is_adm,
                    channel=ch_int,
                )
                total = self.db.count_captured_packets(
                    to_node=to_node,
                    from_node=from_node,
                    is_encrypted=is_enc,
                    is_admin=is_adm,
                    channel=ch_int,
                )
                response["data"] = {
                    "packets": packets,
                    "total": total,
                    "limit": limit,
                    "offset": offset,
                }

            elif action == "get_captured_packet_by_id":
                p_id = params.get("id")
                if not p_id:
                    raise ValueError("Parámetro 'id' obligatorio")
                packet_obj = self.db.get_captured_packet_by_id(int(p_id))
                response["data"] = {"packet": packet_obj}

            elif action == "delete_captured_packet":
                p_id = params.get("id")
                if not p_id:
                    raise ValueError("Parámetro 'id' obligatorio")
                ok = self.db.delete_captured_packet(int(p_id))
                try:
                    from Models.EventBroadcaster import broadcast_event
                    broadcast_event("packet_deleted", {"id": int(p_id)})
                except Exception:
                    pass
                response["data"] = {"id": int(p_id), "deleted": ok}

            elif action == "clear_captured_packets":
                deleted_count = self.db.clear_captured_packets()
                response["data"] = {"cleared": True, "deleted_count": deleted_count}

            elif action == "update_captured_packet_note":
                p_id = params.get("id")
                if not p_id:
                    raise ValueError("Parámetro 'id' obligatorio")
                note_text = params.get("note")
                ok = self.db.update_captured_packet_note(int(p_id), note_text)
                try:
                    from Models.EventBroadcaster import broadcast_event
                    broadcast_event("packet_note_updated", {"id": int(p_id), "note": note_text})
                except Exception:
                    pass
                response["data"] = {"id": int(p_id), "note": note_text, "success": ok}

            elif action == "get_dashboard_metrics":
                from functions import get_local_node_config
                env_local_ids, _ = get_local_node_config()
                exclude_ids = set(env_local_ids)
                local_id = self.last_local_node.get("my_node_id")
                if local_id:
                    exclude_ids.add(local_id)
                response["data"] = self._enrich_dashboard_metrics(self.db.get_dashboard_metrics(exclude_node_ids=exclude_ids or None))

            elif action == "broadcast_action":
                action_type = params.get("action_type")
                channel = int(params.get("channel", 0))

                valid_types = {
                    "announce_nodeinfo": ("__ANNOUNCE_NODEINFO__", 60),
                    "announce_position": ("__ANNOUNCE_POSITION__", 60),
                    "request_nodeinfo": ("__REQ_BROADCAST_NODEINFO__", 120),
                    "request_position": ("__REQ_BROADCAST_POSITION__", 120),
                    "request_telemetry": ("__REQ_BROADCAST_TELEMETRY__", 120),
                }

                if action_type not in valid_types:
                    raise ValueError(f"Tipo de acción broadcast no válida: '{action_type}'. Válidas: {list(valid_types.keys())}")

                cmd_text, cooldown = valid_types[action_type]

                # Comprobación de cooldown por tipo de acción
                now_epoch = time.time()
                last_time = self._last_broadcast_times.get(action_type, 0.0)
                elapsed = now_epoch - last_time
                if elapsed < cooldown:
                    remaining = int(cooldown - elapsed)
                    raise ValueError(f"⚠️ Cooldown activo: espera {remaining}s antes de volver a emitir '{action_type}' para proteger la red LoRa.")

                # Encolar en outbox para que main.py lo transmita por serie/radio
                outbox_id = self.db.enqueue_outbox(cmd_text, dest="^all", channel=channel)
                self._last_broadcast_times[action_type] = now_epoch

                response["data"] = {
                    "queued": True,
                    "action_type": action_type,
                    "outbox_id": outbox_id,
                    "channel": channel,
                    "cooldown_seconds": cooldown,
                }

            elif action == "get_project_info":
                # Resumen completo de configuración, cadencias, reglas y tareas del cron
                tasks_raw = self.db.get_all_tasks_control() if hasattr(self.db, "get_all_tasks_control") else []
                routers_cfg = getattr(env, "ROUTER_NODES", []) or getattr(env, "ROUTERS_LIST", [])
                if isinstance(routers_cfg, str):
                    routers_cfg = [r.strip() for r in routers_cfg.split(",") if r.strip()]

                project_info = {
                    "env_config": {
                        "enable_traces": bool(getattr(env, "ENABLE_TRACES", True)),
                        "traces_hops": int(getattr(env, "TRACES_HOPS", 2) or 2),
                        "traces_reload_interval_hours": int(getattr(env, "TRACES_RELOAD_INTERVAL", 120) or 120),
                        "traces_retry_interval_hours": int(getattr(env, "TRACES_RETRY_INTERVAL", 24) or 24),
                        "traces_max_inactive_days": int(getattr(env, "TRACES_MAX_INACTIVE_DAYS", 7) or 7),
                        "traces_peak_start_hour": int(getattr(env, "TRACES_PEAK_START_HOUR", 8) or 8),
                        "traces_peak_end_hour": int(getattr(env, "TRACES_PEAK_END_HOUR", 23) or 23),
                        "traces_interval_peak_min": int(getattr(env, "TRACES_INTERVAL_PEAK", 60) or 60),
                        "traces_interval_offpeak_min": int(getattr(env, "TRACES_INTERVAL_OFFPEAK", 5) or 5),
                        "router_nodes": routers_cfg,
                        "router_trace_start_hour": int(getattr(env, "ROUTER_TRACE_START_HOUR", 6) or 6),
                        "router_trace_interval_seconds": int(getattr(env, "ROUTER_TRACE_INTERVAL_SECONDS", 40) or 40),
                        "router_trace_interval_hours": int(getattr(env, "ROUTER_TRACE_INTERVAL_HOURS", 24) or 24),
                        "router_max_hops": int(getattr(env, "ROUTER_MAX_HOPS", 2) or 2),
                        "router_retry_short_hours": int(getattr(env, "ROUTER_RETRY_SHORT_HOURS", 2) or 2),
                        "router_max_retries": int(getattr(env, "ROUTER_MAX_RETRIES", 3) or 3),
                        "router_retry_long_hours": int(getattr(env, "ROUTER_RETRY_LONG_HOURS", 24) or 24),
                        "router_telemetry_start_hour": int(getattr(env, "ROUTER_TELEMETRY_START_HOUR", 7) or 7),
                        "base_node_short_name": getattr(env, "BASE_NODE_SHORT_NAME", None) or getattr(env, "MESH_GATEWAY_SHORT_NAME", "RAU0") or "RAU0",
                        "base_node_id": getattr(env, "BASE_NODE_ID", None),
                        "aemet_province": getattr(env, "AEMET_PROVINCE", "Cádiz"),
                        "aemet_city": getattr(env, "AEMET_CITY", "Chipiona"),
                        "aemet_period": getattr(env, "AEMET_PERIOD", "1h"),
                        "aemet_maritime_coast_code": getattr(env, "AEMET_MARITIME_COAST_CODE", "42"),
                        "aemet_observation_station": getattr(env, "AEMET_OBSERVATION_STATION", "5972X"),
                        "aemet_expiry_warning_days": int(getattr(env, "AEMET_EXPIRY_WARNING_DAYS", 10) or 10),
                        "tides_period_min": int(getattr(env, "TIDES_PERIOD_MIN", 360) or 360),
                        "debug": bool(getattr(env, "DEBUG", False)),
                    },
                    "system_rules": {
                        "mesh_max_bytes": 200,
                        "mesh_max_parts": 3,
                        "mesh_part_delay_sec": 2.5,
                        "alert_telemetry_interval_min": 27,
                        "alert_hops_threshold": 3,
                        "alert_traces_count_in_10m": 2,
                        "ping_sfnarrow_channel_0": "Desactivado en canal 0 (SFNarrow) para evitar spam público",
                        "broadcast_cooldowns": {
                            "announce_nodeinfo": 60,
                            "announce_position": 60,
                            "request_nodeinfo": 120,
                            "request_position": 120,
                            "request_telemetry": 120,
                        },
                    },
                    "tasks_control": tasks_raw,
                }
                response["data"] = project_info

            elif action == "restart_serial":
                response["data"] = {"requested": True, "message": "Solicitud de reinicio de enlace serie registrada"}

            else:
                raise ValueError(f"Acción desconocida: '{action}'")

        except Exception as e:
            response["success"] = False
            response["error"] = str(e)

        return response

    async def _ws_handler(
        self,
        ws: websockets.WebSocketServerProtocol,
        *args: Any,
    ) -> None:
        """Maneja la conexión y ciclo de vida de un cliente WebSocket."""
        # Validación opcional de token
        if self.api_token:
            # Comprobar token en query string o header
            pass

        self.connected_clients.add(ws)
        remote_addr = getattr(ws, "remote_address", "desconocido")
        log_p(f"[Gateway WS] Cliente conectado: {remote_addr}")

        try:
            # Enviar mensaje de bienvenida
            welcome_msg = {
                "event": "welcome",
                "ts": now_utc_iso(),
                "data": {
                    "version": "1.0",
                    "server": "meshassistant-gateway",
                    "local_node": self.last_local_node,
                    "system_status": self.last_system_status,
                },
            }
            await ws.send(json.dumps(welcome_msg, ensure_ascii=False))

            async for message in ws:
                try:
                    request = json.loads(message)
                    if isinstance(request, dict):
                        response = await self._handle_action(ws, request)
                        await ws.send(json.dumps(response, ensure_ascii=False))
                except json.JSONDecodeError:
                    err_resp = {
                        "type": "response",
                        "success": False,
                        "error": "Payload no es un JSON válido",
                    }
                    await ws.send(json.dumps(err_resp, ensure_ascii=False))
        except websockets.exceptions.ConnectionClosed:
            pass
        except Exception as e:
            log_p(f"[Gateway WS] Error en handler de cliente: {e}", level="DEBUG")
        finally:
            self.connected_clients.discard(ws)
            log_p(f"[Gateway WS] Cliente desconectado: {remote_addr}")

    def _process_http_request(self, connection: Any, request: Any) -> Optional[Any]:
        """Procesa peticiones HTTP entrantes para servir la SPA del mini dashboard de forma 100% offline."""
        # Si es una petición de WebSocket upgrade, permitir que continúe el handshake
        upgrade_hdr = request.headers.get("Upgrade", "").lower()
        conn_hdr = request.headers.get("Connection", "").lower()
        if "websocket" in upgrade_hdr or "upgrade" in conn_hdr:
            return None

        # Petición HTTP estándar
        from websockets.http11 import Response, Headers

        path = request.path.split("?")[0]
        if path == "/" or not path:
            path = "/index.html"

        # Resolver ruta segura dentro del directorio web/
        web_dir = os.path.abspath(os.path.join(BASE_DIR, "web"))
        requested_file = os.path.abspath(os.path.join(web_dir, path.lstrip("/")))

        # Prevención de Directory Traversal y comprobación de existencia
        if not requested_file.startswith(web_dir) or not os.path.isfile(requested_file):
            headers = Headers()
            headers["Content-Type"] = "text/plain; charset=utf-8"
            return Response(404, "Not Found", headers, b"404 Not Found")

        # Determinar MIME type adecuado
        content_type = "application/octet-stream"
        if requested_file.endswith(".html"):
            content_type = "text/html; charset=utf-8"
        elif requested_file.endswith(".js"):
            content_type = "application/javascript; charset=utf-8"
        elif requested_file.endswith(".css"):
            content_type = "text/css; charset=utf-8"
        elif requested_file.endswith(".svg"):
            content_type = "image/svg+xml"
        elif requested_file.endswith(".json"):
            content_type = "application/json; charset=utf-8"
        elif requested_file.endswith(".png"):
            content_type = "image/png"
        elif requested_file.endswith(".ico"):
            content_type = "image/x-icon"

        try:
            with open(requested_file, "rb") as f:
                body = f.read()

            headers = Headers()
            headers["Content-Type"] = content_type
            headers["Content-Length"] = str(len(body))
            headers["Cache-Control"] = "no-cache, no-store, must-revalidate, max-age=0"
            headers["Pragma"] = "no-cache"
            headers["Expires"] = "0"
            return Response(200, "OK", headers, body)
        except Exception as e:
            log_p(f"[Gateway HTTP] Error leyendo archivo {requested_file}: {e}", level="WARN")
            headers = Headers()
            headers["Content-Type"] = "text/plain; charset=utf-8"
            return Response(500, "Internal Server Error", headers, b"500 Internal Server Error")

    async def start(self) -> None:
        """Inicia el servidor WebSocket y el receptor Unix Socket."""
        self._running = True
        loop = asyncio.get_running_loop()

        # 1. Configurar y limpiar socket Unix DGRAM
        if os.path.exists(self.socket_path):
            try:
                os.unlink(self.socket_path)
            except OSError:
                pass

        unix_sock = socket.socket(socket.AF_UNIX, socket.SOCK_DGRAM)
        unix_sock.bind(self.socket_path)
        unix_sock.setblocking(False)

        transport, protocol = await loop.create_datagram_endpoint(
            lambda: UnixSocketProtocol(self),
            sock=unix_sock,
        )
        log_p(f"[Gateway] Escuchando eventos IPC en {self.socket_path}")

        # 2. Iniciar servidor WebSocket TCP con soporte HTTP estático
        server = await websockets.serve(
            self._ws_handler,
            self.host,
            self.port,
            process_request=self._process_http_request,
        )
        log_p(f"[Gateway] Servidor WebSocket y Web UI activos en http://{self.host}:{self.port}")

        try:
            await asyncio.Future()  # Mantener corriendo
        finally:
            server.close()
            await server.wait_closed()
            transport.close()
            if os.path.exists(self.socket_path):
                try:
                    os.unlink(self.socket_path)
                except OSError:
                    pass


def main() -> None:
    """Punto de entrada principal para el daemon Gateway."""
    log_p("Iniciando servicio Meshassistant Gateway...")
    gateway = GatewayService()
    try:
        asyncio.run(gateway.start())
    except KeyboardInterrupt:
        log_p("Servicio Gateway detenido por el usuario.")


if __name__ == "__main__":
    main()
