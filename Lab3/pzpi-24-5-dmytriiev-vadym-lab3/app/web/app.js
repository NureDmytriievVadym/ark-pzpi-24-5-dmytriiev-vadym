/* Calure web console: vanilla JavaScript SPA over the REST API. */

const I18N = {
  uk: {
    "auth.tagline": "Спільний планувальник навчання",
    "auth.email": "Електронна пошта",
    "auth.password": "Пароль",
    "auth.login": "Увійти",
    "auth.logout": "Вийти",
    "auth.hint": "Демонстраційний доступ: vadym@calure.local / password123",
    "nav.dashboard": "Огляд",
    "nav.tasks": "Задачі",
    "nav.plans": "Плани",
    "nav.calendar": "Календар",
    "nav.documents": "Документи",
    "nav.time": "Час",
    "nav.devices": "Пристрої",
    "nav.admin": "Адміністрування",
    "common.team": "Команда",
    "common.refresh": "Оновити",
    "common.save": "Зберегти",
    "common.create": "Створити",
    "common.delete": "Видалити",
    "common.cancel": "Скасувати",
    "common.actions": "Дії",
    "common.status": "Статус",
    "common.title": "Назва",
    "common.priority": "Пріоритет",
    "common.assignee": "Виконавець",
    "common.estimate": "Оцінка, хв",
    "common.due": "Дедлайн",
    "common.notes": "Нотатки",
    "common.start": "Початок",
    "common.end": "Кінець",
    "common.date": "Дата",
    "common.timezone": "Часовий пояс",
    "common.locale": "Мова",
    "common.no_data": "Даних ще немає.",
    "common.saved": "Збережено",
    "common.error": "Помилка",
    "common.unassigned": "Без виконавця",
    "common.minutes": "хв",
    "common.confirm": "Підтвердити",
    "common.close": "Закрити",
    "loading": "Завантаження…",
    "dashboard.conflicts": "Конфлікти планування",
    "dashboard.priority": "Пріоритет задач",
    "dashboard.planfact": "План і факт",
    "dashboard.no_conflicts": "Конфліктів не виявлено.",
    "dashboard.planned": "План, хв",
    "dashboard.actual": "Факт, хв",
    "dashboard.deviation": "Відхилення",
    "dashboard.open_tasks": "Активні задачі",
    "dashboard.conflicts_count": "Конфлікти",
    "dashboard.online_devices": "Пристрої онлайн",
    "dashboard.completion": "Виконано задач",
    "dashboard.latest_plan": "Останній план",
    "dashboard.no_plan": "План ще не створено.",
    "dashboard.suggestions": "Пропозиції (не застосовуються автоматично)",
    "dashboard.team_load": "Навантаження за задачами",
    "tasks.new": "Нова задача",
    "tasks.list": "Задачі команди",
    "tasks.dependencies": "Залежності",
    "tasks.add_dependency": "Додати залежність",
    "tasks.depends_on": "Залежить від",
    "tasks.no_deps": "Залежностей немає.",
    "tasks.no_tasks": "Задач ще немає.",
    "status.todo": "Заплановано",
    "status.in_progress": "У роботі",
    "status.blocked": "Заблоковано",
    "status.done": "Виконано",
    "status.cancelled": "Скасовано",
    "priority.low": "Низький",
    "priority.medium": "Середній",
    "priority.high": "Високий",
    "priority.critical": "Критичний",
    "plans.generate": "Згенерувати чернетку плану",
    "plans.start_date": "Дата початку",
    "plans.capacity": "Годин на день, хв",
    "plans.approve": "Погодити",
    "plans.reject": "Відхилити",
    "plans.comments": "Коментарі",
    "plans.add_comment": "Додати коментар",
    "plans.entries": "Позиції плану",
    "plans.version": "Версія",
    "plans.no_plans": "Планів ще немає.",
    "plans.draft": "Чернетка",
    "plans.approved": "Погоджено",
    "plans.rejected": "Відхилено",
    "plans.superseded": "Замінено",
    "plans.unscheduled": "Не заплановано",
    "plans.late": "Із запізненням",
    "calendar.new": "Нова подія",
    "calendar.import": "Імпорт iCalendar",
    "calendar.export": "Експорт iCalendar",
    "calendar.all_day": "Увесь день",
    "calendar.import_btn": "Імпортувати",
    "calendar.no_events": "Подій ще немає.",
    "documents.new": "Новий документ",
    "documents.filename": "Ім’я файлу",
    "documents.content_type": "Тип вмісту",
    "documents.size": "Розмір, байт",
    "documents.storage": "Ключ сховища",
    "documents.fields": "Витягнуті поля",
    "documents.add_field": "Додати поле",
    "documents.raw": "Значення",
    "documents.quote": "Фрагмент-джерело",
    "documents.confidence": "Впевненість",
    "documents.confirm": "Підтвердити",
    "documents.reject": "Відхилити",
    "documents.no_documents": "Документів ще немає.",
    "documents.select": "Виберіть документ для перегляду полів.",
    "field.task_title": "Назва задачі",
    "field.description": "Опис",
    "field.due_date": "Дедлайн",
    "field.estimate_minutes": "Оцінка, хв",
    "extraction.pending": "Очікує",
    "extraction.confirmed": "Підтверджено",
    "extraction.rejected": "Відхилено",
    "time.new": "Нова тайм-сесія",
    "time.summary": "План і факт",
    "time.sessions": "Тайм-сесії",
    "time.note": "Коментар",
    "time.source": "Джерело",
    "time.duration": "Тривалість",
    "time.sessions_count": "Сесій",
    "source.manual": "Вручну",
    "source.android": "Android",
    "source.esp32": "ESP32",
    "devices.pairing": "Підключення ESP32",
    "devices.pairing_hint": "Згенеруйте код і введіть його в симуляторі або на пристрої командою pair.",
    "devices.generate_code": "Згенерувати код",
    "devices.code_expires": "Код діє до",
    "devices.list": "Пристрої команди",
    "devices.serial": "Серійний номер",
    "devices.firmware": "Прошивка",
    "devices.last_seen": "Останній зв’язок",
    "devices.online": "Онлайн",
    "devices.offline": "Офлайн",
    "devices.settings": "Налаштування",
    "devices.edit": "Налаштувати",
    "devices.no_devices": "Пристроїв ще немає.",
    "devices.brightness": "Яскравість",
    "devices.work": "Робочий інтервал, хв",
    "devices.break": "Перерва, хв",
    "devices.sync": "Інтервал синхронізації, с",
    "devices.offset": "Зсув UTC, хв",
    "devices.buzzer": "Звуковий сигнал",
    "devices.active": "Активний",
    "admin.stats": "Показники системи",
    "admin.users": "Користувачі",
    "admin.user": "Користувач",
    "admin.role": "Роль",
    "admin.settings": "Налаштування системи",
    "admin.backups": "Резервні копії",
    "admin.audit": "Журнал аудиту",
    "admin.create_backup": "Створити копію",
    "admin.backup_note": "Примітка до копії",
    "admin.restore": "Відновити",
    "admin.download": "Завантажити",
    "admin.anonymize": "Анонімізувати",
    "admin.activate": "Активувати",
    "admin.deactivate": "Деактивувати",
    "admin.promote": "Зробити адміністратором",
    "admin.demote": "Зняти права адміністратора",
    "admin.superuser": "Суперадміністратор",
    "admin.active": "Активний",
    "admin.export": "Експортувати дані (JSON)",
    "admin.import": "Імпортувати дані",
    "admin.import_btn": "Імпортувати JSON",
    "admin.certificates": "Сертифікати TLS",
    "admin.no_certs": "Сертифікат не налаштовано.",
    "admin.app_name": "Назва застосунку",
    "admin.default_locale": "Мова за замовчуванням",
    "admin.default_timezone": "Часовий пояс за замовчуванням",
    "admin.capacity_default": "Денна ємність, хв",
    "admin.max_upload": "Максимальний розмір файлу, МБ",
    "admin.retention": "Термін зберігання, міс.",
    "admin.llm": "LLM-витягування увімкнено",
    "admin.maintenance": "Режим обслуговування",
    "admin.support": "Контакт підтримки",
    "admin.no_backups": "Резервних копій ще немає.",
    "admin.restore_confirm": "Введіть RESTORE для підтвердження відновлення:",
    "admin.imported": "Дані імпортовано",
    "confirm_delete": "Видалити без можливості скасування?",
    "forbidden": "Недостатньо прав доступу.",
  },
  en: {
    "auth.tagline": "Collaborative study planner",
    "auth.email": "Email",
    "auth.password": "Password",
    "auth.login": "Sign in",
    "auth.logout": "Sign out",
    "auth.hint": "Demo access: vadym@calure.local / password123",
    "nav.dashboard": "Overview",
    "nav.tasks": "Tasks",
    "nav.plans": "Plans",
    "nav.calendar": "Calendar",
    "nav.documents": "Documents",
    "nav.time": "Time",
    "nav.devices": "Devices",
    "nav.admin": "Administration",
    "common.team": "Team",
    "common.refresh": "Refresh",
    "common.save": "Save",
    "common.create": "Create",
    "common.delete": "Delete",
    "common.cancel": "Cancel",
    "common.actions": "Actions",
    "common.status": "Status",
    "common.title": "Title",
    "common.priority": "Priority",
    "common.assignee": "Assignee",
    "common.estimate": "Estimate, min",
    "common.due": "Due date",
    "common.notes": "Notes",
    "common.start": "Start",
    "common.end": "End",
    "common.date": "Date",
    "common.timezone": "Time zone",
    "common.locale": "Language",
    "common.no_data": "No data yet.",
    "common.saved": "Saved",
    "common.error": "Error",
    "common.unassigned": "Unassigned",
    "common.minutes": "min",
    "common.confirm": "Confirm",
    "common.close": "Close",
    "loading": "Loading…",
    "dashboard.conflicts": "Planning conflicts",
    "dashboard.priority": "Task priorities",
    "dashboard.planfact": "Plan vs actual",
    "dashboard.no_conflicts": "No conflicts detected.",
    "dashboard.planned": "Planned, min",
    "dashboard.actual": "Actual, min",
    "dashboard.deviation": "Deviation",
    "dashboard.open_tasks": "Active tasks",
    "dashboard.conflicts_count": "Conflicts",
    "dashboard.online_devices": "Devices online",
    "dashboard.completion": "Tasks done",
    "dashboard.latest_plan": "Latest plan",
    "dashboard.no_plan": "No plan has been created yet.",
    "dashboard.suggestions": "Suggestions (never applied automatically)",
    "dashboard.team_load": "Task workload",
    "tasks.new": "New task",
    "tasks.list": "Team tasks",
    "tasks.dependencies": "Dependencies",
    "tasks.add_dependency": "Add dependency",
    "tasks.depends_on": "Depends on",
    "tasks.no_deps": "No dependencies.",
    "tasks.no_tasks": "No tasks yet.",
    "status.todo": "To do",
    "status.in_progress": "In progress",
    "status.blocked": "Blocked",
    "status.done": "Done",
    "status.cancelled": "Cancelled",
    "priority.low": "Low",
    "priority.medium": "Medium",
    "priority.high": "High",
    "priority.critical": "Critical",
    "plans.generate": "Generate plan draft",
    "plans.start_date": "Start date",
    "plans.capacity": "Daily capacity, min",
    "plans.approve": "Approve",
    "plans.reject": "Reject",
    "plans.comments": "Comments",
    "plans.add_comment": "Add comment",
    "plans.entries": "Plan entries",
    "plans.version": "Version",
    "plans.no_plans": "No plans yet.",
    "plans.draft": "Draft",
    "plans.approved": "Approved",
    "plans.rejected": "Rejected",
    "plans.superseded": "Superseded",
    "plans.unscheduled": "Unscheduled",
    "plans.late": "Late",
    "calendar.new": "New event",
    "calendar.import": "iCalendar import",
    "calendar.export": "iCalendar export",
    "calendar.all_day": "All day",
    "calendar.import_btn": "Import",
    "calendar.no_events": "No events yet.",
    "documents.new": "New document",
    "documents.filename": "File name",
    "documents.content_type": "Content type",
    "documents.size": "Size, bytes",
    "documents.storage": "Storage key",
    "documents.fields": "Extracted fields",
    "documents.add_field": "Add field",
    "documents.raw": "Value",
    "documents.quote": "Source quote",
    "documents.confidence": "Confidence",
    "documents.confirm": "Confirm",
    "documents.reject": "Reject",
    "documents.no_documents": "No documents yet.",
    "documents.select": "Select a document to inspect extracted fields.",
    "field.task_title": "Task title",
    "field.description": "Description",
    "field.due_date": "Due date",
    "field.estimate_minutes": "Estimate, min",
    "extraction.pending": "Pending",
    "extraction.confirmed": "Confirmed",
    "extraction.rejected": "Rejected",
    "time.new": "New time session",
    "time.summary": "Plan vs actual",
    "time.sessions": "Time sessions",
    "time.note": "Note",
    "time.source": "Source",
    "time.duration": "Duration",
    "time.sessions_count": "Sessions",
    "source.manual": "Manual",
    "source.android": "Android",
    "source.esp32": "ESP32",
    "devices.pairing": "ESP32 pairing",
    "devices.pairing_hint": "Generate a code and enter it in the simulator or on the device with the pair command.",
    "devices.generate_code": "Generate code",
    "devices.code_expires": "Code valid until",
    "devices.list": "Team devices",
    "devices.serial": "Serial number",
    "devices.firmware": "Firmware",
    "devices.last_seen": "Last seen",
    "devices.online": "Online",
    "devices.offline": "Offline",
    "devices.settings": "Settings",
    "devices.edit": "Configure",
    "devices.no_devices": "No devices yet.",
    "devices.brightness": "Brightness",
    "devices.work": "Work interval, min",
    "devices.break": "Break, min",
    "devices.sync": "Sync interval, s",
    "devices.offset": "UTC offset, min",
    "devices.buzzer": "Buzzer",
    "devices.active": "Active",
    "admin.stats": "System metrics",
    "admin.users": "Users",
    "admin.user": "User",
    "admin.role": "Role",
    "admin.settings": "System settings",
    "admin.backups": "Backups",
    "admin.audit": "Audit log",
    "admin.create_backup": "Create backup",
    "admin.backup_note": "Backup note",
    "admin.restore": "Restore",
    "admin.download": "Download",
    "admin.anonymize": "Anonymize",
    "admin.activate": "Activate",
    "admin.deactivate": "Deactivate",
    "admin.promote": "Grant administrator",
    "admin.demote": "Revoke administrator",
    "admin.superuser": "Superuser",
    "admin.active": "Active",
    "admin.export": "Export data (JSON)",
    "admin.import": "Import data",
    "admin.import_btn": "Import JSON",
    "admin.certificates": "TLS certificates",
    "admin.no_certs": "Certificate is not configured.",
    "admin.app_name": "Application name",
    "admin.default_locale": "Default language",
    "admin.default_timezone": "Default time zone",
    "admin.capacity_default": "Daily capacity, min",
    "admin.max_upload": "Max upload size, MB",
    "admin.retention": "Retention period, months",
    "admin.llm": "LLM extraction enabled",
    "admin.maintenance": "Maintenance mode",
    "admin.support": "Support contact",
    "admin.no_backups": "No backups yet.",
    "admin.restore_confirm": "Type RESTORE to confirm restoration:",
    "admin.imported": "Data imported",
    "confirm_delete": "Delete without undo?",
    "forbidden": "Insufficient permissions.",
  },
};

