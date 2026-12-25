/**
 * Meshassistant · Dashboard Web 100% Offline
 * Lógica en JavaScript Vanilla para interacción WebSocket e IPC
 */

class MeshDashboard {
  constructor() {
    this.ws = null;
    this.reconnectTimer = null;
    this.syncInterval = null;
    this.nodesMap = new Map();
    this.messages = [];
    this.channels = {};
    this.currentChannelFilter = "all";
    this.currentNodeFilter = "all";
    this.currentRoleFilter = "all";
    this.currentTimeFilter = "all";
    this.sortField = "is_favorite";
    this.sortDirection = "desc";
    this.searchQuery = "";
    this.nodesPage = 1;
    this.nodesPageSize = 100;
    this.localNode = null;
    this.auditHours = 24;
    this.auditLimit = 100;
    this.auditOffset = 0;
    this.auditPage = 1;
    this.auditData = null;
    this.auditSearchQuery = "";
    this.scheduledMessages = [];
    this.blockedNodes = [];
    this.abuseLogs = [];
    this.currentWatchSubTab = "fav";

    this.initElements();
    this.bindEvents();
    this.connectWebSocket();
  }

  initElements() {
    // LEDs y Status
    this.ledUart = document.getElementById("led-uart");
    this.lblUart = document.getElementById("lbl-uart");
    this.ledWs = document.getElementById("led-ws");
    this.lblWs = document.getElementById("lbl-ws");
    this.lblLocalNode = document.getElementById("lbl-local-node");
    this.lblChUtil = document.getElementById("lbl-ch-util");
    this.lblAirTx = document.getElementById("lbl-air-tx");

    // Conteo Badges
    this.countMsgs = document.getElementById("count-msgs");
    this.countRouters = document.getElementById("count-routers");
    this.countWatched = document.getElementById("count-watched");
    this.countWatchFav = document.getElementById("count-watch-fav");
    this.countWatchVig = document.getElementById("count-watch-vig");
    this.countNodes = document.getElementById("count-nodes");
    this.countScheds = document.getElementById("count-scheds");
    this.countBlocked = document.getElementById("count-blocked");

    // Vigilancia
    this.watchGrid = document.getElementById("watch-grid");
    this.subtabWatchFav = document.getElementById("subtab-watch-fav");
    this.subtabWatchVig = document.getElementById("subtab-watch-vig");
    this.btnRefreshWatch = document.getElementById("btn-refresh-watch");

    // Footer Telemetría Hardware (Módulo 05)
    this.ftCpuTemp = document.getElementById("ft-cpu-temp");
    this.ftLoad = document.getElementById("ft-load");
    this.ftRam = document.getElementById("ft-ram");
    this.ftDisk = document.getElementById("ft-disk");
    this.ftUptime = document.getElementById("ft-uptime");
    this.ftUart = document.getElementById("ft-uart");

    // Contenedores
    this.chatFeed = document.getElementById("chat-feed");
    this.chatForm = document.getElementById("chat-form");
    this.chatText = document.getElementById("chat-text");
    this.chatDest = document.getElementById("chat-dest");
    this.routersGrid = document.getElementById("routers-grid");
    this.nodesTbody = document.getElementById("nodes-tbody");
    this.lblNodesCountInfo = document.getElementById("lbl-nodes-count-info");
    this.lblNodesPage = document.getElementById("lbl-nodes-page");
    this.btnNodesPrev = document.getElementById("btn-nodes-prev");
    this.btnNodesNext = document.getElementById("btn-nodes-next");
    this.nodesPageSizeSelect = document.getElementById("nodes-page-size");
    this.tracesGrid = document.getElementById("traces-grid");
    this.pollsContainer = document.getElementById("polls-container");
    this.weatherContent = document.getElementById("weather-content");
    this.weatherProvince = document.getElementById("weather-province");
    this.toastContainer = document.getElementById("toast-container");

    // Elementos de Programación (Módulo 04)
    this.btnToggleSchedForm = document.getElementById("btn-toggle-sched-form");
    this.btnCloseSchedForm = document.getElementById("btn-close-sched-form");
    this.btnCancelSched = document.getElementById("btn-cancel-sched");
    this.schedFormCard = document.getElementById("sched-form-card");
    this.schedFormTitle = document.getElementById("sched-form-title");
    this.btnSubmitSched = document.getElementById("btn-submit-sched");
    this.formCreateSched = document.getElementById("form-create-sched");
    this.schedEditId = document.getElementById("sched-edit-id");
    this.schedMsgText = document.getElementById("sched-msg-text");
    this.schedMsgCharcount = document.getElementById("sched-msg-charcount");
    this.schedMsgPartscount = document.getElementById("sched-msg-partscount");
    this.schedChAll = document.getElementById("sched-ch-all");
    this.schedPeriodType = document.getElementById("sched-period-type");
    this.schedPeriodVal = document.getElementById("sched-period-val");
    this.schedStartAt = document.getElementById("sched-start-at");
    this.schedValWrap = document.getElementById("sched-val-wrap");
    this.schedulesTbody = document.getElementById("schedules-tbody");

    // Elementos de Seguridad y Bloqueos (Módulo 06)
    this.formManualBlock = document.getElementById("form-manual-block");
    this.blockNodeId = document.getElementById("block-node-id");
    this.blockReason = document.getElementById("block-reason");
    this.blockDuration = document.getElementById("block-duration");
    this.btnRefreshSecurity = document.getElementById("btn-refresh-security");
    this.btnResetSecurityStats = document.getElementById("btn-reset-security-stats");
    this.blockedNodesTbody = document.getElementById("blocked-nodes-tbody");
    this.abuseLogsTbody = document.getElementById("abuse-logs-tbody");
    this.autoReportedTbody = document.getElementById("auto-reported-tbody");
    this.filterAutoreportReason = document.getElementById("filter-autoreport-reason");
    this.countReportedBadge = document.getElementById("count-reported-badge");

    // Elementos de Auditoría
    this.auditTotalCmds = document.getElementById("audit-total-cmds");
    this.auditTotalPeriod = document.getElementById("audit-total-period");
    this.auditUniqueNodes = document.getElementById("audit-unique-nodes");
    this.auditTopCommand = document.getElementById("audit-top-command");
    this.auditTopCommandCount = document.getElementById("audit-top-command-count");
    this.auditTopUser = document.getElementById("audit-top-user");
    this.auditTopUserCount = document.getElementById("audit-top-user-count");
    this.auditRankingTbody = document.getElementById("audit-ranking-tbody");
    this.auditLogsTbody = document.getElementById("audit-logs-tbody");
    this.auditLogsSearch = document.getElementById("audit-logs-search");
    this.btnAuditPrev = document.getElementById("btn-audit-prev");
    this.btnAuditNext = document.getElementById("btn-audit-next");
    this.lblAuditPage = document.getElementById("lbl-audit-page");

    // Elementos de la Guía de Comandos
    this.commandsContainer = document.getElementById("commands-container");
    this.commandsSearchInput = document.getElementById("commands-search-input");

    // Elementos de Encuestas (Pestaña 5)
    this.pollsList = document.getElementById("polls-list");
    this.countPolls = document.getElementById("count-polls");
    this.formCreatePoll = document.getElementById("form-create-poll");
    this.btnRefreshPolls = document.getElementById("btn-refresh-polls");
    this.btnAddPollOption = document.getElementById("btn-add-poll-option");
    this.pollOptionsContainer = document.getElementById("poll-options-container");
    this.pollDurationMode = document.getElementById("poll-duration-mode");
    this.pollDaysGroup = document.getElementById("poll-days-group");
    this.pollDatesGroup = document.getElementById("poll-dates-group");
    this.currentPollFilter = "all";
    this.pollsData = [];

    // Modal de Recordatorio de Encuesta
    this.modalPollReminder = document.getElementById("modal-poll-reminder");
    this.formPollReminder = document.getElementById("form-poll-reminder");
    this.reminderPollId = document.getElementById("reminder-poll-id");
    this.reminderPreviewText = document.getElementById("reminder-preview-text");
    this.reminderChannelsGroup = document.getElementById("reminder-channels-group");
    this.reminderFrequency = document.getElementById("reminder-frequency");
    this.btnCloseReminderModal = document.getElementById("btn-close-reminder-modal");
    this.btnCancelReminder = document.getElementById("btn-cancel-reminder");

    // Elementos de Clima & AEMET (Pestaña 6)
    this.btnRefreshWeather = document.getElementById("btn-refresh-weather");
    this.tidesContent = document.getElementById("tides-content");
    this.tidesBadge = document.getElementById("tides-badge");
    this.moonContent = document.getElementById("moon-content");
    this.moonBadge = document.getElementById("moon-badge");
    this.sunContent = document.getElementById("sun-content");
    this.sunBadge = document.getElementById("sun-badge");
    this.tsunamiContent = document.getElementById("tsunami-content");
    this.tsunamiBadge = document.getElementById("tsunami-badge");
    this.weatherHourlyContent = document.getElementById("weather-hourly-content");
    this.weatherHourlyCity = document.getElementById("weather-hourly-city");
    this.weatherLocationsContainer = document.getElementById("weather-locations-container");
    this.weatherAlertsContent = document.getElementById("weather-alerts-content");
    this.weatherAlertsCount = document.getElementById("weather-alerts-count");
    this.weatherEarthquakesContent = document.getElementById("weather-earthquakes-content");
    this.weatherEarthquakesCount = document.getElementById("weather-earthquakes-count");

    // Elementos de Captura de Paquetes (Sniffer)
    this.btnRefreshCaptures = document.getElementById("btn-refresh-captures");
    this.btnToggleCaptureForm = document.getElementById("btn-toggle-capture-form");
    this.btnClearCaptures = document.getElementById("btn-clear-captures");
    this.cardCaptureForm = document.getElementById("card-capture-form");
    this.formCaptureRule = document.getElementById("form-capture-rule");
    this.captureInputTo = document.getElementById("capture-input-to");
    this.captureInputFrom = document.getElementById("capture-input-from");
    this.captureSelectChannel = document.getElementById("capture-select-channel");
    this.capturePayloadMode = document.getElementById("capture-payload-mode");
    this.capturePayloadNote = document.getElementById("capture-payload-note");
    this.captureCheckEncrypted = document.getElementById("capture-check-encrypted");
    this.captureInputName = document.getElementById("capture-input-name");
    this.btnCancelCaptureForm = document.getElementById("btn-cancel-capture-form");
    this.captureNodesDatalist = document.getElementById("capture-nodes-datalist");
    this.captureRulesContainer = document.getElementById("capture-rules-container");
    this.badgeRulesCount = document.getElementById("badge-rules-count");
    this.badgeCapturedTotal = document.getElementById("badge-captured-total");
    this.countCaptured = document.getElementById("count-captured");
    this.filterCapturedSearch = document.getElementById("filter-captured-search");
    this.filterCapturedType = document.getElementById("filter-captured-type");
    this.tbodyCapturedPackets = document.getElementById("tbody-captured-packets");

    this.captureRuleId = document.getElementById("capture-rule-id");
    this.captureFormTitle = document.getElementById("capture-form-title");
    this.btnSaveCaptureRule = document.getElementById("btn-save-capture-rule");

    // Modal de Inspección de Paquete
    this.modalPacketInspect = document.getElementById("modal-packet-inspect");
    this.btnCloseInspectModal = document.getElementById("btn-close-inspect-modal");
    this.btnCloseInspectModalBottom = document.getElementById("btn-close-inspect-modal-bottom");
    this.btnCopyInspectHex = document.getElementById("btn-copy-inspect-hex");
    this.btnEditNoteFromInspect = document.getElementById("btn-edit-note-from-inspect");
    this.btnAddNoteFromInspectBottom = document.getElementById("btn-add-note-from-inspect-bottom");

    // Modal de Nota de Paquete
    this.modalPacketNote = document.getElementById("modal-packet-note");
    this.formPacketNote = document.getElementById("form-packet-note");
    this.notePacketIdInput = document.getElementById("note-packet-id");
    this.notePacketInfo = document.getElementById("note-packet-info");
    this.noteTextInput = document.getElementById("note-text-input");
    this.btnCloseNoteModal = document.getElementById("btn-close-note-modal");
    this.btnCancelNoteModal = document.getElementById("btn-cancel-note-modal");
    this.btnClearNote = document.getElementById("btn-clear-note");
    // Modal de Confirmación de Eliminación de Paquete
    this.modalPacketDelete = document.getElementById("modal-packet-delete");
    this.deletePacketIdInput = document.getElementById("delete-packet-id");
    this.btnCloseDeletePacketModal = document.getElementById("btn-close-delete-packet-modal");
    this.btnCancelDeletePacket = document.getElementById("btn-cancel-delete-packet");
    this.btnConfirmDeletePacket = document.getElementById("btn-confirm-delete-packet");

    // Dashboard General y Broadcast
    this.btnRefreshDashboard = document.getElementById("btn-refresh-dashboard");
    this.btnBcAnnounceNode = document.getElementById("btn-broadcast-announce-node");
    this.btnBcAnnouncePos = document.getElementById("btn-broadcast-announce-pos");
    this.btnBcReqNode = document.getElementById("btn-broadcast-req-node");
    this.btnBcReqPos = document.getElementById("btn-broadcast-req-pos");
    this.btnBcReqTelem = document.getElementById("btn-broadcast-req-telem");

    this.modalBroadcastConfirm = document.getElementById("modal-broadcast-confirm");
    this.modalBcTitle = document.getElementById("modal-bc-title");
    this.modalBcDesc = document.getElementById("modal-bc-desc");
    this.bcActionTypeInput = document.getElementById("bc-action-type");
    this.bcSelectChannel = document.getElementById("bc-select-channel");
    this.btnCloseBcModal = document.getElementById("btn-close-bc-modal");
    this.btnCancelBcModal = document.getElementById("btn-cancel-bc-modal");
    this.btnConfirmBcAction = document.getElementById("btn-confirm-bc-action");

    this.broadcastCooldowns = {
      announce_nodeinfo: 0,
      announce_position: 0,
      request_nodeinfo: 0,
      request_position: 0,
      request_telemetry: 0,
    };
    this.lastDashboardData = null;
    this.systemTelemetry = null;
    this.channelMetrics = null;

    this.captureRules = [];
    this.capturedPackets = [];
    this.currentInspectedPacket = null;

    // Elementos de la Pestaña Info (Condiciones y Parámetros del Proyecto)
    this.btnRefreshInfo = document.getElementById("btn-refresh-info");
    this.infoSearchInput = document.getElementById("info-search-input");
    this.btnClearInfoSearch = document.getElementById("btn-clear-info-search");
    this.infoTbodyTasks = document.getElementById("info-tbody-tasks");
    this.infoLiveTasksCount = document.getElementById("info-live-tasks-count");
  }

  bindEvents() {
    // Pestañas
    document.querySelectorAll(".tab-btn").forEach(btn => {
      btn.addEventListener("click", () => {
        const tab = btn.dataset.tab;
        this.switchTab(tab);
      });
    });

    // Subpestañas de Vigilancia (Favoritos / Vigilados)
    if (this.subtabWatchFav) {
      this.subtabWatchFav.addEventListener("click", () => {
        this.currentWatchSubTab = "fav";
        this.subtabWatchFav.classList.add("active");
        if (this.subtabWatchVig) this.subtabWatchVig.classList.remove("active");
        this.renderWatchCards();
      });
    }
    if (this.subtabWatchVig) {
      this.subtabWatchVig.addEventListener("click", () => {
        this.currentWatchSubTab = "vig";
        this.subtabWatchVig.classList.add("active");
        if (this.subtabWatchFav) this.subtabWatchFav.classList.remove("active");
        this.renderWatchCards();
      });
    }
    if (this.btnRefreshWatch) {
      this.btnRefreshWatch.addEventListener("click", () => {
        this.sendAction("get_nodes");
      });
    }

    // Búsqueda en Guía de Comandos
    if (this.commandsSearchInput) {
      this.commandsSearchInput.addEventListener("input", (e) => {
        this.renderCommandsGuide(e.target.value);
      });
    }
    this.renderCommandsGuide();

    // Envío de Mensaje Chat
    if (this.chatForm) {
      this.chatForm.addEventListener("submit", (e) => {
        e.preventDefault();
        this.handleSendMessage();
      });
    }

    // Toggle Formulario de Programación
    if (this.btnToggleSchedForm && this.schedFormCard) {
      this.btnToggleSchedForm.addEventListener("click", () => {
        const isHidden = this.schedFormCard.style.display === "none";
        if (isHidden) {
          this.resetScheduleForm();
          this.schedFormCard.style.display = "block";
        } else {
          this.schedFormCard.style.display = "none";
        }
      });
    }
    if (this.btnCloseSchedForm && this.schedFormCard) {
      this.btnCloseSchedForm.addEventListener("click", () => {
        this.resetScheduleForm();
        this.schedFormCard.style.display = "none";
      });
    }
    if (this.btnCancelSched && this.schedFormCard) {
      this.btnCancelSched.addEventListener("click", () => {
        this.resetScheduleForm();
        this.schedFormCard.style.display = "none";
      });
    }

    // Contador de caracteres y cálculo de partes LoRa en mensaje programado
    if (this.schedMsgText) {
      this.schedMsgText.addEventListener("input", (e) => {
        const len = e.target.value.length;
        if (this.schedMsgCharcount) this.schedMsgCharcount.textContent = `${len} / 500 caracteres`;
        if (this.schedMsgPartscount) {
          const parts = Math.max(1, Math.ceil(len / 190));
          this.schedMsgPartscount.textContent = `${parts} ${parts === 1 ? "parte LoRa (~200B)" : "partes LoRa"}`;
          this.schedMsgPartscount.style.color = parts > 3 ? "var(--danger)" : "var(--primary)";
        }
      });
    }

    // Checkbox "Todos los canales"
    if (this.schedChAll) {
      this.schedChAll.addEventListener("change", (e) => {
        const checked = e.target.checked;
        document.querySelectorAll(".sched-ch-item").forEach(cb => {
          cb.checked = checked;
        });
      });
      document.querySelectorAll(".sched-ch-item").forEach(cb => {
        cb.addEventListener("change", () => {
          const allItems = Array.from(document.querySelectorAll(".sched-ch-item"));
          const allChecked = allItems.every(i => i.checked);
          if (this.schedChAll) this.schedChAll.checked = allChecked;
        });
      });
    }

    // Periodicidad select
    if (this.schedPeriodType && this.schedValWrap) {
      this.schedPeriodType.addEventListener("change", (e) => {
        const val = e.target.value;
        this.schedValWrap.style.display = val === "once" ? "none" : "block";
      });
    }

    // Envío de Formulario de Programación
    if (this.formCreateSched) {
      this.formCreateSched.addEventListener("submit", (e) => {
        e.preventDefault();
        this.handleCreateSchedule();
      });
    }

    // Chips de inserción rápida de comandos dinámicos
    document.querySelectorAll(".chip-cmd").forEach(chip => {
      chip.addEventListener("click", () => {
        const cmd = chip.getAttribute("data-cmd");
        if (this.schedMsgText && cmd) {
          this.schedMsgText.value = cmd;
          this.schedMsgText.dispatchEvent(new Event("input"));
          this.schedMsgText.focus();
        }
      });
    });

    // Formulario de Bloqueo Manual
    if (this.formManualBlock) {
      this.formManualBlock.addEventListener("submit", (e) => {
        e.preventDefault();
        this.handleManualBlock();
      });
    }

    // Botón refrescar seguridad
    if (this.btnRefreshSecurity) {
      this.btnRefreshSecurity.addEventListener("click", () => {
        this.loadSecurityData();
        this.showToast("Listas de seguridad actualizadas");
      });
    }

    // Botón reiniciar estadísticas de seguridad
    if (this.btnResetSecurityStats) {
      this.btnResetSecurityStats.addEventListener("click", () => {
        const ok = confirm(
          "⚠️ ATENCIÓN: ¿Deseas reiniciar por completo todas las estadísticas y registros de seguridad?\n\n" +
          "Esta acción eliminará el histórico de alertas de la malla (telemetrías excesivas, exceso de saltos, traceroutes rápidos y registros de abusos).\n\n" +
          "Los bloqueos activos y los nodos de la red NO se eliminarán."
        );
        if (ok) {
          this.sendAction("reset_security_stats", {});
        }
      });
    }

    // Filtro por motivo en Nodos Auto-reportados
    if (this.filterAutoreportReason) {
      this.filterAutoreportReason.addEventListener("change", () => {
        this.renderAutoReportedNodes();
        this.loadAutoReportedNodes();
      });
    }

    // Búsqueda de Nodos
    const searchInput = document.getElementById("nodes-search");
    if (searchInput) {
      searchInput.addEventListener("input", (e) => {
        this.searchQuery = e.target.value.toLowerCase().trim();
        this.nodesPage = 1;
        this.renderNodesTable();
      });
    }

    // Filtro por Rol en Nodos
    const roleFilter = document.getElementById("nodes-role-filter");
    if (roleFilter) {
      roleFilter.addEventListener("change", (e) => {
        this.currentRoleFilter = e.target.value;
        this.nodesPage = 1;
        this.renderNodesTable();
      });
    }

    // Filtro por Última Señal en Nodos (1 día / 1 semana / 1 mes / inactivos / todos)
    const timeFilter = document.getElementById("nodes-time-filter");
    if (timeFilter) {
      timeFilter.addEventListener("change", (e) => {
        this.currentTimeFilter = e.target.value;
        this.nodesPage = 1;
        if (this.currentTimeFilter.startsWith("off_")) {
          this.sortField = "last_heard";
          this.sortDirection = "asc"; // Los que llevan más tiempo apagados primero
          this.updateSortHeaders();
        } else if (this.currentTimeFilter !== "all") {
          this.sortField = "last_heard";
          this.sortDirection = "desc"; // Los más recientes primero
          this.updateSortHeaders();
        }
        this.renderNodesTable();
      });
    }

    // Filtro de Nodos (Todos / Batería / Traces / RF / Favs)
    document.querySelectorAll(".filter-nodes").forEach(btn => {
      btn.addEventListener("click", () => {
        document.querySelectorAll(".filter-nodes").forEach(b => b.classList.remove("active"));
        btn.classList.add("active");
        this.currentNodeFilter = btn.dataset.filter;
        this.nodesPage = 1;
        if (this.currentNodeFilter === "battery") {
          this.sortField = "battery";
          this.sortDirection = "asc"; // Mostrar primero las baterías más bajas
          this.updateSortHeaders();
        } else if (this.currentNodeFilter === "traces") {
          this.sortField = "traces_detected";
          this.sortDirection = "desc"; // Mostrar primero los que tienen más traceroutes detectados
          this.updateSortHeaders();
        }
        this.renderNodesTable();
      });
    });

    // Ordenación de columnas de la tabla de Nodos
    document.querySelectorAll(".sort-header").forEach(th => {
      th.addEventListener("click", () => {
        const field = th.dataset.sort;
        if (!field) return;
        if (this.sortField === field) {
          this.sortDirection = this.sortDirection === "asc" ? "desc" : "asc";
        } else {
          this.sortField = field;
          this.sortDirection = (field === "is_favorite" || field === "is_watched" || field === "battery" || field === "snr" || field === "traces_detected" || field === "last_heard" || field === "created_at") ? "desc" : "asc";
        }
        this.nodesPage = 1;
        this.updateSortHeaders();
        this.renderNodesTable();
      });
    });

    // Paginación de Nodos
    if (this.nodesPageSizeSelect) {
      this.nodesPageSizeSelect.addEventListener("change", (e) => {
        this.nodesPageSize = e.target.value === "all" ? "all" : parseInt(e.target.value, 10);
        this.nodesPage = 1;
        this.renderNodesTable();
      });
    }

    if (this.btnNodesPrev) {
      this.btnNodesPrev.addEventListener("click", () => {
        if (this.nodesPage > 1) {
          this.nodesPage--;
          this.renderNodesTable();
        }
      });
    }

    if (this.btnNodesNext) {
      this.btnNodesNext.addEventListener("click", () => {
        this.nodesPage++;
        this.renderNodesTable();
      });
    }

    // Refrescar Routers
    const btnRefreshRouters = document.getElementById("btn-refresh-routers");
    if (btnRefreshRouters) {
      btnRefreshRouters.addEventListener("click", () => {
        this.sendAction("get_snapshot", { include: ["routers"] });
        this.showToast("Solicitando estado actualizado de repetidores...");
      });
    }

    // Formulario de Traceroute Manual
    const formTrace = document.getElementById("form-manual-trace");
    if (formTrace) {
      formTrace.addEventListener("submit", (e) => {
        e.preventDefault();
        const input = document.getElementById("trace-dest-input");
        const dest = input.value.trim();
        if (dest) {
          this.sendAction("request_trace", { dest: dest });
          this.showToast(`Traceroute encolado hacia ${dest}`);
          input.value = "";
        }
      });
    }

    // Filtros de Periodo en Auditoría
    document.querySelectorAll(".filter-audit-period").forEach(btn => {
      btn.addEventListener("click", () => {
        document.querySelectorAll(".filter-audit-period").forEach(b => b.classList.remove("active"));
        btn.classList.add("active");
        const h = btn.dataset.hours;
        this.auditHours = h === "all" ? null : parseInt(h, 10);
        this.auditOffset = 0;
        this.auditPage = 1;
        this.loadAuditData();
      });
    });

    // Buscador en Logs de Auditoría
    if (this.auditLogsSearch) {
      this.auditLogsSearch.addEventListener("input", (e) => {
        this.auditSearchQuery = e.target.value.toLowerCase().trim();
        this.renderAuditLogs();
      });
    }

    // Paginación en Logs de Auditoría
    if (this.btnAuditPrev) {
      this.btnAuditPrev.addEventListener("click", () => {
        if (this.auditOffset >= this.auditLimit) {
          this.auditOffset -= this.auditLimit;
          this.auditPage--;
          this.loadAuditData();
        }
      });
    }

    if (this.btnAuditNext) {
      this.btnAuditNext.addEventListener("click", () => {
        const logs = this.auditData?.recent_logs || [];
        if (logs.length === this.auditLimit) {
          this.auditOffset += this.auditLimit;
          this.auditPage++;
          this.loadAuditData();
        }
      });
    }

    // Eventos de Encuestas (Pestaña 5)
    if (this.btnAddPollOption && this.pollOptionsContainer) {
      this.btnAddPollOption.addEventListener("click", () => {
        const inputs = this.pollOptionsContainer.querySelectorAll(".poll-option-input");
        if (inputs.length >= 5) {
          this.showToast("Máximo 5 opciones permitidas por encuesta", "warning");
          return;
        }
        const optNum = inputs.length + 1;
        const div = document.createElement("div");
        div.style.display = "flex";
        div.style.gap = "6px";
        div.innerHTML = `
          <input type="text" class="input-custom poll-option-input" placeholder="Opción ${optNum}" required style="flex: 1;">
          <button type="button" class="btn-secondary btn-remove-opt" style="padding: 2px 8px; color: var(--danger);">✕</button>
        `;
        div.querySelector(".btn-remove-opt").addEventListener("click", () => div.remove());
        this.pollOptionsContainer.appendChild(div);
      });
    }

    if (this.pollDurationMode) {
      this.pollDurationMode.addEventListener("change", (e) => {
        const isDates = e.target.value === "dates";
        if (this.pollDaysGroup) this.pollDaysGroup.style.display = isDates ? "none" : "block";
        if (this.pollDatesGroup) this.pollDatesGroup.style.display = isDates ? "grid" : "none";
      });
    }

    if (this.formCreatePoll) {
      this.formCreatePoll.addEventListener("submit", (e) => {
        e.preventDefault();
        const question = (document.getElementById("poll-input-question")?.value || "").trim();
        const optionInputs = Array.from(document.querySelectorAll(".poll-option-input"));
        const options = optionInputs.map(i => i.value.trim()).filter(Boolean);

        if (!question || options.length < 2) {
          this.showToast("Introduce una pregunta y al menos 2 opciones", "warning");
          return;
        }

        const isDates = this.pollDurationMode?.value === "dates";
        const days = parseInt(document.getElementById("poll-input-days")?.value || "7", 10);
        const startVal = document.getElementById("poll-input-start")?.value;
        const endVal = document.getElementById("poll-input-end")?.value;

        const publishChs = Array.from(document.querySelectorAll("input[name='poll_channel']:checked")).map(c => parseInt(c.value, 10));

        this.sendAction("create_poll", {
          question: question,
          options: options,
          days: days,
          starts_at: isDates && startVal ? new Date(startVal).toISOString() : null,
          ends_at: isDates && endVal ? new Date(endVal).toISOString() : null,
          publish_channels: publishChs,
        });
      });
    }

    if (this.btnRefreshPolls) {
      this.btnRefreshPolls.addEventListener("click", () => {
        this.loadPolls();
        this.showToast("Actualizando encuestas...");
      });
    }

    document.querySelectorAll(".filter-poll-status").forEach(btn => {
      btn.addEventListener("click", () => {
        document.querySelectorAll(".filter-poll-status").forEach(b => b.classList.remove("active"));
        btn.classList.add("active");
        this.currentPollFilter = btn.dataset.filter;
        this.renderPolls(this.pollsData);
      });
    });

    // Modal de Recordatorio de Encuesta
    if (this.btnCloseReminderModal && this.modalPollReminder) {
      this.btnCloseReminderModal.addEventListener("click", () => {
        this.modalPollReminder.style.display = "none";
      });
    }
    if (this.btnCancelReminder && this.modalPollReminder) {
      this.btnCancelReminder.addEventListener("click", () => {
        this.modalPollReminder.style.display = "none";
      });
    }
    if (this.modalPollReminder) {
      this.modalPollReminder.addEventListener("click", (e) => {
        if (e.target === this.modalPollReminder) {
          this.modalPollReminder.style.display = "none";
        }
      });
      document.addEventListener("keydown", (e) => {
        if (e.key === "Escape" && this.modalPollReminder && this.modalPollReminder.style.display !== "none") {
          this.modalPollReminder.style.display = "none";
        }
      });
    }
    if (this.formPollReminder) {
      this.formPollReminder.addEventListener("submit", (e) => {
        e.preventDefault();
        const pollId = parseInt(this.reminderPollId?.value, 10);
        if (!pollId) return;

        const chBoxes = Array.from(document.querySelectorAll("input[name='reminder_ch']:checked"));
        const channels = chBoxes.map(cb => parseInt(cb.value, 10));
        if (channels.length === 0) {
          this.showToast("Selecciona al menos un canal para el recordatorio", "warning");
          return;
        }

        const freq = this.reminderFrequency?.value || "once";
        this.sendAction("publish_poll_reminder", {
          poll_id: pollId,
          channels: channels,
          frequency: freq,
        });
      });
    }

    // Eventos de Clima (Pestaña 6)
    if (this.btnRefreshWeather) {
      this.btnRefreshWeather.addEventListener("click", () => {
        this.loadWeather();
        this.showToast("Actualizando predicción meteorológica...");
      });
    }

    // Eventos de Captura de Paquetes (Pestaña 10)
    this.initCaptureListeners();

    // Eventos de Dashboard Principal
    this.initDashboardListeners();

    // Eventos de Pestaña Info
    this.initInfoListeners();
  }

