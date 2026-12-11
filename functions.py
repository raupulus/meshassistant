from __future__ import annotations
import re
import time
from datetime import datetime, timezone
from typing import Optional, Any
from zoneinfo import ZoneInfo

MADRID_TZ = ZoneInfo("Europe/Madrid")


def now_utc() -> datetime:
    """Devuelve el datetime actual en UTC consciente de zona horaria."""
    return datetime.now(timezone.utc)


def now_utc_iso() -> str:
    """Devuelve la fecha/hora actual en formato ISO 8601 UTC estricto: 'YYYY-MM-DDTHH:MM:SSZ'."""
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def now_utc_epoch() -> int:
    """Devuelve el epoch actual en segundos UTC."""
    return int(datetime.now(timezone.utc).timestamp())


def now_madrid() -> datetime:
    """Devuelve el datetime actual en la zona horaria peninsular de España ('Europe/Madrid').
    Útil para lógica de negocio sujeta a horario local (AEMET, franjas diurnas/nocturnas).
    """
    return datetime.now(MADRID_TZ)


def parse_iso_to_utc(dt_str: Optional[str]) -> Optional[datetime]:
    """Parsea una cadena de fecha/hora garantizando retorno de datetime consciente en UTC."""
    if not dt_str:
        return None
    try:
        s = str(dt_str).strip()
        if s.endswith("Z"):
            dt = datetime.fromisoformat(s[:-1] + "+00:00")
        else:
            dt = datetime.fromisoformat(s)
            if dt.tzinfo is None:
                dt = dt.replace(tzinfo=timezone.utc)
            else:
                dt = dt.astimezone(timezone.utc)
        return dt
    except Exception:
        return None


def to_utc_iso(val: Any) -> Optional[str]:
    """Convierte cualquier valor de fecha (datetime, epoch numérico o cadena ISO) a 'YYYY-MM-DDTHH:MM:SSZ'."""
    if val is None or val == "":
        return None
    try:
        if isinstance(val, (int, float)):
            dt = datetime.fromtimestamp(float(val), tz=timezone.utc)
            return dt.strftime("%Y-%m-%dT%H:%M:%SZ")
        if isinstance(val, datetime):
            if val.tzinfo is None:
                val = val.replace(tzinfo=timezone.utc)
            else:
                val = val.astimezone(timezone.utc)
            return val.strftime("%Y-%m-%dT%H:%M:%SZ")
        parsed = parse_iso_to_utc(str(val))
        if parsed:
            return parsed.strftime("%Y-%m-%dT%H:%M:%SZ")
    except Exception:
        pass
    return None


# Marca temporal de arranque del proceso en UTC.
STARTED_AT = now_utc()

# Límite de bytes por mensaje en la malla Meshtastic.
MESH_MAX_BYTES = 200
# Máximo de mensajes que puede emitir la respuesta de un comando básico.
MESH_MAX_PARTS = 3


def format_uptime(since: datetime = None) -> str:
    """Devuelve el tiempo transcurrido desde `since` (por defecto STARTED_AT)
    en formato breve español: '3d 4h 12m' (omite las unidades a cero por la
    izquierda). Si es menos de un minuto, devuelve 'menos de 1m'.
    """
    ref = since or STARTED_AT
    if ref.tzinfo is None:
        ref = ref.replace(tzinfo=timezone.utc)
    delta = now_utc() - ref
    total = int(delta.total_seconds())
    if total < 0:
        total = 0

    days, rem = divmod(total, 86400)
    hours, rem = divmod(rem, 3600)
    minutes = rem // 60

    parts = []
    if days:
        parts.append(f"{days}d")
    if hours or days:
        parts.append(f"{hours}h")
    parts.append(f"{minutes}m")
    return ' '.join(parts) if (days or hours or minutes) else 'menos de 1m'


def split_messages(text, max_bytes: int = MESH_MAX_BYTES, max_parts: int = MESH_MAX_PARTS):
    """Trocea un texto en como mucho `max_parts` mensajes de `max_bytes` bytes UTF-8.

    Intenta cortar en un límite de palabra para no partir términos. Si el texto
    excede la capacidad total, el último mensaje termina en '…'.
    """
    text = (text or '').strip()
    if not text:
        return []

    messages = []
    remaining = text
    for i in range(max_parts):
        if not remaining:
            break
        last = (i == max_parts - 1)

        if len(remaining.encode('utf-8')) <= max_bytes:
            messages.append(remaining)
            remaining = ''
            break

        # Reservar 3 bytes para el indicador de truncado '…' en el último tramo
        cap_bytes = max_bytes - 3 if last else max_bytes
        
        cut_chars = 0
        current_bytes = 0
        for char in remaining:
            char_bytes = len(char.encode('utf-8'))
            if current_bytes + char_bytes > cap_bytes:
                break
            current_bytes += char_bytes
            cut_chars += 1
            
        cut = remaining[:cut_chars]
        
        # Cortar en el último espacio para no partir palabras
        sp = cut.rfind(' ')
        if sp > int(cut_chars * 0.6):
            cut = cut[:sp]
        cut = cut.rstrip()

        if last:
            messages.append((cut + '…').strip())
            remaining = ''
        else:
            messages.append(cut)
            remaining = remaining[len(cut):].lstrip()

    return messages


