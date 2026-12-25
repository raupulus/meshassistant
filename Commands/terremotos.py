from __future__ import annotations

from typing import Optional

from functions import reply_long, log_p


def terremotos_callback(interface, args, msg, metadata):
    """/sismos (alias /terremotos) — Últimos terremotos registrados por el IGN en la provincia.

    Uso:
    - /sismos            -> resumen de 10 días y últimos 3 eventos
    - /sismos fuertes    -> filtra eventos con magnitud >= 2.5
    - /sismos <mag>      -> filtra eventos con magnitud >= <mag> (ej. /sismos 3.0)
    """
    from Models.Database import Database
    from Models.OfficialWeatherClient import (
        OfficialWeatherClient,
        format_earthquake_short_line,
        is_official_weather_api_enabled,
    )

    min_mag: Optional[float] = None
    label_filter = ""
    if args:
        arg0 = str(args[0]).strip().lower().replace(",", ".")
        if arg0 in ("fuertes", "fuerte", "altos", "medio", "medios", "relevantes"):
            min_mag = 2.5
            label_filter = " (M>=2.5)"
        else:
            try:
                val = float(arg0)
                if 0.0 <= val <= 10.0:
                    min_mag = val
                    label_filter = f" (M>={val:.1f})"
            except ValueError:
                pass

    db = Database()
    try:
        events = db.earthquakes_get_recent(limit=3, days=10, min_magnitude=min_mag)
        summary = db.earthquakes_get_summary(days=10, limit=3)

        # Fallback bajo demanda si la BD está vacía y la API oficial está habilitada
        if not events and summary.get("total", 0) == 0 and is_official_weather_api_enabled():
            try:
                client = OfficialWeatherClient()
                data = client.fetch_city(sections=["earthquakes"])
                if data:
                    for ev in OfficialWeatherClient.adapt_earthquakes(data):
                        db.earthquake_upsert(ev)
                    events = db.earthquakes_get_recent(limit=3, days=10, min_magnitude=min_mag)
                    summary = db.earthquakes_get_summary(days=10, limit=3)
            except Exception as e:
                log_p(f"[/sismos] Error en consulta bajo demanda: {e}", level="WARN")
    except Exception as e:
        interface.reply_to_message(f"Error consultando sismos: {e}", metadata)
        return

    if not events:
        if min_mag is not None:
            interface.reply_to_message(
                f"🌍 Sin terremotos{label_filter} registrados por el IGN en los últimos 10 días.",
                metadata,
            )
        else:
            interface.reply_to_message(
                "🌍 Sin terremotos recientes registrados por el IGN en los últimos 10 días.",
                metadata,
            )
        return

    total = summary.get("total", len(events))
    max_m = summary.get("max_magnitude")
    max_str = f" · Máx M{max_m:.1f}" if max_m is not None else ""
    header = f"🌍 Sismos IGN (10d: {total}{max_str}){label_filter}:"
    lines = [header] + [format_earthquake_short_line(ev) for ev in events]
    reply_long(interface, metadata, "\n".join(lines))
