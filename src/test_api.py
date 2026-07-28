from pathlib import Path 
import os

from dotenv import load_dotenv
from openai import OpenAI

PROJECT_ROOT = Path(__file__).resolve().parent.parent
ENV_FILE=PROJECT_ROOT / ".env"

print("Looking for .env:", ENV_FILE)

load_dotenv(dotenv_path=ENV_FILE, override=True)

api_key = os.getenv("OPENAI_API_KEY")
model = os.getenv("OPENAI_MODEL", "gpt-5-mini")

print("API key found:", bool(api_key))
    
client = OpenAI(
    api_key=api_key,
    timeout=30,
    max_retries=0,
)

print("Sending request...")

response = client.responses.create(
    model=model,
    input="Say exactly: API connection successful."
)

print("Response received:")
print(response.output_text)