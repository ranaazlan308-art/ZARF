
import streamlit as st
import sqlite3
import pandas as pd
import hashlib
import secrets
from pathlib import Path
from datetime import datetime
import streamlit.components.v1 as components

# ==========================================
# ZARF POS PRO
# PURE BLACK & WHITE EDITION
# ==========================================

st.set_page_config(
    page_title="ZARF POS PRO",
    page_icon="Z",
    layout="wide"
)

DB = str(Path(__file__).resolve().parent / "zarf_pos_pro.db")


# ==========================================
# DESIGN
# ==========================================

st.markdown("""
<style>
.stApp,
[data-testid="stAppViewContainer"],
[data-testid="stMain"],
.main,
.block-container {
    background: #000000 !important;
    color: #FFFFFF !important;
}

html, body, p, span, label, h1, h2, h3, h4, h5, h6 {
    color: #FFFFFF !important;
}

[data-testid="stSidebar"] {
    background: #000000 !important;
    border-right: 2px solid #FFFFFF !important;
}

[data-testid="stSidebar"] * {
    color: #FFFFFF !important;
}

.stButton > button,
.stDownloadButton > button {
    background: #FFFFFF !important;
    color: #000000 !important;
    border: 2px solid #FFFFFF !important;
    border-radius: 0 !important;
    font-weight: 800 !important;
    opacity: 1 !important;
}

.stButton > button:hover,
.stDownloadButton > button:hover {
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

[data-testid="stExpander"],
[data-testid="stForm"],
[data-testid="stAlert"] {
    background: #000000 !important;
    border: 2px solid #FFFFFF !important;
    border-radius: 0 !important;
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
    """Open a reliable SQLite connection for Streamlit reruns."""
    con = sqlite3.connect(DB, timeout=30, check_same_thread=False)
    con.execute("PRAGMA foreign_keys = ON")
    con.execute("PRAGMA busy_timeout = 30000")
    return con


def _ensure_columns(cur, table, columns):
    """Safely add columns when an older database already exists."""
    cur.execute(f"PRAGMA table_info({table})")
    existing = {row[1] for row in cur.fetchall()}
    for column, definition in columns.items():
        if column not in existing:
            cur.execute(f"ALTER TABLE {table} ADD COLUMN {column} {definition}")


def setup_database():
    tables = [
        """CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL)""",
        """CREATE TABLE IF NOT EXISTS products (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL, sku TEXT UNIQUE NOT NULL,
            category TEXT, size TEXT, color TEXT,
            cost REAL DEFAULT 0, price REAL DEFAULT 0, stock INTEGER DEFAULT 0)""",
        """CREATE TABLE IF NOT EXISTS customers (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT, phone TEXT, address TEXT)""",
        """CREATE TABLE IF NOT EXISTS suppliers (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT, phone TEXT, address TEXT)""",
        """CREATE TABLE IF NOT EXISTS purchases (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            supplier TEXT, product TEXT, quantity INTEGER,
            cost REAL, total REAL, date TEXT)""",
        """CREATE TABLE IF NOT EXISTS sales (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            invoice TEXT UNIQUE, customer TEXT, subtotal REAL,
            discount REAL, total REAL, payment TEXT, date TEXT)""",
        """CREATE TABLE IF NOT EXISTS sale_items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            invoice TEXT, product TEXT, sku TEXT, quantity INTEGER,
            price REAL, cost REAL, total REAL)""",
        """CREATE TABLE IF NOT EXISTS online_orders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            order_number TEXT, customer TEXT, phone TEXT, product TEXT,
            quantity INTEGER, amount REAL, status TEXT, date TEXT)""",
        """CREATE TABLE IF NOT EXISTS returns (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            invoice TEXT, product TEXT, sku TEXT, quantity INTEGER,
            reason TEXT, amount REAL, date TEXT)"""
    ]

    # CREATE TABLE IF NOT EXISTS does not update an older table's columns.
    # This migration prevents errors such as: no such column: password.
    migrations = {
        "users": {
            "username": "TEXT DEFAULT 'admin'",
            "password": "TEXT DEFAULT ''",
        },
        "products": {
            "name": "TEXT DEFAULT ''", "sku": "TEXT DEFAULT ''",
            "category": "TEXT", "size": "TEXT", "color": "TEXT",
            "cost": "REAL DEFAULT 0", "price": "REAL DEFAULT 0",
            "stock": "INTEGER DEFAULT 0",
        },
        "customers": {"name": "TEXT", "phone": "TEXT", "address": "TEXT"},
        "suppliers": {"name": "TEXT", "phone": "TEXT", "address": "TEXT"},
        "purchases": {
            "supplier": "TEXT", "product": "TEXT", "quantity": "INTEGER DEFAULT 0",
            "cost": "REAL DEFAULT 0", "total": "REAL DEFAULT 0", "date": "TEXT",
        },
        "sales": {
            "invoice": "TEXT", "customer": "TEXT", "subtotal": "REAL DEFAULT 0",
            "discount": "REAL DEFAULT 0", "total": "REAL DEFAULT 0",
            "payment": "TEXT", "date": "TEXT",
        },
        "sale_items": {
            "invoice": "TEXT", "product": "TEXT", "sku": "TEXT",
            "quantity": "INTEGER DEFAULT 0", "price": "REAL DEFAULT 0",
            "cost": "REAL DEFAULT 0", "total": "REAL DEFAULT 0",
        },
        "online_orders": {
            "order_number": "TEXT", "customer": "TEXT", "phone": "TEXT",
            "product": "TEXT", "quantity": "INTEGER DEFAULT 0",
            "amount": "REAL DEFAULT 0", "status": "TEXT", "date": "TEXT",
        },
        "returns": {
            "invoice": "TEXT", "product": "TEXT", "sku": "TEXT",
            "quantity": "INTEGER DEFAULT 0", "reason": "TEXT",
            "amount": "REAL DEFAULT 0", "date": "TEXT",
        },
    }

    con = connect()
    try:
        cur = con.cursor()
        cur.execute("PRAGMA journal_mode = WAL")
        for sql in tables:
            cur.execute(sql)
        for table, columns in migrations.items():
            _ensure_columns(cur, table, columns)

        # Support older installations that stored the hash under password_hash.
        cur.execute("PRAGMA table_info(users)")
        user_columns = {row[1] for row in cur.fetchall()}
        if "password_hash" in user_columns:
            cur.execute("UPDATE users SET password=password_hash WHERE (password IS NULL OR password='') AND password_hash IS NOT NULL")

        cur.execute("SELECT 1 FROM users WHERE username=? LIMIT 1", ("admin",))
        if cur.fetchone() is None:
            default_hash = hashlib.sha256("admin123".encode("utf-8")).hexdigest()
            cur.execute("INSERT INTO users (username, password) VALUES (?, ?)", ("admin", default_hash))
        con.commit()
    except Exception:
        con.rollback()
        raise
    finally:
        con.close()


def read_sql(query, params=()):
    con = connect()
    try:
        return pd.read_sql_query(query, con, params=params)
    finally:
        con.close()


def execute(query, params=()):
    con = connect()
    try:
        cur = con.cursor()
        cur.execute(query, params)
        con.commit()
        return cur.lastrowid
    except Exception:
        con.rollback()
        raise
    finally:
        con.close()


def money(value):
    return f"Rs. {float(value or 0):,.2f}"


try:
    setup_database()
except Exception as db_error:
    st.error("Database setup failed. Check that the app folder is writable and the database is accessible.")
    st.exception(db_error)
    st.stop()


# ==========================================
# SESSION
# ==========================================

if "logged_in" not in st.session_state:
    st.session_state.logged_in = False

if "cart" not in st.session_state:
    st.session_state.cart = []

if "last_receipt" not in st.session_state:
    st.session_state.last_receipt = None


# ==========================================
# LOGIN
# ==========================================

def login_screen():

    st.markdown(
        "<h1 style='text-align:center;font-size:55px;'>ZARF</h1>",
        unsafe_allow_html=True
    )

    st.markdown(
        "<h3 style='text-align:center;'>POS PRO</h3>",
        unsafe_allow_html=True
    )

    _, center, _ = st.columns([1, 1.2, 1])

    with center:

        with st.form("login_form"):

            username = st.text_input("USERNAME")
            password = st.text_input("PASSWORD", type="password")

            submit = st.form_submit_button(
                "LOGIN",
                use_container_width=True
            )

        if submit:

            password_hash = hashlib.sha256(
                password.encode()
            ).hexdigest()

            con = connect()

            try:
                cur = con.cursor()

                cur.execute("""
                    SELECT 1 FROM users
                    WHERE username=? AND password=?
                    LIMIT 1
                """, (username.strip(), password_hash))

                user = cur.fetchone()

            finally:
                con.close()

            if user:
                st.session_state.logged_in = True
                st.rerun()
            else:
                st.error("Incorrect username or password.")


if not st.session_state.logged_in:
    login_screen()
    st.stop()


# ==========================================
# NAVIGATION
# ==========================================

st.sidebar.markdown("# ZARF")
st.sidebar.markdown("### POS PRO")
st.sidebar.divider()

page = st.sidebar.radio(
    "MENU",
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

    st.title("ZARF DASHBOARD")

    sales = read_sql("SELECT * FROM sales")
    products = read_sql("SELECT * FROM products")

    today = datetime.now().strftime("%Y-%m-%d")

    if not sales.empty:
        today_sales = sales[
            sales["date"].astype(str).str.startswith(today)
        ]
        today_revenue = today_sales["total"].sum()
        total_revenue = sales["total"].sum()
    else:
        today_revenue = 0
        total_revenue = 0

    stock_value = (
        (products["cost"] * products["stock"]).sum()
        if not products.empty else 0
    )

    profit = read_sql("""
        SELECT SUM((price-cost)*quantity) AS profit
        FROM sale_items
    """).iloc[0]["profit"]

    c1, c2, c3, c4 = st.columns(4)

    c1.metric("TODAY SALES", money(today_revenue))
    c2.metric("TOTAL SALES", money(total_revenue))
    c3.metric("GROSS PROFIT", money(profit))
    c4.metric("STOCK VALUE", money(stock_value))

    st.divider()

    left, right = st.columns(2)

    with left:
        st.subheader("RECENT SALES")
        st.dataframe(
            read_sql("SELECT * FROM sales ORDER BY id DESC LIMIT 10"),
            use_container_width=True
        )

    with right:
        st.subheader("LOW STOCK")
        st.dataframe(
            read_sql(
                "SELECT name,sku,stock FROM products WHERE stock <= 5"
            ),
            use_container_width=True
        )


# ==========================================
# PRODUCTS
# ==========================================

elif page == "Products":

    st.title("PRODUCT INVENTORY")

    with st.expander("ADD NEW PRODUCT", expanded=True):

        with st.form("product_form"):

            name = st.text_input("PRODUCT NAME")
            sku = st.text_input("SKU / BARCODE")
            category = st.text_input("CATEGORY")
            size = st.text_input("SIZE")
            color = st.text_input("COLOR")

            c1, c2, c3 = st.columns(3)

            cost = c1.number_input("COST PRICE", min_value=0.0)
            price = c2.number_input("SELLING PRICE", min_value=0.0)
            stock = c3.number_input("OPENING STOCK", min_value=0, step=1)

            save = st.form_submit_button("SAVE PRODUCT")

        if save:

            if not name.strip() or not sku.strip():
                st.error("Product name and SKU are required.")
            else:
                try:
                    execute("""
                        INSERT INTO products
                        (name,sku,category,size,color,cost,price,stock)
                        VALUES (?,?,?,?,?,?,?,?)
                    """, (
                        name, sku, category, size, color,
                        cost, price, stock
                    ))

                    st.success("Product added successfully.")
                    st.rerun()

                except sqlite3.IntegrityError:
                    st.error("SKU already exists.")

    st.subheader("PRODUCT LIST")

    st.dataframe(
        read_sql("SELECT * FROM products ORDER BY id DESC"),
        use_container_width=True
    )

    st.divider()
    st.subheader("UPDATE STOCK")

    products = read_sql("SELECT * FROM products")

    if not products.empty:

        selected = st.selectbox(
            "SELECT PRODUCT",
            products["id"].tolist(),
            format_func=lambda x: products.loc[
                products["id"] == x, "name"
            ].iloc[0]
        )

        item = products[products["id"] == selected].iloc[0]

        new_stock = st.number_input(
            "NEW STOCK",
            min_value=0,
            value=int(item["stock"])
        )

        if st.button("UPDATE STOCK"):
            execute(
                "UPDATE products SET stock=? WHERE id=?",
                (new_stock, selected)
            )
            st.success("Stock updated.")
            st.rerun()


# ==========================================
# POS BILLING
# ==========================================

elif page == "POS Billing":

    st.title("POS BILLING")

    products = read_sql("SELECT * FROM products WHERE stock > 0")

    if products.empty:
        st.warning("No products in stock.")
    else:

        with st.form("cart_form"):

            barcode = st.text_input("SCAN BARCODE / SKU")

            product_id = st.selectbox(
                "SELECT PRODUCT",
                products["id"].tolist(),
                format_func=lambda x: products.loc[
                    products["id"] == x, "name"
                ].iloc[0]
            )

            quantity = st.number_input(
                "QUANTITY", min_value=1, value=1, step=1
            )

            add = st.form_submit_button("ADD TO CART")

        if add:

            if barcode.strip():
                matched = products[
                    products["sku"].fillna("").astype(str).str.lower() == barcode.strip().lower()
                ]

                if matched.empty:
                    st.error("Barcode not found.")
                    st.stop()

                product = matched.iloc[0]
            else:
                product = products[
                    products["id"] == product_id
                ].iloc[0]

            existing = next(
                (x for x in st.session_state.cart
                 if x["id"] == int(product["id"])),
                None
            )

            current_qty = existing["quantity"] if existing else 0

            if current_qty + quantity > product["stock"]:
                st.error("Insufficient stock.")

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

                st.success("Product added.")

        st.divider()
        st.subheader("SHOPPING CART")

        if st.session_state.cart:

            cart = st.session_state.cart

            cart_df = pd.DataFrame(cart)
            cart_df["total"] = (
                cart_df["price"] * cart_df["quantity"]
            )

            st.dataframe(
                cart_df[["name", "sku", "price", "quantity", "total"]],
                use_container_width=True
            )

            subtotal = sum(
                x["price"] * x["quantity"] for x in cart
            )

            discount = st.number_input(
                "DISCOUNT",
                min_value=0.0,
                max_value=max(0.0, float(subtotal)),
                value=0.0
            )

            payment = st.selectbox(
                "PAYMENT METHOD",
                ["Cash", "Bank Transfer", "Card", "JazzCash", "EasyPaisa"]
            )

            customer = st.text_input(
                "CUSTOMER NAME",
                value="Walk-in Customer"
            )

            total = subtotal - discount

            st.markdown(f"## TOTAL: {money(total)}")

            if st.button("COMPLETE SALE", use_container_width=True):

                if not cart:
                    st.error("Cart is empty. Add a product first.")
                    st.stop()
                if discount > subtotal:
                    st.error("Discount cannot be greater than subtotal.")
                    st.stop()

                con = connect()
                cur = con.cursor()

                try:

                    for item in cart:

                        cur.execute(
                            "SELECT stock FROM products WHERE id=?",
                            (item["id"],)
                        )

                        stock_row = cur.fetchone()

                        if (
                            stock_row is None
                            or stock_row[0] < item["quantity"]
                        ):
                            raise ValueError(
                                "Insufficient stock for " + item["name"]
                            )

                    invoice = "ZARF-" + secrets.token_hex(5).upper()
                    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

                    cur.execute("""
                        INSERT INTO sales
                        (invoice,customer,subtotal,discount,total,payment,date)
                        VALUES (?,?,?,?,?,?,?)
                    """, (
                        invoice, customer, subtotal,
                        discount, total, payment, now
                    ))

                    for item in cart:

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
                            UPDATE products
                            SET stock=stock-?
                            WHERE id=? AND stock>=?
                        """, (
                            item["quantity"],
                            item["id"],
                            item["quantity"]
                        ))

                        if cur.rowcount != 1:
                            raise ValueError("Stock update failed.")

                    con.commit()

                    st.session_state.last_receipt = {
                        "invoice": invoice,
                        "customer": customer,
                        "date": now,
                        "items": [dict(x) for x in cart],
                        "subtotal": subtotal,
                        "discount": discount,
                        "total": total,
                        "payment": payment
                    }

                    st.session_state.cart = []

                    st.success("SALE COMPLETED: " + invoice)
                    st.rerun()

                except Exception as e:
                    con.rollback()
                    st.error(str(e))

                finally:
                    con.close()

            if st.button("CLEAR CART"):
                st.session_state.cart = []
                st.rerun()

        else:
            st.info("Cart is empty.")

    # RECEIPT
    if st.session_state.last_receipt:

        receipt = st.session_state.last_receipt

        st.divider()
        st.subheader("PRINT LAST RECEIPT")

        rows = ""

        for item in receipt["items"]:
            rows += f"""
            <tr>
            <td>{item['name']}</td>
            <td>{item['quantity']}</td>
            <td>{item['price']:.2f}</td>
            </tr>
            """

        receipt_html = f"""
        <html>
        <head>
        <style>
        body {{
            width:72mm;
            margin:auto;
            padding:4mm;
            background:white;
            color:black;
            font-family:Arial;
        }}
        h2 {{text-align:center;}}
        table {{width:100%;font-size:11px;}}
        td {{padding:5px 1px;border-bottom:1px solid black;}}
        button {{width:100%;padding:10px;}}
        @media print {{
            button {{display:none;}}
        }}
        </style>
        </head>
        <body>
        <h2>ZARF</h2>
        <center>LADIES CLOTHING</center>
        <hr>
        <p>Invoice: {receipt['invoice']}</p>
        <p>Customer: {receipt['customer']}</p>
        <p>Date: {receipt['date']}</p>
        <hr>
        <table>
        <tr><th>Product</th><th>Qty</th><th>Price</th></tr>
        {rows}
        </table>
        <hr>
        <p>Subtotal: Rs. {receipt['subtotal']:.2f}</p>
        <p>Discount: Rs. {receipt['discount']:.2f}</p>
        <h3>Total: Rs. {receipt['total']:.2f}</h3>
        <p>Payment: {receipt['payment']}</p>
        <hr>
        <center>THANK YOU FOR SHOPPING</center>
        <button onclick="window.print()">PRINT RECEIPT</button>
        </body>
        </html>
        """

        components.html(receipt_html, height=500, scrolling=True)


