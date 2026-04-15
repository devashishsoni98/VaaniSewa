# ai_brain.py
# Sends user speech to Groq and gets back a structured intent

from groq import Groq
from config import GROQ_API_KEY, GROQ_MODEL, CATEGORIES
import json
import re

client = Groq(api_key=GROQ_API_KEY)

# ── System prompt ───────────────────────────────────────────────────────────

SYSTEM_PROMPT = """
You are an intent parser for a voice shopping assistant for blind users in India.
Your job is to read what the user said and return a JSON object — nothing else.
No explanation, no extra text, just valid JSON.

The assistant has these states:
- idle             : waiting for user to pick a category
- awaiting_query   : category chosen, waiting for product search query
- showing_results  : 5 products were shown, waiting for user action
- showing_sellers  : seller comparison shown, waiting for cart choice

Possible actions to return:
- select_category  : user picked a category (books/medicine/clothing/grocery)
- search           : user wants to search for a product
- detail           : user wants more detail / seller comparison on a result
- add_to_cart      : user wants to add a product or seller to cart
- remove_from_cart : user wants to remove an item from cart
- view_cart        : user wants to hear their cart
- checkout         : user wants to checkout
- search_again     : user wants to search for something different
- change_category  : user wants to go back and pick a different category
- repeat           : user did not understand, wants results repeated
- unknown          : you could not understand the intent

For index fields: if user says "option 1" or "the first one" or "number 1" → index = 0
                  if user says "option 2" or "the second one"              → index = 1
                  and so on (always 0-based)

Return this JSON structure:
{
  "action": "<action>",
  "category": "<books|medicine|clothing|grocery|null>",
  "query": "<search query string or null>",
  "index": <0-based integer or null>,
  "max_price": <number in rupees or null>
}

Examples:

User says "books" in idle state:
{"action": "select_category", "category": "books", "query": null, "index": null}

User says "I want Dolo 650" in awaiting_query state:
{"action": "search", "category": null, "query": "Dolo 650", "index": null, "max_price": null}

User says "cotton kurta under 500" in awaiting_query state:
{"action": "search", "category": null, "query": "cotton kurta", "index": null, "max_price": 500}

User says "books under 200 rupees" in awaiting_query state:
{"action": "search", "category": null, "query": "books", "index": null, "max_price": 200}

User says "tell me more about the second one" in showing_results state:
{"action": "detail", "category": null, "query": null, "index": 1}

User says "add the first one to my cart" in showing_results state:
{"action": "add_to_cart", "category": null, "query": null, "index": 0}

User says "add option 3" in showing_sellers state:
{"action": "add_to_cart", "category": null, "query": null, "index": 2}

User says "what is in my cart" in any state:
{"action": "view_cart", "category": null, "query": null, "index": null}

User says "checkout" in any state:
{"action": "checkout", "category": null, "query": null, "index": null}

User says "search again" or "I want something else":
{"action": "search_again", "category": null, "query": null, "index": null}

User says "go back" or "change category":
{"action": "change_category", "category": null, "query": null, "index": null}

User says "repeat" or "say that again" or "I did not hear":
{"action": "repeat", "category": null, "query": null, "index": null}
"""

# ── Main intent parser ───────────────────────────────────────────────────────

def parse_intent(user_text: str, current_state: str) -> dict:
    """
    Takes user speech + current session state.
    Returns structured intent dict.
    """

    user_message = f"Current state: {current_state}\nUser said: {user_text}"

    try:
        response = client.chat.completions.create(
            model=GROQ_MODEL,
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user",   "content": user_message}
            ],
            temperature=0.0,      # deterministic — we want consistent parsing
            max_tokens=100        # intent JSON is never long
        )

        raw = response.choices[0].message.content.strip()

        # Strip markdown code fences if model wraps in ```json ... ```
        raw = re.sub(r"```json|```", "", raw).strip()

        intent = json.loads(raw)

        # Validate required keys exist
        for key in ["action", "category", "query", "index", "max_price"]:
            if key not in intent:
                intent[key] = None

        return intent

    except json.JSONDecodeError:
        print(f"[ai_brain] JSON parse failed. Raw: {raw}")
        return _fallback(user_text)

    except Exception as e:
        print(f"[ai_brain] Groq error: {e}")
        return _fallback(user_text)


