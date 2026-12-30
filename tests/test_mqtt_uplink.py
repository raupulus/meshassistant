from __future__ import annotations

import time
import unittest
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

from meshtastic.protobuf import mesh_pb2, mqtt_pb2, portnums_pb2

from Models.MqttUplink import BROADCAST_NUM, MqttUplinkBridge


def _make_fake_interface(my_num: int = 0x505DC2D7):
    ch_specs = [
        (0, 1, "SFNarrow"),
        (1, 2, "Andalucia"),
        (2, 2, "Cadiz"),
        (3, 2, "Chipiona"),
        (4, 2, "bots"),
        (5, 2, "sos"),
        (6, 2, "raupulus"),
        (7, 2, "Frikidevs"),
    ]
    channels = [
        SimpleNamespace(index=idx, role=role, settings=SimpleNamespace(name=name))
        for idx, role, name in ch_specs
    ]
    return SimpleNamespace(
        myInfo=SimpleNamespace(my_node_num=my_num),
        localNode=SimpleNamespace(channels=channels),
    )


def _make_mesh_packet(
    *,
    pkt_id: int = 1001,
    from_num: int = 0x12345678,
    to_num: int = BROADCAST_NUM,
    channel: int = 0,
    portnum: int = portnums_pb2.TEXT_MESSAGE_APP,
    payload: bytes = b"hola malla",
    via_mqtt: bool = False,
    pki_encrypted: bool = False,
):
    pkt = mesh_pb2.MeshPacket()
    setattr(pkt, "from", from_num)
    pkt.to = to_num
    pkt.id = pkt_id
    pkt.channel = channel
    pkt.via_mqtt = via_mqtt
    pkt.pki_encrypted = pki_encrypted
    pkt.rx_time = int(time.time())
    pkt.decoded.portnum = portnum
    pkt.decoded.payload = payload
    return pkt


def _base_cfg(**overrides):
    cfg = {
        "enabled": True,
        "host": "mqtt.example.test",
        "port": 8883,
        "tls": True,
        "tls_insecure": False,
        "username": "!505dc2d7",
        "password": "dummy-test-password",
        "root": "msh/EU_868",
        "gateway_id": "",
        "channels": ["SFNarrow", "Andalucia", "Cadiz", "sos"],
        "queue_max": 32,
        "max_item_age_sec": 300,
        "connect_timeout": 2.0,
        "keepalive": 30,
        "backoff_min": 0.1,
        "backoff_max": 0.5,
        "log_interval_sec": 60.0,
    }
    cfg.update(overrides)
    return cfg


