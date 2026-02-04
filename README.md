# Secure Voice Deepfake Detection REST API

This project is a **secure FastAPI REST API** that accepts a **Base64-encoded MP3** voice sample (Tamil, English, Hindi, Malayalam, or Telugu) and returns whether it is **Human** (bonafide) or **AI-generated** (spoof).

Under the hood it uses a pretrained Hugging Face model:
- `MattyB95/AST-ASVspoof2019-Synthetic-Voice-Detection` (labels: **Bonafide** / **Spoof**)

> Note: “Spoof” covers synthetic/converted/manipulated audio. Real-world accuracy depends on audio quality and the type of generation.

## API

### Auth

All detection calls require an API key:
- Header: `X-API-Key: <your_key>`
- Configure keys via `API_KEYS` in `.env`

### Endpoints

- `GET /healthz` (no auth)
- `POST /v1/detect` (auth + rate limited)

Request body:

```json
{
  "audio_base64": "<base64_mp3>",
  "language": "ta"
}
```

Response:

```json
{
  "label": "human",
  "score": 0.91,
  "bonafide_score": 0.91,
  "spoof_score": 0.09,
  "model_id": "MattyB95/AST-ASVspoof2019-Synthetic-Voice-Detection"
}
```

## Run locally (Windows)

### 1) Install ffmpeg

MP3 decoding requires **ffmpeg**.
- Recommended (Winget):

```powershell
winget install --id Gyan.FFmpeg -e --accept-package-agreements --accept-source-agreements
```

- After installation, **restart your terminal** so `ffmpeg` is available on `PATH` (Windows may not update existing shells).

### 2) Create `.env`

```powershell
copy .env.example .env
```

Edit `.env` and set `API_KEYS` to at least one secret value.

### 3) Install and run

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r .\requirements.txt
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

The first request will download the model from Hugging Face.

## Example request (PowerShell)

```powershell
$mp3Bytes = [System.IO.File]::ReadAllBytes("sample.mp3")
$b64 = [Convert]::ToBase64String($mp3Bytes)

$body = @{
  audio_base64 = $b64
  language = "ta"
} | ConvertTo-Json

Invoke-RestMethod `
  -Uri "http://127.0.0.1:8000/v1/detect" `
  -Method Post `
  -Headers @{ "X-API-Key" = "change-me-please" } `
  -ContentType "application/json" `
  -Body $body
```

## Run with Docker

```bash
docker build -t voice-detector .
docker run --rm -p 8000:8000 -e API_KEYS=change-me-please voice-detector
```

## Security features included

- API key authentication (`X-API-Key`)
- Rate limiting (SlowAPI, configurable via `RATE_LIMIT`)
- Request body size limit (`MAX_BODY_BYTES`)
- Audio size/duration limits (`MAX_AUDIO_BYTES`, `MAX_AUDIO_SECONDS`)
- Strict base64 validation (rejects malformed payloads)

