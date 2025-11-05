import streamlit as st
import pandas as pd
import qrcode
import io
from datetime import datetime

# ----------------- Config -----------------
st.set_page_config(page_title="Shop Chandarlapadu", layout="wide")
st.title("🏪 Chandarlapadu –  HAPPY Home Delivery ")
st.caption("Groceries, Fruits, Vegetables & Medicines delivered to your doorstep 🚴‍♂️")

CSV_FILE = "orders.csv"
COLUMNS = ["Order ID", "Name", "Phone", "Address", "Items", "Total Bill", "Payment Mode", "Payment Status", "Order Time"]

# ----------------- Ensure CSV -----------------
try:
    df = pd.read_csv(CSV_FILE)
    for c in COLUMNS:
        if c not in df.columns:
            df[c] = ""
except FileNotFoundError:
    df = pd.DataFrame(columns=COLUMNS)
    df.to_csv(CSV_FILE, index=False)

df = df.fillna("")

# ----------------- Session State -----------------
if "clear_cart" not in st.session_state:
    st.session_state.clear_cart = False

# ----------------- Categories & Items -----------------
categories = {
    "Groceries": {"Rice": 60, "Salt": 20, "Oil": 180, "Sugar": 45, "Dal": 90},
    "Fruits": {"Banana": 40, "Apple": 100, "Grapes": 70, "Orange": 60, "Mango": 80},
    "Vegetables": {"Onion": 35, "Potato": 25, "Tomato": 30, "Carrot": 40, "Brinjal": 45},
    "Medicines": {"Paracetamol": 50, "Pain Balm": 80, "Cough Syrup": 120, "Vitamin C": 150}
}

# ----------------- Menu -----------------
menu = st.sidebar.selectbox("📋 Menu", ["🛍️ Place Order", "💰 My Payments", "👨‍💼 Admin Dashboard"])

# ================= CUSTOMER PAGE =================
if menu == "🛍️ Place Order":
    st.header("🧾 Place Your Order")
    name = st.text_input("👤 Full Name")
    phone = st.text_input("📞 Phone Number (10 digits only)", max_chars=10)
    st.info("ℹ️ You can place multiple orders with the same Name & Phone Number.")
    address = st.text_area("🏠 Delivery Address")
    payment_mode = st.selectbox("💳 Select Payment Mode", ["PhonePe", "GPay", "Paytm", "Cash on Delivery"])
    note = st.text_area("📝 Special Note (optional)")
    selected_cats = st.multiselect("🧺 Select Categories", list(categories.keys()))

    # --- Main area: items selection ---
    st.markdown("### 🛒 Select Items & Quantity")
    cart_temp = {}
    total_amount = 0
    for cat in selected_cats:
        st.subheader(f"📦 {cat}")
        cat_items = categories[cat]
        cart_temp[cat] = []
        cols = st.columns(len(cat_items))
        for idx, (item_name, price) in enumerate(cat_items.items()):
            with cols[idx % len(cols)]:
                default_qty = 0 if st.session_state.clear_cart else st.session_state.get(f"{cat}_{item_name}", 0)
                qty = st.number_input(f"{item_name}\n₹{price}", min_value=0, step=1, key=f"{cat}_{item_name}", value=default_qty)
                if qty > 0:
                    cart_temp[cat].append(f"{item_name} x{qty} = ₹{qty*price}")
                    total_amount += qty * price

    st.session_state.clear_cart = False  # reset flag after rendering

    # --- Sidebar Cart (sticky) ---
    with st.sidebar:
        st.markdown("### 🛒 Your Cart")
        if any(cart_temp.values()):
            for cat, items_list in cart_temp.items():
                if items_list:
                    st.subheader(f"📦 {cat}")
                    for i in items_list:
                        st.write(i)
            st.subheader(f"💰 Total: ₹{total_amount}")
        else:
            st.info("Cart is empty.")

        # --- Clear Cart ---
        if st.button("🧹 Clear Cart"):
            st.session_state.clear_cart = True
            st.success("🧹 Cart cleared!")

        # --- Confirm Order ---
        if st.button("✅ Confirm Order"):
            if not name.strip() or len(phone) != 10 or not address.strip() or total_amount == 0:
                st.warning("⚠️ Please fill all details correctly and select at least one item before confirming order.")
            else:
                order_id = f"ORD{len(df)+1:04d}"
                order_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                all_items = []
                for items in cart_temp.values():
                    all_items.extend(items)

                new_row = pd.DataFrame([[order_id, name, phone, address, "; ".join(all_items),
                                         total_amount, payment_mode, "Pending", order_time]], columns=COLUMNS)
                df = pd.concat([df, new_row], ignore_index=True)
                df.to_csv(CSV_FILE, index=False)
                st.success(f"✅ Order {order_id} placed successfully!")

                if payment_mode != "Cash on Delivery":
                    admin_upi = "8688942599@axl"
                    upi_link = f"upi://pay?pa={admin_upi}&pn=ShopChandarlapadu&am={total_amount}&cu=INR"
                    qr = qrcode.make(upi_link)
                    buf = io.BytesIO()
                    qr.save(buf)
                    st.image(buf.getvalue(), width=200, caption="📲 Scan to Pay via UPI")
                    st.code(admin_upi)

                    if st.button(f"✅ I’ve Paid for {order_id}"):
                        df.loc[df["Order ID"] == order_id, "Payment Status"] = "Paid"
                        df.to_csv(CSV_FILE, index=False)
                        st.success("💰 Payment Successful! Thank you for your order.")
                        st.balloons()
                else:
                    st.info("💵 Please pay cash when your order arrives.")

# ================= MY PAYMENTS =================
elif menu == "💰 My Payments":
    st.header("📦 My Orders & Payments")
    phone = st.text_input("📱 Enter Your Phone Number to Check Orders")
    if phone:
        orders = df[df["Phone"] == phone]
        if not orders.empty:
            st.dataframe(orders[["Order ID", "Items", "Total Bill", "Payment Mode", "Payment Status", "Order Time"]])
        else:
            st.info("No orders found for this phone number.")

# ================= ADMIN DASHBOARD =================
elif menu == "👨‍💼 Admin Dashboard":
    st.header("👨‍💼 Admin Panel Login")
    user = st.text_input("👤 Username")
    pwd = st.text_input("🔒 Password", type="password")

    if st.button("Login"):
        if user == "brother" and pwd == "sister":
            st.success("✅ Welcome Admin!")
            today = datetime.now().strftime("%Y-%m-%d")
            df["Order Time"] = df["Order Time"].astype(str)
            today_orders = df[df["Order Time"].fillna("").str.startswith(today)]
            st.subheader(f"📅 Today's Orders ({today})")
            st.dataframe(today_orders)

            df["Total Bill"] = pd.to_numeric(df["Total Bill"], errors="coerce").fillna(0)
            paid_sales = df[df["Payment Status"] == "Paid"]["Total Bill"].sum()
            total_orders = len(df)
            paid_orders = len(df[df["Payment Status"] == "Paid"])
            st.metric("💰 Total Paid Sales (₹)", paid_sales)
            st.metric("📦 Total Orders", total_orders)
            st.metric("✅ Paid Orders", paid_orders)

            st.download_button("📥 Download Orders CSV", data=df.to_csv(index=False), file_name="orders.csv")
        else:
            st.error("❌ Invalid admin credentials")
