import json, statistics
from lambdas.extract.model import extract_fields

DATA = [
    {
        "id": "doc-001",
        "text": "Invoice 123 from BRADLEY on 2025-10-01 for $160.00",
        "expected": {"vendor": "BRADLEY", "invoice_number": "123", "amount_usd": 120.0},
    },
    {
        "id": "doc-002",
        "text": "Supplier: Contoso Inc. Total $49.99.",
        "expected": {"vendor": "Contoso Inc", "amount_usd": 49.99},
    },
]


def score(pred, exp):
    print(f"Comparing pred: {pred} \n with exp: {exp}")
    ks = exp.keys()
    return sum(1 for k in ks if pred.get(k) == exp[k]) / max(1, len(list(ks)))


def main():
    ss = []
    for row in DATA:
        ss.append(score(extract_fields(row["text"]), row["expected"]))
    print(
        json.dumps(
            {"count": len(ss), "p50": statistics.median(ss), "scores": ss}, indent=2
        )
    )


if __name__ == "__main__":
    main()
