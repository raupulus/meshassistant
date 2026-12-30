# 20. Puente MQTT Solo-Uplink (`Models/MqttUplink.py`)

Módulo **opcional** que permite a la Raspberry Pi subir directamente a tu propio broker MQTT (en formato estándar `meshtastic.protobuf.mqtt_pb2.ServiceEnvelope`) los paquetes LoRa recibidos por UART (`/dev/serial0`) y las difusiones públicas emitidas por el bot, **sin depender del Wi-Fi interno del nodo LoRa** y **sin necesidad de activar `lora.config_ok_to_mqtt` hacia gateways de terceros**.

> **Estado:** ✅ Funcional · **Desactivado por defecto** (`MQTT_UPLINK_ENABLED = False`).

---

## 1. Diseño de resiliencia y aislamiento total

El puente está diseñado para que ningún fallo externo (caída de Internet, reinicio de Wi-Fi, fallo DNS, broker remoto caído o saturado) pueda bloquear ni degradar el bot:

1. **Cero bloqueos en el hilo de radio (`SerialInterface`):**
   - El callback `on_mqtt_uplink` valida filtros, serializa el `ServiceEnvelope` a bytes inmutables y hace un `queue.put_nowait()` en memoria (`< 0.2 ms`, sin red ni disco).
   - Toda excepción queda encapsulada dentro del módulo: nunca interfiere con comandos, telemetría, alertas, trazas ni SQLite.
2. **Memoria estrictamente acotada:**
   - La cola en RAM tiene un límite fijo (`MQTT_UPLINK_QUEUE_MAX = 256`). Si el broker permanece inaccesible, se descartan los elementos más antiguos sin consumir memoria extra.
   - Al reconectar tras un corte largo, cualquier paquete con antigüedad superior a `MQTT_UPLINK_MAX_ITEM_AGE_SEC` (defecto `300 s`) se descarta antes de publicar para evitar ráfagas obsoletas.
3. **Hilo demonio aislado con reconexión automática:**
   - Un único hilo `daemon=True` (`mqtt-uplink-worker`) gestiona DNS, TCP/TLS (`connect_timeout = 5 s`), keepalive (`30 s`) y publicación `QoS 0`.
   - Ante cualquier corte de red/Wi-Fi/servidor cierra el socket limpiamente, aplica *backoff* exponencial acotado con jitter (`2 s` → `60 s`) y limita los avisos en log a uno cada `5 min` para no llenar el disco.
   - Al restaurarse el enlace Wi-Fi o el broker remoto, re-resuelve DNS y reconecta automáticamente sin reiniciar el bot.
4. **Solo uplink (cero downlink):**
   - El cliente nunca se suscribe a ningún topic; no puede inyectar tráfico MQTT hacia la radio RF.

---

## 2. Filtros de privacidad y anti-bucle

Antes de encolar un paquete se aplican cinco reglas estrictas:
1. **Lista blanca de canales (`MQTT_UPLINK_CHANNELS`):** solo se suben paquetes cuyo canal pertenezca a la lista blanca (p. ej. `SFNarrow`, `Andalucia`, `Cadiz`, `sos`). Los canales privados o locales quedan excluidos.
2. **Anti-bucle:** todo paquete marcado con `via_mqtt = True` se descarta.
3. **Sin PKI:** todo paquete con `pki_encrypted = True` se descarta.
4. **Sin mensajes directos (DM) ni administración:** se descartan `ADMIN_APP` y cualquier `TEXT_MESSAGE_APP` cuyo destinatario no sea broadcast (`^all` / `0xFFFFFFFF`).
5. **Deduplicación:** caché LRU en memoria de 512 entradas por `(from_num, packet_id)`.

---

## 3. Formato de publicación

- **Topic:** `{MQTT_UPLINK_ROOT}/2/e/{Canal}/{gateway_id}` (ej. `msh/EU_868/2/e/SFNarrow/!a1b2c3d4`).
- **Payload:** binario Protobuf `mqtt_pb2.ServiceEnvelope(packet=MeshPacket, channel_id=Canal, gateway_id=gateway_id)`.
- **Transporte:** recomendado sobre TLS (`MQTT_UPLINK_TLS = True`, puerto `8883`) con usuario dedicado por gateway.

---

## 4. Configuración en `env.py`

```python
MQTT_UPLINK_ENABLED = True
MQTT_UPLINK_HOST = 'mqtt.tu-dominio.ejemplo'
MQTT_UPLINK_PORT = 8883
MQTT_UPLINK_TLS = True
MQTT_UPLINK_USERNAME = '!a1b2c3d4'
MQTT_UPLINK_PASSWORD = 'tu_password_de_gateway'
MQTT_UPLINK_ROOT = 'msh/EU_868'
MQTT_UPLINK_GATEWAY_ID = ''  # Vacío = autodetecta el ID del nodo local
MQTT_UPLINK_CHANNELS = ['SFNarrow', 'Andalucia', 'Cadiz', 'sos']
```
