# Simple Calculator (GUI-Based) — Python

A basic calculator with a graphical interface that performs **addition, subtraction,
multiplication and division**, built with event-driven programming and error handling
for invalid operations such as **division by zero**.

### ▶ Live demo: **https://adityaraj811.github.io/simple-calculator/**

Open the link in any browser (desktop or phone) — nothing to install. The calculator logic
is the same Python code as the desktop app, running in the browser through
[Pyodide](https://pyodide.org). The first load takes a few seconds while Python starts.

## Features

- `+  −  ×  ÷` with chained operations (`2 + 3 × 4 =` → `20`, evaluated left to right like a pocket calculator)
- Display screen with the current number and the expression above it (`12 + 7 =`)
- **Error handling** — `5 ÷ 0` shows *Cannot divide by zero*; huge results show *Result too large*; the next key press recovers
- Exact decimal maths (`0.1 + 0.2 = 0.3`, not `0.30000000000000004`)
- `AC` (clear), `⌫` (backspace), `±` (sign), `%` (`200 + 10 %` → `220`)
- Repeated equals (`5 + 3 = = =` → `14`)
- Keyboard support: `0–9  .  + - * /  Enter/=  Backspace  Esc`

## Project structure

```
calculator/core.py   Calculator engine (pure Python, no UI) — used by both front-ends
app.py               Desktop GUI (Tkinter)
web/                 Browser GUI (HTML/CSS/JS) that runs core.py via Pyodide
tests/               Unit tests for the engine + GUI smoke tests
build_site.sh        Assembles the website into _site/
```

## Run the desktop app

Requires Python 3.10+ with Tkinter (included with the python.org installers;
on Debian/Ubuntu: `sudo apt install python3-tk`).

```bash
python3 app.py
```

## Run the tests

```bash
python3 -m unittest discover -s tests -v
```

## Preview the web version locally

```bash
./build_site.sh && python3 -m http.server -d _site 8000
# open http://localhost:8000
```

## Deployment

Every push to `main` runs the tests on GitHub Actions (Python 3.10, 3.12, 3.13, GUI tests under a
virtual display) and, if they pass, publishes the web version to GitHub Pages.

**Tech used:** Python (`decimal`, Tkinter, unittest), HTML/CSS/JavaScript, Pyodide, GitHub Actions.