  updateSortHeaders() {
    document.querySelectorAll(".sort-header").forEach(th => {
      const arrow = th.querySelector(".sort-arrow");
      if (!arrow) return;
      if (th.dataset.sort === this.sortField) {
        arrow.textContent = this.sortDirection === "asc" ? "▲" : "▼";
        th.style.color = "var(--primary)";
      } else {
        arrow.textContent = "↕";
        th.style.color = "";
      }
    });
  }

  switchTab(tabName) {
    document.querySelectorAll(".tab-btn").forEach(b => b.classList.remove("active"));
    document.querySelectorAll(".tab-pane").forEach(p => p.classList.remove("active"));

    const activeBtn = document.querySelector(`.tab-btn[data-tab="${tabName}"]`);
    const activePane = document.getElementById(`pane-${tabName}`);
    if (activeBtn) activeBtn.classList.add("active");
    if (activePane) activePane.classList.add("active");

    if (tabName === "dashboard") {
      this.loadDashboardData();
    } else if (tabName === "audit") {
      this.loadAuditData();
    } else if (tabName === "schedules") {
      this.loadSchedules();
    } else if (tabName === "security") {
      this.loadSecurityData();
    } else if (tabName === "polls") {
      this.loadPolls();
    } else if (tabName === "weather") {
      this.loadWeather();
    } else if (tabName === "watch") {
      this.renderWatchCards();
    } else if (tabName === "capture") {
      this.loadCaptureData();
    } else if (tabName === "info") {
      this.loadProjectInfo();
    }
  }

  loadPolls() {
    this.sendAction("get_polls");
  }

  loadWeather() {
    this.sendAction("get_weather_full");
  }

  loadAuditData() {
    this.sendAction("get_commands_audit", {
      hours: this.auditHours,
      limit: this.auditLimit,
      offset: this.auditOffset
    });
  }

  loadSchedules() {
    this.sendAction("get_scheduled_messages");
  }

  loadSecurityData() {
    this.loadAutoReportedNodes();
    this.sendAction("get_blocked_nodes");
    this.sendAction("get_abuse_logs");
  }

  // ==========================================================================
  // Conexión WebSocket & Reconexión
  // ==========================================================================
  connectWebSocket() {
    if (this.reconnectTimer) {
      clearTimeout(this.reconnectTimer);
      this.reconnectTimer = null;
    }

    const protocol = window.location.protocol === "https:" ? "wss:" : "ws:";
    const host = window.location.host || "127.0.0.1:8680";
    const wsUrl = `${protocol}//${host}`;

    this.setWsStatus(false, "Conectando...");

    try {
      this.ws = new WebSocket(wsUrl);

      this.ws.onopen = () => {
        console.log("[Mesh WS] Conectado exitosamente");
        this.setWsStatus(true, "Conectado");
        this.showToast("Conectado a la pasarela WebSocket");
        // Solicitar snapshot completo inicial
        this.requestFullSnapshot();
        // Sincronización suave cada 20s para estadísticas globales
        if (this.syncInterval) clearInterval(this.syncInterval);
        this.syncInterval = setInterval(() => this.requestFullSnapshot(), 20000);
      };

      this.ws.onmessage = (event) => {
        try {
          const payload = JSON.parse(event.data);
          this.handleIncomingMessage(payload);
        } catch (err) {
          console.error("[WS Parse Error]", err, event.data);
        }
      };

      this.ws.onclose = () => {
        this.setWsStatus(false, "Reconectando en 3s...");
        this.scheduleReconnect();
      };

      this.ws.onerror = () => {
        this.setWsStatus(false, "Error");
        this.ws.close();
      };
    } catch (e) {
      this.setWsStatus(false, "Fallo conexión");
      this.scheduleReconnect();
    }
  }

  scheduleReconnect() {
    if (!this.reconnectTimer) {
      this.reconnectTimer = setTimeout(() => this.connectWebSocket(), 3000);
    }
  }

  setWsStatus(online, text) {
    if (this.ledWs) this.ledWs.className = `led ${online ? "online" : "offline"}`;
    if (this.lblWs) this.lblWs.textContent = text;
  }

  setUartStatus(online, port) {
    if (online === undefined || online === null) return;
    const isOnline = Boolean(online);
    if (this.ledUart) this.ledUart.className = `led ${isOnline ? "online" : "offline"}`;
    if (this.lblUart) this.lblUart.textContent = isOnline ? `Activo (${port || "UART"})` : "Desconectado";
    if (this.ftUart) {
      this.ftUart.textContent = isOnline ? "Conectado" : "Desconectado";
      this.ftUart.style.color = isOnline ? "var(--success)" : "var(--danger)";
    }
  }

  updateTelemetryFooter(telem) {
    if (!telem) return;
    this.systemTelemetry = telem;
    if (this.ftCpuTemp) {
      this.ftCpuTemp.textContent = telem.cpu_temp ? `${Number(telem.cpu_temp).toFixed(1)}°C` : "--°C";
      if (telem.cpu_temp > 70) this.ftCpuTemp.style.color = "var(--danger)";
      else if (telem.cpu_temp > 55) this.ftCpuTemp.style.color = "var(--warning)";
      else this.ftCpuTemp.style.color = "var(--success)";
    }
    if (this.ftLoad) {
      const l1 = telem.load_1m !== undefined ? telem.load_1m : "--";
      const l5 = telem.load_5m !== undefined ? telem.load_5m : "--";
      this.ftLoad.textContent = `${l1} / ${l5}`;
    }
    if (this.ftRam) {
      const used = telem.ram_used_mb !== undefined ? `${telem.ram_used_mb}MB` : "--";
      const pct = telem.ram_percent !== undefined ? `${telem.ram_percent}%` : "--";
      this.ftRam.textContent = `${used} (${pct})`;
    }
    if (this.ftDisk) {
      this.ftDisk.textContent = telem.disk_free_gb !== undefined ? `${Number(telem.disk_free_gb).toFixed(1)} GB libre` : "--";
    }
    if (this.ftUptime) {
      this.ftUptime.textContent = telem.bot_uptime_human || telem.system_uptime_human || "--";
    }
    if (telem.uart_connected !== undefined) {
      this.setUartStatus(telem.uart_connected, telem.serial_port);
    }
  }

  // ==========================================================================
  // Despacho de Mensajes y Eventos
  // ==========================================================================
  handleIncomingMessage(payload) {
    // 1. Mensaje de bienvenida
    if (payload.event === "welcome") {
      if (payload.data?.system_status) {
        this.setUartStatus(payload.data.system_status.uart_connected, payload.data.system_status.serial_port);
      }
      if (payload.data?.local_node) {
        this.localNode = payload.data.local_node;
        const name = this.localNode.short_name || this.localNode.my_node_id || "Bot";
        if (this.lblLocalNode) this.lblLocalNode.textContent = name;
      }
      this.requestFullSnapshot();
      return;
    }

    // 2. Respuesta a una acción previa
    if (payload.type === "response") {
      this.handleActionResponse(payload);
      return;
    }

    // 3. Eventos Push en tiempo real
    if (payload.event) {
      this.handlePushEvent(payload.event, payload.data, payload.ts);
    }
  }

  handlePushEvent(eventName, data, ts) {
    switch (eventName) {
      case "message_rx":
        this.addMessage(data, ts);
        break;
      case "system_telemetry":
        this.systemTelemetry = data;
        this.updateTelemetryFooter(data);
        this.updateDashboardRpiKpi(data);
        break;
      case "node_blocked":
        this.showToast(`🚨 Bloqueo aplicado a ${data.node_name || data.node_id}: ${data.reason}`, "warning");
        this.loadSecurityData();
        break;
      case "node_favorite_changed":
        if (data.node_id && this.nodesMap.has(data.node_id)) {
          this.nodesMap.get(data.node_id).is_favorite = data.is_favorite;
          this.renderNodesTable();
          this.renderWatchCards();
        }
        break;
      case "node_watched_changed":
        if (data.node_id && this.nodesMap.has(data.node_id)) {
          this.nodesMap.get(data.node_id).is_watched = data.is_watched;
          this.renderNodesTable();
          this.renderWatchCards();
        }
        break;
      case "node_updated":
        if (data.id && String(data.id).trim() && data.id !== "None" && data.id !== "Desconocido") {
          const prev = this.nodesMap.get(data.id) || {};
          const merged = { ...prev };
          Object.keys(data).forEach(k => {
            const val = data[k];
            // Solo sobreescribir si el nuevo valor tiene contenido significativo
            if (val !== null && val !== undefined && val !== "") {
              merged[k] = val;
            }
          });
          this.nodesMap.set(data.id, merged);
          this.renderNodesTable();
          this.renderWatchCards();
        }
        break;
      case "device_telemetry":
        if (data.id && this.nodesMap.has(data.id)) {
          const node = this.nodesMap.get(data.id);
          if (data.battery !== undefined && data.battery !== null) node.battery = data.battery;
          if (data.voltage !== undefined && data.voltage !== null) node.voltage = data.voltage;
          if (data.power_ina1 !== undefined) node.power_ina1 = data.power_ina1;
          if (data.power_ina2 !== undefined) node.power_ina2 = data.power_ina2;
          if (data.power_ina3 !== undefined) node.power_ina3 = data.power_ina3;
          if (data.channel_util !== undefined) node.channel_util = data.channel_util;
          if (data.air_util_tx !== undefined) node.air_util_tx = data.air_util_tx;
          if (data.telemetry_count !== undefined && data.telemetry_count !== null) node.telemetry_count = data.telemetry_count;
          this.renderNodesTable();
          this.renderWatchCards();
        }
        break;
      case "system_status":
        this.setUartStatus(data.uart_connected, data.serial_port);
        break;
      case "channel_metrics":
        this.channelMetrics = data;
        if (this.lblChUtil && data.channel_util !== undefined && data.channel_util !== null) {
          this.lblChUtil.textContent = `${Number(data.channel_util).toFixed(1)}%`;
        }
        if (this.lblAirTx && data.air_util_tx !== undefined && data.air_util_tx !== null) {
          this.lblAirTx.textContent = `${Number(data.air_util_tx).toFixed(1)}%`;
        }
        this.updateDashboardChannelKpi(data);
        break;
      case "local_node_info":
        if (data) {
          this.localNode = data;
          if (this.lblLocalNode) this.lblLocalNode.textContent = data.short_name || data.name || data.my_node_id || "Bot";
        }
        break;
      case "trace_completed":
        this.renderTraceResult(data, ts);
        this.showToast(`Traceroute finalizado a ${data.to_name || data.to}`);
        break;
      case "router_status":
        if (data.routers) this.renderRouters(data.routers);
        break;
      case "poll_created":
        this.sendAction("get_polls");
        break;
      case "auto_report_event":
      case "node_ignore_toggled":
        this.loadAutoReportedNodes();
        break;
      case "security_stats_reset":
        this.loadSecurityData();
        for (const node of this.nodesMap.values()) {
          node.auto_report_count = 0;
          node.auto_report_reason = null;
        }
        this.renderNodesTable();
        this.renderWatchCards();
        this.renderRouters();
        break;
      case "message_ack":
        this.showToast(`Mensaje entregado con éxito a ${data.dest}`);
        break;
      case "packet_captured":
        this.addCapturedPacket(data);
        break;
      case "packet_note_updated":
        this.updatePacketNoteInState(data.id, data.note);
        break;
      case "packet_deleted":
        if (data.id) {
          this.removePacketFromState(data.id);
        }
        break;
    }
  }

  requestFullSnapshot() {
    this.sendAction("get_snapshot", {
      include: ["dashboard", "nodes", "routers", "recent_messages", "stats", "system_status", "local_node", "channel_metrics", "traces", "system_telemetry"]
    });
    this.sendAction("get_polls");
    this.sendAction("get_weather");
    this.sendAction("get_scheduled_messages");
    this.sendAction("get_blocked_nodes");
    this.loadAutoReportedNodes();
    this.sendAction("get_capture_rules");
    this.sendAction("get_captured_packets", { limit: 150 });
  }

  handleActionResponse(resp) {
    if (!resp.success) {
      this.showToast(`Error: ${resp.error || "Acción fallida"}`, "danger");
      return;
    }

    const data = resp.data;
    if (!data) return;

    if (resp.action === "get_snapshot") {
      // Telemetría de sistema hardware
      if (data.system_telemetry) {
        this.systemTelemetry = data.system_telemetry;
        this.updateTelemetryFooter(data.system_telemetry);
        this.updateDashboardRpiKpi(data.system_telemetry);
      }

      // Dashboard General
      if (data.dashboard) {
        this.renderDashboard(data.dashboard);
      }

      // 1. Mensajes: Reconciliación no destructiva
      if (data.recent_messages && Array.isArray(data.recent_messages)) {
        if (this.messages.length === 0) {
          data.recent_messages.forEach(m => {
            if (m.data) this.messages.push({ ...m.data, ts: m.ts });
            else this.messages.push(m);
          });
          this.renderMessages();
        } else {
          let added = false;
          data.recent_messages.forEach(m => {
            const item = m.data ? { ...m.data, ts: m.ts } : m;
            const exists = this.messages.some(old => 
              (old.id && item.id && old.id === item.id) ||
              (old.ts === item.ts && old.text === item.text && old.from === item.from) ||
              (old.is_optimistic && old.text === item.text && String(old.channel ?? 0) === String(item.channel ?? 0))
            );
            if (!exists) {
              this.messages.push(item);
              added = true;
            }
          });
          if (added) {
            this.messages.sort((a, b) => (a.ts || "").localeCompare(b.ts || ""));
            this.renderMessages();
          }
        }
      }

      // 2. Canales
      if (data.channels) {
        this.channels = data.channels;
        this.renderChannelFiltersAndDestinations();
        this.updateCaptureChannels();
      }

      // 3. Routers
      if (data.routers && Array.isArray(data.routers)) this.renderRouters(data.routers);

      // 4. Nodos
      if (data.nodes && Array.isArray(data.nodes)) {
        data.nodes.forEach(n => {
          const id = n.id || n.node_id;
          if (id && String(id).trim() && id !== "None" && id !== "null" && id !== "Desconocido") {
            this.nodesMap.set(id, { ...(this.nodesMap.get(id) || {}), ...n });
          }
        });
        if (data.routers && Array.isArray(data.routers)) {
          data.routers.forEach(r => {
            const id = r.id || r.node_id;
            if (id && this.nodesMap.has(id)) {
              this.nodesMap.set(id, { ...this.nodesMap.get(id), ...r });
            }
          });
        }
        this.renderNodesTable();
        this.renderWatchCards();
        this.renderChannelFiltersAndDestinations();
        this.updateNodesDatalist();
      }

      // 5. Traces
      if (data.traces && Array.isArray(data.traces)) {
        if (this.tracesGrid) {
          this.tracesGrid.innerHTML = "";
          data.traces.forEach(tr => this.renderTraceResult(tr, tr.updated_at || tr.created_at));
        }
      }

      // 6. UART, Local Node y Métricas de Canal
      if (data.system_status) this.setUartStatus(data.system_status.uart_connected, data.system_status.serial_port);
      if (data.local_node) {
        this.localNode = data.local_node;
        if (this.lblLocalNode) this.lblLocalNode.textContent = this.localNode.short_name || this.localNode.my_node_id;
      }
      if (data.channel_metrics) {
        this.channelMetrics = data.channel_metrics;
        if (this.lblChUtil && data.channel_metrics.channel_util !== undefined && data.channel_metrics.channel_util !== null) {
          this.lblChUtil.textContent = `${Number(data.channel_metrics.channel_util).toFixed(1)}%`;
        }
        if (this.lblAirTx && data.channel_metrics.air_util_tx !== undefined && data.channel_metrics.air_util_tx !== null) {
          this.lblAirTx.textContent = `${Number(data.channel_metrics.air_util_tx).toFixed(1)}%`;
        }
        this.updateDashboardChannelKpi(data.channel_metrics);
      }
    } else if (resp.action === "get_polls") {
      this.renderPolls(data.polls || []);
    } else if (resp.action === "create_poll") {
      this.showToast("Encuesta comunitaria creada correctamente", "success");
      if (this.formCreatePoll) this.formCreatePoll.reset();
      // Restaurar 2 inputs de opciones por defecto
      if (this.pollOptionsContainer) {
        this.pollOptionsContainer.innerHTML = `
          <input type="text" class="input-custom poll-option-input" placeholder="Opción 1 (ej: Este sábado)" required>
          <input type="text" class="input-custom poll-option-input" placeholder="Opción 2 (ej: El próximo fin de semana)" required>
        `;
      }
      if (this.pollDurationMode) this.pollDurationMode.value = "days";
      if (this.pollDaysGroup) this.pollDaysGroup.style.display = "block";
      if (this.pollDatesGroup) this.pollDatesGroup.style.display = "none";
      this.loadPolls();
    } else if (resp.action === "close_poll") {
      this.showToast(`Encuesta #${data.poll_id} cerrada`);
      this.loadPolls();
    } else if (resp.action === "delete_poll") {
      this.showToast(`Encuesta #${data.poll_id} eliminada`);
      this.loadPolls();
    } else if (resp.action === "publish_poll_reminder") {
      this.showToast(`Recordatorio de encuesta #${data.poll_id} publicado / programado con éxito`, "success");
      if (this.modalPollReminder) this.modalPollReminder.style.display = "none";
    } else if (resp.action === "get_weather" || resp.action === "get_weather_full") {
      this.renderWeatherFull(data);
    } else if (resp.action === "get_commands_audit") {
      this.renderAuditData(data);
    } else if (resp.action === "get_scheduled_messages") {
      this.renderScheduledMessages(data.messages || []);
    } else if (resp.action === "create_scheduled_message") {
      this.showToast("Mensaje programado creado con éxito");
      this.resetScheduleForm();
      if (this.schedFormCard) this.schedFormCard.style.display = "none";
      this.loadSchedules();
    } else if (resp.action === "update_scheduled_message") {
      this.showToast("Mensaje programado actualizado con éxito");
      this.resetScheduleForm();
      if (this.schedFormCard) this.schedFormCard.style.display = "none";
      this.loadSchedules();
    } else if (resp.action === "toggle_scheduled_message") {
      this.showToast("Estado de mensaje programado actualizado");
      this.loadSchedules();
    } else if (resp.action === "delete_scheduled_message") {
      this.showToast("Mensaje programado eliminado");
      this.loadSchedules();
    } else if (resp.action === "get_blocked_nodes") {
      this.renderBlockedNodes(data.blocked_nodes || []);
    } else if (resp.action === "get_auto_reported_nodes") {
      this.renderAutoReportedNodes(data.auto_reported_nodes || [], data.total);
    } else if (resp.action === "set_node_bot_ignored") {
      this.showToast(data.is_ignored ? `Nodo ${data.node_id} ignorado en el bot` : `Nodo ${data.node_id} deja de ser ignorado`);
      this.loadSecurityData();
    } else if (resp.action === "set_node_fw_blocked") {
      this.showToast(data.is_blocked ? `Nodo ${data.node_id} bloqueado en radio` : `Nodo ${data.node_id} desbloqueado en radio`);
      this.loadSecurityData();
    } else if (resp.action === "block_node_manual") {
      this.showToast("Nodo bloqueado correctamente");
      if (this.formManualBlock) this.formManualBlock.reset();
      this.loadSecurityData();
    } else if (resp.action === "unblock_node") {
      this.showToast("Nodo desbloqueado");
      this.loadSecurityData();
    } else if (resp.action === "get_abuse_logs") {
      this.renderAbuseLogs(data.logs || []);
    } else if (resp.action === "set_node_favorite") {
      if (data.node_id && this.nodesMap.has(data.node_id)) {
        this.nodesMap.get(data.node_id).is_favorite = data.is_favorite;
        this.renderNodesTable();
        this.renderWatchCards();
      }
    } else if (resp.action === "set_node_watched") {
      if (data.node_id && this.nodesMap.has(data.node_id)) {
        this.nodesMap.get(data.node_id).is_watched = data.is_watched;
        this.renderNodesTable();
        this.renderWatchCards();
      }
    } else if (resp.action === "reset_security_stats") {
      this.showToast("Estadísticas y alertas de seguridad reiniciadas con éxito", "success");
      this.loadSecurityData();
      for (const node of this.nodesMap.values()) {
        node.auto_report_count = 0;
        node.auto_report_reason = null;
      }
      this.renderNodesTable();
      this.renderWatchCards();
      this.renderRouters();
    } else if (resp.action === "get_capture_rules") {
      this.renderCaptureRules(data.rules || []);
    } else if (resp.action === "save_capture_rule") {
      this.showToast(data.rule_id ? "Criterio de captura guardado correctamente" : "Regla de captura actualizada", "success");
      this.resetCaptureForm();
      this.loadCaptureData();
    } else if (resp.action === "toggle_capture_rule") {
      this.showToast("Estado de regla de captura actualizado");
      this.loadCaptureData();
    } else if (resp.action === "delete_capture_rule") {
      this.showToast("Regla de captura eliminada");
      this.loadCaptureData();
    } else if (resp.action === "set_node_captured") {
      this.showToast("Vigilancia de captura del nodo actualizada");
      this.sendAction("get_nodes");
    } else if (resp.action === "get_captured_packets") {
      this.renderCapturedPackets(data.packets || [], data.total);
    } else if (resp.action === "get_captured_packet_by_id") {
      if (data.packet) this.openInspectPacket(data.packet);
    } else if (resp.action === "update_captured_packet_note") {
      this.updatePacketNoteInState(data.id, data.note);
      this.showToast(data.note ? "Nota guardada correctamente" : "Nota eliminada", "success");
      if (this.modalPacketNote) this.modalPacketNote.style.display = "none";
    } else if (resp.action === "delete_captured_packet") {
      this.removePacketFromState(data.id);
      this.showToast("Paquete eliminado del registro", "info");
      if (this.modalPacketDelete) this.modalPacketDelete.style.display = "none";
    } else if (resp.action === "clear_captured_packets") {
      this.showToast(`Historial de capturas vaciado (${data.deleted_count || 0} paquetes eliminados)`, "info");
      this.capturedPackets = [];
      this.renderCapturedPackets([], 0);
    } else if (resp.action === "get_dashboard_metrics") {
      this.renderDashboard(data);
    } else if (resp.action === "broadcast_action") {
      this.handleBroadcastActionResponse(data);
    } else if (resp.action === "get_project_info") {
      this.renderProjectInfo(data);
    }
  }

  // ==========================================================================
  // Canales y Destinatarios
  // ==========================================================================
  renderChannelFiltersAndDestinations() {
    // 1. Renderizar chips de filtro de chat
    const filterWrap = document.getElementById("chat-filters-wrap");
    if (filterWrap && this.channels) {
      let chipsHtml = `<span style="font-size: 0.8rem; color: var(--text-muted); margin-right: 4px;">Filtrar:</span>`;
      chipsHtml += `<button class="filter-chip ${this.currentChannelFilter === "all" ? "active" : ""}" data-ch="all">Todos</button>`;

      for (const [chNum, chObj] of Object.entries(this.channels)) {
        const name = chObj.name || `Canal ${chNum}`;
        const active = String(this.currentChannelFilter) === String(chNum) ? "active" : "";
        chipsHtml += `<button class="filter-chip ${active}" data-ch="${chNum}">Ch ${chNum} (${name})</button>`;
      }

      chipsHtml += `<button class="filter-chip ${this.currentChannelFilter === "direct" ? "active" : ""}" data-ch="direct">Privados / Directos</button>`;
      filterWrap.innerHTML = chipsHtml;

      // Re-enlazar eventos
      filterWrap.querySelectorAll(".filter-chip").forEach(btn => {
        btn.addEventListener("click", () => {
          filterWrap.querySelectorAll(".filter-chip").forEach(b => b.classList.remove("active"));
          btn.classList.add("active");
          this.currentChannelFilter = btn.dataset.ch;
          this.renderMessages();
        });
      });
    }

    // 2. Renderizar opciones del selector de destino en el formulario
    if (this.chatDest && this.channels) {
      const currentVal = this.chatDest.value;
      let optsHtml = "";

      optsHtml += `<optgroup label="Canales Públicos">`;
      for (const [chNum, chObj] of Object.entries(this.channels)) {
        const name = chObj.name || `Canal ${chNum}`;
        optsHtml += `<option value="^all:${chNum}">Canal ${chNum} (${name})</option>`;
      }
      optsHtml += `</optgroup>`;

      // Añadir favoritos
      const favs = Array.from(this.nodesMap.values()).filter(n => n.is_favorite);
      if (favs.length > 0) {
        optsHtml += `<optgroup label="Nodos Favoritos">`;
        favs.forEach(f => {
          const label = f.short_name ? `${f.short_name} (${f.id})` : (f.name || f.id);
          optsHtml += `<option value="${f.id}">⭐ ${this.escapeHtml(label)}</option>`;
        });
        optsHtml += `</optgroup>`;
      }

      this.chatDest.innerHTML = optsHtml;
      if (currentVal) this.chatDest.value = currentVal;
    }

    // 3. Renderizar checkboxes de canales en creación y recordatorio de encuestas
    this.renderPollChannelCheckboxes();
  }

  renderPollChannelCheckboxes() {
    // Checkboxes en formulario de creación de encuestas (#poll-publish-channels)
    const pollChContainer = document.getElementById("poll-publish-channels");
    if (pollChContainer && this.channels) {
      const prevChecked = Array.from(pollChContainer.querySelectorAll("input[name='poll_channel']:checked")).map(cb => String(cb.value));
      const hasPrev = prevChecked.length > 0;
      
      let html = "";
      for (const [chNum, chObj] of Object.entries(this.channels)) {
        const name = chObj.name || `Canal ${chNum}`;
        const isChecked = hasPrev ? prevChecked.includes(String(chNum)) : false;
        html += `
          <label style="font-size: 0.85rem; display: flex; align-items: center; gap: 6px; cursor: pointer; background: var(--bg-input); padding: 5px 10px; border-radius: 6px; border: 1px solid var(--border);">
            <input type="checkbox" name="poll_channel" value="${chNum}" ${isChecked ? "checked" : ""}>
            <span>Canal ${chNum} <strong>(${this.escapeHtml(name)})</strong></span>
          </label>
        `;
      }
      if (html) pollChContainer.innerHTML = html;
    }

    // Checkboxes en modal de recordatorio de encuestas (#reminder-channels-group)
    const remChContainer = document.getElementById("reminder-channels-group");
    if (remChContainer && this.channels) {
      const prevChecked = Array.from(remChContainer.querySelectorAll("input[name='reminder_ch']:checked")).map(cb => String(cb.value));
      const hasPrev = prevChecked.length > 0;

      let html = "";
      for (const [chNum, chObj] of Object.entries(this.channels)) {
        const name = chObj.name || `Canal ${chNum}`;
        const isChecked = hasPrev ? prevChecked.includes(String(chNum)) : false;
        html += `
          <label style="font-size: 0.85rem; display: flex; align-items: center; gap: 6px; cursor: pointer; background: var(--bg-input); padding: 5px 10px; border-radius: 6px; border: 1px solid var(--border);">
            <input type="checkbox" name="reminder_ch" value="${chNum}" ${isChecked ? "checked" : ""}>
            <span>Canal ${chNum} <strong>(${this.escapeHtml(name)})</strong></span>
          </label>
        `;
      }
      if (html) remChContainer.innerHTML = html;
    }
  }

  // ==========================================================================
  // Renderizado: Live Chat (Sin Parpadeos y Sin Duplicados)
  // ==========================================================================
  addMessage(msg, ts) {
    const timestamp = ts || new Date().toISOString();
    
    // Si viene un mensaje saliente/confirmado del bot, reconciliar optimista
    const isBotSender = (msg.from === this.localNode?.my_node_id || msg.from_name === "Bot (Local)" || msg.is_outgoing);
    
    if (isBotSender) {
      const pendingIdx = this.messages.findIndex(old => 
        old.is_optimistic && 
        old.text === msg.text && 
        String(old.channel ?? 0) === String(msg.channel ?? 0)
      );
      if (pendingIdx !== -1) {
        this.messages[pendingIdx] = {
          ...this.messages[pendingIdx],
          ...msg,
          ts: timestamp,
          is_optimistic: false,
          is_outgoing: true,
          from_name: "Bot (Local)",
        };
        this.renderMessages();
        return;
      }
    }

    const exists = this.messages.some(old => 
      (old.local_id && msg.local_id && old.local_id === msg.local_id) ||
      (old.text === msg.text && old.from === msg.from && Math.abs(new Date(old.ts || 0) - new Date(timestamp)) < 2500)
    );

    if (!exists) {
      this.messages.push({ ...msg, ts: timestamp });
      if (this.messages.length > 150) this.messages.shift();
      this.renderMessages();
    }
  }

