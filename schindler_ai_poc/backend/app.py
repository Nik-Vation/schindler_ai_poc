from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
import requests, subprocess, re
from datetime import datetime

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# --- Basic Chat endpoint (can later integrate Ollama) ---
@app.post("/chat")
async def chat(request: Request):
    data = await request.json()
    user_msg = data.get("message", "").lower()

    # Extract basic product intent
    if "show" in user_msg or "buy" in user_msg or "cheap" in user_msg or "under" in user_msg:
        # Price intent
        price_match = re.search(r"under (\d+)", user_msg)
        max_price = int(price_match.group(1)) if price_match else None

        # Category intent (simple keywords)
        categories = ["electronics", "jewelery", "men", "women"]
        category = None
        for c in categories:
            if c in user_msg:
                category = c

        return {
            "intent": "product_search",
            "filters": {"category": category, "max_price": max_price},
            "response": "Sure, let me find products matching your request."
        }

    # Normal conversation fallback
    return {"intent": "chat", "response": "I'm here to help! Ask me about products or orders."}


@app.get("/products")
def get_products(category: str = None, max_price: float = None):
    res = requests.get("https://fakestoreapi.com/products").json()
    filtered = []
    for p in res:
        if category and category not in p["category"].lower():
            continue
        if max_price and p["price"] > max_price:
            continue
        filtered.append(p)
    return filtered


@app.post("/add-to-cart")
def add_to_cart(item: dict):
    payload = {
        "userId": 1,
        "date": datetime.now().strftime("%Y-%m-%d"),
        "products": [{"productId": item.get("id"), "quantity": 1}],
    }
    resp = requests.post("https://fakestoreapi.com/carts", json=payload)
    return {"status": "success" if resp.status_code in [200, 201] else "error"}


@app.get("/cart")
def get_cart():
    cart = requests.get("https://fakestoreapi.com/carts/user/1").json()
    products = requests.get("https://fakestoreapi.com/products").json()

    cart_items = []
    for c in cart:
        for prod in c["products"]:
            pinfo = next((p for p in products if p["id"] == prod["productId"]), None)
            if pinfo:
                cart_items.append({
                    "title": pinfo["title"],
                    "price": pinfo["price"],
                    "quantity": prod["quantity"],
                    "subtotal": round(pinfo["price"] * prod["quantity"], 2)
                })

    total = round(sum(i["subtotal"] for i in cart_items), 2)
    return {"items": cart_items, "total": total}
