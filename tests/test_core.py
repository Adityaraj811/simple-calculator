import unittest
from decimal import Decimal

from calculator import Calculator, format_number


def run(keys):
    """Press a sequence of keys (space separated) and return the display."""
    calc = Calculator()
    for key in keys.split():
        calc.press(key)
    return calc


class BasicArithmetic(unittest.TestCase):
    def test_initial_state(self):
        calc = Calculator()
        self.assertEqual(calc.display, "0")
        self.assertEqual(calc.expression, "")

    def test_addition(self):
        self.assertEqual(run("1 2 + 7 =").display, "19")

    def test_subtraction(self):
        self.assertEqual(run("5 - 8 =").display, "-3")

    def test_multiplication(self):
        self.assertEqual(run("6 * 7 =").display, "42")

    def test_division(self):
        self.assertEqual(run("7 / 2 =").display, "3.5")

    def test_repeating_division(self):
        self.assertEqual(run("1 / 3 =").display, "0.333333333333333")

    def test_decimal_precision(self):
        self.assertEqual(run(". 1 + . 2 =").display, "0.3")
        self.assertEqual(run("1 . 1 * 3 =").display, "3.3")

    def test_chained_operations_left_to_right(self):
        calc = run("2 + 3 *")
        self.assertEqual(calc.display, "5")
        calc.press("4")
        calc.press("=")
        self.assertEqual(calc.display, "20")

    def test_expression_line(self):
        calc = run("1 2 +")
        self.assertEqual(calc.expression, "12 +")
        calc.press("3")
        calc.press("=")
        self.assertEqual(calc.expression, "12 + 3 =")

    def test_unicode_aliases(self):
        self.assertEqual(run("8 × 2 ÷ 4 − 1 =").display, "3")


class DivisionByZero(unittest.TestCase):
    def test_divide_by_zero_shows_error(self):
        calc = run("5 / 0 =")
        self.assertTrue(calc.has_error)
        self.assertEqual(calc.display, "Cannot divide by zero")

    def test_zero_divided_by_zero(self):
        self.assertTrue(run("0 / 0 =").has_error)

    def test_divide_by_zero_in_chain(self):
        calc = run("5 / 0 +")
        self.assertTrue(calc.has_error)

    def test_recovers_after_error_on_digit(self):
        calc = run("5 / 0 = 7")
        self.assertFalse(calc.has_error)
        self.assertEqual(calc.display, "7")
        calc.press("+")
        calc.press("1")
        calc.press("=")
        self.assertEqual(calc.display, "8")

    def test_operators_ignored_while_error(self):
        calc = run("5 / 0 = + = % ±")
        self.assertTrue(calc.has_error)

    def test_clear_after_error(self):
        calc = run("5 / 0 = C")
        self.assertFalse(calc.has_error)
        self.assertEqual(calc.display, "0")


class Entry(unittest.TestCase):
    def test_leading_zeros_collapse(self):
        self.assertEqual(run("0 0 0 7").display, "7")

    def test_single_decimal_point(self):
        self.assertEqual(run("1 . . 5 .").display, "1.5")

    def test_decimal_starts_with_zero(self):
        self.assertEqual(run(".").display, "0.")

    def test_max_digits(self):
        calc = run(" ".join("9" * 20))
        self.assertEqual(calc.display, "9" * 15)

    def test_backspace(self):
        self.assertEqual(run("1 2 3 BACK").display, "12")
        self.assertEqual(run("5 BACK").display, "0")
        self.assertEqual(run("5 NEG BACK").display, "0")

    def test_backspace_does_not_edit_result(self):
        self.assertEqual(run("1 2 + 3 = BACK").display, "15")

    def test_toggle_sign(self):
        self.assertEqual(run("5 NEG").display, "-5")
        self.assertEqual(run("5 NEG NEG").display, "5")
        self.assertEqual(run("NEG").display, "-0")
        self.assertEqual(run("NEG =").display, "0")
        self.assertEqual(run("NEG 5").display, "-5")

    def test_negative_second_operand(self):
        self.assertEqual(run("5 + NEG 3 =").display, "2")

    def test_toggle_sign_on_result(self):
        self.assertEqual(run("2 + 3 = NEG").display, "-5")

    def test_clear(self):
        calc = run("1 2 + 3 C")
        self.assertEqual(calc.display, "0")
        self.assertEqual(calc.expression, "")
        calc.press("4")
        calc.press("=")
        self.assertEqual(calc.display, "4")

    def test_invalid_keys_raise(self):
        calc = Calculator()
        with self.assertRaises(ValueError):
            calc.press("a")
        with self.assertRaises(ValueError):
            calc.input_digit("12")
        with self.assertRaises(ValueError):
            calc.set_operator("^")


