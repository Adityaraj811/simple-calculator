// Browser front-end. All arithmetic is done by calculator/core.py (Python),
// loaded into Pyodide; this file only wires buttons and keys to it.
"use strict";

const displayEl = document.getElementById("display");
const expressionEl = document.getElementById("expression");
const overlay = document.getElementById("overlay");
const overlayText = document.getElementById("overlay-text");
const retryBtn = document.getElementById("retry");
const keys = document.getElementById("keys");
const buttons = new Map(
  [...keys.querySelectorAll("button[data-key]")].map((b) => [b.dataset.key, b])
);

let calc = null;
let pyodidePromise = null; // reused on Retry so we never start two runtimes

const KEYMAP = {
  Enter: "=", "=": "=", Backspace: "BACK", Escape: "C", Delete: "C",
  c: "C", C: "C", "%": "%", ".": ".", ",": ".",
  "+": "+", "-": "-", "*": "*", x: "*", X: "*", "/": "/",
};

const PYODIDE_URL = "https://cdn.jsdelivr.net/pyodide/v0.27.2/full/pyodide.js";

function loadScript(src) {
  return new Promise((resolve, reject) => {
    const el = document.createElement("script");
    el.src = src;
    el.onload = resolve;
    el.onerror = () => reject(new Error(`could not load ${src}`));
    document.head.appendChild(el);
  });
}

async function boot() {
  overlay.hidden = false;
  overlay.classList.remove("failed");
  retryBtn.hidden = true;
  overlayText.textContent = "Loading Python engine…";
  try {
    if (typeof loadPyodide !== "function") {
      await loadScript(PYODIDE_URL);
    }
    pyodidePromise ??= loadPyodide();
    let pyodide;
    try {
      pyodide = await pyodidePromise;
    } catch (err) {
      pyodidePromise = null;
      throw err;
    }
    const res = await fetch("calculator/core.py", { cache: "no-cache" });
    if (!res.ok) throw new Error(`core.py: HTTP ${res.status}`);
    pyodide.FS.writeFile("/home/pyodide/calculator_core.py", await res.text());
    calc = pyodide.runPython("import calculator_core\ncalculator_core.Calculator()");
    render();
    overlay.hidden = true;
    keys.removeAttribute("aria-busy");
  } catch (err) {
    console.error(err);
    overlay.classList.add("failed");
    overlayText.textContent =
      "Could not load the calculator. Check your internet connection and try again.";
    retryBtn.hidden = false;
  }
}

function press(key) {
  if (!calc) return;
  try {
    calc.press(key);
  } catch (err) {
    console.error(err);
    calc.clear();
  }
  render();
}

function render() {
  const text = calc.display;
  displayEl.textContent = text;
  expressionEl.textContent = calc.expression;
  displayEl.classList.toggle("error", calc.has_error);
  fitDisplay();
  const active = calc.active_operator;
  for (const op of ["+", "-", "*", "/"]) {
    buttons.get(op).classList.toggle("active", active === op);
  }
}

// Shrink the number until it fits the screen width (measured, not guessed).
function fitDisplay() {
  displayEl.style.setProperty("--scale", 1);
  const available = displayEl.clientWidth;
  const needed = displayEl.scrollWidth;
  if (needed > available) {
    const scale = Math.max(0.3, (available / needed) * 0.97);
    displayEl.style.setProperty("--scale", scale.toFixed(3));
  }
}

function flash(key) {
  const btn = buttons.get(key);
  if (!btn) return;
  btn.classList.add("pressed");
  setTimeout(() => btn.classList.remove("pressed"), 120);
}

keys.addEventListener("click", (e) => {
  const btn = e.target.closest("button[data-key]");
  if (!btn) return;
  press(btn.dataset.key);
  // Mouse/touch clicks shouldn't leave focus on the button, otherwise Space
  // would "click" it again. Keyboard users (detail === 0) keep their focus.
  if (e.detail > 0) btn.blur();
});

document.addEventListener("keydown", (e) => {
  if (e.ctrlKey || e.metaKey || e.altKey) return;
  if (e.repeat && e.key !== "Backspace") return;
  let key = /^[0-9]$/.test(e.key) ? e.key : KEYMAP[e.key];
  if (!key) return;
  // Let Enter/Space activate a focused button normally (avoid double input).
  if (e.key === "Enter" && document.activeElement?.matches("button")) {
    document.activeElement.blur();
  }
  e.preventDefault();
  press(key);
  flash(key);
});

retryBtn.addEventListener("click", boot);
window.addEventListener("resize", () => calc && fitDisplay());
keys.setAttribute("aria-busy", "true");
boot();
