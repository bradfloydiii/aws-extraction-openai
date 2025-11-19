import json, os, boto3
from typing import Any
from .schema import validate_record
from .model import extract_fields

s3 = boto3.client("s3")
ddb: Any = boto3.resource("dynamodb")
ssm = boto3.client("ssm")
TABLE_NAME = os.getenv("DDB_TABLE_NAME", "ai-extract-records")


def _read_text_from_s3(bucket: str, key: str) -> str:
    obj = s3.get_object(Bucket=bucket, Key=key)
    data = obj["Body"].read()
    try:
        return data.decode("utf-8")
    except:
        return data.decode("latin-1", errors="ignore")


def handler(event, context):
    bucket = event["bucket"]
    key = event["key"]
    doc_id = event.get("id") or key
    text = _read_text_from_s3(bucket, key)
    if key.lower().endswith(".json"):
        try:
            payload = json.loads(text)
            text = payload.get("text") or text
        except Exception:
            pass

    fields = extract_fields(text, ssm_client=ssm)
    item = {
        "id": doc_id,
        "source_bucket": bucket,
        "source_key": key,
        "vendor": fields.get("vendor"),
        "invoice_number": fields.get("invoice_number"),
        "amount_usd": fields.get("amount_usd"),
        "invoice_date": fields.get("invoice_date"),
        "raw_summary": fields.get("raw_summary", "")[:1000],
    }

    ok, reason = validate_record(item)
    if not ok:
        raise ValueError(f"validation_failed: {reason}")

    ddb.Table(TABLE_NAME).put_item(Item=item)
    return {"status": "ok", "item": item}
