import hashlib
import logging
import os
import sys
from datetime import datetime, timezone

import httpx
from dotenv import load_dotenv

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s [%(levelname)s] %(name)s: %(message)s',
    handlers=[logging.StreamHandler(sys.stdout)],
    force=True
)
logger = logging.getLogger(__name__)

try:
    load_dotenv()
except Exception:
    pass  # Lambda uses environment variables, not .env files

LIBRE_HOST_URL = os.getenv("LIBRE_HOST_URL")
LIBRE_EMAIL = os.getenv("LIBRE_EMAIL")
LIBRE_PASSWORD = os.getenv("LIBRE_PASSWORD")
LIBRE_USER_ID = os.getenv("LIBRE_USER_ID")
LIBRE_VERSION = os.getenv("LIBRE_VERSION")
LIBRE_PRODUCT = os.getenv("LIBRE_PRODUCT")

TOKEN_ENDPOINT = "auth/login"
GLUCOSE_ENDPOINT = f"connections/{LIBRE_USER_ID}/graph"

async def get_new_token():
    if not LIBRE_HOST_URL:
        raise ValueError("LIBRE_HOST_URL is not set")
    
    url = f"{LIBRE_HOST_URL.rstrip('/')}/{TOKEN_ENDPOINT.lstrip('/')}"
    headers = {
        "Content-Type": "application/json",
        "version": LIBRE_VERSION,
        "product": LIBRE_PRODUCT,
    }
    payload = {"email": LIBRE_EMAIL, "password": LIBRE_PASSWORD}
    
    timeout = httpx.Timeout(20.0, connect=5.0)
    async with httpx.AsyncClient(timeout=timeout) as client:
        resp = await client.post(url, headers=headers, json=payload)
        resp.raise_for_status()
        data = resp.json()
    
    token = data.get("data", {}).get("authTicket", {}).get("token")
    if not token:
        raise ValueError("Failed to retrieve token from response")
    
    expiry = data.get("data", {}).get("authTicket", {}).get("expires")
    if not expiry:
        expiry = int(datetime.now().timestamp()) + 24 * 60 * 60
    
    return token, expiry

def _encode_user_id(user_id: str) -> str:
    return hashlib.sha256(user_id.encode()).hexdigest()

def _extract_readings(api_resp: dict) -> dict:
    """Return list of readings with 'value' and epoch 'timestamp' from API response."""
    data = api_resp.get("data", {})
    graph = data.get("graphData", [])
    current_measurement = data.get("connection", {}).get("glucoseMeasurement", {})
    
    if current_measurement:
        graph.append(current_measurement)
    
    readings = []
    for item in graph:
        ts_str = item.get("Timestamp")
        dt = datetime.strptime(ts_str, "%m/%d/%Y %I:%M:%S %p")
        dt = dt.replace(tzinfo=timezone.utc)
        ts = int(dt.timestamp())
        readings.append({"value": item.get("Value"), "timestamp": ts})
    
    return {"readings": readings, "current_measurement": current_measurement}

async def fetch_readings(token: str):
    if not LIBRE_HOST_URL:
        raise ValueError("LIBRE_HOST_URL is not set")
    
    url = f"{LIBRE_HOST_URL.rstrip('/')}/{GLUCOSE_ENDPOINT.lstrip('/')}"
    headers = {
        "Authorization": f"Bearer {token}",
        "version": LIBRE_VERSION,
        "product": LIBRE_PRODUCT,
        "account-id": _encode_user_id(LIBRE_USER_ID),
    }
    
    timeout = httpx.Timeout(20.0, connect=5.0)
    async with httpx.AsyncClient(timeout=timeout) as client:
        resp = await client.get(url, headers=headers)
        resp.raise_for_status()
        return _extract_readings(resp.json())