const state = {
  token: localStorage.getItem("calure_token") || "",
  lang: localStorage.getItem("calure_lang") || "uk",
  user: null,
  teams: [],
  teamId: localStorage.getItem("calure_team") || "",
  view: "dashboard",
  selectedPlanId: null,
  selectedDocumentId: null,
  lastPairingCode: null,
  tasksCache: [],
};

const $ = (selector, root = document) => root.querySelector(selector);
const $$ = (selector, root = document) => Array.from(root.querySelectorAll(selector));

function t(key, vars = {}) {
  let text = (I18N[state.lang] && I18N[state.lang][key]) || I18N.uk[key] || key;
  Object.entries(vars).forEach(([name, value]) => {
    text = text.replaceAll(`{${name}}`, String(value));
  });
  return text;
}

function esc(value) {
  return String(value ?? "")
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#039;");
}

function fmtDate(value) {
  if (!value) return "—";
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return esc(value);
  return new Intl.DateTimeFormat(state.lang === "en" ? "en-GB" : "uk-UA", {
    dateStyle: "short",
    timeStyle: "short",
  }).format(date);
}

function fmtMinutes(minutes) {
  const total = Math.round(Number(minutes) || 0);
  const hours = Math.floor(total / 60);
  const rest = total % 60;
  if (state.lang === "en") {
    return hours ? `${hours} h ${rest} min` : `${rest} min`;
  }
  return hours ? `${hours} год ${rest} хв` : `${rest} хв`;
}

