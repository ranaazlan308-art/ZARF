
import streamlit as st
import sqlite3
import pandas as pd
import hashlib
from datetime import datetime
import streamlit.components.v1 as components

# ==========================================
# ZARF POS PRO - PURE BLACK & WHITE EDITION
# ==========================================

st.set_page_config(
    page_title="ZARF POS PRO",
    page_icon="🖤",
    layout="wide",
    initial_sidebar_state="expanded"
)

DB = "zarf_pos_pro.db"

# ==========================================
# PURE BLACK & WHITE DESIGN
# ==========================================

st.markdown("""
<style>
.stApp, [data-testid="stAppViewContainer"],
[data-testid="stMain"], .main, .block-container {
    background: #000000 !important;
    color: #FFFFFF !important;
}

html, body, p, span, label, h1, h2, h3, h4, h5, h6,
div, li {
    color: #FFFFFF !important;
}

[data-testid="stSidebar"] {
    background: #000000 !important;
    border-right: 2px solid #FFFFFF !important;
}

[data-testid="stSidebar"] * {
    color: #FFFFFF !important;
}

.stButton > button, .stDownloadButton > button {
    background: #FFFFFF !important;
    color: #000000 !important;
    border: 2px solid #FFFFFF !important;
    border-radius: 0 !important;
    font-weight: 800 !important;
    opacity: 1 !important;
}

.stButton > button:hover, .stDownloadButton > button:hover {
    background: #000000 !important;
    color: #FFFFFF !important;
}

input, textarea {
    background: #000000 !important;
    color: #FFFFFF !important;
    border: 2px solid #FFFFFF !important;
    border-radius: 0 !important;
    -webkit-text-fill-color: #FFFFFF !important;
}

[data-baseweb="select"] > div {
    background: #000000 !important;
    color: #FFFFFF !important;
    border: 2px solid #FFFFFF !important;
}

[data-testid="stMetric"] {
    background: #000000 !important;
    border: 2px solid #FFFFFF !important;
    border-radius: 0 !important;
    padding: 18px !important;
}

[data-testid="stMetric"] * {
    color: #FFFFFF !important;
}

[data-testid="stExpander"] {
    background: #000000 !important;
    border: 2px solid #FFFFFF !important;
    border-radius: 0 !important;
}

[data-testid="stDataFrame"],
[data-testid="stTable"] {
    border: 2px solid #FFFFFF !important;
}

[data-testid="stAlert"] {
    background: #000000 !important;
    border: 2px solid #FFFFFF !important;
    color: #FFFFFF !important;
}

[data-testid="stForm"] {
    background: #000000 !important;
    border: 2px solid #FFFFFF !important;
}

hr {
    border-top: 2px solid #FFFFFF !important;
}

* {
    box-shadow: none !important;
    text-shadow: none !important;
}

</style>
""", unsafe_allow_html=True)


# ==========================================
# DATABASE
# ==========================================

def connect():
    return sqlite3.connect(DB, check_same_thread=False)


