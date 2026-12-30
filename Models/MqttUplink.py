from __future__ import annotations

import atexit
import collections
import queue
import random
import ssl
import threading
import time
from typing import Any, Dict, Iterable, List, Optional, Tuple

from functions import log_p

# Constantes Meshtastic
BROADCAST_NUM = 0xFFFFFFFF
PORTNUM_TEXT_MESSAGE_APP = 1
PORTNUM_ADMIN_APP = 6


def is_mqtt_uplink_enabled() -> bool:
    """Devuelve True si el puente MQTT uplink desde Python está habilitado y configurado en env.py."""
    try:
        import env
        enabled = bool(getattr(env, "MQTT_UPLINK_ENABLED", False))
        host = str(getattr(env, "MQTT_UPLINK_HOST", "") or "").strip()
        return enabled and bool(host)
    except Exception:
        return False


def get_mqtt_uplink_config() -> Dict[str, Any]:
    """Lee la configuración del puente MQTT uplink desde env.py con valores seguros."""
    try:
        import env
    except Exception:
        env = None

    def _get(name: str, default: Any) -> Any:
        return getattr(env, name, default) if env is not None else default

    raw_channels = _get("MQTT_UPLINK_CHANNELS", ["SFNarrow", "Andalucia", "Cadiz", "sos"])
    if isinstance(raw_channels, str):
        channels_list = [c.strip() for c in raw_channels.split(",") if c.strip()]
    elif isinstance(raw_channels, (list, tuple, set)):
        channels_list = [str(c).strip() for c in raw_channels if str(c).strip()]
    else:
        channels_list = []

    root = str(_get("MQTT_UPLINK_ROOT", "msh/EU_868") or "msh/EU_868").strip().strip("/")
    gateway_id = str(_get("MQTT_UPLINK_GATEWAY_ID", "") or "").strip().lower()
    if gateway_id and not gateway_id.startswith("!"):
        gateway_id = f"!{gateway_id}"

    try:
        port = int(_get("MQTT_UPLINK_PORT", 8883) or 8883)
    except (TypeError, ValueError):
        port = 8883

    try:
        queue_max = max(16, int(_get("MQTT_UPLINK_QUEUE_MAX", 256) or 256))
    except (TypeError, ValueError):
        queue_max = 256

    try:
        max_item_age = max(10, int(_get("MQTT_UPLINK_MAX_ITEM_AGE_SEC", 300) or 300))
    except (TypeError, ValueError):
        max_item_age = 300

    try:
        connect_timeout = max(2.0, min(15.0, float(_get("MQTT_UPLINK_CONNECT_TIMEOUT", 5.0) or 5.0)))
    except (TypeError, ValueError):
        connect_timeout = 5.0

    try:
        keepalive = max(10, min(120, int(_get("MQTT_UPLINK_KEEPALIVE", 30) or 30)))
    except (TypeError, ValueError):
        keepalive = 30

    try:
        backoff_min = max(1.0, float(_get("MQTT_UPLINK_BACKOFF_MIN", 2.0) or 2.0))
    except (TypeError, ValueError):
        backoff_min = 2.0

    try:
        backoff_max = max(backoff_min, float(_get("MQTT_UPLINK_BACKOFF_MAX", 60.0) or 60.0))
    except (TypeError, ValueError):
        backoff_max = 60.0

    try:
        log_interval = max(30.0, float(_get("MQTT_UPLINK_LOG_INTERVAL_SEC", 300.0) or 300.0))
    except (TypeError, ValueError):
        log_interval = 300.0

    return {
        "enabled": bool(_get("MQTT_UPLINK_ENABLED", False)),
        "host": str(_get("MQTT_UPLINK_HOST", "") or "").strip(),
        "port": port,
        "tls": bool(_get("MQTT_UPLINK_TLS", True)),
        "tls_insecure": bool(_get("MQTT_UPLINK_TLS_INSECURE", False)),
        "username": str(_get("MQTT_UPLINK_USERNAME", "") or "").strip(),
        "password": str(_get("MQTT_UPLINK_PASSWORD", "") or ""),
        "root": root,
        "gateway_id": gateway_id,
        "channels": channels_list,
        "queue_max": queue_max,
        "max_item_age_sec": max_item_age,
        "connect_timeout": connect_timeout,
        "keepalive": keepalive,
        "backoff_min": backoff_min,
        "backoff_max": backoff_max,
        "log_interval_sec": log_interval,
    }