  renderMessages() {
    if (!this.chatFeed) return;

    const filtered = this.messages.filter(m => {
      if (this.currentChannelFilter === "all") return true;
      if (this.currentChannelFilter === "direct") return !!m.is_direct;
      return String(m.channel ?? 0) === String(this.currentChannelFilter) && !m.is_direct;
    });

    if (this.countMsgs) this.countMsgs.textContent = this.messages.length;

    if (filtered.length === 0) {
      this.chatFeed.innerHTML = `
        <div style="text-align: center; color: var(--text-dim); padding: 20px;">
          No hay mensajes en esta vista.
        </div>`;
      return;
    }

    this.chatFeed.innerHTML = filtered.map(m => {
      // Si no tiene nombre largo ni corto, mostrar siempre su ID hexadecimal
      let senderName = m.from_name || m.from_short_name || m.from || m.node_id || "Desconocido";
      if (senderName === "Desconocido" && m.from) senderName = m.from;

      const timeStr = m.ts ? this.formatRelativeOrDate(m.ts) : "--:--";
      const isDirect = m.is_direct;
      const chNum = m.channel ?? 0;
      const chName = (this.channels && this.channels[chNum]?.name) ? `Ch ${chNum} (${this.channels[chNum].name})` : `Canal ${chNum}`;
      
      const channelBadge = isDirect 
        ? `<span class="badge badge-direct">Directo</span>`
        : `<span class="badge badge-ch0">${this.escapeHtml(chName)}</span>`;
      const mqttBadge = m.via_mqtt ? `<span class="badge badge-mqtt">MQTT</span>` : "";
      const outBadge = m.is_outgoing ? `<span class="badge" style="background: var(--success-bg); color: var(--success);">Enviado</span>` : "";
      
      // Claridad de SNR: Directo vs Último Salto
      let snrText = "";
      if (m.snr !== undefined && m.snr !== null) {
        const isDirSignal = (m.hops === 0 || isDirect);
        const snrLabel = isDirSignal ? "SNR Directo" : `SNR Último Salto`;
        snrText = `${snrLabel}: ${Number(m.snr).toFixed(1)}dB`;
      }
      const hopsText = (m.hops !== undefined && m.hops !== null && m.hops > 0) ? `${m.hops} ${m.hops === 1 ? "salto" : "saltos"}` : "";

      return `
        <div class="msg-card" style="${m.is_outgoing ? "border-left: 3px solid var(--primary);" : ""}">
          <div class="msg-header">
            <div style="display: flex; align-items: center; gap: 8px;">
              ${channelBadge}
              ${mqttBadge}
              ${outBadge}
              <span class="msg-sender">${this.escapeHtml(senderName)}</span>
              <span style="font-size: 0.75rem; color: var(--text-dim); font-family: monospace;">${this.escapeHtml(m.from || "")}</span>
            </div>
            <span class="msg-meta">${timeStr}</span>
          </div>
          <div class="msg-body">${this.escapeHtml(m.text || "")}</div>
          <div class="msg-footer">
            ${snrText ? `<span>${snrText}</span>` : ""}
            ${hopsText ? `<span>• ${hopsText}</span>` : ""}
          </div>
        </div>
      `;
    }).join("");

    this.chatFeed.scrollTop = this.chatFeed.scrollHeight;
  }

  handleSendMessage() {
    const text = this.chatText.value.trim();
    if (!text) return;

    const destValue = this.chatDest.value;
    let dest = "^all";
    let channel = 0;

    if (destValue.startsWith("^all:")) {
      channel = parseInt(destValue.split(":")[1], 10) || 0;
      dest = "^all";
    } else {
      dest = destValue;
    }

    const localId = "out_" + Date.now();

    this.sendAction("send_message", {
      text: text,
      dest: dest,
      channel: channel,
    });

    // Añadir optimista al feed local
    this.addMessage({
      local_id: localId,
      is_optimistic: true,
      from: this.localNode?.my_node_id || "local",
      from_name: this.localNode?.short_name || "Bot (Local)",
      from_short_name: "BOT",
      to: dest,
      channel: channel,
      text: text,
      is_direct: (dest !== "^all"),
      is_outgoing: true,
    });

    this.chatText.value = "";
    this.showToast("Mensaje encolado para transmisión");
  }

  // ==========================================================================
  // Renderizado: Routers (Ordenación: Online/Directos/SNR y Ruta Completa)
  // ==========================================================================
  renderRouters(routers) {
    if (!this.routersGrid) return;
    if (this.countRouters) this.countRouters.textContent = routers.length;

    if (routers.length === 0) {
      this.routersGrid.innerHTML = `<div style="color: var(--text-dim);">No hay routers configurados en env.ROUTER_NODES.</div>`;
      return;
    }

    // Ordenación estratégica:
    // 1. ONLINE primero, OFFLINE al final
    // 2. En ONLINE: Directos primero (menor saltos), luego mayor SNR
    const sortedRouters = [...routers].sort((a, b) => {
      const isOnlineA = (a.status === "online") || (a.last_seen_sec !== undefined && a.last_seen_sec !== null && a.last_seen_sec < 86400);
      const isOnlineB = (b.status === "online") || (b.last_seen_sec !== undefined && b.last_seen_sec !== null && b.last_seen_sec < 86400);

      if (isOnlineA !== isOnlineB) return isOnlineB ? 1 : -1;

      // Ambos online:
      const hopsA = a.trace_hops !== undefined ? a.trace_hops : (a.hops !== undefined ? a.hops : 99);
      const hopsB = b.trace_hops !== undefined ? b.trace_hops : (b.hops !== undefined ? b.hops : 99);

      if (hopsA !== hopsB) return hopsA - hopsB;

      // A igual saltos, mayor SNR primero
      const snrA = a.snr !== undefined && a.snr !== null ? Number(a.snr) : -99;
      const snrB = b.snr !== undefined && b.snr !== null ? Number(b.snr) : -99;
      return snrB - snrA;
    });

    this.routersGrid.innerHTML = sortedRouters.map(r => {
      const isOnline = (r.status === "online") || (r.last_seen_sec !== undefined && r.last_seen_sec !== null && r.last_seen_sec < 86400);
      
      // Construir indicador de Enlace y Ruta
      let routeBadge = "";
      let signalDetails = "";
      
      if (r.trace_hops !== undefined && r.trace_hops !== null) {
        if (r.trace_hops === 0) {
          routeBadge = `<span class="badge" style="background: var(--success-bg); color: var(--success);">Directo a Base (RAU0)</span>`;
          signalDetails = `<strong>${this.escapeHtml(r.trace_snr_text || "")}</strong>`;
        } else {
          routeBadge = `<span class="badge" style="background: var(--primary-bg); color: var(--primary);">${r.trace_hops} ${r.trace_hops === 1 ? "salto" : "saltos"}</span>`;
          const inters = (r.trace_intermediates && r.trace_intermediates.length > 0) ? r.trace_intermediates.join(" ➔ ") : "";
          const routeStr = inters ? `RAU0 ➔ ${inters} ➔ ${r.name || r.id}` : `RAU0 ➔ ${r.name || r.id}`;
          signalDetails = `<div><strong>${this.escapeHtml(r.trace_snr_text || "")}</strong></div><div style="font-size: 0.75rem; color: var(--text-dim); margin-top: 2px;">Ruta: ${this.escapeHtml(routeStr)}</div>`;
        }
      } else if (r.snr !== undefined && r.snr !== null) {
        let hopBadgeText = "Señal RF";
        if (r.hops !== undefined && r.hops !== null) {
          hopBadgeText = (r.hops === 0) ? "Directo (RF)" : `${r.hops} ${r.hops === 1 ? "salto" : "saltos"} (RF)`;
        }
        routeBadge = `<span class="badge badge-ch0">${hopBadgeText}</span>`;
        signalDetails = `<strong>${Number(r.snr).toFixed(1)} dB</strong>`;
      } else {
        signalDetails = "--";
      }

      // Batería si está disponible (preferir medición INA si existe)
      let batteryStr = "";
      const hasInaRouter = (r.power_ina1 !== undefined && r.power_ina1 !== null) ||
                           (r.power_ina2 !== undefined && r.power_ina2 !== null) ||
                           (r.power_ina3 !== undefined && r.power_ina3 !== null);
      if (hasInaRouter) {
        const rInaVals = [r.power_ina1, r.power_ina2, r.power_ina3]
          .filter(v => v !== undefined && v !== null)
          .map(v => Number(v).toFixed(1));
        batteryStr = `<div class="card-row"><span>Batería (INA):</span><span style="color: var(--primary); font-weight: 600;">🔌 ${rInaVals.join("/")}</span></div>`;
      } else if (r.battery !== undefined && r.battery !== null) {
        const bVal = r.battery > 100 ? "⚡ 100%" : `${r.battery}%`;
        const vVal = (r.voltage !== undefined && r.voltage !== null) ? ` (${Number(r.voltage).toFixed(2)}V)` : "";
        batteryStr = `<div class="card-row"><span>Batería:</span><span style="color: var(--success); font-weight: 600;">${bVal}${vVal}</span></div>`;
      } else if (r.voltage !== undefined && r.voltage !== null) {
        batteryStr = `<div class="card-row"><span>Voltaje:</span><span>${Number(r.voltage).toFixed(2)}V</span></div>`;
      }

      // Carga de Canal y Transmisión al aire (Ch/Tx)
      let chTxStr = "";
      if ((r.channel_util !== undefined && r.channel_util !== null) || (r.air_util_tx !== undefined && r.air_util_tx !== null)) {
        const chVal = (r.channel_util !== undefined && r.channel_util !== null) ? `${Number(r.channel_util).toFixed(1)}%` : "--";
        const txVal = (r.air_util_tx !== undefined && r.air_util_tx !== null) ? `${Number(r.air_util_tx).toFixed(1)}%` : "--";
        chTxStr = `<div class="card-row"><span>Carga (Ch/Tx):</span><span style="font-weight: 600;">${chVal} / ${txVal}</span></div>`;
      }

      // Actividad: telemetría y traces detectados
      let activityItems = [];
      if (r.telemetry_count !== undefined && r.telemetry_count !== null && Number(r.telemetry_count) > 0) {
        activityItems.push(`📊 ${r.telemetry_count} ${Number(r.telemetry_count) === 1 ? "telem." : "telems."}`);
      }
      if (r.traces_detected !== undefined && r.traces_detected !== null && Number(r.traces_detected) > 0) {
        activityItems.push(`📍 ${r.traces_detected} ${Number(r.traces_detected) === 1 ? "trace" : "traces"}`);
      }
      let activityStr = "";
      if (activityItems.length > 0) {
        activityStr = `<div class="card-row"><span>Actividad:</span><span style="font-size: 0.85rem; color: var(--text-dim);">${activityItems.join(" · ")}</span></div>`;
      }

      // Avisos de seguridad si está en auto_reported_nodes
      const reportCount = (r.auto_report_count !== undefined && r.auto_report_count !== null) ? Number(r.auto_report_count) : 0;
      const warningsHtml = reportCount > 0
        ? `<span style="color: #ef4444; font-weight: 600;" title="${r.auto_report_reason ? this.escapeHtml(r.auto_report_reason) : "Avisos de vigilancia"}">⚠️ ${reportCount} ${reportCount === 1 ? "aviso" : "avisos"}</span>`
        : `<span style="color: var(--text-dim);">0 avisos</span>`;

      let lastSeen = "sin señal";
      if (r.last_seen_sec !== undefined && r.last_seen_sec !== null) {
        const s = r.last_seen_sec;
        if (s < 60) lastSeen = `hace ${s}s`;
        else if (s < 3600) lastSeen = `hace ${Math.floor(s / 60)}m`;
        else if (s < 86400) lastSeen = `hace ${Math.floor(s / 3600)}h ${Math.floor((s % 3600) / 60)}m`;
        else lastSeen = `hace ${Math.floor(s / 86400)}d`;
      }

      const routerId = r.id || r.node_id || r.name;

      let actionsHtml = "";
      if (hasInaRouter) {
        actionsHtml = `
          <div class="card-actions">
            <div class="card-actions-row">
              <button class="btn-secondary card-action-btn" style="flex: 1;" onclick="window.dashboard.requestTelemetry('${routerId}', this)">
                🔋 Batería
              </button>
              <button class="btn-secondary card-action-btn" style="flex: 1;" title="Pedir Telemetría de Potencia (INA) por LoRa" onclick="window.dashboard.requestTelemetry('${routerId}', this, 'pwr')">
                🔌 PWR
              </button>
            </div>
            <div class="card-actions-row">
              <button class="btn-secondary card-action-btn" style="flex: 1;" onclick="window.dashboard.requestTraceTo('${routerId}', this)">
                📍 Trace
              </button>
              <button class="btn-secondary card-action-btn" style="flex: 1;" title="Capturar tráfico LoRa de este router" onclick="window.dashboard.startCaptureForNode('${routerId}', '${this.escapeHtml(r.name || routerId)}')">
                📷 Cap.
              </button>
            </div>
          </div>
        `;
      } else {
        actionsHtml = `
          <div class="card-actions">
            <div class="card-actions-row">
              <button class="btn-secondary card-action-btn" style="flex: 1;" onclick="window.dashboard.requestTelemetry('${routerId}', this)">
                🔋 Batería
              </button>
              <button class="btn-secondary card-action-btn" style="flex: 1;" onclick="window.dashboard.requestTraceTo('${routerId}', this)">
                📍 Trace
              </button>
              <button class="btn-secondary card-action-btn" style="flex: 1;" title="Capturar tráfico LoRa de este router" onclick="window.dashboard.startCaptureForNode('${routerId}', '${this.escapeHtml(r.name || routerId)}')">
                📷 Cap.
              </button>
            </div>
          </div>
        `;
      }

      return `
        <div class="card">
          <div class="card-header">
            <span>${this.escapeHtml(r.name || routerId)}</span>
            <div style="display: flex; gap: 4px; align-items: center; flex-wrap: wrap;">
              ${routeBadge}
              <span class="badge" style="background: ${isOnline ? "var(--success-bg)" : "var(--danger-bg)"}; color: ${isOnline ? "var(--success)" : "var(--danger)"};">
                ${isOnline ? "ONLINE" : "OFFLINE"}
              </span>
            </div>
          </div>
          <div class="card-row">
            <span>ID Hex:</span>
            <span style="font-family: monospace;">${this.escapeHtml(routerId)}</span>
          </div>
          <div class="card-row">
            <span>Calidad / Ruta:</span>
            <span>${signalDetails}</span>
          </div>
          ${batteryStr}
          ${chTxStr}
          ${activityStr}
          <div class="card-row">
            <span>Última señal:</span>
            <span>${lastSeen}</span>
          </div>
          <div class="card-row">
            <span>Avisos de red:</span>
            <span>${warningsHtml}</span>
          </div>
          ${actionsHtml}
        </div>
      `;
    }).join("");
  }

  requestTelemetry(nodeId, btn, type) {
    if (btn) {
      btn.disabled = true;
      const origHtml = btn.innerHTML;
      btn.innerHTML = btn.classList.contains("card-action-btn") ? "⏳ Pidiendo..." : "⏳";
      setTimeout(() => {
        btn.disabled = false;
        btn.innerHTML = origHtml;
      }, 3000);
    }
    const payload = { node_id: nodeId };
    if (type === "pwr") {
      payload.telemetry_type = "power_metrics";
    }
    this.sendAction("request_telemetry", payload);
    const label = type === "pwr" ? "potencia (INA)" : "batería";
    this.showToast(`Solicitud de ${label} enviada a ${nodeId}`);
  }

  requestTraceTo(nodeId, btn) {
    if (btn) {
      btn.disabled = true;
      const origHtml = btn.innerHTML;
      btn.innerHTML = btn.classList.contains("card-action-btn") ? "⏳ Trace..." : "⏳";
      setTimeout(() => {
        btn.disabled = false;
        btn.innerHTML = origHtml;
      }, 3000);
    }
    this.sendAction("request_trace", { dest: nodeId });
    this.showToast(`Traceroute encolado hacia ${nodeId}`);
  }

  requestNodeInfo(nodeId, btn) {
    if (btn) {
      btn.disabled = true;
      const origHtml = btn.innerHTML;
      btn.innerHTML = btn.classList.contains("card-action-btn") ? "⏳ Pidiendo..." : "⏳";
      setTimeout(() => {
        btn.disabled = false;
        btn.innerHTML = origHtml;
      }, 3000);
    }
    this.sendAction("request_node_info", { node_id: nodeId });
    this.showToast(`Petición NodeInfo enviada a ${nodeId}`);
  }

  // ==========================================================================
  // Renderizado: Nodos (Filtro por Rol, Primera Vez y Solicitud de NodeInfo)
  // ==========================================================================
  renderNodesTable() {
    if (!this.nodesTbody) return;

    let nodes = Array.from(this.nodesMap.values()).filter(n => {
      const id = n.id || n.node_id;
      return id && String(id).trim() && id !== "None" && id !== "null" && id !== "Desconocido";
    });
    if (this.countNodes) this.countNodes.textContent = nodes.length;

    // 1. Filtro texto (busca por nombre largo, nombre corto o ID)
    if (this.searchQuery) {
      nodes = nodes.filter(n => {
        const id = (n.id || "").toLowerCase();
        const name = (n.name || "").toLowerCase();
        const short = (n.short_name || "").toLowerCase();
        return id.includes(this.searchQuery) || name.includes(this.searchQuery) || short.includes(this.searchQuery);
      });
    }

    // 2. Filtro por Rol
    if (this.currentRoleFilter && this.currentRoleFilter !== "all") {
      nodes = nodes.filter(n => (n.role_name || "").toUpperCase() === this.currentRoleFilter.toUpperCase());
    }

    // 3. Filtro por Última Señal (Tiempo)
    if (this.currentTimeFilter && this.currentTimeFilter !== "all") {
      const nowMs = Date.now();
      const ONE_DAY = 24 * 3600 * 1000;
      const ONE_WEEK = 7 * ONE_DAY;
      const ONE_MONTH = 30 * ONE_DAY;

      nodes = nodes.filter(n => {
        const ms = this.parseDateTimestamp(n.last_heard || n.updated_at);
        if (this.currentTimeFilter === "24h") {
          return ms > 0 && (nowMs - ms) <= ONE_DAY;
        } else if (this.currentTimeFilter === "7d") {
          return ms > 0 && (nowMs - ms) <= ONE_WEEK;
        } else if (this.currentTimeFilter === "30d") {
          return ms > 0 && (nowMs - ms) <= ONE_MONTH;
        } else if (this.currentTimeFilter === "off_24h") {
          return ms === 0 || (nowMs - ms) > ONE_DAY;
        } else if (this.currentTimeFilter === "off_7d") {
          return ms === 0 || (nowMs - ms) > ONE_WEEK;
        } else if (this.currentTimeFilter === "off_30d") {
          return ms === 0 || (nowMs - ms) > ONE_MONTH;
        }
        return true;
      });
    }

    // 4. Filtro categoría
    if (this.currentNodeFilter === "rf") {
      nodes = nodes.filter(n => !n.via_mqtt);
    } else if (this.currentNodeFilter === "fav") {
      nodes = nodes.filter(n => n.is_favorite);
    } else if (this.currentNodeFilter === "watched") {
      nodes = nodes.filter(n => n.is_watched);
    } else if (this.currentNodeFilter === "battery") {
      nodes = nodes.filter(n => (n.battery !== undefined && n.battery !== null) || (n.voltage !== undefined && n.voltage !== null) || (n.power_ina1 !== undefined && n.power_ina1 !== null) || (n.power_ina2 !== undefined && n.power_ina2 !== null) || (n.power_ina3 !== undefined && n.power_ina3 !== null));
    } else if (this.currentNodeFilter === "traces") {
      nodes = nodes.filter(n => (Number(n.traces_detected) || 0) > 0);
    }

    // 5. Ordenación Multidimensional
    const field = this.sortField;
    const dir = this.sortDirection === "asc" ? 1 : -1;

    nodes.sort((a, b) => {
      let valA = a[field];
      let valB = b[field];

      if (field === "is_favorite" || field === "is_watched") {
        valA = valA ? 1 : 0;
        valB = valB ? 1 : 0;
      } else if (field === "battery") {
        const hasA = (a.battery !== undefined && a.battery !== null) || (a.voltage !== undefined && a.voltage !== null) || (a.power_ina1 !== undefined && a.power_ina1 !== null);
        const hasB = (b.battery !== undefined && b.battery !== null) || (b.voltage !== undefined && b.voltage !== null) || (b.power_ina1 !== undefined && b.power_ina1 !== null);
        if (hasA !== hasB) {
          // El que no tiene telemetría de batería va siempre al final
          return hasA ? -1 : 1;
        }
        valA = (a.battery !== undefined && a.battery !== null) ? Number(a.battery) : ((a.voltage !== undefined && a.voltage !== null) ? Number(a.voltage) : ((a.power_ina1 !== undefined && a.power_ina1 !== null) ? Number(a.power_ina1) : 0));
        valB = (b.battery !== undefined && b.battery !== null) ? Number(b.battery) : ((b.voltage !== undefined && b.voltage !== null) ? Number(b.voltage) : ((b.power_ina1 !== undefined && b.power_ina1 !== null) ? Number(b.power_ina1) : 0));
      } else if (field === "traces_detected") {
        const tA = Number(a.traces_detected) || 0;
        const tB = Number(b.traces_detected) || 0;
        if (tA === 0 && tB === 0) {
          valA = 0;
          valB = 0;
        } else if (tA === 0 || tB === 0) {
          // Los nodos con 0 traces van siempre al final
          return tA === 0 ? 1 : -1;
        } else {
          valA = tA;
          valB = tB;
        }
      } else if (field === "channel_util") {
        const hasA = (a.channel_util !== undefined && a.channel_util !== null) || (a.air_util_tx !== undefined && a.air_util_tx !== null);
        const hasB = (b.channel_util !== undefined && b.channel_util !== null) || (b.air_util_tx !== undefined && b.air_util_tx !== null);
        if (hasA !== hasB) {
          // Nodos sin métricas de canal van siempre al final
          return hasA ? -1 : 1;
        }
        valA = a.channel_util !== undefined && a.channel_util !== null ? Number(a.channel_util) : (a.air_util_tx !== undefined && a.air_util_tx !== null ? Number(a.air_util_tx) : -999);
        valB = b.channel_util !== undefined && b.channel_util !== null ? Number(b.channel_util) : (b.air_util_tx !== undefined && b.air_util_tx !== null ? Number(b.air_util_tx) : -999);
      } else if (field === "snr" || field === "hops" || field === "uptime") {
        const hasA = valA !== undefined && valA !== null;
        const hasB = valB !== undefined && valB !== null;
        if (hasA !== hasB) {
          // Los valores sin dato van siempre al final
          return hasA ? -1 : 1;
        }
        valA = hasA ? Number(valA) : 0;
        valB = hasB ? Number(valB) : 0;
      } else if (field === "last_heard" || field === "created_at") {
        const tA = this.parseDateTimestamp(valA || (field === "last_heard" ? a.updated_at : 0));
        const tB = this.parseDateTimestamp(valB || (field === "last_heard" ? b.updated_at : 0));
        const hasA = tA > 0;
        const hasB = tB > 0;
        if (hasA !== hasB) {
          // Nodos sin fecha registrada van siempre al final
          return hasA ? -1 : 1;
        }
        valA = tA;
        valB = tB;
      } else {
        valA = (valA || "").toString().toLowerCase();
        valB = (valB || "").toString().toLowerCase();
      }

      if (valA < valB) return -1 * dir;
      if (valA > valB) return 1 * dir;
      return 0;
    });

    if (nodes.length === 0) {
      this.nodesTbody.innerHTML = `
        <tr>
          <td colspan="12" style="text-align: center; color: var(--text-dim); padding: 20px;">
            No se encontraron nodos con los filtros aplicados.
          </td>
        </tr>`;
      if (this.lblNodesCountInfo) this.lblNodesCountInfo.textContent = "Mostrando 0 de 0 nodos";
      if (this.lblNodesPage) this.lblNodesPage.textContent = "Página 1";
      if (this.btnNodesPrev) this.btnNodesPrev.disabled = true;
      if (this.btnNodesNext) this.btnNodesNext.disabled = true;
      return;
    }

    const totalFiltered = nodes.length;
    let pageNodes = nodes;

    if (this.nodesPageSize === "all") {
      pageNodes = nodes;
      if (this.lblNodesCountInfo) this.lblNodesCountInfo.textContent = `Mostrando todos (${totalFiltered} nodos)`;
      if (this.lblNodesPage) this.lblNodesPage.textContent = "Página 1 de 1";
      if (this.btnNodesPrev) this.btnNodesPrev.disabled = true;
      if (this.btnNodesNext) this.btnNodesNext.disabled = true;
    } else {
      const pageSize = Number(this.nodesPageSize) || 100;
      const totalPages = Math.max(1, Math.ceil(totalFiltered / pageSize));
      if (this.nodesPage > totalPages) this.nodesPage = totalPages;
      if (this.nodesPage < 1) this.nodesPage = 1;

      const startIdx = (this.nodesPage - 1) * pageSize;
      const endIdx = Math.min(startIdx + pageSize, totalFiltered);
      pageNodes = nodes.slice(startIdx, endIdx);

      if (this.lblNodesCountInfo) this.lblNodesCountInfo.textContent = `Mostrando ${startIdx + 1}-${endIdx} de ${totalFiltered} nodos`;
      if (this.lblNodesPage) this.lblNodesPage.textContent = `Página ${this.nodesPage} de ${totalPages}`;
      if (this.btnNodesPrev) this.btnNodesPrev.disabled = this.nodesPage <= 1;
      if (this.btnNodesNext) this.btnNodesNext.disabled = this.nodesPage >= totalPages;
    }

    this.nodesTbody.innerHTML = pageNodes.map(n => {
      const isFav = !!n.is_favorite;
      const isWatched = !!n.is_watched;
      
      // Formateo de Batería y Voltaje (preferir medición INA si existe)
      let battery = "--";
      const hasIna = (n.power_ina1 !== undefined && n.power_ina1 !== null) ||
                     (n.power_ina2 !== undefined && n.power_ina2 !== null) ||
                     (n.power_ina3 !== undefined && n.power_ina3 !== null);

      if (hasIna) {
        const inaVals = [n.power_ina1, n.power_ina2, n.power_ina3]
          .filter(v => v !== undefined && v !== null)
          .map(v => Number(v).toFixed(1));
        const inaStr = inaVals.join("/");
        battery = `<span title="Alimentado por USB / Medición INA: ${inaStr}V" style="color: var(--primary); font-weight: 600;">🔌 ${inaStr}</span>`;
      } else if (n.battery !== undefined && n.battery !== null) {
        if (n.battery > 100) battery = "⚡ 100%";
        else battery = `${n.battery}%`;
        if (n.voltage !== undefined && n.voltage !== null) {
          battery += ` <span style="color: var(--text-dim); font-size: 0.75rem;">(${Number(n.voltage).toFixed(2)}V)</span>`;
        }
      } else if (n.voltage !== undefined && n.voltage !== null) {
        battery = `${Number(n.voltage).toFixed(2)}V`;
      }

      const snr = n.snr !== undefined && n.snr !== null ? `${Number(n.snr).toFixed(1)} dB` : "--";
      const hops = n.hops !== undefined && n.hops !== null ? n.hops : "--";
      const nodeId = n.id || n.node_id;

      // Carga de canal (ChUtil) y tiempo de emisión al aire (Tx)
      let loadCell = `<span style="color: var(--text-dim); font-size: 0.8rem;">--</span>`;
      const hasCh = n.channel_util !== undefined && n.channel_util !== null;
      const hasTx = n.air_util_tx !== undefined && n.air_util_tx !== null;
      if (hasCh || hasTx) {
        const chVal = hasCh ? Number(n.channel_util).toFixed(1) : "--";
        const txVal = hasTx ? Number(n.air_util_tx).toFixed(1) : "--";
        const chNum = hasCh ? Number(n.channel_util) : 0;
        let loadColor = "var(--text-main)";
        if (chNum >= 40) {
          loadColor = "var(--danger, #ff4d4f)";
        } else if (chNum >= 20) {
          loadColor = "var(--warning, #faad14)";
        }
        loadCell = `<div style="font-size: 0.85rem; line-height: 1.2;" title="Ocupación de canal: ${chVal}% | Tiempo de transmisión: ${txVal}%"><span style="font-weight: 600; color: ${loadColor};">${chVal}%</span><span style="color: var(--text-dim); font-size: 0.75rem;"> / ${txVal}%</span></div>`;
      }

      // Traceroutes emitidos detectados
      const tracesCount = n.traces_detected ? Number(n.traces_detected) : 0;
      const tracesCell = tracesCount > 0
        ? `<span class="badge" style="background: var(--bg-input); color: var(--primary); font-weight: 600;">📍 ${tracesCount}</span>`
        : `<span style="color: var(--text-dim); font-size: 0.8rem;">--</span>`;

      // Última señal inteligente (last_heard o updated_at)
      const lastHeardStr = this.formatRelativeOrDate(n.last_heard || n.updated_at);

      // Primera vez visto (created_at)
      const createdAtStr = this.formatDateOnly(n.created_at || n.updated_at);

      return `
        <tr>
          <td style="text-align: center;">
            <button class="star-btn ${isFav ? "fav" : ""}" title="${isFav ? "Quitar de Favoritos" : "Añadir a Favoritos"}" onclick="window.dashboard.toggleFavorite('${nodeId}', ${!isFav})">
              ★
            </button>
          </td>
          <td style="text-align: center;">
            <button class="watch-btn ${isWatched ? "watched" : ""}" title="${isWatched ? "Dejar de vigilar" : "Marcar para vigilar en pestaña Vigilancia"}" onclick="window.dashboard.toggleWatched('${nodeId}', ${!isWatched})">
              👁️
            </button>
          </td>
          <td>
            <strong>${this.escapeHtml(n.name || "Sin nombre")}</strong>
          </td>
          <td style="font-weight: 600; color: var(--primary); font-family: monospace;">
            ${this.escapeHtml(n.short_name || "--")}
          </td>
          <td style="font-family: monospace; font-size: 0.85rem;">${this.escapeHtml(nodeId || "")}</td>
          <td><span class="badge" style="background: var(--primary-bg); color: var(--primary);">${this.escapeHtml(n.role_name || "CLIENT")}</span></td>
          <td>${hops}</td>
          <td>${battery}</td>
          <td>${snr}</td>
          <td>${loadCell}</td>
          <td>${tracesCell}</td>
          <td style="font-size: 0.8rem; color: var(--text-muted);">${lastHeardStr}</td>
          <td style="font-size: 0.8rem; color: var(--text-dim);">${createdAtStr}</td>
          <td style="text-align: center;">
            <div style="display: flex; gap: 4px; align-items: center; justify-content: center;">
              <button class="btn-secondary" style="padding: 4px 7px; font-size: 0.85rem;" title="Pedir Batería / Telemetría por LoRa" onclick="window.dashboard.requestTelemetry('${nodeId}', this)">
                🔋
              </button>
              ${hasIna ? `
              <button class="btn-secondary" style="padding: 4px 7px; font-size: 0.85rem;" title="Pedir Telemetría de Potencia (INA) por LoRa" onclick="window.dashboard.requestTelemetry('${nodeId}', this, 'pwr')">
                🔌
              </button>
              ` : ""}
              <button class="btn-secondary" style="padding: 4px 7px; font-size: 0.85rem;" title="Lanzar Traceroute" onclick="window.dashboard.requestTraceTo('${nodeId}', this)">
                📍
              </button>
              <button class="btn-secondary" style="padding: 4px 7px; font-size: 0.85rem;" title="Pedir NodeInfo por LoRa" onclick="window.dashboard.requestNodeInfo('${nodeId}', this)">
                ℹ️
              </button>
              <button class="btn-secondary" style="padding: 4px 7px; font-size: 0.85rem;" title="Capturar tráfico LoRa de este nodo" onclick="window.dashboard.startCaptureForNode('${nodeId}', '${this.escapeHtml(n.name || nodeId)}')">
                📷
              </button>
            </div>
          </td>
        </tr>
      `;
    }).join("");

    this.updateWatchCounts();
  }

