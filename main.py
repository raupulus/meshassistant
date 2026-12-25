import env
import time
from datetime import datetime, timedelta
from time import sleep
from functions import log_p, sanitize_text, now_madrid, now_utc, now_utc_iso
from Models.SerialInterface import SerialInterface
from create_db import ensure_database
import json

# Ruta del dispositivo serial
SERIAL_DEVICE_PATH = env.SERIAL_DEVICE_PATH

def loop():
    interface = SerialInterface(SERIAL_DEVICE_PATH)

    try:
        interface.connect()

        # Mantener el script ejecutándose
        from Models.Database import Database
        from Models.Aemet import Aemet
        db = Database()
        aemet = Aemet()

        while True:
            # Reconexión ordenada si el nodo se cayó o aún no está conectado.
            if interface.interface is None or interface._needs_reconnect:
                interface.reconnect_if_needed()
                sleep(2)
                continue

            # Vigilancia periódica de salud de la interfaz serie (Watchdog)
            interface.check_watchdog()
            if interface._needs_reconnect:
                continue

            # Procesar (si hay) un trace pendiente encolado por cron (en la misma tabla traces)
            try:
                import env as _env
                _rcfg = getattr(_env, 'ROUTER_NODES', None) or getattr(_env, 'ROUTERS_LIST', None) or []
                if isinstance(_rcfg, str):
                    _rcfg = [r.strip() for r in _rcfg.split(',') if r.strip()]

                pending = db.get_next_pending_trace(router_identifiers=_rcfg)
                if pending:
                    node_id = pending.get('to')
                    now_hour = now_madrid().hour
                    peak_start = int(getattr(env, 'TRACES_PEAK_START_HOUR', 8) or 8)
                    peak_end = int(getattr(env, 'TRACES_PEAK_END_HOUR', 23) or 23)
                    if peak_start <= now_hour < peak_end:
                        trace_timeout = float(getattr(env, 'TRACES_TIMEOUT_PEAK', 30.0) or 30.0)
                    else:
                        trace_timeout = float(getattr(env, 'TRACES_TIMEOUT_OFFPEAK', 60.0) or 60.0)

                    log_p(f"[traceroute] Iniciando trace #{pending['id']} hacia {node_id} (timeout={trace_timeout:.0f}s)")
                    try:
                        # Ejecutar traceroute y capturar texto + hops hacia destino
                        result = interface.traceroute(node_id, timeout=trace_timeout)
                        text = (result or {}).get('text', '')
                        forward = (result or {}).get('forward', []) or []
                        backward = (result or {}).get('backward', []) or []

                        # Resolver nombres del destino
                        to_row = db.get_node(node_id)
                        to_name = (to_row or {}).get('name') if to_row else None
                        to_short = (to_row or {}).get('short_name') if to_row else None

                        # Construir hasta 7 hops de ida con nombres desde BD (si existen)
                        hops = []
                        for hop in forward[:7]:
                            hid = hop.get('id')
                            hsnr = hop.get('snr')
                            hrow = db.get_node(hid) if hid else None
                            hops.append({
                                'id': hid,
                                'name': (hrow or {}).get('name') if hrow else None,
                                'name_short': (hrow or {}).get('short_name') if hrow else None,
                                'snr': hsnr,
                                'rssi': (hrow or {}).get('rssi') if hrow else None,
                            })

                        # Construir hasta 7 hops de regreso
                        return_hops = []
                        for hop in backward[:7]:
                            hid = hop.get('id')
                            hsnr = hop.get('snr')
                            hrow = db.get_node(hid) if hid else None
                            return_hops.append({
                                'id': hid,
                                'name': (hrow or {}).get('name') if hrow else None,
                                'name_short': (hrow or {}).get('short_name') if hrow else None,
                                'snr': hsnr,
                                'rssi': (hrow or {}).get('rssi') if hrow else None,
                            })

                        # Validar si el trace fue realmente exitoso (alcanzó algún salto y no abortó en error)
                        is_success = bool(forward or backward) and ("max_retransmit" not in text.lower() or "route traced back to us" in text.lower())
                        if is_success:
                            interface.record_trace_success()

                        # Marcar trace en la MISMA fila, guardando el texto en data_raw
                        db.mark_trace_done_with_route(
                            pending['id'], is_success,
                            text=text,
                            to_name=to_name,
                            to_name_short=to_short,
                            hops=hops,
                            return_hops=return_hops,
                        )
                        log_p(f"[traceroute] Trace #{pending['id']} finalizado (éxito={is_success}): {text[:60]}")

                        # Notificar a la pasarela WiFi
                        try:
                            from Models.EventBroadcaster import broadcast_event
                            broadcast_event("trace_completed", {
                                "trace_id": pending['id'],
                                "to": node_id,
                                "to_name": to_name,
                                "to_name_short": to_short,
                                "success": True,
                                "hops_forward": hops,
                                "hops_backward": return_hops,
                                "raw_text": text,
                            })
                        except Exception:
                            pass
                    except (Exception, SystemExit) as e:
                        # En caso de fallo, guardar el error como texto plano en data_raw
                        error_txt = f"{e.__class__.__name__}: {e}"
                        if "timeout" in error_txt.lower():
                            interface.record_trace_timeout()
                        log_p(f"[traceroute] Trace #{pending['id']} falló: {error_txt}", level="WARN")
                        db.mark_trace_done_with_route(
                            pending['id'], False,
                            text=error_txt,
                            to_name=None,
                            to_name_short=None,
                            hops=None,
                        )
                        try:
                            from Models.EventBroadcaster import broadcast_event
                            broadcast_event("trace_completed", {
                                "trace_id": pending['id'],
                                "to": node_id,
                                "success": False,
                                "error": error_txt,
                            })
                        except Exception:
                            pass
            except (Exception, SystemExit) as e:
                log_p(f"[traceroute] Error en bucle de traces: {e}", level="WARN")
                # No interrumpir el loop por errores de BD
                pass

            # Despacho de mensajes pendientes en cola de salida (Web / API / Gateway)
            try:
                pending_msg = db.get_next_pending_outbox()
                if pending_msg:
                    out_id = pending_msg['id']
                    out_text = pending_msg['text']
                    out_dest = pending_msg['dest']
                    out_ch = pending_msg['channel']

                    ok = False
                    try:
                        if out_text == "__REQ_NODEINFO__":
                            log_p(f"[outbox] Procesando solicitud NodeInfo para '{out_dest}'")
                            ok = interface.request_node_info(out_dest)
                        elif out_text == "__ANNOUNCE_NODEINFO__":
                            log_p(f"[outbox] Emitiendo anuncio NodeInfo del bot a '{out_dest}'")
                            ok = interface.announce_node_info(out_dest)
                        elif out_text == "__ANNOUNCE_POSITION__":
                            log_p(f"[outbox] Emitiendo anuncio de Posición del bot a '{out_dest}' ch={out_ch}")
                            ok = interface.announce_position(out_dest, channel_index=out_ch)
                        elif out_text == "__REQ_BROADCAST_NODEINFO__":
                            log_p(f"[outbox] Procesando sondeo broadcast de NodeInfo a '{out_dest}'")
                            ok = interface.request_node_info("^all")
                        elif out_text == "__REQ_BROADCAST_POSITION__":
                            log_p(f"[outbox] Procesando sondeo broadcast de Posición a '{out_dest}' ch={out_ch}")
                            ok = interface.request_position("^all", channel_index=out_ch, want_response=True)
                        elif out_text == "__REQ_BROADCAST_TELEMETRY__":
                            log_p(f"[outbox] Procesando sondeo broadcast de Telemetría/Batería a '{out_dest}' ch={out_ch}")
                            ok = interface.request_telemetry("^all", channel_index=out_ch, telemetry_type="device_metrics")
                        elif out_text == "__REQ_TELEMETRY__":
                            log_p(f"[outbox] Procesando solicitud de Telemetría/Batería para '{out_dest}'")
                            ok = interface.request_telemetry(out_dest, channel_index=out_ch, telemetry_type="device_metrics")
                        elif out_text == "__REQ_POWER_TELEMETRY__":
                            log_p(f"[outbox] Procesando solicitud de Telemetría de Potencia (INA) para '{out_dest}'")
                            ok = interface.request_telemetry(out_dest, channel_index=out_ch, telemetry_type="power_metrics")
                        else:
                            log_p(f"[outbox] Transmitiendo mensaje #{out_id} a '{out_dest}' ch={out_ch}: {out_text[:40]}")
                            ok = interface.send(out_text, dest=out_dest, channel=out_ch)
                            
                            try:
                                from Models.EventBroadcaster import broadcast_event
                                from functions import now_utc_iso
                                my_info = getattr(interface.interface, 'myInfo', None)
                                my_id = f"!{my_info.my_node_num:08x}" if getattr(my_info, 'my_node_num', None) else "local"
                                broadcast_event("message_rx", {
                                    "outbox_id": out_id,
                                    "from": my_id,
                                    "from_name": "Bot (Local)",
                                    "from_short_name": "BOT",
                                    "to": out_dest,
                                    "channel": out_ch,
                                    "text": out_text,
                                    "is_direct": (out_dest != '^all'),
                                    "is_outgoing": True,
                                    "via_mqtt": False,
                                }, ts=now_utc_iso())
                            except Exception:
                                pass
                    except Exception as e:
                        log_p(f"[outbox] Error ejecutando comando #{out_id} ('{out_text}'): {e}", level="WARN")
                        ok = False
                    finally:
                        db.mark_outbox_sent(out_id, ok=ok)
            except (Exception, SystemExit) as e:
                log_p(f"[outbox] Error procesando mensaje saliente: {e}", level="WARN")

            # Publicación de alertas AEMET (si hay API propia o API key AEMET, y dentro de ventana horaria)
            try:
                from Models.OfficialWeatherClient import is_official_weather_api_enabled, compact_alerts_for_radio
                if getattr(__import__('env'), 'AEMET_API_KEY', None) or is_official_weather_api_enabled():
                    now_hour = now_madrid().hour
                    if aemet.is_within_hour_window(now_hour):
                        target_channels = aemet.channels or []
                        if target_channels:
                            # Procesar las alertas pendientes en bloque compacto (agrupando zonas/tramos contiguos)
                            pending_alerts = db.aemet_get_all_unpublished(limit=20)
                            fresh_alerts = []
                            for candidate in pending_alerts:
                                if db.aemet_is_same_alert_published_today(
                                    candidate.get('data_raw', ''),
                                    candidate.get('province'),
                                ):
                                    db.aemet_mark_published(candidate['id'])
                                    continue
                                fresh_alerts.append(candidate)

                            if fresh_alerts:
                                from functions import split_messages, MESH_MAX_BYTES, MESH_MAX_PARTS

                                def build_aemet_messages(text: str) -> list[str]:
                                    # Mensajería Meshtastic: máx 200 caracteres por mensaje.
                                    # Hasta 3 partes con cabecera 'AEMET i/n:'.
                                    hdr_single = 'AEMET:'
                                    hdr_reserve = len('AEMET 3/3: ')

                                    # Caso 1: cabe en un único mensaje
                                    body_cap_single = MESH_MAX_BYTES - (len(hdr_single) + 1)
                                    if len(text) <= body_cap_single:
                                        return [f"{hdr_single} {text}"]

                                    # Caso 2: trocear el cuerpo reservando sitio para la cabecera
                                    chunks = split_messages(
                                        text,
                                        max_bytes=MESH_MAX_BYTES - hdr_reserve,
                                        max_parts=MESH_MAX_PARTS,
                                    )
                                    n = len(chunks)
                                    return [f"AEMET {i}/{n}: {c}"[:MESH_MAX_BYTES]
                                            for i, c in enumerate(chunks, start=1)]

                                compacted_texts = compact_alerts_for_radio(fresh_alerts)
                                sent_any_batch = False
                                for g_idx, raw_msg in enumerate(compacted_texts):
                                    base_text = sanitize_text(raw_msg)
                                    if not base_text:
                                        continue
                                    messages = build_aemet_messages(base_text)
                                    sent_this = False
                                    for ch_idx, ch in enumerate(target_channels):
                                        part_ok = False
                                        for idx, msg in enumerate(messages):
                                            ok = interface.send(msg, dest='^all', channel=ch)
                                            if ok:
                                                part_ok = True
                                            if idx < len(messages) - 1:
                                                sleep(2.5)
                                        if part_ok:
                                            sent_this = True
                                            db.set_task_run(f'aemet_publish_ch_{ch}')
                                        if ch_idx < len(target_channels) - 1:
                                            sleep(2.5)
                                    if sent_this:
                                        sent_any_batch = True
                                        if g_idx < len(compacted_texts) - 1:
                                            sleep(3.0)
                                    else:
                                        break

                                if sent_any_batch:
                                    for candidate in fresh_alerts:
                                        db.aemet_mark_published(candidate['id'])
            except Exception as e:
                log_p(f"Error publicando alerta AEMET: {e}", level="WARN")

            # Publicación de alertas sísmicas IGN (24/7 para sismos cercanos relevantes, compactados en lote)
            try:
                from Models.OfficialWeatherClient import (
                    is_official_weather_api_enabled,
                    get_earthquake_alert_config,
                    resolve_channel_indices,
                    earthquake_should_alert_radio,
                    compact_earthquakes_for_radio,
                )
                if is_official_weather_api_enabled():
                    eq_cfg = get_earthquake_alert_config()
                    if eq_cfg["enabled"]:
                        eq_channels = resolve_channel_indices(eq_cfg["channels"]) if eq_cfg["channels"] else resolve_channel_indices(aemet.channels)
                        if eq_channels:
                            candidates = db.earthquakes_get_unpublished_candidates(
                                min_magnitude=eq_cfg["min_magnitude"],
                                alert_levels=eq_cfg["alert_levels"],
                                max_distance_km=eq_cfg["max_distance_km"],
                                max_age_hours=eq_cfg["max_age_hours"],
                                limit=20,
                            )
                            eligible = [
                                ev for ev in candidates
                                if earthquake_should_alert_radio(
                                    ev,
                                    min_magnitude=eq_cfg["min_magnitude"],
                                    alert_levels=eq_cfg["alert_levels"],
                                    max_distance_km=eq_cfg["max_distance_km"],
                                    max_age_hours=eq_cfg["max_age_hours"],
                                )
                            ]
                            if eligible:
                                eq_msg = compact_earthquakes_for_radio(eligible)
                                sent_eq = False
                                for ch_idx, ch in enumerate(eq_channels):
                                    if interface.send(eq_msg, dest='^all', channel=ch):
                                        sent_eq = True
                                    if ch_idx < len(eq_channels) - 1:
                                        sleep(2.5)
                                if sent_eq:
                                    for ev in eligible:
                                        db.earthquake_mark_published(ev["event_id"])
                                    log_p(f"[sismos] Alerta sísmica publicada en radio (eventos={len(eligible)}): {eq_msg}")
            except Exception as e:
                log_p(f"Error publicando alerta sísmica IGN: {e}", level="WARN")

            # Despacho de mensajes programados / cola de difusión periódica (Módulo 04)
            try:
                from functions import compute_next_scheduled_run, is_scheduled_run_expired
                missed_window_min = int(getattr(env, 'SCHEDULED_MISSED_WINDOW_MINUTES', 30) or 30)
                pending_sched = db.get_pending_scheduled_messages()
                for s_msg in pending_sched:
                    msg_id = s_msg['id']
                    raw_text = s_msg['message']
                    raw_channels = s_msg.get('channels', 'all')
                    p_type = s_msg.get('period_type', 'hours')
                    p_val = max(1, int(s_msg.get('period_value', 1)))
                    anchor_at = s_msg.get('start_at') or s_msg.get('next_run_at')

                    # Si un mensaje recurrente venció hace más de la ventana de tolerancia
                    # (ej. tras un apagón o desconexión), no emitirlo a destiempo: reprogramar al próximo slot anclado.
                    now_check = now_utc()
                    if is_scheduled_run_expired(
                        s_msg.get('next_run_at'),
                        p_type,
                        now_dt=now_check,
                        max_delay_minutes=missed_window_min,
                    ):
                        next_run_iso = compute_next_scheduled_run(anchor_at, p_type, p_val, now_dt=now_check)
                        db.reschedule_scheduled_message(msg_id, next_run_iso)
                        log_p(
                            f"[scheduled] Mensaje #{msg_id} omitido por ventana expirada "
                            f"(programado={s_msg.get('next_run_at')}, tolerancia={missed_window_min}m). "
                            f"Reprogramado a {next_run_iso}"
                        )
                        continue

                    # Resolver canales de destino (0..7 o todos)
                    target_chs = []
                    if str(raw_channels).lower() in ('all', '*', 'todos', '["all"]'):
                        target_chs = [0, 1, 2, 3, 4, 5, 6, 7]
                    else:
                        try:
                            if isinstance(raw_channels, list):
                                target_chs = [int(c) for c in raw_channels]
                            elif str(raw_channels).startswith('['):
                                target_chs = [int(c) for c in json.loads(raw_channels)]
                            else:
                                target_chs = [int(c.strip()) for c in str(raw_channels).split(',') if c.strip().isdigit()]
                        except Exception:
                            target_chs = [0]

                    if not target_chs:
                        target_chs = [0]

                    # Comprobar si el mensaje es un comando dinámico del bot (ej: /chiste, /weather, /estado, /marea, etc.)
                    from data import commands_dict
                    from functions import search_command
                    command, cmd_args = search_command(raw_text)

                    generated_parts = []
                    if command and command in commands_dict:
                        log_p(f"[scheduled] Ejecutando comando dinámico '{command}' para difusión programada...")

                        class ScheduledReplyCapture:
                            def __init__(self, serial_if):
                                self.serial_if = serial_if
                                self.captured = []

                            def reply_to_message(self, text, metadata=None, reply_id=None):
                                if text:
                                    self.captured.append(text)

                            def send(self, text, dest="^all", channel=0):
                                if text:
                                    self.captured.append(text)

                            def __getattr__(self, name):
                                return getattr(self.serial_if, name)

                        capture_interface = ScheduledReplyCapture(interface)
                        dummy_metadata = {
                            "node_from": {"id": "!SCHEDULED", "name": "Programador"},
                            "node_to": "^all",
                            "channel": 4,  # Canal bots para permitir comandos con restricción
                            "is_direct": True, # Permitir respuesta de comandos como /estado o /stats
                            "is_scheduled": True,
                        }

                        try:
                            commands_dict[command]["callback"](
                                capture_interface,
                                cmd_args,
                                raw_text,
                                dummy_metadata,
                            )
                            generated_parts = capture_interface.captured
                        except Exception as e:
                            log_p(f"[scheduled] Error ejecutando callback de '{command}': {e}", level="WARN")
                            generated_parts = []

                    if not generated_parts:
                        generated_parts = [raw_text]

                    log_p(f"[scheduled] Emitiendo mensaje #{msg_id} ({len(generated_parts)} partes) a canales {target_chs}")

                    for ch_i, ch in enumerate(target_chs):
                        for p_i, part in enumerate(generated_parts):
                            interface.send(part, dest="^all", channel=ch)
                            if p_i < len(generated_parts) - 1:
                                sleep(2.5)
                        if ch_i < len(target_chs) - 1:
                            sleep(2.5)

                    # Calcular próximo disparo anclado a start_at (evita deriva horaria y respeta DST en días)
                    next_run_iso = compute_next_scheduled_run(
                        anchor_at,
                        p_type,
                        p_val,
                        now_dt=now_utc(),
                    )

                    db.mark_scheduled_message_sent(msg_id, next_run_at=next_run_iso)
            except Exception as e:
                log_p(f"[scheduled] Error despachando mensajes programados: {e}", level="WARN")

            # Heartbeat y telemetría de hardware de la RPi / Bot para la pasarela WiFi (Módulo 05)
            try:
                from functions import get_system_telemetry
                from Models.EventBroadcaster import broadcast_event

                telem = get_system_telemetry()
                telem["uart_connected"] = interface.interface is not None
                telem["serial_port"] = SERIAL_DEVICE_PATH
                telem["nodes_in_memory"] = len(interface.node_dict)

                broadcast_event("system_status", {
                    "uart_connected": interface.interface is not None and not interface._needs_reconnect,
                    "serial_port": SERIAL_DEVICE_PATH,
                    "nodes_in_memory": len(interface.node_dict),
                    "last_rx_timestamp": getattr(interface, 'last_rx_timestamp', None),
                    "rx_silence_seconds": int(time.time() - interface.last_rx_timestamp) if getattr(interface, 'last_rx_timestamp', None) else 0,
                })
                broadcast_event("system_telemetry", telem)

                # Consultar y emitir telemetría de canal y datos del nodo local
                if interface and interface.interface:
                    my_info = getattr(interface.interface, 'myInfo', None)
                    my_num = getattr(my_info, 'my_node_num', None)
                    if my_num:
                        my_id = f"!{my_num:08x}"
                        ln = {}
                        if hasattr(interface.interface, 'nodes') and my_id in interface.interface.nodes:
                            ln = interface.interface.nodes[my_id]
                        elif hasattr(interface.interface, 'nodesByNum') and my_num in interface.interface.nodesByNum:
                            ln = interface.interface.nodesByNum[my_num]

                        if isinstance(ln, dict):
                            user = ln.get('user', {})
                            broadcast_event("local_node_info", {
                                "my_node_id": user.get('id') or my_id,
                                "my_num": my_num,
                                "name": user.get('longName'),
                                "short_name": user.get('shortName'),
                                "hw_model": user.get('hwModel'),
                                "region": str(getattr(my_info, 'region', None) or ''),
                            })

                            dm = ln.get('deviceMetrics') or ln.get('device_metrics') or {}
                            ch_u = dm.get('channelUtilization') if dm.get('channelUtilization') is not None else dm.get('channel_utilization')
                            a_tx = dm.get('airUtilTx') if dm.get('airUtilTx') is not None else dm.get('air_util_tx')
                            if ch_u is not None or a_tx is not None:
                                broadcast_event("channel_metrics", {
                                    "channel_util": ch_u,
                                    "air_util_tx": a_tx,
                                })
            except Exception:
                pass

            sleep(5)

    except KeyboardInterrupt:
        print("\n\n👋 Cerrando conexión...")
        if interface:
            interface.disconnect()
        print("Desconectado correctamente")

        exit(0)

    except Exception as e:
        print(f"Error: {e}")
        print("\nAsegúrate de que:")
        print("  - El dispositivo Meshtastic está conectado por USB/UART")
        print("  - Tienes permisos para acceder al puerto serial")
        print("  - La librería meshtastic está instalada: pip install meshtastic")
        if interface:
            sleep(5)
            interface.disconnect()


def main():
    log_p("Iniciando receptor de mensajes Meshtastic por UART...")
    log_p("Presiona Ctrl+C para salir\n")

    try:
        # Asegurar base de datos creada (solo crea si no existe)
        ensure_database()

        # El daemon debe seguir vivo pase lo que pase: si loop() cae por una
        # desconexión del puerto serie o una excepción no controlada, esperamos
        # un margen prudencial y reintentamos el bucle/reconexión indefinidamente.
        while True:
            try:
                loop()
            except KeyboardInterrupt:
                # Salida controlada por el usuario
                break
            except Exception as e:
                log_p(f"Reconexión tras caída del loop: {e}", level="WARN")
                sleep(10)
    except KeyboardInterrupt:
        # Fin controlado durante el arranque
        pass

if __name__ == "__main__":
    main()
