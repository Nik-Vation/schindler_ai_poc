import streamlit as st
import requests
import re
import uuid
from datetime import datetime

st.set_page_config(page_title="Schindler AI Store", layout="wide")

# -------------------- SESSION --------------------
if "chat_history" not in st.session_state:
    st.session_state.chat_history = []

if "products" not in st.session_state:
    st.session_state.products = []

if "cart" not in st.session_state:
    st.session_state.cart = {}

# Checkout conversation states
if "checkout_step" not in st.session_state:
    st.session_state.checkout_step = None

if "checkout_data" not in st.session_state:
    st.session_state.checkout_data = {}


# -------------------- API CALLS --------------------
@st.cache_data(show_spinner=False)
def fetch_products():
    res = requests.get("https://fakestoreapi.com/products")
    res.raise_for_status()
    return res.json()


# -------------------- NORMALIZATION --------------------
def normalize_query(query: str) -> str:
    q = query.lower().strip().replace(" ", "")
    mappings = {
        "menclothing": "men's clothing",
        "menswear": "men's clothing",
        "womenclothing": "women's clothing",
        "womenswear": "women's clothing",
        "jewel": "jewelery",
        "jewellery": "jewelery",
        "electronics": "electronics",
        "electronic": "electronics",
    }
    for key, val in mappings.items():
        if key in q:
            return val
    return query


# -------------------- SEARCH PRODUCTS --------------------
def search_products(query: str):
    query = normalize_query(query)
    all_products = fetch_products()
    q_lower = query.lower()

    price_limit = None
    match = re.search(r"(under|below|less than)\s*(\d+)", q_lower)
    if match:
        price_limit = float(match.group(2))

    synonyms = {
        "jacket": "men's clothing",
        "shirt": "men's clothing",
        "tshirt": "men's clothing",
        "saree": "women's clothing",
        "dress": "women's clothing",
        "ring": "jewelery",
        "necklace": "jewelery",
        "earring": "jewelery",
        "mobile": "electronics",
        "laptop": "electronics",
        "camera": "electronics",
    }
    for key, val in synonyms.items():
        if key in q_lower:
            q_lower = val

    filtered = [
        p for p in all_products
        if q_lower in p["title"].lower()
        or q_lower in p["category"].lower()
        or q_lower in p["description"].lower()
    ]

    if price_limit:
        filtered = [p for p in filtered if p["price"] <= price_limit]
        if not filtered:
            filtered = [p for p in all_products if p["price"] <= price_limit]

    return filtered


# -------------------- CART HANDLERS --------------------
def add_to_cart(product):
    pid = product["id"]
    if pid in st.session_state.cart:
        st.session_state.cart[pid]["quantity"] += 1
    else:
        st.session_state.cart[pid] = {
            "title": product["title"],
            "price": product["price"],
            "image": product["image"],
            "quantity": 1,
        }


def increment(pid):
    if pid in st.session_state.cart:
        st.session_state.cart[pid]["quantity"] += 1


def decrement(pid):
    if pid in st.session_state.cart:
        if st.session_state.cart[pid]["quantity"] > 1:
            st.session_state.cart[pid]["quantity"] -= 1
        else:
            st.session_state.cart.pop(pid, None)


def delete_item(pid):
    st.session_state.cart.pop(pid, None)


def clear_cart():
    st.session_state.cart = {}


# -------------------- CHECKOUT INSIDE CHAT --------------------
def start_checkout():
    st.session_state.checkout_step = "name"
    st.session_state.checkout_data = {}
    st.session_state.chat_history.append(
        {"role": "assistant", "text": "Sure! Let's start your checkout.\n\n👉 What is your **full name**?"}
    )


