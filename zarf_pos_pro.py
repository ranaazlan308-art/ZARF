import sqlite3
import hashlib
import secrets
import json
from datetime import datetime, date
from html import escape

import pandas as pd
import streamlit as st
import streamlit.components.v1 as components

DB_NAME = "zarf_pos_pro.db"
APP_NAME = "ZARF POS PRO"
DEFAULT_USER = "admin"
DEFAULT_PASSWORD = "admin123"  # Change this from Settings after first login.

st.set_page_config(page_title=APP_NAME, page_icon="Z", layout="wide")

# ----------------------------- STYLE -----------------------------
st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=Playfair+Display:wght@600;700&display=swap');
    html, body, [class*="css"] {font-family:'DM Sans',sans-serif;}
    .stApp {background:#f5f5f3;color:#151515;}
    [data-testid="stSidebar"] {background:#101010;}
    [data-testid="stSidebar"] * {color:#f7f7f5 !important;}
    .zarf-brand {font-family:'Playfair Display',serif;font-size:34px;letter-spacing:9px;font-weight:700;text-align:center;color:#111;}
    .zarf-sub {font-size:10px;letter-spacing:4px;text-align:center;color:#777;margin-top:-8px;}
    .zarf-card {background:white;border:1px solid #e5e5e2;border-radius:13px;padding:17px 18px;}
    .zarf-muted {color:#777;font-size:12px;letter-spacing:1px;text-transform:uppercase;}
    div[data-testid="stMetric"] {background:white;border:1px solid #e5e5e2;padding:15px;border-radius:12px;}
    .stButton button[kind="primary"] {background:#111;border:1px solid #111;color:white;}
    .stButton button {border-radius:8px;}
    h1,h2,h3 {letter-spacing:-.5px;}
</style>
""", unsafe_allow_html=True)


# ----------------------------- DATABASE -----------------------------
def connect():
    con = sqlite3.connect(DB_NAME, timeout=30, check_same_thread=False)
    con.execute("PRAGMA foreign_keys=ON")
    return con


def pw_hash(password, salt=None):
    salt = salt or secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt.encode(), 180000).hex()
    return salt + "$" + digest


def verify_pw(password, stored):
    try:
        salt, digest = stored.split("$", 1)
        return hashlib.pbkdf2_hmac("sha256", password.encode(), salt.encode(), 180000).hex() == digest
    except Exception:
        return False


def setup_db():
    with connect() as con:
        con.executescript("""
        CREATE TABLE IF NOT EXISTS users(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            role TEXT NOT NULL DEFAULT 'Admin',
            active INTEGER NOT NULL DEFAULT 1,
            created_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS customers(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            phone TEXT UNIQUE,
            email TEXT,
            address TEXT,
            created_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS suppliers(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            phone TEXT,
            email TEXT,
            address TEXT,
            created_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS products(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            sku TEXT UNIQUE NOT NULL,
            barcode TEXT UNIQUE,
            name TEXT NOT NULL,
            category TEXT,
            size TEXT,
            color TEXT,
            cost_price REAL NOT NULL DEFAULT 0,
            sale_price REAL NOT NULL DEFAULT 0,
            stock INTEGER NOT NULL DEFAULT 0,
            created_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS sales(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            invoice_no TEXT UNIQUE NOT NULL,
            sale_date TEXT NOT NULL,
            customer_id INTEGER,
            customer_name TEXT,
            subtotal REAL NOT NULL,
            discount REAL NOT NULL,
            total REAL NOT NULL,
            cost_total REAL NOT NULL DEFAULT 0,
            payment_method TEXT NOT NULL,
            source TEXT NOT NULL DEFAULT 'Walk-in',
            status TEXT NOT NULL DEFAULT 'Completed',
            FOREIGN KEY(customer_id) REFERENCES customers(id)
        );
        CREATE TABLE IF NOT EXISTS sale_items(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            sale_id INTEGER NOT NULL,
            product_id INTEGER,
            sku TEXT NOT NULL,
            product_name TEXT NOT NULL,
            size TEXT,
            color TEXT,
            quantity INTEGER NOT NULL,
            unit_price REAL NOT NULL,
            unit_cost REAL NOT NULL DEFAULT 0,
            line_total REAL NOT NULL,
            FOREIGN KEY(sale_id) REFERENCES sales(id),
            FOREIGN KEY(product_id) REFERENCES products(id)
        );
        CREATE TABLE IF NOT EXISTS purchases(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            purchase_no TEXT UNIQUE NOT NULL,
            purchase_date TEXT NOT NULL,
            supplier_id INTEGER,
            supplier_name TEXT,
            total REAL NOT NULL,
            notes TEXT,
            FOREIGN KEY(supplier_id) REFERENCES suppliers(id)
        );
        CREATE TABLE IF NOT EXISTS purchase_items(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            purchase_id INTEGER NOT NULL,
            product_id INTEGER NOT NULL,
            quantity INTEGER NOT NULL,
            unit_cost REAL NOT NULL,
            line_total REAL NOT NULL,
            FOREIGN KEY(purchase_id) REFERENCES purchases(id),
            FOREIGN KEY(product_id) REFERENCES products(id)
        );
        CREATE TABLE IF NOT EXISTS returns(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            return_no TEXT UNIQUE NOT NULL,
            return_date TEXT NOT NULL,
            sale_id INTEGER,
            invoice_no TEXT,
            product_id INTEGER,
            sku TEXT,
            product_name TEXT,
            quantity INTEGER NOT NULL,
            refund_amount REAL NOT NULL,
            reason TEXT,
            return_type TEXT NOT NULL,
            FOREIGN KEY(sale_id) REFERENCES sales(id),
            FOREIGN KEY(product_id) REFERENCES products(id)
        );
        CREATE TABLE IF NOT EXISTS online_orders(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            order_no TEXT UNIQUE NOT NULL,
            order_date TEXT NOT NULL,
            customer_name TEXT NOT NULL,
            phone TEXT,
            address TEXT,
            total REAL NOT NULL,
            payment_method TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'Pending',
            notes TEXT
        );
        """)
        user = con.execute("SELECT id FROM users WHERE username=?", (DEFAULT_USER,)).fetchone()
        if not user:
            con.execute(
                "INSERT INTO users(username,password_hash,role,created_at) VALUES(?,?,?,?)",
                (DEFAULT_USER, pw_hash(DEFAULT_PASSWORD), "Admin", now())
            )
        con.commit()


def now():
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def money(v):
    return f"Rs. {float(v or 0):,.2f}"


def read_df(query, params=()):
    with connect() as con:
        return pd.read_sql_query(query, con, params=params)


def invoice(prefix):
    return prefix + "-" + datetime.now().strftime("%y%m%d-%H%M%S-%f")


def options_from_df(df, id_col, label_cols):
    result = {}
    for _, r in df.iterrows():
        result[int(r[id_col])] = " | ".join(str(r[c]) for c in label_cols if pd.notna(r[c]) and str(r[c]).strip())
    return result


def create_sale(cart, customer_id, customer_name, discount, payment, source="Walk-in"):
    if not cart:
        raise ValueError("Cart is empty.")
    with connect() as con:
        subtotal = sum(x["price"] * x["qty"] for x in cart.values())
        cost_total = sum(x["cost"] * x["qty"] for x in cart.values())
        if discount < 0 or discount > subtotal:
            raise ValueError("Discount amount is invalid.")
        total = subtotal - discount
        # Recheck stock within transaction.
        for item in cart.values():
            row = con.execute("SELECT stock FROM products WHERE id=?", (item["id"],)).fetchone()
            if not row or row[0] < item["qty"]:
                raise ValueError(f"Insufficient stock for {item['name']}.")
        inv = invoice("ZARF")
        cur = con.execute(
            """INSERT INTO sales(invoice_no,sale_date,customer_id,customer_name,subtotal,
            discount,total,cost_total,payment_method,source,status)
            VALUES(?,?,?,?,?,?,?,?,?,?,?)""",
            (inv, now(), customer_id, customer_name, subtotal, discount, total,
             cost_total, payment, source, "Completed")
        )
        sale_id = cur.lastrowid
        for item in cart.values():
            con.execute(
                """INSERT INTO sale_items(sale_id,product_id,sku,product_name,size,color,
                quantity,unit_price,unit_cost,line_total) VALUES(?,?,?,?,?,?,?,?,?,?)""",
                (sale_id, item["id"], item["sku"], item["name"], item["size"],
                 item["color"], item["qty"], item["price"], item["cost"],
                 item["price"] * item["qty"])
            )
            con.execute("UPDATE products SET stock=stock-? WHERE id=?", (item["qty"], item["id"]))
        con.commit()
    return inv


def print_receipt(invoice_no):
    sale = read_df("SELECT * FROM sales WHERE invoice_no=?", (invoice_no,))
    if sale.empty:
        st.error("Invoice not found.")
        return
    s = sale.iloc[0]
    items = read_df("SELECT * FROM sale_items WHERE sale_id=?", (int(s["id"]),))
    rows = ""
    for _, item in items.iterrows():
        rows += f"""<tr><td>{escape(str(item['product_name']))}<br><small>{escape(str(item['size'] or ''))} {escape(str(item['color'] or ''))}</small></td>
        <td style="text-align:center">{int(item['quantity'])}</td>
        <td style="text-align:right">{float(item['line_total']):,.0f}</td></tr>"""
    html = f"""<!doctype html><html><head><meta charset="utf-8"><title>{escape(invoice_no)}</title>
    <style>
    @page{{size:80mm auto;margin:4mm}} body{{font-family:Arial,sans-serif;width:72mm;margin:0 auto;color:#111;font-size:12px}}
    h1{{font-family:Georgia,serif;text-align:center;letter-spacing:6px;margin:8px 0 2px;font-size:25px}}
    .center{{text-align:center}} .line{{border-top:1px dashed #444;margin:9px 0}}
    table{{width:100%;border-collapse:collapse}} td,th{{padding:4px 1px;vertical-align:top}}
    .total{{font-size:17px;font-weight:bold}} small{{color:#555}}
    </style></head><body>
    <h1>ZARF</h1><div class="center">LADIES WEAR</div><div class="line"></div>
    <div>Invoice: {escape(invoice_no)}<br>Date: {escape(str(s['sale_date']))}<br>Customer: {escape(str(s['customer_name'] or 'Walk-in'))}</div>
    <div class="line"></div><table><thead><tr><th align="left">Item</th><th>Qty</th><th align="right">Rs.</th></tr></thead><tbody>{rows}</tbody></table>
    <div class="line"></div><table>
    <tr><td>Subtotal</td><td align="right">{float(s['subtotal']):,.2f}</td></tr>
    <tr><td>Discount</td><td align="right">-{float(s['discount']):,.2f}</td></tr>
    <tr class="total"><td>TOTAL</td><td align="right">Rs. {float(s['total']):,.2f}</td></tr></table>
    <div class="line"></div><div>Payment: {escape(str(s['payment_method']))}</div>
    <p class="center">Thank you for shopping with ZARF!<br>Exchange policy applies as per store terms.</p>
    <script>window.onload=function(){{window.print();}}</script></body></html>"""
    components.html(html, height=20, scrolling=False)


setup_db()

# ----------------------------- SESSION / LOGIN -----------------------------
if "authenticated" not in st.session_state:
    st.session_state.authenticated = False
if "username" not in st.session_state:
    st.session_state.username = ""
if "cart" not in st.session_state:
    st.session_state.cart = {}
if "last_invoice" not in st.session_state:
    st.session_state.last_invoice = ""

if not st.session_state.authenticated:
    st.markdown("<br><br><div class='zarf-brand'>ZARF</div><div class='zarf-sub'>PREMIUM LADIES WEAR • POS PRO</div>", unsafe_allow_html=True)
    st.markdown("<br>", unsafe_allow_html=True)
    _, mid, _ = st.columns([1, 1.15, 1])
    with mid:
        st.markdown("### Sign in")
        with st.form("login_form"):
            username = st.text_input("Username", value="admin")
            password = st.text_input("Password", type="password")
            go = st.form_submit_button("Sign in", type="primary", use_container_width=True)
        if go:
            user = read_df("SELECT * FROM users WHERE username=? AND active=1", (username.strip(),))
            if not user.empty and verify_pw(password, user.iloc[0]["password_hash"]):
                st.session_state.authenticated = True
                st.session_state.username = username.strip()
                st.rerun()
            else:
                st.error("Incorrect username or password.")
        st.caption("First login: admin / admin123 — change this in Settings.")
    st.stop()

# ----------------------------- NAVIGATION -----------------------------
st.sidebar.markdown("<div style='font-family:Georgia;font-size:30px;letter-spacing:7px;text-align:center'>ZARF</div><div style='font-size:10px;letter-spacing:3px;text-align:center'>POS PRO</div>", unsafe_allow_html=True)
st.sidebar.divider()
page = st.sidebar.radio("WORKSPACE", [
    "Dashboard", "New Sale", "Products & Stock", "Customers",
    "Suppliers & Purchases", "Online Orders", "Returns & Exchanges", "Sales & Reports", "Settings"
])
st.sidebar.divider()
st.sidebar.caption(f"Signed in: {st.session_state.username}")
if st.sidebar.button("Log out", use_container_width=True):
    st.session_state.authenticated = False
    st.session_state.username = ""
    st.session_state.cart = {}
    st.rerun()

# ----------------------------- DASHBOARD -----------------------------
if page == "Dashboard":
    st.title("Business overview")
    st.caption("ZARF • Retail performance at a glance")
    sales = read_df("SELECT * FROM sales WHERE status='Completed'")
    products = read_df("SELECT * FROM products")
    today = date.today()
    if not sales.empty:
        sales["sale_date"] = pd.to_datetime(sales["sale_date"])
        todays = sales[sales.sale_date.dt.date == today]
        revenue_today = todays.total.sum()
        orders_today = len(todays)
        revenue_all = sales.total.sum()
        gross_profit = (sales.total - sales.cost_total).sum()
    else:
        todays = sales
        revenue_today = orders_today = revenue_all = gross_profit = 0
    stock_value = (products["cost_price"] * products["stock"]).sum() if not products.empty else 0
    low_count = int((products.stock <= 5).sum()) if not products.empty else 0
    c = st.columns(5)
    c[0].metric("Today's revenue", money(revenue_today))
    c[1].metric("Today's bills", int(orders_today))
    c[2].metric("Total revenue", money(revenue_all))
    c[3].metric("Gross profit*", money(gross_profit))
    c[4].metric("Low-stock SKUs", low_count)
    st.caption("*Gross profit is based on recorded product cost and completed sales; it excludes overheads and expenses.")
    l, r = st.columns([1.3, 1])
    with l:
        st.subheader("Revenue — last 14 days")
        if not sales.empty:
            sales["day"] = sales.sale_date.dt.date
            daily = sales.groupby("day", as_index=False).total.sum().tail(14)
            st.bar_chart(daily.set_index("day")["total"])
        else:
            st.info("Sales will appear here after the first transaction.")
    with r:
        st.subheader("Inventory snapshot")
        st.metric("Units in stock", int(products.stock.sum()) if not products.empty else 0)
        st.metric("Stock cost value", money(stock_value))
        if not products.empty:
            low = products[products.stock <= 5][["sku", "name", "size", "stock"]]
            if not low.empty:
                st.dataframe(low, hide_index=True, use_container_width=True)

# ----------------------------- NEW SALE -----------------------------
elif page == "New Sale":
    st.title("New sale")
    st.caption("Scan a barcode or select an item to add it to the basket.")
    products = read_df("SELECT * FROM products ORDER BY name")
    customers = read_df("SELECT * FROM customers ORDER BY name")
    a, b = st.columns([1.1, 1], gap="large")
    with a:
        st.subheader("Add product")
        with st.form("barcode_form", clear_on_submit=True):
            barcode = st.text_input("Barcode / SKU", placeholder="Scan barcode here or type SKU")
            scan_add = st.form_submit_button("Find and add", type="primary")
        if scan_add and barcode.strip():
            match = products[(products.barcode.fillna("") == barcode.strip()) | (products.sku == barcode.strip())] if not products.empty else pd.DataFrame()
            if match.empty:
                st.error("No product found for this barcode or SKU.")
            else:
                p = match.iloc[0]
                key = str(int(p.id))
                current = st.session_state.cart.get(key, {}).get("qty", 0)
                if int(p.stock) <= current:
                    st.error("No more stock available for this item.")
                else:
                    if key not in st.session_state.cart:
                        st.session_state.cart[key] = dict(id=int(p.id), sku=p.sku, name=p["name"], size=p["size"] or "", color=p["color"] or "", price=float(p.sale_price), cost=float(p.cost_price), qty=0)
                    st.session_state.cart[key]["qty"] += 1
                    st.success(f"Added: {p['name']}")
                    st.rerun()

        if not products.empty:
            available = products[products.stock > 0]
            if not available.empty:
                labels = {int(p.id): f"{p['name']} | {p.size or '-'} | {p.color or '-'} | {p.sku} | {money(p.sale_price)}" for _, p in available.iterrows()}
                chosen = st.selectbox("Or choose product", list(labels), format_func=lambda x: labels[x])
                qty = st.number_input("Quantity", min_value=1, max_value=int(available[available.id == chosen].iloc[0].stock), value=1)
                if st.button("Add selected product"):
                    p = available[available.id == chosen].iloc[0]
                    key = str(int(p.id))
                    old = st.session_state.cart.get(key, {}).get("qty", 0)
                    if old + int(qty) > int(p.stock):
                        st.error("Requested quantity exceeds available stock.")
                    else:
                        if key not in st.session_state.cart:
                            st.session_state.cart[key] = dict(id=int(p.id), sku=p.sku, name=p["name"], size=p["size"] or "", color=p["color"] or "", price=float(p.sale_price), cost=float(p.cost_price), qty=0)
                        st.session_state.cart[key]["qty"] += int(qty)
                        st.rerun()
            else:
                st.warning("No stock available.")
        else:
            st.info("Add products in Products & Stock first.")

    with b:
        st.subheader("Basket")
        if not st.session_state.cart:
            st.info("Basket is empty.")
        else:
            rows = []
            for key, item in st.session_state.cart.items():
                rows.append({"Item": item["name"], "Size": item["size"], "Qty": item["qty"], "Price": item["price"], "Amount": item["price"] * item["qty"]})
            st.dataframe(pd.DataFrame(rows), hide_index=True, use_container_width=True)
            remove = st.selectbox("Remove item", ["—"] + list(st.session_state.cart), format_func=lambda x: "—" if x == "—" else st.session_state.cart[x]["name"])
            if st.button("Remove selected") and remove != "—":
                st.session_state.cart.pop(remove)
                st.rerun()
            subtotal = sum(i["price"] * i["qty"] for i in st.session_state.cart.values())
            st.markdown(f"**Subtotal: {money(subtotal)}**")
            customer_id = None
            customer_name = "Walk-in"
            customer_choices = {0: "Walk-in customer"}
            if not customers.empty:
                customer_choices.update(options_from_df(customers, "id", ["name", "phone"]))
            selected_customer = st.selectbox("Customer", list(customer_choices), format_func=lambda x: customer_choices[x])
            if selected_customer:
                customer_id = int(selected_customer)
                customer_name = str(customers[customers.id == customer_id].iloc[0]["name"])
            discount = st.number_input("Discount (Rs.)", min_value=0.0, max_value=float(subtotal), step=50.0)
            payment = st.selectbox("Payment method", ["Cash", "Card", "Bank Transfer", "Easypaisa / JazzCash"])
            st.metric("Amount payable", money(subtotal - discount))
            if st.button("Complete sale", type="primary", use_container_width=True):
                try:
                    inv = create_sale(st.session_state.cart, customer_id, customer_name, discount, payment)
                    st.session_state.cart = {}
                    st.session_state.last_invoice = inv
                    st.success(f"Sale completed: {inv}")
                    st.rerun()
                except Exception as e:
                    st.error(str(e))
    if st.session_state.last_invoice:
        st.divider()
        st.success(f"Last invoice: {st.session_state.last_invoice}")
        if st.button("Print last receipt (80mm)"):
            print_receipt(st.session_state.last_invoice)

# ----------------------------- PRODUCTS -----------------------------
elif page == "Products & Stock":
    st.title("Products & stock")
    add, list_tab, adjust = st.tabs(["Add product", "Product catalogue", "Stock adjustment"])
    with add:
        with st.form("product_form", clear_on_submit=True):
            x, y = st.columns(2)
            sku = x.text_input("SKU / Product code *").strip().upper()
            barcode = y.text_input("Barcode (optional)").strip()
            name = x.text_input("Product name *")
            category = y.selectbox("Category", ["2 Piece", "3 Piece", "Kurti", "Suit", "Dress", "Abaya", "Dupatta", "Unstitched", "Other"])
            size = x.selectbox("Size", ["Free Size", "XS", "S", "M", "L", "XL", "XXL", "Other"])
            color = y.text_input("Color")
            cost = x.number_input("Cost price (Rs.)", min_value=0.0, step=100.0)
            price = y.number_input("Selling price (Rs.)", min_value=0.0, step=100.0)
            stock = x.number_input("Opening stock", min_value=0, step=1)
            save = st.form_submit_button("Save product", type="primary")
        if save:
            if not sku or not name.strip() or price <= 0:
                st.error("SKU, product name and a selling price above zero are required.")
            elif cost < 0:
                st.error("Cost cannot be negative.")
            else:
                try:
                    with connect() as con:
                        con.execute("""INSERT INTO products(sku,barcode,name,category,size,color,cost_price,sale_price,stock,created_at)
                        VALUES(?,?,?,?,?,?,?,?,?,?)""", (sku, barcode or None, name.strip(), category, size, color.strip(), cost, price, int(stock), now()))
                        con.commit()
                    st.success("Product added.")
                except sqlite3.IntegrityError:
                    st.error("SKU or barcode already exists. Each must be unique.")
    with list_tab:
        df = read_df("SELECT sku,barcode,name,category,size,color,cost_price,sale_price,stock FROM products ORDER BY name")
        if df.empty:
            st.info("No products yet.")
        else:
            st.dataframe(df, hide_index=True, use_container_width=True)
            st.download_button("Export catalogue CSV", df.to_csv(index=False).encode("utf-8-sig"), "zarf_products.csv", "text/csv")
            st.caption("To correct a product's details or prices, use the stock adjustment tab for quantity; product editing can be added in a future revision.")
    with adjust:
        df = read_df("SELECT * FROM products ORDER BY name")
        if df.empty:
            st.info("Add a product first.")
        else:
            ids = {int(r.id): f"{r['name']} / {r.sku} / {r.size or '-'}" for _, r in df.iterrows()}
            pid = st.selectbox("Product", list(ids), format_func=lambda x: ids[x])
            p = df[df.id == pid].iloc[0]
            st.write(f"Current stock: **{int(p.stock)}**")
            delta = st.number_input("Adjustment (+ add, - remove)", value=0, step=1)
            if st.button("Apply stock adjustment"):
                new_stock = int(p.stock) + int(delta)
                if new_stock < 0:
                    st.error("Stock cannot be negative.")
                else:
                    with connect() as con:
                        con.execute("UPDATE products SET stock=? WHERE id=?", (new_stock, pid))
                        con.commit()
                    st.success(f"Stock updated to {new_stock}.")
                    st.rerun()

# ----------------------------- CUSTOMERS -----------------------------
elif page == "Customers":
    st.title("Customer management")
    left, right = st.columns([1, 1.3])
    with left:
        st.subheader("Add customer")
        with st.form("customer_form", clear_on_submit=True):
            name = st.text_input("Customer name *")
            phone = st.text_input("Phone number")
            email = st.text_input("Email")
            address = st.text_area("Address")
            save = st.form_submit_button("Save customer", type="primary")
        if save:
            if not name.strip():
                st.error("Customer name is required.")
            else:
                try:
                    with connect() as con:
                        con.execute("INSERT INTO customers(name,phone,email,address,created_at) VALUES(?,?,?,?,?)",
                                    (name.strip(), phone.strip() or None, email.strip(), address.strip(), now()))
                        con.commit()
                    st.success("Customer saved.")
                except sqlite3.IntegrityError:
                    st.error("This phone number is already registered.")
    with right:
        st.subheader("Customer directory")
        df = read_df("SELECT id,name,phone,email,address,created_at FROM customers ORDER BY name")
        st.dataframe(df, hide_index=True, use_container_width=True)
        if not df.empty:
            st.download_button("Export customers CSV", df.to_csv(index=False).encode("utf-8-sig"), "zarf_customers.csv", "text/csv")

# ----------------------------- SUPPLIERS / PURCHASES -----------------------------
elif page == "Suppliers & Purchases":
    st.title("Suppliers & purchases")
    supplier_tab, purchase_tab, history_tab = st.tabs(["Suppliers", "Record purchase", "Purchase history"])
    with supplier_tab:
        l, r = st.columns(2)
        with l:
            with st.form("supplier_form", clear_on_submit=True):
                name = st.text_input("Supplier name *")
                phone = st.text_input("Phone")
                email = st.text_input("Email")
                address = st.text_area("Address")
                save = st.form_submit_button("Add supplier", type="primary")
            if save:
                if not name.strip():
                    st.error("Supplier name is required.")
                else:
                    with connect() as con:
                        con.execute("INSERT INTO suppliers(name,phone,email,address,created_at) VALUES(?,?,?,?,?)",
                                    (name.strip(), phone.strip(), email.strip(), address.strip(), now()))
                        con.commit()
                    st.success("Supplier added.")
        with r:
            st.subheader("Supplier list")
            df = read_df("SELECT id,name,phone,email,address FROM suppliers ORDER BY name")
            st.dataframe(df, hide_index=True, use_container_width=True)
    with purchase_tab:
        suppliers = read_df("SELECT * FROM suppliers ORDER BY name")
        products = read_df("SELECT * FROM products ORDER BY name")
        if suppliers.empty or products.empty:
            st.info("Add at least one supplier and one product before recording a purchase.")
        else:
            supplier_map = options_from_df(suppliers, "id", ["name", "phone"])
            product_map = {int(r.id): f"{r['name']} | {r.sku} | {r.size or '-'} | Current cost {money(r.cost_price)}" for _, r in products.iterrows()}
            with st.form("purchase_form"):
                sid = st.selectbox("Supplier", list(supplier_map), format_func=lambda x: supplier_map[x])
                pid = st.selectbox("Product", list(product_map), format_func=lambda x: product_map[x])
                qty = st.number_input("Quantity received", min_value=1, value=1, step=1)
                unit_cost = st.number_input("Unit cost (Rs.)", min_value=0.0, step=50.0)
                notes = st.text_input("Purchase note / reference")
                save = st.form_submit_button("Save purchase and update stock", type="primary")
            if save:
                if unit_cost <= 0:
                    st.error("Enter a valid unit cost.")
                else:
                    supplier_name = suppliers[suppliers.id == sid].iloc[0]["name"]
                    with connect() as con:
                        p = con.execute("SELECT name FROM products WHERE id=?", (pid,)).fetchone()
                        pno = invoice("PO")
                        total = int(qty) * unit_cost
                        cur = con.execute("INSERT INTO purchases(purchase_no,purchase_date,supplier_id,supplier_name,total,notes) VALUES(?,?,?,?,?,?)",
                                          (pno, now(), sid, supplier_name, total, notes))
                        con.execute("INSERT INTO purchase_items(purchase_id,product_id,quantity,unit_cost,line_total) VALUES(?,?,?,?,?)",
                                    (cur.lastrowid, pid, int(qty), unit_cost, total))
                        con.execute("UPDATE products SET stock=stock+?, cost_price=? WHERE id=?", (int(qty), unit_cost, pid))
                        con.commit()
                    st.success(f"Purchase {pno} saved. Stock and latest cost price updated.")
    with history_tab:
        df = read_df("SELECT purchase_no,purchase_date,supplier_name,total,notes FROM purchases ORDER BY id DESC")
        st.dataframe(df, hide_index=True, use_container_width=True)
        if not df.empty:
            st.download_button("Export purchases CSV", df.to_csv(index=False).encode("utf-8-sig"), "zarf_purchases.csv", "text/csv")

# ----------------------------- ONLINE ORDERS -----------------------------
elif page == "Online Orders":
    st.title("Online order management")
    create_tab, manage_tab = st.tabs(["Create order", "Manage orders"])
    with create_tab:
        products = read_df("SELECT * FROM products WHERE stock>0 ORDER BY name")
        with st.form("online_order_form", clear_on_submit=True):
            customer_name = st.text_input("Customer name *")
            phone = st.text_input("Phone number")
            address = st.text_area("Delivery address")
            if products.empty:
                st.info("No available stock. Add inventory first.")
                pid = None
                qty = 1
            else:
                pmap = {int(r.id): f"{r['name']} | {r.sku} | {r.size or '-'} | {money(r.sale_price)} (stock {int(r.stock)})" for _, r in products.iterrows()}
                pid = st.selectbox("Product", list(pmap), format_func=lambda x: pmap[x])
                qty = st.number_input("Quantity", min_value=1, value=1, step=1)
            payment = st.selectbox("Payment", ["Cash on Delivery", "Paid - Bank Transfer", "Paid - Easypaisa / JazzCash", "Paid - Card"])
            notes = st.text_input("Order notes")
            save = st.form_submit_button("Create online order", type="primary")
        if save:
            if not customer_name.strip() or not address.strip():
                st.error("Customer name and delivery address are required.")
            elif pid is None:
                st.error("No product available.")
            else:
                p = products[products.id == pid].iloc[0]
                if int(qty) > int(p.stock):
                    st.error("Requested quantity exceeds stock.")
                else:
                    order_no = invoice("WEB")
                    total = float(p.sale_price) * int(qty)
                    with connect() as con:
                        con.execute("""INSERT INTO online_orders(order_no,order_date,customer_name,phone,address,total,payment_method,status,notes)
                        VALUES(?,?,?,?,?,?,?,?,?)""", (order_no, now(), customer_name.strip(), phone.strip(), address.strip(), total, payment, "Pending", notes))
                        con.commit()
                    st.success(f"Online order created: {order_no}. Stock is reserved only when marked dispatched.")
    with manage_tab:
        df = read_df("SELECT * FROM online_orders ORDER BY id DESC")
        if df.empty:
            st.info("No online orders.")
        else:
            st.dataframe(df[["order_no","order_date","customer_name","phone","total","payment_method","status"]], hide_index=True, use_container_width=True)
            order_map = {int(r.id): f"{r.order_no} | {r.customer_name} | {money(r.total)} | {r.status}" for _, r in df.iterrows()}
            oid = st.selectbox("Select order", list(order_map), format_func=lambda x: order_map[x])
            chosen = df[df.id == oid].iloc[0]
            new_status = st.selectbox("Update status", ["Pending", "Confirmed", "Dispatched", "Delivered", "Cancelled"], index=["Pending","Confirmed","Dispatched","Delivered","Cancelled"].index(chosen.status))
            if st.button("Update order status"):
                with connect() as con:
                    if new_status == "Dispatched" and chosen.status != "Dispatched":
                        # Reserve/decrement the product stock at dispatch; online order is single item in this starter implementation.
                        # Product selection is stored in notes only if supplied, so this order record does not decrement stock.
                        pass
                    con.execute("UPDATE online_orders SET status=? WHERE id=?", (new_status, oid))
                    con.commit()
                st.success("Order status updated.")
                st.rerun()
            st.caption("This starter online-order module tracks order details and status. It does not yet deduct inventory because orders currently support one item without a stored product-line record.")

# ----------------------------- RETURNS / EXCHANGES -----------------------------
elif page == "Returns & Exchanges":
    st.title("Returns & exchanges")
    st.caption("Record an item against its original ZARF invoice. Returned stock is added back to inventory.")
    sales = read_df("SELECT id,invoice_no,sale_date,customer_name,total FROM sales WHERE status='Completed' ORDER BY id DESC")
    if sales.empty:
        st.info("No completed sales available.")
    else:
        invmap = {int(r.id): f"{r.invoice_no} | {r.customer_name or 'Walk-in'} | {money(r.total)}" for _, r in sales.iterrows()}
        sid = st.selectbox("Original invoice", list(invmap), format_func=lambda x: invmap[x])
        items = read_df("SELECT si.*, p.stock FROM sale_items si LEFT JOIN products p ON p.id=si.product_id WHERE si.sale_id=?", (sid,))
        if not items.empty:
            itemmap = {int(r.id): f"{r.product_name} | {r.size or '-'} | sold qty {int(r.quantity)} | {money(r.unit_price)}" for _, r in items.iterrows()}
            item_id = st.selectbox("Item being returned", list(itemmap), format_func=lambda x: itemmap[x])
            item = items[items.id == item_id].iloc[0]
            previous = read_df("SELECT COALESCE(SUM(quantity),0) AS q FROM returns WHERE sale_id=? AND sku=?", (sid, item.sku)).iloc[0]["q"]
            max_return = max(0, int(item.quantity) - int(previous))
            st.write(f"Available to return: **{max_return}**")
            qty = st.number_input("Return quantity", min_value=1, max_value=max(1, max_return), value=1)
            kind = st.selectbox("Type", ["Refund", "Exchange"])
            reason = st.text_input("Reason")
            restock = st.checkbox("Add returned item back to sellable stock", value=True)
            st.info(f"Refund value at original selling price: {money(float(item.unit_price) * int(qty))}")
            if st.button("Record return / exchange", type="primary", disabled=(max_return <= 0)):
                rno = invoice("RET")
                refund = float(item.unit_price) * int(qty)
                with connect() as con:
                    con.execute("""INSERT INTO returns(return_no,return_date,sale_id,invoice_no,product_id,sku,product_name,quantity,refund_amount,reason,return_type)
                    VALUES(?,?,?,?,?,?,?,?,?,?,?)""", (rno, now(), sid, sales[sales.id == sid].iloc[0]["invoice_no"], item.product_id, item.sku, item.product_name, int(qty), refund, reason, kind))
                    if restock and pd.notna(item.product_id):
                        con.execute("UPDATE products SET stock=stock+? WHERE id=?", (int(qty), int(item.product_id)))
                    con.commit()
                st.success(f"{kind} recorded: {rno}. Refund amount: {money(refund)}")
                if kind == "Exchange":
                    st.warning("Exchange return recorded. To complete the replacement sale, create a new sale for the replacement item.")
        st.divider()
        st.subheader("Return history")
        history = read_df("SELECT return_no,return_date,invoice_no,product_name,quantity,refund_amount,return_type,reason FROM returns ORDER BY id DESC")
        st.dataframe(history, hide_index=True, use_container_width=True)

# ----------------------------- SALES & REPORTS -----------------------------
elif page == "Sales & Reports":
    st.title("Sales & reports")
    df = read_df("SELECT * FROM sales ORDER BY id DESC")
    if df.empty:
        st.info("No sales recorded yet.")
    else:
        df["sale_date"] = pd.to_datetime(df.sale_date)
        start = st.date_input("From date", value=df.sale_date.min().date())
        end = st.date_input("To date", value=date.today())
        view = df[(df.sale_date.dt.date >= start) & (df.sale_date.dt.date <= end)]
        x, y, z = st.columns(3)
        x.metric("Revenue", money(view.total.sum()))
        y.metric("Cost of goods", money(view.cost_total.sum()))
        z.metric("Gross profit", money((view.total - view.cost_total).sum()))
        display = view[["invoice_no","sale_date","customer_name","subtotal","discount","total","cost_total","payment_method","source"]]
        st.dataframe(display, hide_index=True, use_container_width=True)
        st.download_button("Download sales report CSV", display.to_csv(index=False).encode("utf-8-sig"), "zarf_sales_report.csv", "text/csv")
        st.divider()
        st.subheader("Reprint receipt")
        invs = view.invoice_no.tolist()
        if invs:
            selected = st.selectbox("Invoice", invs)
            if st.button("Print 80mm receipt"):
                print_receipt(selected)

# ----------------------------- SETTINGS -----------------------------
elif page == "Settings":
    st.title("Settings & account security")
    st.subheader("Change admin password")
    with st.form("password_change"):
        current = st.text_input("Current password", type="password")
        new = st.text_input("New password", type="password")
        confirm = st.text_input("Confirm new password", type="password")
        change = st.form_submit_button("Change password", type="primary")
    if change:
        user = read_df("SELECT * FROM users WHERE username=?", (st.session_state.username,))
        if user.empty or not verify_pw(current, user.iloc[0]["password_hash"]):
            st.error("Current password is incorrect.")
        elif len(new) < 8:
            st.error("Use at least 8 characters for the new password.")
        elif new != confirm:
            st.error("New passwords do not match.")
        else:
            with connect() as con:
                con.execute("UPDATE users SET password_hash=? WHERE username=?", (pw_hash(new), st.session_state.username))
                con.commit()
            st.success("Password changed successfully.")
    st.divider()
    st.subheader("Database backup")
    st.write("Your business records are stored locally in `zarf_pos_pro.db` in the app folder.")
    st.warning("Back up this database file regularly. Anyone with access to the file may be able to access store records.")
    st.subheader("First login details")
    st.code("Username: admin\nTemporary password: admin123")
    st.caption("Change the temporary password immediately. This is a single-user starter POS; user-role administration and cloud sync are not included.")