def reply_long(interface, metadata, text, *, max_parts: int = MESH_MAX_PARTS):
    """Responde troceando el texto en hasta `max_parts` mensajes de la malla.

    Reutiliza split_messages y respeta el límite de ~200 bytes de Meshtastic,
    esperando 1 s entre partes para no saturar la radio.
    """
    from time import sleep

    parts = split_messages(text, max_bytes=MESH_MAX_BYTES, max_parts=max_parts)
    if not parts:
        parts = [text]
    for idx, part in enumerate(parts):
        interface.reply_to_message(part, metadata)
        if idx < len(parts) - 1:
            sleep(2.5)


def log_p(message: str, *, level: str = "INFO"):
    """Log condicionado por env.DEBUG.

    Solo imprime si env.DEBUG es True. Añade marca temporal y nivel.
    """
    try:
        import env  # se carga configuración del proyecto
        debug = getattr(env, 'DEBUG', False)
    except Exception:
        debug = False

    if not debug:
        return

    try:
        from datetime import datetime
        ts = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    except Exception:
        ts = ''

    lvl = (level or 'INFO').upper()
    print(f"[{ts}] [{lvl}] {message}")

def search_command (msg):
    """
    Devuelve el comando y los argumentos si los tuviera.
    """
    # Verificar que el mensaje no esté vacío
    if not msg or len(msg) < 2:
        return None, []

    # Verificar que comience por / o !
    if not msg.startswith('/') and not msg.startswith('!'):
        return None, []

    # Partir en trozos al llegar a espacio
    parts = msg.split()

    # Quedarnos con el primero y quitar el caracter / o !
    comando = parts[0][1:].lower()

    from data import commands_dict

    # Buscar la primera palabra de la cadena en diccionario "command_dict"
    if comando not in commands_dict:
        import unicodedata
        norm_cmd = "".join(c for c in unicodedata.normalize('NFD', comando) if unicodedata.category(c) != 'Mn')
        if norm_cmd in commands_dict:
            comando = norm_cmd
        else:
            return None, []

    # Devolver comando y argumentos
    return comando, parts[1:]


def sanitize_text(text: str) -> str:
    """Normaliza y limpia texto para envío/almacenamiento.

    - Convierte a forma Unicode NFKC.
    - Desescapa entidades HTML.
    - Sustituye NBSP y separadores no estándar por espacios.
    - Elimina caracteres de control no imprimibles.
    - Colapsa espacios en blanco múltiples.
    - Recorta extremos.
    """
    if text is None:
        return ''
    try:
        import unicodedata
        import html

        # Desescape HTML & normalización unicode
        t = html.unescape(str(text))
        t = unicodedata.normalize('NFKC', t)

        # Sustituir espacios no estándar
        t = t.replace('\u00A0', ' ').replace('\u2007', ' ').replace('\u202F', ' ')

        # Eliminar caracteres de control excepto \n y \t (luego colapsamos)
        t = ''.join(ch for ch in t if (ch >= ' ' or ch in ('\n', '\t')))

        # Sustituir saltos por espacios y colapsar
        t = ' '.join(t.replace('\r', ' ').replace('\n', ' ').split())

        return t.strip()
    except Exception:
        try:
            return ' '.join(str(text).split()).strip()
        except Exception:
            return ''


