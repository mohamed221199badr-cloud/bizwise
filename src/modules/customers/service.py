"""Manual customer entry: normalized phone for matching, original kept."""
import re

from controllers.base_controller import BaseController
from modules.customers.models import Customer

_ARABIC_DIGITS = str.maketrans("٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹", "01234567890123456789")


def normalize_phone(phone: str) -> str:
    """Digits only, Arabic-Indic digits converted, leading + kept as marker."""
    text = phone.translate(_ARABIC_DIGITS).strip()
    digits = re.sub(r"\D", "", text)
    if text.startswith("+") or text.startswith("00"):
        if text.startswith("00"):
            digits = digits[2:]
        return "+" + digits
    return digits


def customer_payload(customer: Customer) -> dict:
    return {
        "id": customer.id,
        "business_id": customer.business_id,
        "name": customer.name,
        "phone": customer.phone,
        "email": customer.email,
        "address": customer.address,
        "notes": customer.notes,
        "created_at": customer.created_at.isoformat() if customer.created_at else None,
    }


class CustomerController(BaseController):
    def normalize_phone(self, phone):
        return normalize_phone(phone)
