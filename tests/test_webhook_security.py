import hashlib
import hmac

from app.core.webhook_security import verify_paystack_signature
from app.core.config import settings


def test_valid_paystack_signature_is_accepted():
    payload = b'{"event": "charge.success"}'

    signature = hmac.new(
        settings.PAYSTACK_SECRET_KEY.encode("utf-8"),
        payload,
        hashlib.sha512,
    ).hexdigest()

    assert verify_paystack_signature(payload, signature) is True


def test_invalid_paystack_signature_is_rejected():
    payload = b'{"event": "charge.success"}'

    signature = "invalid_signature"

    assert verify_paystack_signature(payload, signature) is False


def test_modified_payload_is_rejected():
    original_payload = b'{"event": "charge.success"}'
    modified_payload = b'{"event": "charge.failed"}'

    signature = hmac.new(
        settings.PAYSTACK_SECRET_KEY.encode("utf-8"),
        original_payload,
        hashlib.sha512,
    ).hexdigest()

    assert (
        verify_paystack_signature(
            modified_payload,
            signature,
        )
        is False
    )


def test_empty_signature_is_rejected():
    payload = b'{"event": "charge.success"}'

    assert verify_paystack_signature(payload, "") is False