def get_system_telemetry() -> dict:
    """Recopila telemetría de hardware de la Raspberry Pi y del bot (CPU temp, carga, RAM, disco, uptime)."""
    import os
    import shutil

    # 1. CPU Temp
    cpu_temp = None
    try:
        thermal_path = "/sys/class/thermal/thermal_zone0/temp"
        if os.path.exists(thermal_path):
            with open(thermal_path, "r") as f:
                cpu_temp = round(int(f.read().strip()) / 1000.0, 1)
    except Exception:
        cpu_temp = None

    # 2. Carga CPU
    load_1m, load_5m = 0.0, 0.0
    try:
        if hasattr(os, "getloadavg"):
            l1, l5, _ = os.getloadavg()
            load_1m, load_5m = round(l1, 2), round(l5, 2)
    except Exception:
        pass

    # 3. Memoria RAM
    ram_total_mb, ram_used_mb, ram_free_mb, ram_pct = 0, 0, 0, 0.0
    try:
        meminfo_path = "/proc/meminfo"
        if os.path.exists(meminfo_path):
            mem = {}
            with open(meminfo_path, "r") as f:
                for line in f:
                    parts = line.split(":")
                    if len(parts) == 2:
                        k = parts[0].strip()
                        v = parts[1].strip().split()[0]
                        mem[k] = int(v)
            total_kb = mem.get("MemTotal", 0)
            avail_kb = mem.get("MemAvailable", mem.get("MemFree", 0))
            used_kb = max(0, total_kb - avail_kb)
            ram_total_mb = int(total_kb / 1024)
            ram_used_mb = int(used_kb / 1024)
            ram_free_mb = int(avail_kb / 1024)
            if ram_total_mb > 0:
                ram_pct = round((ram_used_mb / ram_total_mb) * 100, 1)
    except Exception:
        pass

    # 4. Espacio en disco
    disk_total_gb, disk_free_gb, disk_pct = 0.0, 0.0, 0.0
    try:
        usage = shutil.disk_usage("/")
        disk_total_gb = round(usage.total / (1024 ** 3), 1)
        disk_used_gb = round(usage.used / (1024 ** 3), 1)
        disk_free_gb = round(usage.free / (1024 ** 3), 1)
        if disk_total_gb > 0:
            disk_pct = round((disk_used_gb / disk_total_gb) * 100, 1)
    except Exception:
        pass

    # 5. Uptime del bot y del sistema
    bot_uptime_sec = int(time.time() - STARTED_AT.timestamp())
    bot_uptime = format_uptime(STARTED_AT)
    sys_uptime_sec = bot_uptime_sec
    sys_uptime_str = None
    try:
        uptime_path = "/proc/uptime"
        if os.path.exists(uptime_path):
            with open(uptime_path, "r") as f:
                sec = float(f.read().split()[0])
                sys_uptime_sec = int(sec)
                days, rem = divmod(int(sec), 86400)
                hours, rem = divmod(rem, 3600)
                mins = rem // 60
                u_parts = []
                if days:
                    u_parts.append(f"{days}d")
                if hours or days:
                    u_parts.append(f"{hours}h")
                u_parts.append(f"{mins}m")
                sys_uptime_str = " ".join(u_parts)
    except Exception:
        pass

    return {
        "cpu_temp": cpu_temp,
        "temp_c": cpu_temp,
        "load_1m": load_1m,
        "load_5m": load_5m,
        "cpu_usage_pct": round(load_1m * 25.0, 1) if load_1m is not None else None,
        "ram_total_mb": ram_total_mb,
        "ram_used_mb": ram_used_mb,
        "ram_free_mb": ram_free_mb,
        "ram_pct": ram_pct,
        "ram_percent": ram_pct,
        "memory_usage_pct": ram_pct,
        "disk_total_gb": disk_total_gb,
        "disk_free_gb": disk_free_gb,
        "disk_pct": disk_pct,
        "bot_uptime": bot_uptime,
        "bot_uptime_human": bot_uptime,
        "bot_uptime_seconds": bot_uptime_sec,
        "sys_uptime": sys_uptime_str or bot_uptime,
        "system_uptime_human": sys_uptime_str or bot_uptime,
        "system_uptime_seconds": sys_uptime_sec,
        "uptime_human": sys_uptime_str or bot_uptime,
    }


# ----------------------------------------------------------------------
# Gestión de Nodos Descartados (env.DISCARDED_NODES)
# ----------------------------------------------------------------------

_DYNAMIC_DISCARDED_IDS: set = set()


def get_discarded_nodes_config() -> list:
    """Devuelve la lista configurada de nombres cortos, nombres largos o IDs a descartar."""
    try:
        import env
        val = getattr(env, 'DISCARDED_NODES', None)
        if val is None:
            val = getattr(env, 'DISCARD_NODES', None) or getattr(env, 'IGNORED_NODES', None) or []
        if isinstance(val, str):
            return [x.strip() for x in val.split(',') if x.strip()]
        if isinstance(val, (list, set, tuple)):
            return [str(x).strip() for x in val if str(x).strip()]
        return []
    except Exception:
        return []


