# intent_router.py
# Connects ai_brain + search_engine + session into conversation logic.
# Takes user speech, returns a spoken response string.

from ai_brain import parse_intent, general_reply
from search_engine import search_products, get_sellers, speak_products, speak_sellers
from session import session
from config import CATEGORIES, GREETING, CATEGORY_PROMPT, ASSISTANT_NAME


def route(user_text: str) -> str:
    if any(w in user_text.lower() for w in ["sleep", "stop", "goodbye", "bye nova", "shut down"]):
        return "__SLEEP__"

    intent = parse_intent(user_text, session.state)
    action = intent.get("action")

    print(f"[router] state={session.state} action={action} index={intent.get('index')} query={intent.get('query')}")

    # ── select category ────────────────────────────────────────────────────
    if action == "select_category":
        cat = intent.get("category")
        if cat and cat in CATEGORIES:
            was_shopping = session.state in ["showing_results", "awaiting_query", "showing_sellers"]
            session.set_category(cat)
            label  = CATEGORIES[cat]["label"]
            prompt = CATEGORIES[cat]["prompt"]
            if was_shopping:
                return f"Switching to {label}. {prompt}"
            return f"{label} selected. {prompt}"
        return CATEGORY_PROMPT

    # ── search ─────────────────────────────────────────────────────────────
    if action == "search":
        query = intent.get("query") or user_text
        max_price = intent.get("max_price")

        if not session.category:
            return f"Please choose a category first. {CATEGORY_PROMPT}"

        response = _do_search(query, session.category, max_price)
        return response

    # ── if state is awaiting_query treat anything as search ────────────────
    if session.is_awaiting_query() and action == "unknown":
        max_price = intent.get("max_price")
        response = _do_search(user_text, session.category, max_price)
        return response

    # ── detail — user wants seller comparison on a result ──────────────────
    if action == "detail":
        if not session.is_showing_results():
            return "Please search for a product first."

        idx = intent.get("index")
        if idx is None:
            return "Which option would you like to know more about? Say a number between 1 and 5."

        product = session.get_product_by_index(idx)
        if not product:
            return f"I only have {len(session.last_results)} options. Please say a number between 1 and {len(session.last_results)}. Say repeat to hear them again."

        return _do_detail(product)

    # ── add to cart ────────────────────────────────────────────────────────
    if action == "add_to_cart":
        idx = intent.get("index")

        # Adding from seller comparison screen
        if session.is_showing_sellers():
            # No sellers list — single seller product, add directly
            if not session.last_sellers:
                entry = session.add_to_cart(session.focused_product)
                session.state = "idle"
                total = len(session.cart)
                return (
                    f"Added {entry['title']} from {entry['platform']} "
                    f"at {entry['price']} to your cart. "
                    f"You now have {total} item{'s' if total > 1 else ''} in your cart. "
                    f"Say a category to keep shopping, say view cart to hear your cart, "
                    f"or say checkout to place your order."
                )
            if idx is None:
                return "Which seller would you like? Say a number."
            seller = session.get_seller_by_index(idx)
            if not seller:
                return f"I only have {len(session.last_sellers)} sellers. Please say a number between 1 and {len(session.last_sellers)}."
            entry = session.add_to_cart(session.focused_product, seller)
            session.state = "idle"
            total = len(session.cart)
            return (
                f"Added {entry['title']} from {entry['platform']} "
                f"at {entry['price']} to your cart. "
                f"You now have {total} item{'s' if total > 1 else ''} in your cart. "
                f"Say a category to keep shopping, say view cart to hear your cart, "
                f"or say checkout to place your order."
            )

        # Adding directly from results screen
        if session.is_showing_results():
            if idx is None:
                return "Which option would you like to add? Say a number."
            product = session.get_product_by_index(idx)
            if not product:
                return f"I only have {len(session.last_results)} options. Please say a number between 1 and {len(session.last_results)}. Say repeat to hear them again."
            entry = session.add_to_cart(product)
            session.state = "idle"
            total = len(session.cart)
            return (
                f"Added {entry['title']} from {entry['platform']} "
                f"at {entry['price']} to your cart. "
                f"You now have {total} item{'s' if total > 1 else ''} in your cart. "
                f"Say a category to keep shopping, say view cart to hear your cart, "
                f"or say checkout to place your order."
            )

        return "Please search for a product first."

    # ── view cart ──────────────────────────────────────────────────────────
    if action == "view_cart":
        summary = session.cart_summary()
        if session.cart:
            return summary + " Say Checkout to place your order, or continue shopping."
        return summary

    # ── checkout ───────────────────────────────────────────────────────────
    if action == "checkout":
        if not session.cart:
            return "Your cart is empty. Search for a product to get started."
        if session.state != "confirming_checkout":
            session.state = "confirming_checkout"
            summary = session.cart_summary()
            return f"Ready to place your order. {summary} Say confirm to place the order, or say cancel to go back."
        return CATEGORY_PROMPT
        
    # -- confirm checkout ---------------------------------------------------
    if session.state == "confirming_checkout":
        t = user_text.lower()
        if any(w in t for w in ["confirm", "yes", "place", "okay", "ok", "proceed"]):
            return session.checkout_summary()
        if any(w in t for w in ["cancel", "no", "go back", "stop"]):
            session.state = "idle"
            return "Order cancelled. " + session.cart_summary() + " Say checkout when you are ready."
        
        return "Say confirm to place the order, or say cancel to go back."

    # ── remove from cart ───────────────────────────────────────────────────
    if action == "remove_from_cart":
        idx = intent.get("index")
        if idx is None:
            return "Which item would you like to remove? Say a number."
        removed = session.remove_from_cart(idx)
        if removed:
            return f"Item {idx + 1} removed. " + session.cart_summary()
        return f"I could not find item {idx + 1} in your cart."

    # ── repeat ─────────────────────────────────────────────────────────────
    if action == "repeat":
        if session.is_showing_results() and session.last_results:
            return speak_products(session.last_results)
        if session.is_showing_sellers() and session.last_sellers:
            return speak_sellers(session.last_sellers, session.focused_product.get("full_title", ""))
        if session.is_awaiting_query():
            return CATEGORIES[session.category]["prompt"]
        return GREETING

    # ── search again ───────────────────────────────────────────────────────
    if action == "search_again":
        if session.category:
            session.state = "awaiting_query"
            return CATEGORIES[session.category]["prompt"]
        return CATEGORY_PROMPT
        
    # -- search cheaper -----------------------------------------------------
    if any(w in user_text.lower() for w in ["cheaper", "less expensive", "lower price", "budget", "affordable", "cheaper options"]):
        if session.last_query and session.category:
            # Extract price from current results minimum and halve it as a ceiling
            if session.last_results:
                min_price = min(p["extracted_price"] for p in session.last_results if p["extracted_price"])
                new_max = min_price * 0.9 if min_price else None
                return _do_search(session.last_query, session.category, new_max)
        return "Please search for a product first."

    # ── change category ────────────────────────────────────────────────────
    if action == "change_category":
        session.clear_category()
        return CATEGORY_PROMPT

    # -- unknown / fallback -------------------------------------------------
    # Catch checkout/cart keywords regardless of state or intent parse result
    t = user_text.lower()
    if any(w in t for w in ["checkout", "check out", "place order"]):
        if not session.cart:
            return "Your cart is empty. Search for a product to get started."
        if session.state != "confirming_checkout":
            session.state = "confirming_checkout"
            summary = session.cart_summary()
            return f"Ready to place your order. {summary} Say confirm to place the order, or say cancel to go back."

    if any(w in t for w in ["my cart", "view cart", "show cart"]):
        summary = session.cart_summary()
        return summary + " Say Checkout to place your order, or continue shopping." if session.cart else summary

    if session.is_idle() and action != "unknown":
        return CATEGORY_PROMPT

    if session.is_awaiting_query():
        # Treat as search query even if intent unclear
        return _do_search(user_text, session.category)

    # Unknown + not in awaiting_query = treat as general conversation
    print(f"[router] Falling back to general reply for: '{user_text}'")
    return general_reply(user_text, session.state, _context_hint())


