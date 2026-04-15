# search_engine.py

from serpapi import GoogleSearch
from config import SERP_API_KEY, CATEGORIES, MAX_RESULTS


def _is_clean(title: str, noise_filter: list) -> bool:
    t = title.lower()
    return not any(kw in t for kw in noise_filter)


def _shorten_title(title: str, max_words: int = 7) -> str:
    words = title.split()
    return " ".join(words[:max_words]) + ("..." if len(words) > max_words else "")


def _dedupe_by_source(products: list) -> list:
    seen = {}
    for p in products:
        key = p["source"].lower().strip()
        if key not in seen:
            seen[key] = p
    return list(seen.values())


def search_products(query: str, category_key: str, max_price: float = None) -> list:
    """
    Search Google Shopping for a query within a category.
    Returns clean, deduped, sorted list of products.
    """
    cat         = CATEGORIES.get(category_key, {})
    suffix      = cat.get("query_suffix", "")
    noise       = cat.get("noise_filter", [])
    full_query  = f"{query} {suffix}".strip()

    params = {
        "engine": "google_shopping",
        "q":      full_query,
        "api_key": SERP_API_KEY,
        "gl":     "in",
        "hl":     "en",
        "num":    20
    }

    try:
        raw = GoogleSearch(params).get_dict().get("shopping_results", [])
    except Exception as e:
        print(f"[search_engine] error: {e}")
        return []

    products = []
    for item in raw:
        title = item.get("title", "")
        if not _is_clean(title, noise):
            continue
        products.append({
            "title":            _shorten_title(title),
            "full_title":       title,
            "price":            item.get("price", "N/A"),
            "extracted_price":  item.get("extracted_price", 0),
            "source":           item.get("source", "Unknown"),
            "rating":           item.get("rating"),
            "reviews":          item.get("reviews"),
            "delivery":         item.get("delivery", ""),
            "link":             item.get("link") or item.get("product_link", ""),
            "multiple_sources": item.get("multiple_sources", False),
            "page_token":       item.get("immersive_product_page_token"),
        })

    products.sort(key=lambda x: x["extracted_price"] or 9999)
    products = _dedupe_by_source(products)

    # Apply price filter if given
    if max_price:
        products = [p for p in products if p["extracted_price"] and p["extracted_price"] <= max_price]

    return products[:3]


def get_sellers(page_token: str) -> tuple[list, list]:
    """
    Fetch all sellers for a specific product using its page token.
    Returns (sellers, about_the_product).
    """
    if not page_token:
        return [], []

    try:
        data = GoogleSearch({
            "engine":     "google_immersive_product",
            "page_token": page_token,
            "api_key":    SERP_API_KEY,
        }).get_dict()
    except Exception as e:
        print(f"[get_sellers] error: {e}")
        return [], []

    pr    = data.get("product_results", {})
    raw   = pr.get("stores", [])
    raw_about = pr.get("about_the_product", [])
    if isinstance(raw_about, dict):
        raw_about = list(raw_about.values())

    about = []
    for item in raw_about:
        if isinstance(item, str):
            about.append(item)
        elif isinstance(item, list):
            # It's a specs list — extract key fields only
            useful = ["Author Name", "Main Genre", "Subgenre", "Page Count", "Book Language"]
            for spec in item:
                if isinstance(spec, dict) and spec.get("title") in useful:
                    about.append(f"{spec['title']}: {spec['value']}")

    seen = {}
    for s in raw:
        name  = s.get("name", "Unknown")
        price = s.get("extracted_price", 0)
        key   = name.lower().strip()
        if key not in seen or price < seen[key]["extracted_price"]:
            seen[key] = {
                "name":            name,
                "price":           s.get("price", "N/A"),
                "extracted_price": price,
                "shipping":        s.get("shipping", ""),
                "link":            s.get("link", ""),
                "rating":          s.get("rating"),
                "reviews":         s.get("reviews"),
                "tag":             s.get("tag", ""),
                "details":         s.get("details_and_offers", []),
            }

    sellers = sorted(seen.values(), key=lambda x: x["extracted_price"] or 9999)
    return sellers, about


def speak_products(products: list) -> str:
    if not products:
        return "Sorry, I could not find any results for that. Please try again."

    lines = [f"I found {len(products)} options."]
    for i, p in enumerate(products, 1):
        line = f"Option {i}: {p['title']}, on {p['source']}, at {p['price']}."
        if p.get("delivery") and "free" in p["delivery"].lower():
            line += " Free delivery."
        if p.get("rating"):
            line += f" Rated {p['rating']} stars."
        lines.append(line)

    lines.append(
        "Say a number to hear more detail, say add option and a number to add to cart, "
        "or say search again to try a different product."
    )
    return " ".join(lines)


def speak_sellers(sellers: list, product_title: str) -> str:
    if not sellers:
        return "I could not find multiple sellers for this product."

    lines = [f"Here are the prices for {_shorten_title(product_title, 5)} across platforms."]
    for i, s in enumerate(sellers, 1):
        line = f"Option {i}: {s['name']}, at {s['price']}."
        if s.get("shipping") == "Free" or any(
            "free delivery" in d.lower() for d in s.get("details", [])
        ):
            line += " Free delivery."
        if s.get("tag"):
            line += f" {s['tag']}."
        lines.append(line)

    lines.append("Which seller would you like to add to your cart?")
    return " ".join(lines)