  toggleFavorite(nodeId, makeFav) {
    this.sendAction("set_node_favorite", { node_id: nodeId, is_favorite: makeFav });
  }

  toggleWatched(nodeId, makeWatched) {
    this.sendAction("set_node_watched", { node_id: nodeId, is_watched: makeWatched });
  }

  updateWatchCounts() {
    let favCount = 0;
    let vigCount = 0;
    for (const n of this.nodesMap.values()) {
      if (n.is_favorite) favCount++;
      if (n.is_watched) vigCount++;
    }
    if (this.countWatchFav) this.countWatchFav.textContent = favCount;
    if (this.countWatchVig) this.countWatchVig.textContent = vigCount;
    if (this.countWatched) this.countWatched.textContent = (favCount + vigCount);
  }

  // ==========================================================================
  // Renderizado: Vigilancia (Favoritos y Vigilados)
  // ==========================================================================
  renderWatchCards() {
    this.updateWatchCounts();
    if (!this.watchGrid) return;

    const allNodes = Array.from(this.nodesMap.values()).filter(n => {
      const id = n.id || n.node_id;
      return id && String(id).trim() && id !== "None" && id !== "null" && id !== "Desconocido";
    });

    const isFavTab = this.currentWatchSubTab === "fav";
    const targetNodes = allNodes.filter(n => isFavTab ? Boolean(n.is_favorite) : Boolean(n.is_watched));

    if (targetNodes.length === 0) {
      if (isFavTab) {
        this.watchGrid.innerHTML = `
          <div style="color: var(--text-dim); grid-column: 1 / -1; padding: 32px 16px; text-align: center;">
            <p style="font-size: 1.1rem; margin-bottom: 8px;">⭐ No tienes nodos marcados como favoritos</p>
            <p style="font-size: 0.85rem; color: var(--text-muted);">Haz clic en la estrella ★ de cualquier nodo en la pestaña Nodos para que aparezca aquí automáticamente.</p>
          </div>
        `;
      } else {
        this.watchGrid.innerHTML = `
          <div style="color: var(--text-dim); grid-column: 1 / -1; padding: 32px 16px; text-align: center;">
            <p style="font-size: 1.1rem; margin-bottom: 8px;">👁️ No tienes nodos marcados para vigilar</p>
            <p style="font-size: 0.85rem; color: var(--text-muted);">Haz clic en el botón 👁️ en las acciones de cualquier nodo para añadirlo a tu lista de vigilancia activa.</p>
          </div>
        `;
      }
      return;
    }

    // Ordenación idéntica a los Routers:
    // 1. ONLINE primero, OFFLINE al final
    // 2. En ONLINE: Menor número de saltos primero, luego mayor SNR
    const sortedNodes = [...targetNodes].sort((a, b) => {
      const isOnlineA = (a.status === "online") || (a.last_seen_sec !== undefined && a.last_seen_sec !== null && a.last_seen_sec < 86400) || (() => {
        const ts = this.parseDateTimestamp(a.last_heard || a.updated_at);
        return ts > 0 && Math.floor((Date.now() - ts) / 1000) < 86400;
      })();
      const isOnlineB = (b.status === "online") || (b.last_seen_sec !== undefined && b.last_seen_sec !== null && b.last_seen_sec < 86400) || (() => {
        const ts = this.parseDateTimestamp(b.last_heard || b.updated_at);
        return ts > 0 && Math.floor((Date.now() - ts) / 1000) < 86400;
      })();

      if (isOnlineA !== isOnlineB) return isOnlineB ? 1 : -1;

      const hopsA = a.trace_hops !== undefined ? a.trace_hops : (a.hops !== undefined ? a.hops : 99);
      const hopsB = b.trace_hops !== undefined ? b.trace_hops : (b.hops !== undefined ? b.hops : 99);
      if (hopsA !== hopsB) return hopsA - hopsB;

      const snrA = a.snr !== undefined && a.snr !== null ? Number(a.snr) : -99;
      const snrB = b.snr !== undefined && b.snr !== null ? Number(b.snr) : -99;
      return snrB - snrA;
    });

    this.watchGrid.innerHTML = sortedNodes.map(n => {
      const nodeId = n.id || n.node_id;
      const isOnline = (n.status === "online") || (n.last_seen_sec !== undefined && n.last_seen_sec !== null && n.last_seen_sec < 86400) || (() => {
        const ts = this.parseDateTimestamp(n.last_heard || n.updated_at);
        return ts > 0 && Math.floor((Date.now() - ts) / 1000) < 86400;
      })();

      // Construir indicador de Enlace y Ruta
      let routeBadge = "";
      let signalDetails = "";
      if (n.trace_hops !== undefined && n.trace_hops !== null) {
        if (n.trace_hops === 0) {
          routeBadge = `<span class="badge" style="background: var(--success-bg); color: var(--success);">Directo a Base (RAU0)</span>`;
          signalDetails = `<strong>${this.escapeHtml(n.trace_snr_text || "")}</strong>`;
        } else {
          routeBadge = `<span class="badge" style="background: var(--primary-bg); color: var(--primary);">${n.trace_hops} ${n.trace_hops === 1 ? "salto" : "saltos"}</span>`;
          const inters = (n.trace_intermediates && n.trace_intermediates.length > 0) ? n.trace_intermediates.join(" ➔ ") : "";
          const routeStr = inters ? `RAU0 ➔ ${inters} ➔ ${n.name || nodeId}` : `RAU0 ➔ ${n.name || nodeId}`;
          signalDetails = `<div><strong>${this.escapeHtml(n.trace_snr_text || "")}</strong></div><div style="font-size: 0.75rem; color: var(--text-dim); margin-top: 2px;">Ruta: ${this.escapeHtml(routeStr)}</div>`;
        }
      } else if (n.snr !== undefined && n.snr !== null) {
        let hopBadgeText = "Señal RF";
        if (n.hops !== undefined && n.hops !== null) {
          hopBadgeText = (n.hops === 0) ? "Directo (RF)" : `${n.hops} ${n.hops === 1 ? "salto" : "saltos"} (RF)`;
        }
        routeBadge = `<span class="badge badge-ch0">${hopBadgeText}</span>`;
        signalDetails = `<strong>${Number(n.snr).toFixed(1)} dB</strong>${n.rssi !== undefined && n.rssi !== null ? ` <span style="font-size: 0.8rem; color: var(--text-dim);">(${n.rssi} dBm)</span>` : ""}`;
      } else {
        signalDetails = "--";
      }

      // Batería si está disponible (preferir medición INA si existe)
      let batteryStr = "";
      const hasIna = (n.power_ina1 !== undefined && n.power_ina1 !== null) ||
                     (n.power_ina2 !== undefined && n.power_ina2 !== null) ||
                     (n.power_ina3 !== undefined && n.power_ina3 !== null);
      if (hasIna) {
        const rInaVals = [n.power_ina1, n.power_ina2, n.power_ina3]
          .filter(v => v !== undefined && v !== null)
          .map(v => Number(v).toFixed(1));
        batteryStr = `<div class="card-row"><span>Batería (INA):</span><span style="color: var(--primary); font-weight: 600;">🔌 ${rInaVals.join("/")}</span></div>`;
      } else if (n.battery !== undefined && n.battery !== null) {
        const bVal = n.battery > 100 ? "⚡ 100%" : `${n.battery}%`;
        const vVal = (n.voltage !== undefined && n.voltage !== null) ? ` (${Number(n.voltage).toFixed(2)}V)` : "";
        batteryStr = `<div class="card-row"><span>Batería:</span><span style="color: var(--success); font-weight: 600;">${bVal}${vVal}</span></div>`;
      } else if (n.voltage !== undefined && n.voltage !== null) {
        batteryStr = `<div class="card-row"><span>Voltaje:</span><span>${Number(n.voltage).toFixed(2)}V</span></div>`;
      }

      // Carga de Canal y Transmisión al aire (Ch/Tx)
      let chTxStr = "";
      if ((n.channel_util !== undefined && n.channel_util !== null) || (n.air_util_tx !== undefined && n.air_util_tx !== null)) {
        const chVal = (n.channel_util !== undefined && n.channel_util !== null) ? `${Number(n.channel_util).toFixed(1)}%` : "--";
        const txVal = (n.air_util_tx !== undefined && n.air_util_tx !== null) ? `${Number(n.air_util_tx).toFixed(1)}%` : "--";
        chTxStr = `<div class="card-row"><span>Carga (Ch/Tx):</span><span style="font-weight: 600;">${chVal} / ${txVal}</span></div>`;
      }

      // Actividad: telemetría y traces detectados
      let activityItems = [];
      if (n.telemetry_count !== undefined && n.telemetry_count !== null && Number(n.telemetry_count) > 0) {
        activityItems.push(`📊 ${n.telemetry_count} ${Number(n.telemetry_count) === 1 ? "telem." : "telems."}`);
      }
      if (n.traces_detected !== undefined && n.traces_detected !== null && Number(n.traces_detected) > 0) {
        activityItems.push(`📍 ${n.traces_detected} ${Number(n.traces_detected) === 1 ? "trace" : "traces"}`);
      }
      let activityStr = "";
      if (activityItems.length > 0) {
        activityStr = `<div class="card-row"><span>Actividad:</span><span style="font-size: 0.85rem; color: var(--text-dim);">${activityItems.join(" · ")}</span></div>`;
      }

      // Avisos de seguridad si está en auto_reported_nodes
      const reportCount = (n.auto_report_count !== undefined && n.auto_report_count !== null) ? Number(n.auto_report_count) : 0;
      const warningsHtml = reportCount > 0
        ? `<span style="color: #ef4444; font-weight: 600;" title="${n.auto_report_reason ? this.escapeHtml(n.auto_report_reason) : "Avisos de vigilancia"}">⚠️ ${reportCount} ${reportCount === 1 ? "aviso" : "avisos"}</span>`
        : `<span style="color: var(--text-dim);">0 avisos</span>`;

      // Última señal
      let lastSeen = "sin señal";
      if (n.last_seen_sec !== undefined && n.last_seen_sec !== null) {
        const s = n.last_seen_sec;
        if (s < 60) lastSeen = `hace ${s}s`;
        else if (s < 3600) lastSeen = `hace ${Math.floor(s / 60)}m`;
        else if (s < 86400) lastSeen = `hace ${Math.floor(s / 3600)}h ${Math.floor((s % 3600) / 60)}m`;
        else lastSeen = `hace ${Math.floor(s / 86400)}d`;
      } else if (n.last_heard || n.updated_at) {
        lastSeen = this.formatRelativeOrDate(n.last_heard || n.updated_at);
      }

      // Botón de gestión (desmarcar de favoritos o vigilados)
      const manageBtn = isFavTab
        ? `<button class="btn-secondary card-action-btn" style="width: 100%; border-color: rgba(245, 158, 11, 0.4); color: #f59e0b;" onclick="window.dashboard.toggleFavorite('${nodeId}', false)">★ Quitar</button>`
        : `<button class="btn-secondary card-action-btn" style="width: 100%; border-color: rgba(59, 130, 246, 0.4); color: #3b82f6;" onclick="window.dashboard.toggleWatched('${nodeId}', false)">👁️ Quitar</button>`;

      let actionsHtml = "";
      if (hasIna) {
        actionsHtml = `
          <div class="card-actions">
            <div class="card-actions-row">
              <button class="btn-secondary card-action-btn" style="flex: 1;" onclick="window.dashboard.requestTelemetry('${nodeId}', this)">
                🔋 Batería
              </button>
              <button class="btn-secondary card-action-btn" style="flex: 1;" title="Pedir Telemetría de Potencia (INA) por LoRa" onclick="window.dashboard.requestTelemetry('${nodeId}', this, 'pwr')">
                🔌 PWR
              </button>
            </div>
            <div class="card-actions-row">
              <button class="btn-secondary card-action-btn" style="flex: 1;" onclick="window.dashboard.requestTraceTo('${nodeId}', this)">
                📍 Trace
              </button>
              <div style="flex: 1; display: flex;">
                ${manageBtn}
              </div>
            </div>
          </div>
        `;
      } else {
        actionsHtml = `
          <div class="card-actions">
            <div class="card-actions-row">
              <button class="btn-secondary card-action-btn" style="flex: 1;" onclick="window.dashboard.requestTelemetry('${nodeId}', this)">
                🔋 Batería
              </button>
              <button class="btn-secondary card-action-btn" style="flex: 1;" onclick="window.dashboard.requestTraceTo('${nodeId}', this)">
                📍 Trace
              </button>
            </div>
            <div style="width: 100%; display: flex;">
              ${manageBtn}
            </div>
          </div>
        `;
      }

      return `
        <div class="card">
          <div class="card-header">
            <span>${this.escapeHtml(n.name || nodeId)}</span>
            <div style="display: flex; gap: 4px; align-items: center; flex-wrap: wrap;">
              ${routeBadge}
              <span class="badge" style="background: ${isOnline ? "var(--success-bg)" : "var(--danger-bg)"}; color: ${isOnline ? "var(--success)" : "var(--danger)"};">
                ${isOnline ? "ONLINE" : "OFFLINE"}
              </span>
            </div>
          </div>
          <div class="card-row">
            <span>ID Hex / Alias:</span>
            <span style="font-family: monospace;">${this.escapeHtml(nodeId)}${n.short_name ? ` (${this.escapeHtml(n.short_name)})` : ""}</span>
          </div>
          <div class="card-row">
            <span>Calidad / Ruta:</span>
            <span>${signalDetails}</span>
          </div>
          ${batteryStr}
          ${chTxStr}
          ${activityStr}
          <div class="card-row">
            <span>Última señal:</span>
            <span>${lastSeen}</span>
          </div>
          <div class="card-row">
            <span>Avisos de red:</span>
            <span>${warningsHtml}</span>
          </div>
          ${actionsHtml}
        </div>
      `;
    }).join("");
  }

  parseDateTimestamp(val) {
    if (!val) return 0;
    if (typeof val === "number") return val > 10000000000 ? val : val * 1000;
    if (typeof val === "string") {
      const s = val.trim();
      if (!s) return 0;
      if (/^\d+$/.test(s)) {
        const num = parseInt(s, 10);
        return num > 10000000000 ? num : num * 1000;
      }
      let isoStr = s;
      if (!isoStr.endsWith("Z") && !/[+-]\d{2}:?\d{2}$/.test(isoStr)) {
        isoStr = isoStr + "Z";
      }
      const parsed = Date.parse(isoStr);
      return isNaN(parsed) ? 0 : parsed;
    }
    return 0;
  }

  formatRelativeOrDate(val) {
    const ms = this.parseDateTimestamp(val);
    if (!ms) return "--";
    const d = new Date(ms);
    const now = new Date();

    const dateMadrid = d.toLocaleDateString("en-CA", { timeZone: "Europe/Madrid" });
    const nowMadrid = now.toLocaleDateString("en-CA", { timeZone: "Europe/Madrid" });
    const isToday = dateMadrid === nowMadrid;

    if (isToday) {
      return d.toLocaleTimeString("es-ES", {
        timeZone: "Europe/Madrid",
        hour: "2-digit",
        minute: "2-digit",
        second: "2-digit",
      });
    } else {
      const dateParts = d.toLocaleDateString("es-ES", {
        timeZone: "Europe/Madrid",
        day: "2-digit",
        month: "2-digit",
      });
      const timeParts = d.toLocaleTimeString("es-ES", {
        timeZone: "Europe/Madrid",
        hour: "2-digit",
        minute: "2-digit",
      });
      return `${dateParts} ${timeParts}`;
    }
  }

  formatDateOnly(val) {
    const ms = this.parseDateTimestamp(val);
    if (!ms) return "--";
    const d = new Date(ms);
    return d.toLocaleDateString("es-ES", {
      timeZone: "Europe/Madrid",
      day: "2-digit",
      month: "2-digit",
      year: "numeric",
    });
  }

  formatFullDateTime(val) {
    const ms = this.parseDateTimestamp(val);
    if (!ms) return "--";
    const d = new Date(ms);
    const dateParts = d.toLocaleDateString("es-ES", {
      timeZone: "Europe/Madrid",
      day: "2-digit",
      month: "2-digit",
      year: "numeric",
    });
    const timeParts = d.toLocaleTimeString("es-ES", {
      timeZone: "Europe/Madrid",
      hour: "2-digit",
      minute: "2-digit",
      second: "2-digit",
    });
    return `${dateParts} ${timeParts}`;
  }

  // ==========================================================================
  // Renderizado: Traceroutes (Manejo correcto de Fallidos)
  // ==========================================================================
  renderTraceResult(trace, ts) {
    if (!this.tracesGrid) return;

    const timeStr = ts ? this.formatFullDateTime(ts) : this.formatFullDateTime(Date.now());
    const hopsFwd = trace.hops_forward || [];
    
    let fwdStr = "";
    if (trace.success) {
      if (hopsFwd.length > 0) {
        fwdStr = hopsFwd.map(h => `${this.escapeHtml(h.name || h.id)} (${h.snr !== undefined && h.snr !== null ? h.snr + "dB" : ""})`).join(" ➔ ");
      } else {
        const directSnr = trace.snr !== undefined && trace.snr !== null ? ` (SNR: ${Number(trace.snr).toFixed(1)} dB)` : "";
        fwdStr = `Directo / Sin repetidores intermedios${directSnr}`;
      }
    } else {
      fwdStr = `<span style="color: var(--danger);">⚠️ Sin respuesta del nodo destino (Timeout / Sin cobertura)</span>`;
    }

    const cardHtml = `
      <div class="card" style="border-left: 4px solid var(--primary);">
        <div class="card-header">
          <span>Destino: ${this.escapeHtml(trace.to_name || trace.to)}</span>
          <span class="badge" style="background: ${trace.success ? "var(--success-bg)" : "var(--danger-bg)"}; color: ${trace.success ? "var(--success)" : "var(--danger)"};">
            ${trace.success ? "ÉXITO" : "FALLIDO"}
          </span>
        </div>
        <div class="card-row">
          <span>Fecha/Hora:</span>
          <span>${timeStr}</span>
        </div>
        <div style="margin-top: 6px; font-size: 0.85rem;">
          <strong style="color: var(--primary);">Ruta de Ida:</strong>
          <div style="background: var(--bg-main); padding: 6px 10px; border-radius: var(--radius-sm); margin-top: 4px; font-family: monospace; font-size: 0.8rem;">
            ${fwdStr}
          </div>
        </div>
        ${trace.raw_text ? `
          <div style="font-size: 0.75rem; color: var(--text-dim); margin-top: 4px;">
            ${this.escapeHtml(trace.raw_text)}
          </div>` : ""}
      </div>
    `;

    if (this.tracesGrid.innerHTML.includes("No hay traceroutes")) {
      this.tracesGrid.innerHTML = cardHtml;
    } else {
      this.tracesGrid.insertAdjacentHTML("afterbegin", cardHtml);
    }
  }

  // ==========================================================================
  // Renderizado: Auditoría y Estadísticas de Comandos
  // ==========================================================================
  renderAuditData(data) {
    this.auditData = data;
    const summary = data.summary || {};
    const ranking = data.ranking || [];

    // 1. Tarjetas de Resumen
    if (this.auditTotalCmds) this.auditTotalCmds.textContent = summary.total ?? "--";
    if (this.auditTotalPeriod) {
      if (this.auditHours === 1) this.auditTotalPeriod.textContent = "en la última hora";
      else if (this.auditHours) this.auditTotalPeriod.textContent = `en las últimas ${this.auditHours}h`;
      else this.auditTotalPeriod.textContent = "histórico total";
    }
    if (this.auditUniqueNodes) this.auditUniqueNodes.textContent = summary.unique_nodes ?? "--";
    if (this.auditTopCommand) this.auditTopCommand.textContent = summary.top_command ? `/${summary.top_command}` : "N/D";
    if (this.auditTopCommandCount) this.auditTopCommandCount.textContent = summary.top_command_count ? `${summary.top_command_count} peticiones` : "--";
    if (this.auditTopUser) this.auditTopUser.textContent = summary.top_user || "N/D";
    if (this.auditTopUserCount) this.auditTopUserCount.textContent = summary.top_user_count ? `${summary.top_user_count} comandos` : "--";

    // 2. Ranking de Nodos (Top 20)
    if (this.auditRankingTbody) {
      if (ranking.length === 0) {
        this.auditRankingTbody.innerHTML = `
          <tr><td colspan="6" style="text-align: center; color: var(--text-dim); padding: 20px;">No hay comandos registrados en este periodo.</td></tr>
        `;
      } else {
        this.auditRankingTbody.innerHTML = ranking.map((r, idx) => {
          const isHeavy = r.count > 20;
          const warningBadge = isHeavy ? `<span class="badge" style="background: var(--danger-bg); color: var(--danger); margin-left: 4px;">Uso Alto</span>` : "";
          const name = r.name || r.short_name || r.node_id || "Desconocido";
          
          // Formateo de fecha en ranking en Europe/Madrid
          const lastTime = r.last_command_at ? this.formatRelativeOrDate(r.last_command_at) : "--:--";

          return `
            <tr>
              <td style="font-weight: 700; color: var(--text-dim);">${idx + 1}</td>
              <td>
                <strong>${this.escapeHtml(name)}</strong>
                ${r.short_name ? `<span style="font-size: 0.75rem; color: var(--primary); margin-left: 4px;">[${this.escapeHtml(r.short_name)}]</span>` : ""}
                ${warningBadge}
              </td>
              <td style="font-family: monospace; font-size: 0.85rem;">${this.escapeHtml(r.node_id || "")}</td>
              <td><span class="badge" style="background: var(--primary-bg); color: var(--primary); font-weight: 700;">${r.count}</span></td>
              <td><code style="color: var(--warning);">/${this.escapeHtml(r.last_command || "")}</code></td>
              <td style="font-size: 0.8rem; color: var(--text-muted);">${lastTime}</td>
            </tr>
          `;
        }).join("");
      }
    }

    // 3. Registro Cronológico y Paginación
    if (this.lblAuditPage) {
      this.lblAuditPage.textContent = `Página ${this.auditPage}`;
    }
    this.renderAuditLogs();
  }

  renderAuditLogs() {
    if (!this.auditLogsTbody || !this.auditData) return;
    let logs = this.auditData.recent_logs || [];

    if (this.auditSearchQuery) {
      logs = logs.filter(l => {
        const cmd = (l.command || "").toLowerCase();
        const nid = (l.node_id || "").toLowerCase();
        const name = (l.name || "").toLowerCase();
        const sname = (l.short_name || "").toLowerCase();
        return cmd.includes(this.auditSearchQuery) || nid.includes(this.auditSearchQuery) || name.includes(this.auditSearchQuery) || sname.includes(this.auditSearchQuery);
      });
    }

    if (logs.length === 0) {
      this.auditLogsTbody.innerHTML = `
        <tr><td colspan="4" style="text-align: center; color: var(--text-dim); padding: 20px;">No hay registros coincidentes.</td></tr>
      `;
      return;
    }

    this.auditLogsTbody.innerHTML = logs.map(l => {
      const timeStr = l.created_at ? this.formatFullDateTime(l.created_at) : "--";
      const sender = l.short_name || l.name || l.node_id || "N/D";

      return `
        <tr>
          <td style="font-size: 0.8rem; color: var(--text-muted);">${timeStr}</td>
          <td>
            <strong>${this.escapeHtml(sender)}</strong>
            <div style="font-size: 0.75rem; color: var(--text-dim); font-family: monospace;">${this.escapeHtml(l.node_id || "")}</div>
          </td>
          <td><span class="badge" style="background: var(--primary-bg); color: var(--primary);">/${this.escapeHtml(l.command || "")}</span></td>
          <td style="font-size: 0.85rem; color: var(--text-muted);">${this.escapeHtml(l.message || l.parameters || "--")}</td>
        </tr>
      `;
    }).join("");
  }

  // ==========================================================================
  // Módulo 04: Programación de Mensajes y Difusión
  // ==========================================================================
  resetScheduleForm() {
    if (this.formCreateSched) this.formCreateSched.reset();
    if (this.schedEditId) this.schedEditId.value = "";
    if (this.schedFormTitle) this.schedFormTitle.textContent = "Nuevo Mensaje Programado";
    if (this.btnSubmitSched) this.btnSubmitSched.textContent = "Guardar y Programar";
    if (this.schedChAll) this.schedChAll.checked = true;
    document.querySelectorAll(".sched-ch-item").forEach(cb => {
      cb.checked = true;
      cb.disabled = true;
    });
    if (this.schedValWrap) this.schedValWrap.style.display = "block";
    if (this.schedPeriodType) this.schedPeriodType.value = "hours";
    if (this.schedPeriodVal) this.schedPeriodVal.value = 6;
    if (this.schedStartAt) this.schedStartAt.value = "";
    if (this.schedMsgCharcount) this.schedMsgCharcount.textContent = "0 / 500 caracteres";
    if (this.schedMsgPartscount) {
      this.schedMsgPartscount.textContent = "1 parte LoRa (~200 bytes)";
      this.schedMsgPartscount.style.color = "var(--primary)";
    }
  }

  handleCreateSchedule() {
    if (!this.schedMsgText) return;
    const text = this.schedMsgText.value.trim();
    if (!text) {
      this.showToast("Debes escribir un mensaje o comando para programar", "warning");
      return;
    }

    let channels = "all";
    if (this.schedChAll && !this.schedChAll.checked) {
      const selected = Array.from(document.querySelectorAll(".sched-ch-item:checked")).map(cb => parseInt(cb.value, 10));
      channels = selected.length > 0 ? selected : [0];
    }

    const pType = this.schedPeriodType ? this.schedPeriodType.value : "hours";
    const pVal = this.schedPeriodVal ? Math.max(1, parseInt(this.schedPeriodVal.value, 10) || 1) : 1;
    const startAt = (this.schedStartAt && this.schedStartAt.value) ? this.schedStartAt.value : null;
    const editId = this.schedEditId ? this.schedEditId.value : "";

    if (editId) {
      this.sendAction("update_scheduled_message", {
        id: parseInt(editId, 10),
        data: {
          message: text,
          channels: channels,
          period_type: pType,
          period_value: pVal,
          start_at: startAt,
          next_run_at: startAt,
        }
      });
    } else {
      this.sendAction("create_scheduled_message", {
        message: text,
        channels: channels,
        period_type: pType,
        period_value: pVal,
        start_at: startAt,
        enabled: true,
      });
    }
  }

  editSchedule(id) {
    const m = (this.scheduledMessages || []).find(item => item.id === id);
    if (!m) {
      this.showToast("No se encontró la programación", "error");
      return;
    }

    if (this.schedEditId) this.schedEditId.value = m.id;
    if (this.schedFormTitle) this.schedFormTitle.textContent = `Editar Programación #${m.id}`;
    if (this.btnSubmitSched) this.btnSubmitSched.textContent = "Guardar Cambios";

    if (this.schedMsgText) {
      this.schedMsgText.value = m.message || "";
      this.schedMsgText.dispatchEvent(new Event("input"));
    }

    // Configurar selección de canales
    const isAll = (m.channels === "all" || m.channels === "*" || m.channels === '["all"]');
    if (this.schedChAll) {
      this.schedChAll.checked = isAll;
    }

    let chList = [];
    if (!isAll) {
      try {
        chList = typeof m.channels === "string" ? JSON.parse(m.channels) : m.channels;
        if (!Array.isArray(chList)) chList = [parseInt(m.channels, 10)];
      } catch (e) {
        chList = String(m.channels).split(",").map(c => parseInt(c.trim(), 10)).filter(c => !isNaN(c));
      }
    }

    document.querySelectorAll(".sched-ch-item").forEach(cb => {
      const val = parseInt(cb.value, 10);
      cb.disabled = isAll;
      cb.checked = isAll || chList.includes(val);
    });

    // Periodicidad
    if (this.schedPeriodType) {
      this.schedPeriodType.value = m.period_type || "hours";
    }
    if (this.schedValWrap) {
      this.schedValWrap.style.display = (m.period_type === "once") ? "none" : "block";
    }
    if (this.schedPeriodVal) {
      this.schedPeriodVal.value = m.period_value || 1;
    }

    // Fecha/Hora de próximo disparo
    if (this.schedStartAt) {
      const targetDateStr = m.next_run_at || m.start_at || "";
      if (targetDateStr) {
        try {
          const cleanIso = targetDateStr.replace(" ", "T").slice(0, 16);
          this.schedStartAt.value = cleanIso;
        } catch (e) {
          this.schedStartAt.value = "";
        }
      } else {
        this.schedStartAt.value = "";
      }
    }

    if (this.schedFormCard) {
      this.schedFormCard.style.display = "block";
      this.schedFormCard.scrollIntoView({ behavior: "smooth" });
    }
  }

