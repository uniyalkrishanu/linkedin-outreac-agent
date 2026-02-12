# Installation Guide

## Windows

1. **Install Ollama**
   - Go to: https://ollama.com/download
   - Download and run installer
   
2. **Run the app**
   - Double-click `START.bat`
   - Choose option 1 (OPEN - free)
   - App opens at http://localhost:8501

---

## Mac

1. **Install Ollama**
   ```
   curl -fsSL https://ollama.com/install.sh | sh
   ```

2. **Install dependencies**
   ```
   pip3 install streamlit openai pyyaml ollama requests
   ```

3. **Start Ollama** (keep open)
   ```
   ollama serve
   ```

4. **Run the app** (new terminal)
   ```
   streamlit run app.py
   ```

5. Open http://localhost:8501

---

## Requirements

- Windows 10/11 or Mac
- 8GB RAM minimum

---

## Troubleshooting

| Problem | Solution |
|---------|----------|
| App won't start | Make sure Ollama is running |
| Slow response | Normal - AI takes 10-30 seconds |

---

## Support

Thinker Media Group
