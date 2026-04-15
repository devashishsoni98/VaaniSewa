import os
# config.py
GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
SERP_API_KEY = os.getenv("SERP_API_KEY", "")

CATEGORIES = {
    "books": {
        "label": "Books",
        "query_suffix": "book",
        "prompt": "What book are you looking for?",
        "noise_filter": [
            "combo", "set", "workbook", "audiobook", "summary",
            "hindi", "gujarati", "marathi", "assamese", "punjabi",
            "oriya", "tamil", "telugu", "kannada", "bengali",
            "malayalam", "espanol", "habitos", "kid-friendly"
        ]
    },
    "medicine": {
        "label": "Medicine",
        "query_suffix": "medicine",
        "prompt": "Which medicine or health product are you looking for?",
        "noise_filter": [
            "book", "guide", "course", "dummy", "model", "toy"
        ]
    },
    "clothing": {
        "label": "Clothing",
        "query_suffix": "clothing",
        "prompt": "What clothing item are you looking for?",
        "noise_filter": [
            "dummy", "display", "mannequin", "hanger", "book"
        ]
    },
    "grocery": {
        "label": "Grocery",
        "query_suffix": "",
        "prompt": "What grocery or daily essential are you looking for?",
        "noise_filter": [
            "book", "guide", "course", "dummy", "toy", "decoration"
        ]
    }
}

# Wake word trigger phrase
WAKE_WORD = "hey nova"

# How many results to fetch and speak
MAX_RESULTS = 3

# Groq model
GROQ_MODEL = "llama-3.3-70b-versatile"

# TTS engine path (update when on Pi)
PIPER_MODEL = "en_US-amy-medium"

# Assistant name
ASSISTANT_NAME = "Nova"

# Greeting spoken on startup
GREETING = (
    "Hello! I am Nova, your voice shopping assistant. "
    "Please say Books, Medicine, Clothing, or Grocery to get started."
)

# Category selection prompt
CATEGORY_PROMPT = (
    "Please choose a category. Say Books, Medicine, Clothing, or Grocery."
)
