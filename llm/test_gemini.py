
import os

from dotenv import load_dotenv
from google import genai

# Load environment variables
load_dotenv()

# Get API credentials
api_key = os.getenv("GEMINI_API_KEY")
model_name = os.getenv("GEMINI_MODEL")

if not api_key:
    raise ValueError("GEMINI_API_KEY not found in .env")

if not model_name:
    raise ValueError("GEMINI_MODEL not found in .env")

# Initialize Gemini client
client = genai.Client(api_key=api_key)

# Send a simple request
response = client.models.generate_content(
    model=model_name,
    contents="Explain tool calling in AI in two sentences."
)

# Display response
print("\nBHASHASETU - GEMINI CONNECTION TEST")
print("=" * 45)
print(response.text)
