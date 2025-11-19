import os

def get_openai_key(ssm_client=None):
    k = os.getenv("OPENAI_API_KEY")
    print(f"Using OPENAI_API_KEY: {k}")

    if k:
        return k

    param = os.getenv("OPENAI_API_KEY_PARAM")
    if not param or not ssm_client:
        return None
    resp = ssm_client.get_parameter(Name=param, WithDecryption=True)
    return resp["Parameter"]["Value"]
