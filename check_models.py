import os
from google import genai
from dotenv import load_dotenv

load_dotenv()
api_key = os.getenv("GOOGLE_API_KEY") or os.getenv("GEMINI_API_KEY")
client = genai.Client(api_key=api_key)

models_to_try = [
    "gemini-flash-latest",
    "gemini-3.5-flash",
    "gemini-3.6-flash"
]

for m in models_to_try:
    try:
        response = client.models.generate_content(
            model=m,
            contents="Hello"
        )
        print(f"{m} works")
    except Exception as e:
        print(f"Error {m}: {e}")
