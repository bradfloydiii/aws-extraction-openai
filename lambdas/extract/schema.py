from dataclasses import dataclass
from typing import Optional, Tuple, Dict, Any
from datetime import datetime

@dataclass
class ExtractedRecord:
    id: str
    source_bucket: str
    source_key: str
    vendor: Optional[str]
    invoice_number: Optional[str]
    amount_usd: Optional[float]
    invoice_date: Optional[str]
    raw_summary: str

def validate_record(d: Dict[str, Any]) -> Tuple[bool, str]:
    try:
        for k in ["id","source_bucket","source_key","raw_summary"]:
            if k not in d or d[k] is None:
                return False, f"missing {k}"
        if d.get("amount_usd") is not None and not isinstance(d["amount_usd"], (int,float)):
            return False, "amount_usd must be number"
        if d.get("invoice_date"):
            datetime.strptime(d["invoice_date"], "%Y-%m-%d")
        return True, ""
    except Exception as e:
        return False, str(e)