def setup_database():
    con = connect()
    cur = con.cursor()

    cur.execute("""
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT UNIQUE,
        password TEXT
    )
    """)

    cur.execute("""
    CREATE TABLE IF NOT EXISTS products (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT,
        sku TEXT UNIQUE,
        category TEXT,
        size TEXT,
        color TEXT,
        cost REAL,
        price REAL,
        stock INTEGER
    )
    """)

    cur.execute("""
    CREATE TABLE IF NOT EXISTS customers (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT,
        phone TEXT,
        address TEXT
    )
    """)

    cur.execute("""
    CREATE TABLE IF NOT EXISTS suppliers (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT,
        phone TEXT,
        address TEXT
    )
    """)

    cur.execute("""
    CREATE TABLE IF NOT EXISTS purchases (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        supplier TEXT,
        product TEXT,
        quantity INTEGER,
        cost REAL,
        total REAL,
        date TEXT
    )
    """)

    cur.execute("""
    CREATE TABLE IF NOT EXISTS sales (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        invoice TEXT,
        customer TEXT,
        subtotal REAL,
        discount REAL,
        total REAL,
        payment TEXT,
        date TEXT
    )
    """)

    cur.execute("""
    CREATE TABLE IF NOT EXISTS sale_items (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        invoice TEXT,
        product TEXT,
        sku TEXT,
        quantity INTEGER,
        price REAL,
        cost REAL,
        total REAL
    )
    """)

    cur.execute("""
    CREATE TABLE IF NOT EXISTS online_orders (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        order_number TEXT,
        customer TEXT,
        phone TEXT,
        product TEXT,
        quantity INTEGER,
        amount REAL,
        status TEXT,
        date TEXT
    )
    """)

    cur.execute("""
    CREATE TABLE IF NOT EXISTS returns (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        invoice TEXT,
        product TEXT,
        quantity INTEGER,
        reason TEXT,
        amount REAL,
        date TEXT
    )
    """)

    cur.execute("SELECT COUNT(*) FROM users")
    if cur.fetchone()[0] == 0:
        password = hashlib.sha256("admin123".encode()).hexdigest()
        cur.execute(
            "INSERT INTO users (username,password) VALUES (?,?)",
            ("admin", password)
        )

    con.commit()
    con.close()


setup_database()


# ==========================================
# DATABASE HELPERS
# ==========================================

def read_sql(query, params=()):
    con = connect()
    df = pd.read_sql_query(query, con, params=params)
    con.close()
    return df


def execute(query, params=()):
    con = connect()
    cur = con.cursor()
    cur.execute(query, params)
    con.commit()
    last_id = cur.lastrowid
    con.close()
    return last_id


def money(value):
    return f"Rs. {float(value):,.2f}"


# ==========================================
# LOGIN
# ==========================================

if "logged_in" not in st.session_state:
    st.session_state.logged_in = False

if "cart" not in st.session_state:
    st.session_state.cart = []

if "last_receipt" not in st.session_state:
    st.session_state.last_receipt = None


def login_screen():
    st.markdown("<h1 style='text-align:center;'>ZARF</h1>",
                unsafe_allow_html=True)
    st.markdown("<h3 style='text-align:center;'>POS PRO LOGIN</h3>",
                unsafe_allow_html=True)

    _, center, _ = st.columns([1, 1, 1])

    with center:
        with st.form("login_form"):
            username = st.text_input("Username")
            password = st.text_input("Password", type="password")
            submitted = st.form_submit_button("LOGIN", use_container_width=True)

        if submitted:
            hashed = hashlib.sha256(password.encode()).hexdigest()
            user = read_sql(
                "SELECT * FROM users WHERE username=? AND password=?",
                (username, hashed)
            )

            if not user.empty:
                st.session_state.logged_in = True
                st.rerun()
            else:
                st.error("Incorrect username or password.")


if not st.session_state.logged_in:
    login_screen()
    st.stop()


# ==========================================
# SIDEBAR NAVIGATION
# ==========================================

st.sidebar.markdown("# ZARF")
st.sidebar.markdown("### POS PRO")

page = st.sidebar.radio(
    "NAVIGATION",
    [
        "Dashboard",
        "POS Billing",
        "Products",
        "Customers",
        "Suppliers",
        "Purchases",
        "Online Orders",
        "Returns",
        "Sales History",
        "Settings"
    ]
)

st.sidebar.divider()

if st.sidebar.button("LOGOUT", use_container_width=True):
    st.session_state.logged_in = False
    st.session_state.cart = []
    st.rerun()


# ==========================================
# DASHBOARD
# ==========================================