# ==========================================
# CUSTOMERS
# ==========================================

elif page == "Customers":

    st.title("CUSTOMERS")

    with st.form("customer_form"):

        name = st.text_input("CUSTOMER NAME")
        phone = st.text_input("PHONE")
        address = st.text_area("ADDRESS")

        save = st.form_submit_button("ADD CUSTOMER")

    if save:

        if name.strip():

            execute("""
                INSERT INTO customers (name,phone,address)
                VALUES (?,?,?)
            """, (name, phone, address))

            st.success("Customer added.")
            st.rerun()

        else:
            st.error("Name is required.")

    st.dataframe(
        read_sql("SELECT * FROM customers ORDER BY id DESC"),
        use_container_width=True
    )


# ==========================================
# SUPPLIERS
# ==========================================

elif page == "Suppliers":

    st.title("SUPPLIERS")

    with st.form("supplier_form"):

        name = st.text_input("SUPPLIER NAME")
        phone = st.text_input("PHONE")
        address = st.text_area("ADDRESS")

        save = st.form_submit_button("ADD SUPPLIER")

    if save:

        if name.strip():

            execute("""
                INSERT INTO suppliers (name,phone,address)
                VALUES (?,?,?)
            """, (name, phone, address))

            st.success("Supplier added.")
            st.rerun()

        else:
            st.error("Supplier name is required.")

    st.dataframe(
        read_sql("SELECT * FROM suppliers ORDER BY id DESC"),
        use_container_width=True
    )


