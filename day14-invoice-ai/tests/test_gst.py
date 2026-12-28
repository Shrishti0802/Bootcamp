from gst import gstin_ok, make_gstin, validate_invoice
from schema import Invoice, to_float, to_iso


def good():
    return Invoice(
        invoice_number="A-1", invoice_date="2026-10-05", vendor_name="V",
        vendor_gstin=make_gstin("29", "AABCS4521K"), buyer_name="B",
        buyer_gstin=make_gstin("29", "AACCS8812R"),
        line_items=[{"description": "x", "quantity": 2, "unit_price": 500, "amount": 1000}],
        taxable_value=1000, gst_rate=18, cgst=90, sgst=90, grand_total=1180,
    )


def failed(inv):
    return {c["name"] for c in validate_invoice(inv) if not c["ok"]}


def test_known_gstin_is_valid():
    assert gstin_ok("27AAPFU0939F1ZV")


def test_wrong_checksum_rejected():
    assert not gstin_ok("27AAPFU0939F1ZX")


def test_made_gstin_is_valid():
    assert gstin_ok(make_gstin("29", "AABCS4521K"))


def test_money_and_date_parsing():
    assert to_float("Rs. 1,18,000.00") == 118000.0
    assert to_float("18%") == 18.0
    assert to_iso("05-Oct-2026") == "2026-10-05"
    assert to_iso("garbage") is None


def test_clean_invoice_passes():
    assert failed(good()) == set()


def test_wrong_tax_amount_is_caught():
    inv = good()
    inv.cgst, inv.sgst = 50, 50
    assert "cgst_sgst_amount" in failed(inv)


def test_wrong_grand_total_is_caught():
    inv = good()
    inv.grand_total = 2180
    assert "grand_total_matches" in failed(inv)


def test_wrong_tax_type_is_caught():
    inv = good()
    inv.buyer_gstin = make_gstin("33", "AAECL3345Q")  # another state, but CGST+SGST charged
    assert "tax_type_matches_states" in failed(inv)


def test_old_rate_after_reform_is_caught():
    inv = good()
    inv.gst_rate, inv.cgst, inv.sgst, inv.grand_total = 12, 60, 60, 1120
    assert "gst_rate_valid_for_date" in failed(inv)