if page == "Dashboard":

    st.title("ZARF | DASHBOARD")
    st.caption("BUSINESS OVERVIEW")

    sales = read_sql("SELECT * FROM sales")
    products = read_sql("SELECT * FROM products")

    today = datetime.now().strftime("%Y-%m-%d")

    today_sales = sales[sales["date"].str.startswith(today)] if not sales.empty else sales
    revenue = today_sales["total"].sum() if not today_sales.empty else 0

    total_revenue = sales["total"].sum() if not sales.empty else 0
    stock_value = (products["cost"] * products["stock"]).sum() if not products.empty else 0

    profit_data = read_sql("""
        SELECT SUM((price-cost)*quantity) AS profit
        FROM sale_items
    """)
    gross_profit = profit_data.iloc[0]["profit"] or 0

    c1, c2, c3, c4 = st.columns(4)

    c1.metric("TODAY'S SALES", money(revenue))
    c2.metric("TOTAL REVENUE", money(total_revenue))
    c3.metric("GROSS PROFIT", money(gross_profit))
    c4.metric("STOCK VALUE", money(stock_value))

    st.divider()

    c1, c2 = st.columns(2)

    with c1:
        st.subheader("RECENT SALES")
        st.dataframe(
            read_sql("SELECT * FROM sales ORDER BY id DESC LIMIT 10"),
            use_container_width=True
        )

    with c2:
        st.subheader("LOW STOCK PRODUCTS")
        st.dataframe(
            read_sql("SELECT name,sku,stock FROM products WHERE stock <= 5"),
            use_container_width=True
        )


# ==========================================
# PRODUCTS
# ==========================================

elif page == "Products":

    st.title("PRODUCT INVENTORY")

    with st.expander("ADD NEW PRODUCT", expanded=True):

        with st.form("add_product"):
            name = st.text_input("Product Name")
            sku = st.text_input("SKU / Barcode")
            category = st.text_input("Category")
            size = st.text_input("Size")
            color = st.text_input("Color")

            c1, c2, c3 = st.columns(3)
            cost = c1.number_input("Cost Price", min_value=0.0)
            price = c2.number_input("Selling Price", min_value=0.0)
            stock = c3.number_input("Opening Stock", min_value=0, step=1)

            save = st.form_submit_button("SAVE PRODUCT")

        if save:
            if not name or not sku:
                st.error("Product name and SKU are required.")
            else:
                try:
                    execute("""
                    INSERT INTO products
                    (name,sku,category,size,color,cost,price,stock)
                    VALUES (?,?,?,?,?,?,?,?)
                    """, (name, sku, category, size, color, cost, price, stock))
                    st.success("Product added successfully.")
                    st.rerun()
                except sqlite3.IntegrityError:
                    st.error("This SKU / Barcode already exists.")

    st.subheader("PRODUCT LIST")
    st.dataframe(read_sql("SELECT * FROM products ORDER BY id DESC"),
                 use_container_width=True)

    st.divider()
    st.subheader("UPDATE STOCK")

    product_df = read_sql("SELECT * FROM products")

    if not product_df.empty:
        selected_id = st.selectbox(
            "Select Product",
            product_df["id"].tolist(),
            format_func=lambda x: product_df.loc[
                product_df["id"] == x, "name"
            ].iloc[0]
        )

        selected_product = product_df[product_df["id"] == selected_id].iloc[0]

        new_stock = st.number_input(
            "New Stock Quantity",
            min_value=0,
            value=int(selected_product["stock"])
        )

        if st.button("UPDATE STOCK"):
            execute("UPDATE products SET stock=? WHERE id=?",
                    (new_stock, selected_id))
            st.success("Stock updated.")
            st.rerun()


# ==========================================
# POS BILLING
# ==========================================