# ==========================================
# PURCHASES
# ==========================================

elif page == "Purchases":

    st.title("PURCHASE MANAGEMENT")

    products = read_sql("SELECT * FROM products")
    suppliers = read_sql("SELECT * FROM suppliers")

    if products.empty:
        st.warning("Add products first.")

    else:

        supplier_options = (
            suppliers["name"].tolist()
            if not suppliers.empty else ["Unknown"]
        )

        with st.form("purchase_form"):

            supplier = st.selectbox("SUPPLIER", supplier_options)

            product_id = st.selectbox(
                "PRODUCT",
                products["id"].tolist(),
                format_func=lambda x: products.loc[
                    products["id"] == x, "name"
                ].iloc[0]
            )

            quantity = st.number_input(
                "QUANTITY", min_value=1, step=1
            )

            cost = st.number_input(
                "UNIT COST", min_value=0.0
            )

            save = st.form_submit_button("RECORD PURCHASE")

        if save:

            product = products[
                products["id"] == product_id
            ].iloc[0]

            total = quantity * cost
            now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

            con = connect()
            cur = con.cursor()

            try:

                cur.execute("""
                    INSERT INTO purchases
                    (supplier,product,quantity,cost,total,date)
                    VALUES (?,?,?,?,?,?)
                """, (
                    supplier, product["name"],
                    quantity, cost, total, now
                ))

                cur.execute("""
                    UPDATE products
                    SET stock=stock+?,cost=?
                    WHERE id=?
                """, (quantity, cost, product_id))

                con.commit()

                st.success("Purchase recorded.")
                st.rerun()

            except Exception as e:
                con.rollback()
                st.error(str(e))

            finally:
                con.close()

    st.subheader("PURCHASE HISTORY")
    st.dataframe(
        read_sql("SELECT * FROM purchases ORDER BY id DESC"),
        use_container_width=True
    )


