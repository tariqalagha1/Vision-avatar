#!/bin/bash
echo "🛑 Stopping Mock AI Services..."

if [ -f f2f.pid ]; then
    F2F_PID=$(cat f2f.pid)
    kill $F2F_PID 2>/dev/null && echo "✅ Stopped F2F Service (PID: $F2F_PID)" || echo "⚠️  F2F Service not running"
    rm f2f.pid
fi

if [ -f tts.pid ]; then
    TTS_PID=$(cat tts.pid)
    kill $TTS_PID 2>/dev/null && echo "✅ Stopped TTS Service (PID: $TTS_PID)" || echo "⚠️  TTS Service not running"
    rm tts.pid
fi

echo "✅ All mock services stopped"
