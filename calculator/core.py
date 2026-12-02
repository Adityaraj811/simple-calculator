"""Calculator engine.

A small, UI-independent state machine that behaves like a standard pocket
calculator. The same module powers both front-ends:

* the desktop GUI (``app.py``, built with Tkinter), and
* the browser version (``web/``), which runs this exact file through Pyodide.

Numbers are handled with :class:`decimal.Decimal`, so ``0.1 + 0.2`` gives
``0.3`` instead of ``0.30000000000000004``.
"""

from decimal import Decimal, DivisionByZero, InvalidOperation, Overflow, localcontext

__all__ = ["Calculator", "CalculatorError", "OPERATORS", "format_number"]

#: Maximum number of digits the user can type into a single entry.
MAX_INPUT_DIGITS = 15

#: Longest plain number shown before switching to scientific notation.
MAX_DISPLAY_CHARS = 17

#: Significant digits shown in a result.
DISPLAY_PRECISION = 15

#: Supported operators mapped to the symbol shown on screen.
OPERATORS = {"+": "+", "-": "−", "*": "×", "/": "÷"}

DIVIDE_BY_ZERO_MESSAGE = "Cannot divide by zero"
OVERFLOW_MESSAGE = "Result too large"
INVALID_MESSAGE = "Invalid operation"


class CalculatorError(Exception):
    """Raised for invalid arithmetic (division by zero, overflow, ...)."""


def format_number(value):
    """Return a clean, human-readable string for a Decimal value."""
    if value.is_nan() or value.is_infinite():
        raise CalculatorError(INVALID_MESSAGE)
    if value == 0:
        return "0"  # also turns -0 into 0
    with localcontext() as ctx:
        ctx.prec = DISPLAY_PRECISION
        rounded = (+value).normalize()
    exponent = rounded.adjusted()
    if -7 <= exponent < DISPLAY_PRECISION:
        plain = format(rounded, "f")
        if len(plain.lstrip("-")) <= MAX_DISPLAY_CHARS:
            return plain
    return format(rounded, "e").replace("e+", "e")


def compute(left, operator, right):
    """Apply ``operator`` to two Decimals and return the result."""
    with localcontext() as ctx:
        ctx.prec = 34
        ctx.traps[DivisionByZero] = True
        ctx.traps[InvalidOperation] = True
        ctx.traps[Overflow] = True
        try:
            if operator == "+":
                result = left + right
            elif operator == "-":
                result = left - right
            elif operator == "*":
                result = left * right
            elif operator == "/":
                if right == 0:
                    raise CalculatorError(DIVIDE_BY_ZERO_MESSAGE)
                result = left / right
            else:
                raise CalculatorError(INVALID_MESSAGE)
        except Overflow:
            raise CalculatorError(OVERFLOW_MESSAGE) from None
        except (DivisionByZero, InvalidOperation):
            raise CalculatorError(INVALID_MESSAGE) from None
    if abs(result) >= Decimal("1e100"):
        raise CalculatorError(OVERFLOW_MESSAGE)
    return result