class TestMqttUplinkBridge(unittest.TestCase):
    def test_channel_allowlist_and_privacy_filters(self):
        bridge = MqttUplinkBridge(config=_base_cfg())
        iface = _make_fake_interface()

        # 1. Broadcast en canal autorizado (Cadiz, ch 2) -> permitido y ServiceEnvelope válido
        pkt_ok = _make_mesh_packet(pkt_id=101, channel=2, payload=b"Boletin Matinal")
        self.assertTrue(bridge.enqueue_rx_packet({"raw": pkt_ok, "channel": 2}, interface=iface))
        _, topic, raw_env = bridge._queue.get_nowait()
        self.assertEqual(topic, "msh/EU_868/2/e/Cadiz/!505dc2d7")

        env_pb = mqtt_pb2.ServiceEnvelope()
        env_pb.ParseFromString(raw_env)
        self.assertEqual(env_pb.channel_id, "Cadiz")
        self.assertEqual(env_pb.gateway_id, "!505dc2d7")
        self.assertEqual(env_pb.packet.decoded.payload, b"Boletin Matinal")

        # 2. Duplicado exacto (mismo from + packet_id) -> descartado
        self.assertFalse(bridge.enqueue_rx_packet({"raw": pkt_ok, "channel": 2}, interface=iface))

        # 3. Canales privados/no autorizados (raupulus=6, Frikidevs=7, Chipiona=3, bots=4) -> descartados
        for ch_priv in (3, 4, 6, 7):
            p = _make_mesh_packet(pkt_id=200 + ch_priv, channel=ch_priv)
            self.assertFalse(bridge.enqueue_rx_packet({"raw": p, "channel": ch_priv}, interface=iface))

        # 4. Anti-bucle via_mqtt=True -> descartado
        p_loop = _make_mesh_packet(pkt_id=301, channel=0, via_mqtt=True)
        self.assertFalse(bridge.enqueue_rx_packet({"raw": p_loop, "channel": 0}, interface=iface))

        # 5. Privacidad: PKI, DM de texto 1-a-1 y ADMIN_APP -> descartados
        p_pki = _make_mesh_packet(pkt_id=302, channel=0, pki_encrypted=True)
        self.assertFalse(bridge.enqueue_rx_packet({"raw": p_pki, "channel": 0}, interface=iface))

        p_dm = _make_mesh_packet(pkt_id=303, channel=0, to_num=0x505DC2D7, portnum=portnums_pb2.TEXT_MESSAGE_APP)
        self.assertFalse(bridge.enqueue_rx_packet({"raw": p_dm, "channel": 0}, interface=iface))

        p_adm = _make_mesh_packet(pkt_id=304, channel=0, portnum=portnums_pb2.ADMIN_APP)
        self.assertFalse(bridge.enqueue_rx_packet({"raw": p_adm, "channel": 0}, interface=iface))

        # 6. Traceroute dirigido a un nodo en SFNarrow -> permitido (no es DM de texto)
        p_tr = _make_mesh_packet(pkt_id=305, channel=0, to_num=0x505DC2D7, portnum=portnums_pb2.TRACEROUTE_APP)
        self.assertTrue(bridge.enqueue_rx_packet({"raw": p_tr, "channel": 0}, interface=iface))

    def test_outbound_broadcast_fills_from_num_and_never_blocks(self):
        bridge = MqttUplinkBridge(config=_base_cfg())
        iface = _make_fake_interface(my_num=0x505DC2D7)

        pkt = _make_mesh_packet(pkt_id=401, from_num=0, channel=2, payload=b"Alerta compacta")
        self.assertTrue(bridge.enqueue_outbound_packet(pkt, channel_idx=2, interface=iface))
        _, topic, raw_env = bridge._queue.get_nowait()
        self.assertEqual(topic, "msh/EU_868/2/e/Cadiz/!505dc2d7")

        env_pb = mqtt_pb2.ServiceEnvelope()
        env_pb.ParseFromString(raw_env)
        self.assertEqual(getattr(env_pb.packet, "from"), 0x505DC2D7)

    def test_bounded_queue_drops_oldest_without_blocking_when_offline(self):
        bridge = MqttUplinkBridge(config=_base_cfg(queue_max=16))
        iface = _make_fake_interface()

        t0 = time.monotonic()
        for i in range(50):
            p = _make_mesh_packet(pkt_id=500 + i, channel=0, payload=f"msg-{i}".encode())
            self.assertTrue(bridge.enqueue_rx_packet({"raw": p, "channel": 0}, interface=iface))
        elapsed = time.monotonic() - t0

        self.assertLess(elapsed, 1.0)
        stats = bridge.get_stats()
        self.assertEqual(stats["queue_size"], 16)
        self.assertEqual(stats["dropped_full"], 34)

    def test_worker_survives_network_outage_and_recovers_cleanly(self):
        """Simula caída de red/broker, reconexión automática, descarte de obsoletos y publicación."""
        published = []
        attempts = {"n": 0}

        class FakeClient:
            def __init__(self):
                self.on_connect = None
                self.on_disconnect = None
                self.connect_timeout = 5.0
                self._alive = False
                self._loop_calls = 0

            def username_pw_set(self, u, p):
                pass

            def tls_set_context(self, ctx):
                pass

            def connect(self, host, port, keepalive=30):
                attempts["n"] += 1
                if attempts["n"] == 1:
                    raise OSError("Network is unreachable")
                self._alive = True
                return 0

            def loop(self, timeout=0.2):
                self._loop_calls += 1
                if self._loop_calls == 1 and self.on_connect:
                    self.on_connect(self, None, None, 0, None)
                time.sleep(0.02)
                return 0 if self._alive else 7

            def publish(self, topic, payload, qos=0, retain=False):
                published.append((topic, payload, qos, retain))
                return SimpleNamespace(rc=0)

            def disconnect(self):
                self._alive = False

            def socket(self):
                return None

        bridge = MqttUplinkBridge(
            config=_base_cfg(backoff_min=0.05, backoff_max=0.1, max_item_age_sec=60)
        )
        iface = _make_fake_interface()

        # Encolar un paquete obsoleto manualmente y uno fresco
        bridge._queue.put_nowait((time.monotonic() - 120.0, "msh/EU_868/2/e/SFNarrow/!505dc2d7", b"stale"))
        p_fresh = _make_mesh_packet(pkt_id=901, channel=0, payload=b"paquete-vivo")
        bridge.enqueue_rx_packet({"raw": p_fresh, "channel": 0}, interface=iface)

        with patch.object(bridge, "_create_client", side_effect=lambda m: FakeClient()):
            self.assertTrue(bridge.start())
            deadline = time.monotonic() + 3.0
            while len(published) < 1 and time.monotonic() < deadline:
                time.sleep(0.05)
            bridge.stop(timeout=1.5)

        self.assertGreaterEqual(attempts["n"], 2)
        self.assertEqual(len(published), 1)
        self.assertEqual(published[0][0], "msh/EU_868/2/e/SFNarrow/!505dc2d7")
        stats = bridge.get_stats()
        self.assertEqual(stats["published"], 1)
        self.assertEqual(stats["dropped_stale"], 1)
        self.assertFalse(bridge._worker_thread.is_alive())


if __name__ == "__main__":
    unittest.main()
