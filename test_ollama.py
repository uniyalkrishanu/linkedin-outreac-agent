import json
import os
from pathlib import Path

import requests
import yaml


def resolve_model() -> str:
    env_model = (os.environ.get("AI_MODEL") or os.environ.get("OLLAMA_MODEL") or "").strip()
    if env_model:
        return env_model

    config_path = Path("config/config.yaml")
    if config_path.exists():
        with config_path.open("r", encoding="utf-8") as f:
            cfg = yaml.safe_load(f) or {}
        cfg_model = str(cfg.get("model", "")).strip()
        if cfg_model:
            return cfg_model

    return "llama3.1"


def main() -> int:
    base_url = os.environ.get("OLLAMA_BASE_URL", "http://127.0.0.1:11434").rstrip("/")
    model = resolve_model()

    print(f"Using Ollama base URL: {base_url}")
    print(f"Using model: {model}")

    try:
        tags_resp = requests.get(f"{base_url}/api/tags", timeout=5)
        print(f"/api/tags status: {tags_resp.status_code}")
        print("Available models raw response:")
        print(tags_resp.text)
    except requests.RequestException as exc:
        print(f"Connection to Ollama failed: {exc}")
        return 1

    payload = {"model": model, "prompt": "Hello", "stream": False}
    print("\nSending generate request with payload:")
    print(json.dumps(payload, indent=2))

    try:
        gen_resp = requests.post(f"{base_url}/api/generate", json=payload, timeout=60)
    except requests.RequestException as exc:
        print(f"Generate request failed: {exc}")
        return 1

    print(f"\n/api/generate status: {gen_resp.status_code}")
    print("Raw response:")
    print(gen_resp.text)

    return 0 if gen_resp.status_code == 200 else 1


if __name__ == "__main__":
    raise SystemExit(main())