# ── Helpers ────────────────────────────────────────────────────────────────

def _do_search(query: str, category_key: str, max_price: float = None) -> str:
    """Run search, store in session, return spoken response."""
    print(f"[router] searching: '{query}' in category '{category_key}' max_price={max_price}")
    products = search_products(query, category_key, max_price)

    
    if not products and max_price:
        print(f"[router] no results under {max_price}, retrying without price filter")
        products = search_products(query, category_key)
        if products:
            session.set_results(query, products)
            return (
                f"I couldn't find anything under {int(max_price)} rupees. "
                f"Here are the closest options I found. "
                + speak_products(products)
            )

    if not products:
        return (
            f"Sorry, I could not find any results for {query}. "
            f"Please try a different search."
        )

    session.set_results(query, products)
    return speak_products(products)


def _do_detail(product: dict) -> str:
    """Fetch sellers for a product, store in session, return spoken response."""
    if not product.get("multiple_sources") or not product.get("page_token"):
        # Only one seller — add directly
        session.set_sellers(product, [])
        return (
            f"{product['title']} is available on {product['source']} "
            f"at {product['price']}. "
            f"{'Free delivery. ' if product.get('delivery') and 'free' in product['delivery'].lower() else ''}"
            f"Say Add to Cart to add this, or say a different number to check another option."
        )

    sellers, about = get_sellers(product["page_token"])

    if not sellers:
        session.set_sellers(product, [])
        return (
            f"{product['title']} on {product['source']} at {product['price']}. "
            f"Say Add to Cart to add this item."
        )

    session.set_sellers(product, sellers)
    response = speak_sellers(sellers, product["full_title"])

    # Append first about line if available
    if about and isinstance(about[0], str):
        response += f" About this product: {about[0]}"

    return response


def _context_hint() -> str:
    """Returns a helpful prompt based on current state."""
    if session.is_showing_results():
        return "Say a number for details, add option and a number to add to cart, or say search again."
    if session.is_showing_sellers():
        return "Say a number to add that seller to cart."
    if session.is_awaiting_query():
        return CATEGORIES[session.category]["prompt"]
    return CATEGORY_PROMPT


# ── Test ───────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    print("=== intent_router.py conversation test ===")
    print("(No API calls for category/cart actions — only search triggers SerpAPI)\n")

    def turn(user_says: str):
        print(f"You  : {user_says}")
        response = route(user_says)
        print(f"Nova : {response}")
        print(f"      [state={session.state}  cart={len(session.cart)} items]\n")

    # Simulate a full conversation — no search calls yet
    turn("hello")                          # unknown → category prompt
    turn("books")                          # select category
    turn("go back")                        # change category
    turn("medicine")                       # select category
    turn("repeat")                         # repeat prompt
    turn("what is in my cart")             # empty cart
    turn("checkout")                       # empty cart checkout

    print("-" * 60)
    print("Now testing with a real search (uses 1-2 SerpAPI calls)")
    print("-" * 60 + "\n")

    # Reset session cleanly before second block
    session.reset()

    turn("books")                          # select category from idle
    turn("Atomic Habits")                  # triggers real search
    turn("tell me about option 1")         # triggers real seller fetch
    turn("add option 1 to cart")           # add from sellers
    turn("what is in my cart")             # view cart
    turn("checkout")                       # checkout