def _resolve_channel_name(channel_idx: int, interface: Any = None) -> Optional[str]:
    """Resuelve el nombre del canal Meshtastic desde la interfaz local o data.channels."""
    try:
        idx = int(channel_idx)
    except (TypeError, ValueError):
        return None

    # 1. Intentar leer el nombre real configurado en el nodo local
    try:
        local_node = getattr(interface, "localNode", None) if interface is not None else None
        channels = getattr(local_node, "channels", None)
        if channels:
            for ch in channels:
                if getattr(ch, "index", None) == idx and getattr(ch, "role", 0) != 0:
                    name = str(getattr(ch.settings, "name", "") or "").strip()
                    if name:
                        return name
    except Exception:
        pass

    # 2. Fallback a data.channels
    try:
        from data import channels as channels_map
        info = channels_map.get(idx)
        if isinstance(info, dict) and info.get("name"):
            return str(info["name"]).strip()
    except Exception:
        pass

    return None


def _resolve_gateway_id(configured_gw_id: str, interface: Any = None) -> Optional[str]:
    """Resuelve el ID canónico '!xxxxxxxx' en minúsculas del gateway local."""
    if configured_gw_id:
        gw = configured_gw_id.strip().lower()
        return gw if gw.startswith("!") else f"!{gw}"

    # 1. Desde myInfo de la interfaz conectada
    try:
        my_info = getattr(interface, "myInfo", None) if interface is not None else None
        my_num = getattr(my_info, "my_node_num", None)
        if my_num:
            return f"!{int(my_num):08x}"
    except Exception:
        pass

    # 2. Desde env.LOCAL_NODE_ID
    try:
        from functions import get_local_node_config
        local_ids, _ = get_local_node_config()
        for lid in local_ids:
            s = str(lid).strip().lower()
            if s.startswith("!") and len(s) == 9:
                return s
    except Exception:
        pass

    return None


def _portnum_to_int(raw_pkt: Any) -> Optional[int]:
    """Extrae el portnum entero del MeshPacket protobuf si tiene bloque decoded."""
    try:
        if raw_pkt.HasField("decoded"):
            return int(raw_pkt.decoded.portnum)
    except Exception:
        pass
    return None


