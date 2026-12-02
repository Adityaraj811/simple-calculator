"""Smoke tests for the Tkinter GUI. Skipped when Tk or a display is unavailable."""

import unittest

try:
    import tkinter as tk

    from app import CalculatorApp
except ImportError:  # Python built without Tk
    tk = None


@unittest.skipIf(tk is None, "tkinter not installed")
class GuiTest(unittest.TestCase):
    def setUp(self):
        try:
            self.app = CalculatorApp()
        except tk.TclError as exc:  # no display
            self.skipTest(f"no display: {exc}")
        self.app.withdraw()

    def tearDown(self):
        self.app.destroy()

    def click(self, *keys):
        for key in keys:
            self.app.buttons[key].invoke()
        self.app.update_idletasks()

    def test_has_all_buttons(self):
        expected = set("0123456789") | {".", "+", "-", "*", "/", "=", "C", "NEG", "%", "BACK"}
        self.assertEqual(set(self.app.buttons), expected)

    def test_button_clicks_update_display(self):
        self.click("1", "2", "+", "3")
        self.assertEqual(self.app.display_var.get(), "3")
        self.assertEqual(self.app.expr_var.get(), "12 +")
        self.click("=")
        self.assertEqual(self.app.display_var.get(), "15")

    def test_division_by_zero_message(self):
        self.click("9", "/", "0", "=")
        self.assertEqual(self.app.display_var.get(), "Cannot divide by zero")
        self.click("C")
        self.assertEqual(self.app.display_var.get(), "0")

    def test_keyboard_input(self):
        class Event:
            def __init__(self, keysym, char=""):
                self.keysym, self.char = keysym, char

        for ev in (Event("7", "7"), Event("asterisk", "*"), Event("6", "6"), Event("Return")):
            self.app.on_key(ev)
        self.assertEqual(self.app.display_var.get(), "42")


if __name__ == "__main__":
    unittest.main()
