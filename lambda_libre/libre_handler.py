import json
import logging
import sys

import boto3
from libre_client import fetch_readings, get_new_token

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s [%(levelname)s] %(name)s: %(message)s',
    handlers=[logging.StreamHandler(sys.stdout)],
    force=True
)
logger = logging.getLogger(__name__)

_s3_client = None

def get_s3_client():
    global _s3_client
    if _s3_client is None:
        _s3_client = boto3.client("s3")
    return _s3_client

def _save_token(token: str, expiry: int):
    # s3_client = get_s3_client()
    # s3_client.put_object(Bucket="libre-token", Key="token.json", Body=json.dumps({"access_token": token, "expiry": expiry}))
    pass

def _load_token():
    # response = get_s3_client().get_object(Bucket="libre-token", Key="token.json")
    # if response["ResponseMetadata"]["HTTPStatusCode"] != 200:
    #     return None
    # data = json.loads(response["Body"].read().decode("utf-8"))
    # if datetime.now().timestamp() > data["expiry"]:
    #     return None
    # return data["access_token"]
    return None

async def _get_token():
    token = _load_token()
    if token is None:
        new_token, expiry = await get_new_token()
        _save_token(new_token, expiry)
        return new_token
    return token

def _save_readings(readings: list):
    pass

async def _fetch_readings(token: str):
    readings = await fetch_readings(token)
    _save_readings(readings)
    return readings["readings"]

async def handle_api(event, context):
    try:
        token = await _get_token()
        if token is None:
            return {
                "statusCode": 401,
                "body": json.dumps({"error": "Unauthorized"})
            }
        readings = await _fetch_readings(token)
        return {
            "statusCode": 200,
            "body": json.dumps({"readings": readings})
        }
    except Exception as e:
        logger.error(f"Error in handle_api: {str(e)}", exc_info=True)
        return {
            "statusCode": 500,
            "body": json.dumps({"error": str(e)})
        }
