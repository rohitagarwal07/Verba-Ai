# 🌐 VoxBridge — Real-Time Multilingual Voice Translation System

> Speak naturally in any language. AI handles the rest.

---

## Overview

VoxBridge is a scalable, AI-powered multilingual voice translation platform that enables real-time communication across language barriers. Two or more people speaking different languages can hold a natural conversation — the system handles speech recognition, translation, and voice synthesis automatically.

```
User A speaks Hindi → [STT] → [Detect] → [Translate] → [TTS] → User B hears English
User B speaks English → [STT] → [Detect] → [Translate] → [TTS] → User A hears Hindi
```

---

## Supported Languages

| Code | Language | STT | Translate | TTS |
|------|----------|-----|-----------|-----|
| `en` | English  | ✅  | ✅        | ✅  |
| `hi` | Hindi    | ✅  | ✅        | ✅  |
| `ta` | Tamil    | ✅  | ✅        | ✅  |
| `te` | Telugu   | ✅  | ✅        | ✅  |
| `bn` | Bengali  | ✅  | ✅        | ✅  |
| `es` | Spanish  | ✅  | ✅        | ✅  |
| `fr` | French   | ✅  | ✅        | ✅  |
| `ar` | Arabic   | ✅  | ✅        | ✅  |

---

## Architecture

```
┌─────────────────────────────────────────────────────────┐
│                    VoxBridge Platform                     │
├─────────┬──────────────┬──────────────┬─────────────────┤
│ Frontend│   Backend    │  STT Service │ Translation Svc  │
│ (Nginx) │  (FastAPI)   │  (Whisper)   │  (NLLB-200)     │
│  :3000  │    :8000     │    :8001     │    :8002        │
├─────────┴──────────────┴──────────────┴─────────────────┤
│                    TTS Service                           │
│                  (Coqui XTTS-v2) :8003                  │
├─────────────────────────────────────────────────────────┤
│        Docker / Kubernetes (GPU-enabled cluster)         │
└─────────────────────────────────────────────────────────┘
```

### AI Models Used

| Stage | Model | Description |
|-------|-------|-------------|
| Speech-to-Text | OpenAI Whisper (medium) | Multilingual ASR, 99 languages |
| Translation | Meta NLLB-200 (600M) | 200 language neural translation |
| Text-to-Speech | Coqui XTTS-v2 | Multilingual voice synthesis |

---

## Project Structure

```
multilingual-voice-translator/
├── services/
│   ├── speech-to-text/       # Whisper STT microservice
│   │   ├── stt_service.py
│   │   ├── Dockerfile
│   │   └── requirements.txt
│   ├── translation/          # NLLB translation microservice
│   │   ├── translation_service.py
│   │   ├── Dockerfile
│   │   └── requirements.txt
│   ├── text-to-speech/       # Coqui TTS microservice
│   │   ├── tts_service.py
│   │   ├── Dockerfile
│   │   └── requirements.txt
│   └── backend/              # FastAPI orchestrator
│       ├── main.py
│       ├── Dockerfile
│       └── requirements.txt
├── frontend/
│   └── index.html            # VoxBridge web UI
├── docker/
│   └── nginx.conf            # Nginx reverse proxy config
├── k8s/
│   ├── namespace-pvc.yaml    # Namespace & storage
│   ├── stt-deployment.yaml   # STT K8s deployment + HPA
│   ├── translation-deployment.yaml
│   └── tts-backend-deployment.yaml
├── scripts/
│   ├── phase1_prototype.py   # File-based offline testing
│   ├── phase2_realtime.py    # Live mic translation
│   └── start_local.sh        # Run all services locally
├── docker-compose.yml
└── README.md
```

---

## Development Phases

### ✅ Phase 1 — Offline Prototype
File-based Hindi ↔ English translation for testing.

```bash
pip install openai-whisper transformers TTS soundfile torch
python scripts/phase1_prototype.py --audio input.wav --src hi --tgt en
```

### 🔄 Phase 2 — Real-Time Microphone
Live translation using your microphone (hold SPACE to speak).

```bash
pip install sounddevice keyboard
python scripts/phase2_realtime.py --src hi --tgt en
```

### 🌍 Phase 3 — Multilingual + API
Run all services and use the web frontend.

```bash
bash scripts/start_local.sh
# Open frontend/index.html in browser
```

### 🐳 Phase 4 — Docker
Run the full platform with Docker Compose.

```bash
docker-compose up --build
# Frontend: http://localhost:3000
# API Docs: http://localhost:8000/docs
```

### ☸️ Phase 5 — Kubernetes
Deploy at scale with Kubernetes.

```bash
# Create namespace and storage
kubectl apply -f k8s/namespace-pvc.yaml

# Deploy AI services
kubectl apply -f k8s/stt-deployment.yaml
kubectl apply -f k8s/translation-deployment.yaml
kubectl apply -f k8s/tts-backend-deployment.yaml

# Check pods
kubectl get pods -n voxbridge
```

---

## API Endpoints

### Backend (Port 8000)

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/health` | Service health check |
| GET | `/languages` | List supported languages |
| POST | `/session/create` | Create translation session |
| POST | `/pipeline/audio-to-audio` | Full pipeline: audio → translated audio |
| POST | `/pipeline/text-to-audio` | Text → translated audio |
| WS | `/ws/translate/{session_id}` | Real-time WebSocket translation |

### STT Service (Port 8001)
| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/transcribe` | Transcribe audio file |
| WS | `/ws/transcribe` | Stream real-time transcription |

### Translation Service (Port 8002)
| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/translate` | Translate text |
| POST | `/translate/batch` | Batch translation |

### TTS Service (Port 8003)
| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/synthesize` | Text → speech audio |
| POST | `/synthesize/stream` | Streamed audio synthesis |

---

## Hardware Requirements

| Mode | CPU | RAM | GPU |
|------|-----|-----|-----|
| Phase 1 (offline) | 4 cores | 16GB | Optional |
| Phase 2 (realtime) | 4 cores | 16GB | Recommended (4GB VRAM) |
| Phase 4 (Docker) | 8 cores | 32GB | Required (8GB+ VRAM) |
| Phase 5 (K8s cluster) | Multi-node | 64GB+ | Multi-GPU |

---

## Upgrade Paths

| Component | Current | Upgrade |
|-----------|---------|---------|
| STT | Whisper medium | Whisper large-v3 |
| Translation | NLLB 600M | NLLB 3.3B or SeamlessM4T |
| TTS | XTTS-v2 | Voice cloning with speaker WAV |
| Streaming | HTTP upload | WebRTC (Phase 6) |

---

## Future Roadmap

- [ ] Voice cloning (speaker identity preservation)
- [ ] Emotion-aware translation
- [ ] Real-time subtitles overlay
- [ ] Mobile app (React Native)
- [ ] Offline-only mode (edge deployment)
- [ ] Meeting room multi-speaker translation
- [ ] WebRTC for ultra-low latency

---

## License

MIT License — free to use and modify.
