"""Optional local API. Disabled by default; no core dependency on FastAPI."""

import json
from contextlib import asynccontextmanager

from pydantic import BaseModel, Field, ValidationError

from .config import Settings
from .errors import AgentError, ConfigurationError, InputError, RateLimitError
from .schemas import AgentResponse
from .service import AgentService


class RunRequest(BaseModel):
    prompt: str = Field(min_length=1, max_length=40_000)


class BodyLimit:
    """Bound even chunked request bodies before FastAPI parses JSON."""

    def __init__(self, app, maximum: int):
        self.app, self.maximum = app, maximum

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http" or scope["method"] != "POST":
            await self.app(scope, receive, send)
            return
        chunks = bytearray()
        while True:
            message = await receive()
            if message["type"] == "http.disconnect":
                return
            chunks.extend(message.get("body", b""))
            if len(chunks) > self.maximum:
                body = json.dumps({"detail": "Request body too large"}).encode()
                await send(
                    {
                        "type": "http.response.start",
                        "status": 413,
                        "headers": [(b"content-type", b"application/json")],
                    }
                )
                await send({"type": "http.response.body", "body": body})
                return
            if not message.get("more_body", False):
                break
        sent = False

        async def replay():
            nonlocal sent
            if sent:
                return await receive()
            sent = True
            return {"type": "http.request", "body": bytes(chunks), "more_body": False}

        await self.app(scope, replay, send)


def create_app(settings: Settings | None = None, service: AgentService | None = None):
    # Imports intentionally local: CLI needs no optional dependency.
    from fastapi import FastAPI, HTTPException, Request
    from fastapi.exceptions import RequestValidationError
    from fastapi.responses import JSONResponse

    settings = settings or Settings()
    if not settings.api_enabled:
        raise ConfigurationError("Optional API is disabled. Set API_ENABLED=true.")

    @asynccontextmanager
    async def lifespan(app):
        instance = service if service is not None else AgentService(settings)
        app.state.service = instance
        try:
            yield
        finally:
            if service is None:
                instance.close()

    app = FastAPI(title="Multi-Skill Agent", version="0.1.0", lifespan=lifespan)
    app.add_middleware(BodyLimit, maximum=settings.max_input_chars * 12 + 2048)

    @app.exception_handler(RequestValidationError)
    async def validation_error(_request: Request, _exc: RequestValidationError):
        return JSONResponse(status_code=422, content={"detail": "Invalid request schema."})

    @app.get("/health/live")
    def live():
        return {"status": "alive"}

    @app.get("/health/ready")
    def ready():
        if getattr(app.state, "service", None) is None:
            raise HTTPException(503, detail="Service not initialized")
        return {"status": "ready", "scope": "local configuration only"}

    @app.post("/v1/agent/run", response_model=AgentResponse)
    def run(body: RunRequest):
        try:
            return app.state.service.run(body.prompt)
        except InputError as exc:
            raise HTTPException(422, detail={"code": exc.code, "message": str(exc)}) from None
        except RateLimitError as exc:
            raise HTTPException(429, detail={"code": exc.code, "message": str(exc)}) from None
        except AgentError as exc:
            raise HTTPException(503, detail={"code": exc.code, "message": str(exc)}) from None

    return app


def main():
    import sys

    try:
        import uvicorn

        settings = Settings()
        uvicorn.run(
            create_app(settings),
            host=settings.api_host,
            port=settings.api_port,
            access_log=False,
            timeout_keep_alive=5,
        )
        return 0
    except ImportError:
        print("Install the optional API extra: pip install '.[api]'", file=sys.stderr)
    except (ValidationError, ConfigurationError):
        print("API configuration is invalid or API_ENABLED is false.", file=sys.stderr)
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
