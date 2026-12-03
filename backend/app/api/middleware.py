
from starlette.responses import JSONResponse

from backend.app.schemas.requests import (
    MAX_REQUEST_BYTES
)

class RequestSizeLimitMiddleware:
    """Limita o tamanho do corpo das requisições POST."""

    def __init__(
        self,
        app,
        max_bytes: int = MAX_REQUEST_BYTES
    ):
        self.app = app
        self.max_bytes = max_bytes

    async def __call__(
        self,
        scope,
        receive,
        send
    ):

        if (
            scope["type"] != "http"
            or scope["method"] != "POST"
        ):
            await self.app(scope, receive, send)
            return

        body = bytearray()

        while True:

            message = await receive()

            if message["type"] == "http.disconnect":
                return

            chunk = message.get("body", b"")

            if len(body) + len(chunk) > self.max_bytes:

                response = JSONResponse(
                    status_code=413,
                    content={
                        "detail": (
                            "Requisição excede o "
                            "tamanho máximo permitido."
                        )
                    }
                )

                await response(scope, receive, send)

                return

            body.extend(chunk)

            if not message.get("more_body", False):
                break

        delivered = False

        async def replay_receive():

            nonlocal delivered

            if not delivered:

                delivered = True

                return {
                    "type": "http.request",
                    "body": bytes(body),
                    "more_body": False
                }

            return await receive()

        await self.app(
            scope,
            replay_receive,
            send
        )