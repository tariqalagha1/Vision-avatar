#!/bin/bash
echo "🚀 Starting Mock AI Services..."

# Start F2F service in background
python mock_f2f.py > f2f.log 2>&1 &
F2F_PID=$!
echo "✅ Mock F2F Service started (PID: $F2F_PID)"

# Start TTS service in background
python mock_tts.py > tts.log 2>&1 &
TTS_PID=$!
echo "✅ Mock TTS Service started (PID: $TTS_PID)"

# Save PIDs
echo $F2F_PID > f2f.pid
echo $TTS_PID > tts.pid

echo ""
echo "📊 Service Status:"
echo "  F2F Service: http://localhost:8080 (PID: $F2F_PID)"
echo "  TTS Service: http://localhost:8081 (PID: $TTS_PID)"
echo ""
echo "📝 Logs:"
echo "  F2F: tail -f mock_services/f2f.log"
echo "  TTS: tail -f mock_services/tts.log"
echo ""
echo "🛑 To stop services: ./stop_mocks.sh"
