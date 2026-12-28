import re
from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field, field_validator

DATE_FORMATS = ["%Y-%m-%d", "%d/%m/%Y", "%d-%m-%Y", "%d-%b-%Y", "%d %b %Y", "%d %B %Y", "%d.%m.%Y"]


def to_float(v):
    """'Rs. 1,18,000.00' -> 118000.0, '18%' -> 18.0, nothing numeric -> None."""
    if v is None:
        return None
    if isinstance(v, (int, float)) and not isinstance(v, bool):
        return float(v)
    m = re.search(r"-?\d[\d,]*(?:\.\d+)?", str(v))
    return float(m.group(0).replace(",", "")) if m else None


def to_iso(v):
    if not v:
        return None
    s = str(v).strip()
    for fmt in DATE_FORMATS:
        try:
            return datetime.strptime(s, fmt).date().isoformat()
        except ValueError:
            pass
    return None


def clean_str(v):
    if v is None:
        return None
    s = str(v).strip()
    return None if s.lower() in ("", "null", "none", "n/a", "na", "-") else s


class LineItem(BaseModel):
    description: str = ""
    hsn_sac: Optional[str] = None
    quantity: Optional[float] = None
    unit_price: Optional[float] = None
    amount: Optional[float] = None

    @field_validator("description", mode="before")
    @classmethod
    def _desc(cls, v):
        return clean_str(v) or ""

    @field_validator("hsn_sac", mode="before")
    @classmethod
    def _hsn(cls, v):
        return clean_str(v)

    @field_validator("quantity", "unit_price", "amount", mode="before")
    @classmethod
    def _num(cls, v):
        return to_float(v)


class Invoice(BaseModel):
    invoice_number: Optional[str] = None
    invoice_date: Optional[str] = None  # always ISO: YYYY-MM-DD
    vendor_name: Optional[str] = None
    vendor_gstin: Optional[str] = None
    buyer_name: Optional[str] = None
    buyer_gstin: Optional[str] = None
    line_items: list[LineItem] = Field(default_factory=list)
    taxable_value: Optional[float] = None
    gst_rate: Optional[float] = None  # total rate in percent (CGST% + SGST%, or IGST%)
    cgst: float = 0.0
    sgst: float = 0.0
    igst: float = 0.0
    round_off: float = 0.0
    grand_total: Optional[float] = None
    model_confidence: float = Field(default=0.5, ge=0, le=1)

    @field_validator("invoice_number", "vendor_name", "buyer_name", mode="before")
    @classmethod
    def _strings(cls, v):
        return clean_str(v)

    @field_validator("vendor_gstin", "buyer_gstin", mode="before")
    @classmethod
    def _gstin(cls, v):
        s = clean_str(v)
        return re.sub(r"\s", "", s).upper() if s else None

    @field_validator("invoice_date", mode="before")
    @classmethod
    def _date(cls, v):
        return to_iso(v)

    @field_validator("taxable_value", "gst_rate", "grand_total", mode="before")
    @classmethod
    def _money(cls, v):
        return to_float(v)

    @field_validator("cgst", "sgst", "igst", "round_off", mode="before")
    @classmethod
    def _tax(cls, v):
        return to_float(v) or 0.0

    @field_validator("line_items", mode="before")
    @classmethod
    def _items(cls, v):
        return v or []

    @field_validator("model_confidence", mode="before")
    @classmethod
    def _conf(cls, v):
        x = to_float(v)
        if x is None:
            return 0.5
        return min(max(x / 100 if x > 1 else x, 0.0), 1.0)