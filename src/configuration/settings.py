from dotenv import load_dotenv
import os
from src.prompt import get_active_prompt

"""
Loads the .env file from the root dorectory into the environemnt 
so python can access the values using os.getenv()
"""
load_dotenv()  # Looks for .env in the root directory

DB_NAME = os.getenv("DB_NAME")
DB_USER = os.getenv("DB_USER")
DB_PASSWORD = os.getenv("DB_PASSWORD")
# Optional 2nd argument is defualt fallback if variable isn't found in .env
DB_HOST = os.getenv("DB_HOST", "localhost")
DB_PORT = os.getenv("DB_PORT", "5432")

# GCS and Gemini settings
GCP_PROJECT_ID = os.getenv("GCP_PROJECT_ID")
GCP_LOCATION = os.getenv("GCP_LOCATION")
GEMINI_MODEL_NAME = os.getenv("GEMINI_MODEL_NAME")

# Prompt Configuration
DEFAULT_PROMPT_TYPE = (
    "professional"  # Change this to switch prompts: "detailed", "basic", "experimental"
)
