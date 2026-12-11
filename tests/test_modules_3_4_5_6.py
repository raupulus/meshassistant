import unittest
import os
import sys
import shutil
import time
from datetime import datetime, timedelta

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from create_db import ensure_database
from Models.Database import Database
from functions import get_system_telemetry, split_messages, MESH_MAX_BYTES, now_utc
from Models.Bulletin import BulletinGenerator
from Models.AntiAbuse import AntiAbuseManager
from Commands.estado import estado_callback
from Commands.stats import stats_callback


class MockInterface:
    def __init__(self):
        self.replies = []
        self.sent = []
        self.interface = None

    def reply_to_message(self, text, metadata=None):
        self.replies.append((text, metadata))

    def send(self, text, dest="^all", channel=0):
        self.sent.append((text, dest, channel))


class TestModules(unittest.TestCase):
    def setUp(self):
        ensure_database()
        self.db = Database()

    def test_system_telemetry(self):
        telem = get_system_telemetry()
        self.assertIn("cpu_temp", telem)
        self.assertIn("load_1m", telem)
        self.assertIn("ram_percent", telem)
        self.assertIn("disk_free_gb", telem)
        self.assertIn("system_uptime_seconds", telem)
        print("Telemetry extracted:", telem)

    def test_scheduled_messages_crud(self):
        # Create
        msg_id = self.db.create_scheduled_message(
            message="Test broadcast every 2h",
            channels=[0, 6],
            period_type="hours",
            period_value=2,
            start_at=(now_utc() - timedelta(minutes=1)).strftime("%Y-%m-%dT%H:%M:%SZ"),
            enabled=1,
        )
        self.assertIsNotNone(msg_id)

        # Get
        m = self.db.get_scheduled_message(msg_id)
        self.assertIsNotNone(m)
        self.assertEqual(m["message"], "Test broadcast every 2h")
        self.assertEqual(m["enabled"], 1)

        # Pending check
        pending = self.db.get_pending_scheduled_messages()
        pending_ids = [p["id"] for p in pending]
        self.assertIn(msg_id, pending_ids)

        # Mark sent
        next_run = (now_utc() + timedelta(hours=2)).strftime("%Y-%m-%dT%H:%M:%SZ")
        self.db.mark_scheduled_message_sent(msg_id, next_run_at=next_run)
        m_after = self.db.get_scheduled_message(msg_id)
        self.assertIsNotNone(m_after["last_sent_at"])
        self.assertEqual(m_after["next_run_at"], next_run)

        # Delete
        self.db.delete_scheduled_message(msg_id)
        self.assertIsNone(self.db.get_scheduled_message(msg_id))

    def test_blocked_nodes_and_antiabuse(self):
        mgr = AntiAbuseManager()
        test_node = "!test_node_99"

        # Initially allowed
        allowed, reason = mgr.is_allowed(test_node, command="ping", node_name="Tester")
        self.assertTrue(allowed)

        # Manual block
        self.db.block_node(test_node, node_name="Tester", block_type="manual", reason="Spam")
        self.assertTrue(self.db.is_node_blocked(test_node)[0])

        allowed, reason = mgr.is_allowed(test_node, command="ping", node_name="Tester")
        self.assertFalse(allowed)
        self.assertEqual(reason, "Spam")

        # Unblock
        self.db.unblock_node(test_node)
        self.assertFalse(self.db.is_node_blocked(test_node)[0])

        # Test rate limiter burst (> 10 cmds in window)
        flood_node = "!flood_node_1"
        for i in range(10):
            ok, _ = mgr.is_allowed(flood_node, command="ping")
            self.assertTrue(ok)

        # 11th command triggers rate limit ban
        ok11, r11 = mgr.is_allowed(flood_node, command="ping")
        self.assertFalse(ok11)
        self.assertTrue(self.db.is_node_blocked(flood_node)[0])
        
        # Clean up
        self.db.unblock_node(flood_node)

    def test_scheduled_dynamic_command_execution(self):
        from data import commands_dict
        from functions import search_command

        cmd, args = search_command("/estado")
        self.assertEqual(cmd, "estado")
        self.assertIn(cmd, commands_dict)

        # Mock capturing interface
        class MockScheduledCapture:
            def __init__(self):
                self.captured = []

            def reply_to_message(self, text, metadata=None, reply_id=None):
                if text:
                    self.captured.append(text)

            def send(self, text, dest="^all", channel=0):
                if text:
                    self.captured.append(text)

        cap = MockScheduledCapture()
        metadata = {
            "node_from": {"id": "!SCHEDULED", "name": "Programador"},
            "node_to": "^all",
            "channel": 4,
            "is_direct": True,
            "is_scheduled": True,
        }

        commands_dict[cmd]["callback"](cap, args, "/estado", metadata)
        self.assertGreaterEqual(len(cap.captured), 1)
        self.assertIn("Bot", cap.captured[0])
        print("Captured scheduled command output:", cap.captured)

    def test_bulletin_generator(self):
        with self.db._connect() as conn:
            conn.execute("DELETE FROM aemet")
            conn.execute("DELETE FROM aemet_weather")

        # 1. Caso sin alertas: exactamente 1 parte, sin '📍 Cádiz', sin 'Mareas:' y con '0 Alertas'
        parts = BulletinGenerator.build_bulletin(slot_name="Matinal")
        self.assertIsInstance(parts, list)
        self.assertEqual(len(parts), 1)
        self.assertLessEqual(len(parts[0].encode("utf-8")), MESH_MAX_BYTES)
        self.assertNotIn("📍 Cádiz", parts[0])
        self.assertNotIn("Mareas:", parts[0])
        self.assertIn("0 Alertas", parts[0])
        print("Bulletin part (sin alertas):", parts[0])

        # 2. Con predicción de tiempo real/larga: verificar que expande el texto aprovechando el espacio
        self.db.aemet_weather_insert(
            scope="province",
            province="Cadiz",
            province_code="11",
            day="hoy",
            content="CÁDIZ Cielos poco nubosos o despejados, con intervalos de nubes bajas matinales en el área del Estrecho. Temperaturas en descenso.",
            data_raw="",
        )
        parts_weather = BulletinGenerator.build_bulletin(slot_name="Matinal")
        self.assertEqual(len(parts_weather), 1)
        self.assertLessEqual(len(parts_weather[0].encode("utf-8")), MESH_MAX_BYTES)
        self.assertIn("con intervalos de", parts_weather[0])
        print("Bulletin part (con tiempo ampliado):", parts_weather[0])

        # 3. Con alerta activa en BD: verificar que genera 2 partes (resumen + aviso completo)
        self.db.aemet_insert_alert(
            province="Cadiz",
            data_raw="{}",
            message="Aviso de vientos de nivel amarillo Estrecho. Rachas máximas: 80 km/h. Viento de levante.",
        )
        parts_alert = BulletinGenerator.build_bulletin(slot_name="Matinal")
        self.assertEqual(len(parts_alert), 2)
        self.assertLessEqual(len(parts_alert[0].encode("utf-8")), MESH_MAX_BYTES)
        self.assertLessEqual(len(parts_alert[1].encode("utf-8")), MESH_MAX_BYTES)
        self.assertIn("⚠️ 1 Alerta (ver sig.)", parts_alert[0])
        self.assertIn("⚠️ [Avisos AEMET]", parts_alert[1])
        self.assertIn("Aviso de vientos", parts_alert[1])
        print("Bulletin part 1 (con aviso):", parts_alert[0])
        print("Bulletin part 2 (detalle aviso):", parts_alert[1])

    def test_boletin_callback(self):
        from Commands.boletin import boletin_callback
        mock_if = MockInterface()
        boletin_callback(mock_if, ["vespertino"], "/boletin vespertino", {"channel": 6, "is_direct": False})
        self.assertGreaterEqual(len(mock_if.replies), 1)
        first_reply = mock_if.replies[0][0]
        self.assertIn("Boletín Vespertino", first_reply)

    def test_scheduled_message_update(self):
        msg_id = self.db.create_scheduled_message(
            message="/boletin vespertino",
            channels=[6],
            period_type="days",
            period_value=1,
            start_at="2026-08-28T20:30:00",
            enabled=1,
        )
        self.assertIsNotNone(msg_id)

        # Actualizar campos directamente
        ok = self.db.update_scheduled_message(msg_id, {
            "period_type": "hours",
            "period_value": 12,
            "channels": [6],
            "start_at": "2026-08-29T08:00:00Z"
        })
        self.assertTrue(ok)

        m = self.db.get_scheduled_message(msg_id)
        self.assertEqual(m["period_type"], "hours")
        self.assertEqual(m["period_value"], 12)
        self.assertEqual(m["start_at"], "2026-08-29T08:00:00Z")
        self.assertEqual(m["next_run_at"], "2026-08-29T08:00:00Z")

        self.db.delete_scheduled_message(msg_id)

    def test_scheduled_anchor_and_expired_window(self):
        from datetime import timezone
        from functions import compute_next_scheduled_run, is_scheduled_run_expired

        # 1. Diario anclado a 07:01 Europe/Madrid (start_at en verano CEST = 05:01Z)
        #    En invierno CET debe mantenerse a las 07:01 CET (= 06:01Z) sin derivar a las 17:24.
        now_winter_afternoon = datetime(2026, 12, 11, 18, 35, 0, tzinfo=timezone.utc)
        next_daily = compute_next_scheduled_run(
            "2026-09-02T05:01:00Z", "days", 1, now_dt=now_winter_afternoon
        )
        self.assertEqual(next_daily, "2026-12-12T06:01:00Z")

        # Tras dispararse en ventana (07:01:12 CET = 06:01:12Z), el siguiente es al día siguiente a las 06:01:00Z exactas
        now_winter_morning = datetime(2026, 12, 12, 6, 1, 12, tzinfo=timezone.utc)
        next_daily_after = compute_next_scheduled_run(
            "2026-09-02T05:01:00Z", "days", 1, now_dt=now_winter_morning
        )
        self.assertEqual(next_daily_after, "2026-12-13T06:01:00Z")

        # 2. Horario anclado (cada 3h desde 10:12:00Z -> siempre en :12:00Z)
        next_hourly = compute_next_scheduled_run(
            "2026-08-28T10:12:00Z", "hours", 3, now_dt=now_winter_afternoon
        )
        self.assertEqual(next_hourly, "2026-12-11T19:12:00Z")

        # 3. 'once' devuelve None
        self.assertIsNone(compute_next_scheduled_run("2026-12-11T06:01:00Z", "once", 1, now_dt=now_winter_afternoon))

        # 4. Ventana expirada (>30 min vencido -> True en recurrentes, False dentro de ventana o en 'once')
        self.assertTrue(is_scheduled_run_expired("2026-12-11T06:01:00Z", "days", now_dt=now_winter_afternoon, max_delay_minutes=30))
        self.assertFalse(is_scheduled_run_expired("2026-12-11T18:20:00Z", "days", now_dt=now_winter_afternoon, max_delay_minutes=30))
        self.assertFalse(is_scheduled_run_expired("2026-12-11T06:01:00Z", "once", now_dt=now_winter_afternoon, max_delay_minutes=30))

        # 5. reschedule_scheduled_message no modifica last_sent_at
        msg_id = self.db.create_scheduled_message(
            message="/boletin matutino",
            channels=[6],
            period_type="days",
            period_value=1,
            start_at="2026-09-02T05:01:00Z",
            enabled=1,
        )
        before = self.db.get_scheduled_message(msg_id)
        self.db.reschedule_scheduled_message(msg_id, "2026-12-12T06:01:00Z")
        after = self.db.get_scheduled_message(msg_id)
        self.assertEqual(after["next_run_at"], "2026-12-12T06:01:00Z")
        self.assertEqual(after["last_sent_at"], before["last_sent_at"])
        self.db.delete_scheduled_message(msg_id)

    def test_estado_and_stats_channel_restriction(self):
        mock_if = MockInterface()

        # Call in general channel (ch 0) -> Should NOT reply
        estado_callback(mock_if, [], "/estado", {"is_direct": False, "channel": 0})
        self.assertEqual(len(mock_if.replies), 0)

        stats_callback(mock_if, [], "/stats", {"is_direct": False, "channel": 0})
        self.assertEqual(len(mock_if.replies), 0)

        # Call in direct message -> Should reply
        estado_callback(mock_if, [], "/estado", {"is_direct": True, "channel": 0})
        self.assertEqual(len(mock_if.replies), 1)
        self.assertIn("Bot", mock_if.replies[0][0])

        # Call in #bots channel (ch 4) -> Should reply
        stats_callback(mock_if, [], "/stats", {"is_direct": False, "channel": 4})
        self.assertGreaterEqual(len(mock_if.replies), 2)

    def test_aemet_jwt_expiry(self):
        import base64
        import json
        from Models.Aemet import Aemet

        # Crear un JWT sintético válido con expiración dentro de 20 días
        future_ts = int((datetime.now() + timedelta(days=20)).timestamp())
        header = base64.urlsafe_b64encode(json.dumps({"alg": "HS256"}).encode()).decode().rstrip("=")
        payload = base64.urlsafe_b64encode(json.dumps({"iss": "AEMET", "exp": future_ts}).encode()).decode().rstrip("=")
        token = f"{header}.{payload}.dummy_signature"

        aemet = Aemet()
        is_exp, days, exp_date = aemet.check_api_key_expiry(token)
        self.assertFalse(is_exp)
        self.assertIn(days, (19, 20))
        self.assertIsNotNone(exp_date)

        # Token caducado
        past_ts = int((datetime.now() - timedelta(days=5)).timestamp())
        payload_exp = base64.urlsafe_b64encode(json.dumps({"iss": "AEMET", "exp": past_ts}).encode()).decode().rstrip("=")
        token_exp = f"{header}.{payload_exp}.dummy_signature"
        is_exp_past, days_past, _ = aemet.check_api_key_expiry(token_exp)
        self.assertTrue(is_exp_past)
        self.assertLess(days_past, 0)

    def test_aemet_forecast_and_coastal_formatters(self):
        from Models.Aemet import Aemet
        aemet = Aemet()

        mock_daily = [{
            "nombre": "Chipiona",
            "prediccion": {
                "dia": [
                    {"fecha": "2026-08-29T00:00:00", "temperatura": {"minima": "21", "maxima": "30"}, "estadoCielo": [{"descripcion": "Despejado"}], "probPrecipitacion": [{"value": "0"}]},
                    {"fecha": "2026-08-30T00:00:00", "temperatura": {"minima": "20", "maxima": "29"}, "estadoCielo": [{"descripcion": "Poco nuboso"}], "probPrecipitacion": [{"value": "10"}], "viento": [{"direccion": "SO", "velocidad": "15"}], "uvMax": "8"},
                    {"fecha": "2026-08-31T00:00:00", "temperatura": {"minima": "20", "maxima": "28"}, "estadoCielo": [{"descripcion": "Despejado"}]},
                ]
            }
        }]

        # 3 días
        res_3d = aemet.format_daily_forecast(mock_daily, days=3)
        self.assertIn("Chipiona", res_3d)
        self.assertIn("Hoy 21-30°C", res_3d)
        self.assertIn("Mañana 20-29°C", res_3d)

        # Mañana detallado
        res_tom = aemet.format_tomorrow_forecast(mock_daily)
        self.assertIn("Mañana", res_tom)
        self.assertIn("20-29°C", res_tom)
        self.assertIn("UV 8", res_tom)

        # Marítimo costero
        mock_mar = [{
            "nombre": "Boletín Costero",
            "prediccion": {
                "zona": [
                    {
                        "nombre": "Aguas costeras de Cádiz",
                        "subzona": [
                            {
                                "nombre": "Del Guadalquivir al Cabo Roche",
                                "texto": "NW 4 o 5 amainando pronto a N o NW 3 o 4. Marejada disminuyendo a marejadilla. Mar de fondo del W o NW de 1 m mar adentro disminuyendo"
                            }
                        ]
                    }
                ]
            }
        }]
        res_mar = aemet.format_maritime_coastal(mock_mar)
        self.assertIn("Del Guadalquivir al Cabo Roche", res_mar)
        self.assertIn("marejadilla", res_mar.lower())

    def test_weather_and_prevision_and_marea_callbacks(self):
        from Commands.weather import weather_callback
        from Commands.prevision import prevision_callback
        from Commands.marea import marea_callback
        from Commands.help import help_callback

        mock_if = MockInterface()

        # /prevision 3 dias
        prevision_callback(mock_if, ["3", "dias"], "/prevision 3 dias", {"is_direct": True, "channel": 0})
        self.assertGreaterEqual(len(mock_if.replies), 1)

        # /marea
        mock_if.replies.clear()
        marea_callback(mock_if, [], "/marea", {"is_direct": True, "channel": 0})
        self.assertGreaterEqual(len(mock_if.replies), 1)

        # /help prevision
        mock_if.replies.clear()
        help_callback(mock_if, ["prevision"], "/help prevision", {"is_direct": True, "channel": 0})
        self.assertGreaterEqual(len(mock_if.replies), 1)
        self.assertIn("/prevision", mock_if.replies[0][0])


if __name__ == "__main__":
    unittest.main()

