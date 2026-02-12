#!/bin/bash

echo ""
echo "  ----------------------------------------"
echo ""
echo "      LINKEDIN OUTREACH AGENT"
echo "      by Thinker Media Group"
echo ""
echo "  ----------------------------------------"
echo ""

# Check Ollama
if ! command -v ollama &> /dev/null; then
    echo "  Installing Ollama..."
    curl -fsSL https://ollama.com/install.sh | sh
fi

echo "  Starting Ollama..."
ollama serve &
sleep 3

echo "  Checking AI model..."
if ! ollama list | grep -q "llama3"; then
    echo "  Downloading llama3 model (5-10 min)..."
    ollama pull llama3
fi

echo ""
echo "  Installing dependencies..."
pip3 install streamlit openai pyyaml ollama requests -q 2>/dev/null

echo ""
echo "  ----------------------------------------"
echo ""
echo "      READY!"
echo ""
echo "      App:      http://localhost:8501"
echo "      LinkedIn: https://www.linkedin.com"
echo ""
echo "  ----------------------------------------"
echo ""

sleep 2
open http://localhost:8501 2>/dev/null || xdg-open http://localhost:8501 2>/dev/null

streamlit run app.py --server.port=8501 --server.headless=true