  renderScheduledMessages(messages) {
    this.scheduledMessages = messages || [];
    if (!this.schedulesTbody) return;

    const activeCount = this.scheduledMessages.filter(m => m.enabled).length;
    if (this.countScheds) this.countScheds.textContent = activeCount;

    if (this.scheduledMessages.length === 0) {
      this.schedulesTbody.innerHTML = `
        <tr><td colspan="7" style="text-align: center; color: var(--text-dim); padding: 20px;">No hay mensajes programados actualmente.</td></tr>
      `;
      return;
    }

    this.schedulesTbody.innerHTML = this.scheduledMessages.map(m => {
      const isEnabled = !!m.enabled;
      let chLabel = "Todos";
      if (m.channels !== "all" && m.channels !== "*") {
        try {
          const parsed = typeof m.channels === "string" ? JSON.parse(m.channels) : m.channels;
          if (Array.isArray(parsed)) chLabel = parsed.map(c => `Ch ${c}`).join(", ");
          else chLabel = `Ch ${m.channels}`;
        } catch (e) {
          chLabel = String(m.channels);
        }
      }

      let freqStr = "";
      if (m.period_type === "hours") freqStr = `Cada ${m.period_value} h`;
      else if (m.period_type === "days") freqStr = `Cada ${m.period_value} días`;
      else freqStr = "Una sola vez";

      const lastSent = m.last_sent_at ? this.formatRelativeOrDate(m.last_sent_at) : "Nunca";
      const nextRun = m.next_run_at ? this.formatRelativeOrDate(m.next_run_at) : (isEnabled ? "Inmediato" : "Pausado");

      const isCmd = (m.message || "").trim().startsWith("/") || (m.message || "").trim().startsWith("!");
      const msgDisplay = isCmd
        ? `<span class="badge" style="background: var(--warning-bg); color: var(--warning); margin-right: 6px; font-weight: 700;">⚡ COMANDO</span><code style="color: var(--warning); font-weight: 600; font-size: 0.9rem;">${this.escapeHtml(m.message)}</code>`
        : `<strong>${this.escapeHtml(m.message)}</strong>`;

      return `
        <tr>
          <td>
            <button class="btn-secondary" style="padding: 2px 8px; font-size: 0.75rem; background: ${isEnabled ? "var(--success-bg)" : "var(--danger-bg)"}; color: ${isEnabled ? "var(--success)" : "var(--danger)"};" onclick="window.dashboard.toggleSchedule(${m.id}, ${!isEnabled})">
              ${isEnabled ? "ACTIVO" : "PAUSADO"}
            </button>
          </td>
          <td>
            ${msgDisplay}
          </td>
          <td><span class="badge" style="background: var(--primary-bg); color: var(--primary);">${this.escapeHtml(chLabel)}</span></td>
          <td>${this.escapeHtml(freqStr)}</td>
          <td style="font-size: 0.8rem; color: var(--text-muted);">${lastSent}</td>
          <td style="font-size: 0.8rem; color: var(--primary); font-weight: 600;">${nextRun}</td>
          <td>
            <div style="display: flex; gap: 6px; align-items: center;">
              <button class="btn-secondary" style="padding: 3px 8px; font-size: 0.75rem; color: var(--primary);" title="Editar Programación" onclick="window.dashboard.editSchedule(${m.id})">
                ✏️ Editar
              </button>
              <button class="btn-secondary" style="padding: 3px 8px; font-size: 0.75rem; color: var(--danger);" title="Eliminar Programación" onclick="window.dashboard.deleteSchedule(${m.id})">
                🗑️ Borrar
              </button>
            </div>
          </td>
        </tr>
      `;
    }).join("");
  }

  toggleSchedule(id, enable) {
    this.sendAction("toggle_scheduled_message", { id: id, enabled: enable });
  }

  deleteSchedule(id) {
    if (confirm("¿Estás seguro de que deseas eliminar este mensaje programado?")) {
      this.sendAction("delete_scheduled_message", { id: id });
    }
  }

  // ==========================================================================
  // Módulo 06: Seguridad, Anti-Abuso y Bloqueos
  // ==========================================================================
  handleManualBlock() {
    if (!this.blockNodeId) return;
    const nodeId = this.blockNodeId.value.trim();
    if (!nodeId) {
      this.showToast("Debes especificar un ID o nombre de nodo", "warning");
      return;
    }

    const reason = this.blockReason ? this.blockReason.value.trim() : "Bloqueo manual administrativo";
    const duration = this.blockDuration ? this.blockDuration.value : "permanent";

    let expiresAt = null;
    const now = Date.now();
    if (duration === "1h") expiresAt = new Date(now + 3600 * 1000).toISOString();
    else if (duration === "24h") expiresAt = new Date(now + 24 * 3600 * 1000).toISOString();
    else if (duration === "7d") expiresAt = new Date(now + 7 * 24 * 3600 * 1000).toISOString();

    this.sendAction("block_node_manual", {
      node_id: nodeId,
      reason: reason,
      expires_at: expiresAt,
    });
  }

  loadAutoReportedNodes() {
    const reason = (this.filterAutoreportReason && this.filterAutoreportReason.value !== "all") ? this.filterAutoreportReason.value : null;
    this.sendAction("get_auto_reported_nodes", { reason_code: reason });
  }

  sortAutoReported(col) {
    if (!this.autoReportSortCol) {
      this.autoReportSortCol = "last_detected_at";
      this.autoReportSortDir = "desc";
    }
    if (this.autoReportSortCol === col) {
      this.autoReportSortDir = this.autoReportSortDir === "asc" ? "desc" : "asc";
    } else {
      this.autoReportSortCol = col;
      this.autoReportSortDir = (col === "event_count" || col === "last_detected_at") ? "desc" : "asc";
    }
    this.renderAutoReportedNodes(this.autoReportedNodes, this._totalAutoReported);
  }

  renderAutoReportedNodes(nodes, total) {
    if (nodes) this.autoReportedNodes = nodes;
    if (!this.autoReportedTbody) return;

    if (!this.autoReportSortCol) {
      this.autoReportSortCol = "last_detected_at";
      this.autoReportSortDir = "desc";
    }

    // Filtrar localmente según el select activo para evitar desbordes al recibir updates globales
    const selectedReason = (this.filterAutoreportReason && this.filterAutoreportReason.value !== "all")
      ? this.filterAutoreportReason.value
      : null;

    let listToDisplay = [...(this.autoReportedNodes || [])];
    if (selectedReason) {
      listToDisplay = listToDisplay.filter(n => (n.reason_code || "").toUpperCase() === selectedReason.toUpperCase());
    }

    const count = selectedReason ? listToDisplay.length : (total !== undefined && total !== null ? total : listToDisplay.length);
    if (this.countReportedBadge) this.countReportedBadge.textContent = count;
    if (this.countBlocked) this.countBlocked.textContent = count;

    // Actualizar iconos indicadores de ordenación
    ["reason_code", "name", "event_count", "last_detected_at"].forEach(c => {
      const el = document.getElementById("sort-icon-" + c);
      if (el) {
        el.textContent = (this.autoReportSortCol === c) ? (this.autoReportSortDir === "asc" ? " ▲" : " ▼") : "";
      }
    });

    if (!listToDisplay || listToDisplay.length === 0) {
      const msg = selectedReason
        ? "No hay incidencias para el motivo de reporte seleccionado."
        : "No hay incidencias de mala praxis registradas.";
      this.autoReportedTbody.innerHTML = `
        <tr><td colspan="7" style="text-align: center; color: var(--text-dim); padding: 20px;">${msg}</td></tr>
      `;
      return;
    }

    // Ordenar nodos según columna activa
    const sorted = listToDisplay.sort((a, b) => {
      let vA, vB;
      if (this.autoReportSortCol === "name") {
        vA = (a.name || a.short_name || a.node_id || "").toLowerCase();
        vB = (b.name || b.short_name || b.node_id || "").toLowerCase();
      } else if (this.autoReportSortCol === "event_count") {
        vA = Number(a.event_count || 0);
        vB = Number(b.event_count || 0);
      } else if (this.autoReportSortCol === "reason_code") {
        vA = (a.reason_code || "").toLowerCase();
        vB = (b.reason_code || "").toLowerCase();
      } else {
        vA = a.last_detected_at || "";
        vB = b.last_detected_at || "";
      }
      if (vA < vB) return this.autoReportSortDir === "asc" ? -1 : 1;
      if (vA > vB) return this.autoReportSortDir === "asc" ? 1 : -1;
      return 0;
    });

    const reasonBadges = {
      "EXCESSIVE_HOPS": { icon: "🔀", label: "Saltos Excesivos", bg: "var(--danger-bg)", color: "var(--danger)" },
      "FAST_TELEMETRY": { icon: "⚡", label: "Telemetría Batería", bg: "var(--warning-bg)", color: "var(--warning)" },
      "FAST_POSITION": { icon: "📍", label: "Posición GPS", bg: "var(--warning-bg)", color: "var(--warning)" },
      "FAST_NODEINFO": { icon: "👥", label: "NodeInfo Rápido", bg: "var(--primary-bg)", color: "var(--primary)" },
      "FAST_ENVIRONMENTAL": { icon: "🌡️", label: "Sensores Clima", bg: "var(--warning-bg)", color: "var(--warning)" },
      "FAST_POWER": { icon: "⚡", label: "Sensores Potencia", bg: "var(--warning-bg)", color: "var(--warning)" },
      "FAST_AIR_QUALITY": { icon: "🍃", label: "Calidad Aire", bg: "var(--primary-bg)", color: "var(--primary)" },
      "EXCESSIVE_TRACES": { icon: "📍", label: "Exceso Traceroutes", bg: "var(--danger-bg)", color: "var(--danger)" },
      "COMMAND_SPAM": { icon: "🛑", label: "Spam Comandos", bg: "var(--danger-bg)", color: "var(--danger)" },
    };

    this.autoReportedTbody.innerHTML = sorted.map(n => {
      const bInfo = reasonBadges[n.reason_code] || { icon: "⚠️", label: n.reason_code || "Alerta", bg: "var(--bg-input)", color: "var(--text-muted)" };
      const badgeHtml = `<span class="badge" style="background: ${bInfo.bg}; color: ${bInfo.color}; font-size: 0.75rem;">${bInfo.icon} ${bInfo.label}</span>`;
      
      const lastSeenStr = this.formatRelativeOrDate(n.last_detected_at);
      const isIgnored = !!n.is_ignored_bot;
      const isFwBlocked = !!n.is_blocked_fw;

      let statusBadges = [];
      if (isIgnored) statusBadges.push(`<span class="badge" style="background: var(--danger-bg); color: var(--danger);">Ignorado Bot</span>`);
      if (isFwBlocked) statusBadges.push(`<span class="badge" style="background: var(--warning-bg); color: var(--warning);">Bloqueado Radio</span>`);
      if (statusBadges.length === 0) statusBadges.push(`<span class="badge" style="background: var(--bg-input); color: var(--text-dim);">Vigilado</span>`);

      return `
        <tr>
          <td>${badgeHtml}</td>
          <td>
            <strong>${this.escapeHtml(n.name || n.short_name || n.node_id)}</strong>
            <div style="font-family: monospace; font-size: 0.75rem; color: var(--text-dim);">${this.escapeHtml(n.node_id)}</div>
          </td>
          <td style="font-size: 0.85rem; color: var(--text-muted);">${this.escapeHtml(n.reason_desc || "--")}</td>
          <td style="text-align: center; font-weight: 700; color: ${n.event_count > 5 ? "var(--danger)" : "var(--primary)"};">${n.event_count}</td>
          <td style="font-size: 0.8rem; color: var(--text-dim);">${lastSeenStr}</td>
          <td><div style="display: flex; gap: 4px; flex-wrap: wrap;">${statusBadges.join("")}</div></td>
          <td>
            <div style="display: flex; gap: 6px; justify-content: center; flex-wrap: wrap;">
              <button class="btn-secondary" style="padding: 3px 8px; font-size: 0.75rem; ${isIgnored ? "color: var(--success);" : "color: var(--danger);"}" onclick="window.dashboard.toggleIgnoreNode('${n.node_id}', ${!isIgnored})">
                ${isIgnored ? "✅ Atender" : "🚫 Ignorar"}
              </button>
              <button class="btn-secondary" style="padding: 3px 8px; font-size: 0.75rem; ${isFwBlocked ? "color: var(--success);" : "color: var(--warning);"}" onclick="window.dashboard.toggleFwBlockNode('${n.node_id}', ${!isFwBlocked})">
                ${isFwBlocked ? "🔓 Desbloquear" : "🔒 Bloquear Radio"}
              </button>
            </div>
          </td>
        </tr>
      `;
    }).join("");
  }

  toggleIgnoreNode(nodeId, isIgnored) {
    this.sendAction("set_node_bot_ignored", { node_id: nodeId, is_ignored: isIgnored });
  }

  toggleFwBlockNode(nodeId, isBlocked) {
    this.sendAction("set_node_fw_blocked", { node_id: nodeId, is_blocked: isBlocked });
  }

  renderBlockedNodes(nodes) {
    this.blockedNodes = nodes || [];
    if (!this.blockedNodesTbody) return;

    const activeCount = this.blockedNodes.filter(n => n.active).length;
    if (this.countBlocked) this.countBlocked.textContent = activeCount;

    if (this.blockedNodes.length === 0) {
      this.blockedNodesTbody.innerHTML = `
        <tr><td colspan="6" style="text-align: center; color: var(--text-dim); padding: 20px;">No hay nodos bloqueados actualmente.</td></tr>
      `;
      return;
    }

    this.blockedNodesTbody.innerHTML = this.blockedNodes.map(n => {
      const isActive = !!n.active;
      const typeBadge = n.block_type === "auto"
        ? `<span class="badge" style="background: var(--warning-bg); color: var(--warning);">AUTO</span>`
        : `<span class="badge" style="background: var(--danger-bg); color: var(--danger);">MANUAL</span>`;
      
      const createdStr = this.formatRelativeOrDate(n.created_at);
      const expiresStr = n.expires_at ? this.formatRelativeOrDate(n.expires_at) : `<span style="color: var(--text-dim);">Permanente</span>`;

      return `
        <tr>
          <td>${typeBadge}</td>
          <td>
            <strong>${this.escapeHtml(n.node_name || n.node_id)}</strong>
            <div style="font-family: monospace; font-size: 0.75rem; color: var(--text-dim);">${this.escapeHtml(n.node_id)}</div>
          </td>
          <td style="font-size: 0.85rem; color: var(--text-muted);">${this.escapeHtml(n.reason || "--")}</td>
          <td style="font-size: 0.8rem; color: var(--text-dim);">${createdStr}</td>
          <td style="font-size: 0.8rem; color: var(--primary);">${expiresStr}</td>
          <td>
            ${isActive ? `
              <button class="btn-secondary" style="padding: 3px 8px; font-size: 0.75rem; color: var(--success);" onclick="window.dashboard.unblockNode('${n.node_id}')">
                Desbloquear
              </button>
            ` : `<span style="color: var(--text-dim); font-size: 0.8rem;">Inactivo</span>`}
          </td>
        </tr>
      `;
    }).join("");
  }

  unblockNode(nodeId) {
    this.sendAction("unblock_node", { node_id: nodeId });
  }

  renderAbuseLogs(logs) {
    this.abuseLogs = logs || [];
    if (!this.abuseLogsTbody) return;

    if (this.abuseLogs.length === 0) {
      this.abuseLogsTbody.innerHTML = `
        <tr><td colspan="5" style="text-align: center; color: var(--text-dim); padding: 20px;">No hay registros de abusos o saturación recientes.</td></tr>
      `;
      return;
    }

    this.abuseLogsTbody.innerHTML = this.abuseLogs.map(l => {
      const timeStr = l.created_at ? this.formatFullDateTime(l.created_at) : "--";
      return `
        <tr>
          <td style="font-size: 0.8rem; color: var(--text-muted);">${timeStr}</td>
          <td style="font-family: monospace; font-size: 0.85rem;">${this.escapeHtml(l.node_id)}</td>
          <td><span class="badge" style="background: var(--danger-bg); color: var(--danger);">${this.escapeHtml(l.action_taken || "bloqueo")}</span></td>
          <td>${l.command ? `<code style="color: var(--warning);">/${this.escapeHtml(l.command)}</code>` : "--"}</td>
          <td style="font-size: 0.85rem; color: var(--text-muted);">${this.escapeHtml(l.reason || "--")}</td>
        </tr>
      `;
    }).join("");
  }

  // ==========================================================================
  // Renderizado: Encuestas Comunitarias (Pestaña 5)
  // ==========================================================================
  renderPolls(polls) {
    this.pollsData = polls || [];
    if (!this.pollsList) return;

    const activeCount = this.pollsData.filter(p => p.status === "active").length;
    if (this.countPolls) this.countPolls.textContent = activeCount;

    let filtered = this.pollsData;
    if (this.currentPollFilter === "active") {
      filtered = filtered.filter(p => p.status === "active");
    } else if (this.currentPollFilter === "closed") {
      filtered = filtered.filter(p => p.status === "closed");
    }

    if (filtered.length === 0) {
      this.pollsList.innerHTML = `
        <div class="card" style="text-align: center; color: var(--text-dim); padding: 30px;">
          No hay encuestas ${this.currentPollFilter === "active" ? "activas" : (this.currentPollFilter === "closed" ? "cerradas" : "")} en el registro.
        </div>
      `;
      return;
    }

    this.pollsList.innerHTML = filtered.map(p => {
      const isActive = p.status === "active";
      const options = p.options || [];
      const counts = p.counts || [];
      const total = p.total_votes || 0;

      const badgeStatus = isActive
        ? `<span class="badge" style="background: rgba(34, 197, 94, 0.15); color: var(--success); font-weight: 600;">🟢 Vigente (${this.formatRelativeOrDate(p.ends_at)})</span>`
        : `<span class="badge" style="background: var(--bg-input); color: var(--text-dim);">⚪ Finalizada / Cerrada</span>`;

      const optsHtml = options.map((opt, idx) => {
        const c = counts[idx] || 0;
        const pct = total > 0 ? Math.round((c / total) * 100) : 0;
        return `
          <div style="margin-bottom: 10px;">
            <div style="display: flex; justify-content: space-between; font-size: 0.85rem; margin-bottom: 4px;">
              <span><strong style="color: var(--primary); font-family: monospace;">${idx + 1}.</strong> ${this.escapeHtml(opt)}</span>
              <span><strong>${c}</strong> votos (${pct}%)</span>
            </div>
            <div style="background: var(--bg-main); height: 9px; border-radius: 4px; overflow: hidden;">
              <div style="background: ${isActive ? "var(--primary)" : "var(--text-dim)"}; height: 100%; width: ${pct}%; transition: width 0.3s ease;"></div>
            </div>
          </div>
        `;
      }).join("");

      const author = p.owner_node_id && p.owner_node_id !== "web_admin" ? `Nodo ${this.escapeHtml(p.owner_node_id)}` : "Web / Administrador";
      const createdStr = this.formatRelativeOrDate(p.created_at);

      return `
        <div class="card">
          <div class="card-header" style="flex-wrap: wrap; gap: 8px;">
            <div style="display: flex; align-items: center; gap: 8px;">
              <span style="font-weight: 700; color: var(--primary); font-family: monospace;">Encuesta #${p.id}</span>
              ${badgeStatus}
            </div>
            <span class="badge" style="background: var(--primary-bg); color: var(--primary); font-weight: 600;">🗳️ ${total} votos emitidos</span>
          </div>
          
          <div style="font-weight: 600; margin-bottom: 14px; font-size: 1.05rem; line-height: 1.4;">
            ${this.escapeHtml(p.question)}
          </div>

          <div style="margin-bottom: 14px;">
            ${optsHtml}
          </div>

          <div style="display: flex; justify-content: space-between; align-items: center; font-size: 0.75rem; color: var(--text-dim); border-top: 1px solid var(--border); padding-top: 10px; flex-wrap: wrap; gap: 8px;">
            <div>
              Iniciada por <strong>${author}</strong> · ${createdStr}
            </div>
            <div style="display: flex; gap: 6px;">
              <button class="btn-secondary" style="padding: 4px 8px; font-size: 0.75rem;" title="Publicar recordatorio en canales LoRa" onclick="window.dashboard.openPollReminderModal(${p.id})">
                📢 Recordatorio
              </button>
              ${isActive ? `
                <button class="btn-secondary" style="padding: 4px 8px; font-size: 0.75rem; color: var(--warning);" title="Cerrar votación" onclick="window.dashboard.closePoll(${p.id})">
                  🔒 Cerrar
                </button>
              ` : ""}
              <button class="btn-secondary" style="padding: 4px 8px; font-size: 0.75rem; color: var(--danger);" title="Eliminar encuesta y votos" onclick="window.dashboard.deletePoll(${p.id})">
                🗑️ Borrar
              </button>
            </div>
          </div>
        </div>
      `;
    }).join("");
  }

  openPollReminderModal(pollId) {
    const poll = (this.pollsData || []).find(p => p.id === pollId);
    if (!poll) return;

    if (this.reminderPollId) this.reminderPollId.value = poll.id;
    if (this.modalPollReminder) this.modalPollReminder.style.display = "flex";

    const options = poll.options || [];
    const opsStr = options.map((op, i) => `${i + 1}. ${op}`).join(" | ");
    const previewMsg = `🗳️ [Recordatorio Encuesta #${poll.id}] ${poll.question}\n${opsStr}\n👉 Vota con: /encuesta votar ${poll.id} <1-${options.length}>`;

    if (this.reminderPreviewText) this.reminderPreviewText.textContent = previewMsg;

    // Renderizar opciones de canal
    this.renderPollChannelCheckboxes();
  }

  closePoll(pollId) {
    if (confirm(`¿Seguro que deseas cerrar la encuesta #${pollId}? No se admitirán más votos.`)) {
      this.sendAction("close_poll", { poll_id: pollId });
    }
  }

  deletePoll(pollId) {
    if (confirm(`¿Seguro que deseas ELIMINAR definitivamente la encuesta #${pollId} y todos sus votos?`)) {
      this.sendAction("delete_poll", { poll_id: pollId });
    }
  }

  // ==========================================================================
  // Renderizado: Meteorología, Mar y Astronomía (Pestaña 6)
  // ==========================================================================
  getWeatherIcon(str) {
    if (!str) return "🌤️";
    const s = str.toLowerCase();
    if (s.includes("despejado") || s.includes("sol")) return "☀️";
    if (s.includes("poco nuboso") || s.includes("intervalos")) return "🌤️";
    if (s.includes("nuboso") || s.includes("cubierto")) return "☁️";
    if (s.includes("tormenta")) return "⛈️";
    if (s.includes("lluvia") || s.includes("chubasc") || s.includes("llovizn")) return "🌧️";
    if (s.includes("nieve")) return "🌨️";
    if (s.includes("niebla") || s.includes("bruma")) return "🌫️";
    return "⛅";
  }

