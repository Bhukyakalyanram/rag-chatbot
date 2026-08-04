"""Test Ollama chat API directly to see what error occurs."""
import urllib.request
import json
import logging
logging.basicConfig(level=logging.DEBUG)

payload = {
    "model": "llama3.2",
    "messages": [{"role": "user", "content": "Say hi in one sentence."}],
    "options": {"temperature": 0.2, "num_predict": 50},
    "stream": False,
}

print("Sending request to Ollama...")
try:
    req = urllib.request.Request(
        "http://127.0.0.1:11434/api/chat",
        data=json.dumps(payload).encode(),
        headers={"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=60) as resp:
        result = json.loads(resp.read().decode())
        print("SUCCESS!")
        print("Response:", result["message"]["content"])
except Exception as e:
    print(f"FAILED: {type(e).__name__}: {e}")
