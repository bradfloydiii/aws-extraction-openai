import json, os, re
from typing import Dict, Any
from .openai_client import get_openai_key

SYSTEM = (
    "You extract information from invoices and receipts. Respond ONLY as strict JSON."
)

PROMPT_TEMPLATE = """Extract the following fields as JSON with keys: vendor, invoice_number, amount_usd, invoice_date, raw_summary.
- Use null for unknown fields.
- invoice_date must be YYYY-MM-DD if present.
- amount_usd must be a number (no currency symbol).
TEXT:
{TEXT}
Return JSON ONLY."""


def _heuristic_extract(text: str) -> Dict[str, Any]:
    amount = None
    invoice_date = None
    invoice_number = None
    vendor = None

    vm = re.search(r"from\s+([A-Za-z0-9 &._-]+)", text, re.IGNORECASE)
    if vm:
        vendor = vm.group(1).strip().strip(".")
    nm = re.search(r"invoice\s*(#|no\.|number)?\s*([A-Za-z0-9-]+)", text, re.IGNORECASE)
    if nm:
        invoice_number = nm.group(2)
    dm = re.search(r"(\d{4}-\d{2}-\d{2})", text)
    if dm:
        invoice_date = dm.group(1)
    am = re.search(r"\$?([0-9]+(?:\.[0-9]{2})?)", text)
    if am:
        try:
            amount = float(am.group(1))
        except:
            amount = None
    return {
        "vendor": vendor,
        "invoice_number": invoice_number,
        "amount_usd": amount,
        "invoice_date": invoice_date,
        "raw_summary": text[:1000],
    }


def extract_fields(text: str, ssm_client=None) -> Dict[str, Any]:
    key = get_openai_key(ssm_client)
    if not key:
        return _heuristic_extract(text)
    try:
        from openai import OpenAI

        client = OpenAI(api_key=key)
        prompt = PROMPT_TEMPLATE.replace("{TEXT}", text[:5000])
        r = client.chat.completions.create(
            model=os.getenv("OPENAI_MODEL", "gpt-4o-mini"),
            messages=[
                {"role": "system", "content": SYSTEM},
                {"role": "user", "content": prompt},
            ],
            response_format={"type": "json_object"},
            temperature=0.0,
            max_tokens=300,
        )
        raw = r.choices[0].message.content
        print(f"OpenAI raw response: {raw}")

        if raw is None:
            return _heuristic_extract(text)
        
        data = json.loads(raw)
        out = {
            "vendor": data.get("vendor"),
            "invoice_number": data.get("invoice_number"),
            "amount_usd": data.get("amount_usd"),
            "invoice_date": data.get("invoice_date"),
            "raw_summary": data.get("raw_summary") or text[:1000],
        }
        if isinstance(out["amount_usd"], str):
            try:
                out["amount_usd"] = float(out["amount_usd"].replace("$", ""))
            except:
                out["amount_usd"] = None
        return out
    except Exception:
        return _heuristic_extract(text)