class MqttUplinkBridge:
    """Puente MQTT solo-uplink completamente asíncrono, acotado en memoria y no bloqueante.

    Garantías de aislamiento y resiliencia:
    - `enqueue_rx_packet` y `enqueue_outbound_packet` NUNCA bloquean ni realizan I/O de red o disco.
    - La cola en memoria tiene tamaño fijo (`queue_max`); si el broker/Internet está caído,
      se descartan los elementos más antiguos sin acumular RAM ni afectar al bot.
    - Toda la conectividad TCP/TLS/DNS/MQTT corre en un único hilo demonio aislado con
      timeouts cortos (`connect_timeout`) y backoff exponencial acotado con jitter.
    - Filtra estrictamente canales autorizados, descarta paquetes `via_mqtt`, PKI, admin y
      mensajes de texto directos (DM), y deduplica por `(from_num, packet_id)`.
    - Solo publica (nunca suscribe): cero downlink hacia la radio RF.
    """

    def __init__(self, config: Optional[Dict[str, Any]] = None) -> None:
        self.cfg = dict(config) if config is not None else get_mqtt_uplink_config()
        self.enabled = bool(self.cfg.get("enabled") and self.cfg.get("host"))

        # Mapa case-insensitive -> nombre canónico del canal permitido (respetando ACL del broker)
        self._allowed_channels: Dict[str, str] = {
            c.lower(): c for c in (self.cfg.get("channels") or []) if c
        }

        self._queue: queue.Queue[Tuple[float, str, bytes]] = queue.Queue(
            maxsize=int(self.cfg.get("queue_max", 256))
        )
        self._dedup_lock = threading.Lock()
        self._seen_keys: collections.OrderedDict[Tuple[int, int], float] = collections.OrderedDict()
        self._dedup_max = 512

        self._stop_event = threading.Event()
        self._worker_thread: Optional[threading.Thread] = None
        self._connected = False
        self._last_err_log_mono = 0.0
        self._offline_logged = False
        self._stats_lock = threading.Lock()
        self._stats: Dict[str, Any] = {
            "enqueued": 0,
            "published": 0,
            "dropped_full": 0,
            "dropped_stale": 0,
            "filtered": 0,
            "duplicates": 0,
            "errors": 0,
            "reconnects": 0,
            "last_publish_at": None,
            "last_error": None,
        }

    def _inc_stat(self, key: str, delta: int = 1) -> None:
        with self._stats_lock:
            self._stats[key] = int(self._stats.get(key, 0)) + delta

    def get_stats(self) -> Dict[str, Any]:
        with self._stats_lock:
            snap = dict(self._stats)
        snap["enabled"] = self.enabled
        snap["connected"] = self._connected
        snap["queue_size"] = self._queue.qsize()
        return snap

    def start(self) -> bool:
        """Arranca el hilo demonio en segundo plano si el uplink está habilitado."""
        if not self.enabled:
            return False
        if self._worker_thread is not None and self._worker_thread.is_alive():
            return True

        # Comprobar disponibilidad de paho-mqtt sin lanzar excepción hacia el bot
        try:
            import paho.mqtt.client  # noqa: F401
        except ImportError:
            log_p(
                "[mqtt_uplink] paho-mqtt no está instalado; puente MQTT desactivado sin afectar al bot.",
                level="WARN",
            )
            self.enabled = False
            return False

        self._stop_event.clear()
        self._worker_thread = threading.Thread(
            target=self._worker_loop,
            name="mqtt-uplink-worker",
            daemon=True,
        )
        self._worker_thread.start()
        atexit.register(self.stop)
        log_p(
            f"[mqtt_uplink] Iniciado (broker={self.cfg['host']}:{self.cfg['port']}, "
            f"tls={self.cfg['tls']}, canales={list(self._allowed_channels.values())})"
        )
        return True

    def stop(self, timeout: float = 1.5) -> None:
        """Detiene limpiamente el hilo demonio sin bloquear el apagado del servicio."""
        self._stop_event.set()
        th = self._worker_thread
        if th is not None and th.is_alive() and th is not threading.current_thread():
            try:
                th.join(timeout=timeout)
            except Exception:
                pass
        self._connected = False

    def _is_duplicate(self, from_num: int, packet_id: int) -> bool:
        if not packet_id:
            return False
        key = (int(from_num), int(packet_id))
        now_m = time.monotonic()
        with self._dedup_lock:
            if key in self._seen_keys:
                self._seen_keys.move_to_end(key)
                return True
            self._seen_keys[key] = now_m
            while len(self._seen_keys) > self._dedup_max:
                self._seen_keys.popitem(last=False)
            return False

    def _build_envelope_item(
        self,
        raw_pkt: Any,
        channel_idx: int,
        interface: Any = None,
        is_outbound: bool = False,
    ) -> Optional[Tuple[str, bytes]]:
        """Valida privacidad/filtros y construye `(topic, service_envelope_bytes)` en memoria."""
        from meshtastic.protobuf import mesh_pb2, mqtt_pb2

        if raw_pkt is None or not isinstance(raw_pkt, mesh_pb2.MeshPacket):
            return None

        # 1. Anti-bucle: nunca resubir paquetes que ya llegaron vía MQTT
        if getattr(raw_pkt, "via_mqtt", False):
            self._inc_stat("filtered")
            return None

        # 2. Privacidad estricta: nunca subir paquetes PKI (mensajes directos cifrados)
        if getattr(raw_pkt, "pki_encrypted", False):
            self._inc_stat("filtered")
            return None

        # 3. Privacidad estricta: nunca subir ADMIN_APP ni DM de texto privado
        portnum = _portnum_to_int(raw_pkt)
        to_num = int(getattr(raw_pkt, "to", 0) or 0)
        if portnum == PORTNUM_ADMIN_APP:
            self._inc_stat("filtered")
            return None
        if portnum == PORTNUM_TEXT_MESSAGE_APP and to_num not in (0, BROADCAST_NUM):
            self._inc_stat("filtered")
            return None

        # 4. Filtro estricto por lista blanca de canales permitidos
        ch_name = _resolve_channel_name(channel_idx, interface=interface)
        if not ch_name:
            self._inc_stat("filtered")
            return None
        canonical_ch = self._allowed_channels.get(ch_name.lower())
        if not canonical_ch:
            self._inc_stat("filtered")
            return None

        # 5. Resolver gateway_id del nodo local
        gw_id = _resolve_gateway_id(self.cfg.get("gateway_id", ""), interface=interface)
        if not gw_id:
            self._inc_stat("filtered")
            return None

        # 6. Clonar el MeshPacket para aislarlo del hilo de recepción
        pkt_copy = mesh_pb2.MeshPacket()
        pkt_copy.CopyFrom(raw_pkt)

        from_num = int(getattr(pkt_copy, "from", 0) or 0)
        if from_num == 0 and is_outbound:
            try:
                my_num = getattr(getattr(interface, "myInfo", None), "my_node_num", None)
                if my_num:
                    from_num = int(my_num)
                elif gw_id.startswith("!"):
                    from_num = int(gw_id[1:], 16)
                if from_num:
                    setattr(pkt_copy, "from", from_num)
            except Exception:
                pass

        if not getattr(pkt_copy, "rx_time", 0):
            pkt_copy.rx_time = int(time.time())

        pkt_id = int(getattr(pkt_copy, "id", 0) or 0)
        if self._is_duplicate(from_num, pkt_id):
            self._inc_stat("duplicates")
            return None

        envelope = mqtt_pb2.ServiceEnvelope(
            packet=pkt_copy,
            channel_id=canonical_ch,
            gateway_id=gw_id,
        )
        topic = f"{self.cfg['root']}/2/e/{canonical_ch}/{gw_id}"
        return topic, envelope.SerializeToString()

    def _enqueue_item(self, topic: str, payload: bytes) -> bool:
        """Inserta en la cola acotada sin bloquear jamás (si está llena, descarta el más antiguo)."""
        item = (time.monotonic(), topic, payload)
        try:
            self._queue.put_nowait(item)
            self._inc_stat("enqueued")
            return True
        except queue.Full:
            try:
                self._queue.get_nowait()
                self._inc_stat("dropped_full")
            except queue.Empty:
                pass
            try:
                self._queue.put_nowait(item)
                self._inc_stat("enqueued")
                return True
            except queue.Full:
                self._inc_stat("dropped_full")
                return False

    def enqueue_rx_packet(self, packet: Any, interface: Any = None) -> bool:
        """Hook no bloqueante para `meshtastic.receive`. Nunca propaga excepciones."""
        if not self.enabled or self._stop_event.is_set():
            return False
        try:
            if not isinstance(packet, dict):
                return False
            raw_pkt = packet.get("raw")
            if raw_pkt is None:
                return False
            ch_idx = packet.get("channel")
            if ch_idx is None:
                ch_idx = getattr(raw_pkt, "channel", 0) or 0
            built = self._build_envelope_item(
                raw_pkt=raw_pkt,
                channel_idx=int(ch_idx),
                interface=interface,
                is_outbound=False,
            )
            if not built:
                return False
            return self._enqueue_item(built[0], built[1])
        except Exception:
            self._inc_stat("errors")
            return False

    def enqueue_outbound_packet(self, raw_mesh_packet: Any, channel_idx: int = 0, interface: Any = None) -> bool:
        """Hook no bloqueante para paquetes públicos emitidos por el propio bot (`sendText`)."""
        if not self.enabled or self._stop_event.is_set():
            return False
        try:
            if raw_mesh_packet is None:
                return False
            built = self._build_envelope_item(
                raw_pkt=raw_mesh_packet,
                channel_idx=int(channel_idx),
                interface=interface,
                is_outbound=True,
            )
            if not built:
                return False
            return self._enqueue_item(built[0], built[1])
        except Exception:
            self._inc_stat("errors")
            return False

    # ------------------------------------------------------------------
    # Hilo demonio aislado: conexión, reconexión con backoff y publicación
    # ------------------------------------------------------------------

    def _log_error_throttled(self, msg: str) -> None:
        now_m = time.monotonic()
        interval = float(self.cfg.get("log_interval_sec", 300.0))
        if not self._offline_logged or (now_m - self._last_err_log_mono) >= interval:
            self._offline_logged = True
            self._last_err_log_mono = now_m
            log_p(f"[mqtt_uplink] {msg}", level="WARN")

    def _create_client(self, mqtt_mod: Any) -> Any:
        gw_hint = self.cfg.get("gateway_id") or "meshassistant"
        client_id = gw_hint
        if hasattr(mqtt_mod, "CallbackAPIVersion"):
            client = mqtt_mod.Client(
                mqtt_mod.CallbackAPIVersion.VERSION2,
                client_id=client_id,
                clean_session=True,
                protocol=mqtt_mod.MQTTv311,
            )
        else:
            client = mqtt_mod.Client(
                client_id=client_id,
                clean_session=True,
                protocol=mqtt_mod.MQTTv311,
            )

        if hasattr(client, "connect_timeout"):
            client.connect_timeout = float(self.cfg.get("connect_timeout", 5.0))

        username = self.cfg.get("username") or ""
        password = self.cfg.get("password") or ""
        if username:
            client.username_pw_set(username, password)

        if self.cfg.get("tls", True):
            ctx = ssl.create_default_context()
            if self.cfg.get("tls_insecure", False):
                ctx.check_hostname = False
                ctx.verify_mode = ssl.CERT_NONE
            client.tls_set_context(ctx)

        return client

    @staticmethod
    def _safe_close_client(client: Any) -> None:
        if client is None:
            return
        try:
            client.disconnect()
        except Exception:
            pass
        try:
            sock = client.socket() if callable(getattr(client, "socket", None)) else None
            if sock is not None:
                sock.close()
        except Exception:
            pass

    def _worker_loop(self) -> None:
        import paho.mqtt.client as mqtt

        backoff = float(self.cfg.get("backoff_min", 2.0))
        backoff_max = float(self.cfg.get("backoff_max", 60.0))
        max_item_age = float(self.cfg.get("max_item_age_sec", 300.0))
        connect_timeout = float(self.cfg.get("connect_timeout", 5.0))
        keepalive = int(self.cfg.get("keepalive", 30))

        client = None
        has_connected_once = False

        while not self._stop_event.is_set():
            # 1) Fase de conexión (re-resuelve DNS en cada intento, tolera cortes de Wi-Fi/Internet)
            if not self._connected or client is None:
                self._safe_close_client(client)
                client = None
                self._connected = False

                conn_state: Dict[str, Any] = {"done": False, "ok": False, "reason": None}

                def _on_connect(*args: Any, **kwargs: Any) -> None:
                    # Compatible con paho v2 (client, userdata, flags, reason_code, properties) y v1 (rc)
                    rc_val = args[3] if len(args) >= 4 else 0
                    is_ok = (rc_val == 0) or (getattr(rc_val, "is_failure", True) is False)
                    conn_state["done"] = True
                    conn_state["ok"] = is_ok
                    conn_state["reason"] = str(rc_val)
                    self._connected = is_ok

                def _on_disconnect(*args: Any, **kwargs: Any) -> None:
                    self._connected = False

                try:
                    client = self._create_client(mqtt)
                    client.on_connect = _on_connect
                    client.on_disconnect = _on_disconnect

                    client.connect(
                        self.cfg["host"],
                        int(self.cfg["port"]),
                        keepalive=keepalive,
                    )

                    # Esperar CONNACK sin bloquear el stop_event
                    deadline = time.monotonic() + connect_timeout
                    while not conn_state["done"] and not self._stop_event.is_set():
                        rc_loop = client.loop(timeout=0.2)
                        if rc_loop != mqtt.MQTT_ERR_SUCCESS:
                            raise ConnectionError(f"loop rc={rc_loop} durante handshake")
                        if time.monotonic() >= deadline:
                            raise TimeoutError("Timeout esperando CONNACK del broker")

                    if self._stop_event.is_set():
                        break

                    if not conn_state["ok"]:
                        raise ConnectionRefusedError(f"Broker rechazó conexión: {conn_state['reason']}")

                    # Conectado con éxito
                    self._connected = True
                    backoff = float(self.cfg.get("backoff_min", 2.0))
                    if has_connected_once:
                        self._inc_stat("reconnects")
                    if self._offline_logged or not has_connected_once:
                        log_p(
                            f"[mqtt_uplink] Conectado a {self.cfg['host']}:{self.cfg['port']} "
                            f"(TLS={self.cfg['tls']}, cola={self._queue.qsize()})"
                        )
                    has_connected_once = True
                    self._offline_logged = False
                    with self._stats_lock:
                        self._stats["last_error"] = None

                except Exception as e:
                    self._connected = False
                    self._inc_stat("errors")
                    with self._stats_lock:
                        self._stats["last_error"] = f"{e.__class__.__name__}: {e}"
                    self._safe_close_client(client)
                    client = None
                    self._log_error_throttled(
                        f"Sin conexión con broker ({e.__class__.__name__}: {e}); "
                        f"reintentando en ~{backoff:.0f}s (bot operativo sin bloqueo)"
                    )
                    jitter = random.uniform(0.0, min(2.0, backoff * 0.25))
                    self._stop_event.wait(backoff + jitter)
                    backoff = min(backoff_max, backoff * 2.0)
                    continue

            # 2) Fase conectada: drenar la cola no bloqueante y mantener keepalive
            try:
                # Drenar hasta 10 paquetes por iteración antes de loop() para envío inmediato
                for _ in range(10):
                    if self._stop_event.is_set() or not self._connected:
                        break
                    try:
                        enq_mono, topic, payload = self._queue.get_nowait()
                    except queue.Empty:
                        break

                    # Descartar paquetes obsoletos acumulados durante cortes prolongados
                    if (time.monotonic() - enq_mono) > max_item_age:
                        self._inc_stat("dropped_stale")
                        continue

                    info = client.publish(topic, payload, qos=0, retain=False)
                    if info.rc != mqtt.MQTT_ERR_SUCCESS:
                        self._connected = False
                        self._inc_stat("errors")
                        self._log_error_throttled(f"Fallo al publicar (rc={info.rc}); reconectando...")
                        break

                    self._inc_stat("published")
                    with self._stats_lock:
                        self._stats["last_publish_at"] = time.time()

                if not self._connected or self._stop_event.is_set():
                    continue

                rc_loop = client.loop(timeout=0.2)
                if rc_loop != mqtt.MQTT_ERR_SUCCESS or not self._connected:
                    self._connected = False
                    self._log_error_throttled(f"Desconectado del broker (rc={rc_loop}); reconectando...")
                    continue

            except Exception as e:
                self._connected = False
                self._inc_stat("errors")
                with self._stats_lock:
                    self._stats["last_error"] = f"{e.__class__.__name__}: {e}"
                self._safe_close_client(client)
                client = None
                self._log_error_throttled(f"Error en bucle MQTT ({e.__class__.__name__}: {e}); reconectando...")

        self._safe_close_client(client)
        self._connected = False


_GLOBAL_BRIDGE: Optional[MqttUplinkBridge] = None
_GLOBAL_LOCK = threading.Lock()


def get_mqtt_uplink_bridge() -> Optional[MqttUplinkBridge]:
    """Obtiene (o inicializa una sola vez) el puente global de MQTT uplink si está habilitado."""
    global _GLOBAL_BRIDGE
    if not is_mqtt_uplink_enabled():
        return None
    with _GLOBAL_LOCK:
        if _GLOBAL_BRIDGE is None:
            bridge = MqttUplinkBridge()
            bridge.start()
            _GLOBAL_BRIDGE = bridge
        return _GLOBAL_BRIDGE


def stop_mqtt_uplink_bridge() -> None:
    """Detiene y libera el puente global de MQTT uplink."""
    global _GLOBAL_BRIDGE
    with _GLOBAL_LOCK:
        if _GLOBAL_BRIDGE is not None:
            _GLOBAL_BRIDGE.stop()
            _GLOBAL_BRIDGE = None
