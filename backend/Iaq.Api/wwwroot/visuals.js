"use strict";

// Presentation-only helpers. All plotted points and labels come from stored reports.
(() => {
  const ns = "http://www.w3.org/2000/svg";
  const palettes = {
    temperature: { ink: "#bd6b43", light: "#f7e2d3", fill: "#e8a77c" },
    humidity: { ink: "#387fa8", light: "#dceef6", fill: "#8dc9e0" },
    eco2: { ink: "#7865a4", light: "#ede7f8", fill: "#bba7df" },
    aqi: { ink: "#278575", light: "#dcefe6", fill: "#8fcab2" },
  };
  const svg = (tag, attributes = {}, text) => {
    const node = document.createElementNS(ns, tag);
    for (const [key, value] of Object.entries(attributes))
      node.setAttribute(key, String(value));
    if (text !== undefined) node.textContent = text;
    return node;
  };
  const element = (tag, className, text) => {
    const node = document.createElement(tag);
    node.className = className;
    if (text !== undefined) node.textContent = text;
    return node;
  };

  const chartHint = element(
    "p",
    "chart-interaction-hint",
    "Hover or tap to inspect · Use arrow keys when focused",
  );
  chartHint.id = "chart-help";
  document.getElementById("chart").insertAdjacentElement("afterend", chartHint);

  function createIllustration(key) {
    const color = palettes[key];
    const art = svg("svg", {
      viewBox: "0 0 96 96",
      class: `metric-illustration art-${key}`,
      "aria-hidden": "true",
      focusable: "false",
    });
    art.append(
      svg("circle", {
        cx: 48,
        cy: 48,
        r: 40,
        fill: color.light,
        opacity: 0.72,
      }),
    );
    const group = svg("g", {
      fill: "none",
      stroke: color.ink,
      "stroke-width": 2.2,
      "stroke-linecap": "round",
      "stroke-linejoin": "round",
    });
    if (key === "temperature") {
      group.append(
        svg("path", {
          d: "M40 24a8 8 0 0 1 16 0v30a15 15 0 1 1-16 0Z",
          fill: "#fff",
          "fill-opacity": 0.9,
        }),
      );
      group.append(
        svg("path", { d: "M48 33v29", "stroke-width": 5, stroke: color.fill }),
      );
      group.append(
        svg("circle", {
          cx: 48,
          cy: 65,
          r: 8,
          fill: color.fill,
          stroke: "none",
        }),
      );
      group.append(svg("path", { d: "M57 31h5m-5 9h4m-4 9h5", opacity: 0.6 }));
      group.append(
        svg("path", {
          d: "M25 49c-3-3-3-7 0-10m47 10c3-3 3-7 0-10M25 67c-3-3-3-7 0-10m47 10c3-3 3-7 0-10",
          opacity: 0.6,
        }),
      );
    } else if (key === "humidity") {
      const drop = svg("g");
      drop.append(
        svg("path", {
          d: "M48 20C41 31 30 43 30 54a18 18 0 0 0 36 0c0-11-11-23-18-34Z",
          fill: "#fff",
          "fill-opacity": 0.9,
        }),
      );
      drop.append(
        svg("path", {
          d: "M36 52c0-7 7-15 12-22 5 8 12 16 12 23a12 12 0 0 1-24-1Z",
          fill: color.fill,
          "fill-opacity": 0.7,
          stroke: "none",
        }),
      );
      drop.append(
        svg("path", {
          d: "M39 54c0 5 3 8 6 9",
          stroke: "white",
          "stroke-width": 3,
        }),
      );
      group.append(
        drop,
        svg("ellipse", { cx: 48, cy: 79, rx: 21, ry: 4, opacity: 0.32 }),
      );
    } else if (key === "eco2") {
      const orbit = svg("g");
      orbit.append(
        svg("ellipse", {
          cx: 48,
          cy: 48,
          rx: 30,
          ry: 13,
          transform: "rotate(-30 48 48)",
          opacity: 0.5,
        }),
      );
      orbit.append(
        svg("ellipse", {
          cx: 48,
          cy: 48,
          rx: 30,
          ry: 13,
          transform: "rotate(52 48 48)",
          opacity: 0.5,
        }),
      );
      orbit.append(
        svg("circle", {
          cx: 23,
          cy: 63,
          r: 5,
          fill: color.fill,
          stroke: "#fff",
          "stroke-width": 2,
        }),
      );
      orbit.append(
        svg("circle", {
          cx: 64,
          cy: 71,
          r: 4,
          fill: color.ink,
          stroke: "#fff",
          "stroke-width": 2,
        }),
      );
      group.append(
        orbit,
        svg("circle", {
          cx: 48,
          cy: 48,
          r: 14,
          fill: "#fff",
          "fill-opacity": 0.95,
        }),
      );
      group.append(
        svg("circle", {
          cx: 48,
          cy: 48,
          r: 6,
          fill: color.fill,
          stroke: "none",
        }),
      );
    } else {
      group.append(
        svg("path", {
          d: "M32 67c-8-17 0-32 30-40 3 27-6 43-23 43",
          fill: "#fff",
          "fill-opacity": 0.9,
        }),
      );
      group.append(
        svg("path", { d: "m30 74 26-37m-15 19 12 1m-7-7-1-9", opacity: 0.7 }),
      );
      const air = svg("g", { stroke: color.fill, "stroke-width": 2.8 });
      air.append(
        svg("path", { d: "M58 61h14c9 0 9-11 2-11m-18 20h14m-9 8h13" }),
      );
      group.append(air);
    }
    art.append(group);
    return art;
  }

  const charts = new WeakMap();
  const observer = new ResizeObserver((entries) => {
    for (const entry of entries) {
      const saved = charts.get(entry.target);
      const width = Math.round(entry.contentRect.width);
      if (saved?.options && width > 0 && Math.abs(width - saved.width) > 2)
        drawChart(entry.target, saved.options);
    }
  });
  function clearHistory(container) {
    const saved = charts.get(container);
    if (saved) saved.options = null;
  }
  function renderHistory(container, options) {
    if (!charts.has(container)) {
      charts.set(container, { width: 0, options });
      observer.observe(container);
    }
    drawChart(container, options);
  }
  function drawChart(container, options) {
    const { metric, items, dateText, numberText, isValid } = options;
    charts.set(container, {
      width: Math.round(container.clientWidth),
      options,
    });
    container.replaceChildren();
    const palette = palettes[metric.key];
    container
      .closest(".history-panel")
      .querySelector(".legend-line").style.background = palette.ink;
    const width = Math.max(240, Math.round(container.clientWidth));
    const height = Math.max(220, Math.round(container.clientHeight));
    const left = width < 450 ? 46 : 56,
      right = 18,
      top = 30,
      bottom = 40;
    const valid = items.filter(isValid);
    let min = valid.length
      ? Math.min(...valid.map((item) => item[metric.field]))
      : metric.min;
    let max = valid.length
      ? Math.max(...valid.map((item) => item[metric.field]))
      : metric.max;
    if (metric.key === "aqi") {
      min = 1;
      max = 5;
    } else {
      const pad = Math.max((max - min) * 0.2, metric.key === "eco2" ? 50 : 1);
      min = Math.max(metric.min, min - pad);
      max = Math.min(metric.max, max + pad);
    }
    let from = Date.parse(items[0].measured_at),
      to = Date.parse(items.at(-1).measured_at);
    if (from === to) {
      from -= 30000;
      to += 30000;
    }
    const x = (item) =>
      left +
      ((Date.parse(item.measured_at) - from) / (to - from)) *
        (width - left - right);
    const y = (value) =>
      top + ((max - value) / (max - min || 1)) * (height - top - bottom);
    const bottomY = height - bottom;
    const graph = svg("svg", {
      viewBox: `0 0 ${width} ${height}`,
      tabindex: 0,
      role: "img",
      "aria-roledescription": "interactive line chart",
      "aria-labelledby": "chart-title",
      "aria-describedby": "chart-description chart-help",
      class: "history-graph",
    });
    graph.append(
      svg("title", { id: "chart-title" }, `${metric.label} history`),
      svg(
        "desc",
        { id: "chart-description" },
        "Actual stored readings. Invalid records and gaps over two minutes break the line. Hover or tap to inspect. Use left and right arrows, Home or End when focused; Escape hides details. A data table follows.",
      ),
    );
    const gradient = svg("linearGradient", {
      id: `history-fill-${metric.key}`,
      x1: 0,
      y1: 0,
      x2: 0,
      y2: 1,
    });
    gradient.append(
      svg("stop", {
        offset: "0%",
        "stop-color": palette.fill,
        "stop-opacity": 0.34,
      }),
      svg("stop", {
        offset: "100%",
        "stop-color": palette.fill,
        "stop-opacity": 0.015,
      }),
    );
    const defs = svg("defs");
    defs.append(gradient);
    graph.append(defs);
    graph.append(
      svg("text", { x: left, y: 14, class: "chart-unit" }, metric.unit),
    );
    for (let index = 0; index < 5; index++) {
      const value = min + ((max - min) * index) / 4;
      const py = y(value);
      graph.append(
        svg("line", {
          x1: left,
          x2: width - right,
          y1: py,
          y2: py,
          class: "chart-grid-line",
        }),
        svg(
          "text",
          { x: left - 10, y: py + 4, "text-anchor": "end" },
          numberText(value),
        ),
      );
    }
    let segment = [],
      previous = null;
    const points = svg("g", { class: "chart-points" });
    const markerPositions = [],
      visibleMarkers = [];
    function flush() {
      if (segment.length > 1) {
        graph.append(
          svg("path", {
            d: `M${segment[0][0]},${bottomY} L${segment.map((point) => point.join(",")).join(" L")} L${segment.at(-1)[0]},${bottomY} Z`,
            fill: `url(#history-fill-${metric.key})`,
            stroke: "none",
          }),
        );
        graph.append(
          svg("polyline", {
            points: segment.map((point) => point.join(",")).join(" "),
            fill: "none",
            stroke: palette.ink,
            "stroke-width": 2.4,
            "stroke-linejoin": "round",
            "stroke-linecap": "round",
            "vector-effect": "non-scaling-stroke",
          }),
        );
      }
      segment = [];
    }
    for (const item of items) {
      if (!isValid(item)) {
        flush();
        previous = null;
        points.append(
          svg("line", {
            x1: x(item),
            x2: x(item),
            y1: bottomY - 7,
            y2: bottomY + 2,
            stroke: "#bc6257",
            "stroke-width": 2,
          }),
        );
        continue;
      }
      if (
        previous &&
        Date.parse(item.measured_at) - Date.parse(previous.measured_at) > 120000
      )
        flush();
      const position = [x(item), y(item[metric.field])];
      segment.push(position);
      markerPositions.push(position);
      previous = item;
    }
    flush();
    // Keep every reading in the line and inspection controls; space only the visible dots.
    for (const [px, py] of markerPositions.reverse()) {
      if (
        visibleMarkers.some(
          (point) => (point.x - px) ** 2 + (point.y - py) ** 2 < 64,
        )
      )
        continue;
      const node = svg("circle", {
        cx: px,
        cy: py,
        r: items.length > 150 ? 1.7 : 3,
        fill: palette.ink,
        stroke: "#fff",
        "stroke-width": 0.8,
      });
      visibleMarkers.push({ x: px, y: py, node });
      points.append(node);
    }
    graph.append(points);
    const dateOnly = new Intl.DateTimeFormat("en-GB", {
      timeZone: "Asia/Ho_Chi_Minh",
      year: "numeric",
      month: "2-digit",
      day: "2-digit",
    });
    const crossesDay =
      dateOnly.format(new Date(from)) !== dateOnly.format(new Date(to));
    const formatter = new Intl.DateTimeFormat("en-GB", {
      timeZone: "Asia/Ho_Chi_Minh",
      ...(crossesDay ? { day: "2-digit", month: "2-digit" } : {}),
      hour: "2-digit",
      minute: "2-digit",
      hour12: false,
    });
    const ticks =
      width < 450
        ? [
            [from, left, "start"],
            [to, width - right, "end"],
          ]
        : [
            [from, left, "start"],
            [(from + to) / 2, (left + width - right) / 2, "middle"],
            [to, width - right, "end"],
          ];
    for (const [time, position, anchor] of ticks)
      graph.append(
        svg(
          "text",
          { x: position, y: height - 12, "text-anchor": anchor },
          formatter.format(new Date(time)),
        ),
      );
    const selection = svg("g", {
      visibility: "hidden",
      "pointer-events": "none",
    });
    const crosshair = svg("line", {
      y1: top,
      y2: bottomY,
      stroke: palette.ink,
      "stroke-opacity": 0.35,
      "stroke-dasharray": "4 4",
    });
    const marker = svg("circle", {
      r: 5,
      fill: palette.ink,
      stroke: "#fff",
      "stroke-width": 2,
    });
    selection.append(crosshair, marker);
    graph.append(selection);
    const tooltip = element("div", "chart-tooltip");
    tooltip.id = "chart-tooltip";
    tooltip.hidden = true;
    tooltip.setAttribute("role", "status");
    tooltip.setAttribute("aria-live", "off");
    tooltip.setAttribute("aria-atomic", "true");
    const tooltipValue = element("strong", "chart-tooltip-value");
    const tooltipTime = element("span", "chart-tooltip-time");
    const tooltipSource = element("span", "chart-tooltip-source");
    tooltip.append(tooltipValue, tooltipTime, tooltipSource);
    let selected = -1;
    function select(index, keyboard = false) {
      selected = Math.max(0, Math.min(items.length - 1, index));
      const item = items[selected];
      const good = isValid(item);
      const px = x(item);
      const py = good ? y(item[metric.field]) : bottomY - 3;
      tooltip.hidden = false;
      tooltip.setAttribute("aria-live", keyboard ? "polite" : "off");
      tooltipValue.textContent = good
        ? `${metric.label}: ${numberText(item[metric.field])} ${metric.unit}`
        : `${metric.label}: invalid reading`;
      tooltipTime.textContent = dateText(item.measured_at);
      tooltipSource.textContent = `${item.source === "wokwi" ? "Wokwi simulation" : "Local publisher simulation"}${item.replayed ? " · replayed" : ""}`;
      crosshair.setAttribute("x1", px);
      crosshair.setAttribute("x2", px);
      marker.setAttribute("cx", px);
      marker.setAttribute("cy", py);
      for (const point of visibleMarkers)
        point.node.setAttribute(
          "visibility",
          (point.x - px) ** 2 + (point.y - py) ** 2 < 100
            ? "hidden"
            : "visible",
        );
      marker.setAttribute("fill", good ? palette.ink : "#bc6257");
      selection.setAttribute("visibility", "visible");
    }
    function hide() {
      tooltip.hidden = true;
      selection.setAttribute("visibility", "hidden");
      for (const point of visibleMarkers)
        point.node.setAttribute("visibility", "visible");
    }
    function pointAt(clientX) {
      const bounds = graph.getBoundingClientRect();
      const px = ((clientX - bounds.left) / bounds.width) * width;
      let nearest = 0,
        distance = Infinity;
      items.forEach((item, index) => {
        const next = Math.abs(x(item) - px);
        if (next < distance) {
          nearest = index;
          distance = next;
        }
      });
      select(nearest);
    }
    graph.addEventListener("pointermove", (event) => {
      if (event.pointerType !== "touch") pointAt(event.clientX);
    });
    graph.addEventListener("click", (event) => {
      graph.focus({ preventScroll: true });
      pointAt(event.clientX);
    });
    graph.addEventListener("pointerleave", () => {
      if (document.activeElement !== graph) hide();
    });
    graph.addEventListener("focus", () =>
      select(selected < 0 ? items.length - 1 : selected, true),
    );
    graph.addEventListener("blur", hide);
    graph.addEventListener("keydown", (event) => {
      const actions = {
        ArrowLeft: () => select(selected - 1, true),
        ArrowRight: () => select(selected + 1, true),
        Home: () => select(0, true),
        End: () => select(items.length - 1, true),
        Escape: hide,
      };
      if (actions[event.key]) {
        event.preventDefault();
        actions[event.key]();
      }
    });
    container.append(graph, tooltip);
  }

  window.AirspaceVisuals = Object.freeze({
    createIllustration,
    renderHistory,
    clearHistory,
  });
})();
