const icons = {
  pin: "M20 10c0 6-8 12-8 12S4 16 4 10a8 8 0 1116 0ZM15 10a3 3 0 11-6 0 3 3 0 016 0",
  camera:
    "M4 6.5h3l2-3h6l2 3h3a2 2 0 012 2V18a2 2 0 01-2 2H4a2 2 0 01-2-2V8.5a2 2 0 012-2ZM16 13a4 4 0 11-8 0 4 4 0 018 0",
  walk: "M15 4a1.6 1.6 0 11-3.2 0 1.6 1.6 0 013.2 0ZM6 13l.7-3.1 5-2.5 3.3 4 3.6.9M12 8l-1.5 6 4 3 1.2 5M10 15l-1.5 4L5 22",
  help: "M22 12a10 10 0 11-20 0 10 10 0 0120 0ZM9.2 9a2.85 2.85 0 115.1 1.8c-1 1.3-2.3 1.3-2.3 3.1M12 17h.01",
  sliders:
    "M3 6h3m4 0h11M3 12h11m4 0h3M3 18h5m4 0h9M10 6a2 2 0 11-4 0 2 2 0 014 0ZM18 12a2 2 0 11-4 0 2 2 0 014 0ZM12 18a2 2 0 11-4 0 2 2 0 014 0Z",
  hide: "M3 3l18 18M9.4 5.4Q11 5 12 5c6 0 10 7 10 7s-.9 1.8-2.9 3.7M6 6.7C3.5 8.4 2 12 2 12s4 7 10 7q3.5 0 5.6-1.6M9.8 9.8a3 3 0 004.4 4.4",
  show: "M2 12s4-7 10-7 10 7 10 7-4 7-10 7S2 12 2 12ZM15 12a3 3 0 11-6 0 3 3 0 016 0",
  sun: "M17 12a5 5 0 11-10 0 5 5 0 0110 0ZM12 1.5V4m0 16v2.5M1.5 12H4m16 0h2.5M4.6 4.6l1.8 1.8m11.2 11.2 1.8 1.8m0-14.8-1.8 1.8M6.4 17.6l-1.8 1.8",
  moon: "M20.7 14A9 9 0 0110 3.2 9.2 9.2 0 1020.7 14Z",
  expand: "M4 9V4h5m6 0h5v5m0 6v5h-5m-6 0H4v-5",
  shrink: "M9 4v5H4m16 0h-5V4M4 15h5v5m6 0v-5h5",
  up: "M6 15l6-6 6 6",
  close: "M6 6l12 12M6 18 18 6",
  plus: "M5 12h14M12 5v14",
  minus: "M5 12h14",
  reset: "M3 11a9 9 0 119 10 9 9 0 01-8-5M3 4v7h7",
};
const byId = (id) => document.getElementById(id);
function icon(name) {
  return `<svg viewBox="0 0 24 24" stroke="currentColor" stroke-width="1.8" fill="none" stroke-linejoin="round" stroke-linecap="round" aria-hidden="true"><path d="${icons[name]}"/></svg>`;
}

export function initializeUI({ zoom, reset, walk }) {
  let active = null;
  const hud = byId("hud"),
    restore = byId("restore");
  const close = (focus = false) => {
    if (!active) return false;
    byId(active.dataset.panel).hidden = true;
    active.setAttribute("aria-expanded", "false");
    if (focus) active.focus();
    active = null;
    return true;
  };
  function toggle(button) {
    const previous = active;
    close();
    if (previous === button) return;
    active = button;
    button.setAttribute("aria-expanded", "true");
    const panel = byId(button.dataset.panel);
    panel.hidden = false;
    panel.scrollTop = 0;
    panel.querySelector("input, select, button:not(.close)")?.focus({ preventScroll: true });
  }
  function hide() {
    close();
    hud.hidden = !hud.hidden;
    restore.hidden = !hud.hidden;
  }
  for (const el of document.querySelectorAll("[data-icon]")) el.innerHTML = icon(el.dataset.icon);
  for (const btn of hud.querySelectorAll("[data-panel]")) {
    const panel = byId(btn.dataset.panel);
    btn.setAttribute("aria-expanded", "false");
    btn.setAttribute("aria-controls", panel.id);
    btn.onclick = () => toggle(btn);
    const dismiss = document.createElement("button");
    dismiss.className = "close";
    dismiss.ariaLabel = "Tutup";
    dismiss.innerHTML = icon("close");
    dismiss.onclick = () => close(true);
    panel.querySelector("h2").append(dismiss);
  }
  document.addEventListener("pointerdown", (e) => {
    if (!active || active.contains(e.target) || byId(active.dataset.panel).contains(e.target)) return;
    if (!e.target.closest("[data-panel]")) close();
  });
  byId("hide").onclick = restore.onclick = hide;
  if (new URLSearchParams(location.search).get("embed") === "1") hide();
  byId("reset").onclick = reset;
  byId("closer").onclick = () => zoom(0.78);
  byId("farther").onclick = () => zoom(1 / 0.78);
  const full = byId("full");
  full.hidden = !document.fullscreenEnabled;
  full.onclick = async () => {
    try {
      if (document.fullscreenElement) await document.exitFullscreen();
      else await document.documentElement.requestFullscreen();
    } catch {
      full.title = "Layar penuh tidak tersedia";
    }
  };
  document.addEventListener("fullscreenchange", () => {
    full.innerHTML = icon(document.fullscreenElement ? "shrink" : "expand");
    full.ariaLabel = full.title = document.fullscreenElement ? "Keluar layar penuh" : "Layar penuh";
  });
  const stats = byId("stats");
  byId("stats-btn").onclick = (e) => {
    stats.hidden = !stats.hidden;
    e.currentTarget.setAttribute("aria-checked", String(!stats.hidden));
  };
  for (const b of byId("pad").children) {
    b.onpointerdown = (e) => {
      b.setPointerCapture(e.pointerId);
      walk.keys.add(b.dataset.key);
    };
    b.onlostpointercapture = () => walk.keys.delete(b.dataset.key);
  }
  return {
    close,
    hide,
    help: () => {
      if (hud.hidden) hide();
      toggle(hud.querySelector("[data-panel=help]"));
    },
    time: (hours, label) => {
      byId("local-time").textContent = label + " WIB";
      hud.querySelector("[data-icon=sun]").innerHTML = icon(hours >= 18 || hours < 6 ? "moon" : "sun");
    },
    walking: (enabled) => {
      close();
      byId("walk-btn").querySelector("span").textContent = enabled ? "Keluar" : "Jalan";
      byId("walk-btn").setAttribute("aria-pressed", String(enabled));
      byId("pad").hidden = !enabled;
    },
  };
}
