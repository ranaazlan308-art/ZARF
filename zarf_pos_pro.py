
import streamlit as st
import os
import psycopg2
from psycopg2 import sql as pg_sql
import pandas as pd
import hashlib
import secrets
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

# Permanent cloud database: Supabase PostgreSQL.
# Configure either DATABASE_URL or the individual SUPABASE_DB_* secrets.
from urllib.parse import urlparse, unquote


def _secret_value(key, default=""):
    try:
        value = st.secrets.get(key, default)
        if value is None:
            return default
        return str(value).strip().strip('"').strip("'")
    except Exception:
        return os.environ.get(key, default)


def get_database_config():
    """Read a Supabase connection URL or separate connection settings."""
    url = _secret_value("DATABASE_URL") or _secret_value("SUPABASE_DB_URL")
    if url:
        url = url.strip()
        if url.startswith("postgres://"):
            url = "postgresql://" + url[len("postgres://"):]
        parsed = urlparse(url)
        if parsed.scheme not in ("postgres", "postgresql") or not parsed.hostname:
            raise RuntimeError(
                "DATABASE_URL format is invalid. Use the Supabase Session Pooler connection string."
            )
        return {
            "host": parsed.hostname,
            "port": parsed.port or 5432,
            "dbname": (parsed.path or "/postgres").lstrip("/") or "postgres",
            "user": unquote(parsed.username or ""),
            "password": unquote(parsed.password or ""),
            "sslmode": "require",
            "connect_timeout": 15,
            "application_name": "ZARF_POS_PRO",
        }

    # Separate secrets avoid URL-encoding problems in passwords containing @, #, %, etc.
    host = _secret_value("SUPABASE_DB_HOST")
    user = _secret_value("SUPABASE_DB_USER")
    password = _secret_value("SUPABASE_DB_PASSWORD")
    if host and user and password:
        try:
            port = int(_secret_value("SUPABASE_DB_PORT", "5432"))
        except ValueError:
            raise RuntimeError("SUPABASE_DB_PORT must be a number, usually 5432 or 6543.")
        return {
            "host": host,
            "port": port,
            "dbname": _secret_value("SUPABASE_DB_NAME", "postgres"),
            "user": user,
            "password": password,
            "sslmode": "require",
            "connect_timeout": 15,
            "application_name": "ZARF_POS_PRO",
        }

    raise RuntimeError(
        "Supabase database settings are missing. In Streamlit Cloud → App → Settings → Secrets, "
        "add DATABASE_URL with the Supabase Session Pooler connection string, or add "
        "SUPABASE_DB_HOST, SUPABASE_DB_USER, SUPABASE_DB_PASSWORD, SUPABASE_DB_PORT and SUPABASE_DB_NAME."
    )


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
# DATABASE - SUPABASE POSTGRESQL (PERSISTENT CLOUD STORAGE)
# ==========================================

class CursorAdapter:
    """Allow existing question-mark SQL placeholders with PostgreSQL."""
    def __init__(self, cursor):
        self._cursor = cursor

    def execute(self, query, params=None):
        query = query.replace("?", "%s")
        self._cursor.execute(query, params or ())
        return self

    def executemany(self, query, params):
        self._cursor.executemany(query.replace("?", "%s"), params)
        return self

    def fetchone(self): return self._cursor.fetchone()
    def fetchall(self): return self._cursor.fetchall()
    @property
    def rowcount(self): return self._cursor.rowcount
    def close(self): return self._cursor.close()

class ConnectionAdapter:
    def __init__(self, connection): self._connection = connection
    def cursor(self): return CursorAdapter(self._connection.cursor())
    def commit(self): return self._connection.commit()
    def rollback(self): return self._connection.rollback()
    def close(self): return self._connection.close()

def connect():
    try:
        raw = psycopg2.connect(**get_database_config())
        raw.autocommit = False
        return ConnectionAdapter(raw)
    except Exception as exc:
        message = str(exc).lower()
        if "password authentication failed" in message:
            hint = "Supabase database password/user ghalat hai. Session Pooler ka exact username aur password check karo."
        elif "could not translate host name" in message or "name or service not known" in message:
            hint = "Database host ghalat hai. Supabase → Connect → Session Pooler se host copy karo."
        elif "timeout" in message or "timed out" in message:
            hint = "Connection timeout. Supabase project active check karo aur Session Pooler (port 5432 ya 6543) use karo."
        elif "ssl" in message:
            hint = "SSL connection issue. Supabase connection mein SSL required hota hai; connection details dobara copy karo."
        else:
            hint = "Supabase connection details, project status, host, port aur password verify karo."
        raise RuntimeError(f"Supabase database connection failed. {hint} Technical detail: {exc}") from exc

