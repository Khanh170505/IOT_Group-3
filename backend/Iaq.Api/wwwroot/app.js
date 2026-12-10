"use strict";

(() => {
  const $ = (id) => document.getElementById(id);
  const metrics = [
    {
      key: "temperature",
      field: "temperature_c",
      label: "Temperature",
      unit: "°C",
      icon: "♨",
      note: "Simulated air temperature",
      min: -40,
      max: 85,
    },
    {
      key: "humidity",
      field: "humidity_rh",
      label: "Humidity",
      unit: "% RH",
      icon: "◒",
      note: "Simulated relative humidity",
      min: 0,
      max: 100,
    },
    {
      key: "eco2",
      field: "eco2_ppm",
      label: "Estimated eCO2",
      unit: "ppm",
      icon: "≋",
      note: "Estimated CO2 equivalent",
      min: 400,
      max: 65000,
    },
    {
      key: "aqi",
      field: "aqi",
      label: "AQI ENS160",
      unit: "/ 5",
      icon: "◈",
      note: "ENS160 scale 1–5 · not AQI 0–500",
      min: 1,
      max: 5,
    },
  ];
  const settingsKeys = [
    "temperature_min",
    "temperature_max",
    "humidity_min",
    "humidity_max",
    "eco2_max",
    "aqi_max",
  ];
  const state = {
    authenticated: false,
    csrf: "",
    authEpoch: 0,
    deviceEpoch: 0,
    device: "",
    devices: [],
    currentTimer: null,
    statusTimer: null,
    controllers: new Map(),
    history: [],
    historyTotal: 0,
    historyRange: null,
    metric: "temperature",
    settings: null,
    command: null,
  };
  const dateFormatter = new Intl.DateTimeFormat("en-GB", {
    timeZone: "Asia/Ho_Chi_Minh",
    day: "2-digit",
    month: "2-digit",
    year: "numeric",
    hour: "2-digit",
    minute: "2-digit",
    second: "2-digit",
    hour12: false,
  });
  const numberFormatter = new Intl.NumberFormat("en-GB", {
    maximumFractionDigits: 1,
  });
  const timestamp = (value) =>
    typeof value === "string" ? Date.parse(value) : NaN;
  const dateText = (value) =>
    Number.isFinite(timestamp(value))
      ? dateFormatter.format(new Date(value))
      : "—";
  const sourceText = (source) =>
    source === "wokwi"
      ? "Wokwi · simulated ESP32-C3"
      : source === "local-publisher"
        ? "Local publisher · simulation"
        : "Unknown";
  const metricByKey = (key) => metrics.find((metric) => metric.key === key);
  const isValueValid = (item, metric) =>
    item?.valid === true &&
    typeof item[metric.field] === "number" &&
    Number.isFinite(item[metric.field]) &&
    item[metric.field] >= metric.min &&
    item[metric.field] <= metric.max;
  const make = (tag, text, className) => {
    const element = document.createElement(tag);
    if (text !== undefined) element.textContent = text;
    if (className) element.className = className;
    return element;
  };
  function message(id, text = "", type = "") {
    const element = $(id);
    element.textContent = text;
    element.className = `message ${type}`.trim();
  }
  // A response may arrive after sign-out or a room change. Render only for the current view.
  function context() {
    return {
      auth: state.authEpoch,
      device: state.deviceEpoch,
      id: state.device,
    };
  }
  function isCurrent(ctx) {
    return (
      state.authenticated &&
      Boolean(ctx.id) &&
      ctx.auth === state.authEpoch &&
      ctx.device === state.deviceEpoch &&
      ctx.id === state.device
    );
  }
  function controllerFor(key) {
    state.controllers.get(key)?.abort();
    const controller = new AbortController();
    state.controllers.set(key, controller);
    return controller;
  }
  function abortAll() {
    for (const controller of state.controllers.values()) controller.abort();
    state.controllers.clear();
    clearTimeout(state.currentTimer);
    clearTimeout(state.statusTimer);
  }
  class ApiError extends Error {
    constructor(status, detail) {
      super(detail);
      this.status = status;
    }
  }
  async function api(
    path,
    { method = "GET", body, signal, auth = state.authEpoch } = {},
  ) {
    const headers = { Accept: "application/json" };
    if (method !== "GET") {
      headers["X-CSRF-TOKEN"] = state.csrf;
      headers["Content-Type"] = "application/json";
    }
    const requestController = new AbortController();
    let timedOut = false;
    const cancel = () => requestController.abort();
    if (signal?.aborted) cancel();
    else signal?.addEventListener("abort", cancel, { once: true });
    const timeout = setTimeout(() => {
      timedOut = true;
      cancel();
    }, 12000);
    try {
      const response = await fetch(`/api${path}`, {
        method,
        headers,
        credentials: "same-origin",
        cache: "no-store",
        signal: requestController.signal,
        body: body === undefined ? undefined : JSON.stringify(body),
      });
      let data = null;
      try {
        data = await response.json();
      } catch (error) {
        if (requestController.signal.aborted) throw error;
        if (response.ok)
          throw new Error("The server returned invalid JSON data.");
      }
      if (!response.ok) {
        if (
          response.status === 401 &&
          state.authenticated &&
          auth === state.authEpoch
        )
          expireSession();
        const detail =
          typeof data?.error === "string"
            ? data.error
            : `Request failed (HTTP ${response.status}).`;
        throw new ApiError(response.status, detail);
      }
      return data;
    } catch (error) {
      if (timedOut && !signal?.aborted)
        throw new Error(
          "The server did not respond within 12 seconds. Please try again.",
        );
      throw error;
    } finally {
      clearTimeout(timeout);
      signal?.removeEventListener("abort", cancel);
    }
  }
  function errorText(error) {
    if (error instanceof ApiError) {
      if (error.status === 401)
        return "Your credentials are invalid or your session has expired. Please sign in again.";
      if (error.status === 403)
        return "The request was rejected. Reload the page to refresh the session security token.";
      if (error.status === 429)
        return "Too many sign-in attempts. Please wait and try again.";
      if (error.status === 503)
        return `The service is temporarily unavailable. ${error.message}`;
      return error.message;
    }
    return error instanceof TypeError
      ? "Unable to connect to the server. Check your connection and try again."
      : error.message || "Unable to complete the request.";
  }
  const aborted = (error) => error.name === "AbortError";
  function clearRoomUi() {
    state.device = "";
    state.devices = [];
    state.historyTotal = 0;
    state.metric = "temperature";
    const placeholder = make("option", "Select a device");
    placeholder.value = "";
    $("device-select").replaceChildren(placeholder);
    $("device-select").disabled = true;
    $("devices-retry").hidden = true;
    $("operator").textContent = "";
    resetDeviceView();
    message("global-message");
    for (const id of [
      "reply-state",
      "buffer-size",
      "discard-count",
      "reply-source",
      "replied-at",
    ])
      $(id).textContent = "—";
  }
  function showLogin(text) {
    state.authenticated = false;
    state.device = "";
    state.authEpoch++;
    state.deviceEpoch++;
    state.command = null;
    abortAll();
    clearRoomUi();
    $("dashboard-view").hidden = true;
    $("login-view").hidden = false;
    $("logout-button").hidden = true;
    $("operator").hidden = true;
    $("password").value = "";
    $("login-button").disabled = !state.csrf;
    $("login-button").textContent = "Sign in";
    message("login-message", text || "", text ? "error" : "");
  }
  function expireSession() {
    showLogin("Your session has expired. Please sign in again.");
    void refreshSession(false);
  }
  async function refreshSession(allowDashboard = true) {
    const epoch = state.authEpoch;
    $("session-retry").hidden = true;
    try {
      const session = await api("/session", {
        signal: controllerFor("session").signal,
        auth: epoch,
      });
      if (epoch !== state.authEpoch) return;
      if (typeof session?.csrf_token !== "string" || !session.csrf_token)
        throw new Error("The server did not provide a session security token.");
      state.csrf = session.csrf_token;
      $("login-button").disabled = false;
      $("login-button").textContent = "Sign in";
      if (session.authenticated && allowDashboard)
        await openDashboard(session.username);
      else if (
        !$("login-message").textContent ||
        $("login-message").classList.contains("loading")
      )
        message("login-message");
    } catch (error) {
      if (!aborted(error) && epoch === state.authEpoch) {
        state.csrf = "";
        $("login-button").disabled = true;
        $("login-button").textContent = "Disconnected";
        $("session-retry").hidden = false;
        message("login-message", errorText(error), "error");
      }
    }
  }
  async function openDashboard(username) {
    state.authenticated = true;
    state.authEpoch++;
    state.deviceEpoch++;
    abortAll();
    clearRoomUi();
    $("login-view").hidden = true;
    $("dashboard-view").hidden = false;
    $("logout-button").hidden = false;
    $("logout-button").disabled = false;
    $("operator").textContent = username || "Operator";
    $("operator").hidden = false;
    $("password").value = "";
    message("login-message");
    await loadDevices();
  }
  $("login-form").addEventListener("submit", async (event) => {
    event.preventDefault();
    if (!state.csrf || $("login-button").disabled) return;
    $("login-button").disabled = true;
    message("login-message", "Signing in…", "loading");
    const epoch = state.authEpoch;
    try {
      await api("/login", {
        method: "POST",
        body: {
          username: $("username").value.trim(),
          password: $("password").value,
        },
        signal: controllerFor("login").signal,
      });
      if (epoch === state.authEpoch) await refreshSession();
    } catch (error) {
      if (!aborted(error) && epoch === state.authEpoch) {
        message("login-message", errorText(error), "error");
        $("login-button").disabled = false;
        $("login-button").textContent = "Sign in";
        if (error.status === 403) await refreshSession(false);
      }
    }
  });
  $("session-retry").addEventListener("click", () => {
    message("login-message", "Checking your session…", "loading");
    void refreshSession();
  });
  $("logout-button").addEventListener("click", async () => {
    $("logout-button").disabled = true;
    const epoch = state.authEpoch;
    try {
      await api("/logout", {
        method: "POST",
        body: {},
        signal: controllerFor("logout").signal,
      });
      if (epoch !== state.authEpoch) return;
      state.csrf = "";
      showLogin();
      await refreshSession();
    } catch (error) {
      if (!aborted(error) && state.authenticated && epoch === state.authEpoch) {
        message(
          "global-message",
          `Sign-out failed: ${errorText(error)}`,
          "error",
        );
        $("logout-button").disabled = false;
      }
    }
  });
  async function loadDevices() {
    const epoch = state.authEpoch;
    $("device-select").disabled = true;
    $("devices-retry").hidden = true;
    message("global-message", "Loading device list…", "loading");
    try {
      const devices = await api("/devices", {
        signal: controllerFor("devices").signal,
      });
      if (!state.authenticated || epoch !== state.authEpoch) return;
      if (!Array.isArray(devices))
        throw new Error("The device list has an invalid format.");
      state.devices = devices.filter(
        (device) => typeof device.device_id === "string",
      );
      $("device-select").replaceChildren();
      for (const device of state.devices) {
        const option = make(
          "option",
          `${device.name || device.device_id} · ${device.device_id}`,
        );
        option.value = device.device_id;
        $("device-select").append(option);
      }
      if (!state.devices.length) {
        const option = make("option", "No registered devices");
        option.value = "";
        $("device-select").append(option);
        message(
          "global-message",
          "No devices are registered on the server. Check the device configuration.",
        );
        resetDeviceView();
        return;
      }
      $("device-select").disabled = false;
      message("global-message");
      selectDevice(
        state.devices.some((d) => d.device_id === state.device)
          ? state.device
          : state.devices[0].device_id,
      );
    } catch (error) {
      if (!aborted(error) && state.authenticated && epoch === state.authEpoch) {
        message("global-message", errorText(error), "error");
        $("devices-retry").hidden = false;
      }
    }
  }
  $("devices-retry").addEventListener("click", () => void loadDevices());
  $("device-select").addEventListener("change", () =>
    selectDevice($("device-select").value),
  );
  function resetDeviceView() {
    state.history = [];
    state.historyRange = null;
    state.settings = null;
    state.command = null;
    for (const metric of metrics) {
      $(`value-${metric.key}`).textContent = "—";
      $(`card-${metric.key}`).classList.remove("is-alert");
      $(`card-${metric.key}`).dataset.fresh = "false";
      $(`alert-${metric.key}`).textContent = "";
    }
    for (const id of ["measured-at", "received-at", "contact-at"])
      $(id).textContent = "—";
    $("source-label").textContent =
      `Simulation source: ${sourceText(state.devices.find((d) => d.device_id === state.device)?.source)}`;
    $("replay-label").textContent = "";
    badge("contact-badge", "Loading", "neutral");
    badge("freshness-badge", "No readings yet", "neutral");
    $("alert-count").textContent = "—";
    $("alerts-list").replaceChildren(make("p", "Loading alerts…", "muted"));
    $("settings-fields").disabled = true;
    $("settings-save").disabled = true;
    $("settings-retry").disabled = !state.device;
    for (const key of settingsKeys)
      $("settings-form").elements.namedItem(key).value = "";
    $("status-button").disabled = !state.device;
    $("status-detail").hidden = true;
    $("command-meta").textContent = "";
    message("status-message", "No command sent yet.");
    message("current-message", "Loading readings…", "loading");
    message("settings-message", "Loading thresholds…", "loading");
    message("history-message", "Loading history…", "loading");
    $("history-summary").textContent = "";
    drawHistory();
  }
  function selectDevice(id) {
    if (!state.authenticated || !id) return;
    state.device = id;
    state.deviceEpoch++;
    abortAll();
    resetDeviceView();
    const ctx = context();
    void pollCurrent(ctx);
    void loadSettings(ctx);
    void loadHistory(ctx);
  }
  const devicePath = (ctx) => `/devices/${encodeURIComponent(ctx.id)}`;
  function badge(id, text, type) {
    $(id).textContent = text;
    $(id).className = `badge ${type}`;
  }
  async function pollCurrent(ctx) {
    if (!isCurrent(ctx)) return;
    try {
      const data = await api(`${devicePath(ctx)}/latest`, {
        signal: controllerFor("current").signal,
        auth: ctx.auth,
      });
      if (!isCurrent(ctx)) return;
      if (data?.device_id !== ctx.id || !Array.isArray(data.active_alerts))
        throw new Error(
          "The readings response has the wrong device or an invalid format.",
        );
      renderCurrent(data);
      message(
        "current-message",
        data.latest
          ? ""
          : "No valid readings yet. Waiting for data from the simulated device.",
      );
    } catch (error) {
      if (!aborted(error) && isCurrent(ctx)) {
        message(
          "current-message",
          `Unable to update readings; displayed values may be out of date. ${errorText(error)}`,
          "error",
        );
        badge("contact-badge", "Connection unknown", "warning");
        badge("freshness-badge", "Freshness unverified", "warning");
        for (const metric of metrics)
          $(`card-${metric.key}`).dataset.fresh = "false";
      }
    } finally {
      if (isCurrent(ctx))
        state.currentTimer = setTimeout(() => void pollCurrent(ctx), 2000);
    }
  }
  function renderCurrent(data) {
    const latest = data.latest;
    const alerts = data.active_alerts;
    badge(
      "contact-badge",
      data.offline ? "Offline" : "Online",
      data.offline ? "danger" : "good",
    );
    badge(
      "freshness-badge",
      !latest
        ? "No readings yet"
        : data.stale
          ? "Stale readings"
          : "Fresh readings",
      !latest ? "neutral" : data.stale ? "warning" : "good",
    );
    $("source-label").textContent =
      `Simulation source: ${sourceText(latest?.source || state.devices.find((d) => d.device_id === state.device)?.source)}`;
    $("measured-at").textContent = dateText(latest?.measured_at);
    $("received-at").textContent = dateText(
      latest?.received_at || latest?.stored_at,
    );
    $("contact-at").textContent = dateText(data.last_contact_at);
    $("replay-label").textContent = latest?.replayed
      ? "Reading from replayed data"
      : "";
    for (const metric of metrics) {
      const active = alerts.some((alert) => alert.metric === metric.key);
      $(`value-${metric.key}`).textContent = isValueValid(latest, metric)
        ? numberFormatter.format(latest[metric.field])
        : "—";
      $(`card-${metric.key}`).classList.toggle("is-alert", active);
      $(`card-${metric.key}`).dataset.fresh = String(
        !data.offline && !data.stale && isValueValid(latest, metric),
      );
      $(`alert-${metric.key}`).textContent = active
        ? "Active alert · awaiting recovery"
        : "";
    }
    $("alert-count").textContent = String(alerts.length);
    $("alerts-list").replaceChildren();
    if (!alerts.length) {
      const clear = make("div", undefined, "clear-state");
      clear.append(make("span", "✓"), make("strong", "No active alerts"));
      $("alerts-list").append(clear);
    }
    for (const alert of alerts) {
      const metric = metricByKey(alert.metric);
      const row = make("div", undefined, "alert-item");
      row.append(
        make("strong", metric?.label || String(alert.metric)),
        make(
          "p",
          `Last evaluated value: ${typeof alert.last_value === "number" && Number.isFinite(alert.last_value) ? numberFormatter.format(alert.last_value) : "—"} ${metric?.unit || ""}`,
        ),
        make("p", `Started: ${dateText(alert.opened_at)}`),
      );
      $("alerts-list").append(row);
    }
  }
  async function loadSettings(ctx) {
    if (!isCurrent(ctx)) return;
    $("settings-fields").disabled = true;
    $("settings-save").disabled = true;
    $("settings-retry").disabled = true;
    message("settings-message", "Reading saved thresholds…", "loading");
    try {
      const saved = await api(`${devicePath(ctx)}/settings`, {
        signal: controllerFor("settings").signal,
        auth: ctx.auth,
      });
      if (!isCurrent(ctx)) return;
      applySettings(saved);
      message(
        "settings-message",
        "Loaded the values saved on the server.",
        "success",
      );
    } catch (error) {
      if (!aborted(error) && isCurrent(ctx))
        message("settings-message", errorText(error), "error");
    } finally {
      if (isCurrent(ctx)) {
        $("settings-retry").disabled = false;
        $("settings-fields").disabled = !state.settings;
        $("settings-save").disabled = !state.settings;
      }
    }
  }
  function applySettings(saved) {
    if (
      !saved ||
      settingsKeys.some(
        (key) => typeof saved[key] !== "number" || !Number.isFinite(saved[key]),
      )
    )
      throw new Error("The server returned invalid thresholds.");
    state.settings = saved;
    for (const key of settingsKeys)
      $("settings-form").elements.namedItem(key).value = String(saved[key]);
  }
  $("settings-retry").addEventListener(
    "click",
    () => void loadSettings(context()),
  );
  $("settings-form").addEventListener("input", () => {
    if (state.settings)
      message("settings-message", "You have unsaved changes.");
  });
  $("settings-form").addEventListener("submit", async (event) => {
    event.preventDefault();
    const ctx = context();
    if (!isCurrent(ctx) || !state.settings || $("settings-save").disabled)
      return;
    const settings = Object.fromEntries(
      settingsKeys.map((key) => [
        key,
        Number($("settings-form").elements.namedItem(key).value),
      ]),
    );
    if (
      Object.values(settings).some((value) => !Number.isFinite(value)) ||
      settings.temperature_min >= settings.temperature_max ||
      settings.humidity_min >= settings.humidity_max ||
      !Number.isInteger(settings.aqi_max)
    ) {
      message(
        "settings-message",
        "The lower threshold must be less than the upper threshold; AQI must be an integer from 1 to 5.",
        "error",
      );
      return;
    }
    $("settings-save").disabled = true;
    $("settings-fields").disabled = true;
    $("settings-retry").disabled = true;
    message("settings-message", "Saving thresholds…", "loading");
    try {
      const saved = await api(`${devicePath(ctx)}/settings`, {
        method: "PUT",
        body: settings,
        signal: controllerFor("settings").signal,
        auth: ctx.auth,
      });
      if (!isCurrent(ctx)) return;
      applySettings(saved);
      message(
        "settings-message",
        `Saved thresholds for ${ctx.id} at ${dateText(new Date().toISOString())}. The values above are the server’s saved response.`,
        "success",
      );
    } catch (error) {
      if (!aborted(error) && isCurrent(ctx))
        message(
          "settings-message",
          `Saving has not been confirmed. ${errorText(error)}`,
          "error",
        );
    } finally {
      if (isCurrent(ctx)) {
        $("settings-fields").disabled = false;
        $("settings-save").disabled = false;
        $("settings-retry").disabled = false;
      }
    }
  });
  $("history-range").addEventListener("change", () => {
    const custom = $("history-range").value === "custom";
    $("custom-from-wrap").hidden = !custom;
    $("custom-to-wrap").hidden = !custom;
    $("history-from").required = custom;
    $("history-to").required = custom;
  });
  $("history-form").addEventListener("submit", (event) => {
    event.preventDefault();
    void loadHistory(context());
  });
  function historyBounds() {
    const selection = $("history-range").value;
    const end = Date.now();
    const from =
      selection === "custom"
        ? Date.parse(`${$("history-from").value}:00+07:00`)
        : end - Number(selection) * 3600000;
    const to =
      selection === "custom"
        ? Date.parse(`${$("history-to").value}:00+07:00`)
        : end;
    if (
      !Number.isFinite(from) ||
      !Number.isFinite(to) ||
      from >= to ||
      to - from > 7 * 86400000
    )
      throw new Error(
        "Choose a start time before the end time, with a range of up to 7 days (Vietnam time).",
      );
    return {
      from: new Date(from).toISOString(),
      to: new Date(to).toISOString(),
    };
  }
  async function loadHistory(ctx) {
    if (!isCurrent(ctx)) return;
    const controller = controllerFor("history");
    $("history-refresh").disabled = true;
    message(
      "history-message",
      "Loading history separately from current readings…",
      "loading",
    );
    state.history = [];
    state.historyRange = null;
    state.historyTotal = 0;
    $("history-summary").textContent = "";
    drawHistory();
    try {
      const range = historyBounds();
      const query = new URLSearchParams({
        ...range,
        page: "1",
        pageSize: "500",
      });
      const getPage = async (page) => {
        query.set("page", String(page));
        const result = await api(`${devicePath(ctx)}/history?${query}`, {
          signal: controller.signal,
          auth: ctx.auth,
        });
        if (
          !Array.isArray(result?.items) ||
          !Number.isInteger(result.total) ||
          result.total < 0
        )
          throw new Error("The history response has an invalid format.");
        return result;
      };
      let result = await getPage(1);
      let items = result.items;
      const total = result.total;
      if (total > 500) {
        const lastPage = Math.ceil(total / 500);
        result = await getPage(lastPage);
        items = result.items;
        if (items.length < 500) {
          const previous = await getPage(lastPage - 1);
          items = previous.items.concat(items).slice(-500);
        }
      }
      if (!isCurrent(ctx) || controller.signal.aborted) return;
      state.history = items
        .filter(
          (item) =>
            item.device_id === ctx.id &&
            Number.isFinite(timestamp(item.measured_at)),
        )
        .sort((a, b) => timestamp(a.measured_at) - timestamp(b.measured_at))
        .slice(-500);
      state.historyRange = range;
      state.historyTotal = total;
      message(
        "history-message",
        state.history.length ? "" : "No records in the selected range.",
      );
      drawHistory();
    } catch (error) {
      if (!aborted(error) && isCurrent(ctx)) {
        message(
          "history-message",
          `Unable to load history. ${errorText(error)}`,
          "error",
        );
        drawHistory();
      }
    } finally {
      if (isCurrent(ctx) && !controller.signal.aborted)
        $("history-refresh").disabled = false;
    }
  }
  function drawHistory() {
    const metric = metricByKey(state.metric);
    const items = state.history;
    $("chart").replaceChildren();
    $("history-table").replaceChildren();
    for (const button of $("metric-tabs").children)
      button.setAttribute(
        "aria-pressed",
        String(button.dataset.metric === state.metric),
      );
    $("history-table-caption").textContent =
      `${metric.label} · ${metric.unit} · Vietnam time · up to 20 most recent records`;
    if (!items.length) {
      AirspaceVisuals.clearHistory($("chart"));
      $("chart").append(
        make("p", "No data available to plot.", "muted small-text"),
      );
      const row = make("tr");
      const cell = make("td", "No historical data available.");
      cell.colSpan = 4;
      row.append(cell);
      $("history-table").append(row);
      return;
    }
    const valid = items.filter((item) => isValueValid(item, metric));
    const invalidCount = items.length - valid.length;
    $("history-summary").textContent =
      `Showing ${items.length}/${state.historyTotal} records${state.historyTotal > 500 ? " (most recent, limited to 500 points)" : ""}; ${invalidCount} records are invalid for this metric. ${state.historyRange ? `${dateText(state.historyRange.from)} – ${dateText(state.historyRange.to)}.` : ""} History loads separately. Use “Load history” to refresh it.`;
    AirspaceVisuals.renderHistory($("chart"), {
      metric,
      items,
      dateText,
      numberText: (value) => numberFormatter.format(value),
      isValid: (item) => isValueValid(item, metric),
    });
    for (const item of items.slice(-20).reverse()) {
      const row = make("tr");
      const good = isValueValid(item, metric);
      row.append(
        make("td", dateText(item.measured_at)),
        make(
          "td",
          good
            ? `${numberFormatter.format(item[metric.field])} ${metric.unit}`
            : "—",
          good ? "" : "invalid",
        ),
        make(
          "td",
          good ? (item.replayed ? "Valid · replayed" : "Valid") : "Invalid",
          good ? "" : "invalid",
        ),
        make("td", sourceText(item.source)),
      );
      $("history-table").append(row);
    }
  }
  $("status-button").addEventListener("click", async () => {
    const ctx = context();
    if (!isCurrent(ctx) || $("status-button").disabled) return;
    clearTimeout(state.statusTimer);
    state.command = null;
    $("status-button").disabled = true;
    $("status-detail").hidden = true;
    $("command-meta").textContent = "";
    message("status-message", "Sending command…", "loading");
    try {
      const command = await api(`${devicePath(ctx)}/status`, {
        method: "POST",
        body: {},
        signal: controllerFor("status").signal,
        auth: ctx.auth,
      });
      if (!isCurrent(ctx)) return;
      if (
        typeof command?.command_id !== "string" ||
        command.state !== "pending"
      )
        throw new Error(
          "The server has not confirmed that the command is pending.",
        );
      state.command = command.command_id;
      $("command-meta").textContent =
        `Command ${command.command_id} · requested at ${dateText(command.requested_at)}`;
      message("status-message", "Waiting for a reply (pending)…", "loading");
      state.statusTimer = setTimeout(
        () => void pollStatus(ctx, command.command_id, Date.now()),
        1000,
      );
    } catch (error) {
      if (!aborted(error) && isCurrent(ctx)) {
        message(
          "status-message",
          `Command delivery has not been confirmed. ${errorText(error)}`,
          "error",
        );
        $("status-button").disabled = false;
      }
    }
  });
  async function pollStatus(ctx, commandId, started) {
    if (!isCurrent(ctx) || state.command !== commandId) return;
    let again = false;
    try {
      const command = await api(
        `${devicePath(ctx)}/status/${encodeURIComponent(commandId)}`,
        { signal: controllerFor("status").signal, auth: ctx.auth },
      );
      if (!isCurrent(ctx) || state.command !== commandId) return;
      if (
        command?.command_id !== commandId ||
        !["pending", "replied", "timeout"].includes(command.state)
      )
        throw new Error("The command response does not match the request.");
      if (command.state === "pending") {
        again = true;
        message("status-message", "Waiting for a reply (pending)…", "loading");
      } else if (command.state === "timeout") {
        message(
          "status-message",
          "Timed out. No valid reply has been received for this command.",
          "error",
        );
      } else {
        const reply = command.reply;
        if (
          !reply ||
          reply.device_id !== ctx.id ||
          reply.command_id !== commandId ||
          !Number.isInteger(reply.buffer_size) ||
          reply.buffer_size < 0 ||
          reply.buffer_size > 60 ||
          !Number.isInteger(reply.discard_count) ||
          reply.discard_count < 0 ||
          !Number.isFinite(timestamp(command.replied_at))
        )
          throw new Error(
            "The device reply does not match the command or is missing valid queue status or receipt time.",
          );
        $("status-detail").hidden = false;
        $("reply-state").textContent = String(reply.state ?? "—");
        $("buffer-size").textContent = `${reply.buffer_size} / 60 reports`;
        $("discard-count").textContent = `${reply.discard_count} reports`;
        $("reply-source").textContent = sourceText(reply.source);
        $("replied-at").textContent = dateText(command.replied_at);
        message(
          "status-message",
          "Reply received. This is a status snapshot at the time shown below.",
          "success",
        );
      }
    } catch (error) {
      if (!aborted(error) && isCurrent(ctx) && state.command === commandId) {
        message(
          "status-message",
          `Unable to read the command result. ${errorText(error)}`,
          "error",
        );
        again = !(
          error instanceof ApiError && [400, 403, 404].includes(error.status)
        );
      }
    } finally {
      if (isCurrent(ctx) && state.command === commandId) {
        if (again && Date.now() - started < 45000)
          state.statusTimer = setTimeout(
            () => void pollStatus(ctx, commandId, started),
            1500,
          );
        else {
          $("status-button").disabled = false;
          if (again)
            message(
              "status-message",
              "The command result could not be verified within 45 seconds. Check your connection and send a new request; no new queue count has been confirmed.",
              "error",
            );
        }
      }
    }
  }
  for (const metric of metrics) {
    const card = make("article", undefined, `metric-card metric-${metric.key}`);
    card.id = `card-${metric.key}`;
    card.dataset.fresh = "false";
    const heading = make("div", undefined, "metric-top");
    const label = make("span", metric.label);
    label.id = `label-${metric.key}`;
    heading.append(label);
    card.setAttribute("aria-labelledby", label.id);
    const value = make("div", undefined, "metric-value");
    const number = make("span", "—");
    number.id = `value-${metric.key}`;
    value.append(number, make("span", metric.unit, "metric-unit"));
    const active = make("p", "", "metric-alert");
    active.id = `alert-${metric.key}`;
    card.append(
      heading,
      value,
      AirspaceVisuals.createIllustration(metric.key),
      make("p", metric.note, "metric-description"),
      active,
    );
    $("metric-grid").append(card);
    const button = make("button", metric.label, "metric-tab");
    button.type = "button";
    button.dataset.metric = metric.key;
    button.setAttribute("aria-pressed", String(metric.key === state.metric));
    button.addEventListener("click", () => {
      state.metric = metric.key;
      drawHistory();
    });
    $("metric-tabs").append(button);
  }
  const localInput = (time) =>
    new Date(time + 7 * 3600000).toISOString().slice(0, 16);
  $("history-from").value = localInput(Date.now() - 86400000);
  $("history-to").value = localInput(Date.now());
  message("login-message", "Checking your session…", "loading");
  void refreshSession();
})();