elif page == "POS Billing":

    st.title("POS BILLING")
    st.caption("SCAN BARCODE OR SELECT PRODUCT")

    products = read_sql("SELECT * FROM products WHERE stock > 0")

    if products.empty:
        st.warning("No products available. Add products first.")
    else:

        with st.form("add_to_cart"):
            barcode = st.text_input("Scan Barcode / Enter SKU")

            product_options = products["id"].tolist()

            selected_id = st.selectbox(
                "Select Product",
                product_options,
                format_func=lambda x: products.loc[
                    products["id"] == x, "name"
                ].iloc[0]
            )

            quantity = st.number_input("Quantity", min_value=1, value=1, step=1)

            add = st.form_submit_button("ADD TO CART")

        if add:
            product = products[products["id"] == selected_id].iloc[0]

            if barcode.strip():
                matched = products[products["sku"].str.lower() == barcode.strip().lower()]
                if matched.empty:
                    st.error("Barcode / SKU not found.")
                    st.stop()
                product = matched.iloc[0]

            if quantity > product["stock"]:
                st.error("Not enough stock available.")
            else:
                existing = next(
                    (item for item in st.session_state.cart
                     if item["id"] == int(product["id"])),
                    None
                )

                current_qty = existing["quantity"] if existing else 0

                if current_qty + quantity > product["stock"]:
                    st.error("Cart quantity exceeds available stock.")
                elif existing:
                    existing["quantity"] += int(quantity)
                    st.success("Cart updated.")
                else:
                    st.session_state.cart.append({
                        "id": int(product["id"]),
                        "name": product["name"],
                        "sku": product["sku"],
                        "price": float(product["price"]),
                        "cost": float(product["cost"]),
                        "quantity": int(quantity)
                    })
                    st.success("Product added to cart.")

        st.divider()
        st.subheader("SHOPPING CART")

        if st.session_state.cart:

            cart_df = pd.DataFrame(st.session_state.cart)
            cart_df["total"] = cart_df["price"] * cart_df["quantity"]

            st.dataframe(
                cart_df[["name", "sku", "price", "quantity", "total"]],
                use_container_width=True
            )

            subtotal = sum(
                item["price"] * item["quantity"]
                for item in st.session_state.cart
            )

            c1, c2 = st.columns(2)

            with c1:
                discount = st.number_input(
                    "Discount (Rs.)",
                    min_value=0.0,
                    max_value=float(subtotal),
                    value=0.0
                )

            with c2:
                payment = st.selectbox(
                    "Payment Method",
                    ["Cash", "Bank Transfer", "Card", "JazzCash", "EasyPaisa"]
                )

            customer_name = st.text_input("Customer Name", value="Walk-in Customer")
            total = subtotal - discount

            st.markdown(f"### SUBTOTAL: {money(subtotal)}")
            st.markdown(f"### TOTAL: {money(total)}")

            if st.button("COMPLETE SALE", use_container_width=True):

                valid = True

                for item in st.session_state.cart:
                    current = read_sql(
                        "SELECT stock FROM products WHERE id=?",
                        (item["id"],)
                    )
                    if current.empty or current.iloc[0]["stock"] < item["quantity"]:
                        valid = False
                        break

                if not valid:
                    st.error("Stock changed. Please check your cart.")
                else:
                    invoice = "ZARF-" + datetime.now().strftime("%Y%m%d%H%M%S")
                    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

                    con = connect()
                    cur = con.cursor()

                    try:
                        cur.execute("""
                        INSERT INTO sales
                        (invoice,customer,subtotal,discount,total,payment,date)
                        VALUES (?,?,?,?,?,?,?)
                        """, (
                            invoice, customer_name, subtotal,
                            discount, total, payment, now
                        ))

                        for item in st.session_state.cart:
                            line_total = item["price"] * item["quantity"]

                            cur.execute("""
                            INSERT INTO sale_items
                            (invoice,product,sku,quantity,price,cost,total)
                            VALUES (?,?,?,?,?,?,?)
                            """, (
                                invoice, item["name"], item["sku"],
                                item["quantity"], item["price"],
                                item["cost"], line_total
                            ))

                            cur.execute("""
                            UPDATE products SET stock=stock-?
                            WHERE id=?
                            """, (item["quantity"], item["id"]))

                        con.commit()

                        st.session_state.last_receipt = {
                            "invoice": invoice,
                            "customer": customer_name,
                            "date": now,
                            "items": [dict(item) for item in st.session_state.cart],
                            "subtotal": subtotal,
                            "discount": discount,
                            "total": total,
                            "payment": payment
                        }

                        st.session_state.cart = []
                        st.success(f"Sale completed! Invoice: {invoice}")

                    except Exception as e:
                        con.rollback()
                        st.error(f"Sale could not be completed: {e}")

                    finally:
                        con.close()
                        st.rerun()

            if st.button("CLEAR CART"):
                st.session_state.cart = []
                st.rerun()

        else:
            st.info("Your cart is empty.")

    # Printable receipt
    if st.session_state.last_receipt:
        receipt = st.session_state.last_receipt

        st.divider()
        st.subheader("LAST RECEIPT")

        rows = ""
        for item in receipt["items"]:
            rows += f"""
            <tr>
                <td>{item['name']}</td>
                <td>{item['quantity']}</td>
                <td>{item['price']:.2f}</td>
                <td>{item['quantity'] * item['price']:.2f}</td>
            </tr>
            """

        receipt_html = f"""
        <html>
        <head>
        <style>
        body {{
            background: white;
            color: black;
            font-family: Arial;
            width: 72mm;
            margin: auto;
            padding: 4mm;
        }}
        h2 {{ text-align: center; }}
        table {{ width: 100%; border-collapse: collapse; font-size: 11px; }}
        td, th {{ border-bottom: 1px solid black; padding: 5px 1px; }}
        .center {{ text-align: center; }}
        .total {{ font-size: 16px; font-weight: bold; }}
        button {{ width: 100%; padding: 10px; margin-top: 15px; }}
        @media print {{
            button {{ display: none; }}
            body {{ width: 72mm; }}
        }}
        </style>
        </head>
        <body>
        <h2>ZARF</h2>
        <p class="center">LADIES CLOTHING</p>
        <hr>
        <p>Invoice: {receipt['invoice']}</p>
        <p>Customer: {receipt['customer']}</p>
        <p>Date: {receipt['date']}</p>
        <hr>
        <table>
        <tr><th>Item</th><th>Qty</th><th>Price</th><th>Total</th></tr>
        {rows}
        </table>
        <hr>
        <p>Subtotal: Rs. {receipt['subtotal']:.2f}</p>
        <p>Discount: Rs. {receipt['discount']:.2f}</p>
        <p class="total">TOTAL: Rs. {receipt['total']:.2f}</p>
        <p>Payment: {receipt['payment']}</p>
        <hr>
        <p class="center">THANK YOU FOR SHOPPING</p>
        <button onclick="window.print()">PRINT RECEIPT</button>
        </body>
        </html>
        """

        components.html(receipt_html, height=550, scrolling=True)


