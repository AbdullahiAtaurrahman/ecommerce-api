import httpx

from app.core.config import settings


class PaystackError(Exception):
    pass


class PaystackGateway:
    def __init__(self):
        self.base_url = settings.PAYSTACK_BASE_URL.rstrip("/")
        self.secret_key = settings.PAYSTACK_SECRET_KEY

        self.headers = {
            "Authorization": f"Bearer {self.secret_key}",
            "Content-Type": "application/json",
        }

    async def initialize_transaction(
        self,
        email: str,
        amount: int,
        reference: str,
        callback_url: str | None = None,
    ):
        payload = {
            "email": email,
            "amount": amount,
            "reference": reference,
            "currency": "NGN",
        }

        if callback_url:
            payload["callback_url"] = callback_url

        async with httpx.AsyncClient(timeout=20.0) as client:
            try:
                response = await client.post(
                    f"{self.base_url}/transaction/initialize",
                    headers=self.headers,
                    json=payload,
                )

                response.raise_for_status()
                result = response.json()

            except httpx.HTTPError as exc:
                raise PaystackError(
                    "Unable to initialize Paystack transaction"
                ) from exc

        if not result.get("status"):
            raise PaystackError(
                result.get("message", "Transaction initialization failed")
            )

        return result["data"]

    async def verify_transaction(self, reference: str):
        async with httpx.AsyncClient(timeout=20.0) as client:
            try:
                response = await client.get(
                    f"{self.base_url}/transaction/verify/{reference}",
                    headers=self.headers,
                )

                response.raise_for_status()
                result = response.json()

            except httpx.HTTPError as exc:
                raise PaystackError("Unable to verify Paystack transaction") from exc

        if not result.get("status"):
            raise PaystackError(
                result.get("message", "Transaction verification failed")
            )

        return result["data"]