  renderWeatherFull(data) {
    if (!data) return;

    // 1. Mareas
    if (this.tidesContent) {
      const t = data.tides || {};
      let eventsHtml = "";

      if (t.events && Array.isArray(t.events) && t.events.length > 0) {
        eventsHtml = t.events.map(ev => {
          const isPlea = (ev.type || "").toLowerCase().includes("plea") || ev.type === "high";
          const icon = isPlea ? "🌊" : "🔻";
          const typeName = isPlea ? "Pleamar" : "Bajamar";
          const hStr = ev.height !== undefined && ev.height !== null ? `(${Number(ev.height).toFixed(2)}m)` : "";
          return `<div style="display: inline-block; margin-right: 12px; font-weight: 500;">${icon} <strong>${typeName}</strong> ${ev.time} ${hStr}</div>`;
        }).join("");
      } else if (t.extremes && Array.isArray(t.extremes) && t.extremes.length > 0) {
        eventsHtml = t.extremes.map(ev => {
          const isPlea = ev.type === "high" || (ev.type || "").toLowerCase().includes("plea");
          const icon = isPlea ? "🌊" : "🔻";
          const typeName = isPlea ? "Pleamar" : "Bajamar";
          const timeStr = typeof ev.time === "string" && ev.time.includes("T") ? ev.time.split("T")[1].substring(0, 5) : String(ev.time || "");
          const hStr = ev.height !== undefined && ev.height !== null ? `(${Number(ev.height).toFixed(2)}m)` : "";
          return `<div style="display: inline-block; margin-right: 12px; font-weight: 500;">${icon} <strong>${typeName}</strong> ${timeStr} ${hStr}</div>`;
        }).join("");
      }

      if (eventsHtml) {
        const coefStr = t.coefficient ? ` · Coef: <strong>${t.coefficient}</strong>` : "";
        const sourceStr = t.source ? `<div style="font-size: 0.75rem; color: var(--text-dim); margin-top: 6px;">Fuente: ${this.escapeHtml(t.source)} ${t.location ? "(" + t.location + ")" : ""}</div>` : "";
        this.tidesContent.innerHTML = `
          <div>${eventsHtml} ${coefStr}</div>
          ${sourceStr}
        `;
        if (this.tidesBadge) this.tidesBadge.textContent = t.location || "En Vivo";
      } else if (t.summary) {
        this.tidesContent.innerHTML = `<div>${this.escapeHtml(t.summary)}</div>`;
        if (this.tidesBadge) this.tidesBadge.textContent = t.location || "En Vivo";
      } else {
        this.tidesContent.innerHTML = `<div style="color: var(--text-dim);">Sin datos de mareas astronómicas recientes.</div>`;
      }
    }

    // 2. Ciclo Lunar
    if (this.moonContent) {
      const m = data.moon || {};
      if (m.phase_name) {
        this.moonContent.innerHTML = `
          <div style="font-size: 1rem; font-weight: 600; color: #c084fc; margin-bottom: 4px;">
            ${this.escapeHtml(m.phase_name)} (${m.illumination_pct}% iluminada)
          </div>
          <div style="font-size: 0.8rem; color: var(--text-muted);">
            Tendencia: <strong>${this.escapeHtml(m.tendency || "creciente")}</strong>
          </div>
          <div style="font-size: 0.75rem; color: var(--text-dim); margin-top: 6px;">
            🌕 Próx. Llena: <strong>${m.next_full || "--"}</strong> · 🌑 Próx. Nueva: <strong>${m.next_new || "--"}</strong>
          </div>
        `;
      } else {
        this.moonContent.innerHTML = `<div style="color: var(--text-dim);">Calculando fase lunar...</div>`;
      }
    }

    // 3. Sol y Luz Diurna
    if (this.sunContent) {
      const s = data.sun || {};
      if (s.sunrise) {
        this.sunContent.innerHTML = `
          <div style="font-size: 0.95rem; font-weight: 600; color: #facc15; margin-bottom: 4px;">
            🌅 Orto: ${s.sunrise} · 🌇 Ocaso: ${s.sunset}
          </div>
          <div style="font-size: 0.8rem; color: var(--text-muted);">
            Luz diurna: <strong>${s.day_length}</strong> (${this.escapeHtml(s.name || "Zona Local")})
          </div>
        `;
      } else {
        this.sunContent.innerHTML = `<div style="color: var(--text-dim);">Calculando orto y ocaso...</div>`;
      }
    }

    // 4. Vigilancia Maremoto
    if (this.tsunamiContent) {
      const ts = data.tsunami || {};
      if (ts.years !== undefined) {
        this.tsunamiContent.innerHTML = `
          <div style="font-size: 0.85rem; font-weight: 500; margin-bottom: 4px;">
            Han pasado <strong>${ts.years} años, ${ts.months} meses y ${ts.days} días</strong>
          </div>
          <div style="font-size: 0.75rem; color: var(--text-dim);">
            Desde el gran maremoto de Cádiz y Chipiona (1/11/1755).
          </div>
        `;
        if (this.tsunamiBadge) this.tsunamiBadge.textContent = ts.status || "Normal";
      } else {
        this.tsunamiContent.innerHTML = `<div style="color: var(--text-dim);">Sin registros históricos.</div>`;
      }
    }

    // 5. Predicción Horaria (24h)
    if (this.weatherHourlyContent) {
      const hData = data.hourly || {};
      const hJson = hData.data || {};
      const periods = hJson.horas || hJson.periodos || [];

      if (this.weatherHourlyCity) {
        this.weatherHourlyCity.textContent = hData.city_name ? `AEMET · ${hData.city_name}` : "AEMET Horaria";
      }

      if (Array.isArray(periods) && periods.length > 0) {
        const hourlyItemsHtml = periods.slice(0, 16).map(item => {
          const hourStr = item.hora || item.periodo || "--:--";
          const tempStr = item.temperatura !== undefined ? `${item.temperatura}°` : "--";
          const rainStr = item.prob_precipitacion !== undefined ? `${item.prob_precipitacion}%` : "";
          const skyStr = item.estado_cielo_desc || item.cielo || "";
          const icon = this.getWeatherIcon(skyStr);

          return `
            <div style="display: inline-flex; flex-direction: column; align-items: center; min-width: 68px; padding: 8px 6px; background: var(--bg-input); border-radius: 8px; margin-right: 8px; text-align: center;">
              <span style="font-size: 0.75rem; color: var(--text-dim);">${hourStr}</span>
              <span style="font-size: 1.3rem; margin: 3px 0;">${icon}</span>
              <strong style="font-size: 0.9rem; color: var(--primary);">${tempStr}</strong>
              ${rainStr ? `<span style="font-size: 0.7rem; color: #38bdf8;">💧 ${rainStr}</span>` : ""}
            </div>
          `;
        }).join("");

        this.weatherHourlyContent.innerHTML = `
          <div style="display: flex; gap: 4px; overflow-x: auto; padding-bottom: 4px;">
            ${hourlyItemsHtml}
          </div>
        `;
      } else if (hData.summary_24h) {
        this.weatherHourlyContent.innerHTML = `
          <div style="font-size: 0.85rem; color: var(--text-muted); padding: 6px 10px;">
            ${this.escapeHtml(hData.summary_24h)}
          </div>
        `;
      } else {
        this.weatherHourlyContent.innerHTML = `
          <div style="color: var(--text-dim); padding: 10px;">Previsión horaria no disponible temporalmente en AEMET.</div>
        `;
      }
    }

    // 6. Tablas de Días Futuros por Ubicaciones Guardadas
    if (this.weatherLocationsContainer) {
      const locations = data.locations || [];
      if (locations.length === 0) {
        this.weatherLocationsContainer.innerHTML = `
          <div class="card" style="text-align: center; color: var(--text-dim); padding: 30px;">
            No hay predicciones meteorológicas registradas en la base de datos.
          </div>
        `;
      } else {
        this.weatherLocationsContainer.innerHTML = locations.map(loc => {
          const locName = loc.city_name || loc.province || "Municipio";
          const provName = loc.province ? `(${loc.province})` : "";
          const updatedStr = this.formatRelativeOrDate(loc.created_at);

          const daysData = (loc.data && Array.isArray(loc.data.dias)) ? loc.data.dias : [];
          let tableRowsHtml = "";

          if (daysData.length > 0) {
            tableRowsHtml = daysData.slice(0, 7).map(d => {
              const dateStr = d.fecha ? d.fecha.substring(0, 10) : "--";
              const dayName = d.dia_semana || (d.fecha ? new Date(d.fecha).toLocaleDateString("es-ES", { weekday: "short" }) : "");
              const skyDesc = d.estado_cielo_desc || d.cielo || "Despejado";
              const icon = this.getWeatherIcon(skyDesc);
              const minT = d.temp_min !== undefined ? `${d.temp_min}°C` : "--";
              const maxT = d.temp_max !== undefined ? `${d.temp_max}°C` : "--";
              const rain = d.prob_precipitacion !== undefined ? `${d.prob_precipitacion}%` : "--";
              const wind = d.viento_velocidad ? `${d.viento_velocidad} km/h ${d.viento_direccion || ""}` : "--";

              return `
                <tr>
                  <td style="font-weight: 600; text-transform: capitalize;">${dayName} <span style="font-size: 0.75rem; color: var(--text-dim); font-weight: normal;">${dateStr}</span></td>
                  <td><span style="font-size: 1.1rem; margin-right: 4px;">${icon}</span> ${this.escapeHtml(skyDesc)}</td>
                  <td><span style="color: #38bdf8;">${minT}</span> / <strong style="color: var(--danger);">${maxT}</strong></td>
                  <td>${rain !== "--" ? `<span style="color: #38bdf8;">💧 ${rain}</span>` : "--"}</td>
                  <td style="font-size: 0.8rem; color: var(--text-muted);">${wind}</td>
                </tr>
              `;
            }).join("");
          }

          const summaryText = loc.summary_7d || loc.summary_3d || loc.content || "";

          return `
            <div class="card">
              <div class="card-header">
                <div>
                  <span style="font-size: 1.05rem; font-weight: 700; color: var(--primary);">📍 ${this.escapeHtml(locName)}</span>
                  <span style="font-size: 0.85rem; color: var(--text-muted); margin-left: 6px;">${this.escapeHtml(provName)}</span>
                </div>
                <span class="badge" style="background: var(--bg-input); color: var(--text-dim); font-size: 0.75rem;">Actualizado ${updatedStr}</span>
              </div>

              ${tableRowsHtml ? `
                <div class="table-container" style="margin-bottom: 12px;">
                  <table>
                    <thead>
                      <tr>
                        <th>Día / Fecha</th>
                        <th>Estado del Cielo</th>
                        <th>Temp. Mín / Máx</th>
                        <th>Lluvia %</th>
                        <th>Viento</th>
                      </tr>
                    </thead>
                    <tbody>
                      ${tableRowsHtml}
                    </tbody>
                  </table>
                </div>
              ` : ""}

              ${summaryText ? `
                <div style="font-size: 0.85rem; color: var(--text-muted); line-height: 1.6; background: var(--bg-input); padding: 12px; border-radius: 6px; white-space: pre-wrap;">
                  📝 <strong>Resumen Oficial AEMET:</strong>\n${this.escapeHtml(summaryText)}
                </div>
              ` : ""}
            </div>
          `;
        }).join("");
      }
    }

    // 7. Avisos / Alertas AEMET
    if (this.weatherAlertsContent && this.weatherAlertsCount) {
      const alerts = data.alerts || [];
      this.weatherAlertsCount.textContent = `${alerts.length} ${alerts.length === 1 ? "aviso" : "avisos"}`;
      this.weatherAlertsCount.style.background = alerts.length > 0 ? "var(--warning-bg)" : "var(--bg-input)";
      this.weatherAlertsCount.style.color = alerts.length > 0 ? "var(--warning)" : "var(--text-dim)";

      if (alerts.length === 0) {
        this.weatherAlertsContent.innerHTML = `<div style="color: var(--text-dim);">✅ No hay avisos meteorológicos activos registrados en la zona.</div>`;
      } else {
        this.weatherAlertsContent.innerHTML = alerts.map(a => {
          const timeStr = this.formatRelativeOrDate(a.created_at);
          return `
            <div style="padding: 8px 10px; background: var(--bg-input); border-left: 4px solid var(--warning); border-radius: 4px; margin-bottom: 8px;">
              <div style="font-weight: 600; font-size: 0.9rem; color: var(--warning);">
                ⚠️ ${this.escapeHtml(a.province || "Alerta")} · <span style="font-size: 0.75rem; color: var(--text-dim);">${timeStr}</span>
              </div>
              <div style="font-size: 0.85rem; color: var(--text-muted); margin-top: 4px; line-height: 1.4;">
                ${this.escapeHtml(a.message || a.data_raw || "Aviso activo")}
              </div>
            </div>
          `;
        }).join("");
      }
    }

    // 8. Actividad Sísmica Oficial (IGN)
    if (this.weatherEarthquakesContent && this.weatherEarthquakesCount) {
      const eq = data.earthquakes || {};
      const events = Array.isArray(eq.events) ? eq.events : [];
      const total = eq.total !== undefined ? eq.total : events.length;
      const highest = (eq.highest_alert_level || "").toLowerCase();
      const maxMag = eq.max_magnitude !== undefined && eq.max_magnitude !== null ? ` · Máx M${Number(eq.max_magnitude).toFixed(1)}` : "";

      this.weatherEarthquakesCount.textContent = `${total} ${total === 1 ? "sismo" : "sismos"}${maxMag}`;
      if (highest === "high") {
        this.weatherEarthquakesCount.style.background = "var(--danger-bg, rgba(239,68,68,0.15))";
        this.weatherEarthquakesCount.style.color = "var(--danger, #ef4444)";
      } else if (highest === "medium") {
        this.weatherEarthquakesCount.style.background = "var(--warning-bg)";
        this.weatherEarthquakesCount.style.color = "var(--warning)";
      } else {
        this.weatherEarthquakesCount.style.background = "var(--bg-input)";
        this.weatherEarthquakesCount.style.color = "var(--text-dim)";
      }

      if (events.length === 0) {
        this.weatherEarthquakesContent.innerHTML = `<div style="color: var(--text-dim);">✅ Sin terremotos registrados por el IGN en los últimos ${eq.window_days || 10} días.</div>`;
      } else {
        const rowsHtml = events.map(ev => {
          const lv = (ev.alert_level || "low").toLowerCase();
          const badgeColor = lv === "high" ? "#ef4444" : (lv === "medium" ? "#f59e0b" : "#94a3b8");
          const magTxt = ev.magnitude !== undefined && ev.magnitude !== null ? `M${Number(ev.magnitude).toFixed(1)}` : "--";
          const distTxt = ev.distance_km !== undefined && ev.distance_km !== null ? `${Number(ev.distance_km).toFixed(0)} km` : "--";
          const depthTxt = ev.depth_km !== undefined && ev.depth_km !== null ? `${Number(ev.depth_km).toFixed(0)} km` : "--";
          const timeTxt = this.formatRelativeOrDate(ev.occurred_at);
          const feltBadge = ev.is_felt ? ` <span class="badge" style="background: rgba(245,158,11,0.15); color: #f59e0b; font-size: 0.7rem;">Sentido${ev.max_intensity ? " " + this.escapeHtml(ev.max_intensity) : ""}</span>` : "";
          const safeUrl = (typeof ev.detail_url === "string" && ev.detail_url.startsWith("https://")) ? ev.detail_url : "";
          const locHtml = safeUrl
            ? `<a href="${this.escapeHtml(safeUrl)}" target="_blank" rel="noopener noreferrer" style="color: var(--primary); text-decoration: none;">${this.escapeHtml(ev.location || "--")}</a>`
            : this.escapeHtml(ev.location || "--");

          return `
            <tr>
              <td><strong style="color: ${badgeColor};">${magTxt}</strong>${ev.magnitude_type ? ` <span style="font-size: 0.7rem; color: var(--text-dim);">${this.escapeHtml(ev.magnitude_type)}</span>` : ""}</td>
              <td>${locHtml}${feltBadge}</td>
              <td>${distTxt}</td>
              <td>${depthTxt}</td>
              <td style="font-size: 0.8rem; color: var(--text-dim);">${timeTxt}</td>
            </tr>
          `;
        }).join("");

        this.weatherEarthquakesContent.innerHTML = `
          <div class="table-container">
            <table>
              <thead>
                <tr>
                  <th>Mag.</th>
                  <th>Localización</th>
                  <th>Distancia</th>
                  <th>Prof.</th>
                  <th>Fecha</th>
                </tr>
              </thead>
              <tbody>${rowsHtml}</tbody>
            </table>
          </div>
          <div style="font-size: 0.75rem; color: var(--text-dim); margin-top: 8px;">
            Fuente: Instituto Geográfico Nacional (IGN) — CC BY 4.0
          </div>
        `;
      }
    }
  }

  // ==========================================================================
  // Guía Interactiva de Comandos (Pestaña 9)
  // ==========================================================================
  renderCommandsGuide(filterText = "") {
    if (!this.commandsContainer) return;

    const query = (filterText || "").toLowerCase().trim();

    const categories = [
      {
        title: "🌦️ Meteorología, Marítimo y Naturaleza",
        commands: [
          {
            name: "/tiempo",
            alias: "/weather",
            inGroup: true,
            desc: "Predicción meteorológica del día actual para la provincia o municipio configurado.",
            usage: "/tiempo",
            examples: ["/tiempo", "/tiempo real", "/tiempo sevilla"],
          },
          {
            name: "/prevision",
            inGroup: true,
            desc: "Previsión meteorológica por periodos: 3 días (defecto), mañana, 1-7 días o 1-12 horas.",
            usage: "/prevision [mañana | X dias | X horas]",
            examples: ["/prevision", "/prevision mañana", "/prevision 4 dias", "/prevision 6 horas"],
          },
          {
            name: "/marea",
            inGroup: true,
            desc: "Pleamares y bajamares del día. Con /marea mar consulta el boletín marítimo costero de Cádiz.",
            usage: "/marea [mar | costa]",
            examples: ["/marea", "/marea mar"],
          },
          {
            name: "/avisos",
            inGroup: true,
            desc: "Alertas meteorológicas oficiales vigentes emitidas por Meteoalerta / AEMET con color y vigencia.",
            usage: "/avisos",
            examples: ["/avisos"],
          },
          {
            name: "/sol",
            inGroup: true,
            desc: "Horas de orto (amanecer), ocaso (atardecer) y duración solar del día (cálculo 100% offline).",
            usage: "/sol",
            examples: ["/sol"],
          },
          {
            name: "/luna",
            inGroup: true,
            desc: "Fase lunar actual, porcentaje de iluminación y próximas fases lunares (100% offline).",
            usage: "/luna",
            examples: ["/luna"],
          },
          {
            name: "/boletin",
            inGroup: true,
            desc: "Resumen consolidado en 2 partes: Sol, Luna, Tiempo Provincial, Mareas costeras y Avisos.",
            usage: "/boletin [matinal | vespertino]",
            examples: ["/boletin", "/boletin matinal", "/boletin vespertino"],
          },
          {
            name: "/maremoto",
            inGroup: true,
            desc: "Contador histórico y efeméride del maremoto de 1755 en Chipiona y costas de Cádiz.",
            usage: "/maremoto",
            examples: ["/maremoto"],
          },
        ],
      },
      {
        title: "📻 Red Meshtastic, Repetidores y Enlaces",
        commands: [
          {
            name: "/ping",
            alias: "/test",
            inGroup: true,
            desc: "Comprueba recepción, SNR, RSSI y número de saltos (hops) directos o repetidos.",
            usage: "/ping",
            examples: ["/ping", "/test"],
          },
          {
            name: "/routers",
            alias: "/repetidores",
            inGroup: true,
            desc: "Estado de repetidores y routers clave de la malla (tiempo desde último contacto, saltos y SNR).",
            usage: "/routers",
            examples: ["/routers", "/repetidores"],
          },
          {
            name: "/snr",
            inGroup: true,
            desc: "Calidad de señal del nodo pasarela/base (RAU0) y media general de SNR de la malla RF.",
            usage: "/snr",
            examples: ["/snr"],
          },
          {
            name: "/nodos",
            inGroup: true,
            desc: "Conteo total de nodos descubiertos en la base de datos (RF, MQTT y activos en las últimas 24h).",
            usage: "/nodos",
            examples: ["/nodos"],
          },
        ],
      },
      {
        title: "🤖 Asistente de IA y Comunidad",
        commands: [
          {
            name: "/ia",
            inGroup: true,
            desc: "Asistente de emergencias impulsado por IA mínima (RAG) con cola secuencial y memoria por nodo.",
            usage: "/ia <pregunta> | /ia reset",
            examples: ["/ia primeros auxilios", "/ia reset"],
          },
          {
            name: "/chiste",
            inGroup: true,
            desc: "Cuenta un chiste aleatorio del repositorio o añade una nueva propuesta comunitaria.",
            usage: "/chiste | /chiste add <texto>",
            examples: ["/chiste", "/chiste add ¿Qué le dice un bit a otro? Nos vemos en el bus."],
          },
          {
            name: "/encuesta",
            inGroup: true,
            desc: "Sistema de encuestas y votaciones comunitarias por radio en la malla LoRa.",
            usage: "/encuesta [nueva | voto | ver | lista | cerrar]",
            examples: ["/encuesta ver", "/encuesta voto 1", "/encuesta nueva ¿Quedada? | Sí | No"],
          },
          {
            name: "/dado",
            inGroup: true,
            desc: "Tirada de dados aleatorios (1d6 por defecto, N caras o formato NdM).",
            usage: "/dado [N | NdM]",
            examples: ["/dado", "/dado 20", "/dado 2d6"],
          },
          {
            name: "/bola8",
            alias: "/8ball",
            inGroup: true,
            desc: "Bola mágica 8 para respuestas aleatorias de sí o no.",
            usage: "/bola8 <pregunta>",
            examples: ["/bola8 ¿Lloverá mañana?"],
          },
        ],
      },
      {
        title: "⚙️ Sistema, Telemetría y Bot",
        commands: [
          {
            name: "/help",
            inGroup: false,
            desc: "Muestra la lista de comandos disponibles o la ayuda detallada de un comando específico.",
            usage: "/help [comando]",
            examples: ["/help", "/help prevision", "/help marea"],
          },
          {
            name: "/about",
            inGroup: false,
            desc: "Información técnica sobre el bot, hardware, software y autor.",
            usage: "/about",
            examples: ["/about"],
          },
          {
            name: "/estado",
            alias: "/status, /salud, /bot, /telemetria",
            inGroup: true,
            desc: "Telemetría hardware de la Raspberry Pi: temperatura CPU, carga, memoria RAM, disco y uptime.",
            usage: "/estado",
            examples: ["/estado", "/salud", "/bot"],
          },
          {
            name: "/uptime",
            inGroup: false,
            desc: "Tiempo de encendido continuo y funcionamiento ininterrumpido del bot.",
            usage: "/uptime",
            examples: ["/uptime"],
          },
        ],
      },
    ];

    let html = "";
    let totalFound = 0;

    categories.forEach(cat => {
      const filtered = cat.commands.filter(c => {
        if (!query) return true;
        return (
          c.name.toLowerCase().includes(query) ||
          (c.alias && c.alias.toLowerCase().includes(query)) ||
          c.desc.toLowerCase().includes(query) ||
          c.usage.toLowerCase().includes(query) ||
          (c.examples && c.examples.some(ex => ex.toLowerCase().includes(query)))
        );
      });

      if (filtered.length > 0) {
        totalFound += filtered.length;
        html += `
          <div class="commands-category">
            <div class="commands-category-title">${cat.title} (${filtered.length})</div>
            <div class="commands-grid">
        `;

        filtered.forEach(c => {
          const badgeClass = c.inGroup ? "badge-channel" : "badge-dm";
          const badgeText = c.inGroup ? "📢 Canal y Privado" : "💬 Solo Privado (DM)";
          const aliasHtml = c.alias ? `<span style="font-size: 0.75rem; color: var(--text-dim); margin-left: 6px;">alias: ${this.escapeHtml(c.alias)}</span>` : "";

          html += `
            <div class="command-card">
              <div>
                <div class="command-header">
                  <div style="display: flex; align-items: center; flex-wrap: wrap;">
                    <span class="command-name" title="Haz clic para probar en el chat" onclick="dashboard.selectCommandForChat('${c.name}')">${c.name}</span>
                    ${aliasHtml}
                  </div>
                  <span class="command-badge ${badgeClass}">${badgeText}</span>
                </div>
                <div class="command-desc" style="margin-top: 8px;">
                  ${this.escapeHtml(c.desc)}
                </div>
              </div>

              <div>
                <div style="font-size: 0.75rem; color: var(--text-muted); margin-bottom: 4px;">Sintaxis y Ejemplos:</div>
                <div class="command-usage-box" title="Haz clic para copiar" onclick="dashboard.copyCommandToClipboard('${c.usage}')">
                  <span>${this.escapeHtml(c.usage)}</span>
                  <button class="btn-try-cmd" title="Probar en el chat" onclick="event.stopPropagation(); dashboard.selectCommandForChat('${c.name}')">💬</button>
                </div>
                ${
                  c.examples && c.examples.length > 1
                    ? `<div style="display: flex; flex-wrap: wrap; gap: 4px; margin-top: 6px;">
                        ${c.examples.map(ex => `<button class="filter-chip" style="font-size: 0.72rem; padding: 2px 6px;" onclick="dashboard.selectCommandForChat('${ex}')">${this.escapeHtml(ex)}</button>`).join("")}
                       </div>`
                    : ""
                }
              </div>
            </div>
          `;
        });

        html += `
            </div>
          </div>
        `;
      }
    });

    if (totalFound === 0) {
      html = `
        <div class="card" style="text-align: center; padding: 40px 20px; color: var(--text-muted);">
          <div style="font-size: 2rem; margin-bottom: 8px;">🔍</div>
          <p>No se encontraron comandos que coincidan con <strong>"${this.escapeHtml(query)}"</strong>.</p>
          <button class="btn btn-secondary" style="margin-top: 10px;" onclick="document.getElementById('commands-search-input').value = ''; dashboard.renderCommandsGuide('');">Limpiar filtro</button>
        </div>
      `;
    }

    this.commandsContainer.innerHTML = html;
  }

  selectCommandForChat(cmdText) {
    if (!this.chatText) return;
    this.switchTab("chat");
    this.chatText.value = cmdText;
    this.chatText.focus();
    this.showToast(`Comando "${cmdText}" insertado en el chat`, "info");
  }

  copyCommandToClipboard(text) {
    if (navigator.clipboard && navigator.clipboard.writeText) {
      navigator.clipboard.writeText(text).then(() => {
        this.showToast(`Copiado: ${text}`, "info");
      }).catch(() => {
        this.selectCommandForChat(text);
      });
    } else {
      this.selectCommandForChat(text);
    }
  }

  // ==========================================================================
  // Pestaña 10: Captura Selectiva de Tráfico LoRa (Sniffer de Paquetes)
  // ==========================================================================
  initCaptureListeners() {
    // Abrir/Cerrar formulario de regla
    if (this.btnToggleCaptureForm) {
      this.btnToggleCaptureForm.addEventListener("click", () => {
        if (!this.cardCaptureForm) return;
        const isHidden = (this.cardCaptureForm.style.display === "none" || !this.cardCaptureForm.style.display);
        if (isHidden) {
          this.resetCaptureForm(false);
          this.cardCaptureForm.style.display = "block";
          if (this.captureInputTo) this.captureInputTo.focus();
        } else {
          this.cardCaptureForm.style.display = "none";
        }
      });
    }

    if (this.btnCancelCaptureForm) {
      this.btnCancelCaptureForm.addEventListener("click", () => {
        this.resetCaptureForm(true);
      });
    }

    // Regla condicional: si se selecciona "Admin Remota", forzar payload completo cifrado
    if (this.captureSelectChannel) {
      this.captureSelectChannel.addEventListener("change", (e) => {
        const val = e.target.value;
        if (val === "admin_pki") {
          if (this.capturePayloadMode) {
            this.capturePayloadMode.value = "full_encrypted";
            this.capturePayloadMode.disabled = true;
          }
          if (this.capturePayloadNote) {
            this.capturePayloadNote.textContent = "🔒 En Admin Remota el payload es siempre completo cifrado (PKI).";
            this.capturePayloadNote.style.color = "var(--primary)";
          }
        } else {
          if (this.capturePayloadMode) {
            this.capturePayloadMode.disabled = false;
          }
          if (this.capturePayloadNote) {
            this.capturePayloadNote.textContent = "En Admin Remota se guarda siempre el payload completo";
            this.capturePayloadNote.style.color = "var(--text-muted)";
          }
        }
      });
    }

    // Guardar regla de captura
    if (this.formCaptureRule) {
      this.formCaptureRule.addEventListener("submit", (e) => {
        e.preventDefault();
        const toVal = this.captureInputTo?.value.trim() || null;
        const fromVal = this.captureInputFrom?.value.trim() || null;

        if (!toVal && !fromVal) {
          this.showToast("Debes especificar al menos un nodo de Destino o de Origen", "warning");
          return;
        }

        const channelVal = this.captureSelectChannel?.value || "all";
        const onlyEnc = !!this.captureCheckEncrypted?.checked;
        const payloadMode = (channelVal === "admin_pki") ? "full_encrypted" : (this.capturePayloadMode?.value || "full_encrypted");
        const ruleName = this.captureInputName?.value.trim() || null;
        const ruleIdVal = this.captureRuleId?.value ? parseInt(this.captureRuleId.value, 10) : null;

        this.sendAction("save_capture_rule", {
          rule_id: ruleIdVal,
          name: ruleName,
          to_node_id: toVal,
          from_node_id: fromVal,
          channel_filter: channelVal,
          only_encrypted: onlyEnc,
          save_payload_mode: payloadMode,
          is_active: true,
        });
      });
    }

    // Actualizar capturas manualmente
    if (this.btnRefreshCaptures) {
      this.btnRefreshCaptures.addEventListener("click", () => {
        this.loadCaptureData();
        this.showToast("Actualizando capturas y reglas...");
      });
    }

    // Limpiar capturas
    if (this.btnClearCaptures) {
      this.btnClearCaptures.addEventListener("click", () => {
        const ok = confirm("⚠️ ¿Deseas eliminar todo el historial de paquetes capturados de la base de datos?\n\nLas reglas de monitorización configuradas se mantendrán activas.");
        if (ok) {
          this.sendAction("clear_captured_packets");
        }
      });
    }

    // Filtros de tabla
    if (this.filterCapturedSearch) {
      this.filterCapturedSearch.addEventListener("input", () => this.renderCapturedPackets());
    }
    if (this.filterCapturedType) {
      this.filterCapturedType.addEventListener("change", () => this.renderCapturedPackets());
    }

    // Modal de Inspección
    if (this.btnCloseInspectModal) {
      this.btnCloseInspectModal.addEventListener("click", () => {
        if (this.modalPacketInspect) this.modalPacketInspect.style.display = "none";
      });
    }
    if (this.btnCloseInspectModalBottom) {
      this.btnCloseInspectModalBottom.addEventListener("click", () => {
        if (this.modalPacketInspect) this.modalPacketInspect.style.display = "none";
      });
    }
    if (this.modalPacketInspect) {
      this.modalPacketInspect.addEventListener("click", (e) => {
        if (e.target === this.modalPacketInspect) {
          this.modalPacketInspect.style.display = "none";
        }
      });
    }
    if (this.btnCopyInspectHex) {
      this.btnCopyInspectHex.addEventListener("click", () => {
        if (!this.currentInspectedPacket?.payload_hex) {
          this.showToast("No hay payload hexadecimal para copiar", "warning");
          return;
        }
        if (navigator.clipboard && navigator.clipboard.writeText) {
          navigator.clipboard.writeText(this.currentInspectedPacket.payload_hex).then(() => {
            this.showToast("Payload hexadecimal copiado al portapapeles", "success");
          });
        }
      });
    }
    if (this.btnEditNoteFromInspect) {
      this.btnEditNoteFromInspect.addEventListener("click", () => {
        if (this.currentInspectedPacket?.id) {
          this.openPacketNoteModal(this.currentInspectedPacket.id);
        }
      });
    }
    if (this.btnAddNoteFromInspectBottom) {
      this.btnAddNoteFromInspectBottom.addEventListener("click", () => {
        if (this.currentInspectedPacket?.id) {
          this.openPacketNoteModal(this.currentInspectedPacket.id);
        }
      });
    }

    // Modal de Nota de Paquete
    if (this.btnCloseNoteModal) {
      this.btnCloseNoteModal.addEventListener("click", () => {
        if (this.modalPacketNote) this.modalPacketNote.style.display = "none";
      });
    }
    if (this.btnCancelNoteModal) {
      this.btnCancelNoteModal.addEventListener("click", () => {
        if (this.modalPacketNote) this.modalPacketNote.style.display = "none";
      });
    }
    if (this.modalPacketNote) {
      this.modalPacketNote.addEventListener("click", (e) => {
        if (e.target === this.modalPacketNote) {
          this.modalPacketNote.style.display = "none";
        }
      });
    }
    if (this.formPacketNote) {
      this.formPacketNote.addEventListener("submit", (e) => {
        e.preventDefault();
        const pId = this.notePacketIdInput?.value ? parseInt(this.notePacketIdInput.value, 10) : null;
        if (!pId) return;
        const noteText = this.noteTextInput?.value.trim() || null;
        this.sendAction("update_captured_packet_note", { id: pId, note: noteText });
      });
    }
    if (this.btnClearNote) {
      this.btnClearNote.addEventListener("click", () => {
        const pId = this.notePacketIdInput?.value ? parseInt(this.notePacketIdInput.value, 10) : null;
        if (!pId) return;
        this.sendAction("update_captured_packet_note", { id: pId, note: null });
      });
    }

    // Modal de Confirmación de Eliminación de Paquete
    if (this.btnCloseDeletePacketModal) {
      this.btnCloseDeletePacketModal.addEventListener("click", () => {
        if (this.modalPacketDelete) this.modalPacketDelete.style.display = "none";
      });
    }
    if (this.btnCancelDeletePacket) {
      this.btnCancelDeletePacket.addEventListener("click", () => {
        if (this.modalPacketDelete) this.modalPacketDelete.style.display = "none";
      });
    }
    if (this.modalPacketDelete) {
      this.modalPacketDelete.addEventListener("click", (e) => {
        if (e.target === this.modalPacketDelete) {
          this.modalPacketDelete.style.display = "none";
        }
      });
    }
    if (this.btnConfirmDeletePacket) {
      this.btnConfirmDeletePacket.addEventListener("click", () => {
        const pId = this.deletePacketIdInput?.value ? parseInt(this.deletePacketIdInput.value, 10) : null;
        if (!pId) return;
        this.sendAction("delete_captured_packet", { id: pId });
      });
    }
  }

  loadCaptureData() {
    this.sendAction("get_capture_rules");
    this.sendAction("get_captured_packets", { limit: 150 });
  }

  updateCaptureChannels() {
    if (!this.captureSelectChannel || !this.channels) return;
    const current = this.captureSelectChannel.value;
    let html = `
      <option value="all">🌐 Todos / Cualquier canal</option>
      <option value="admin_pki">🔐 Admin Remota (PKI / Canal 0 Directo)</option>
    `;
    Object.entries(this.channels).forEach(([idx, ch]) => {
      const name = ch.name || `Canal ${idx}`;
      html += `<option value="${idx}">📻 Canal ${idx} (${name})</option>`;
    });
    this.captureSelectChannel.innerHTML = html;
    if (current) this.captureSelectChannel.value = current;
  }

  updateNodesDatalist() {
    if (!this.captureNodesDatalist || !this.nodesMap) return;
    let opts = "";
    for (const node of this.nodesMap.values()) {
      if (!node.node_id) continue;
      const label = node.name || node.short_name || node.node_id;
      opts += `<option value="${this.escapeHtml(node.node_id)}">${this.escapeHtml(label)}</option>`;
    }
    this.captureNodesDatalist.innerHTML = opts;
  }

  renderCaptureRules(rules = []) {
    this.captureRules = rules;
    if (this.badgeRulesCount) this.badgeRulesCount.textContent = rules.length;
    if (!this.captureRulesContainer) return;

    if (rules.length === 0) {
      this.captureRulesContainer.innerHTML = `
        <div style="color: var(--text-muted); font-size: 0.85rem; padding: 10px;">
          No hay reglas de captura configuradas. Pulsa en <em>➕ Nueva Regla</em> para añadir una.
        </div>`;
      return;
    }

    this.captureRulesContainer.innerHTML = rules.map(r => {
      const nameTitle = r.name ? `<strong>${this.escapeHtml(r.name)}</strong>` : `<em>Regla #${r.id}</em>`;
      const toBadge = r.to_node_id ? `<span class="badge" style="background: rgba(56, 189, 248, 0.15); color: #38bdf8;">To: ${this.escapeHtml(r.to_node_id)}</span>` : `<span class="badge" style="color: var(--text-muted);">To: Cualquiera</span>`;
      const fromBadge = r.from_node_id ? `<span class="badge" style="background: rgba(234, 179, 8, 0.15); color: #eab308;">From: ${this.escapeHtml(r.from_node_id)}</span>` : `<span class="badge" style="color: var(--text-muted);">From: Cualquiera</span>`;
      
      let chanBadge = "";
      if (r.channel_filter === "admin_pki") {
        chanBadge = `<span class="badge" style="background: rgba(168, 85, 247, 0.2); color: #c084fc;">🔐 Admin PKI</span>`;
      } else if (r.channel_filter === "all" || !r.channel_filter) {
        chanBadge = `<span class="badge">Todos Ch</span>`;
      } else {
        chanBadge = `<span class="badge">Ch ${this.escapeHtml(r.channel_filter)}</span>`;
      }

      const encBadge = r.only_encrypted ? `<span class="badge" style="background: rgba(239, 68, 68, 0.15); color: #f87171;">🔒 Solo Cifrado</span>` : "";
      const statusBadge = r.is_active 
        ? `<span class="badge" style="background: rgba(34, 197, 94, 0.15); color: #4ade80;">● Activa</span>`
        : `<span class="badge" style="background: rgba(148, 163, 184, 0.15); color: #94a3b8;">⏸️ Pausada</span>`;

      return `
        <div style="background: var(--bg-input); border: 1px solid var(--border-color); border-radius: var(--radius-sm); padding: 10px 14px; display: flex; align-items: center; justify-content: space-between; gap: 12px; flex: 1 1 320px;">
          <div style="display: flex; flex-direction: column; gap: 6px;">
            <div style="font-size: 0.85rem; display: flex; align-items: center; gap: 6px;">
              ${statusBadge}
              ${nameTitle}
            </div>
            <div style="display: flex; gap: 6px; flex-wrap: wrap; font-size: 0.75rem;">
              ${toBadge}
              ${fromBadge}
              ${chanBadge}
              ${encBadge}
            </div>
          </div>
          <div style="display: flex; gap: 6px;">
            <button class="btn-secondary" style="padding: 3px 8px; font-size: 0.75rem;" title="Editar regla" onclick="dashboard.editCaptureRule(${r.id})">
              ✏️
            </button>
            <button class="btn-secondary" style="padding: 3px 8px; font-size: 0.75rem;" title="${r.is_active ? 'Pausar regla' : 'Activar regla'}" onclick="dashboard.toggleCaptureRule(${r.id}, ${!r.is_active})">
              ${r.is_active ? '⏸️' : '▶️'}
            </button>
            <button class="btn-secondary" style="padding: 3px 8px; font-size: 0.75rem; color: var(--danger); border-color: rgba(239, 68, 68, 0.3);" title="Eliminar regla" onclick="dashboard.deleteCaptureRule(${r.id})">
              🗑️
            </button>
          </div>
        </div>
      `;
    }).join("");
  }

