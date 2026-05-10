#!/bin/bash
# ============================================================
#  VoxBridge — Start All Services Locally (without Docker)
# ============================================================
set -e

RED='\033[0;31m'; GREEN='\033[0;32m'; CYAN='\033[0;36m'; NC='\033[0m'

echo -e "${CYAN}"
echo "  ╔═══════════════════════════════════╗"
echo "  ║   VoxBridge — Local Dev Launcher  ║"
echo "  ╚═══════════════════════════════════╝"
echo -e "${NC}"

# Kill any existing processes on our ports
for port in 8000 8001 8002 8003; do
  pid=$(lsof -ti:$port 2>/dev/null) && echo "Killing existing process on :$port" && kill -9 $pid 2>/dev/null || true
done

LOG_DIR="./logs"
mkdir -p $LOG_DIR

echo -e "${GREEN}[1/4] Starting Speech-to-Text Service (port 8001)...${NC}"
cd services/speech-to-text
pip install -r requirements.txt -q
uvicorn stt_service:app --host 0.0.0.0 --port 8001 > ../../$LOG_DIR/stt.log 2>&1 &
STT_PID=$!
cd ../..
echo "      PID: $STT_PID"

sleep 2

echo -e "${GREEN}[2/4] Starting Translation Service (port 8002)...${NC}"
cd services/translation
pip install -r requirements.txt -q
uvicorn translation_service:app --host 0.0.0.0 --port 8002 > ../../$LOG_DIR/translation.log 2>&1 &
TRANS_PID=$!
cd ../..
echo "      PID: $TRANS_PID"

sleep 2

echo -e "${GREEN}[3/4] Starting Text-to-Speech Service (port 8003)...${NC}"
cd services/text-to-speech
pip install -r requirements.txt -q
uvicorn tts_service:app --host 0.0.0.0 --port 8003 > ../../$LOG_DIR/tts.log 2>&1 &
TTS_PID=$!
cd ../..
echo "      PID: $TTS_PID"

sleep 3

echo -e "${GREEN}[4/4] Starting Backend API (port 8000)...${NC}"
cd services/backend
pip install -r requirements.txt -q
uvicorn main:app --host 0.0.0.0 --port 8000 --reload > ../../$LOG_DIR/backend.log 2>&1 &
BACKEND_PID=$!
cd ../..
echo "      PID: $BACKEND_PID"

echo ""
echo -e "${CYAN}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo -e "${GREEN}  ✅ All services started!${NC}"
echo ""
echo "  Frontend  → open frontend/index.html in browser"
echo "  Backend   → http://localhost:8000"
echo "  STT       → http://localhost:8001"
echo "  Translate → http://localhost:8002"
echo "  TTS       → http://localhost:8003"
echo ""
echo "  Logs in ./logs/"
echo -e "${CYAN}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo ""
echo "  Press Ctrl+C to stop all services."

# Wait and cleanup on exit
trap "echo 'Stopping...'; kill $STT_PID $TRANS_PID $TTS_PID $BACKEND_PID 2>/dev/null; exit" INT TERM
wait
