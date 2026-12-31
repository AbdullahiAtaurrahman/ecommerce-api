import hashlib
import hmac

from app.core.config import settings


def verify_paystack_signature(
    payload: bytes,
    signature: str,
) -> bool:
    expected_signature = hmac.new(
        settings.PAYSTACK_SECRET_KEY.encode("utf-8"),
        payload,
        hashlib.sha512,
    ).hexdigest()

    return hmac.compare_digest(
        expected_signature,
        signature,
    )
