import sys
import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()
VT_API_KEY = os.environ.get('VT_API_KEY')
GOOGLE_API_KEY = os.environ.get('GOOGLE_API_KEY')

# Add the project root to sys.path so we can import backend.app
ROOT_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

from backend.app import app

# Vercel requires the app variable to be exposed here.