class Calculator:
    """Event-driven calculator state.

    Each public method corresponds to a button press. After any call, read
    :attr:`display` (the big number) and :attr:`expression` (the small line
    above it) to update the screen.
    """

    def __init__(self):
        self.clear()

    # ------------------------------------------------------------------ state
    def clear(self):
        """AC: reset everything."""
        self._entry = "0"  # text of the number currently on screen
        self._result = None  # full-precision value behind a displayed result
        self._stored = None  # left operand (Decimal) waiting for an operator
        self._operator = None  # pending operator
        self._fresh = True  # next digit starts a new entry
        self._awaiting = False  # operator just pressed, second operand not given yet
        self._last = None  # (operator, operand) for repeated "="
        self._error = None
        self.expression = ""

    @property
    def display(self):
        return self._error if self._error else self._entry

    @property
    def has_error(self):
        return self._error is not None

    @property
    def active_operator(self):
        """Operator waiting for its second operand (for highlighting), or None."""
        if self._error or not self._awaiting:
            return None
        return self._operator

    def _value(self):
        if self._result is not None:
            return self._result
        return Decimal(self._entry)

    def _start_entry(self, text):
        """Begin typing a new number, replacing whatever is on screen."""
        if self._operator is None:
            # Starting a brand-new calculation after "=".
            self.expression = ""
            self._last = None
        self._entry = text
        self._result = None
        self._fresh = False
        self._awaiting = False

    def _fail(self, message):
        self.clear()
        self._error = message

    # ----------------------------------------------------------------- inputs
    def input_digit(self, digit):
        digit = str(digit)
        if len(digit) != 1 or digit not in "0123456789":
            raise ValueError(f"not a digit: {digit!r}")
        if self._error:
            self.clear()
        if self._fresh:
            self._start_entry(digit)
            return
        significant = self._entry.lstrip("-").replace(".", "").lstrip("0")
        if len(significant) >= MAX_INPUT_DIGITS or len(self._entry) >= 24:
            return
        if self._entry == "0":
            self._entry = digit
        elif self._entry == "-0":
            self._entry = "-" + digit
        else:
            self._entry += digit

    def input_decimal(self):
        if self._error:
            self.clear()
        if self._fresh:
            self._start_entry("0.")
            return
        if "." not in self._entry:
            self._entry += "."

    def backspace(self):
        if self._error:
            self.clear()
            return
        if self._fresh:
            return  # results can't be edited digit by digit
        entry = self._entry[:-1]
        if entry in ("", "-"):
            entry = "0"
        self._entry = entry
        self._result = None

    def toggle_sign(self):
        if self._error:
            return
        if self._awaiting or (self._fresh and self._entry == "0"):
            # "±" before typing ("5 + ±", or on a fresh 0) starts a negative number.
            self._start_entry("-0")
            return
        if self._result is not None:
            self._result = -self._result
        if self._entry.startswith("-"):
            self._entry = self._entry[1:]
        elif self._entry != "0":
            self._entry = "-" + self._entry
        else:
            self._entry = "-0"

    def percent(self):
        """Convert the current entry to a percentage.

        With a pending + or −, ``200 + 10 %`` means "10 % of 200" (= 20),
        like most pocket calculators. Otherwise the entry is divided by 100.
        """
        if self._error:
            return
        value = self._value()
        try:
            if self._operator in ("+", "-") and self._stored is not None:
                value = compute(self._stored, "*", value)
            value = compute(value, "/", Decimal(100))
        except CalculatorError as exc:
            self._fail(str(exc))
            return
        self._set_result_entry(value)
        self._awaiting = False  # the % value is the second operand

    def set_operator(self, operator):
        if operator not in OPERATORS:
            raise ValueError(f"unknown operator: {operator!r}")
        if self._error:
            return
        if self._awaiting:
            # Operator pressed twice in a row: just replace it.
            self._operator = operator
        else:
            if self._operator is not None:
                try:
                    result = compute(self._stored, self._operator, self._value())
                except CalculatorError as exc:
                    self._fail(str(exc))
                    return
            else:
                result = self._value()  # tidies "7." → "7", "-0" → "0"
            self._set_result_entry(result)
            if self._error:
                return
            self._stored = self._value()
            self._operator = operator
        self._fresh = True
        self._awaiting = True
        self._last = None
        self.expression = f"{format_number(self._stored)} {OPERATORS[operator]}"

    def equals(self):
        if self._error:
            return
        if self._operator is not None:
            left = self._stored
            operator = self._operator
            right = self._value()
        elif self._last is not None:
            # Repeated "=": apply the last operation again (5 + 3 = = → 11).
            left = self._value()
            operator, right = self._last
        else:
            # Nothing to compute: just tidy the entry ("7." → "7", "-0" → "0").
            self._set_result_entry(self._value())
            return
        try:
            result = compute(left, operator, right)
        except CalculatorError as exc:
            self._fail(str(exc))
            return
        self.expression = (
            f"{format_number(left)} {OPERATORS[operator]} {format_number(right)} ="
        )
        self._set_result_entry(result)
        if self._error:
            return
        self._last = (operator, right)
        self._stored = None
        self._operator = None
        self._awaiting = False

    # ---------------------------------------------------------------- helpers
    def _set_result_entry(self, value):
        try:
            self._entry = format_number(value)
        except CalculatorError as exc:
            self._fail(str(exc))
            return
        self._result = value
        self._fresh = True

    def press(self, key):
        """Dispatch a single key/button label. Handy for UIs and tests.

        Accepts digits, ``.``, ``+ - * /`` (and ``× ÷ −``), ``=``, ``C``/``AC``,
        ``⌫``/``BACK``, ``±`` and ``%``.
        """
        aliases = {"×": "*", "x": "*", "÷": "/", "−": "-", "Enter": "=",
                   "Backspace": "BACK", "⌫": "BACK", "Escape": "C", "AC": "C",
                   "c": "C", "±": "NEG"}
        key = aliases.get(key, key)
        if len(key) == 1 and key.isdigit():
            self.input_digit(key)
        elif key in (".", ","):
            self.input_decimal()
        elif key in OPERATORS:
            self.set_operator(key)
        elif key == "=":
            self.equals()
        elif key == "C":
            self.clear()
        elif key == "BACK":
            self.backspace()
        elif key == "NEG":
            self.toggle_sign()
        elif key == "%":
            self.percent()
        else:
            raise ValueError(f"unknown key: {key!r}")
        return self.display
