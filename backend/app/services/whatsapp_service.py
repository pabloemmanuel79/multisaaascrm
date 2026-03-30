"""
Servicio de WhatsApp via Meta Cloud API.
"""
import hashlib
import hmac
import json
from typing import Any

import httpx

from app.core.config import settings


GRAPH_BASE = "https://graph.facebook.com/v19.0"


def _headers(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}


async def send_message(phone: str, message: str, access_token: str) -> dict[str, Any]:
    """Envía un mensaje de texto por WhatsApp."""
    url = f"{GRAPH_BASE}/{settings.META_PHONE_NUMBER_ID}/messages"
    payload = {
        "messaging_product": "whatsapp",
        "recipient_type": "individual",
        "to": phone,
        "type": "text",
        "text": {"preview_url": False, "body": message},
    }
    async with httpx.AsyncClient(timeout=10) as client:
        resp = await client.post(url, json=payload, headers=_headers(access_token))
        resp.raise_for_status()
        return resp.json()


async def send_image(
    phone: str, image_url: str, caption: str, access_token: str
) -> dict[str, Any]:
    """Envía una imagen con caption por WhatsApp."""
    url = f"{GRAPH_BASE}/{settings.META_PHONE_NUMBER_ID}/messages"
    payload = {
        "messaging_product": "whatsapp",
        "recipient_type": "individual",
        "to": phone,
        "type": "image",
        "image": {"link": image_url, "caption": caption},
    }
    async with httpx.AsyncClient(timeout=10) as client:
        resp = await client.post(url, json=payload, headers=_headers(access_token))
        resp.raise_for_status()
        return resp.json()


def verify_webhook_signature(body: bytes, signature_header: str) -> bool:
    """
    Verifica la firma HMAC-SHA256 del webhook de Meta.
    Header: X-Hub-Signature-256: sha256={hex}
    """
    if not settings.META_APP_SECRET:
        return True  # Deshabilitado en desarrollo
    if not signature_header.startswith("sha256="):
        return False
    expected_sig = signature_header[7:]
    computed = hmac.new(
        settings.META_APP_SECRET.encode(),
        body,
        hashlib.sha256,
    ).hexdigest()
    return hmac.compare_digest(computed, expected_sig)


def extract_message_from_webhook(payload: dict[str, Any]) -> dict[str, Any] | None:
    """
    Extrae el mensaje relevante del payload de Meta webhook.
    Retorna None si no hay mensaje de texto/imagen/documento.
    """
    try:
        entry = payload["entry"][0]
        changes = entry["changes"][0]
        value = changes["value"]
        messages = value.get("messages", [])
        if not messages:
            return None
        msg = messages[0]
        contact_info = value.get("contacts", [{}])[0]
        return {
            "wa_id": msg["id"],
            "from_phone": msg["from"],
            "contact_name": contact_info.get("profile", {}).get("name", ""),
            "type": msg["type"],
            "text": msg.get("text", {}).get("body", ""),
            "image": msg.get("image"),
            "document": msg.get("document"),
            "timestamp": msg["timestamp"],
        }
    except (KeyError, IndexError):
        return None