function fmtBytes(bytes) {
  if (bytes == null) return "—";
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / 1024 / 1024).toFixed(2)} MB`;
}

function toast(message, isError = false) {
  const node = $("#toast");
  node.textContent = message;
  node.className = `toast${isError ? " error" : ""}`;
  clearTimeout(toast._timer);
  toast._timer = setTimeout(() => node.classList.add("hidden"), 3600);
}

async function api(path, options = {}) {
  const headers = { ...(options.headers || {}) };
  if (state.token) headers.Authorization = `Bearer ${state.token}`;
  let body = options.body;
  if (body && !(body instanceof FormData) && typeof body !== "string") {
    headers["Content-Type"] = "application/json";
    body = JSON.stringify(body);
  }
  const response = await fetch(`/api/v1${path}`, {
    ...options,
    headers,
    body,
  });
  if (response.status === 401 && state.token) {
    logout();
    throw new Error(t("auth.login"));
  }
  if (response.status === 204) return null;
  const text = await response.text();
  let data = null;
  try {
    data = text ? JSON.parse(text) : null;
  } catch {
    data = text;
  }
  if (!response.ok) {
    const detail =
      data && typeof data === "object" && data.detail
        ? typeof data.detail === "string"
          ? data.detail
          : JSON.stringify(data.detail)
        : `HTTP ${response.status}`;
    throw new Error(detail);
  }
  return data;
}

function applyStaticTranslations() {
  $$("[data-i18n]").forEach((node) => {
    node.textContent = t(node.dataset.i18n);
  });
  $("#lang-btn").textContent = state.lang === "uk" ? "EN" : "UK";
  document.documentElement.lang = state.lang;
}

function setLang(lang) {
  state.lang = lang;
  localStorage.setItem("calure_lang", lang);
  applyStaticTranslations();
  if (state.user) renderView();
}

function showAuth() {
  $("#auth-view").classList.remove("hidden");
  $("#app-view").classList.add("hidden");
}

function showApp() {
  $("#auth-view").classList.add("hidden");
  $("#app-view").classList.remove("hidden");
}

function logout() {
  state.token = "";
  state.user = null;
  state.teams = [];
  localStorage.removeItem("calure_token");
  showAuth();
}

function currentTeam() {
  return state.teams.find((team) => team.id === state.teamId) || state.teams[0] || null;
}

function requireTeam() {
  const team = currentTeam();
  if (!team) throw new Error(t("common.no_data"));
  if (state.teamId !== team.id) {
    state.teamId = team.id;
    localStorage.setItem("calure_team", team.id);
  }
  return team;
}

function fillTeamSelect() {
  const select = $("#team-select");
  select.innerHTML = state.teams
    .map(
      (team) =>
        `<option value="${esc(team.id)}" ${team.id === state.teamId ? "selected" : ""}>${esc(team.name)}</option>`
    )
    .join("");
}

async function loadSession() {
  const me = await api("/auth/me");
  state.user = me;
  const teams = await api("/teams");
  state.teams = teams;
  if (!teams.some((team) => team.id === state.teamId)) {
    state.teamId = teams[0] ? teams[0].id : "";
  }
  fillTeamSelect();
  $("#user-chip").innerHTML = `<strong>${esc(me.display_name)}</strong><span>${esc(me.email)}${me.is_superuser ? " · admin" : ""}</span>`;
  $("#nav-admin").classList.toggle("hidden", !me.is_superuser);
  showApp();
  await renderView();
}

const VIEW_TITLES = {
  dashboard: "nav.dashboard",
  tasks: "nav.tasks",
  plans: "nav.plans",
  calendar: "nav.calendar",
  documents: "nav.documents",
  time: "nav.time",
  devices: "nav.devices",
  admin: "nav.admin",
};

async function renderView() {
  applyStaticTranslations();
  $("#view-title").textContent = t(VIEW_TITLES[state.view]);
  $("#view-eyebrow").textContent = currentTeam() ? currentTeam().name : "Calure";
  $$(".nav-item").forEach((item) => {
    item.classList.toggle("active", item.dataset.view === state.view);
  });
  const content = $("#content");
  content.innerHTML = `<div class="card"><p class="muted">${t("loading")}</p></div>`;
  try {
    if (state.view === "dashboard") await renderDashboard(content);
    else if (state.view === "tasks") await renderTasks(content);
    else if (state.view === "plans") await renderPlans(content);
    else if (state.view === "calendar") await renderCalendar(content);
    else if (state.view === "documents") await renderDocuments(content);
    else if (state.view === "time") await renderTime(content);
    else if (state.view === "devices") await renderDevices(content);
    else if (state.view === "admin") await renderAdmin(content);
  } catch (error) {
    content.innerHTML = `<div class="card"><p class="form-error">${esc(error.message)}</p></div>`;
  }
}

function statusTag(status) {
  const cls =
    status === "done" || status === "approved" || status === "confirmed"
      ? "green"
      : status === "blocked" || status === "rejected" || status === "critical"
        ? "red"
        : status === "in_progress" || status === "draft" || status === "pending"
          ? "amber"
          : "gray";
  const key =
    status in { todo: 1, in_progress: 1, blocked: 1, done: 1, cancelled: 1 }
      ? `status.${status}`
      : status in { draft: 1, approved: 1, rejected: 1, superseded: 1 }
        ? `plans.${status}`
        : status in { pending: 1, confirmed: 1, rejected: 1 }
          ? `extraction.${status}`
          : status;
  return `<span class="tag ${cls}">${esc(t(key))}</span>`;
}

function memberName(userId) {
  if (!userId) return t("common.unassigned");
  const members = state.members || [];
  const member = members.find((item) => item.user_id === userId);
  return member ? member.user_id.slice(0, 8) : userId.slice(0, 8);
}

async function renderDashboard(content) {
  const team = requireTeam();
  const [conflicts, priority, planFact, tasks, plans, devices] = await Promise.all([
    api(`/teams/${team.id}/conflicts`),
    api(`/teams/${team.id}/priority`),
    api(`/teams/${team.id}/analytics/plan-fact`),
    api(`/teams/${team.id}/tasks`),
    api(`/teams/${team.id}/plans`),
    api(`/teams/${team.id}/devices`),
  ]);
  const activeTasks = tasks.filter((task) => !["done", "cancelled"].includes(task.status));
  const totals = planFact.totals;
  const onlineDevices = devices.filter((device) => device.online).length;
  const conflictHtml = conflicts.conflicts.length
    ? conflicts.conflicts
        .map(
          (item) => `
          <div class="conflict">
            <div class="btn-row">
              <span class="tag ${item.severity === "critical" || item.severity === "high" ? "red" : item.severity === "medium" ? "amber" : "gray"}"><span class="severity ${esc(item.severity)}"></span>${esc(item.severity)}</span>
              <span class="tag gray">${esc(item.type)}</span>
            </div>
            <p>${esc(item.message)}</p>
            <small>${t("dashboard.suggestions")}:</small>
            <ul class="suggestions">${item.suggestions.map((text) => `<li>${esc(text)}</li>`).join("")}</ul>
          </div>`
        )
        .join("")
    : `<p class="empty">${t("dashboard.no_conflicts")}</p>`;
  const priorityRows = priority.items
    .slice(0, 8)
    .map(
      (item) => `
      <tr>
        <td>${esc(item.title)}</td>
        <td><strong>${item.priority_score}</strong></td>
        <td><span class="tag ${item.risk_level === "critical" || item.risk_level === "high" ? "red" : item.risk_level === "medium" ? "amber" : "gray"}">${esc(item.risk_level)}</span></td>
        <td>${item.hours_until_due == null ? "—" : `${item.hours_until_due} ${state.lang === "en" ? "h" : "год"}`}</td>
      </tr>`
    )
    .join("");
  const taskRows = planFact.tasks
    .slice()
    .sort((a, b) => Math.abs(b.deviation_percent) - Math.abs(a.deviation_percent))
    .slice(0, 6)
    .map(
      (row) => `
      <tr>
        <td>${esc(row.title)}</td>
        <td>${fmtMinutes(row.planned_minutes)}</td>
        <td>${fmtMinutes(row.actual_minutes)}</td>
        <td><span class="tag ${row.deviation_percent > 10 ? "red" : row.deviation_percent < -10 ? "amber" : "green"}">${row.deviation_percent > 0 ? "+" : ""}${row.deviation_percent}%</span></td>
      </tr>`
    )
    .join("");
  const latestPlan = plans[0];
  content.innerHTML = `
    <div class="stats">
      <div class="stat"><span>${t("dashboard.open_tasks")}</span><strong>${activeTasks.length}</strong><small>${tasks.length} ${t("nav.tasks").toLowerCase()}</small></div>
      <div class="stat"><span>${t("dashboard.conflicts_count")}</span><strong>${conflicts.conflicts.length}</strong><small>${conflicts.summary.critical || 0} critical</small></div>
      <div class="stat"><span>${t("dashboard.actual")} / ${t("dashboard.planned")}</span><strong>${totals.actual_minutes} / ${totals.planned_minutes}</strong><small>${totals.deviation_percent > 0 ? "+" : ""}${totals.deviation_percent}% ${t("dashboard.deviation").toLowerCase()}</small></div>
      <div class="stat"><span>${t("dashboard.online_devices")}</span><strong>${onlineDevices} / ${devices.length}</strong><small>${t("nav.devices")}</small></div>
    </div>
    <div class="two-col">
      <div class="card">
        <div class="card-head"><h3>${t("dashboard.conflicts")}</h3><button type="button" class="btn ghost small" id="dash-refresh">${t("common.refresh")}</button></div>
        ${conflictHtml}
      </div>
      <div class="card">
        <h3>${t("dashboard.priority")}</h3>
        <div class="table-wrap"><table>
          <thead><tr><th>${t("common.title")}</th><th>Score</th><th>Risk</th><th>${t("common.due")}</th></tr></thead>
          <tbody>${priorityRows || `<tr><td colspan="4" class="empty">${t("common.no_data")}</td></tr>`}</tbody>
        </table></div>
      </div>
    </div>
    <div class="grid-2">
      <div class="card">
        <h3>${t("dashboard.planfact")} · ${t("dashboard.team_load")}</h3>
        <div class="btn-row" style="margin-bottom:12px">
          <span class="tag green">${t("dashboard.planned")}: ${totals.planned_minutes}</span>
          <span class="tag amber">${t("dashboard.actual")}: ${totals.actual_minutes}</span>
          <span class="tag gray">${t("dashboard.completion")}: ${totals.tasks_done}/${totals.tasks_total} (${totals.completion_percent}%)</span>
        </div>
        <div class="progress" style="margin-bottom:14px"><span style="width:${Math.min(100, totals.completion_percent)}%"></span></div>
        <div class="table-wrap"><table>
          <thead><tr><th>${t("common.title")}</th><th>${t("dashboard.planned")}</th><th>${t("dashboard.actual")}</th><th>${t("dashboard.deviation")}</th></tr></thead>
          <tbody>${taskRows || `<tr><td colspan="4" class="empty">${t("common.no_data")}</td></tr>`}</tbody>
        </table></div>
      </div>
      <div class="card">
        <h3>${t("dashboard.latest_plan")}</h3>
        ${
          latestPlan
            ? `<p><strong>${t("plans.version")} ${latestPlan.version}</strong> ${statusTag(latestPlan.status)}</p>
               <p class="small muted" style="margin-top:8px">${esc(latestPlan.notes || "")}</p>
               <p class="small muted" style="margin-top:8px">${fmtDate(latestPlan.created_at)}</p>
               <div class="btn-row" style="margin-top:14px"><button type="button" class="btn ghost small" id="dash-open-plans">${t("nav.plans")} →</button></div>`
            : `<p class="empty">${t("dashboard.no_plan")}</p>`
        }
      </div>
    </div>`;
  $("#dash-refresh").addEventListener("click", renderView);
  const openPlans = $("#dash-open-plans");
  if (openPlans) openPlans.addEventListener("click", () => switchView("plans"));
}

function switchView(view) {
  if (view === "admin" && !(state.user && state.user.is_superuser)) return;
  state.view = view;
  renderView();
}

function parseIsoFromLocal(value) {
  if (!value) return null;
  return new Date(value).toISOString();
}

function toLocalInputValue(date = new Date()) {
  const offset = date.getTimezoneOffset();
  return new Date(date.getTime() - offset * 60000).toISOString().slice(0, 16);
}

function openModal(title, html) {
  $("#modal-title").textContent = title;
  $("#modal-body").innerHTML = html;
  const dialog = $("#modal");
  if (!dialog.open) dialog.showModal();
}

function closeModal() {
  const dialog = $("#modal");
  if (dialog.open) dialog.close();
}

/* ------------------------------ Tasks ------------------------------ */

async function renderTasks(content) {
  const team = requireTeam();
  const [tasks, members] = await Promise.all([
    api(`/teams/${team.id}/tasks`),
    api(`/teams/${team.id}/members`),
  ]);
  state.members = members;
  state.tasksCache = tasks;
  const memberOptions = members
    .map((item) => `<option value="${esc(item.user_id)}">${esc(item.user_id.slice(0, 8))} · ${esc(item.role)}</option>`)
    .join("");
  const rows = tasks
    .map(
      (task) => `
      <tr>
        <td><strong>${esc(task.title)}</strong><div class="small muted">${esc(task.description || "")}</div></td>
        <td><select data-task-status="${task.id}">${["todo", "in_progress", "blocked", "done", "cancelled"]
          .map((status) => `<option value="${status}" ${task.status === status ? "selected" : ""}>${t(`status.${status}`)}</option>`)
          .join("")}</select></td>
        <td><span class="tag ${task.priority === "critical" || task.priority === "high" ? "red" : task.priority === "medium" ? "amber" : "gray"}">${t(`priority.${task.priority}`)}</span></td>
        <td>${task.assignee_id ? `<span class="mono">${esc(task.assignee_id.slice(0, 8))}</span>` : `<span class="muted">${t("common.unassigned")}</span>`}</td>
        <td>${fmtDate(task.due_at)}</td>
        <td>${task.estimate_minutes == null ? "—" : fmtMinutes(task.estimate_minutes)}</td>
        <td><div class="btn-row"><button type="button" class="btn ghost small" data-task-deps="${task.id}">${t("tasks.dependencies")}</button><button type="button" class="btn danger small" data-task-delete="${task.id}">×</button></div></td>
      </tr>`
    )
    .join("");
  content.innerHTML = `
    <div class="card">
      <h3>${t("tasks.new")}</h3>
      <form id="task-form" class="form-grid">
        <label class="wide"><span>${t("common.title")}</span><input id="task-title" required maxlength="200" /></label>
        <label><span>${t("common.estimate")}</span><input id="task-estimate" type="number" min="0" value="60" /></label>
        <label><span>${t("common.priority")}</span><select id="task-priority"><option value="low">${t("priority.low")}</option><option value="medium" selected>${t("priority.medium")}</option><option value="high">${t("priority.high")}</option><option value="critical">${t("priority.critical")}</option></select></label>
        <label><span>${t("common.due")}</span><input id="task-due" type="datetime-local" /></label>
        <label><span>${t("common.assignee")}</span><select id="task-assignee"><option value="">${t("common.unassigned")}</option>${memberOptions}</select></label>
        <div class="full"><button type="submit" class="btn primary">${t("common.create")}</button></div>
      </form>
    </div>
    <div class="card">
      <div class="card-head"><h3>${t("tasks.list")}</h3><button type="button" class="btn ghost small" id="tasks-refresh">${t("common.refresh")}</button></div>
      <div class="table-wrap"><table>
        <thead><tr><th>${t("common.title")}</th><th>${t("common.status")}</th><th>${t("common.priority")}</th><th>${t("common.assignee")}</th><th>${t("common.due")}</th><th>${t("common.estimate")}</th><th>${t("common.actions")}</th></tr></thead>
        <tbody>${rows || `<tr><td colspan="7" class="empty">${t("tasks.no_tasks")}</td></tr>`}</tbody>
      </table></div>
    </div>`;
  $("#tasks-refresh").addEventListener("click", renderView);
  $("#task-form").addEventListener("submit", async (event) => {
    event.preventDefault();
    try {
      await api(`/teams/${team.id}/tasks`, {
        method: "POST",
        body: {
          title: $("#task-title").value.trim(),
          estimate_minutes: $("#task-estimate").value ? Number($("#task-estimate").value) : null,
          priority: $("#task-priority").value,
          due_at: parseIsoFromLocal($("#task-due").value),
          assignee_id: $("#task-assignee").value || null,
        },
      });
      toast(t("common.saved"));
      renderView();
    } catch (error) {
      toast(error.message, true);
    }
  });
  $$("[data-task-status]", content).forEach((select) => {
    select.addEventListener("change", async () => {
      try {
        await api(`/tasks/${select.dataset.taskStatus}`, {
          method: "PATCH",
          body: { status: select.value },
        });
        toast(t("common.saved"));
        renderView();
      } catch (error) {
        toast(error.message, true);
      }
    });
  });
  $$("[data-task-delete]", content).forEach((button) => {
    button.addEventListener("click", async () => {
      if (!window.confirm(t("confirm_delete"))) return;
      try {
        await api(`/tasks/${button.dataset.taskDelete}`, { method: "DELETE" });
        renderView();
      } catch (error) {
        toast(error.message, true);
      }
    });
  });
  $$("[data-task-deps]", content).forEach((button) => {
    button.addEventListener("click", () => openDependenciesModal(button.dataset.taskDeps));
  });
}

async function openDependenciesModal(taskId) {
  const task = state.tasksCache.find((item) => item.id === taskId);
  const deps = await api(`/tasks/${taskId}/dependencies`);
  const depIds = new Set(deps.map((item) => item.depends_on_task_id));
  const candidates = state.tasksCache.filter(
    (item) => item.id !== taskId && !depIds.has(item.id)
  );
  const listHtml = deps.length
    ? deps
        .map((dep) => {
          const pred = state.tasksCache.find((item) => item.id === dep.depends_on_task_id);
          return `<li><div class="btn-row" style="justify-content:space-between"><span>${esc(pred ? pred.title : dep.depends_on_task_id)}</span><button type="button" class="btn danger small" data-dep-remove="${dep.depends_on_task_id}">×</button></div></li>`;
        })
        .join("")
    : `<p class="empty">${t("tasks.no_deps")}</p>`;
  openModal(
    `${t("tasks.dependencies")}: ${task ? task.title : ""}`,
    `<div class="stack">
      <ul class="list-plain">${listHtml}</ul>
      <form id="dep-form" class="stack">
        <label><span>${t("tasks.depends_on")}</span>
          <select id="dep-select">${candidates.map((item) => `<option value="${esc(item.id)}">${esc(item.title)}</option>`).join("")}</select>
        </label>
        <button type="submit" class="btn primary" ${candidates.length ? "" : "disabled"}>${t("tasks.add_dependency")}</button>
      </form>
    </div>`
  );
  $$("[data-dep-remove]", $("#modal-body")).forEach((button) => {
    button.addEventListener("click", async () => {
      try {
        await api(`/tasks/${taskId}/dependencies/${button.dataset.depRemove}`, {
          method: "DELETE",
        });
        await openDependenciesModal(taskId);
        renderView();
      } catch (error) {
        toast(error.message, true);
      }
    });
  });
  const form = $("#dep-form");
  if (form) {
    form.addEventListener("submit", async (event) => {
      event.preventDefault();
      try {
        await api(`/tasks/${taskId}/dependencies`, {
          method: "POST",
          body: { depends_on_task_id: $("#dep-select").value },
        });
        closeModal();
        toast(t("common.saved"));
        renderView();
      } catch (error) {
        toast(error.message, true);
      }
    });
  }
}

/* ------------------------------ Plans ------------------------------ */

async function renderPlans(content) {
  const team = requireTeam();
  const plans = await api(`/teams/${team.id}/plans`);
  if (!plans.some((plan) => plan.id === state.selectedPlanId)) {
    state.selectedPlanId = plans[0] ? plans[0].id : null;
  }
  const selected = plans.find((plan) => plan.id === state.selectedPlanId) || null;
  let comments = [];
  if (selected) {
    comments = await api(`/plans/${selected.id}/comments`);
  }
  const listHtml = plans.length
    ? plans
        .map(
          (plan) => `
          <li class="clickable ${plan.id === state.selectedPlanId ? "selected" : ""}" data-plan-select="${plan.id}">
            <div class="btn-row" style="justify-content:space-between">
              <strong>${t("plans.version")} ${plan.version}</strong>
              ${statusTag(plan.status)}
            </div>
            <div class="small muted" style="margin-top:6px">${esc(plan.notes || "")}</div>
            <div class="small muted" style="margin-top:4px">${fmtDate(plan.created_at)}</div>
          </li>`
        )
        .join("")
    : `<p class="empty">${t("plans.no_plans")}</p>`;

  let detailHtml = `<p class="empty">${t("plans.no_plans")}</p>`;
  if (selected) {
    const schedule = selected.snapshot && selected.snapshot.schedule;
    const entries = schedule ? schedule.entries : [];
    const entriesRows = entries
      .map(
        (entry) => `
        <tr>
          <td>${esc(entry.title)}</td>
          <td>${fmtDate(entry.start_at)}</td>
          <td>${fmtDate(entry.end_at)}</td>
          <td>${fmtMinutes(entry.planned_minutes)}</td>
          <td>${entry.late ? `<span class="tag red">${t("plans.late")}</span>` : `<span class="tag green">ok</span>`}</td>
        </tr>`
      )
      .join("");
    const unscheduled = schedule && schedule.unscheduled && schedule.unscheduled.length
      ? `<p class="small muted" style="margin-top:8px">${t("plans.unscheduled")}: ${schedule.unscheduled.length}</p>`
      : "";
    const commentHtml = comments.length
      ? comments
          .map(
            (comment) =>
              `<li><div class="small muted">${fmtDate(comment.created_at)}</div><div>${esc(comment.body)}</div></li>`
          )
          .join("")
      : `<p class="empty">${t("common.no_data")}</p>`;
    detailHtml = `
      <div class="card">
        <div class="card-head">
          <h3>${t("plans.version")} ${selected.version} ${statusTag(selected.status)}</h3>
          <div class="btn-row">
            ${selected.status !== "approved" ? `<button type="button" class="btn primary small" id="plan-approve">${t("plans.approve")}</button>` : ""}
            ${selected.status !== "approved" ? `<button type="button" class="btn danger small" id="plan-reject">${t("plans.reject")}</button>` : ""}
          </div>
        </div>
        <p class="small muted">${esc(selected.notes || "")}</p>
        <h4 style="margin:16px 0 8px">${t("plans.entries")}</h4>
        <div class="table-wrap"><table>
          <thead><tr><th>${t("common.title")}</th><th>${t("common.start")}</th><th>${t("common.end")}</th><th>${t("common.estimate")}</th><th>${t("common.status")}</th></tr></thead>
          <tbody>${entriesRows || `<tr><td colspan="5" class="empty">${t("common.no_data")}</td></tr>`}</tbody>
        </table></div>
        ${unscheduled}
        <h4 style="margin:18px 0 8px">${t("plans.comments")}</h4>
        <ul class="list-plain">${commentHtml}</ul>
        <form id="plan-comment-form" class="stack" style="margin-top:12px">
          <textarea id="plan-comment-body" required maxlength="2000" placeholder="${t("plans.add_comment")}"></textarea>
          <div><button type="submit" class="btn ghost small">${t("plans.add_comment")}</button></div>
        </form>
      </div>`;
  }

  content.innerHTML = `
    <div class="card">
      <h3>${t("plans.generate")}</h3>
      <form id="plan-generate-form" class="form-grid">
        <label><span>${t("plans.start_date")}</span><input id="plan-start-date" type="date" required value="${new Date(Date.now() + 86400000).toISOString().slice(0, 10)}" /></label>
        <label><span>${t("plans.capacity")}</span><input id="plan-capacity" type="number" min="30" max="1440" value="240" /></label>
        <div><button type="submit" class="btn primary">${t("plans.generate")}</button></div>
      </form>
    </div>
    <div class="two-col">
      <div class="card">
        <div class="card-head"><h3>${t("nav.plans")}</h3><button type="button" class="btn ghost small" id="plans-refresh">${t("common.refresh")}</button></div>
        <ul class="list-plain">${listHtml}</ul>
      </div>
      <div>${detailHtml}</div>
    </div>`;
  $("#plans-refresh").addEventListener("click", renderView);
  $("#plan-generate-form").addEventListener("submit", async (event) => {
    event.preventDefault();
    try {
      const plan = await api(`/teams/${team.id}/plans/generate`, {
        method: "POST",
        body: {
          start_date: $("#plan-start-date").value,
          daily_capacity_minutes: Number($("#plan-capacity").value),
          workday_start_hour: 9,
        },
      });
      state.selectedPlanId = plan.id;
      toast(t("common.saved"));
      renderView();
    } catch (error) {
      toast(error.message, true);
    }
  });
  $$("[data-plan-select]", content).forEach((item) => {
    item.addEventListener("click", () => {
      state.selectedPlanId = item.dataset.planSelect;
      renderView();
    });
  });
  const approve = $("#plan-approve");
  if (approve) {
    approve.addEventListener("click", async () => {
      try {
        await api(`/plans/${selected.id}/approve`, { method: "POST" });
        toast(t("common.saved"));
        renderView();
      } catch (error) {
        toast(error.message, true);
      }
    });
  }
  const reject = $("#plan-reject");
  if (reject) {
    reject.addEventListener("click", async () => {
      try {
        await api(`/plans/${selected.id}/reject`, {
          method: "POST",
          body: { notes: "Відхилено під час перегляду." },
        });
        toast(t("common.saved"));
        renderView();
      } catch (error) {
        toast(error.message, true);
      }
    });
  }
  const commentForm = $("#plan-comment-form");
  if (commentForm) {
    commentForm.addEventListener("submit", async (event) => {
      event.preventDefault();
      try {
        await api(`/plans/${selected.id}/comments`, {
          method: "POST",
          body: { body: $("#plan-comment-body").value.trim() },
        });
        renderView();
      } catch (error) {
        toast(error.message, true);
      }
    });
  }
}

/* ------------------------------ Calendar ------------------------------ */

async function renderCalendar(content) {
  const team = requireTeam();
  const events = await api(`/teams/${team.id}/events`);
  const rows = events
    .map(
      (event) => `
      <tr>
        <td><strong>${esc(event.title)}</strong><div class="small muted">${esc(event.description || "")}</div></td>
        <td>${fmtDate(event.starts_at)}</td>
        <td>${fmtDate(event.ends_at)}</td>
        <td>${event.all_day ? "yes" : "no"}</td>
        <td><span class="tag gray">${esc(event.source)}</span></td>
      </tr>`
    )
    .join("");
  content.innerHTML = `
    <div class="grid-2">
      <div class="card">
        <h3>${t("calendar.new")}</h3>
        <form id="event-form" class="form-grid">
          <label class="full"><span>${t("common.title")}</span><input id="event-title" required maxlength="200" /></label>
          <label><span>${t("common.start")}</span><input id="event-start" type="datetime-local" required /></label>
          <label><span>${t("common.end")}</span><input id="event-end" type="datetime-local" required /></label>
          <label class="checkbox-row"><input id="event-all-day" type="checkbox" /><span>${t("calendar.all_day")}</span></label>
          <div class="full"><button type="submit" class="btn primary">${t("common.create")}</button></div>
        </form>
      </div>
      <div class="card">
        <h3>${t("calendar.import")}</h3>
        <form id="ical-form" class="stack">
          <textarea id="ical-text" placeholder="BEGIN:VCALENDAR..."></textarea>
          <div class="btn-row"><button type="submit" class="btn ghost">${t("calendar.import_btn")}</button><button type="button" class="btn ghost" id="ical-export">${t("calendar.export")}</button></div>
        </form>
      </div>
    </div>
    <div class="card">
      <div class="card-head"><h3>${t("nav.calendar")}</h3><button type="button" class="btn ghost small" id="calendar-refresh">${t("common.refresh")}</button></div>
      <div class="table-wrap"><table>
        <thead><tr><th>${t("common.title")}</th><th>${t("common.start")}</th><th>${t("common.end")}</th><th>${t("calendar.all_day")}</th><th>${t("time.source")}</th></tr></thead>
        <tbody>${rows || `<tr><td colspan="5" class="empty">${t("calendar.no_events")}</td></tr>`}</tbody>
      </table></div>
    </div>`;
  $("#calendar-refresh").addEventListener("click", renderView);
  $("#event-form").addEventListener("submit", async (event) => {
    event.preventDefault();
    try {
      await api(`/teams/${team.id}/events`, {
        method: "POST",
        body: {
          title: $("#event-title").value.trim(),
          starts_at: parseIsoFromLocal($("#event-start").value),
          ends_at: parseIsoFromLocal($("#event-end").value),
          all_day: $("#event-all-day").checked,
        },
      });
      toast(t("common.saved"));
      renderView();
    } catch (error) {
      toast(error.message, true);
    }
  });
  $("#ical-form").addEventListener("submit", async (event) => {
    event.preventDefault();
    try {
      const result = await api(`/teams/${team.id}/calendar/import`, {
        method: "POST",
        body: { ical_text: $("#ical-text").value },
      });
      toast(`imported: ${result.imported}, skipped: ${result.skipped}`);
      renderView();
    } catch (error) {
      toast(error.message, true);
    }
  });
  $("#ical-export").addEventListener("click", async () => {
    try {
      const response = await fetch(`/api/v1/teams/${team.id}/calendar.ics`, {
        headers: { Authorization: `Bearer ${state.token}` },
      });
      const blob = await response.blob();
      const link = document.createElement("a");
      link.href = URL.createObjectURL(blob);
      link.download = "calure.ics";
      link.click();
      URL.revokeObjectURL(link.href);
    } catch (error) {
      toast(error.message, true);
    }
  });
}

/* ------------------------------ Documents ------------------------------ */

async function renderDocuments(content) {
  const team = requireTeam();
  const documents = await api(`/teams/${team.id}/documents`);
  if (!documents.some((doc) => doc.id === state.selectedDocumentId)) {
    state.selectedDocumentId = documents[0] ? documents[0].id : null;
  }
  const selected = documents.find((doc) => doc.id === state.selectedDocumentId) || null;
  let fields = [];
  if (selected) fields = await api(`/documents/${selected.id}/extracted-fields`);
  const docList = documents
    .map(
      (doc) => `
      <li class="clickable ${doc.id === state.selectedDocumentId ? "selected" : ""}" data-doc-select="${doc.id}">
        <strong>${esc(doc.filename)}</strong>
        <div class="small muted">${esc(doc.content_type)} · ${fmtBytes(doc.size_bytes)} · ${statusTag(doc.status)}</div>
      </li>`
    )
    .join("");
  const fieldRows = fields
    .map(
      (field) => `
      <tr>
        <td><span class="tag gray">${t(`field.${field.field_type}`)}</span></td>
        <td>${esc(field.raw_value)}</td>
        <td class="small">${esc(field.source_quote)}</td>
        <td>${field.confidence == null ? "—" : Number(field.confidence).toFixed(2)}</td>
        <td>${statusTag(field.status === "rejected" ? "rejected" : field.status === "confirmed" ? "confirmed" : "pending")}</td>
        <td>${
          field.status === "pending"
            ? `<div class="btn-row"><button type="button" class="btn primary small" data-field-confirm="${field.id}">${t("documents.confirm")}</button><button type="button" class="btn danger small" data-field-reject="${field.id}">${t("documents.reject")}</button></div>`
            : "—"
        }</td>
      </tr>`
    )
    .join("");
  content.innerHTML = `
    <div class="card">
      <h3>${t("documents.new")}</h3>
      <form id="document-form" class="form-grid">
        <label><span>${t("documents.filename")}</span><input id="doc-filename" required value="schedule.pdf" /></label>
        <label><span>${t("documents.content_type")}</span><input id="doc-type" required value="application/pdf" /></label>
        <label><span>${t("documents.size")}</span><input id="doc-size" type="number" min="0" value="48213" /></label>
        <label><span>${t("documents.storage")}</span><input id="doc-storage" required value="teams/demo/schedule.pdf" /></label>
        <div class="full"><button type="submit" class="btn primary">${t("common.create")}</button></div>
      </form>
    </div>
    <div class="two-col">
      <div class="card">
        <div class="card-head"><h3>${t("nav.documents")}</h3><button type="button" class="btn ghost small" id="docs-refresh">${t("common.refresh")}</button></div>
        <ul class="list-plain">${docList || `<p class="empty">${t("documents.no_documents")}</p>`}</ul>
      </div>
      <div class="card">
        <h3>${t("documents.fields")}</h3>
        ${
          selected
            ? `<div class="table-wrap"><table>
                <thead><tr><th>Type</th><th>${t("documents.raw")}</th><th>${t("documents.quote")}</th><th>${t("documents.confidence")}</th><th>${t("common.status")}</th><th>${t("common.actions")}</th></tr></thead>
                <tbody>${fieldRows || `<tr><td colspan="6" class="empty">${t("common.no_data")}</td></tr>`}</tbody>
              </table></div>
              <form id="field-form" class="form-grid" style="margin-top:16px">
                <label><span>Field</span><select id="field-type"><option value="task_title">${t("field.task_title")}</option><option value="description">${t("field.description")}</option><option value="due_date">${t("field.due_date")}</option><option value="estimate_minutes">${t("field.estimate_minutes")}</option></select></label>
                <label><span>${t("documents.raw")}</span><input id="field-raw" required placeholder="20.12.2026" /></label>
                <label class="wide"><span>${t("documents.quote")}</span><input id="field-quote" required placeholder="Дедлайн: 20.12.2026" /></label>
                <label><span>${t("documents.confidence")}</span><input id="field-confidence" type="number" min="0" max="1" step="0.01" value="0.85" /></label>
                <div class="full"><button type="submit" class="btn ghost">${t("documents.add_field")}</button></div>
              </form>`
            : `<p class="empty">${t("documents.select")}</p>`
        }
      </div>
    </div>`;
  $("#docs-refresh").addEventListener("click", renderView);
  $("#document-form").addEventListener("submit", async (event) => {
    event.preventDefault();
    try {
      const doc = await api(`/teams/${team.id}/documents`, {
        method: "POST",
        body: {
          filename: $("#doc-filename").value.trim(),
          content_type: $("#doc-type").value.trim(),
          size_bytes: Number($("#doc-size").value),
          sha256: "0".repeat(64),
          storage_key: $("#doc-storage").value.trim(),
        },
      });
      state.selectedDocumentId = doc.id;
      renderView();
    } catch (error) {
      toast(error.message, true);
    }
  });
  $$("[data-doc-select]", content).forEach((item) => {
    item.addEventListener("click", () => {
      state.selectedDocumentId = item.dataset.docSelect;
      renderView();
    });
  });
  const fieldForm = $("#field-form");
  if (fieldForm) {
    fieldForm.addEventListener("submit", async (event) => {
      event.preventDefault();
      try {
        await api(`/documents/${selected.id}/extracted-fields`, {
          method: "POST",
          body: {
            field_type: $("#field-type").value,
            raw_value: $("#field-raw").value.trim(),
            source_quote: $("#field-quote").value.trim(),
            confidence: Number($("#field-confidence").value),
          },
        });
        renderView();
      } catch (error) {
        toast(error.message, true);
      }
    });
  }
  $$("[data-field-confirm], [data-field-reject]", content).forEach((button) => {
    button.addEventListener("click", async () => {
      const id = button.dataset.fieldConfirm || button.dataset.fieldReject;
      const status = button.dataset.fieldConfirm ? "confirmed" : "rejected";
      try {
        await api(`/extracted-fields/${id}/decision`, {
          method: "POST",
          body: { status },
        });
        toast(t("common.saved"));
        renderView();
      } catch (error) {
        toast(error.message, true);
      }
    });
  });
}

/* ------------------------------ Time ------------------------------ */

async function renderTime(content) {
  const team = requireTeam();
  const [summary, sessions, tasks, members] = await Promise.all([
    api(`/teams/${team.id}/analytics/plan-fact`),
    api(`/teams/${team.id}/time-sessions`),
    api(`/teams/${team.id}/tasks`),
    api(`/teams/${team.id}/members`),
  ]);
  state.members = members;
  const taskById = Object.fromEntries(tasks.map((task) => [task.id, task]));
  const summaryRows = summary.tasks
    .map(
      (row) => `
      <tr>
        <td>${esc(row.title)}</td>
        <td>${fmtMinutes(row.planned_minutes)}</td>
        <td>${fmtMinutes(row.actual_minutes)}</td>
        <td><span class="tag ${row.deviation_percent > 10 ? "red" : row.deviation_percent < -10 ? "amber" : "green"}">${row.deviation_percent > 0 ? "+" : ""}${row.deviation_percent}%</span></td>
        <td>${row.sessions_count}</td>
      </tr>`
    )
    .join("");
  const sessionRows = sessions
    .map((session) => {
      const task = taskById[session.task_id];
      return `
      <tr>
        <td>${esc(task ? task.title : "—")}</td>
        <td><span class="tag ${session.source === "esp32" ? "green" : session.source === "android" ? "blue" : "gray"}">${t(`source.${session.source}`)}</span></td>
        <td>${fmtDate(session.started_at)}</td>
        <td>${fmtDate(session.ended_at)}</td>
        <td>${fmtMinutes(session.duration_seconds / 60)}</td>
        <td class="small">${esc(session.note || "")}</td>
      </tr>`;
    })
    .join("");
  content.innerHTML = `
    <div class="stats">
      <div class="stat"><span>${t("dashboard.planned")}</span><strong>${summary.totals.planned_minutes}</strong><small>${t("time.summary")}</small></div>
      <div class="stat"><span>${t("dashboard.actual")}</span><strong>${summary.totals.actual_minutes}</strong><small>${summary.totals.deviation_percent > 0 ? "+" : ""}${summary.totals.deviation_percent}%</small></div>
      <div class="stat"><span>${t("dashboard.completion")}</span><strong>${summary.totals.completion_percent}%</strong><small>${summary.totals.tasks_done}/${summary.totals.tasks_total}</small></div>
      <div class="stat"><span>${t("time.sessions_count")}</span><strong>${summary.totals.sessions_total}</strong><small>manual / android / esp32</small></div>
    </div>
    <div class="card">
      <h3>${t("time.new")}</h3>
      <form id="time-form" class="form-grid">
        <label class="wide"><span>${t("nav.tasks")}</span><select id="time-task"><option value="">—</option>${tasks.map((task) => `<option value="${esc(task.id)}">${esc(task.title)}</option>`).join("")}</select></label>
        <label><span>${t("common.start")}</span><input id="time-start" type="datetime-local" required value="${toLocalInputValue(new Date(Date.now() - 3600000))}" /></label>
        <label><span>${t("common.end")}</span><input id="time-end" type="datetime-local" required value="${toLocalInputValue(new Date())}" /></label>
        <label class="wide"><span>${t("time.note")}</span><input id="time-note" placeholder="Робота над задачею" /></label>
        <div><button type="submit" class="btn primary">${t("common.create")}</button></div>
      </form>
    </div>
    <div class="grid-2">
      <div class="card">
        <h3>${t("time.summary")}</h3>
        <div class="table-wrap"><table>
          <thead><tr><th>${t("common.title")}</th><th>${t("dashboard.planned")}</th><th>${t("dashboard.actual")}</th><th>${t("dashboard.deviation")}</th><th>${t("time.sessions_count")}</th></tr></thead>
          <tbody>${summaryRows || `<tr><td colspan="5" class="empty">${t("common.no_data")}</td></tr>`}</tbody>
        </table></div>
      </div>
      <div class="card">
        <div class="card-head"><h3>${t("time.sessions")}</h3><button type="button" class="btn ghost small" id="time-refresh">${t("common.refresh")}</button></div>
        <div class="table-wrap"><table>
          <thead><tr><th>${t("nav.tasks")}</th><th>${t("time.source")}</th><th>${t("common.start")}</th><th>${t("common.end")}</th><th>${t("time.duration")}</th><th>${t("time.note")}</th></tr></thead>
          <tbody>${sessionRows || `<tr><td colspan="6" class="empty">${t("common.no_data")}</td></tr>`}</tbody>
        </table></div>
      </div>
    </div>`;
  $("#time-refresh").addEventListener("click", renderView);
  $("#time-form").addEventListener("submit", async (event) => {
    event.preventDefault();
    try {
      await api(`/teams/${team.id}/time-sessions`, {
        method: "POST",
        body: {
          task_id: $("#time-task").value || null,
          started_at: parseIsoFromLocal($("#time-start").value),
          ended_at: parseIsoFromLocal($("#time-end").value),
          source: "manual",
          note: $("#time-note").value.trim() || null,
        },
      });
      toast(t("common.saved"));
      renderView();
    } catch (error) {
      toast(error.message, true);
    }
  });
}

/* ------------------------------ Devices ------------------------------ */

async function renderDevices(content) {
  const team = requireTeam();
  const devices = await api(`/teams/${team.id}/devices`);
  const pairing = state.lastPairingCode;
  const rows = devices
    .map((device) => {
      const settings = device.settings || {};
      return `
      <tr>
        <td><strong>${esc(device.name)}</strong><div class="small muted mono">${esc(device.id)}</div></td>
        <td class="mono">${esc(device.serial_number)}</td>
        <td>${esc(device.firmware_version || "—")}</td>
        <td>${device.online ? `<span class="tag green">${t("devices.online")}</span>` : `<span class="tag gray">${t("devices.offline")}</span>`}</td>
        <td>${fmtDate(device.last_seen_at)}</td>
        <td class="small">${settings.work_minutes ?? "—"}/${settings.break_minutes ?? "—"} ${t("common.minutes")}, ${t("devices.brightness").toLowerCase()} ${settings.brightness ?? "—"}%, ${esc(settings.locale || "")}, UTC${(settings.utc_offset_minutes ?? 0) >= 0 ? "+" : ""}${Math.round((settings.utc_offset_minutes ?? 0) / 60)}</td>
        <td><div class="btn-row"><button type="button" class="btn ghost small" data-device-edit="${device.id}">${t("devices.edit")}</button><button type="button" class="btn danger small" data-device-delete="${device.id}">×</button></div></td>
      </tr>`;
    })
    .join("");
  content.innerHTML = `
    <div class="grid-2">
      <div class="card">
        <div class="card-head"><h3>${t("devices.pairing")}</h3><button type="button" class="btn primary small" id="pairing-btn">${t("devices.generate_code")}</button></div>
        <p class="small muted">${t("devices.pairing_hint")}</p>
        <div id="pairing-result" style="margin-top:12px">
          ${
            pairing
              ? `<div class="code-box">${esc(pairing.code)}</div><p class="small muted" style="margin-top:8px">${t("devices.code_expires")}: ${fmtDate(pairing.expires_at)}</p>`
              : ""
          }
        </div>
      </div>
      <div class="card">
        <h3>${t("devices.list")}</h3>
        <div class="table-wrap"><table>
          <thead><tr><th>${t("common.title")}</th><th>${t("devices.serial")}</th><th>${t("devices.firmware")}</th><th>${t("common.status")}</th><th>${t("devices.last_seen")}</th><th>${t("devices.settings")}</th><th></th></tr></thead>
          <tbody>${rows || `<tr><td colspan="7" class="empty">${t("devices.no_devices")}</td></tr>`}</tbody>
        </table></div>
        <div class="btn-row" style="margin-top:12px"><button type="button" class="btn ghost small" id="devices-refresh">${t("common.refresh")}</button></div>
      </div>
    </div>`;
  $("#devices-refresh").addEventListener("click", renderView);
  $("#pairing-btn").addEventListener("click", async () => {
    try {
      const result = await api(`/teams/${team.id}/devices/pairing-codes`, {
        method: "POST",
        body: { ttl_minutes: 10 },
      });
      state.lastPairingCode = result;
      renderView();
    } catch (error) {
      toast(error.message, true);
    }
  });
  $$("[data-device-edit]", content).forEach((button) => {
    button.addEventListener("click", () => {
      const device = devices.find((item) => item.id === button.dataset.deviceEdit);
      openDeviceModal(device);
    });
  });
  $$("[data-device-delete]", content).forEach((button) => {
    button.addEventListener("click", async () => {
      if (!window.confirm(t("confirm_delete"))) return;
      try {
        await api(`/devices/${button.dataset.deviceDelete}`, { method: "DELETE" });
        renderView();
      } catch (error) {
        toast(error.message, true);
      }
    });
  });
}

function openDeviceModal(device) {
  const s = device.settings || {};
  openModal(
    `${t("devices.settings")}: ${device.name}`,
    `<form id="device-form" class="stack">
      <div class="settings-grid">
        <label><span>${t("common.title")}</span><input id="dev-name" value="${esc(device.name)}" required /></label>
        <label><span>${t("devices.brightness")}</span><input id="dev-brightness" type="number" min="1" max="100" value="${s.brightness ?? 60}" /></label>
        <label><span>${t("devices.work")}</span><input id="dev-work" type="number" min="5" max="120" value="${s.work_minutes ?? 25}" /></label>
        <label><span>${t("devices.break")}</span><input id="dev-break" type="number" min="1" max="60" value="${s.break_minutes ?? 5}" /></label>
        <label><span>${t("common.locale")}</span><select id="dev-locale"><option value="uk" ${s.locale === "uk" ? "selected" : ""}>uk</option><option value="en" ${s.locale === "en" ? "selected" : ""}>en</option></select></label>
        <label><span>${t("common.timezone")}</span><input id="dev-timezone" value="${esc(s.timezone || "Europe/Kyiv")}" /></label>
        <label><span>${t("devices.offset")}</span><input id="dev-offset" type="number" min="-720" max="840" value="${s.utc_offset_minutes ?? 120}" /></label>
        <label><span>${t("devices.sync")}</span><input id="dev-sync" type="number" min="10" max="3600" value="${s.sync_interval_seconds ?? 30}" /></label>
      </div>
      <label class="checkbox-row"><input id="dev-buzzer" type="checkbox" ${s.buzzer !== false ? "checked" : ""} /><span>${t("devices.buzzer")}</span></label>
      <div class="btn-row"><button type="submit" class="btn primary">${t("common.save")}</button><button type="button" class="btn ghost" id="dev-cancel">${t("common.cancel")}</button></div>
    </form>`
  );
  $("#dev-cancel").addEventListener("click", closeModal);
  $("#device-form").addEventListener("submit", async (event) => {
    event.preventDefault();
    try {
      await api(`/devices/${device.id}`, {
        method: "PATCH",
        body: {
          name: $("#dev-name").value.trim(),
          settings: {
            brightness: Number($("#dev-brightness").value),
            work_minutes: Number($("#dev-work").value),
            break_minutes: Number($("#dev-break").value),
            locale: $("#dev-locale").value,
            timezone: $("#dev-timezone").value.trim(),
            utc_offset_minutes: Number($("#dev-offset").value),
            sync_interval_seconds: Number($("#dev-sync").value),
            buzzer: $("#dev-buzzer").checked,
            display_timeout_seconds: 60,
          },
        },
      });
      closeModal();
      toast(t("common.saved"));
      renderView();
    } catch (error) {
      toast(error.message, true);
    }
  });
}

/* ------------------------------ Admin ------------------------------ */

async function renderAdmin(content) {
  if (!state.user || !state.user.is_superuser) {
    content.innerHTML = `<div class="card"><p class="form-error">${t("forbidden")}</p></div>`;
    return;
  }
  const [stats, users, settings, backups, audit, certificates] = await Promise.all([
    api("/admin/stats"),
    api("/admin/users"),
    api("/admin/settings"),
    api("/admin/backups"),
    api("/admin/audit?limit=12"),
    api("/admin/certificates"),
  ]);
  const userRows = users
    .map(
      (user) => `
      <tr>
        <td><strong>${esc(user.display_name)}</strong><div class="small muted">${esc(user.email)}</div></td>
        <td>${user.is_superuser ? `<span class="tag amber">${t("admin.superuser")}</span>` : `<span class="tag gray">${esc(user.role || "user")}</span>`}</td>
        <td>${user.is_active ? `<span class="tag green">${t("admin.active")}</span>` : `<span class="tag red">off</span>`}</td>
        <td>${fmtDate(user.last_login_at)}</td>
        <td>
          <div class="btn-row">
            <button type="button" class="btn ghost small" data-user-active="${user.id}" data-value="${!user.is_active}">${user.is_active ? t("admin.deactivate") : t("admin.activate")}</button>
            <button type="button" class="btn ghost small" data-user-super="${user.id}" data-value="${!user.is_superuser}">${user.is_superuser ? t("admin.demote") : t("admin.promote")}</button>
            <button type="button" class="btn danger small" data-user-anon="${user.id}">${t("admin.anonymize")}</button>
          </div>
        </td>
      </tr>`
    )
    .join("");
  const backupRows = backups
    .map(
      (backup) => `
      <tr>
        <td class="mono">${esc(backup.filename)}</td>
        <td>${fmtBytes(backup.size_bytes)}</td>
        <td>${fmtDate(backup.created_at)}</td>
        <td class="small">${esc(backup.note || "")}</td>
        <td><div class="btn-row">
          <button type="button" class="btn ghost small" data-backup-download="${backup.id}" data-filename="${esc(backup.filename)}">${t("admin.download")}</button>
          <button type="button" class="btn ghost small" data-backup-restore="${backup.id}">${t("admin.restore")}</button>
          <button type="button" class="btn danger small" data-backup-delete="${backup.id}">×</button>
        </div></td>
      </tr>`
    )
    .join("");
  const auditRows = audit
    .map(
      (row) => `
      <tr>
        <td>${fmtDate(row.created_at)}</td>
        <td class="mono">${esc(row.entity_type)}</td>
        <td>${esc(row.action)}</td>
        <td class="small mono">${row.team_id ? esc(row.team_id.slice(0, 8)) : "system"}</td>
      </tr>`
    )
    .join("");
  const certs = certificates.items && certificates.items.length
    ? certificates.items
        .map(
          (item) => `<li><strong>${esc(item.subject)}</strong><div class="small muted">${t("common.due")}: ${fmtDate(item.not_after)} · ${item.days_left} d · ${esc(item.status)}</div></li>`
        )
        .join("")
    : `<p class="empty">${t("admin.no_certs")}</p>`;
  content.innerHTML = `
    <div class="stats">
      <div class="stat"><span>${t("admin.users")}</span><strong>${stats.users_active} / ${stats.users_total}</strong><small>active / total</small></div>
      <div class="stat"><span>${t("common.team")}</span><strong>${stats.teams_total}</strong><small>${stats.tasks_total} tasks</small></div>
      <div class="stat"><span>${t("nav.devices")}</span><strong>${stats.devices_online} / ${stats.devices_total}</strong><small>online / total</small></div>
      <div class="stat"><span>DB</span><strong>${fmtBytes(stats.database_size_bytes)}</strong><small>${stats.time_sessions_total} sessions</small></div>
    </div>
    <div class="grid-2">
      <div class="card">
        <h3>${t("admin.settings")}</h3>
        <form id="settings-form" class="settings-grid">
          <label><span>${t("admin.app_name")}</span><input id="set-app" value="${esc(settings.app_name)}" /></label>
          <label><span>${t("admin.default_locale")}</span><select id="set-locale"><option value="uk" ${settings.default_locale === "uk" ? "selected" : ""}>uk</option><option value="en" ${settings.default_locale === "en" ? "selected" : ""}>en</option></select></label>
          <label><span>${t("admin.default_timezone")}</span><input id="set-tz" value="${esc(settings.default_timezone)}" /></label>
          <label><span>${t("admin.capacity_default")}</span><input id="set-cap" type="number" min="30" max="1440" value="${settings.daily_capacity_minutes}" /></label>
          <label><span>${t("admin.max_upload")}</span><input id="set-upload" type="number" min="1" max="100" value="${settings.max_upload_mb}" /></label>
          <label><span>${t("admin.retention")}</span><input id="set-retention" type="number" min="1" max="120" value="${settings.retention_months}" /></label>
          <label><span>${t("admin.support")}</span><input id="set-support" value="${esc(settings.support_email)}" /></label>
          <label class="checkbox-row"><input id="set-llm" type="checkbox" ${settings.llm_enabled ? "checked" : ""} /><span>${t("admin.llm")}</span></label>
          <label class="checkbox-row"><input id="set-maint" type="checkbox" ${settings.maintenance_mode ? "checked" : ""} /><span>${t("admin.maintenance")}</span></label>
          <div class="full" style="grid-column:1/-1"><button type="submit" class="btn primary">${t("common.save")}</button></div>
        </form>
      </div>
      <div class="card">
        <h3>${t("admin.backups")}</h3>
        <form id="backup-form" class="btn-row" style="margin-bottom:12px">
          <input id="backup-note" placeholder="${t("admin.backup_note")}" style="flex:1" />
          <button type="submit" class="btn primary small">${t("admin.create_backup")}</button>
        </form>
        <div class="table-wrap"><table>
          <thead><tr><th>File</th><th>Size</th><th>Date</th><th>Note</th><th>${t("common.actions")}</th></tr></thead>
          <tbody>${backupRows || `<tr><td colspan="5" class="empty">${t("admin.no_backups")}</td></tr>`}</tbody>
        </table></div>
        <div class="btn-row" style="margin-top:12px">
          <button type="button" class="btn ghost small" id="admin-export">${t("admin.export")}</button>
          <input type="file" id="admin-import-file" accept=".json,application/json" style="max-width:220px" />
          <button type="button" class="btn ghost small" id="admin-import">${t("admin.import_btn")}</button>
        </div>
      </div>
    </div>
    <div class="card">
      <div class="card-head"><h3>${t("admin.users")}</h3><button type="button" class="btn ghost small" id="admin-refresh">${t("common.refresh")}</button></div>
      <div class="table-wrap"><table>
        <thead><tr><th>${t("admin.user")}</th><th>${t("admin.role")}</th><th>${t("admin.active")}</th><th>Last login</th><th>${t("common.actions")}</th></tr></thead>
        <tbody>${userRows}</tbody>
      </table></div>
    </div>
    <div class="grid-2">
      <div class="card">
        <h3>${t("admin.audit")}</h3>
        <div class="table-wrap"><table>
          <thead><tr><th>Time</th><th>Entity</th><th>Action</th><th>Team</th></tr></thead>
          <tbody>${auditRows}</tbody>
        </table></div>
      </div>
      <div class="card">
        <h3>${t("admin.certificates")}</h3>
        <ul class="list-plain">${certs}</ul>
      </div>
    </div>`;
  $("#admin-refresh").addEventListener("click", renderView);
  $("#settings-form").addEventListener("submit", async (event) => {
    event.preventDefault();
    try {
      await api("/admin/settings", {
        method: "PUT",
        body: {
          app_name: $("#set-app").value.trim(),
          default_locale: $("#set-locale").value,
          default_timezone: $("#set-tz").value.trim(),
          daily_capacity_minutes: Number($("#set-cap").value),
          max_upload_mb: Number($("#set-upload").value),
          retention_months: Number($("#set-retention").value),
          support_email: $("#set-support").value.trim(),
          llm_enabled: $("#set-llm").checked,
          maintenance_mode: $("#set-maint").checked,
        },
      });
      toast(t("common.saved"));
      renderView();
    } catch (error) {
      toast(error.message, true);
    }
  });
  $("#backup-form").addEventListener("submit", async (event) => {
    event.preventDefault();
    try {
      await api("/admin/backups", {
        method: "POST",
        body: { note: $("#backup-note").value.trim() || null },
      });
      toast(t("common.saved"));
      renderView();
    } catch (error) {
      toast(error.message, true);
    }
  });
  $$("[data-user-active]", content).forEach((button) => {
    button.addEventListener("click", async () => {
      try {
        await api(`/admin/users/${button.dataset.userActive}`, {
          method: "PATCH",
          body: { is_active: button.dataset.value === "true" },
        });
        renderView();
      } catch (error) {
        toast(error.message, true);
      }
    });
  });
  $$("[data-user-super]", content).forEach((button) => {
    button.addEventListener("click", async () => {
      try {
        await api(`/admin/users/${button.dataset.userSuper}`, {
          method: "PATCH",
          body: { is_superuser: button.dataset.value === "true" },
        });
        renderView();
      } catch (error) {
        toast(error.message, true);
      }
    });
  });
  $$("[data-user-anon]", content).forEach((button) => {
    button.addEventListener("click", async () => {
      if (!window.confirm(t("confirm_delete"))) return;
      try {
        await api(`/admin/users/${button.dataset.userAnon}/anonymize`, {
          method: "POST",
        });
        toast(t("common.saved"));
        renderView();
      } catch (error) {
        toast(error.message, true);
      }
    });
  });
  $$("[data-backup-download]", content).forEach((button) => {
    button.addEventListener("click", async () => {
      try {
        const response = await fetch(`/api/v1/admin/backups/${button.dataset.backupDownload}/download`, {
          headers: { Authorization: `Bearer ${state.token}` },
        });
        const blob = await response.blob();
        const link = document.createElement("a");
        link.href = URL.createObjectURL(blob);
        link.download = button.dataset.filename || "backup.json";
        link.click();
        URL.revokeObjectURL(link.href);
      } catch (error) {
        toast(error.message, true);
      }
    });
  });
  $$("[data-backup-restore]", content).forEach((button) => {
    button.addEventListener("click", async () => {
      const confirmation = window.prompt(t("admin.restore_confirm"), "");
      if (!confirmation) return;
      try {
        await api(`/admin/backups/${button.dataset.backupRestore}/restore`, {
          method: "POST",
          body: { confirmation },
        });
        toast(t("common.saved"));
        renderView();
      } catch (error) {
        toast(error.message, true);
      }
    });
  });
  $$("[data-backup-delete]", content).forEach((button) => {
    button.addEventListener("click", async () => {
      if (!window.confirm(t("confirm_delete"))) return;
      try {
        await api(`/admin/backups/${button.dataset.backupDelete}`, {
          method: "DELETE",
        });
        renderView();
      } catch (error) {
        toast(error.message, true);
      }
    });
  });
  $("#admin-export").addEventListener("click", async () => {
    try {
      const response = await fetch("/api/v1/admin/export", {
        headers: { Authorization: `Bearer ${state.token}` },
      });
      const blob = await response.blob();
      const link = document.createElement("a");
      link.href = URL.createObjectURL(blob);
      link.download = "calure-export.json";
      link.click();
      URL.revokeObjectURL(link.href);
    } catch (error) {
      toast(error.message, true);
    }
  });
  $("#admin-import").addEventListener("click", async () => {
    const file = $("#admin-import-file").files[0];
    if (!file) {
      toast("Виберіть JSON-файл / Select a JSON file", true);
      return;
    }
    try {
      const payload = JSON.parse(await file.text());
      await api("/admin/import", {
        method: "POST",
        body: { confirmation: "IMPORT", payload },
      });
      toast(t("admin.imported"));
      renderView();
    } catch (error) {
      toast(error.message, true);
    }
  });
}

/* ------------------------------ Bootstrap ------------------------------ */

async function init() {
  applyStaticTranslations();
  $("#login-form").addEventListener("submit", async (event) => {
    event.preventDefault();
    $("#login-error").textContent = "";
    try {
      const result = await api("/auth/login", {
        method: "POST",
        body: {
          email: $("#login-email").value.trim(),
          password: $("#login-password").value,
        },
        headers: state.token ? {} : {},
      });
      state.token = result.access_token;
      localStorage.setItem("calure_token", state.token);
      await loadSession();
    } catch (error) {
      $("#login-error").textContent = error.message;
    }
  });
  $("#logout-btn").addEventListener("click", logout);
  $("#lang-btn").addEventListener("click", () => setLang(state.lang === "uk" ? "en" : "uk"));
  $("#auth-lang-uk").addEventListener("click", () => setLang("uk"));
  $("#auth-lang-en").addEventListener("click", () => setLang("en"));
  $("#nav").addEventListener("click", (event) => {
    const button = event.target.closest("[data-view]");
    if (button) switchView(button.dataset.view);
  });
  $("#team-select").addEventListener("change", (event) => {
    state.teamId = event.target.value;
    localStorage.setItem("calure_team", state.teamId);
    renderView();
  });
  $("#modal-close").addEventListener("click", closeModal);
  $("#modal").addEventListener("click", (event) => {
    if (event.target === $("#modal")) closeModal();
  });
  if (state.token) {
    try {
      await loadSession();
    } catch {
      logout();
    }
  } else {
    showAuth();
  }
}

init();