# ==========================================
# CUSTOMERS
# ==========================================

elif page == "Customers":

    st.title("CUSTOMER MANAGEMENT")

    with st.form("customer_form"):
        name = st.text_input("Customer Name")
        phone = st.text_input("Phone Number")
        address = st.text_area("Address")
        save = st.form_submit_button("ADD CUSTOMER")

    if save:
        if name:
            execute(
                "INSERT INTO customers (name,phone,address) VALUES (?,?,?)",
                (name, phone, address)
            )
            st.success("Customer added.")
            st.rerun()
        else:
            st.error("Customer name is required.")

    st.subheader("CUSTOMER LIST")
    st.dataframe(read_sql("SELECT * FROM customers ORDER BY id DESC"),
                 use_container_width=True)


# ==========================================
# SUPPLIERS
# ==========================================

elif page == "Suppliers":

    st.title("SUPPLIER MANAGEMENT")

    with st.form("supplier_form"):
        name = st.text_input("Supplier Name")
        phone = st.text_input("Phone Number")
        address = st.text_area("Address")
        save = st.form_submit_button("ADD SUPPLIER")

    if save:
        if name:
            execute(
                "INSERT INTO suppliers (name,phone,address) VALUES (?,?,?)",
                (name, phone, address)
            )
            st.success("Supplier added.")
            st.rerun()
        else:
            st.error("Supplier name is required.")

    st.dataframe(read_sql("SELECT * FROM suppliers ORDER BY id DESC"),
                 use_container_width=True)


# ==========================================
# PURCHASE MANAGEMENT
# ==========================================

