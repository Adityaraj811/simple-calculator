"""Simple Calculator — desktop GUI built with Tkinter.

Run with:  python app.py
"""

import tkinter as tk
from tkinter import font as tkfont

from calculator import Calculator

BG = "#1c1c1e"
DISPLAY_FG = "#ffffff"
EXPR_FG = "#8e8e93"
STYLES = {
    "digit": {"bg": "#333336", "fg": "#ffffff", "active": "#4a4a4e"},
    "func": {"bg": "#a5a5a5", "fg": "#000000", "active": "#d4d4d2"},
    "op": {"bg": "#ff9f0a", "fg": "#ffffff", "active": "#ffc466"},
}

# (label, key sent to the engine, style, column span)
LAYOUT = [
    [("AC", "C", "func", 1), ("±", "NEG", "func", 1), ("%", "%", "func", 1), ("÷", "/", "op", 1)],
    [("7", "7", "digit", 1), ("8", "8", "digit", 1), ("9", "9", "digit", 1), ("×", "*", "op", 1)],
    [("4", "4", "digit", 1), ("5", "5", "digit", 1), ("6", "6", "digit", 1), ("−", "-", "op", 1)],
    [("1", "1", "digit", 1), ("2", "2", "digit", 1), ("3", "3", "digit", 1), ("+", "+", "op", 1)],
    [("⌫", "BACK", "digit", 1), ("0", "0", "digit", 1), (".", ".", "digit", 1), ("=", "=", "op", 1)],
]

KEYBOARD = {
    "Return": "=", "KP_Enter": "=", "equal": "=", "BackSpace": "BACK",
    "Escape": "C", "Delete": "C", "percent": "%", "period": ".", "KP_Decimal": ".",
    "comma": ".", "plus": "+", "KP_Add": "+", "minus": "-", "KP_Subtract": "-",
    "asterisk": "*", "KP_Multiply": "*", "slash": "/", "KP_Divide": "/",
}


class CalculatorApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Simple Calculator")
        self.configure(bg=BG, padx=12, pady=12)
        self.minsize(300, 440)
        self.calc = Calculator()
        self.buttons = {}

        self.expr_var = tk.StringVar(value="")
        self.display_var = tk.StringVar(value="0")
        self.display_font = tkfont.Font(family="Helvetica", size=40)

        tk.Label(self, textvariable=self.expr_var, bg=BG, fg=EXPR_FG, anchor="e",
                 font=("Helvetica", 14)).grid(row=0, column=0, columnspan=4,
                                               sticky="ew", padx=6)
        self.display = tk.Label(self, textvariable=self.display_var, bg=BG,
                                fg=DISPLAY_FG, anchor="e", font=self.display_font)
        self.display.grid(row=1, column=0, columnspan=4, sticky="ew", padx=6, pady=(0, 10))

        for r, row in enumerate(LAYOUT, start=2):
            c = 0
            for label, key, style, span in row:
                s = STYLES[style]
                btn = tk.Button(
                    self, text=label, command=lambda k=key: self.press(k),
                    bg=s["bg"], fg=s["fg"], activebackground=s["active"],
                    activeforeground=s["fg"], relief="flat", bd=0,
                    highlightthickness=0, font=("Helvetica", 20), cursor="hand2",
                )
                btn.grid(row=r, column=c, columnspan=span, sticky="nsew", padx=4, pady=4)
                self.buttons[key] = btn
                c += span
            self.rowconfigure(r, weight=1, uniform="rows")
        for c in range(4):
            self.columnconfigure(c, weight=1, uniform="cols")

        self.bind("<Key>", self.on_key)
        self.bind("<Configure>", self.on_resize)
        self.after_idle(self.refresh)

    def press(self, key):
        self.calc.press(key)
        self.refresh()

    def refresh(self):
        self.display_var.set(self.calc.display)
        self.expr_var.set(self.calc.expression)
        self.display.configure(fg="#ff453a" if self.calc.has_error else DISPLAY_FG)
        self.fit_display()

    def on_resize(self, event):
        # <Configure> on the root fires for every child too; only react to the window.
        if event.widget is self:
            self.fit_display()

    def fit_display(self):
        """Shrink the font so long numbers stay inside the window."""
        if self.display.winfo_width() <= 1:  # not laid out yet
            return
        width = self.display.winfo_width() - 12
        size = 40
        self.display_font.configure(size=size)
        while size > 10 and self.display_font.measure(self.display_var.get()) > width:
            size -= 2
            self.display_font.configure(size=size)

    def on_key(self, event):
        key = KEYBOARD.get(event.keysym)
        if key is None and event.char and event.char in "0123456789":
            key = event.char
        if key is None and event.char in ("c", "C"):
            key = "C"
        if key is None and event.char in ("x", "X"):
            key = "*"
        if key is not None:
            self.press(key)
            return "break"
        return None


def main():
    CalculatorApp().mainloop()


if __name__ == "__main__":
    main()