# ==========================================
# ONLINE ORDERS
# ==========================================

elif page == "Online Orders":

    st.title("ONLINE ORDERS")

    with st.form("online_order_form"):

        order_number = st.text_input("ORDER NUMBER")
        customer = st.text_input("CUSTOMER NAME")
        phone = st.text_input("PHONE")
        product = st.text_input("PRODUCT")
        quantity = st.number_input("QUANTITY", min_value=1)
        amount = st.number_input("AMOUNT", min_value=0.0)

        status = st.selectbox(
            "STATUS",
            [
                "Pending",
                "Confirmed",
                "Packed",
                "Dispatched",
                "Delivered",
                "Cancelled"
            ]
        )

        save = st.form_submit_button("SAVE ORDER")

    if save:

        if order_number.strip() and customer.strip() and product.strip():

            execute("""
                INSERT INTO online_orders
                (order_number,customer,phone,product,quantity,amount,status,date)
                VALUES (?,?,?,?,?,?,?,?)
            """, (
                order_number.strip(), customer.strip(), phone.strip(), product.strip(),
                int(quantity), float(amount), status,
                datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            ))

            st.success("Order saved.")
            st.rerun()

        else:
            st.error("Enter order number, customer and product.")

    orders = read_sql(
        "SELECT * FROM online_orders ORDER BY id DESC"
    )

    st.dataframe(orders, use_container_width=True)

    if not orders.empty:

        order_id = st.selectbox("SELECT ORDER ID", orders["id"].tolist())

        new_status = st.selectbox(
            "NEW STATUS",
            [
                "Pending",
                "Confirmed",
                "Packed",
                "Dispatched",
                "Delivered",
                "Cancelled"
            ],
            key="new_order_status"
        )

        if st.button("UPDATE ORDER"):

            execute(
                "UPDATE online_orders SET status=? WHERE id=?",
                (new_status, order_id)
            )

            st.success("Order updated.")
            st.rerun()


