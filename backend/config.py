from dotenv import load_dotenv
import os

# Load environment variables from .env file
load_dotenv()

class Config:
    SECRET_KEY = os.environ.get('SECRET_KEY', 'dev-secret-key')  # Secret key for Flask app
    BASE_DIR = os.path.abspath(os.path.dirname(__file__))
    DATABASE = os.path.join(BASE_DIR, 'database.db')  # <-- Not used once you move to Turso
    UPLOAD_FOLDER = os.path.join(BASE_DIR, 'uploads')
    TRANSLATIONS_FOLDER = os.path.join(BASE_DIR, 'translations')
    TTS_FOLDER = os.path.join(BASE_DIR, 'tts_audio')

    # WorkOS placeholders - Moved to environment variables
    WORKOS_CLIENT_ID = os.environ.get('WORKOS_CLIENT_ID')
    WORKOS_CLIENT_SECRET = os.environ.get('WORKOS_CLIENT_SECRET')
    WORKOS_REDIRECT_URI = os.environ.get('WORKOS_REDIRECT_URI')

    # gTTS / TTS settings
    TTS_MAX_LENGTH = 5000

    # Turso settings - Moved to environment variables
    TURSO_DATABASE_URL = os.environ.get('TURSO_DATABASE_URL')
    TURSO_AUTH_TOKEN = os.environ.get('TURSO_AUTH_TOKEN')

    # workOS API key - Moved to environment variables
    WORKOS_API_KEY = os.environ.get('WORKOS_API_KEY')