def register_discarded_node_id(node_id: str) -> None:
    """Memoriza un node_id canónico en la caché en memoria de nodos descartados."""
    if not node_id:
        return
    nid = str(node_id).strip()
    if nid and nid not in ("", "None", "null", "Desconocido", "none"):
        _DYNAMIC_DISCARDED_IDS.add(nid)
        _DYNAMIC_DISCARDED_IDS.add(nid.lower())
        _DYNAMIC_DISCARDED_IDS.add(nid.upper())


def reset_discarded_nodes_cache() -> None:
    """Limpia la caché en memoria de IDs descartados (útil para pruebas unitarias)."""
    global _DYNAMIC_DISCARDED_IDS
    _DYNAMIC_DISCARDED_IDS.clear()


def is_node_discarded(
    node_id: str = None,
    short_name: str = None,
    name: str = None,
    interface: any = None
) -> bool:
    """Comprueba si un nodo debe ser descartado completamente.

    Comprueba contra la lista env.DISCARDED_NODES evaluando:
    - short_name (nombre corto exacto sin distinción de mayúsculas/minúsculas, ej. 'Ben4')
    - name (nombre largo exacto o coincidencia de subcadena, ej. 'Benthur4')
    - node_id (id hex o numérico)

    Si se detecta coincidencia por nombre o radio, se añade el node_id a
    _DYNAMIC_DISCARDED_IDS para que futuras consultas por ID sean O(1).
    """
    discarded_list = get_discarded_nodes_config()
    if not discarded_list:
        return False

    discarded_upper = {str(x).strip().upper() for x in discarded_list if str(x).strip()}

    # 1. Comprobar short_name explícito
    if short_name:
        s = str(short_name).strip().upper()
        if s and s in discarded_upper:
            if node_id:
                register_discarded_node_id(node_id)
            return True

    # 2. Comprobar name explícito
    if name:
        n = str(name).strip().upper()
        if n and (n in discarded_upper or any(bool(re.search(r'\b' + re.escape(d) + r'\b', n)) for d in discarded_upper)):
            if node_id:
                register_discarded_node_id(node_id)
            return True

    # 3. Comprobar node_id
    if node_id:
        nid = str(node_id).strip()
        if nid and nid not in ("", "None", "null", "Desconocido", "none"):
            # Comprobación instantánea en memoria O(1)
            if nid in _DYNAMIC_DISCARDED_IDS or nid.upper() in _DYNAMIC_DISCARDED_IDS:
                return True

            if nid.upper() in discarded_upper:
                register_discarded_node_id(nid)
                return True

            # 4. Intentar resolver short_name desde la interfaz de Meshtastic si se suministra
            if interface:
                try:
                    nodes = getattr(interface, 'nodes', {}) or {}
                    ninfo = nodes.get(nid)
                    if not ninfo and nid.startswith('!'):
                        try:
                            num = int(nid[1:], 16)
                            ninfo = nodes.get(num)
                        except Exception:
                            pass
                    if isinstance(ninfo, dict):
                        user = ninfo.get('user') or {}
                        u_short = str(user.get('shortName') or '').strip().upper()
                        u_long = str(user.get('longName') or '').strip().upper()
                        if u_short in discarded_upper or (u_long and (u_long in discarded_upper or any(bool(re.search(r'\b' + re.escape(d) + r'\b', u_long)) for d in discarded_upper))):
                            register_discarded_node_id(nid)
                            return True
                except Exception:
                    pass

    return False


def get_local_node_config() -> tuple[set[str], set[str]]:
    """Devuelve (local_ids, local_short_names) normalizados en minúsculas desde env.py.

    Lee env.LOCAL_NODE_ID (string, cadena separada por comas o lista/tupla/set)
    y env.LOCAL_NODE_SHORT_NAME (opcional). Si no están configurados, devuelve
    conjuntos vacíos y el bot se apoya en la autodetección por UART.
    """
    local_ids: set[str] = set()
    local_shorts: set[str] = set()
    try:
        import env
        raw_ids = getattr(env, 'LOCAL_NODE_ID', None)
        if isinstance(raw_ids, str):
            items = [x.strip() for x in raw_ids.split(',') if x.strip()]
        elif isinstance(raw_ids, (list, tuple, set)):
            items = [str(x).strip() for x in raw_ids if str(x).strip()]
        else:
            items = []
        for item in items:
            low = item.lower()
            local_ids.add(low)
            bare = low.lstrip('!')
            if bare:
                local_ids.add(bare)
                local_ids.add(f'!{bare}')

        raw_short = getattr(env, 'LOCAL_NODE_SHORT_NAME', None)
        if isinstance(raw_short, str):
            s_items = [x.strip() for x in raw_short.split(',') if x.strip()]
        elif isinstance(raw_short, (list, tuple, set)):
            s_items = [str(x).strip() for x in raw_short if str(x).strip()]
        else:
            s_items = []
        for s in s_items:
            local_shorts.add(s.lower())
    except Exception:
        pass
    return local_ids, local_shorts


