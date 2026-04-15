# session.py

from config import CATEGORIES

class Session:
    def __init__(self):
        self.reset()

    def reset(self):
        self.category       = None    # "books" / "medicine" / "clothing" / "grocery"
        self.last_query     = None    # "boAt earphones under 1000"
        self.last_results   = []      # list of product dicts from search_engine
        self.last_sellers   = []      # list of seller dicts for a chosen product
        self.focused_product = None   # the product user asked detail on
        self.cart           = []      # list of added items
        self.state          = "idle"  # current conversation state

    # ── state helpers ──────────────────────────────────────

    def set_category(self, cat_key: str):
        self.category = cat_key
        self.state = "awaiting_query"

    def set_results(self, query: str, results: list):
        self.last_query   = query
        self.last_results = results
        self.state        = "showing_results"

    def set_sellers(self, product: dict, sellers: list):
        self.focused_product = product
        self.last_sellers    = sellers
        self.state           = "showing_sellers"

    def clear_category(self):
        self.category        = None
        self.last_query      = None
        self.last_results    = []
        self.last_sellers    = []
        self.focused_product = None
        self.state           = "idle"

    # ── cart helpers ───────────────────────────────────────

    def add_to_cart(self, product: dict, seller: dict = None):
        entry = {
            "title":    product.get("full_title") or product.get("title"),
            "platform": seller["name"]  if seller else product["source"],
            "price":    seller["price"] if seller else product["price"],
            "link":     seller["link"]  if seller else product["link"],
            "category": self.category,
        }
        self.cart.append(entry)
        return entry

    def remove_from_cart(self, index: int) -> bool:
        if 0 <= index < len(self.cart):
            self.cart.pop(index)
            return True
        return False

    def cart_summary(self) -> str:
        if not self.cart:
            return "Your cart is empty."
        lines = [f"You have {len(self.cart)} item{'s' if len(self.cart)>1 else ''} in your cart."]
        total = 0
        for i, item in enumerate(self.cart, 1):
            lines.append(f"Item {i}: {item['title']}, from {item['platform']}, at {item['price']}.")
            try:
                total += float(item['price'].replace('₹','').replace(',',''))
            except:
                pass
        if total:
            lines.append(f"Estimated total: ₹{total:,.0f}.")
        return " ".join(lines)

    def checkout_summary(self) -> str:
        if not self.cart:
            return "Your cart is empty. Nothing to checkout."
        summary = self.cart_summary()
        self.cart = []
        self.state = "idle"
        return "Order placed successfully! " + summary + " Thank you for shopping with Nova. Say Books, Medicine, Clothing, or Grocery to continue shopping."

    # ── getters ────────────────────────────────────────────

    def get_product_by_index(self, index: int) -> dict | None:
        if 0 <= index < len(self.last_results):
            return self.last_results[index]
        return None

    def get_seller_by_index(self, index: int) -> dict | None:
        if 0 <= index < len(self.last_sellers):
            return self.last_sellers[index]
        return None

    def get_category_label(self) -> str:
        from config import CATEGORIES
        if self.category and self.category in CATEGORIES:
            return CATEGORIES[self.category]["label"]
        return ""

    def is_idle(self)            -> bool: return self.state == "idle"
    def is_awaiting_query(self)  -> bool: return self.state == "awaiting_query"
    def is_showing_results(self) -> bool: return self.state == "showing_results"
    def is_showing_sellers(self) -> bool: return self.state == "showing_sellers"


# Single global session instance used across all modules
session = Session()
