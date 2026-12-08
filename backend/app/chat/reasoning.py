import re
from decimal import Decimal


def comparison(merit, historical, measure):
    """Return merit advantage in the same units as the published value."""
    historical = Decimal(historical)
    if not merit.is_finite() or not historical.is_finite():
        raise ValueError("Nonfinite merit")
    if measure == "percentile" and 0 <= merit <= 100 and 0 <= historical <= 100:
        return merit - historical
    if measure == "rank" and merit >= 1 and historical >= 1 and merit % 1 == historical % 1 == 0:
        return historical - merit
    raise ValueError("Incomparable merit measures")


def fee_total(tuition, development, approved, hostel=None):
    """Use published totals once and verify components when both are known."""
    values = [
        Decimal(value) for value in (tuition, development, approved, hostel) if value is not None
    ]
    if any(not value.is_finite() or value < 0 for value in values):
        raise ValueError("Invalid fee")
    if approved is None:
        return None
    total = Decimal(approved)
    if (
        tuition is not None
        and development is not None
        and Decimal(tuition) + Decimal(development) != total
    ):
        raise ValueError("Published components disagree")
    return total + Decimal(hostel) if hostel is not None else total


def hsc_threshold_excerpt(content, aggregate):
    """Assess the aggregate requirement only when its exception is present."""
    clause = " ".join(content.split())
    threshold = re.search(
        r"passed HSC.{0,750}Physics and Mathematics.{0,500}at least (\d+)\s*% marks\s*\(at least (\d+)\s*% marks.{0,360}Maharashtra State\)",
        clause,
        re.I,
    )
    if not threshold or not 0 <= aggregate <= 100:
        return None
    ordinary, exception = map(Decimal, threshold.groups())
    if not 0 < exception < ordinary <= 100:
        return None
    if aggregate >= ordinary:
        return "The supplied qualifying-subject aggregate meets the published standard aggregate threshold."
    if aggregate < exception:
        return "The supplied qualifying-subject aggregate falls below both published aggregate thresholds."
    return "The aggregate meets the lower published threshold only. Official verification of the applicable Maharashtra category is required."