# ==========================================
# RETURNS
# ==========================================

elif page == "Returns":

    st.title("RETURNS & EXCHANGES")

    sales = read_sql("SELECT invoice FROM sales ORDER BY id DESC")
    all_items = read_sql("SELECT * FROM sale_items ORDER BY id DESC")

    if sales.empty or all_items.empty:
        st.info("No sales available for returns.")
    else:
        with st.form("return_form"):
            invoice = st.selectbox("INVOICE", sales["invoice"].tolist())
            invoice_items = all_items[all_items["invoice"] == invoice].copy()

            eligible = []
            for _, row in invoice_items.iterrows():
                returned = read_sql(
                    "SELECT COALESCE(SUM(quantity), 0) AS qty FROM returns WHERE invoice=? AND sku=?",
                    (invoice, str(row["sku"])),
                )
                already_returned = int(returned.iloc[0]["qty"] or 0)
                remaining = int(row["quantity"] or 0) - already_returned
                if remaining > 0:
                    eligible.append({"sku": str(row["sku"]), "name": str(row["product"]), "remaining": remaining})

            if eligible:
                sku_options = [item["sku"] for item in eligible]
                selected_sku = st.selectbox(
                    "PRODUCT",
                    sku_options,
                    format_func=lambda sku: next(
                        f"{item['name']} | SKU: {item['sku']} | Returnable: {item['remaining']}"
                        for item in eligible if item["sku"] == sku
                    ),
                )
                selected_info = next(item for item in eligible if item["sku"] == selected_sku)
                selected_row = invoice_items[invoice_items["sku"].astype(str) == selected_sku].iloc[0]
                quantity = st.number_input(
                    "RETURN QUANTITY", min_value=1,
                    max_value=int(selected_info["remaining"]), value=1, step=1,
                )
                reason = st.selectbox(
                    "REASON", ["Size Issue", "Damaged Product", "Wrong Product", "Other"]
                )
                restock = st.checkbox("RESTOCK RETURNED ITEM", value=True)
                save = st.form_submit_button("RECORD RETURN")
            else:
                selected_sku = None
                selected_row = None
                save = st.form_submit_button("NO RETURNABLE ITEMS", disabled=True)

        if save and selected_row is not None:
            amount = float(selected_row["price"] or 0) * int(quantity)
            con = connect()
            try:
                cur = con.cursor()
                cur.execute(
                    "INSERT INTO returns (invoice, product, sku, quantity, reason, amount, date) VALUES (?,?,?,?,?,?,?)",
                    (invoice, str(selected_row["product"]), selected_sku, int(quantity), reason,
                     amount, datetime.now().strftime("%Y-%m-%d %H:%M:%S")),
                )
                if restock:
                    cur.execute(
                        "UPDATE products SET stock=stock+? WHERE sku=?",
                        (int(quantity), selected_sku),
                    )
                con.commit()
                st.success("Return recorded successfully.")
                st.rerun()
            except Exception as e:
                con.rollback()
                st.error(f"Return could not be recorded: {e}")
            finally:
                con.close()

    st.subheader("RETURN HISTORY")
    st.dataframe(read_sql("SELECT * FROM returns ORDER BY id DESC"), use_container_width=True)


