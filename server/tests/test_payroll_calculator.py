from decimal import Decimal

import pytest

from app.services.payroll_calculator import (
    MONTHLY_ZERO_TAX,
    calc_social_insurance,
    calc_withholding_tax,
    calculate_payroll,
)


def test_tax_is_monotonic_across_the_whole_range():
    """Withholding must never go down when taxable salary goes up."""
    previous = Decimal("-1")
    for salary in range(0, 2_000_001, 500):
        tax = calc_withholding_tax(Decimal(salary))
        assert tax >= previous, f"tax dropped at {salary}: {tax} < {previous}"
        assert tax >= 0
        previous = tax


def test_tax_has_no_cliff_at_bracket_edges():
    for edge in (162_500, 275_000, 579_000, 1_500_000, 3_000_000):
        before = calc_withholding_tax(Decimal(edge))
        after = calc_withholding_tax(Decimal(edge + 1))
        assert after >= before
        assert after - before <= Decimal("50"), f"cliff at {edge}"


def test_no_tax_below_the_zero_band():
    assert calc_withholding_tax(Decimal("104999")) == 0
    assert calc_withholding_tax(MONTHLY_ZERO_TAX) == 0
    # 1 yen above the band is 0.05 yen of tax, which rounds to zero...
    assert calc_withholding_tax(Decimal("105001")) == 0
    # ...and the amount only becomes visible once it rounds to a whole yen.
    assert calc_withholding_tax(Decimal("105100")) > 0


def test_dependents_reduce_withholding():
    without = calc_withholding_tax(Decimal("400000"), dependents=0)
    with_two = calc_withholding_tax(Decimal("400000"), dependents=2)
    assert with_two < without
    # Never negative, even with generous deductions.
    assert calc_withholding_tax(Decimal("110000"), dependents=10) == 0


def test_bonus_is_subject_to_social_insurance():
    with_bonus = calculate_payroll(300_000, 0, 100_000, 35, 0)
    without_bonus = calculate_payroll(300_000, 0, 0, 35, 0)
    assert (
        with_bonus["social_insurance_employee"]
        > without_bonus["social_insurance_employee"]
    )


def test_child_support_contribution_is_employer_only():
    result = calculate_payroll(400_000, 0, 0, 35, 0)
    assert result["social_insurance_employer"] > result["social_insurance_employee"]


def test_long_term_care_applies_from_age_40():
    at_39 = calc_social_insurance(
        Decimal("400000"), Decimal("0"), Decimal("0"), 39
    )
    at_40 = calc_social_insurance(
        Decimal("400000"), Decimal("0"), Decimal("0"), 40
    )
    assert at_39["long_term_care"] == 0
    assert at_40["long_term_care"] > 0


def test_health_and_pension_caps():
    high = calc_social_insurance(
        Decimal("5000000"), Decimal("0"), Decimal("0"), 50
    )
    higher = calc_social_insurance(
        Decimal("9000000"), Decimal("0"), Decimal("0"), 50
    )
    # Capped contributions stop growing.
    assert high["health"] == higher["health"]
    assert high["pension"] == higher["pension"]
    assert high["long_term_care"] == higher["long_term_care"]
    # Unemployment insurance covers all wages and is not capped.
    assert higher["unemployment"] > high["unemployment"]


def test_net_pay_identity():
    result = calculate_payroll(420_000, 15_000, 50_000, 41, 2)
    expected = (
        result["gross"]
        - result["social_insurance_employee"]
        - result["withholding_tax"]
    )
    assert result["net_pay"] == pytest.approx(expected, abs=0.01)


def test_negative_inputs_are_rejected():
    with pytest.raises(ValueError):
        calculate_payroll(-1, 0, 0, 30, 0)
    with pytest.raises(ValueError):
        calculate_payroll(300_000, -1, 0, 30, 0)
    with pytest.raises(ValueError):
        calculate_payroll(300_000, 0, 0, 10, 0)