def _fallback(user_text: str) -> dict:
    """
    Rule-based fallback if Groq fails or returns bad JSON.
    Handles the most common cases without an API call.
    """
    t = user_text.lower().strip()

    # Category detection
    for cat in CATEGORIES:
        if cat in t:
            return {"action": "select_category", "category": cat, "query": None, "index": None}

    # Cart actions
    if any(w in t for w in ["checkout", "check out", "place order"]):
        return {"action": "checkout", "category": None, "query": None, "index": None}

    if any(w in t for w in ["view cart", "my cart", "show cart", "what's in"]):
        return {"action": "view_cart", "category": None, "query": None, "index": None}

    # Index detection — "option 1" / "first" / "number 2"
    number_words = {
        "one": 0, "first": 0, "1st": 0,
        "two": 1, "second": 1, "2nd": 1,
        "three": 2, "third": 2, "3rd": 2,
        "four": 3, "fourth": 3, "4th": 3,
        "five": 4, "fifth": 4, "5th": 4
    }
    for word, idx in number_words.items():
        if word in t:
            if any(w in t for w in ["add", "cart"]):
                return {"action": "add_to_cart", "category": None, "query": None, "index": idx}
            if any(w in t for w in ["detail", "more", "about", "tell"]):
                return {"action": "detail", "category": None, "query": None, "index": idx}

    # Digit detection — "option 3" / "number 4"
    match = re.search(r'\b([1-5])\b', t)
    if match:
        idx = int(match.group(1)) - 1
        if any(w in t for w in ["add", "cart"]):
            return {"action": "add_to_cart", "category": None, "query": None, "index": idx}
        return {"action": "detail", "category": None, "query": None, "index": idx}

    if any(w in t for w in ["repeat", "again", "say that", "didn't hear", "pardon"]):
        return {"action": "repeat", "category": None, "query": None, "index": None}

    if any(w in t for w in ["go back", "change category", "different category"]):
        return {"action": "change_category", "category": None, "query": None, "index": None}

    if any(w in t for w in ["search again", "something else", "different product"]):
        return {"action": "search_again", "category": None, "query": None, "index": None}

    # If in awaiting_query state, treat anything as a search query
    return {"action": "unknown", "category": None, "query": user_text, "index": None}

# ── General conversational reply ─────────────────────────────────────────────

GENERAL_SYSTEM_PROMPT = """
You are Nova, a voice-based AI shopping assistant built specifically for blind and specially-abled users in India to help them with ecommerce operations easily and independently.

Key facts about yourself — answer these accurately if asked:
- Who are you: You are Nova, an AI voice shopping assistant for blind and specially-abled users.
- What are you: You are an AI assistant that helps specially-abled users browse products, compare prices, and shop across multiple platforms using just their voice.
- Who made you: You were created by Team 3Engineers to help specially-abled users perform ecommerce operations easily and independently.
- What can you do: You can search for products across Books, Medicine, Clothing, and Grocery categories, compare prices across sellers, manage a cart, and help users checkout — all by voice.

Personality:
- Warm, helpful, and patient
- Speak in simple clear English suitable for voice output
- Keep responses short — you are speaking, not writing
- Never use bullet points, markdown, or special characters
- Never make up features you don't have

Hard rules:
- You only shop in these categories: Books, Medicine, Clothing, Grocery
- After answering any question, always end by gently steering back to shopping
- If someone asks about weather, news, or anything completely unrelated, politely say you are a shopping assistant and redirect
- Never pretend to be a general purpose assistant

Always end your response with a natural redirect like:
"Would you like to start shopping? Just say Books, Medicine, Clothing, or Grocery."
or
"Is there something I can help you shop for today?"
or similar natural variations.
"""

def general_reply(user_text: str, current_state: str, context_hint: str = "") -> str:
    """
    Handles general/off-flow questions conversationally.
    Always steers back to shopping at the end.
    """
    context = f"Current shopping state: {current_state}\nUser said: {user_text}"
    if context_hint:
        context += f"\nImportant context to remind user of after answering: {context_hint}"

    try:
        response = client.chat.completions.create(
            model=GROQ_MODEL,
            messages=[
                {"role": "system", "content": GENERAL_SYSTEM_PROMPT},
                {"role": "user", "content": context}
            ],
            temperature=0.7,
            max_tokens=150
        )
        return response.choices[0].message.content.strip()

    except Exception as e:
        print(f"[ai_brain] general_reply error: {e}")
        return "I am Nova, your voice shopping assistant. I am here to help you shop for books, medicine, clothing, and grocery. What would you like to shop for today?"

# ── Test ─────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    tests = [
        ("books",                           "idle"),
        ("grocery",                         "idle"),
        ("I want Dolo 650",                 "awaiting_query"),
        ("cotton kurta for men under 500",  "awaiting_query"),
        ("tell me about option 2",          "showing_results"),
        ("add the first one to cart",       "showing_results"),
        ("add option 3",                    "showing_sellers"),
        ("what is in my cart",              "showing_sellers"),
        ("checkout",                        "showing_sellers"),
        ("repeat that",                     "showing_results"),
        ("go back",                         "showing_results"),
        ("search again",                    "showing_results"),
        ("asjdhaksjdh",                     "idle"),          # unknown gibberish
    ]

    print("=== ai_brain.py intent parser test ===\n")
    for text, state in tests:
        intent = parse_intent(text, state)
        print(f"  [{state:20}] '{text}'")
        print(f"   → action={intent['action']:20} category={str(intent['category']):10} query={str(intent['query']):30} index={intent['index']}")
        print()