# ==========================================
# SALES HISTORY
# ==========================================

elif page == "Sales History":

    st.title("SALES HISTORY")

    sales = read_sql("SELECT * FROM sales ORDER BY id DESC")

    st.dataframe(sales, use_container_width=True)

    if not sales.empty:

        st.download_button(
            "DOWNLOAD SALES CSV",
            sales.to_csv(index=False).encode("utf-8"),
            "zarf_sales.csv",
            "text/csv"
        )

    st.divider()
    st.subheader("PROFIT REPORT")

    items = read_sql("SELECT * FROM sale_items")

    if not items.empty:

        items["gross_profit"] = (
            items["price"] - items["cost"]
        ) * items["quantity"]

        c1, c2 = st.columns(2)

        c1.metric(
            "GROSS PROFIT",
            money(items["gross_profit"].sum())
        )

        c2.metric(
            "COST OF GOODS SOLD",
            money(
                (items["cost"] * items["quantity"]).sum()
            )
        )

        st.dataframe(items, use_container_width=True)

    else:
        st.info("No sales recorded yet.")


# ==========================================
# SETTINGS
# ==========================================

elif page == "Settings":

    st.title("SETTINGS")

    st.subheader("CHANGE ADMIN PASSWORD")

    with st.form("password_form"):

        old_password = st.text_input(
            "CURRENT PASSWORD",
            type="password"
        )

        new_password = st.text_input(
            "NEW PASSWORD",
            type="password"
        )

        confirm_password = st.text_input(
            "CONFIRM PASSWORD",
            type="password"
        )

        save = st.form_submit_button("UPDATE PASSWORD")

    if save:

        old_hash = hashlib.sha256(
            old_password.encode()
        ).hexdigest()

        user = read_sql(
            "SELECT 1 AS valid FROM users WHERE username=? AND password=? LIMIT 1",
            ("admin", old_hash)
        )

        if user.empty:
            st.error("Current password is incorrect.")

        elif len(new_password) < 8:
            st.error("Password must have at least 8 characters.")

        elif new_password != confirm_password:
            st.error("Passwords do not match.")

        else:

            new_hash = hashlib.sha256(
                new_password.encode()
            ).hexdigest()

            execute(
                "UPDATE users SET password=? WHERE username='admin'",
                (new_hash,)
            )

            st.success("Password changed successfully.")

    st.divider()

    st.subheader("DATABASE INFORMATION")

    st.write("Database:", DB)
    st.write("Database engine: SQLite")

    st.warning(
        "Regularly back up your database. "
        "Do not delete the database file if you want to preserve your records."
    )

    st.divider()

    st.markdown("# ZARF")
    st.write("POS PRO | PURE BLACK & WHITE")