  resetCaptureForm(hide = true) {
    if (this.captureRuleId) this.captureRuleId.value = "";
    if (this.captureFormTitle) {
      this.captureFormTitle.innerHTML = `<span>⚙️</span> Configurar Criterio de Guardado`;
    }
    if (this.btnSaveCaptureRule) {
      this.btnSaveCaptureRule.innerHTML = `💾 Guardar Criterio`;
    }
    if (this.formCaptureRule) this.formCaptureRule.reset();
    if (this.capturePayloadMode) {
      this.capturePayloadMode.disabled = false;
      this.capturePayloadMode.value = "full_encrypted";
    }
    if (this.capturePayloadNote) {
      this.capturePayloadNote.textContent = "En Admin Remota se guarda siempre el payload completo";
      this.capturePayloadNote.style.color = "var(--text-muted)";
    }
    if (hide && this.cardCaptureForm) {
      this.cardCaptureForm.style.display = "none";
    }
  }

  editCaptureRule(ruleId) {
    const r = (this.captureRules || []).find(x => x.id === ruleId);
    if (!r) return;

    if (this.captureRuleId) this.captureRuleId.value = r.id;
    if (this.captureFormTitle) {
      this.captureFormTitle.innerHTML = `<span>✏️</span> Editar Criterio de Guardado (Regla #${r.id})`;
    }
    if (this.btnSaveCaptureRule) {
      this.btnSaveCaptureRule.innerHTML = `💾 Actualizar Regla`;
    }

    if (this.captureInputName) this.captureInputName.value = r.name || "";
    if (this.captureInputTo) this.captureInputTo.value = r.to_node_id || "";
    if (this.captureInputFrom) this.captureInputFrom.value = r.from_node_id || "";
    if (this.captureSelectChannel) this.captureSelectChannel.value = r.channel_filter || "all";
    if (this.captureCheckEncrypted) this.captureCheckEncrypted.checked = Boolean(r.only_encrypted);
    
    if (this.capturePayloadMode) {
      this.capturePayloadMode.value = r.save_payload_mode || "full_encrypted";
      if (r.channel_filter === "admin_pki") {
        this.capturePayloadMode.value = "full_encrypted";
        this.capturePayloadMode.disabled = true;
        if (this.capturePayloadNote) {
          this.capturePayloadNote.textContent = "🔒 En Admin Remota el payload es siempre completo cifrado (PKI).";
          this.capturePayloadNote.style.color = "var(--primary)";
        }
      } else {
        this.capturePayloadMode.disabled = false;
        if (this.capturePayloadNote) {
          this.capturePayloadNote.textContent = "En Admin Remota se guarda siempre el payload completo";
          this.capturePayloadNote.style.color = "var(--text-muted)";
        }
      }
    }

    if (this.cardCaptureForm) {
      this.cardCaptureForm.style.display = "block";
      this.cardCaptureForm.scrollIntoView({ behavior: "smooth" });
    }
    if (this.captureInputName) this.captureInputName.focus();
    this.showToast(`Editando regla #${r.id}. Modifica los campos y pulsa Actualizar.`);
  }

  toggleCaptureRule(ruleId, isActive) {
    this.sendAction("toggle_capture_rule", { rule_id: ruleId, is_active: isActive });
  }

  deleteCaptureRule(ruleId) {
    const ok = confirm(`¿Deseas eliminar la regla de captura #${ruleId}?`);
    if (ok) {
      this.sendAction("delete_capture_rule", { rule_id: ruleId });
    }
  }

  renderCapturedPackets(packets, total) {
    if (packets !== undefined) this.capturedPackets = packets;
    if (total !== undefined) this.totalCapturedCount = total;

    const countVal = this.totalCapturedCount !== undefined ? this.totalCapturedCount : this.capturedPackets.length;
    if (this.badgeCapturedTotal) this.badgeCapturedTotal.textContent = `${countVal} paquetes`;
    if (this.countCaptured) this.countCaptured.textContent = countVal;

    if (!this.tbodyCapturedPackets) return;

    let list = this.capturedPackets || [];
    const search = this.filterCapturedSearch?.value.trim().toLowerCase() || "";
    const typeFilter = this.filterCapturedType?.value || "all";

    if (search) {
      list = list.filter(p => 
        (p.from_id && p.from_id.toLowerCase().includes(search)) ||
        (p.from_name && p.from_name.toLowerCase().includes(search)) ||
        (p.to_id && p.to_id.toLowerCase().includes(search)) ||
        (p.to_name && p.to_name.toLowerCase().includes(search)) ||
        (p.note && p.note.toLowerCase().includes(search))
      );
    }

    if (typeFilter === "admin_pki") {
      list = list.filter(p => p.is_admin_pki);
    } else if (typeFilter === "encrypted") {
      list = list.filter(p => p.is_encrypted);
    } else if (typeFilter === "plain") {
      list = list.filter(p => !p.is_encrypted);
    }

    if (list.length === 0) {
      this.tbodyCapturedPackets.innerHTML = `
        <tr>
          <td colspan="10" style="text-align: center; color: var(--text-muted); padding: 24px;">
            ${this.capturedPackets.length === 0 ? "No hay paquetes capturados todavía." : "No hay paquetes que coincidan con el filtro aplicado."}
          </td>
        </tr>`;
      return;
    }

    this.tbodyCapturedPackets.innerHTML = list.map(p => {
      const timeStr = this.formatRelativeOrDate(p.created_at);
      const fromStr = `<span style="font-weight: 600;">${this.escapeHtml(p.from_name || p.from_id)}</span> <span style="font-family: monospace; font-size: 0.75rem; color: var(--text-dim);">${this.escapeHtml(p.from_id)}</span>`;
      
      const isUnicast = (p.to_id && p.to_id !== "^all");
      const toBadge = isUnicast ? `<span class="badge" style="background: rgba(56, 189, 248, 0.15); color: #38bdf8; font-size: 0.7rem;">Unicast</span>` : "";
      const toStr = `<span style="font-weight: 600;">${this.escapeHtml(p.to_name || p.to_id)}</span> ${toBadge} <span style="font-family: monospace; font-size: 0.75rem; color: var(--text-dim);">${this.escapeHtml(p.to_id)}</span>`;

      const noteHtml = p.note
        ? `<div style="font-size: 0.75rem; color: #38bdf8; margin-top: 3px; display: flex; align-items: center; gap: 4px; cursor: pointer;" title="Editar nota" onclick="dashboard.openPacketNoteModal(${p.id})">
            <span>📝</span> <span style="background: rgba(56, 189, 248, 0.1); padding: 1px 6px; border-radius: 4px; border: 1px dashed rgba(56, 189, 248, 0.3); max-width: 200px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap;">${this.escapeHtml(p.note)}</span>
           </div>`
        : "";

      let chanBadge = "";
      if (p.is_admin_pki) {
        chanBadge = `<span class="badge" style="background: rgba(168, 85, 247, 0.2); color: #c084fc; font-weight: 600;">🔐 Admin PKI (Ch 0)</span>`;
      } else {
        chanBadge = `<span class="badge badge-ch0">${this.escapeHtml(p.channel_name || ('Ch ' + p.channel))}</span>`;
      }

      const encBadge = p.is_encrypted
        ? `<span class="badge" style="background: rgba(239, 68, 68, 0.15); color: #f87171;">🔒 Cifrado</span>`
        : `<span class="badge" style="background: rgba(34, 197, 94, 0.15); color: #4ade80;">🔓 Plano</span>`;

      const routingStr = `<span style="font-size: 0.75rem; font-family: monospace;">Next: ${p.next_hop != null ? p.next_hop : '--'} | Relay: ${p.relay_node != null ? p.relay_node : '--'}</span>`;
      const flagsStr = `<span style="font-size: 0.75rem;">ACK: ${p.want_ack ? '✅' : '❌'} | Saltos: ${p.hops != null ? p.hops : '--'}</span>`;
      const signalStr = `<span style="font-size: 0.75rem; font-family: monospace;">${p.rx_snr != null ? Number(p.rx_snr).toFixed(1) + 'dB' : '--'} / ${p.rx_rssi != null ? p.rx_rssi + 'dBm' : '--'}</span>`;
      const sizeStr = `<span style="font-size: 0.8rem; font-family: monospace;">${p.payload_size || 0} B</span>`;

      return `
        <tr>
          <td style="white-space: nowrap; font-size: 0.8rem; color: var(--text-muted);">${timeStr}</td>
          <td>${fromStr}</td>
          <td>${toStr}${noteHtml}</td>
          <td>${chanBadge}</td>
          <td>${encBadge}</td>
          <td>${routingStr}</td>
          <td>${flagsStr}</td>
          <td>${signalStr}</td>
          <td>${sizeStr}</td>
          <td>
            <div style="display: flex; gap: 4px; align-items: center;">
              <button class="btn-secondary" style="padding: 2px 7px; font-size: 0.75rem;" title="Inspeccionar payload y metadatos" onclick="dashboard.openInspectPacketById(${p.id})">
                🔍 Ver
              </button>
              <button class="btn-secondary" style="padding: 2px 7px; font-size: 0.75rem; ${p.note ? 'color: #38bdf8; border-color: rgba(56, 189, 248, 0.5); background: rgba(56, 189, 248, 0.1);' : ''}" title="${p.note ? 'Editar nota: ' + this.escapeHtml(p.note) : 'Añadir nota al paquete'}" onclick="dashboard.openPacketNoteModal(${p.id})">
                📝
              </button>
              <button class="btn-secondary" style="padding: 2px 7px; font-size: 0.75rem; color: #ef4444; border-color: rgba(239, 68, 68, 0.35);" title="Eliminar este paquete del registro" onclick="dashboard.confirmDeletePacket(${p.id})">
                ❌
              </button>
            </div>
          </td>
        </tr>
      `;
    }).join("");
  }

  addCapturedPacket(packet) {
    if (!this.capturedPackets) this.capturedPackets = [];
    this.capturedPackets.unshift(packet);
    if (this.capturedPackets.length > 200) this.capturedPackets.pop();
    if (this.totalCapturedCount !== undefined) this.totalCapturedCount++;
    this.renderCapturedPackets();
    this.showToast(`📷 Paquete capturado: de ${packet.from_id} a ${packet.to_id}`, "info");
  }

  openInspectPacketById(packetId) {
    const cached = this.capturedPackets.find(p => p.id === packetId);
    if (cached) {
      this.openInspectPacket(cached);
    } else {
      this.sendAction("get_captured_packet_by_id", { id: packetId });
    }
  }

  openInspectPacket(p) {
    this.currentInspectedPacket = p;
    if (!this.modalPacketInspect) return;

    document.getElementById("insp-time").textContent = this.formatFullDateTime(p.created_at);
    document.getElementById("insp-id").textContent = p.packet_id || p.id || "--";
    document.getElementById("insp-from").textContent = p.from_name ? `${p.from_name} (${p.from_id})` : (p.from_id || "--");
    document.getElementById("insp-to").textContent = p.to_name ? `${p.to_name} (${p.to_id})` : (p.to_id || "--");
    document.getElementById("insp-channel").textContent = p.channel_name || `Canal ${p.channel}`;
    document.getElementById("insp-encrypted").textContent = p.is_encrypted ? "🔒 Cifrado" : "🔓 Plano / Descifrado";
    document.getElementById("insp-next-hop").textContent = p.next_hop != null ? p.next_hop : "--";
    document.getElementById("insp-relay").textContent = p.relay_node != null ? p.relay_node : "--";
    document.getElementById("insp-ack").textContent = p.want_ack ? "Sí (Activo)" : "No";
    document.getElementById("insp-hops").textContent = p.hops != null ? `${p.hops} saltos (HopStart: ${p.hop_start ?? '--'}, HopLimit: ${p.hop_limit ?? '--'})` : "--";
    document.getElementById("insp-signal").textContent = `${p.rx_snr != null ? Number(p.rx_snr).toFixed(1) + ' dB' : '--'} / ${p.rx_rssi != null ? p.rx_rssi + ' dBm' : '--'}`;
    document.getElementById("insp-size").textContent = `${p.payload_size || 0} bytes`;

    // Nota del operador
    const noteContainer = document.getElementById("insp-note-container");
    const noteContent = document.getElementById("insp-note-content");
    if (p.note && String(p.note).trim()) {
      if (noteContainer) noteContainer.style.display = "block";
      if (noteContent) noteContent.textContent = p.note;
    } else {
      if (noteContainer) noteContainer.style.display = "none";
    }

    // Texto plano
    const txtContainer = document.getElementById("insp-text-container");
    const txtContent = document.getElementById("insp-text-content");
    if (p.payload_text && String(p.payload_text).trim()) {
      if (txtContainer) txtContainer.style.display = "block";
      if (txtContent) txtContent.textContent = p.payload_text;
    } else {
      if (txtContainer) txtContainer.style.display = "none";
    }

    // Hex Dump
    const hexContent = document.getElementById("insp-hex-content");
    if (hexContent) {
      if (p.payload_hex) {
        hexContent.textContent = this.formatHexDump(p.payload_hex);
      } else {
        hexContent.textContent = "(Payload vacío o no disponible)";
      }
    }

    this.modalPacketInspect.style.display = "flex";
  }

  openPacketNoteModal(packetId) {
    const pkt = (this.capturedPackets || []).find(p => p.id === packetId);
    if (!pkt) return;
    this.editingNotePacketId = packetId;
    if (this.notePacketIdInput) this.notePacketIdInput.value = packetId;
    if (this.notePacketInfo) {
      const from = pkt.from_name ? `${pkt.from_name} (${pkt.from_id})` : pkt.from_id;
      const to = pkt.to_name ? `${pkt.to_name} (${pkt.to_id})` : pkt.to_id;
      this.notePacketInfo.textContent = `Paquete #${pkt.id} • De ${from} a ${to} • ${pkt.channel_name || ('Ch ' + pkt.channel)}`;
    }
    if (this.noteTextInput) {
      this.noteTextInput.value = pkt.note || "";
      this.noteTextInput.focus();
    }
    if (this.modalPacketNote) {
      this.modalPacketNote.style.display = "flex";
    }
  }

  updatePacketNoteInState(packetId, note) {
    if (this.capturedPackets) {
      const pkt = this.capturedPackets.find(p => p.id === packetId);
      if (pkt) {
        pkt.note = note;
      }
    }
    if (this.currentInspectedPacket && this.currentInspectedPacket.id === packetId) {
      this.currentInspectedPacket.note = note;
      const noteContainer = document.getElementById("insp-note-container");
      const noteContent = document.getElementById("insp-note-content");
      if (note && String(note).trim()) {
        if (noteContainer) noteContainer.style.display = "block";
        if (noteContent) noteContent.textContent = note;
      } else {
        if (noteContainer) noteContainer.style.display = "none";
      }
    }
    this.renderCapturedPackets();
  }

  confirmDeletePacket(packetId) {
    const pkt = (this.capturedPackets || []).find(p => p.id === packetId);
    if (!pkt) return;
    if (this.deletePacketIdInput) this.deletePacketIdInput.value = packetId;
    const detailsEl = document.getElementById("delete-packet-details");
    if (detailsEl) {
      const from = pkt.from_name ? `${pkt.from_name} (${pkt.from_id})` : (pkt.from_id || "Desconocido");
      const to = pkt.to_name ? `${pkt.to_name} (${pkt.to_id})` : (pkt.to_id || "Desconocido");
      const time = this.formatFullDateTime(pkt.created_at);
      const ch = pkt.channel_name || `Canal ${pkt.channel}`;
      const noteHtml = pkt.note ? `<div style="margin-top: 4px; color: #38bdf8;"><strong>Nota:</strong> ${this.escapeHtml(pkt.note)}</div>` : "";
      detailsEl.innerHTML = `
        <div><strong>ID:</strong> #${pkt.id} ${pkt.packet_id ? `(Packet ID: ${pkt.packet_id})` : ""}</div>
        <div><strong>Hora:</strong> ${time}</div>
        <div><strong>Origen:</strong> ${from} ➔ <strong>Destino:</strong> ${to}</div>
        <div><strong>Canal:</strong> ${ch} | <strong>Tamaño:</strong> ${pkt.payload_size || 0} bytes</div>
        ${noteHtml}
      `;
    }
    if (this.modalPacketDelete) {
      this.modalPacketDelete.style.display = "flex";
    }
  }

  removePacketFromState(packetId) {
    if (this.capturedPackets) {
      this.capturedPackets = this.capturedPackets.filter(p => p.id !== packetId);
    }
    if (this.totalCapturedCount && this.totalCapturedCount > 0) {
      this.totalCapturedCount--;
    }
    if (this.currentInspectedPacket && this.currentInspectedPacket.id === packetId) {
      if (this.modalPacketInspect) this.modalPacketInspect.style.display = "none";
      this.currentInspectedPacket = null;
    }
    this.renderCapturedPackets();
  }

  formatHexDump(hexStr) {
    if (!hexStr) return "";
    let dump = "";
    const clean = hexStr.replace(/\s+/g, "");
    for (let i = 0; i < clean.length; i += 32) {
      const chunk = clean.substring(i, i + 32);
      const offset = (i / 2).toString(16).padStart(4, "0");
      let hexPart = "";
      let asciiPart = "";
      for (let j = 0; j < chunk.length; j += 2) {
        const byteHex = chunk.substring(j, j + 2);
        hexPart += byteHex + " ";
        const byteVal = parseInt(byteHex, 16);
        asciiPart += (byteVal >= 32 && byteVal <= 126) ? String.fromCharCode(byteVal) : ".";
      }
      hexPart = hexPart.padEnd(48, " ");
      dump += `${offset}  ${hexPart} |${asciiPart}|\n`;
    }
    return dump;
  }

  startCaptureForNode(nodeId, nodeName) {
    this.switchTab("capture");
    this.resetCaptureForm(false);
    if (this.cardCaptureForm) this.cardCaptureForm.style.display = "block";
    if (this.captureInputTo) this.captureInputTo.value = nodeId;
    if (this.captureInputName) this.captureInputName.value = `Monitor ${nodeName || nodeId}`;
    if (this.captureInputTo) this.captureInputTo.focus();
    this.showToast(`Criterio preparado para nodo ${nodeName || nodeId}. Ajusta las opciones y guarda.`);
  }

  // ==========================================================================
  // Métodos de la Pestaña 0: Dashboard General y Broadcast LoRa
  // ==========================================================================
  initDashboardListeners() {
    if (this.btnRefreshDashboard) {
      this.btnRefreshDashboard.addEventListener("click", () => {
        this.loadDashboardData();
        this.showToast("Actualizando datos del Dashboard...", "info");
      });
    }

    // Botones de emisión directa (NodeInfo y Posición GPS propios)
    if (this.btnBcAnnounceNode) {
      this.btnBcAnnounceNode.addEventListener("click", () => {
        this.executeBroadcastActionDirect("announce_nodeinfo");
      });
    }
    if (this.btnBcAnnouncePos) {
      this.btnBcAnnouncePos.addEventListener("click", () => {
        this.executeBroadcastActionDirect("announce_position");
      });
    }

    // Botones de solicitud (Sondeo broadcast que requiere confirmación modal)
    if (this.btnBcReqNode) {
      this.btnBcReqNode.addEventListener("click", () => {
        this.openBroadcastConfirmModal("request_nodeinfo");
      });
    }
    if (this.btnBcReqPos) {
      this.btnBcReqPos.addEventListener("click", () => {
        this.openBroadcastConfirmModal("request_position");
      });
    }
    if (this.btnBcReqTelem) {
      this.btnBcReqTelem.addEventListener("click", () => {
        this.openBroadcastConfirmModal("request_telemetry");
      });
    }

    // Botones del Modal de Confirmación
    if (this.btnCloseBcModal) {
      this.btnCloseBcModal.addEventListener("click", () => this.closeBroadcastConfirmModal());
    }
    if (this.btnCancelBcModal) {
      this.btnCancelBcModal.addEventListener("click", () => this.closeBroadcastConfirmModal());
    }
    if (this.btnConfirmBcAction) {
      this.btnConfirmBcAction.addEventListener("click", () => this.executeBroadcastAction());
    }

    // Cerrar modal al hacer clic fuera del contenido
    if (this.modalBroadcastConfirm) {
      this.modalBroadcastConfirm.addEventListener("click", (e) => {
        if (e.target === this.modalBroadcastConfirm) {
          this.closeBroadcastConfirmModal();
        }
      });
    }

    // Temporizador de refresco visual de cooldowns cada segundo
    setInterval(() => this.updateBroadcastCooldownsUi(), 1000);
  }

  updateBroadcastChannels() {
    if (!this.bcSelectChannel) return;
    const current = this.bcSelectChannel.value;
    let html = "";
    if (this.channels && Object.keys(this.channels).length > 0) {
      Object.entries(this.channels).forEach(([idx, ch]) => {
        const name = ch.name || (idx === "0" ? "Primario / Público" : `Canal ${idx}`);
        html += `<option value="${idx}">Canal ${idx} (${this.escapeHtml(name)})</option>`;
      });
    } else {
      html = `<option value="0">Canal 0 (Público / Primario)</option>`;
    }
    this.bcSelectChannel.innerHTML = html;
    if (current) this.bcSelectChannel.value = current;
  }

  openBroadcastConfirmModal(actionType) {
    if (!this.modalBroadcastConfirm) return;

    if (this.isBroadcastCooldownActive(actionType)) {
      const remaining = this.getBroadcastCooldownRemaining(actionType);
      this.showToast(`Cooldown activo: espera ${remaining}s antes de realizar otra solicitud global`, "warning");
      return;
    }

    this.updateBroadcastChannels();
    if (this.bcActionTypeInput) this.bcActionTypeInput.value = actionType;

    if (actionType === "request_nodeinfo") {
      if (this.modalBcTitle) this.modalBcTitle.textContent = "Confirmar Solicitud de NodeInfos";
      if (this.modalBcDesc) {
        this.modalBcDesc.textContent = "¿Estás seguro de que deseas solicitar a todos los nodos de la malla LoRa que transmitan su NodeInfo?";
      }
    } else if (actionType === "request_position") {
      if (this.modalBcTitle) this.modalBcTitle.textContent = "Confirmar Solicitud de Posiciones GPS";
      if (this.modalBcDesc) {
        this.modalBcDesc.textContent = "¿Estás seguro de que deseas solicitar a todos los nodos de la malla LoRa que respondan con sus coordenadas GPS?";
      }
    } else if (actionType === "request_telemetry") {
      if (this.modalBcTitle) this.modalBcTitle.textContent = "Confirmar Solicitud de Baterías y Telemetría";
      if (this.modalBcDesc) {
        this.modalBcDesc.textContent = "¿Estás seguro de que deseas solicitar a todos los nodos de la malla LoRa que respondan con su nivel de batería y telemetría?";
      }
    }

    this.modalBroadcastConfirm.style.display = "flex";
  }

  closeBroadcastConfirmModal() {
    if (this.modalBroadcastConfirm) {
      this.modalBroadcastConfirm.style.display = "none";
    }
  }

  isBroadcastCooldownActive(actionType) {
    const expiresAt = this.broadcastCooldowns[actionType] || 0;
    return Date.now() < expiresAt;
  }

  getBroadcastCooldownRemaining(actionType) {
    const expiresAt = this.broadcastCooldowns[actionType] || 0;
    return Math.max(0, Math.ceil((expiresAt - Date.now()) / 1000));
  }

  executeBroadcastActionDirect(actionType) {
    if (this.isBroadcastCooldownActive(actionType)) {
      const remaining = this.getBroadcastCooldownRemaining(actionType);
      this.showToast(`Cooldown activo: espera ${remaining}s antes de reemitir`, "warning");
      return;
    }

    // Deshabilitar inmediatamente el botón para evitar doble clic accidental
    this.broadcastCooldowns[actionType] = Date.now() + 60000;
    this.updateBroadcastCooldownsUi();

    // Acciones de anuncio propio: enviar por canal 0
    this.sendAction("broadcast_action", {
      action_type: actionType,
      channel_index: 0
    });
  }

  executeBroadcastAction() {
    const actionType = this.bcActionTypeInput ? this.bcActionTypeInput.value : "";
    if (!actionType) return;

    if (this.isBroadcastCooldownActive(actionType)) {
      const remaining = this.getBroadcastCooldownRemaining(actionType);
      this.showToast(`Cooldown activo: espera ${remaining}s antes de emitir`, "warning");
      this.closeBroadcastConfirmModal();
      return;
    }

    const channelIndex = parseInt(this.bcSelectChannel?.value || "0", 10);

    // Cooldown preventivo inmediato de 120s para requests broadcast (mínimo 60s+)
    this.broadcastCooldowns[actionType] = Date.now() + 120000;
    this.updateBroadcastCooldownsUi();
    this.closeBroadcastConfirmModal();

    this.sendAction("broadcast_action", {
      action_type: actionType,
      channel_index: channelIndex
    });
  }

  handleBroadcastActionResponse(data) {
    if (!data) return;

    const actionType = data.action_type;
    const cooldownSecs = data.cooldown_seconds || data.cooldown_remaining || 60;

    if (data.queued || data.status === "ok") {
      this.showToast(data.message || "Acción encolada para emisión LoRa", "info");
      if (actionType && cooldownSecs > 0) {
        this.broadcastCooldowns[actionType] = Date.now() + (cooldownSecs * 1000);
      }
    } else {
      this.showToast(data.message || data.error || "No se pudo encolar la acción broadcast", "warning");
      if (actionType && cooldownSecs > 0) {
        this.broadcastCooldowns[actionType] = Date.now() + (cooldownSecs * 1000);
      }
    }
    this.updateBroadcastCooldownsUi();
  }

  updateBroadcastCooldownsUi() {
    const config = [
      { key: "announce_nodeinfo", btn: this.btnBcAnnounceNode, baseText: "Anunciar Bot (NodeInfo)" },
      { key: "announce_position", btn: this.btnBcAnnouncePos, baseText: "Anunciar Posición (GPS)" },
      { key: "request_nodeinfo", btn: this.btnBcReqNode, baseText: "Sondear NodeInfos (Request)" },
      { key: "request_position", btn: this.btnBcReqPos, baseText: "Sondear Posiciones (Request)" },
      { key: "request_telemetry", btn: this.btnBcReqTelem, baseText: "Sondear Baterías (Request)" }
    ];

    const now = Date.now();
    for (const item of config) {
      if (!item.btn) continue;
      const labelSpan = item.btn.querySelector(".bc-btn-label");
      const expiresAt = this.broadcastCooldowns[item.key] || 0;
      const remaining = Math.max(0, Math.ceil((expiresAt - now) / 1000));

      if (remaining > 0) {
        item.btn.disabled = true;
        item.btn.style.opacity = "0.55";
        item.btn.style.cursor = "not-allowed";
        if (labelSpan) labelSpan.textContent = `${item.baseText} (${remaining}s)`;
      } else {
        item.btn.disabled = false;
        item.btn.style.opacity = "1";
        item.btn.style.cursor = "pointer";
        if (labelSpan) labelSpan.textContent = item.baseText;
      }
    }
  }

  loadDashboardData() {
    this.sendAction("get_dashboard_metrics");
  }

  updateDashboardChannelKpi(chanMetrics) {
    if (!chanMetrics) return;
    this.channelMetrics = chanMetrics;

    const chData = (chanMetrics.channel_util !== undefined || chanMetrics.chan_util !== undefined || chanMetrics.air_util_tx !== undefined || chanMetrics.tx_air_util !== undefined)
      ? chanMetrics
      : (chanMetrics[0] || chanMetrics["0"] || {});

    const chanUtil = chData.channel_util !== undefined ? chData.channel_util : (chData.chan_util !== undefined ? chData.chan_util : null);
    const airTx = chData.air_util_tx !== undefined ? chData.air_util_tx : (chData.tx_air_util !== undefined ? chData.tx_air_util : null);

    const elChanUtil = document.getElementById("dash-kpi-chan-util");
    const elChanTx = document.getElementById("dash-kpi-chan-tx");

    if (elChanUtil && chanUtil != null) {
      elChanUtil.textContent = `${Number(chanUtil).toFixed(1)} %`;
    }
    if (elChanTx && airTx != null) {
      elChanTx.textContent = `Emisión propia: ${Number(airTx).toFixed(1)} %`;
    }
  }