def get_base_node_identifiers() -> list[str]:
    """Devuelve los identificadores del nodo base/pasarela configurados en env.py."""
    ids: list[str] = []
    try:
        import env
        for attr in ('BASE_NODE_ID', 'BASE_NODE_SHORT_NAME', 'MESH_GATEWAY_SHORT_NAME'):
            val = getattr(env, attr, None)
            if val:
                s = str(val).strip()
                if s and s not in ids:
                    ids.append(s)
    except Exception:
        pass
    return ids


def compute_next_scheduled_run(
    start_at: Optional[str],
    period_type: str,
    period_value: int,
    now_dt: Optional[datetime] = None,
) -> Optional[str]:
    """Calcula el próximo next_run_at (ISO UTC) anclado a start_at para evitar deriva horaria.

    - 'once': devuelve None (un solo envío).
    - 'days': conserva la hora local (Europe/Madrid) de start_at incluso tras cambios DST
      verano/invierno, avanzando en múltiplos exactos de period_value días hasta superar now_dt.
    - 'hours': avanza en múltiplos exactos de period_value horas desde start_at hasta superar now_dt.
    """
    from datetime import timedelta

    p_type = (period_type or '').strip().lower()
    if p_type == 'once':
        return None

    ref_now = now_dt or now_utc()
    if ref_now.tzinfo is None:
        ref_now = ref_now.replace(tzinfo=timezone.utc)
    else:
        ref_now = ref_now.astimezone(timezone.utc)

    p_val = max(1, int(period_value or 1))
    anchor_utc = parse_iso_to_utc(str(start_at)) if start_at else None
    if anchor_utc is None:
        anchor_utc = ref_now

    if p_type == 'days':
        anchor_local = anchor_utc.astimezone(MADRID_TZ)
        now_local = ref_now.astimezone(MADRID_TZ)
        if anchor_local > now_local:
            return anchor_local.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

        days_diff = (now_local.date() - anchor_local.date()).days
        steps = max(0, days_diff // p_val)
        cand_date = anchor_local.date() + timedelta(days=steps * p_val)
        cand_local = datetime(
            cand_date.year, cand_date.month, cand_date.day,
            anchor_local.hour, anchor_local.minute, anchor_local.second,
            tzinfo=MADRID_TZ,
        )
        while cand_local <= now_local:
            cand_date = cand_date + timedelta(days=p_val)
            cand_local = datetime(
                cand_date.year, cand_date.month, cand_date.day,
                anchor_local.hour, anchor_local.minute, anchor_local.second,
                tzinfo=MADRID_TZ,
            )
        return cand_local.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    if p_type == 'hours':
        if anchor_utc > ref_now:
            return anchor_utc.strftime("%Y-%m-%dT%H:%M:%SZ")
        step_secs = p_val * 3600
        elapsed_secs = int((ref_now - anchor_utc).total_seconds())
        steps = (elapsed_secs // step_secs) + 1
        cand_utc = anchor_utc + timedelta(seconds=steps * step_secs)
        return cand_utc.strftime("%Y-%m-%dT%H:%M:%SZ")

    return None


def is_scheduled_run_expired(
    next_run_at: Optional[str],
    period_type: str,
    now_dt: Optional[datetime] = None,
    max_delay_minutes: int = 30,
) -> bool:
    """Devuelve True si un disparo recurrente venció hace más de max_delay_minutes.

    Evita que tras un apagón o desconexión prolongada se publiquen mensajes recurrentes
    (ej. un Boletín Matinal) fuera de su franja horaria.
    """
    p_type = (period_type or '').strip().lower()
    if p_type not in ('hours', 'days'):
        return False
    if not next_run_at or max_delay_minutes <= 0:
        return False
    scheduled_dt = parse_iso_to_utc(str(next_run_at))
    if scheduled_dt is None:
        return False
    ref_now = now_dt or now_utc()
    if ref_now.tzinfo is None:
        ref_now = ref_now.replace(tzinfo=timezone.utc)
    else:
        ref_now = ref_now.astimezone(timezone.utc)
    return (ref_now - scheduled_dt).total_seconds() > (max_delay_minutes * 60)

