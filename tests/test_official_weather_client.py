import os
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from unittest.mock import MagicMock, patch

from Models.Database import Database
from Models.OfficialWeatherClient import (
    OfficialWeatherClient,
    compact_alerts_for_radio,
    format_warning_for_storage,
)


def _sample_api_city_payload() -> dict:
    now_iso = datetime.now(timezone.utc)
    future_1 = (now_iso + timedelta(hours=1)).replace(minute=0, second=0, microsecond=0)
    future_2 = future_1 + timedelta(hours=1)
    onset_d1 = (now_iso + timedelta(hours=6)).strftime("%Y-%m-%dT03:00:00+00:00")
    exp_d1 = (now_iso + timedelta(hours=26)).strftime("%Y-%m-%dT22:59:59+00:00")
    onset_d2 = (now_iso + timedelta(hours=26)).strftime("%Y-%m-%dT23:00:00+00:00")
    exp_d2 = (now_iso + timedelta(hours=36)).strftime("%Y-%m-%dT08:59:59+00:00")
    expired_at = (now_iso - timedelta(hours=2)).strftime("%Y-%m-%dT%H:%M:%SZ")

    return {
        "municipality": "Chipiona (Cádiz)",
        "province": "Cádiz",
        "province_code": "11",
        "aemet_code": "11016",
        "weather": {
            "current_temp": 15.8,
            "temp_max": 17,
            "temp_min": 9,
            "sky_state": "Poco nuboso",
            "sea_temp": 15,
        },
        "observation": {
            "station_id": "5906X",
            "station_zone": "chipiona_eca",
            "station_name": "CHIPIONA ECA",
            "observed_at": now_iso.strftime("%Y-%m-%dT%H:00:00+00:00"),
            "temp": 15.8,
            "temp_min": 15.0,
            "temp_max": 16.1,
            "wind_speed_kmh": 22.32,
            "wind_gust_kmh": 38.52,
            "humidity": 48,
            "precipitation_mm": 0,
            "pressure_hpa": 1028.2,
            "pressure_source": "local_indoor",
        },
        "warnings": [
            {
                "identifier": "id.1",
                "geocode": "611103C",
                "area_name": "Costa - Litoral gaditano",
                "event": "Aviso de costeros de nivel amarillo",
                "level": "amarillo",
                "severity": "Moderate",
                "probability": "40%-70%",
                "headline": "Aviso costero Litoral",
                "description": "Viento del Levante de 50 a 61 km/h (fuerza 7), superando ocasionalmente los 62 km/h (fuerza 8).",
                "onset_at": onset_d1,
                "expires_at": exp_d1,
            },
            {
                "identifier": "id.2",
                "geocode": "611104C",
                "area_name": "Costa - Estrecho",
                "event": "Aviso de costeros de nivel amarillo",
                "level": "amarillo",
                "severity": "Moderate",
                "probability": "40%-70%",
                "headline": "Aviso costero Estrecho",
                "description": "Viento del Levante de 50 a 61 km/h (fuerza 7), superando ocasionalmente los 62 km/h (fuerza 8).",
                "onset_at": onset_d1,
                "expires_at": exp_d1,
            },
            {
                "identifier": "id.expired",
                "geocode": "611103C",
                "area_name": "Costa - Litoral gaditano",
                "event": "Aviso de lluvias de nivel amarillo",
                "level": "amarillo",
                "severity": "Moderate",
                "description": "Caducado",
                "onset_at": expired_at,
                "expires_at": expired_at,
            },
        ],
        "daily_forecast": [
            {
                "date": now_iso.strftime("%Y-%m-%d"),
                "temp_min": 9,
                "temp_max": 17,
                "sky_state": "Poco nuboso",
                "rain_prob": 0,
                "wind_direction": "NE",
                "wind_speed_kmh": 25,
                "uv_max": 2,
            },
            {
                "date": (now_iso + timedelta(days=1)).strftime("%Y-%m-%d"),
                "temp_min": 8,
                "temp_max": 18,
                "sky_state": "Despejado",
                "rain_prob": 0,
                "wind_direction": "NE",
                "wind_speed_kmh": 20,
                "uv_max": 2,
            },
        ],
        "hourly_forecast": [
            {
                "starts_at": future_1.isoformat(),
                "ends_at": future_2.isoformat(),
                "temp": 14,
                "sky_state": "Poco nuboso",
                "rain_prob": 5,
                "rain_mm": 0,
                "humidity": 65,
            },
            {
                "starts_at": future_2.isoformat(),
                "ends_at": (future_2 + timedelta(hours=1)).isoformat(),
                "temp": 13,
                "sky_state": "Despejado",
                "rain_prob": 0,
                "rain_mm": 0,
                "humidity": 70,
            },
        ],
        "maritime": {
            "coast_code": "42",
            "zone_id": "8011110",
            "zone_name": "Aguas costeras de Cádiz",
            "subzone_id": "8011111",
            "subzone_name": "Del Guadalquivir al Cabo Roche",
            "sea_state": "Marejada",
            "text": "Levante fuerza 5 a 6. Marejada.",
            "valid_from": future_1.isoformat(),
            "valid_until": (future_1 + timedelta(hours=24)).isoformat(),
            "is_valid": True,
        },
        "tides": {
            "source": "Open-Meteo Marine",
            "attribution": "Datos de marea: Open-Meteo.com (CC BY 4.0)",
            "events": [
                {"type": "pleamar", "happens_at": (now_iso + timedelta(hours=2)).isoformat(), "height_m": 2.85},
            ],
            "upcoming_events": [
                {"type": "pleamar", "happens_at": (now_iso + timedelta(hours=2)).isoformat(), "height_m": 2.85},
                {"type": "bajamar", "happens_at": (now_iso + timedelta(hours=8)).isoformat(), "height_m": 0.35},
                {"type": "pleamar", "happens_at": (now_iso + timedelta(hours=14)).isoformat(), "height_m": 2.95},
                {"type": "bajamar", "happens_at": (now_iso + timedelta(hours=20)).isoformat(), "height_m": 0.28},
            ],
        },
        "narrative": {
            "province_code": "11",
            "province_name": "Cádiz",
            "today": {
                "horizon": "today",
                "text": "AGENCIA ESTATAL DE METEOROLOGÍA\nPREDICCIÓN PARA LA PROVINCIA DE CÁDIZ\nCielos poco nubosos.",
            },
            "tomorrow": {
                "horizon": "tomorrow",
                "text": "AGENCIA ESTATAL DE METEOROLOGÍA\nCielos despejados con Levante fuerte.",
            },
        },
        "attribution": {
            "aemet": {"short": "Fuente: AEMET"},
            "tides": {"source": "Open-Meteo Marine"},
        },
    }


