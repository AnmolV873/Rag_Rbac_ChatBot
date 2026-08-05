from google import genai
from dotenv import load_dotenv
from backend.config import settings

load_dotenv()  # Load environment variables from .env file

client = genai.Client(api_key=settings.GOOGLE_API_KEY)  # Replace with your actual API key

for model in client.models.list():
    print(model.name)