def setup_database():
    statements = [
        """CREATE TABLE IF NOT EXISTS users (
            id BIGSERIAL PRIMARY KEY, username TEXT UNIQUE NOT NULL, password TEXT NOT NULL)""",
        """CREATE TABLE IF NOT EXISTS products (
            id BIGSERIAL PRIMARY KEY, name TEXT NOT NULL, category TEXT, size TEXT, color TEXT,
            cost DOUBLE PRECISION DEFAULT 0, price DOUBLE PRECISION DEFAULT 0, stock INTEGER DEFAULT 0)""",
        """CREATE TABLE IF NOT EXISTS customers (
            id BIGSERIAL PRIMARY KEY, name TEXT, phone TEXT, address TEXT)""",
        """CREATE TABLE IF NOT EXISTS suppliers (
            id BIGSERIAL PRIMARY KEY, name TEXT, phone TEXT, address TEXT)""",
        """CREATE TABLE IF NOT EXISTS purchases (
            id BIGSERIAL PRIMARY KEY, supplier TEXT, product TEXT, quantity INTEGER,
            cost DOUBLE PRECISION, total DOUBLE PRECISION, date TEXT)""",
        """CREATE TABLE IF NOT EXISTS sales (
            id BIGSERIAL PRIMARY KEY, invoice TEXT UNIQUE, customer TEXT, subtotal DOUBLE PRECISION,
            discount DOUBLE PRECISION, total DOUBLE PRECISION, payment TEXT, date TEXT)""",
        """CREATE TABLE IF NOT EXISTS sale_items (
            id BIGSERIAL PRIMARY KEY, invoice TEXT, product TEXT, quantity INTEGER,
            price DOUBLE PRECISION, cost DOUBLE PRECISION, total DOUBLE PRECISION)""",
        """CREATE TABLE IF NOT EXISTS online_orders (
            id BIGSERIAL PRIMARY KEY, order_number TEXT, customer TEXT, phone TEXT, product TEXT,
            quantity INTEGER, amount DOUBLE PRECISION, status TEXT, date TEXT)""",
        """CREATE TABLE IF NOT EXISTS returns (
            id BIGSERIAL PRIMARY KEY, invoice TEXT, product TEXT, quantity INTEGER,
            reason TEXT, amount DOUBLE PRECISION, date TEXT)""",
    ]
    con = connect()
    try:
        cur = con.cursor()
        for statement in statements: cur.execute(statement)
        # Safe upgrades for an older PostgreSQL ZARF database.
        migrations = {
            "products": {"category":"TEXT", "size":"TEXT", "color":"TEXT", "cost":"DOUBLE PRECISION DEFAULT 0", "price":"DOUBLE PRECISION DEFAULT 0", "stock":"INTEGER DEFAULT 0"},
            "sale_items": {"quantity":"INTEGER DEFAULT 0", "price":"DOUBLE PRECISION DEFAULT 0", "cost":"DOUBLE PRECISION DEFAULT 0", "total":"DOUBLE PRECISION DEFAULT 0"},
            "returns": {"quantity":"INTEGER DEFAULT 0", "reason":"TEXT", "amount":"DOUBLE PRECISION DEFAULT 0", "date":"TEXT"},
        }
        for table, columns in migrations.items():
            for column, definition in columns.items():
                cur.execute(f'ALTER TABLE {table} ADD COLUMN IF NOT EXISTS {column} {definition}')
        # SKU/barcode fields are no longer part of the POS.
        cur.execute("ALTER TABLE products DROP COLUMN IF EXISTS sku")
        cur.execute("ALTER TABLE sale_items DROP COLUMN IF EXISTS sku")
        cur.execute("ALTER TABLE returns DROP COLUMN IF EXISTS sku")
        cur.execute("SELECT id FROM users WHERE username=? LIMIT 1", ("admin",))
        if cur.fetchone() is None:
            default_hash = hashlib.sha256("admin123".encode("utf-8")).hexdigest()
            cur.execute("INSERT INTO users (username,password) VALUES (?,?)", ("admin", default_hash))
        con.commit()
    except Exception:
        con.rollback()
        raise
    finally:
        con.close()

def read_sql(query, params=()):
    con = connect()
    try:
        # Use the same adapter/placeholder handling as all other database queries.
        cur = con.cursor()
        cur.execute(query, params)
        columns = [item[0] for item in cur._cursor.description]
        rows = cur.fetchall()
        return pd.DataFrame(rows, columns=columns)
    finally:
        con.close()