class TestOfficialWeatherClient(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.NamedTemporaryFile(suffix=".sql", delete=False)
        self.tmp.close()
        from create_db import ensure_database
        ensure_database(self.tmp.name)
        self.db = Database(self.tmp.name)

    def tearDown(self):
        try:
            os.unlink(self.tmp.name)
        except OSError:
            pass

    def test_adapters_produce_command_and_web_compatible_structures(self):
        payload = _sample_api_city_payload()

        d_json, sum_3d, sum_7d = OfficialWeatherClient.adapt_daily_forecast(payload)
        self.assertIsNotNone(d_json)
        self.assertIn("dias", d_json)
        self.assertIn("prediccion", d_json)
        self.assertEqual(len(d_json["dias"]), 2)
        self.assertIn("Chipiona", sum_3d)
        self.assertIn("9-17°C", sum_7d)

        h_json, sum_24h = OfficialWeatherClient.adapt_hourly_forecast(payload)
        self.assertIsNotNone(h_json)
        self.assertIn("horas", h_json)
        self.assertEqual(len(h_json["horas"]), 2)
        self.assertIn("Chipiona", sum_24h)

        st_id, st_name, obs_json, obs_sum = OfficialWeatherClient.adapt_observation(payload)
        self.assertEqual(st_id, "5906X")
        self.assertEqual(st_name, "CHIPIONA ECA")
        self.assertIn("15.8°C", obs_sum)
        self.assertIn("racha 38.5km/h", obs_sum)
        self.assertIn("1028.2hPa", obs_sum)

        c_code, c_name, m_json, m_sum = OfficialWeatherClient.adapt_maritime(payload)
        self.assertEqual(c_code, "42")
        self.assertIn("Del Guadalquivir al Cabo Roche", m_sum)

        t_loc, t_src, t_ext = OfficialWeatherClient.adapt_tides(payload)
        self.assertEqual(t_loc, "Chipiona")
        self.assertEqual(t_src, "Open-Meteo Marine")
        self.assertEqual(len(t_ext), 4)
        self.assertEqual(t_ext[0]["type"], "high")
        self.assertEqual(t_ext[1]["type"], "low")

        cleaned = OfficialWeatherClient.clean_narrative_text(
            payload["narrative"]["today"]["text"], "Cádiz"
        )
        self.assertEqual(cleaned, "Cádiz: Cielos poco nubosos.")

    def test_warning_filtering_and_no_duplicate_level(self):
        payload = _sample_api_city_payload()
        # Aviso vigente -> aceptado sin "(amarillo)" duplicado
        raw, pub = format_warning_for_storage(payload["warnings"][0])
        self.assertIsNotNone(pub)
        self.assertNotIn("(amarillo)", pub)
        self.assertIn("nivel amarillo", pub)

        # Aviso caducado -> descartado
        raw_exp, pub_exp = format_warning_for_storage(payload["warnings"][2])
        self.assertIsNone(raw_exp)
        self.assertIsNone(pub_exp)

    def test_compact_alerts_for_radio_merges_4_cadiz_warnings_into_1(self):
        # Caso real del 23/12/2026: 4 avisos (2 zonas x 2 días contiguos) que antes generaban 8 mensajes
        alerts = [
            {
                "id": 79,
                "message": "Aviso de costeros de nivel amarillo (amarillo) Costa - Litoral gaditano De 24/12 04:00 a 24/12 23:59 Prob. 40%-70% En el Estrecho, principalmente al oeste de Tarifa, y mar adentro al sur de Trafalgar, viento del Levante de 50 a 61 km/h (fuerza 7), superando ocasionalmente los 62 km/h (fuerza 8).",
            },
            {
                "id": 80,
                "message": "Aviso de costeros de nivel amarillo (amarillo) Costa - Estrecho De 24/12 04:00 a 24/12 23:59 Prob. 40%-70% En el Estrecho, principalmente al oeste de Tarifa, y mar adentro al sur de Trafalgar, viento del Levante de 50 a 61 km/h (fuerza 7), superando ocasionalmente los 62 km/h (fuerza 8).",
            },
            {
                "id": 81,
                "message": "Aviso de costeros de nivel amarillo (amarillo) Costa - Litoral gaditano De 25/12 00:00 a 25/12 09:59 Prob. 40%-70% En el Estrecho, principalmente al oeste de Tarifa, y mar adentro al sur de Trafalgar, viento del Levante de 50 a 61 km/h (fuerza 7).",
            },
            {
                "id": 82,
                "message": "Aviso de costeros de nivel amarillo (amarillo) Costa - Estrecho De 25/12 00:00 a 25/12 09:59 Prob. 40%-70% En el Estrecho, principalmente al oeste de Tarifa, y mar adentro al sur de Trafalgar, viento del Levante de 50 a 61 km/h (fuerza 7).",
            },
        ]

        compacted = compact_alerts_for_radio(alerts)
        self.assertEqual(len(compacted), 1)
        out = compacted[0]
        self.assertIn("Costa Litoral gaditano/Estrecho", out)
        self.assertIn("24/12 04:00-25/12 09:59", out)
        self.assertIn("fuerza 8", out)
        self.assertNotIn("nivel amarillo (amarillo)", out)

    def test_persist_sections_into_isolated_db(self):
        from cron_tasks import _persist_official_weather_sections

        payload = _sample_api_city_payload()
        _persist_official_weather_sections(self.db, payload, province_default="Cadiz")

        self.assertIsNotNone(self.db.aemet_observation_get_latest())
        self.assertIsNotNone(self.db.aemet_forecast_daily_get_latest())
        self.assertIsNotNone(self.db.aemet_forecast_hourly_get_latest())
        self.assertIsNotNone(self.db.aemet_maritime_get_latest())
        self.assertIsNotNone(self.db.tides_get_latest())
        self.assertIsNotNone(self.db.aemet_weather_get_latest(province_code="11", day="hoy"))
        self.assertIsNotNone(self.db.aemet_weather_get_latest(province_code="11", day="manana"))

        # De los 3 avisos (2 vigentes + 1 caducado), solo deben insertarse los 2 vigentes
        unpub = self.db.aemet_get_all_unpublished(limit=10)
        self.assertEqual(len(unpub), 2)

    def test_client_sends_bearer_and_custom_user_agent_without_hardcoded_url(self):
        client = OfficialWeatherClient(
            base_url="https://api.example.test/api/v2/weather-station-official",
            token="test-token-123",
            city="chipiona",
            province="cadiz",
        )
        mock_resp = MagicMock()
        mock_resp.status_code = 200
        mock_resp.json.return_value = {"success": True, "data": {"municipality": "Chipiona"}}
        with patch.object(client.session, "get", return_value=mock_resp) as m_get:
            res = client.fetch_city(sections=["observation", "warnings"])
            self.assertEqual(res["municipality"], "Chipiona")
            self.assertEqual(client.session.headers["Authorization"], "Bearer test-token-123")
            self.assertEqual(client.session.headers["User-Agent"], "meshassistant/1.0")
            m_get.assert_called_once_with(
                "https://api.example.test/api/v2/weather-station-official/cities/chipiona",
                params={"sections": "observation,warnings"},
                timeout=15.0,
            )

    def test_earthquakes_upsert_filtering_and_radio_formatting(self):
        from datetime import datetime, timedelta, timezone
        from Models.OfficialWeatherClient import (
            earthquake_should_alert_radio,
            format_earthquake_radio_alert,
            resolve_channel_indices,
        )

        now = datetime.now(timezone.utc)
        recent_iso = (now - timedelta(minutes=20)).strftime("%Y-%m-%dT%H:%M:%S+00:00")
        old_iso = (now - timedelta(hours=30)).strftime("%Y-%m-%dT%H:%M:%S+00:00")

        ev_near_strong = {
            "event_id": "es2026test1",
            "occurred_at": recent_iso,
            "magnitude": 3.6,
            "magnitude_type": "mbLg",
            "alert_level": "medium",
            "depth_km": 22.0,
            "max_intensity": "II",
            "is_felt": True,
            "is_offshore": True,
            "location": "GOLFO DE CÁDIZ",
            "affected_provinces": ["Cádiz", "Huelva"],
            "lat": 36.57,
            "lon": -7.49,
            "distance_km": 86.4,
            "detail_url": "https://www.ign.es/example/es2026test1",
            "source": "ign_viewer",
        }
        ev_near_high = {
            "event_id": "es2026test2",
            "occurred_at": recent_iso,
            "magnitude": 4.2,
            "magnitude_type": "Mw",
            "alert_level": "high",
            "depth_km": 11.0,
            "max_intensity": "IV",
            "is_felt": True,
            "is_offshore": False,
            "location": "S CHIPIONA.CA",
            "affected_provinces": ["Cádiz"],
            "distance_km": 18.0,
            "source": "ign_viewer",
        }
        ev_far_high = {
            "event_id": "es2026test3",
            "occurred_at": recent_iso,
            "magnitude": 4.6,
            "alert_level": "high",
            "location": "ALBORÁN SUR",
            "distance_km": 168.0,
        }
        ev_near_weak = {
            "event_id": "es2026test4",
            "occurred_at": recent_iso,
            "magnitude": 2.6,
            "alert_level": "medium",
            "location": "GOLFO DE CÁDIZ",
            "distance_km": 54.5,
        }
        ev_old_strong = {
            "event_id": "es2026test5",
            "occurred_at": old_iso,
            "magnitude": 4.1,
            "alert_level": "high",
            "location": "GOLFO DE CÁDIZ",
            "distance_km": 50.0,
        }

        # Reglas de alerta: <= 120 km, (high o M >= 3.5), <= 12h
        self.assertTrue(earthquake_should_alert_radio(ev_near_strong, now_ref=now))
        self.assertTrue(earthquake_should_alert_radio(ev_near_high, now_ref=now))
        self.assertFalse(earthquake_should_alert_radio(ev_far_high, now_ref=now))
        self.assertFalse(earthquake_should_alert_radio(ev_near_weak, now_ref=now))
        self.assertFalse(earthquake_should_alert_radio(ev_old_strong, now_ref=now))

        # Inserción en BD aislada y consulta de candidatos pendientes
        for ev in (ev_near_strong, ev_near_high, ev_far_high, ev_near_weak, ev_old_strong):
            is_new, rid = self.db.earthquake_upsert(ev)
            self.assertTrue(is_new)
            self.assertIsNotNone(rid)

        cands = self.db.earthquakes_get_unpublished_candidates(
            min_magnitude=3.5, alert_levels=["high"], max_distance_km=120.0, max_age_hours=12
        )
        self.assertEqual({c["event_id"] for c in cands}, {"es2026test1", "es2026test2"})

        # Marcar publicado y verificar que un upsert posterior (refinamiento IGN) NO resetea published
        self.db.earthquake_mark_published("es2026test1")
        ev_refined = dict(ev_near_strong, magnitude=3.7)
        is_new2, _ = self.db.earthquake_upsert(ev_refined)
        self.assertFalse(is_new2)

        cands_after = self.db.earthquakes_get_unpublished_candidates(
            min_magnitude=3.5, alert_levels=["high"], max_distance_km=120.0, max_age_hours=12
        )
        self.assertEqual([c["event_id"] for c in cands_after], ["es2026test2"])

        # Resumen y formato radio <= 200 bytes
        summary = self.db.earthquakes_get_summary(days=10)
        self.assertEqual(summary["total"], 5)
        self.assertEqual(summary["highest_alert_level"], "high")
        self.assertEqual(summary["max_magnitude"], 4.6)

        radio_txt = format_earthquake_radio_alert(ev_near_high)
        self.assertLessEqual(len(radio_txt.encode("utf-8")), 200)
        self.assertIn("SISMO M4.2", radio_txt)
        self.assertIn("IGN", radio_txt)

        # Compactación de lote ante varios sismos en el mismo ciclo (enjambre / réplicas)
        from Models.OfficialWeatherClient import compact_earthquakes_for_radio

        ev_near_38 = dict(ev_near_strong, event_id="es2026test6", magnitude=3.8)
        batch_msg = compact_earthquakes_for_radio([ev_near_strong, ev_near_high, ev_near_38])
        self.assertLessEqual(len(batch_msg.encode("utf-8")), 200)
        self.assertIn("SISMO M4.2", batch_msg)
        self.assertIn("+2 más M3.6-3.8", batch_msg)
        self.assertIn("IGN", batch_msg)

        # Resolución de canales por índice y nombre
        self.assertEqual(resolve_channel_indices([2, "raupulus", "Cadiz"]), [2, 6])

    def test_sismos_command_uses_local_db(self):
        from datetime import datetime, timedelta, timezone
        from Commands.terremotos import terremotos_callback

        recent_iso = (datetime.now(timezone.utc) - timedelta(hours=1)).strftime("%Y-%m-%dT%H:%M:%SZ")
        self.db.earthquake_upsert(
            {
                "event_id": "es2026cmd1",
                "occurred_at": recent_iso,
                "magnitude": 2.9,
                "alert_level": "medium",
                "depth_km": 15.0,
                "location": "GOLFO DE CÁDIZ",
                "distance_km": 60.0,
            }
        )

        replies = []
        mock_iface = MagicMock()
        mock_iface.reply_to_message.side_effect = lambda txt, meta: replies.append(txt)

        with patch("Models.Database.Database", return_value=self.db):
            terremotos_callback(mock_iface, [], "/sismos", {"from": "!12345678"})

        self.assertTrue(replies)
        joined = "\n".join(replies)
        self.assertIn("Sismos IGN", joined)
        self.assertIn("M2.9", joined)
        self.assertIn("GOLFO DE CÁDIZ", joined)


if __name__ == "__main__":
    unittest.main()
