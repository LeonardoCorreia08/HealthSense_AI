const $ = (id) => document.getElementById(id);
const number = (value) => new Intl.NumberFormat("pt-BR").format(value ?? 0);
const metricNames = {temperature:"Temperatura",humidity:"Umidade",co2:"CO₂",pm25:"PM2.5",noise:"Ruído",illuminance:"Luminosidade"};
const formatTime = (value) => value ? new Date(value).toLocaleTimeString("pt-BR", {hour:"2-digit", minute:"2-digit"}) : "—";
const formatValue = (item) => Number(item.value).toLocaleString("pt-BR", {maximumFractionDigits:2}) + " " + item.unit;

async function getJson(path) {
  const response = await fetch(path, {headers:{Accept:"application/json"}, cache:"no-store"});
  if (!response.ok) throw new Error(path + ": HTTP " + response.status);
  return response.json();
}

function renderRooms(items) {
  const groups = new Map();
  for (const item of items) {
    if (!groups.has(item.room_id)) groups.set(item.room_id, []);
    groups.get(item.room_id).push(item);
  }
  $("room-count").textContent = groups.size + " ambientes";
  if (!groups.size) {
    $("room-grid").innerHTML = '<div class="empty-state">Aguardando as primeiras leituras dos sensores.</div>';
    return;
  }
  $("room-grid").innerHTML = Array.from(groups.entries()).map(([room, readings]) => {
    const latest = new Map();
    for (const reading of readings) if (!latest.has(reading.metric)) latest.set(reading.metric, reading);
    const sensors = Array.from(latest.values()).slice(0, 4).map(item =>
      '<div class="sensor-reading"><span>' + (metricNames[item.metric] || item.metric) +
      '</span><strong class="' + (item.anomaly ? "warn" : "") + '">' + formatValue(item) +
      '</strong></div>').join("");
    return '<article class="room-card"><div class="room-card-top"><span class="room-name">' +
      room.replaceAll("-", " ") + '</span><i class="room-state"></i></div><div class="room-meta">' +
      latest.size + " indicadores · atualização " + formatTime(readings[0].observed_at) +
      "</div>" + sensors + "</article>";
  }).join("");
}

function renderAlerts(items) {
  $("nav-alert-count").textContent = number(items.length);
  if (!items.length) {
    $("alert-list").innerHTML = '<div class="empty-state">Nenhuma anomalia registrada.</div>';
    return;
  }
  $("alert-list").innerHTML = items.slice(0, 4).map(item =>
    '<article class="alert-item"><div class="alert-top"><span class="alert-title">' +
    item.room_id + " · " + (metricNames[item.metric] || item.metric) +
    '</span><span class="severity">' + item.severity + '</span></div><p class="alert-message">' +
    item.message + "</p></article>").join("");
}

function renderReadings(items) {
  if (!items.length) {
    $("readings-body").innerHTML = '<tr><td colspan="5" class="empty-state">Aguardando telemetria...</td></tr>';
    return;
  }
  $("readings-body").innerHTML = items.slice(0, 12).map(item =>
    '<tr><td class="room-cell">' + item.room_id + '</td><td>' +
    (metricNames[item.metric] || item.metric) + '</td><td class="value-cell">' + formatValue(item) +
    '</td><td><span class="' + (item.anomaly ? "ai-warn" : "ai-normal") + '">' +
    (item.anomaly ? "Anomalia" : "Dentro da linha de base") +
    "</span></td><td>" + formatTime(item.observed_at) + "</td></tr>").join("");
}

async function refresh() {
  try {
    const values = await Promise.all([
      getJson("/api/v1/summary"), getJson("/api/v1/readings?limit=60"), getJson("/api/v1/alerts?limit=10")
    ]);
    const summary = values[0], readings = values[1], alerts = values[2];
    $("kpi-readings").textContent = number(summary.readings_processed);
    $("kpi-rooms").textContent = number(summary.active_rooms);
    $("kpi-anomalies").textContent = number(summary.anomalies_detected);
    $("kpi-dlq").textContent = number(summary.dead_letter_queue);
    $("system-status").textContent = "Sistema operacional";
    $("last-update").textContent = "Atualizado às " + new Date().toLocaleTimeString("pt-BR");
    $("student-id-label").textContent = "ID " + summary.student_id;
    $("footer-student").textContent = "ID " + summary.student_id;
    renderRooms(readings.items);
    renderAlerts(alerts.items);
    renderReadings(readings.items);
  } catch (error) {
    $("system-status").textContent = "API indisponível";
    $("last-update").textContent = error.message;
  }
}

const views = {
  overview: {
    label: "Visão geral",
    title: 'Bom dia. <span>Ambientes sob controle.</span>',
    description: "Visibilidade contínua das condições ambientais e dos sinais de anomalia."
  },
  rooms: {
    label: "Ambientes",
    title: 'Ambientes <span>monitorados.</span>',
    description: "Consulte as salas monitoradas e os indicadores ambientais mais recentes."
  },
  alerts: {
    label: "Alertas de IA",
    title: 'Alertas de IA <span>e anomalias.</span>',
    description: "Acompanhe as anomalias identificadas pelo modelo Isolation Forest."
  },
  readings: {
    label: "Telemetria",
    title: 'Telemetria <span>ambiental.</span>',
    description: "Consulte os eventos recebidos, seus valores e a classificação da inteligência artificial."
  }
};

function activateView(viewName) {
  const view = views[viewName] ? viewName : "overview";
  const config = views[view];
  const main = document.querySelector(".main-content");
  const heading = document.querySelector(".welcome-row h1");
  const description = document.querySelector(".welcome-row p");
  const breadcrumb = document.querySelector(".breadcrumbs strong");
  const kpiGrid = document.querySelector(".kpi-grid");
  const contentGrid = document.querySelector(".content-grid");
  const roomsPanel = $("rooms");
  const alertsPanel = $("alerts");
  const readingsPanel = document.querySelector(".readings-panel");

  main.dataset.view = view;
  heading.innerHTML = config.title;
  description.textContent = config.description;
  breadcrumb.textContent = config.label;

  kpiGrid.hidden = view !== "overview";
  contentGrid.hidden = view === "readings";
  roomsPanel.hidden = !["overview", "rooms"].includes(view);
  alertsPanel.hidden = !["overview", "alerts"].includes(view);
  readingsPanel.hidden = !["overview", "readings"].includes(view);

  document.querySelectorAll(".nav-item").forEach((link) => {
    const active = link.getAttribute("href") === "#" + view;
    link.classList.toggle("active", active);
    if (active) link.setAttribute("aria-current", "page");
    else link.removeAttribute("aria-current");
  });
}

const navItems = document.querySelectorAll(".nav-item");
navItems.forEach((link) => {
  link.addEventListener("click", (event) => {
    const view = link.getAttribute("href").slice(1);
    if (!views[view]) return;
    event.preventDefault();
    if (window.location.hash !== "#" + view) {
      window.history.pushState({view}, "", "#" + view);
    }
    activateView(view);
    window.scrollTo({top: 0, behavior: "smooth"});
  });
});

function restoreViewFromLocation() {
  activateView(window.location.hash.slice(1) || "overview");
}
window.addEventListener("popstate", restoreViewFromLocation);
window.addEventListener("hashchange", restoreViewFromLocation);

$("current-date").textContent = new Date().toLocaleDateString("pt-BR", {day:"2-digit", month:"short", year:"numeric"});
restoreViewFromLocation();
refresh();
setInterval(refresh, 8000);
