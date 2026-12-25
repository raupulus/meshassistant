from __future__ import annotations
from pathlib import Path
from typing import Optional, Union
import sqlite3

# Archivo de base de datos SQLite (en el raíz del proyecto)
DATABASE_FILE = Path(__file__).resolve().parent / "database.sql"


def _execute_schema(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()

    # Usamos comillas dobles para columnas con palabras reservadas ("from", "to")
    cur.executescript(
        """
        PRAGMA journal_mode=WAL;
        PRAGMA synchronous=NORMAL;

        CREATE TABLE IF NOT EXISTS chistes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            "from" TEXT,
            content TEXT NOT NULL,
            need_approve INTEGER NOT NULL DEFAULT 0,
            need_upload INTEGER NOT NULL DEFAULT 0,
            chiste_id INTEGER NULL
        );

        CREATE TABLE IF NOT EXISTS traces (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            "from" TEXT NULL,
            "to" TEXT NOT NULL,
            data_raw TEXT NULL,
            status TEXT NULL,        -- 'pending' | 'done' | 'error'
            created_at TEXT NULL,    -- en cola
            updated_at TEXT NULL,
            hops INTEGER NULL,
            hops_back INTEGER NULL,
            -- Enriquecimiento de trace: destino y hasta 7 saltos
            to_name TEXT NULL,
            to_name_short TEXT NULL,
            hop1_id TEXT NULL, hop1_name TEXT NULL, hop1_name_short TEXT NULL, hop1_snr REAL NULL, hop1_rssi REAL NULL,
            hop2_id TEXT NULL, hop2_name TEXT NULL, hop2_name_short TEXT NULL, hop2_snr REAL NULL, hop2_rssi REAL NULL,
            hop3_id TEXT NULL, hop3_name TEXT NULL, hop3_name_short TEXT NULL, hop3_snr REAL NULL, hop3_rssi REAL NULL,
            hop4_id TEXT NULL, hop4_name TEXT NULL, hop4_name_short TEXT NULL, hop4_snr REAL NULL, hop4_rssi REAL NULL,
            hop5_id TEXT NULL, hop5_name TEXT NULL, hop5_name_short TEXT NULL, hop5_snr REAL NULL, hop5_rssi REAL NULL,
            hop6_id TEXT NULL, hop6_name TEXT NULL, hop6_name_short TEXT NULL, hop6_snr REAL NULL, hop6_rssi REAL NULL,
            hop7_id TEXT NULL, hop7_name TEXT NULL, hop7_name_short TEXT NULL, hop7_snr REAL NULL, hop7_rssi REAL NULL,
            -- Hops de regreso (hasta 7)
            hop_return1_id TEXT NULL, hop_return1_name TEXT NULL, hop_return1_name_short TEXT NULL, hop_return1_snr REAL NULL, hop_return1_rssi REAL NULL,
            hop_return2_id TEXT NULL, hop_return2_name TEXT NULL, hop_return2_name_short TEXT NULL, hop_return2_snr REAL NULL, hop_return2_rssi REAL NULL,
            hop_return3_id TEXT NULL, hop_return3_name TEXT NULL, hop_return3_name_short TEXT NULL, hop_return3_snr REAL NULL, hop_return3_rssi REAL NULL,
            hop_return4_id TEXT NULL, hop_return4_name TEXT NULL, hop_return4_name_short TEXT NULL, hop_return4_snr REAL NULL, hop_return4_rssi REAL NULL,
            hop_return5_id TEXT NULL, hop_return5_name TEXT NULL, hop_return5_name_short TEXT NULL, hop_return5_snr REAL NULL, hop_return5_rssi REAL NULL,
            hop_return6_id TEXT NULL, hop_return6_name TEXT NULL, hop_return6_name_short TEXT NULL, hop_return6_snr REAL NULL, hop_return6_rssi REAL NULL,
            hop_return7_id TEXT NULL, hop_return7_name TEXT NULL, hop_return7_name_short TEXT NULL, hop_return7_snr REAL NULL, hop_return7_rssi REAL NULL
        );

        CREATE TABLE IF NOT EXISTS pings (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            "from" TEXT NOT NULL,
            "to" TEXT NOT NULL,
            from_name TEXT,
            hops INTEGER,
            data_raw TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS queue (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            start_at TEXT NULL,
            end_at TEXT NULL,
            period TEXT NOT NULL,
            content TEXT NOT NULL,
            send_at TEXT NULL
        );

        CREATE TABLE IF NOT EXISTS agenda (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            node_id TEXT NOT NULL,
            content TEXT NOT NULL,
            moment TEXT NOT NULL
        );

        CREATE INDEX IF NOT EXISTS idx_agenda_node_moment ON agenda(node_id, moment);

        -- Nodo: persistencia de nodos de la red
        CREATE TABLE IF NOT EXISTS nodes (
            node_id TEXT PRIMARY KEY,
            name TEXT,
            num INTEGER,
            short_name TEXT,
            mac_addr TEXT,
            hw_model INTEGER,
            role INTEGER,
            is_favorite INTEGER,
            is_watched INTEGER NOT NULL DEFAULT 0,
            snr REAL,
            rssi REAL,
            public_key TEXT,
            hops INTEGER,
            hop_start INTEGER,
            uptime INTEGER,
            via_mqtt INTEGER,
            last_heard INTEGER,
            traces_detected INTEGER NOT NULL DEFAULT 0,
            telemetry_count INTEGER NOT NULL DEFAULT 0,
            battery REAL,
            voltage REAL,
            channel_util REAL,
            air_util_tx REAL,
            power_ina1 REAL,
            power_ina2 REAL,
            power_ina3 REAL,
            created_at TEXT,
            updated_at TEXT
        );

        CREATE INDEX IF NOT EXISTS idx_nodes_short_name ON nodes(short_name);
        CREATE INDEX IF NOT EXISTS idx_nodes_num ON nodes(num);

        -- Control de tareas periódicas
        CREATE TABLE IF NOT EXISTS tasks_control (
            name TEXT PRIMARY KEY,
            last_run_at TEXT,
            extra TEXT
        );

        -- Histórico de alertas AEMET descargadas
        CREATE TABLE IF NOT EXISTS aemet (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            province TEXT,
            data_raw TEXT NOT NULL,
            message TEXT NULL,
            data_hash TEXT UNIQUE,
            created_at TEXT,
            published INTEGER NOT NULL DEFAULT 0,
            published_at TEXT NULL
        );

        -- Histórico de predicción meteorológica (clima) descargada de AEMET
        CREATE TABLE IF NOT EXISTS aemet_weather (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            scope TEXT,              -- 'province' | 'city'
            province TEXT,           -- nombre de provincia (AEMET_PROVINCE)
            province_code TEXT,      -- código INE de 2 dígitos
            city TEXT,               -- nombre de municipio (AEMET_CITY)
            city_code TEXT,          -- código INE de 5 dígitos
            day TEXT,                -- 'hoy' | 'manana' | ...
            content TEXT NOT NULL,   -- texto listo para mostrar (provincia o ciudad)
            data_raw TEXT NULL,      -- payload original (texto/JSON) por si acaso
            created_at TEXT
        );

        CREATE INDEX IF NOT EXISTS idx_aemet_weather_created ON aemet_weather(created_at);

        -- Histórico de comandos recibidos por el bot
        CREATE TABLE IF NOT EXISTS commands_sent (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            node_id TEXT,
            command TEXT,
            parameters TEXT NULL,
            message TEXT,
            created_at TEXT
        );

        -- Predicción de mareas descargada/estimada (servida offline por /marea)
        CREATE TABLE IF NOT EXISTS tides (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            location TEXT,           -- nombre de la ubicación (LOCATION_NAME)
            source TEXT,             -- 'worldtides' | 'open-meteo' | 'estimacion'
            approximate INTEGER NOT NULL DEFAULT 0,
            extremes TEXT NOT NULL,  -- JSON: [{time ISO, type 'high'|'low', height}]
            created_at TEXT
        );

        CREATE INDEX IF NOT EXISTS idx_tides_created ON tides(created_at);

        -- Encuestas comunitarias (una activa por nodo dueño)
        CREATE TABLE IF NOT EXISTS encuestas (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            owner_node_id TEXT NOT NULL,
            question TEXT NOT NULL,
            options TEXT NOT NULL,   -- JSON: ["opción 1", "opción 2", ...]
            created_at TEXT,
            ends_at TEXT,            -- ISO 8601; cierre automático al superarse
            status TEXT NOT NULL DEFAULT 'active',  -- 'active' | 'closed'
            closed_at TEXT NULL
        );

        CREATE INDEX IF NOT EXISTS idx_encuestas_owner_status ON encuestas(owner_node_id, status);
        CREATE INDEX IF NOT EXISTS idx_encuestas_status ON encuestas(status);

        -- Votos de las encuestas (un voto por nodo y encuesta; se puede cambiar)
        CREATE TABLE IF NOT EXISTS encuesta_votos (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            encuesta_id INTEGER NOT NULL,
            node_id TEXT NOT NULL,
            option_index INTEGER NOT NULL,
            created_at TEXT,
            updated_at TEXT
        );

        CREATE UNIQUE INDEX IF NOT EXISTS idx_voto_unico ON encuesta_votos(encuesta_id, node_id);

        -- Cola de mensajes salientes (Web / API / WiFi Gateway)
        CREATE TABLE IF NOT EXISTS outbox (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            text TEXT NOT NULL,
            dest TEXT NOT NULL DEFAULT '^all',
            channel INTEGER NOT NULL DEFAULT 0,
            status TEXT NOT NULL DEFAULT 'pending',
            created_at TEXT NULL,
            sent_at TEXT NULL
        );

        CREATE INDEX IF NOT EXISTS idx_outbox_status ON outbox(status, created_at);

        -- Mensajes programados / cola de difusión periódica (Módulo 04)
        CREATE TABLE IF NOT EXISTS scheduled_messages (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            message TEXT NOT NULL,
            channels TEXT NOT NULL DEFAULT 'all',  -- JSON array '[0, 6]' o 'all'
            period_type TEXT NOT NULL DEFAULT 'hours', -- 'hours' | 'days' | 'once'
            period_value INTEGER NOT NULL DEFAULT 1,
            start_at TEXT NULL,
            last_sent_at TEXT NULL,
            next_run_at TEXT NULL,
            enabled INTEGER NOT NULL DEFAULT 1,
            created_at TEXT NULL
        );

        CREATE INDEX IF NOT EXISTS idx_sched_msg_run ON scheduled_messages(enabled, next_run_at);

        -- Nodos bloqueados (automático / manual permanente) (Módulo 06)
        CREATE TABLE IF NOT EXISTS blocked_nodes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            node_id TEXT NOT NULL UNIQUE,
            node_name TEXT NULL,
            block_type TEXT NOT NULL DEFAULT 'auto', -- 'auto' | 'manual'
            reason TEXT NULL,
            created_at TEXT NOT NULL,
            expires_at TEXT NULL,                    -- NULL = permanente
            active INTEGER NOT NULL DEFAULT 1
        );

        CREATE INDEX IF NOT EXISTS idx_blocked_nodes_active ON blocked_nodes(node_id, active);

        -- Predicción multi-día estructurada de AEMET (7 días)
        CREATE TABLE IF NOT EXISTS aemet_forecast_daily (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            city_code TEXT NOT NULL,
            city_name TEXT NOT NULL,
            province TEXT NOT NULL,
            data_json TEXT NOT NULL,
            summary_3d TEXT NULL,
            summary_7d TEXT NULL,
            created_at TEXT NOT NULL
        );

        CREATE INDEX IF NOT EXISTS idx_aemet_forecast_daily_code ON aemet_forecast_daily(city_code, created_at);

        -- Predicción horaria estructurada de AEMET (24-48 horas)
        CREATE TABLE IF NOT EXISTS aemet_forecast_hourly (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            city_code TEXT NOT NULL,
            city_name TEXT NOT NULL,
            province TEXT NOT NULL,
            data_json TEXT NOT NULL,
            summary_24h TEXT NULL,
            created_at TEXT NOT NULL
        );

        CREATE INDEX IF NOT EXISTS idx_aemet_forecast_hourly_code ON aemet_forecast_hourly(city_code, created_at);

        -- Boletines marítimos costeros de AEMET (Costa 42 - Andalucía Occidental / Cádiz)
        CREATE TABLE IF NOT EXISTS aemet_maritime (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            costa_code TEXT NOT NULL,
            costa_name TEXT NOT NULL,
            data_json TEXT NOT NULL,
            summary TEXT NOT NULL,
            created_at TEXT NOT NULL
        );

        CREATE INDEX IF NOT EXISTS idx_aemet_maritime_code ON aemet_maritime(costa_code, created_at);

        -- Observaciones meteorológicas reales de estaciones convencionales AEMET
        CREATE TABLE IF NOT EXISTS aemet_observation (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            station_id TEXT NOT NULL,
            station_name TEXT NOT NULL,
            data_json TEXT NOT NULL,
            summary TEXT NOT NULL,
            created_at TEXT NOT NULL
        );

        CREATE INDEX IF NOT EXISTS idx_aemet_observation_station ON aemet_observation(station_id, created_at);

        -- Catálogo local de terremotos del IGN (sincronizados vía API oficial)
        CREATE TABLE IF NOT EXISTS ign_earthquakes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            event_id TEXT NOT NULL UNIQUE,
            occurred_at TEXT NOT NULL,
            magnitude REAL NOT NULL,
            magnitude_type TEXT NULL,
            alert_level TEXT NOT NULL DEFAULT 'low',
            depth_km REAL NULL,
            max_intensity TEXT NULL,
            is_felt INTEGER NOT NULL DEFAULT 0,
            is_offshore INTEGER NOT NULL DEFAULT 0,
            location TEXT NOT NULL,
            province_code TEXT NULL,
            province_slug TEXT NULL,
            province_name TEXT NULL,
            affected_provinces TEXT NULL,
            lat REAL NULL,
            lon REAL NULL,
            distance_km REAL NULL,
            detail_url TEXT NULL,
            source TEXT NULL,
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL,
            published INTEGER NOT NULL DEFAULT 0,
            published_at TEXT NULL
        );

        CREATE INDEX IF NOT EXISTS idx_ign_earthquakes_occurred ON ign_earthquakes(occurred_at DESC);
        CREATE INDEX IF NOT EXISTS idx_ign_earthquakes_pub ON ign_earthquakes(published, occurred_at DESC);

        -- Registro de auditoría de abusos / saturación (Módulo 06)
        CREATE TABLE IF NOT EXISTS abuse_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            node_id TEXT NOT NULL,
            command TEXT NULL,
            action_taken TEXT NOT NULL,              -- 'autoban_15m' | 'autoban_24h' | 'manual_block' | 'dropped'
            reason TEXT NULL,
            created_at TEXT NOT NULL
        );

        CREATE INDEX IF NOT EXISTS idx_abuse_logs_created ON abuse_logs(created_at, node_id);

        -- Nodos auto-reportados por mala praxis / saturación de malla (Vigilancia)
        CREATE TABLE IF NOT EXISTS auto_reported_nodes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            node_id TEXT NOT NULL,
            short_name TEXT NULL,
            name TEXT NULL,
            reason_code TEXT NOT NULL,               -- 'EXCESSIVE_HOPS', 'FAST_TELEMETRY', 'FAST_POSITION', 'FAST_NODEINFO', 'FAST_ENVIRONMENTAL', 'FAST_POWER', 'FAST_AIR_QUALITY', 'EXCESSIVE_TRACES', 'COMMAND_SPAM'
            reason_desc TEXT NOT NULL,
            event_count INTEGER NOT NULL DEFAULT 1,
            first_detected_at TEXT NOT NULL,
            last_detected_at TEXT NOT NULL,
            last_details TEXT NULL,
            is_ignored_bot INTEGER NOT NULL DEFAULT 0,
            is_blocked_fw INTEGER NOT NULL DEFAULT 0,
            updated_at TEXT NOT NULL,
            UNIQUE(node_id, reason_code)
        );

        CREATE INDEX IF NOT EXISTS idx_auto_reported_node ON auto_reported_nodes(node_id);
        CREATE INDEX IF NOT EXISTS idx_auto_reported_last ON auto_reported_nodes(last_detected_at DESC);

        -- Reglas de monitorización y captura selectiva de paquetes
        CREATE TABLE IF NOT EXISTS capture_rules (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NULL,
            to_node_id TEXT NULL,
            from_node_id TEXT NULL,
            channel_filter TEXT NOT NULL DEFAULT 'all',           -- 'all' | 'admin_pki' | canal num '0', '1'...
            only_encrypted INTEGER NOT NULL DEFAULT 0,            -- 1: solo cifrados, 0: cualquiera
            save_payload_mode TEXT NOT NULL DEFAULT 'full_encrypted', -- 'full_encrypted' | 'text_if_available'
            is_active INTEGER NOT NULL DEFAULT 1,
            created_at TEXT NOT NULL
        );

        -- Registro de paquetes capturados con payload completo
        CREATE TABLE IF NOT EXISTS captured_packets (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            created_at TEXT NOT NULL,
            packet_id INTEGER NULL,
            rx_time INTEGER NULL,
            to_num INTEGER NULL,
            to_id TEXT NULL,
            to_name TEXT NULL,
            from_num INTEGER NULL,
            from_id TEXT NULL,
            from_name TEXT NULL,
            channel INTEGER NOT NULL DEFAULT 0,
            channel_name TEXT NULL,
            is_encrypted INTEGER NOT NULL DEFAULT 0,
            is_admin_pki INTEGER NOT NULL DEFAULT 0,
            next_hop INTEGER NULL,
            relay_node INTEGER NULL,
            want_ack INTEGER NOT NULL DEFAULT 0,
            hop_limit INTEGER NULL,
            hop_start INTEGER NULL,
            hops INTEGER NULL,
            rx_snr REAL NULL,
            rx_rssi INTEGER NULL,
            payload_raw BLOB NULL,
            payload_hex TEXT NULL,
            payload_text TEXT NULL,
            payload_size INTEGER NOT NULL DEFAULT 0,
            portnum TEXT NULL,
            rule_id INTEGER NULL,
            note TEXT NULL
        );

        CREATE INDEX IF NOT EXISTS idx_captured_created ON captured_packets(created_at DESC);
        CREATE INDEX IF NOT EXISTS idx_captured_to ON captured_packets(to_id, created_at DESC);
        CREATE INDEX IF NOT EXISTS idx_captured_from ON captured_packets(from_id, created_at DESC);
        CREATE INDEX IF NOT EXISTS idx_captured_admin ON captured_packets(is_admin_pki, created_at DESC);
        """
    )
    conn.commit()

    # Idempotent migration: ensure new columns exist in existing databases
    def _has_column(table: str, column: str) -> bool:
        cur2 = conn.execute(f'PRAGMA table_info({table})')
        cols = [r[1] for r in cur2.fetchall()]  # r[1] is name
        return column in cols

    # Ensure columns in pings: from_name (TEXT), hops (INTEGER)
    if not _has_column('pings', 'from_name'):
        conn.execute('ALTER TABLE pings ADD COLUMN from_name TEXT')
    if not _has_column('pings', 'hops'):
        conn.execute('ALTER TABLE pings ADD COLUMN hops INTEGER')
    conn.commit()

    # Ensure new column in chistes: chiste_id
    if not _has_column('chistes', 'chiste_id'):
        conn.execute('ALTER TABLE chistes ADD COLUMN chiste_id INTEGER NULL')
        conn.commit()

    # Ensure new column in aemet: message
    if not _has_column('aemet', 'message'):
        conn.execute('ALTER TABLE aemet ADD COLUMN message TEXT NULL')
        conn.commit()

    # Ensure new column in nodes: role, battery, voltage
    if not _has_column('nodes', 'role'):
        conn.execute('ALTER TABLE nodes ADD COLUMN role INTEGER NULL')
        conn.commit()
    if not _has_column('nodes', 'battery'):
        conn.execute('ALTER TABLE nodes ADD COLUMN battery INTEGER NULL')
        conn.commit()
    if not _has_column('nodes', 'voltage'):
        conn.execute('ALTER TABLE nodes ADD COLUMN voltage REAL NULL')
        conn.commit()
    if not _has_column('nodes', 'created_at'):
        conn.execute('ALTER TABLE nodes ADD COLUMN created_at TEXT NULL')
        conn.execute('UPDATE nodes SET created_at = updated_at WHERE created_at IS NULL')
        conn.commit()
    if not _has_column('nodes', 'traces_detected'):
        conn.execute('ALTER TABLE nodes ADD COLUMN traces_detected INTEGER NOT NULL DEFAULT 0')
        conn.commit()
    if not _has_column('nodes', 'power_ina1'):
        conn.execute('ALTER TABLE nodes ADD COLUMN power_ina1 REAL NULL')
        conn.commit()
    if not _has_column('nodes', 'power_ina2'):
        conn.execute('ALTER TABLE nodes ADD COLUMN power_ina2 REAL NULL')
        conn.commit()
    if not _has_column('nodes', 'power_ina3'):
        conn.execute('ALTER TABLE nodes ADD COLUMN power_ina3 REAL NULL')
        conn.commit()
    if not _has_column('nodes', 'channel_util'):
        conn.execute('ALTER TABLE nodes ADD COLUMN channel_util REAL NULL')
        conn.commit()
    if not _has_column('nodes', 'air_util_tx'):
        conn.execute('ALTER TABLE nodes ADD COLUMN air_util_tx REAL NULL')
        conn.commit()
    if not _has_column('nodes', 'is_watched'):
        conn.execute('ALTER TABLE nodes ADD COLUMN is_watched INTEGER NOT NULL DEFAULT 0')
        conn.commit()
    if not _has_column('nodes', 'telemetry_count'):
        conn.execute('ALTER TABLE nodes ADD COLUMN telemetry_count INTEGER NOT NULL DEFAULT 0')
        conn.commit()
    if not _has_column('nodes', 'is_captured'):
        conn.execute('ALTER TABLE nodes ADD COLUMN is_captured INTEGER NOT NULL DEFAULT 0')
        conn.commit()
    if not _has_column('nodes', 'capture_criteria'):
        conn.execute('ALTER TABLE nodes ADD COLUMN capture_criteria TEXT NULL')
        conn.commit()
    if not _has_column('captured_packets', 'note'):
        conn.execute('ALTER TABLE captured_packets ADD COLUMN note TEXT NULL')
        conn.commit()

    # Create indexes if not exist
    cur.execute('CREATE INDEX IF NOT EXISTS idx_nodes_is_watched ON nodes(is_watched)')
    cur.execute('CREATE INDEX IF NOT EXISTS idx_nodes_is_captured ON nodes(is_captured)')
    cur.execute('CREATE INDEX IF NOT EXISTS idx_chistes_need_upload ON chistes(need_upload)')
    cur.execute('CREATE INDEX IF NOT EXISTS idx_chistes_need_approve ON chistes(need_approve)')
    cur.execute('CREATE UNIQUE INDEX IF NOT EXISTS idx_chistes_chiste_id ON chistes(chiste_id)')
    cur.execute('CREATE INDEX IF NOT EXISTS idx_nodes_role ON nodes(role)')
    cur.execute('CREATE INDEX IF NOT EXISTS idx_commands_sent_created ON commands_sent(created_at, node_id)')
    # Índices para optimizar cola y consultas de traces
    cur.execute('CREATE INDEX IF NOT EXISTS idx_traces_status_created ON traces(status, created_at)')
    cur.execute('CREATE INDEX IF NOT EXISTS idx_traces_to_updated ON traces("to", updated_at)')
    
    # Limpieza de registros corruptos/vacíos y normalización de textos
    conn.execute("DELETE FROM nodes WHERE node_id IS NULL OR trim(node_id) = '' OR node_id IN ('None', 'null', 'Desconocido')")
    conn.execute("DELETE FROM commands_sent WHERE node_id IS NULL OR trim(node_id) = '' OR command IS NULL OR trim(command) IN ('', '/', '!')")
    conn.execute("UPDATE auto_reported_nodes SET reason_desc = REPLACE(reason_desc, ' (máx recomendado 3-5)', '') WHERE reason_desc LIKE '%(máx recomendado%'")
    
    # Sincronización de last_heard para nodos existentes:
    # 1. Si last_heard es NULL, poblar a partir de updated_at
    # 2. Si auto_reported_nodes tiene un last_detected_at más reciente, sincronizarlo
    if _has_column('nodes', 'last_heard'):
        conn.execute("UPDATE nodes SET last_heard = strftime('%s', updated_at) WHERE last_heard IS NULL AND updated_at IS NOT NULL")
        conn.execute(
            """
            UPDATE nodes
            SET last_heard = strftime('%s', (
                SELECT MAX(last_detected_at)
                FROM auto_reported_nodes
                WHERE auto_reported_nodes.node_id = nodes.node_id
            )),
            updated_at = (
                SELECT MAX(last_detected_at)
                FROM auto_reported_nodes
                WHERE auto_reported_nodes.node_id = nodes.node_id
            )
            WHERE node_id IN (SELECT node_id FROM auto_reported_nodes)
              AND (
                  last_heard IS NULL 
                  OR last_heard < strftime('%s', (
                      SELECT MAX(last_detected_at)
                      FROM auto_reported_nodes
                      WHERE auto_reported_nodes.node_id = nodes.node_id
                  ))
              )
            """
        )
    conn.commit()

    # Migración idempotente para adaptar la tabla traces existente
    # - Añadir columnas status, created_at, updated_at si faltan
    # - Permitir NULL en "from" y data_raw (si antes eran NOT NULL -> rebuild)
    info_rows = conn.execute('PRAGMA table_info(traces)').fetchall()
    colnames = [r[1] for r in info_rows]

    needs_rebuild = False
    if 'status' not in colnames or 'created_at' not in colnames or 'updated_at' not in colnames:
        needs_rebuild = True
    else:
        cols = {r[1]: r for r in info_rows}
        # r[3] -> notnull flag (1 si NOT NULL)
        if ('from' in cols and cols['from'][3] == 1) or ('data_raw' in cols and cols['data_raw'][3] == 1):
            needs_rebuild = True

    if needs_rebuild:
        cur.executescript(
            """
            BEGIN TRANSACTION;
            CREATE TABLE IF NOT EXISTS traces_new (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                "from" TEXT NULL,
                "to" TEXT NOT NULL,
                data_raw TEXT NULL,
                status TEXT NULL,
                created_at TEXT NULL,
                updated_at TEXT NULL,
                hops INTEGER NULL,
                hops_back INTEGER NULL,
                to_name TEXT NULL,
                to_name_short TEXT NULL,
                hop1_id TEXT NULL, hop1_name TEXT NULL, hop1_name_short TEXT NULL, hop1_snr REAL NULL, hop1_rssi REAL NULL,
                hop2_id TEXT NULL, hop2_name TEXT NULL, hop2_name_short TEXT NULL, hop2_snr REAL NULL, hop2_rssi REAL NULL,
                hop3_id TEXT NULL, hop3_name TEXT NULL, hop3_name_short TEXT NULL, hop3_snr REAL NULL, hop3_rssi REAL NULL,
                hop4_id TEXT NULL, hop4_name TEXT NULL, hop4_name_short TEXT NULL, hop4_snr REAL NULL, hop4_rssi REAL NULL,
                hop5_id TEXT NULL, hop5_name TEXT NULL, hop5_name_short TEXT NULL, hop5_snr REAL NULL, hop5_rssi REAL NULL,
                hop6_id TEXT NULL, hop6_name TEXT NULL, hop6_name_short TEXT NULL, hop6_snr REAL NULL, hop6_rssi REAL NULL,
                hop7_id TEXT NULL, hop7_name TEXT NULL, hop7_name_short TEXT NULL, hop7_snr REAL NULL, hop7_rssi REAL NULL,
                hop_return1_id TEXT NULL, hop_return1_name TEXT NULL, hop_return1_name_short TEXT NULL, hop_return1_snr REAL NULL, hop_return1_rssi REAL NULL,
                hop_return2_id TEXT NULL, hop_return2_name TEXT NULL, hop_return2_name_short TEXT NULL, hop_return2_snr REAL NULL, hop_return2_rssi REAL NULL,
                hop_return3_id TEXT NULL, hop_return3_name TEXT NULL, hop_return3_name_short TEXT NULL, hop_return3_snr REAL NULL, hop_return3_rssi REAL NULL,
                hop_return4_id TEXT NULL, hop_return4_name TEXT NULL, hop_return4_name_short TEXT NULL, hop_return4_snr REAL NULL, hop_return4_rssi REAL NULL,
                hop_return5_id TEXT NULL, hop_return5_name TEXT NULL, hop_return5_name_short TEXT NULL, hop_return5_snr REAL NULL, hop_return5_rssi REAL NULL,
                hop_return6_id TEXT NULL, hop_return6_name TEXT NULL, hop_return6_name_short TEXT NULL, hop_return6_snr REAL NULL, hop_return6_rssi REAL NULL,
                hop_return7_id TEXT NULL, hop_return7_name TEXT NULL, hop_return7_name_short TEXT NULL, hop_return7_snr REAL NULL, hop_return7_rssi REAL NULL
            );
            INSERT INTO traces_new (id, "from", "to", data_raw)
            SELECT id, "from", "to", data_raw FROM traces;
            DROP TABLE traces;
            ALTER TABLE traces_new RENAME TO traces;
            COMMIT;
            """
        )
        cur.execute('CREATE INDEX IF NOT EXISTS idx_traces_status_created ON traces(status, created_at)')
        cur.execute('CREATE INDEX IF NOT EXISTS idx_traces_to_updated ON traces("to", updated_at)')
        conn.commit()

    # Asegurar columnas de enriquecimiento en traces (idempotente, para BDs existentes sin rebuild)
    enrichment_cols = [
        'hops', 'hops_back', 'to_name', 'to_name_short',
    ] + [
        f'hop{i}_id' for i in range(1, 8)
    ] + [
        f'hop{i}_name' for i in range(1, 8)
    ] + [
        f'hop{i}_name_short' for i in range(1, 8)
    ] + [
        f'hop{i}_snr' for i in range(1, 8)
    ] + [
        f'hop{i}_rssi' for i in range(1, 8)
    ] + [
        f'hop_return{i}_id' for i in range(1, 8)
    ] + [
        f'hop_return{i}_name' for i in range(1, 8)
    ] + [
        f'hop_return{i}_name_short' for i in range(1, 8)
    ] + [
        f'hop_return{i}_snr' for i in range(1, 8)
    ] + [
        f'hop_return{i}_rssi' for i in range(1, 8)
    ]

    for col in enrichment_cols:
        if not _has_column('traces', col):
            # Tipos según sufijo
            if col.endswith('_snr') or col.endswith('_rssi'):
                conn.execute(f'ALTER TABLE traces ADD COLUMN {col} REAL NULL')
            else:
                conn.execute(f'ALTER TABLE traces ADD COLUMN {col} TEXT NULL')
    conn.commit()

    # Purgar nodos descartados configurados en env.DISCARDED_NODES
    try:
        from functions import get_discarded_nodes_config
        discarded = get_discarded_nodes_config()
        if discarded:
            for item in discarded:
                val = str(item).strip()
                if val:
                    conn.execute(
                        "DELETE FROM nodes WHERE UPPER(short_name) = UPPER(?) OR UPPER(name) = UPPER(?) OR UPPER(node_id) = UPPER(?)",
                        (val, val, val),
                    )
                    conn.execute(
                        "DELETE FROM auto_reported_nodes WHERE UPPER(short_name) = UPPER(?) OR UPPER(name) = UPPER(?) OR UPPER(node_id) = UPPER(?)",
                        (val, val, val),
                    )
                    conn.execute(
                        "DELETE FROM pings WHERE UPPER(from_name) = UPPER(?) OR UPPER(\"from\") = UPPER(?)",
                        (val, val),
                    )
            conn.commit()
    except Exception:
        pass

    # Migración idempotente de fechas naive locales históricas a UTC estricto con sufijo Z
    _migrate_timestamps_to_utc(conn)


def _migrate_timestamps_to_utc(conn: sqlite3.Connection) -> None:
    """Convierte timestamps existentes almacenados en hora local naive a UTC ISO 8601 (con sufijo Z).

    También recalcula nodes.last_heard como epoch UTC entero en segundos.
    Es completamente idempotente: solo afecta a registros que no terminen en 'Z' ni contengan offset.
    """
    from datetime import datetime, timezone
    from zoneinfo import ZoneInfo

    madrid_tz = ZoneInfo("Europe/Madrid")

    def _convert_val(val: str | None) -> str | None:
        if not val or not isinstance(val, str):
            return val
        s = val.strip()
        if not s:
            return s
        if s.endswith("Z") or "+" in s or (len(s) > 10 and "-" in s[10:]):
            return s
        try:
            dt = datetime.fromisoformat(s)
            if dt.tzinfo is None:
                dt = dt.replace(tzinfo=madrid_tz)
            dt_utc = dt.astimezone(timezone.utc)
            return dt_utc.strftime("%Y-%m-%dT%H:%M:%SZ")
        except Exception:
            return s

    targets = [
        ("traces", ["created_at", "updated_at"]),
        ("nodes", ["created_at", "updated_at"]),
        ("tasks_control", ["last_run_at"]),
        ("aemet_alertas", ["created_at", "published_at"]),
        ("aemet_weather", ["created_at"]),
        ("aemet_maritime", ["created_at"]),
        ("aemet_forecast_daily", ["created_at"]),
        ("aemet_forecast_hourly", ["created_at"]),
        ("aemet_observation", ["created_at"]),
        ("tides", ["created_at"]),
        ("maremotos", ["created_at"]),
        ("encuestas", ["created_at", "ends_at", "closed_at"]),
        ("encuesta_votos", ["created_at", "updated_at"]),
        ("outbox", ["created_at", "sent_at"]),
        ("scheduled_messages", ["start_at", "last_sent_at", "next_run_at", "created_at"]),
        ("blocked_nodes", ["created_at", "expires_at"]),
        ("abuse_logs", ["created_at"]),
        ("auto_reported_nodes", ["first_detected_at", "last_detected_at", "updated_at"]),
        ("commands_sent", ["created_at"]),
        ("queue", ["start_at", "end_at", "send_at"]),
    ]

    cur = conn.cursor()
    for table, cols in targets:
        cur.execute("SELECT name FROM sqlite_master WHERE type='table' AND name=?", (table,))
        if not cur.fetchone():
            continue

        cur.execute(f"PRAGMA table_info({table})")
        existing_cols = {row[1] for row in cur.fetchall()}

        for col in cols:
            if col not in existing_cols:
                continue
            cur.execute(
                f"SELECT rowid, {col} FROM {table} WHERE {col} IS NOT NULL AND {col} NOT LIKE '%Z' AND {col} NOT LIKE '%+%' AND {col} != ''"
            )
            rows = cur.fetchall()
            for rowid, old_val in rows:
                new_val = _convert_val(old_val)
                if new_val != old_val:
                    cur.execute(f"UPDATE {table} SET {col} = ? WHERE rowid = ?", (new_val, rowid))

    # Sincronizar y corregir last_heard en nodes:
    # 1. Si last_heard es NULL o 0, poblar desde updated_at ya en UTC.
    # 2. Si last_heard es mayor que updated_at (anomalía originada por la antigua interpretación
    #    de strings naive en hora local como UTC en SQLite), corregirlo fijándolo al epoch UTC de updated_at.
    try:
        conn.execute("""
            UPDATE nodes
            SET last_heard = CAST(strftime('%s', updated_at) AS INTEGER)
            WHERE updated_at IS NOT NULL 
              AND updated_at LIKE '%Z'
              AND (
                  last_heard IS NULL 
                  OR last_heard = 0 
                  OR last_heard > CAST(strftime('%s', updated_at) AS INTEGER)
              )
        """)
    except Exception:
        pass

    # Limpieza de tareas efímeras huérfanas en tasks_control con fechas dinámicas
    try:
        conn.execute("""
            DELETE FROM tasks_control 
            WHERE name LIKE 'maritime_attempt_%' 
               OR name LIKE 'maritime_success_%' 
               OR name LIKE 'bulletin_%' 
               OR name LIKE 'aemet_key_warn_%'
        """)
    except Exception:
        pass

    conn.commit()



def ensure_database(db_path: Optional[str | Path] = None) -> Path:
    """Asegura que la BD existe y aplica el esquema (idempotente)."""
    target = Path(db_path) if db_path else DATABASE_FILE
    if not target.exists():
        target.parent.mkdir(parents=True, exist_ok=True)
        # Crear archivo vacío primero
        with sqlite3.connect(target):
            pass

    # Siempre aplicar esquema para asegurar tablas nuevas
    with sqlite3.connect(target) as conn:
        _execute_schema(conn)

    return target


if __name__ == "__main__":
    path = ensure_database()
    print(f"Base de datos lista en: {path}")