class OperatorBehaviour(unittest.TestCase):
    def test_operator_replacement(self):
        self.assertEqual(run("5 + * 2 =").display, "10")

    def test_repeated_equals(self):
        self.assertEqual(run("5 + 3 = = =").display, "14")

    def test_equals_without_operator(self):
        self.assertEqual(run("7 =").display, "7")

    def test_operator_then_equals_uses_same_number(self):
        self.assertEqual(run("5 + =").display, "10")

    def test_new_number_after_result_starts_fresh(self):
        calc = run("2 + 3 = 4")
        self.assertEqual(calc.display, "4")
        self.assertEqual(calc.expression, "")
        calc.press("=")
        self.assertEqual(calc.display, "4")

    def test_continue_from_result(self):
        self.assertEqual(run("2 + 3 = * 4 =").display, "20")

    def test_active_operator(self):
        calc = run("5 +")
        self.assertEqual(calc.active_operator, "+")
        calc.press("2")
        self.assertIsNone(calc.active_operator)


class Percent(unittest.TestCase):
    def test_plain_percent(self):
        self.assertEqual(run("5 0 %").display, "0.5")

    def test_percent_of_base_for_addition(self):
        self.assertEqual(run("2 0 0 + 1 0 % =").display, "220")

    def test_percent_of_base_for_subtraction(self):
        self.assertEqual(run("2 0 0 - 1 0 % =").display, "180")

    def test_percent_with_multiplication(self):
        self.assertEqual(run("5 0 * 1 0 % =").display, "5")


class AuditRegressions(unittest.TestCase):
    def test_percent_then_operator_uses_percent_value(self):
        calc = run("5 + 1 0 % +")
        self.assertEqual(calc.display, "5.5")
        self.assertEqual(calc.expression, "5.5 +")

    def test_percent_then_sign(self):
        self.assertEqual(run("5 + 1 0 % NEG").display, "-0.5")
        self.assertEqual(run("5 + 3 % NEG =").display, "4.85")

    def test_percent_overflow_is_caught(self):
        calc = run("1 0 0 0 0 0 0 0 0 0 * = = = = = = = = = + %")
        self.assertTrue(calc.has_error)
        self.assertEqual(calc.display, "Result too large")

    def test_results_stay_short(self):
        self.assertEqual(run("1 / 3 8 8 4 7 4 6 =").display, "2.57417087243284e-7")

    def test_operator_tidies_entry(self):
        calc = run("7 NEG 3 . 0 0 0 -")
        self.assertEqual(calc.display, "-73")
        self.assertEqual(run("NEG -").display, "0")

    def test_leading_zeros_do_not_count(self):
        keys = "0 . " + " ".join("0" * 18) + " 1"
        self.assertEqual(run(keys).display, "0." + "0" * 18 + "1")

    def test_fuzz_never_raises(self):
        import random
        rng = random.Random(1234)
        keys = list("0123456789.+-*/=%") + ["C", "BACK", "NEG"]
        for _ in range(3000):
            calc = Calculator()
            for key in rng.choices(keys, k=rng.randint(1, 40)):
                calc.press(key)
                self.assertLessEqual(len(calc.display), 24)


class Formatting(unittest.TestCase):
    def test_negative_zero(self):
        self.assertEqual(format_number(Decimal("-0")), "0")

    def test_trailing_zeros_removed(self):
        self.assertEqual(format_number(Decimal("2.500")), "2.5")
        self.assertEqual(format_number(Decimal("100")), "100")

    def test_large_number_scientific(self):
        self.assertEqual(run("9 9 9 9 9 9 9 9 * =").display, "9.9999998e15")

    def test_small_number_scientific(self):
        calc = run("1 / 1 0 0 0 0 0 0 0 0 =")
        self.assertEqual(calc.display, "1e-8")

    def test_chained_results_keep_full_precision(self):
        # 99999999² = 9999999800000001 is displayed rounded, but squaring
        # it again must use the exact value.
        self.assertEqual(run("9 9 9 9 9 9 9 9 * = * =").display, "9.99999960000001e31")
        self.assertEqual(run("1 / 3 = * 3 =").display, "1")

    def test_overflow(self):
        calc = Calculator()
        for d in "999999999999999":
            calc.press(d)
        calc.press("*")
        for _ in range(10):
            calc.press("=")
        self.assertTrue(calc.has_error)
        self.assertEqual(calc.display, "Result too large")


if __name__ == "__main__":
    unittest.main()