def handle_checkout_reply(user_msg):
    step = st.session_state.checkout_step
    data = st.session_state.checkout_data

    if step == "name":
        data["name"] = user_msg
        st.session_state.checkout_step = "phone"
        return "Got it! 📞 Please enter your **phone number**."

    elif step == "phone":
        data["phone"] = user_msg
        st.session_state.checkout_step = "address"
        return "Great! 🏠 Please enter your **full address**."

    elif step == "address":
        data["address"] = user_msg
        st.session_state.checkout_step = "pincode"
        return "Thanks! 📮 Enter your **pincode**."

    elif step == "pincode":
        data["pincode"] = user_msg
        st.session_state.checkout_step = "payment"
        return "Almost done! 💳 Choose a payment method:\n- **COD**\n- **UPI**\n- **Card**"

    elif step == "payment":
        data["payment"] = user_msg.upper()

        # Generate order summary
        order_id = "ORD-" + str(uuid.uuid4())[:8]
        total = sum(i["price"] * i["quantity"] for i in st.session_state.cart.values())

        summary = f"""
### 🎉 Order Confirmed!

**Order ID:** {order_id}  
**Customer:** {data['name']}  
**Phone:** {data['phone']}  
**Address:** {data['address']}  
**Pincode:** {data['pincode']}  
**Payment:** {data['payment']}  

---

### 🛒 Items:
"""

        for pid, item in st.session_state.cart.items():
            summary += f"- {item['title']} × {item['quantity']} — ₹{item['price'] * item['quantity']}\n"

        summary += f"\n### 💰 Total Amount: **₹{total:.2f}**\n"
        summary += "\nYour order will be delivered in **3–5 days**! 🚚✨"

        clear_cart()
        st.session_state.checkout_step = None
        return summary

    return None


# -------------------- STYLES --------------------
st.markdown("""
<style>
.small-card {
    border: 1px solid #ddd;
    border-radius: 10px;
    padding: 10px;
    text-align: center;
    height: 320px;
    background: #ffffff;
    box-shadow: 0px 1px 5px rgba(0,0,0,0.1);
}
.product-img {
    width: 100px;
    height: 100px;
    object-fit: contain;
}
</style>
""", unsafe_allow_html=True)


# -------------------- SIDEBAR CART --------------------
with st.sidebar:
    st.markdown("## 🛒 Your Cart")
    cart = st.session_state.cart

    if not cart:
        st.info("Cart is empty.")
    else:
        total = 0
        for pid, item in cart.items():
            cols = st.columns([1, 3, 1])
            with cols[0]:
                st.image(item["image"], width=60)
            with cols[1]:
                st.markdown(f"**{item['title'][:30]}**")
                st.caption(f"₹ {item['price']}")
                st.markdown(f"Qty: {item['quantity']}")
            with cols[2]:
                if st.button("➕", key=f"plus_{pid}"):
                    increment(pid)
                    st.rerun()
                if st.button("➖", key=f"minus_{pid}"):
                    decrement(pid)
                    st.rerun()
                if st.button("🗑️", key=f"delete_{pid}"):
                    delete_item(pid)
                    st.rerun()
            total += item["price"] * item["quantity"]

        st.divider()
        st.markdown(f"### Total: ₹ {total:.2f}")

        if st.button("Checkout 🧾"):
            start_checkout()
            st.rerun()


# -------------------- HEADER --------------------
st.markdown("<h2 style='text-align:center;'>💬 Schindler AI — Smart Ecommerce Chat</h2>", unsafe_allow_html=True)


# -------------------- CHAT HISTORY --------------------
for chat in st.session_state.chat_history:
    st.chat_message(chat["role"]).markdown(chat["text"])


# -------------------- CHAT HANDLER --------------------
if user_query := st.chat_input("Chat with your AI shopping assistant..."):
    st.session_state.chat_history.append({"role": "user", "text": user_query})

    # If in checkout flow, handle conversational steps
    if st.session_state.checkout_step:
        reply = handle_checkout_reply(user_query)
        if reply:
            st.session_state.chat_history.append({"role": "assistant", "text": reply})
        st.rerun()

    # Detect checkout keyword
    if "checkout" in user_query.lower():
        start_checkout()
        st.rerun()

    # Normal product search
    products = search_products(user_query)
    st.session_state.products = products

    if products:
        st.session_state.chat_history.append(
            {"role": "assistant", "text": f"Found **{len(products)}** products:"}
        )
    else:
        st.session_state.chat_history.append(
            {"role": "assistant", "text": "No products found 😕"}
        )

    st.rerun()


# -------------------- PRODUCT GRID --------------------
if st.session_state.products:
    st.markdown("### 🛍️ Product Results")
    products = st.session_state.products

    cols = st.columns(4)
    for idx, product in enumerate(products):
        with cols[idx % 4]:
            st.markdown(f"""
                <div class="small-card">
                    <img src="{product["image"]}" class="product-img" />
                    <strong>{product["title"][:35]}...</strong><br>
                    <small>{product["category"]}</small><br>
                    ₹{product["price"]} | ⭐{product["rating"]["rate"]}
                </div>
            """, unsafe_allow_html=True)

            if st.button("Add", key=f"add_{product['id']}"):
                add_to_cart(product)
                st.rerun()
