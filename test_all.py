# test_all.py
# Tests search_engine across all 4 categories using session
# Uses exactly 2 API calls total — one search + one seller fetch

from search_engine import search_products, get_sellers, speak_products, speak_sellers
from session import session
from config import CATEGORIES

def test_category(category_key: str, query: str):
    print(f"\n{'='*60}")
    print(f"CATEGORY : {CATEGORIES[category_key]['label']}")
    print(f"QUERY    : {query}")
    print('='*60)

    # Set category in session
    session.set_category(category_key)

    # Search
    products = search_products(query, category_key)

    if not products:
        print("No results returned.")
        return None

    # Store in session
    session.set_results(query, products)

    # Print raw results
    print(f"\n--- Raw results ({len(products)}) ---")
    for p in products:
        rating   = f"★{p['rating']}" if p.get('rating') else "no rating"
        delivery = "free delivery" if p.get('delivery') and "free" in p['delivery'].lower() else ""
        print(f"  {p['source']:20} {p['price']:10} {rating:8} {delivery:15} {p['title']}")

    # Print spoken output
    print(f"\n--- Spoken output ---")
    print(speak_products(products))

    # Return first multi-source product for seller test
    return next((p for p in products if p["multiple_sources"] and p["page_token"]), None)


def test_sellers(product: dict):
    if not product:
        print("\n(No multi-source product found for seller test)")
        return

    print(f"\n--- Seller comparison for: {product['title']} ---")
    sellers, about = get_sellers(product["page_token"])

    if not sellers:
        print("No sellers returned.")
        return

    session.set_sellers(product, sellers)

    for s in sellers:
        tag      = f"[{s['tag']}]" if s.get('tag') else ""
        shipping = "FREE ship" if s.get('shipping') == 'Free' else ""
        print(f"  {s['name']:20} {s['price']:10} {shipping:12} {tag}")

    print(f"\n--- Spoken seller comparison ---")
    print(speak_sellers(sellers, product["full_title"]))

    if about:
        print(f"\n--- About the product ---")
        for point in about[:3]:
            print(f"  • {point}")


def test_session_cart():
    print(f"\n{'='*60}")
    print("SESSION + CART TEST")
    print('='*60)

    # Simulate adding items from last_results
    if session.last_results:
        product = session.last_results[0]
        seller  = session.last_sellers[0] if session.last_sellers else None
        entry   = session.add_to_cart(product, seller)
        print(f"Added to cart: {entry['title']} | {entry['platform']} | {entry['price']}")

    print(f"\nCart summary:")
    print(session.cart_summary())

    print(f"\nSession state : {session.state}")
    print(f"Category      : {session.get_category_label()}")
    print(f"Last query    : {session.last_query}")
    print(f"Results count : {len(session.last_results)}")
    print(f"Sellers count : {len(session.last_sellers)}")


# ── Run tests ──────────────────────────────────────────────
if __name__ == "__main__":

    # Test 1: Books (1 API call)
    multi_source = test_category("books", "Atomic Habits")
    test_sellers(multi_source)   # (1 API call if multi_source found)

    # Comment these out to save quota — uncomment one at a time later
    # test_category("medicine",  "Dolo 650")
    # test_category("clothing",  "cotton kurta men")
    # test_category("grocery",   "tata salt 1kg")

    # Test session + cart
    test_session_cart()

    print(f"\n{'='*60}")
    print("All tests done.")
    print(f"{'='*60}")