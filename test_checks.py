from datetime import date
from decimal import Decimal

from checks import check_computed_subtotal, check_issue_date, has_junk
from schemas import LineItem

from checks import flags_from_uncertain
from schemas import UncertainField

def make_item(quantity, unit_price):
    return LineItem(
        description=None,
        part_number=None,
        quantity=quantity,
        unit=None,
        unit_price=unit_price,
        line_total=None,
        material=None,
        tolerance=None,
    )

def test_clean_text_has_no_junk():
    assert has_junk("±0.05 mm") is False


def test_control_character_is_junk():
    assert has_junk("\u0000b1\u000b0.05 mm") is True


def test_good_year_passes():
    assert check_issue_date("RFQ-1", date(2026, 6, 3)) is None


def test_bad_year_is_flagged():
    flag = check_issue_date("RFQ-1", date(3066, 6, 3))
    assert flag is not None
    assert flag["field"] == "issue_date"


def test_matching_subtotal_passes():
    items = [make_item(Decimal("10"), Decimal("8")), make_item(Decimal("4"), Decimal("120"))]
    assert check_computed_subtotal("INV-1", items, Decimal("560")) is None


def test_wrong_subtotal_is_flagged():
    items = [make_item(Decimal("10"), Decimal("8")), make_item(Decimal("4"), Decimal("120"))]
    flag = check_computed_subtotal("INV-1", items, Decimal("600"))
    assert flag is not None
    assert "560" in flag["message"]

def test_uncertain_field_becomes_flag():
    flags = flags_from_uncertain(
        "INV-1", [UncertainField(field="total", reason="Unclear whether VAT is included.")]
    )
    assert len(flags) == 1
    assert flags[0]["field"] == "total"
    assert "Unclear whether VAT" in flags[0]["message"]


def test_no_uncertainty_means_no_flags():
    assert flags_from_uncertain("INV-1", []) == []