def execute(query, params=()):
    con = connect()
    try:
        cur = con.cursor()
        cur.execute(query, params)
        con.commit()
        return None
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
    st.error("ZARF POS database connect/setup nahi ho saka.")
    st.warning(str(db_error))
    st.markdown("""
    **Supabase connection check:**
    1. Supabase project active hona chahiye.
    2. Supabase → Connect → **Session Pooler** se connection details copy karo.
    3. Streamlit Cloud → App → Settings → Secrets mein credentials sahi paste karo.
    4. Agar password mein special characters hain, individual `SUPABASE_DB_*` secrets use karo.
    """)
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
                "SELECT name,category,size,color,stock FROM products WHERE stock <= 5 ORDER BY stock ASC"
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
            category = st.text_input("CATEGORY")
            size = st.text_input("SIZE")
            color = st.text_input("COLOR")
            c1, c2, c3 = st.columns(3)
            cost = c1.number_input("COST PRICE", min_value=0.0)
            price = c2.number_input("SELLING PRICE", min_value=0.0)
            stock = c3.number_input("OPENING STOCK", min_value=0, step=1)
            save = st.form_submit_button("SAVE PRODUCT")
        if save:
            if not name.strip():
                st.error("Product name is required.")
            else:
                execute("""INSERT INTO products (name,category,size,color,cost,price,stock)
                           VALUES (?,?,?,?,?,?,?)""",
                        (name.strip(), category.strip(), size.strip(), color.strip(), cost, price, int(stock)))
                st.success("Product added successfully.")
                st.rerun()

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
            product_id = st.selectbox(
                "SELECT PRODUCT", products["id"].tolist(),
                format_func=lambda x: products.loc[products["id"] == x, "name"].iloc[0]
            )
            quantity = st.number_input("QUANTITY", min_value=1, value=1, step=1)
            add = st.form_submit_button("ADD TO CART")

        if add:
            product = products[products["id"] == product_id].iloc[0]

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
                cart_df[["name", "price", "quantity", "total"]],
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
                            (invoice,product,quantity,price,cost,total)
                            VALUES (?,?,?,?,?,?)
                        """, (
                            invoice, item["name"], item["quantity"],
                            item["price"], item["cost"], line_total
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
            options = []
            for product_name in invoice_items["product"].dropna().unique().tolist():
                sold_qty = int(invoice_items.loc[invoice_items["product"] == product_name, "quantity"].sum())
                returned_df = read_sql(
                    "SELECT COALESCE(SUM(quantity),0) AS qty FROM returns WHERE invoice=? AND product=?",
                    (invoice, product_name)
                )
                returned_qty = int(returned_df.iloc[0]["qty"] or 0)
                remaining = sold_qty - returned_qty
                if remaining > 0:
                    options.append({"name": product_name, "remaining": remaining})
            if options:
                names = [x["name"] for x in options]
                product_name = st.selectbox("PRODUCT", names,
                    format_func=lambda n: f"{n} | Returnable: {next(x['remaining'] for x in options if x['name'] == n)}")
                selected_info = next(x for x in options if x["name"] == product_name)
                selected_row = invoice_items[invoice_items["product"] == product_name].iloc[0]
                quantity = st.number_input("RETURN QUANTITY", min_value=1, max_value=int(selected_info["remaining"]), value=1, step=1)
                reason = st.selectbox("REASON", ["Size Issue", "Damaged Product", "Wrong Product", "Other"])
                restock = st.checkbox("RESTOCK RETURNED ITEM", value=True)
                save = st.form_submit_button("RECORD RETURN")
            else:
                selected_row = None
                save = st.form_submit_button("NO RETURNABLE ITEMS", disabled=True)
        if save and selected_row is not None:
            amount = float(selected_row["price"] or 0) * int(quantity)
            con = connect()
            try:
                cur = con.cursor()
                cur.execute("INSERT INTO returns (invoice,product,quantity,reason,amount,date) VALUES (?,?,?,?,?,?)",
                    (invoice, product_name, int(quantity), reason, amount, datetime.now().strftime("%Y-%m-%d %H:%M:%S")))
                if restock:
                    cur.execute("UPDATE products SET stock=stock+? WHERE name=?", (int(quantity), product_name))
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

    st.write("Database engine: Supabase PostgreSQL")
    st.success("Your records are stored in the cloud database and remain available after app restarts and redeployments.")

    st.divider()

    st.markdown("# ZARF")
    st.write("POS PRO | PURE BLACK & WHITE")