elif page == "Purchases":

    st.title("PURCHASE MANAGEMENT")

    products = read_sql("SELECT * FROM products")
    suppliers = read_sql("SELECT * FROM suppliers")

    if products.empty:
        st.warning("Add products before recording purchases.")
    else:
        with st.form("purchase_form"):

            supplier_list = suppliers["name"].tolist() if not suppliers.empty else ["Unknown"]

            supplier = st.selectbox("Supplier", supplier_list)

            product_id = st.selectbox(
                "Product",
                products["id"].tolist(),
                format_func=lambda x: products.loc[
                    products["id"] == x, "name"
                ].iloc[0]
            )

            quantity = st.number_input("Quantity Purchased", min_value=1, step=1)
            cost = st.number_input("Unit Cost", min_value=0.0)

            save = st.form_submit_button("RECORD PURCHASE")

        if save:
            product = products[products["id"] == product_id].iloc[0]
            total = quantity * cost
            now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

            con = connect()
            cur = con.cursor()

            cur.execute("""
            INSERT INTO purchases
            (supplier,product,quantity,cost,total,date)
            VALUES (?,?,?,?,?,?)
            """, (supplier, product["name"], quantity, cost, total, now))

            cur.execute("""
            UPDATE products
            SET stock=stock+?, cost=?
            WHERE id=?
            """, (quantity, cost, product_id))

            con.commit()
            con.close()

            st.success("Purchase recorded and stock updated.")
            st.rerun()

    st.subheader("PURCHASE HISTORY")
    st.dataframe(read_sql("SELECT * FROM purchases ORDER BY id DESC"),
                 use_container_width=True)


# ==========================================
# ONLINE ORDERS
# ==========================================

elif page == "Online Orders":

    st.title("ONLINE ORDER MANAGEMENT")

    with st.form("online_order_form"):

        order_number = st.text_input("Order Number")
        customer = st.text_input("Customer Name")
        phone = st.text_input("Customer Phone")
        product = st.text_input("Product Name")
        quantity = st.number_input("Quantity", min_value=1, step=1)
        amount = st.number_input("Order Amount", min_value=0.0)

        status = st.selectbox(
            "Order Status",
            ["Pending", "Confirmed", "Packed", "Dispatched", "Delivered", "Cancelled"]
        )

        save = st.form_submit_button("SAVE ORDER")

    if save:
        if order_number and customer and product:
            execute("""
            INSERT INTO online_orders
            (order_number,customer,phone,product,quantity,amount,status,date)
            VALUES (?,?,?,?,?,?,?,?)
            """, (
                order_number, customer, phone, product,
                quantity, amount, status,
                datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            ))

            st.success("Online order saved.")
            st.rerun()
        else:
            st.error("Order number, customer and product are required.")

    st.subheader("ALL ONLINE ORDERS")
    orders = read_sql("SELECT * FROM online_orders ORDER BY id DESC")
    st.dataframe(orders, use_container_width=True)

    if not orders.empty:
        order_id = st.selectbox("Select Order ID", orders["id"].tolist())
        new_status = st.selectbox(
            "Update Status",
            ["Pending", "Confirmed", "Packed", "Dispatched", "Delivered", "Cancelled"],
            key="order_status_update"
        )

        if st.button("UPDATE ORDER STATUS"):
            execute(
                "UPDATE online_orders SET status=? WHERE id=?",
                (new_status, order_id)
            )
            st.success("Order status updated.")
            st.rerun()


# ==========================================
# RETURNS & EXCHANGES
# ==========================================