  updateDashboardRpiKpi(telem) {
    if (!telem) return;
    this.systemTelemetry = telem;

    const elRpiTemp = document.getElementById("dash-kpi-rpi-temp");
    const elRpiCpu = document.getElementById("dash-kpi-rpi-cpu");
    const elRpiUptime = document.getElementById("dash-kpi-rpi-uptime");
    const elRpiBadge = document.getElementById("dash-kpi-rpi-badge");

    const temp = telem.cpu_temp != null ? telem.cpu_temp : (telem.temp_c != null ? telem.temp_c : null);
    if (elRpiTemp && temp != null) {
      elRpiTemp.textContent = `${Number(temp).toFixed(1)} °C`;
      if (temp > 65) {
        elRpiTemp.style.color = "var(--danger)";
      } else {
        elRpiTemp.style.color = "var(--text-main)";
      }
    }

    if (elRpiCpu) {
      const ramPct = telem.ram_pct != null ? telem.ram_pct : (telem.ram_percent != null ? telem.ram_percent : telem.memory_usage_pct);
      const ramStr = ramPct != null ? `${Math.round(ramPct)}%` : "--";
      const cpuVal = telem.load_1m != null ? telem.load_1m : (telem.cpu_usage_pct != null ? `${Math.round(telem.cpu_usage_pct)}%` : "--");
      elRpiCpu.textContent = `CPU: ${cpuVal} · RAM: ${ramStr}`;
    }

    if (elRpiUptime) {
      const uptimeStr = telem.sys_uptime || telem.system_uptime_human || telem.bot_uptime_human || telem.uptime_human;
      if (uptimeStr) {
        elRpiUptime.textContent = `Uptime: ${uptimeStr}`;
      }
    }

    if (elRpiBadge) {
      elRpiBadge.textContent = "Online";
    }
  }

  renderDashboard(data) {
    if (!data) return;
    this.lastDashboardData = data;

    // 1. KPI Nodos
    const nodes = data.nodes || {};
    const elNodesTotal = document.getElementById("dash-kpi-nodes-total");
    const elNodesActive = document.getElementById("dash-kpi-nodes-active");
    const elNodesSub = document.getElementById("dash-kpi-nodes-sub");

    if (elNodesTotal) elNodesTotal.textContent = nodes.total != null ? nodes.total : "--";
    if (elNodesActive) elNodesActive.textContent = `${nodes.active_24h != null ? nodes.active_24h : "--"} activos en 24h`;
    if (elNodesSub) {
      elNodesSub.textContent = `RF: ${nodes.rf ?? "--"} · MQTT: ${nodes.mqtt ?? "--"} · 1h: ${nodes.active_1h ?? "--"}`;
    }

    // 2. KPI SNR de Radio
    const snr = data.snr || {};
    const elSnrAvg = document.getElementById("dash-kpi-snr-avg");
    const elSnrQuality = document.getElementById("dash-kpi-snr-quality");
    const elSnrCount = document.getElementById("dash-kpi-snr-count");
    const elSnrBadge = document.getElementById("dash-snr-badge");

    if (elSnrAvg) {
      elSnrAvg.textContent = snr.avg != null ? `${snr.avg.toFixed(1)} dB` : "-- dB";
    }
    if (elSnrQuality) {
      if (snr.avg != null) {
        if (snr.avg >= 5) elSnrQuality.textContent = "🟢 Excelente calidad de enlace";
        else if (snr.avg >= 0) elSnrQuality.textContent = "🔵 Buena calidad de enlace";
        else if (snr.avg >= -5) elSnrQuality.textContent = "🟡 Calidad regular de enlace";
        else elSnrQuality.textContent = "🔴 Señal débil / límite de enlace";
      } else {
        elSnrQuality.textContent = "Sin datos SNR de radio";
      }
    }
    if (elSnrCount) {
      elSnrCount.textContent = `Basado en ${snr.count || 0} nodos RF directos`;
    }
    if (elSnrBadge) {
      elSnrBadge.textContent = `Promedio: ${snr.avg != null ? snr.avg.toFixed(1) : "--"} dB`;
    }

    // 3. KPI Ocupación de Canal LoRa
    const chanMetrics = data.channel_metrics || this.channelMetrics || {};
    this.updateDashboardChannelKpi(chanMetrics);

    // 4. KPI Servidor RPi Zero 2W
    const telem = data.system_telemetry || this.systemTelemetry || {};
    this.updateDashboardRpiKpi(telem);

    // Renderizar Gráficas Offline
    this.renderDashboardTrafficChart(data.activity_24h || []);
    this.renderDashboardDonut(data.nodes || {});
    this.renderDashboardSnrHistogram(data.snr || {});
    this.renderDashboardRoles(data.roles || {}, data.nodes?.total || 0);
    this.renderDashboardRecentNodes(data.recent_nodes || []);
  }

  renderDashboardTrafficChart(activity24h) {
    const container = document.getElementById("dash-chart-traffic-container");
    const elTotal = document.getElementById("dash-traffic-total");
    if (!container) return;

    if (!Array.isArray(activity24h) || activity24h.length === 0) {
      container.innerHTML = `<div style="display: flex; align-items: center; justify-content: center; height: 100%; color: var(--text-muted); font-size: 0.85rem;">Sin actividad registrada en 24h</div>`;
      if (elTotal) elTotal.textContent = "0 eventos";
      return;
    }

    const totalEvents = activity24h.reduce((acc, curr) => acc + (curr.total || 0), 0);
    if (elTotal) elTotal.textContent = `${totalEvents} eventos`;

    const maxVal = Math.max(5, ...activity24h.map(a => a.total || 0));
    const width = 500;
    const height = 150;
    const paddingLeft = 30;
    const paddingRight = 10;
    const paddingTop = 15;
    const paddingBottom = 25;
    const plotWidth = width - paddingLeft - paddingRight;
    const plotHeight = height - paddingTop - paddingBottom;
    const barSlot = plotWidth / activity24h.length;
    const barWidth = Math.max(4, barSlot - 6);

    let barsHtml = "";
    activity24h.forEach((item, idx) => {
      const x = paddingLeft + (idx * barSlot) + 3;
      const h = Math.max(item.total > 0 ? 3 : 0, Math.round(((item.total || 0) / maxVal) * plotHeight));
      const y = paddingTop + plotHeight - h;

      const hourLabel = item.hour != null ? `${item.hour}h` : "";
      const showLabel = (idx % 4 === 0) || (idx === activity24h.length - 1);

      barsHtml += `
        <g class="dash-bar-group">
          <rect x="${x}" y="${y}" width="${barWidth}" height="${h}" rx="3" fill="url(#trafficGrad)" class="dash-svg-bar">
            <title>Hora ${item.hour || idx}:00: ${item.total || 0} eventos\n(Pings: ${item.pings || 0}, Comandos: ${item.commands || 0}, Capturas: ${item.packets || 0})</title>
          </rect>
          ${showLabel ? `<text x="${x + (barWidth / 2)}" y="${height - 8}" font-size="9" fill="var(--text-muted)" text-anchor="middle">${hourLabel}</text>` : ""}
        </g>
      `;
    });

    const svgHtml = `
      <svg viewBox="0 0 ${width} ${height}" style="width: 100%; height: 100%; overflow: visible;" xmlns="http://www.w3.org/2000/svg">
        <defs>
          <linearGradient id="trafficGrad" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%" stop-color="#38bdf8" />
            <stop offset="100%" stop-color="#818cf8" />
          </linearGradient>
        </defs>
        <!-- Líneas guía horizontales -->
        <line x1="${paddingLeft}" y1="${paddingTop}" x2="${width - paddingRight}" y2="${paddingTop}" stroke="rgba(255,255,255,0.06)" stroke-dasharray="3,3" />
        <line x1="${paddingLeft}" y1="${paddingTop + (plotHeight / 2)}" x2="${width - paddingRight}" y2="${paddingTop + (plotHeight / 2)}" stroke="rgba(255,255,255,0.06)" stroke-dasharray="3,3" />
        <line x1="${paddingLeft}" y1="${paddingTop + plotHeight}" x2="${width - paddingRight}" y2="${paddingTop + plotHeight}" stroke="rgba(255,255,255,0.12)" />
        <text x="${paddingLeft - 4}" y="${paddingTop + 8}" font-size="9" fill="var(--text-muted)" text-anchor="end">${maxVal}</text>
        <text x="${paddingLeft - 4}" y="${paddingTop + plotHeight}" font-size="9" fill="var(--text-muted)" text-anchor="end">0</text>
        ${barsHtml}
      </svg>
    `;

    container.innerHTML = svgHtml;
  }

  renderDashboardDonut(nodes) {
    const container = document.getElementById("dash-chart-donut-container");
    const legend = document.getElementById("dash-donut-legend");
    const elPct = document.getElementById("dash-nodes-active-pct");
    if (!container || !legend) return;

    const total = nodes.total || 0;
    const a1h = nodes.active_1h || 0;
    const a24h = Math.max(0, (nodes.active_24h || 0) - a1h);
    const a7d = Math.max(0, (nodes.active_7d || 0) - (nodes.active_24h || 0));
    const inact = Math.max(0, total - (nodes.active_7d || 0));

    const activePct = total > 0 ? Math.round(((nodes.active_24h || 0) / total) * 100) : 0;
    if (elPct) elPct.textContent = `${activePct}% activos`;

    const segments = [
      { label: "< 1 hora", count: a1h, color: "#10b981" },
      { label: "1h - 24 horas", count: a24h, color: "#3b82f6" },
      { label: "1d - 7 días", count: a7d, color: "#f59e0b" },
      { label: "> 7 días / Inactivos", count: inact, color: "#6b7280" }
    ];

    if (total === 0) {
      container.innerHTML = `<div style="display: flex; align-items: center; justify-content: center; height: 100%; color: var(--text-muted); font-size: 0.8rem;">Sin nodos</div>`;
      legend.innerHTML = "";
      return;
    }

    const r = 40;
    const circumference = 2 * Math.PI * r;
    let accumulatedAngle = 0;
    let circlesHtml = "";

    segments.forEach(seg => {
      if (seg.count <= 0) return;
      const pct = seg.count / total;
      const dashLength = pct * circumference;
      const dashSpace = circumference - dashLength;
      const offset = -accumulatedAngle;
      accumulatedAngle += dashLength;

      circlesHtml += `
        <circle cx="60" cy="60" r="${r}" fill="none" stroke="${seg.color}" stroke-width="15"
          stroke-dasharray="${dashLength.toFixed(2)} ${dashSpace.toFixed(2)}"
          stroke-dashoffset="${offset.toFixed(2)}"
          class="dash-donut-segment">
          <title>${seg.label}: ${seg.count} nodos (${Math.round(pct * 100)}%)</title>
        </circle>
      `;
    });

    container.innerHTML = `
      <svg viewBox="0 0 120 120" style="width: 100%; height: 100%; transform: rotate(-90deg);" xmlns="http://www.w3.org/2000/svg">
        <circle cx="60" cy="60" r="${r}" fill="none" stroke="rgba(255,255,255,0.06)" stroke-width="15" />
        ${circlesHtml}
      </svg>
      <div style="position: absolute; text-align: center; pointer-events: none;">
        <span style="font-size: 1.3rem; font-weight: 700; color: var(--text-main); display: block; line-height: 1;">${total}</span>
        <span style="font-size: 0.68rem; color: var(--text-muted); text-transform: uppercase; letter-spacing: 0.5px;">Nodos</span>
      </div>
    `;
    container.style.position = "relative";
    container.style.display = "flex";
    container.style.alignItems = "center";
    container.style.justifyContent = "center";

    // Leyenda
    let legendHtml = "";
    segments.forEach(seg => {
      const pct = total > 0 ? Math.round((seg.count / total) * 100) : 0;
      legendHtml += `
        <div style="display: flex; justify-content: space-between; align-items: center; gap: 8px;">
          <div style="display: flex; align-items: center; gap: 6px;">
            <span style="width: 9px; height: 9px; border-radius: 50%; background: ${seg.color}; display: inline-block;"></span>
            <span style="color: var(--text-main); font-size: 0.76rem;">${seg.label}</span>
          </div>
          <span style="font-weight: 600; color: var(--text-muted); font-size: 0.76rem;">${seg.count} <span style="font-weight: 400; font-size: 0.7rem;">(${pct}%)</span></span>
        </div>
      `;
    });
    legend.innerHTML = legendHtml;
  }

  renderDashboardSnrHistogram(snr) {
    const container = document.getElementById("dash-chart-snr-container");
    if (!container) return;

    const categories = [
      { label: "Excelente (> 5 dB)", count: snr.excellent || 0, color: "#10b981" },
      { label: "Buena (0 a 5 dB)", count: snr.good || 0, color: "#3b82f6" },
      { label: "Regular (-5 a 0 dB)", count: snr.fair || 0, color: "#f59e0b" },
      { label: "Débil (< -5 dB)", count: snr.poor || 0, color: "#ef4444" }
    ];

    const totalCount = snr.count || 0;
    if (totalCount === 0) {
      container.innerHTML = `<div style="display: flex; align-items: center; justify-content: center; height: 100%; color: var(--text-muted); font-size: 0.85rem;">Sin mediciones de SNR RF disponibles</div>`;
      return;
    }

    const maxVal = Math.max(1, ...categories.map(c => c.count));
    let rowsHtml = "";

    categories.forEach((cat) => {
      const pct = totalCount > 0 ? Math.round((cat.count / totalCount) * 100) : 0;
      const barPct = Math.round((cat.count / maxVal) * 100);

      rowsHtml += `
        <div style="display: flex; flex-direction: column; gap: 4px;">
          <div style="display: flex; justify-content: space-between; font-size: 0.78rem;">
            <span style="color: var(--text-main); font-weight: 500;">${cat.label}</span>
            <span style="color: var(--text-muted); font-weight: 600;">${cat.count} nodos (${pct}%)</span>
          </div>
          <div style="width: 100%; height: 10px; background: rgba(255,255,255,0.06); border-radius: 4px; overflow: hidden;">
            <div style="width: ${barPct}%; height: 100%; background: ${cat.color}; border-radius: 4px; transition: width 0.4s ease;"></div>
          </div>
        </div>
      `;
    });

    container.innerHTML = `
      <div style="display: flex; flex-direction: column; justify-content: space-around; height: 100%; padding: 4px 0;">
        ${rowsHtml}
      </div>
    `;
  }

  renderDashboardRoles(roles, totalNodes) {
    const container = document.getElementById("dash-chart-roles-container");
    if (!container) return;

    const entries = Object.entries(roles || {}).sort((a, b) => b[1] - a[1]);
    if (entries.length === 0) {
      container.innerHTML = `<div style="display: flex; align-items: center; justify-content: center; height: 100%; color: var(--text-muted); font-size: 0.85rem;">Sin roles identificados</div>`;
      return;
    }

    let html = "";
    entries.forEach(([roleName, count]) => {
      const pct = totalNodes > 0 ? Math.round((count / totalNodes) * 100) : 0;
      let badgeColor = "rgba(56, 189, 248, 0.15)";
      let textColor = "#38bdf8";

      if (roleName.includes("ROUTER")) {
        badgeColor = "rgba(168, 85, 247, 0.15)";
        textColor = "#a855f7";
      } else if (roleName.includes("REPEATER")) {
        badgeColor = "rgba(245, 158, 11, 0.15)";
        textColor = "#f59e0b";
      }

      html += `
        <div style="background: rgba(255,255,255,0.03); border: 1px solid var(--border-color); border-radius: 6px; padding: 6px 10px; display: flex; align-items: center; justify-content: space-between; gap: 8px;">
          <div style="display: flex; align-items: center; gap: 8px; min-width: 0;">
            <span class="badge" style="background: ${badgeColor}; color: ${textColor}; font-weight: 600; font-size: 0.72rem;">${this.escapeHtml(roleName)}</span>
          </div>
          <div style="display: flex; align-items: center; gap: 8px; flex-shrink: 0;">
            <div style="width: 60px; height: 6px; background: rgba(255,255,255,0.08); border-radius: 3px; overflow: hidden;">
              <div style="width: ${pct}%; height: 100%; background: ${textColor};"></div>
            </div>
            <span style="font-size: 0.76rem; font-weight: 600; color: var(--text-main);">${count} <span style="color: var(--text-muted); font-weight: 400; font-size: 0.7rem;">(${pct}%)</span></span>
          </div>
        </div>
      `;
    });

    container.innerHTML = html;
  }

  renderDashboardRecentNodes(recentNodes) {
    const tbody = document.getElementById("dash-tbody-recent-nodes");
    if (!tbody) return;

    const localId = (this.localNode?.my_node_id || "").toLowerCase();
    const localName = (this.localNode?.name || "").toLowerCase();
    const localShort = (this.localNode?.short_name || "").toLowerCase();

    const filteredNodes = (recentNodes || []).filter(node => {
      const nid = (node.node_id || "").toLowerCase();
      const nname = (node.user_long_name || node.name || "").toLowerCase();
      const nshort = (node.user_short_name || node.short_name || "").toLowerCase();

      if (localId && (nid === localId || nid.replace("!", "") === localId.replace("!", ""))) return false;
      if (localName && nname === localName) return false;
      if (localShort && nshort === localShort) return false;
      if (nname.includes("picobot")) return false;
      return true;
    }).slice(0, 5);

    if (filteredNodes.length === 0) {
      tbody.innerHTML = `<tr><td colspan="7" style="text-align: center; color: var(--text-muted); padding: 16px;">No hay nodos escuchados recientemente</td></tr>`;
      return;
    }

    let rowsHtml = "";
    filteredNodes.forEach(node => {
      const nodeName = this.escapeHtml(node.user_long_name || node.name || node.user_short_name || node.short_name || "Desconocido");
      const nodeId = this.escapeHtml(node.node_id || "--");
      const hexId = node.node_num != null ? `!${Number(node.node_num).toString(16).toLowerCase()}` : (nodeId.startsWith("!") ? nodeId : `!${nodeId}`);
      const hw = this.escapeHtml(node.hw_model || "--");
      const role = this.escapeHtml(node.role || "CLIENT");
      const snrVal = node.snr != null ? `${node.snr.toFixed(1)} dB` : "--";
      const batVal = node.battery != null ? `${node.battery}%` : (node.battery_level != null ? `${node.battery_level}%` : "--");
      const lastHeard = node.last_heard ? this.formatRelativeOrDate(node.last_heard) : "--";

      let snrColor = "var(--text-muted)";
      if (node.snr != null) {
        if (node.snr >= 5) snrColor = "var(--success)";
        else if (node.snr >= 0) snrColor = "#38bdf8";
        else if (node.snr >= -5) snrColor = "var(--warning)";
        else snrColor = "var(--danger)";
      }

      rowsHtml += `
        <tr>
          <td style="font-weight: 600; color: var(--text-main);">${nodeName}</td>
          <td><code style="font-size: 0.78rem; background: var(--bg-input); padding: 2px 6px; border-radius: 4px;">${hexId}</code></td>
          <td style="font-size: 0.8rem; color: var(--text-muted);">${hw}</td>
          <td><span class="badge" style="font-size: 0.72rem;">${role}</span></td>
          <td style="font-weight: 600; color: ${snrColor};">${snrVal}</td>
          <td style="font-size: 0.8rem;">${batVal}</td>
          <td style="font-size: 0.8rem; color: var(--text-muted);">${lastHeard}</td>
        </tr>
      `;
    });

    tbody.innerHTML = rowsHtml;
  }

  // ==========================================================================
  // Utilidades y Toasts
  // ==========================================================================
  sendAction(action, params = {}) {
    if (!this.ws || this.ws.readyState !== WebSocket.OPEN) {
      return;
    }

    const req = {
      action: action,
      req_id: "req_" + Math.random().toString(36).substring(2, 9),
      params: params,
    };

    this.ws.send(JSON.stringify(req));
  }

  showToast(message, type = "info") {
    if (!this.toastContainer) return;

    const toast = document.createElement("div");
    toast.className = "toast";
    if (type === "danger") toast.style.borderLeftColor = "var(--danger)";
    if (type === "warning") toast.style.borderLeftColor = "var(--warning)";
    toast.textContent = message;

    this.toastContainer.appendChild(toast);

    setTimeout(() => {
      toast.style.opacity = "0";
      toast.style.transform = "translateY(10px)";
      toast.style.transition = "all 0.3s ease";
      setTimeout(() => toast.remove(), 300);
    }, 3000);
  }

  escapeHtml(str) {
    if (!str) return "";
    return String(str)
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;")
      .replace(/'/g, "&#039;");
  }

  // ==========================================================================
  // Pestaña 13: Información y Condiciones del Proyecto (Info)
  // ==========================================================================
  initInfoListeners() {
    if (this.btnRefreshInfo) {
      this.btnRefreshInfo.addEventListener("click", () => {
        this.loadProjectInfo();
        this.showToast("Parámetros y condiciones actualizados");
      });
    }

    if (this.infoSearchInput) {
      this.infoSearchInput.addEventListener("input", (e) => {
        const query = e.target.value.toLowerCase().trim();
        if (this.btnClearInfoSearch) {
          this.btnClearInfoSearch.style.display = query ? "inline-block" : "none";
        }
        this.filterInfoBlocks(query);
      });
    }

    if (this.btnClearInfoSearch) {
      this.btnClearInfoSearch.addEventListener("click", () => {
        if (this.infoSearchInput) {
          this.infoSearchInput.value = "";
          this.infoSearchInput.dispatchEvent(new Event("input"));
          this.infoSearchInput.focus();
        }
      });
    }

    // Scroll suave y resaltado al hacer clic en chips de navegación
    document.querySelectorAll(".info-chip").forEach(chip => {
      chip.addEventListener("click", (e) => {
        const targetId = chip.getAttribute("href");
        if (targetId && targetId.startsWith("#")) {
          e.preventDefault();
          const targetEl = document.querySelector(targetId);
          if (targetEl) {
            targetEl.scrollIntoView({ behavior: "smooth", block: "start" });
            targetEl.classList.add("highlight");
            setTimeout(() => targetEl.classList.remove("highlight"), 1200);
          }
        }
      });
    });
  }

  loadProjectInfo() {
    this.sendAction("get_project_info");
  }

  filterInfoBlocks(query) {
    const blocks = document.querySelectorAll(".info-block");
    if (!query) {
      blocks.forEach(b => {
        b.style.display = "";
        b.querySelectorAll("tbody tr").forEach(tr => tr.style.display = "");
      });
      return;
    }

    blocks.forEach(block => {
      let blockMatches = false;
      const title = block.querySelector("h3")?.textContent.toLowerCase() || "";
      const paragraph = block.querySelector("p")?.textContent.toLowerCase() || "";

      if (title.includes(query) || paragraph.includes(query)) {
        blockMatches = true;
      }

      // Filtrar filas de tabla
      const rows = block.querySelectorAll("tbody tr");
      let visibleRows = 0;
      rows.forEach(tr => {
        const text = tr.textContent.toLowerCase();
        if (text.includes(query) || blockMatches) {
          tr.style.display = "";
          visibleRows++;
        } else {
          tr.style.display = "none";
        }
      });

      if (rows.length > 0) {
        block.style.display = (visibleRows > 0 || blockMatches) ? "" : "none";
      } else {
        // Bloque de tarjetas o párrafos
        const textContent = block.textContent.toLowerCase();
        block.style.display = textContent.includes(query) ? "" : "none";
      }
    });
  }

  renderProjectInfo(data) {
    if (!data) return;
    const cfg = data.env_config || {};
    const tasks = data.tasks_control || [];

    // 1. Trazas
    const enableTracesBadge = document.getElementById("info-live-enable-traces");
    if (enableTracesBadge) {
      enableTracesBadge.textContent = cfg.enable_traces ? "Traces Habilitados" : "Traces Deshabilitados (ENABLE_TRACES=False)";
      enableTracesBadge.style.background = cfg.enable_traces ? "rgba(52, 211, 153, 0.15)" : "rgba(248, 113, 113, 0.15)";
      enableTracesBadge.style.color = cfg.enable_traces ? "#34d399" : "#f87171";
    }

    const setTxt = (id, val) => {
      const el = document.getElementById(id);
      if (el) el.textContent = val !== undefined && val !== null ? val : "--";
    };

    setTxt("info-val-router-start-hour", `${String(cfg.router_trace_start_hour ?? 6).padStart(2, "0")}:00`);
    setTxt("info-val-router-cooldown-sec", cfg.router_trace_interval_seconds ?? 40);
    setTxt("info-val-router-reload-hours", cfg.router_trace_interval_hours ?? 24);
    setTxt("info-val-router-max-hops", cfg.router_max_hops ?? 2);
    setTxt("info-val-client-offpeak-min", cfg.traces_interval_offpeak_min ?? 5);
    setTxt("info-val-client-reload-hours", cfg.traces_reload_interval_hours ?? 120);
    setTxt("info-val-client-hops", cfg.traces_hops ?? 2);
    setTxt("info-val-client-inactive-days", cfg.traces_max_inactive_days ?? 7);

    // 2. Routers
    const routerList = cfg.router_nodes || [];
    const routerCountBadge = document.getElementById("info-live-router-count-badge");
    if (routerCountBadge) {
      routerCountBadge.textContent = `${routerList.length} Routers Configurados`;
    }
    setTxt("info-val-router-telem-hour", `${String(cfg.router_telemetry_start_hour ?? 7).padStart(2, "0")}:00`);
    setTxt("info-val-base-node", cfg.base_node_short_name || "RAU0");

    const routerListContainer = document.getElementById("info-val-router-list");
    if (routerListContainer) {
      if (routerList.length === 0) {
        routerListContainer.textContent = "Ningún router especificado explícitamente en ROUTER_NODES (se utiliza auto-detección por rol ROUTER/REPEATER con traza exitosa).";
        routerListContainer.style.color = "var(--text-muted)";
      } else {
        routerListContainer.innerHTML = routerList.map(r => `<span class="badge" style="background: rgba(56, 189, 248, 0.15); color: #38bdf8; margin: 2px 4px 2px 0;">${this.escapeHtml(r)}</span>`).join("");
      }
    }

    // 3. Clima y AEMET
    setTxt("info-val-aemet-prov", cfg.aemet_province || "Cádiz");
    setTxt("info-val-aemet-city", cfg.aemet_city || "Chipiona");
    setTxt("info-val-aemet-period", cfg.aemet_period || "1h");
    setTxt("info-val-aemet-station", cfg.aemet_observation_station || "5972X");

    // 4. Tabla de Tareas Cron en Vivo
    if (this.infoTbodyTasks) {
      const taskMetaMap = {
        "send_trace": { desc: "Encolar traceroutes a routers matinales y clientes nocturnos", cadence: "Cada 1 min (según cooldown)" },
        "router_telemetry_request": { desc: "Petición diaria de batería a routers cercanos a las 07:00 AM", cadence: "Diario (1440 min)" },
        "aemet_fetch": { desc: "Descarga de alertas meteorológicas activas de AEMET", cadence: cfg.aemet_period ? `Según periodo (${cfg.aemet_period})` : "Cada 60 min" },
        "aemet_weather_fetch": { desc: "Descarga de predicción meteorológica para /weather", cadence: "Cada 60 min" },
        "aemet_forecast_fetch": { desc: "Descarga de predicción municipal diaria (7d) y horaria", cadence: "Cada 3 horas (180 min)" },
        "aemet_observation_fetch": { desc: "Descarga de estación física meteorológica", cadence: "Cada 60 min" },
        "maritime_aemet": { desc: "Descarga oficial de boletín marítimo costero", cadence: "12:05 y 20:05 Madrid" },
        "maritime_aemet_success": { desc: "Última descarga exitosa de boletín marítimo costero", cadence: "12:05 y 20:05 Madrid" },
        "maritime_aemet_attempt": { desc: "Último intento de descarga de boletín marítimo", cadence: "Reintento cada 10 min en ventana" },
        "tides_fetch": { desc: "Descarga de extremos de marea para /marea", cadence: `Cada ${cfg.tides_period_min || 360} min (6h)` },
        "marea_ondemand": { desc: "Descarga de marea bajo demanda por comando de usuario", cadence: "Bajo demanda (mín 10 min)" },
        "aemet_key_expiry_check": { desc: "Comprobación de caducidad del token JWT de AEMET", cadence: "Diario (1440 min)" },
        "aemet_key_expiry_warn": { desc: "Aviso emitido por radio ante caducidad inminente de API Key", cadence: "Diario (si expira en ≤10d)" },
        "chiste_upload": { desc: "Subida a servidor de chistes aportados por usuarios", cadence: "Cada 5 min (si hay pendientes)" },
        "chiste_download": { desc: "Descarga de nuevos chistes de la API", cadence: "Cada 10 min" },
        "encuestas_expire": { desc: "Cierre de encuestas que hayan alcanzado su fecha fin", cadence: "Cada 1 min" },
      };

      if (!tasks || tasks.length === 0) {
        this.infoTbodyTasks.innerHTML = `
          <tr>
            <td colspan="4" style="text-align: center; color: var(--text-muted); padding: 20px;">
              No hay tareas registradas en tasks_control todavía.
            </td>
          </tr>
        `;
      } else {
        let rowsHtml = "";
        tasks.forEach(t => {
          const name = t.name || "";
          const meta = taskMetaMap[name] || {
            desc: name.startsWith("maritime_") ? "Intento de descarga de boletín marítimo" :
                  name.startsWith("aemet_publish_ch_") ? `Publicación de alertas en canal ${name.replace('aemet_publish_ch_', '')}` :
                  name.startsWith("aemet_key_warn_") ? "Aviso diario de caducidad de API Key AEMET" : "Tarea de control del cron",
            cadence: "Automática",
          };

          const ts = t.last_run_at;
          const fullTime = ts ? this.formatFullDateTime(ts) : "--";
          const relTime = ts ? this.formatRelativeOrDate(ts) : "--";
          const extraBadge = t.extra ? `<div style="font-family: monospace; font-size: 0.72rem; color: var(--text-muted); margin-top: 2px;">info: ${this.escapeHtml(t.extra)}</div>` : "";

          rowsHtml += `
            <tr>
              <td>
                <span style="font-family: monospace; font-weight: 700; color: var(--primary);">${this.escapeHtml(name)}</span>
                ${extraBadge}
              </td>
              <td style="font-size: 0.83rem; color: var(--text-main); line-height: 1.4;">
                ${this.escapeHtml(meta.desc)}
              </td>
              <td>
                <span class="badge" style="background: rgba(148, 163, 184, 0.12); color: var(--text-main); font-size: 0.76rem;">${this.escapeHtml(meta.cadence)}</span>
              </td>
              <td style="font-size: 0.82rem;">
                <div style="font-weight: 600; color: var(--text-main);">${relTime}</div>
                <div style="font-size: 0.74rem; color: var(--text-muted); margin-top: 1px;">${fullTime}</div>
              </td>
            </tr>
          `;
        });
        this.infoTbodyTasks.innerHTML = rowsHtml;
      }

      if (this.infoLiveTasksCount) {
        this.infoLiveTasksCount.textContent = `${tasks.length} tareas registradas`;
      }
    }
  }
}

// Inicialización global al cargar DOM
document.addEventListener("DOMContentLoaded", () => {
  window.dashboard = new MeshDashboard();
});
