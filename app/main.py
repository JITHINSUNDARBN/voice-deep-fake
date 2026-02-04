from fastapi import Depends, FastAPI, HTTPException, Request, status
from fastapi.middleware.cors import CORSMiddleware
from slowapi import Limiter
from slowapi.errors import RateLimitExceeded
from slowapi.middleware import SlowAPIMiddleware
from slowapi.util import get_remote_address
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import JSONResponse

from app.audio import AudioDecodeError, decode_mp3_base64_to_float32_mono_16k
from app.config import settings
from app.detector import get_detector
from app.schemas import DetectRequest, DetectResponse, HealthResponse
from app.security import require_api_key


class MaxBodySizeMiddleware(BaseHTTPMiddleware):
    def __init__(self, app: FastAPI, max_bytes: int):
        super().__init__(app)
        self.max_bytes = max_bytes

    async def dispatch(self, request: Request, call_next):
        content_length = request.headers.get("content-length")
        if content_length is not None:
            try:
                if int(content_length) > self.max_bytes:
                    return JSONResponse(
                        status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                        content={"detail": "Request body too large."},
                    )
            except ValueError:
                pass
        return await call_next(request)


limiter = Limiter(key_func=get_remote_address, default_limits=[])

app = FastAPI(title="Voice Deepfake Detector API", version="1.0.0")
app.state.limiter = limiter
app.add_middleware(SlowAPIMiddleware)
app.add_middleware(MaxBodySizeMiddleware, max_bytes=settings.max_body_bytes)

origins = settings.parsed_allowed_origins()
if origins:
    app.add_middleware(
        CORSMiddleware,
        allow_origins=origins,
        allow_credentials=False,
        allow_methods=["POST", "GET"],
        allow_headers=["*"],
    )


@app.exception_handler(RateLimitExceeded)
def _rate_limit_handler(request: Request, exc: RateLimitExceeded):
    return JSONResponse(
        status_code=status.HTTP_429_TOO_MANY_REQUESTS,
        content={"detail": "Rate limit exceeded."},
    )


@app.get("/healthz", response_model=HealthResponse)
def healthz() -> HealthResponse:
    return HealthResponse(status="ok")


@app.post(
    "/v1/detect",
    response_model=DetectResponse,
    dependencies=[Depends(require_api_key)],
)
@limiter.limit(settings.rate_limit)
def detect(request: Request, req: DetectRequest) -> DetectResponse:
    # Extra guardrail against huge base64 strings
    if len(req.audio_base64) > settings.max_body_bytes * 2:
        raise HTTPException(status_code=413, detail="Request body too large.")

    try:
        audio, sr = decode_mp3_base64_to_float32_mono_16k(
            req.audio_base64,
            max_audio_bytes=settings.max_audio_bytes,
            max_audio_seconds=settings.max_audio_seconds,
        )
    except AudioDecodeError as e:
        raise HTTPException(status_code=422, detail=str(e)) from e

    detector = get_detector()
    result = detector.predict(audio, sr)

    if result.spoof_score >= result.bonafide_score:
        label = "ai_generated"
        score = result.spoof_score
    else:
        label = "human"
        score = result.bonafide_score

    return DetectResponse(
        label=label,  # type: ignore[arg-type]
        score=float(score),
        bonafide_score=float(result.bonafide_score),
        spoof_score=float(result.spoof_score),
        model_id=settings.model_id,
    )

