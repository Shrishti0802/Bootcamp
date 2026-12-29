import re

CHARS = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ"
GSTIN_RE = re.compile(r"^\d{2}[A-Z]{5}\d{4}[A-Z][1-9A-Z]Z[0-9A-Z]$")
REFORM_DATE = "2025-09-22"  # two-rate GST started on this date
RATES_BEFORE = {0, 3, 5, 12, 18, 28}
RATES_AFTER = {0, 3, 5, 18, 40}
TOL = 1.0  # rupees: invoices round to the nearest rupee
LINE_TOL = 0.05


def gstin_checksum(first14: str) -> str:
    total, factor = 0, 2
    for ch in reversed(first14):
        digit = factor * CHARS.index(ch)
        total += digit // 36 + digit % 36
        factor = 1 if factor == 2 else 2
    return CHARS[(36 - total % 36) % 36]


def make_gstin(state: str, pan: str, n: int = 1) -> str:
    base = f"{state}{pan}{n}Z"
    return base + gstin_checksum(base)


def gstin_ok(g) -> bool:
    return bool(g) and bool(GSTIN_RE.match(g)) and g[-1] == gstin_checksum(g[:-1])


def validate_invoice(inv):
    """Return a list of checks: {'name', 'ok', 'msg'}."""
    checks = []

    def add(name, ok, msg):
        checks.append({"name": name, "ok": bool(ok), "msg": "" if ok else msg})

    required = ("invoice_number", "invoice_date", "vendor_name", "vendor_gstin",
                "taxable_value", "gst_rate", "grand_total")
    missing = [f for f in required if getattr(inv, f) in (None, "")]
    add("required_fields", not missing, "missing: " + ", ".join(missing))

    add("vendor_gstin_valid", gstin_ok(inv.vendor_gstin),
        f"vendor GSTIN '{inv.vendor_gstin}' has a bad format or checksum")
    if inv.buyer_gstin:
        add("buyer_gstin_valid", gstin_ok(inv.buyer_gstin),
            f"buyer GSTIN '{inv.buyer_gstin}' has a bad format or checksum")

    if None in (inv.taxable_value, inv.gst_rate, inv.grand_total):
        return checks  # the maths checks below need these three numbers

    add("line_items_present", bool(inv.line_items), "no line items found")
    bad = [i for i, li in enumerate(inv.line_items, 1)
           if None not in (li.quantity, li.unit_price, li.amount)
           and abs(li.quantity * li.unit_price - li.amount) > LINE_TOL]
    add("line_amounts", not bad, f"quantity x price != amount on line(s) {bad}")
    if inv.line_items:
        total = sum(li.amount or 0 for li in inv.line_items)
        add("lines_sum_to_taxable", abs(total - inv.taxable_value) <= TOL,
            f"lines add up to {total:.2f} but taxable value is {inv.taxable_value:.2f}")

    expected = inv.taxable_value * inv.gst_rate / 100
    if inv.igst > 0:
        add("igst_amount", abs(inv.igst - expected) <= TOL,
            f"IGST is {inv.igst:.2f} but {inv.gst_rate:g}% of {inv.taxable_value:.2f} is {expected:.2f}")
        add("no_cgst_sgst_with_igst", inv.cgst == 0 and inv.sgst == 0,
            "CGST/SGST charged together with IGST")
    else:
        add("cgst_equals_sgst", abs(inv.cgst - inv.sgst) <= TOL,
            f"CGST {inv.cgst:.2f} is not equal to SGST {inv.sgst:.2f}")
        add("cgst_sgst_amount", abs(inv.cgst + inv.sgst - expected) <= TOL,
            f"CGST+SGST is {inv.cgst + inv.sgst:.2f} but {inv.gst_rate:g}% of "
            f"{inv.taxable_value:.2f} is {expected:.2f}")

    expected_total = inv.taxable_value + inv.cgst + inv.sgst + inv.igst + inv.round_off
    add("grand_total_matches", abs(inv.grand_total - expected_total) <= TOL,
        f"grand total is {inv.grand_total:.2f} but the parts add up to {expected_total:.2f}")

    if inv.invoice_date:
        allowed = RATES_AFTER if inv.invoice_date >= REFORM_DATE else RATES_BEFORE
        add("gst_rate_valid_for_date", inv.gst_rate in allowed,
            f"{inv.gst_rate:g}% is not a standard GST slab on {inv.invoice_date}")

    if gstin_ok(inv.vendor_gstin) and gstin_ok(inv.buyer_gstin) and expected > 0:
        inter_state = inv.vendor_gstin[:2] != inv.buyer_gstin[:2]
        add("tax_type_matches_states", inter_state == (inv.igst > 0),
            "inter-state supply must charge IGST, intra-state must charge CGST+SGST "
            f"(vendor state {inv.vendor_gstin[:2]}, buyer state {inv.buyer_gstin[:2]})")
    return checks