elif page == "Returns":

    st.title("RETURNS & EXCHANGES")

    sales = read_sql("SELECT invoice FROM sales ORDER BY id DESC")
    items = read_sql("SELECT * FROM sale_items ORDER BY id DESC")

    if sales.empty or items.empty:
        st.info("No sales available for returns.")
    else:
        with st.form("return_form"):

            invoice = st.selectbox("Invoice", sales["invoice"].tolist())

            invoice_items = items[items["invoice"] == invoice]

            if invoice_items.empty:
                st.warning("No items found for this invoice.")
                product = None
                max_quantity = 1
            else:
                product = st.selectbox(
                    "Product",
                    invoice_items["product"].tolist()
                )
                selected = invoice_items[
                    invoice_items["product"] == product
                ].iloc[0]
                max_quantity = int(selected["quantity"])

            quantity = st.number_input(
                "Return Quantity",
                min_value=1,
                max_value=max_quantity,
                value=1
            )

            reason = st.selectbox(
                "Reason",
                ["Size Issue", "Damaged Product", "Wrong Product", "Other"]
            )

            restock = st.checkbox("Add returned product back to stock", value=True)

            save = st.form_submit_button("RECORD RETURN")

        if save and product:
            selected = invoice_items[
                invoice_items["product"] == product
            ].iloc[0]

            amount = float(selected["price"]) * quantity

            execute("""
            INSERT INTO returns
            (invoice,product,quantity,reason,amount,date)
            VALUES (?,?,?,?,?,?)
            """, (
                invoice, product, quantity, reason, amount,
                datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            ))

            if restock:
                execute(
                    "UPDATE products SET stock=stock+? WHERE sku=?",
                    (quantity, selected["sku"])
                )

            st.success("Return recorded.")
            st.rerun()

    st.subheader("RETURN HISTORY")
    st.dataframe(read_sql("SELECT * FROM returns ORDER BY id DESC"),
                 use_container_width=True)


# ==========================================
# SALES HISTORY & PROFIT
# ==========================================

elif page == "Sales History":

    st.title("SALES HISTORY")

    sales = read_sql("SELECT * FROM sales ORDER BY id DESC")
    items = read_sql("SELECT * FROM sale_items ORDER BY id DESC")

    st.subheader("ALL SALES")
    st.dataframe(sales, use_container_width=True)

    if not sales.empty:
        csv = sales.to_csv(index=False).encode("utf-8")
        st.download_button(
            "DOWNLOAD SALES CSV",
            data=csv,
            file_name="zarf_sales.csv",
            mime="text/csv"
        )

    st.divider()

    st.subheader("PROFIT REPORT")

    if not items.empty:
        items["gross_profit"] = (
            items["price"] - items["cost"]
        ) * items["quantity"]

        total_profit = items["gross_profit"].sum()
        total_cost = (items["cost"] * items["quantity"]).sum()

        c1, c2 = st.columns(2)
        c1.metric("GROSS PROFIT", money(total_profit))
        c2.metric("COST OF GOODS SOLD", money(total_cost))

        st.dataframe(items, use_container_width=True)
    else:
        st.info("No sales items available.")


# ==========================================
# SETTINGS
# ==========================================

elif page == "Settings":

    st.title("SETTINGS")
    st.subheader("CHANGE ADMIN PASSWORD")

    with st.form("password_form"):
        current_password = st.text_input("Current Password", type="password")
        new_password = st.text_input("New Password", type="password")
        confirm_password = st.text_input("Confirm New Password", type="password")

        save = st.form_submit_button("CHANGE PASSWORD")

    if save:
        old_hash = hashlib.sha256(current_password.encode()).hexdigest()

        user = read_sql(
            "SELECT * FROM users WHERE username=? AND password=?",
            ("admin", old_hash)
        )

        if user.empty:
            st.error("Current password is incorrect.")
        elif len(new_password) < 6:
            st.error("Password must contain at least 6 characters.")
        elif new_password != confirm_password:
            st.error("New passwords do not match.")
        else:
            new_hash = hashlib.sha256(new_password.encode()).hexdigest()

            execute(
                "UPDATE users SET password=? WHERE username='admin'",
                (new_hash,)
            )

            st.success("Password changed successfully.")

    st.divider()
    st.subheader("DATABASE")

    st.write("Database file:", DB)
    st.write("Your products, customers and sales are stored locally.")

    st.warning(
        "Make regular backups of zarf_pos_pro.db. "
        "Deleting this file will remove your locally stored business data."
    )

    st.divider()
    st.markdown("### ZARF POS PRO")
    st.write("Premium Black & White Edition")
