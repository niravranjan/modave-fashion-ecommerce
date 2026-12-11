"""Core business logic, validation, auth sessions, cart, and transactional checkout for MODAVÉ."""

from __future__ import annotations

import json
import re
import secrets
import sqlite3
from datetime import datetime, timedelta, timezone
from typing import Any

from werkzeug.security import check_password_hash, generate_password_hash

from config import Config
from db import db_session, get_connection

EMAIL_RE = re.compile(r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$")
PIN_RE = re.compile(r"^[1-9][0-9]{5}$")
PHONE_RE = re.compile(r"^[6-9][0-9]{9}$")

ALLOWED_CATEGORIES = ("Men", "Women", "Kids", "Accessories")

INDIAN_STATES = [
    "Andhra Pradesh",
    "Arunachal Pradesh",
    "Assam",
    "Bihar",
    "Chhattisgarh",
    "Delhi",
    "Goa",
    "Gujarat",
    "Haryana",
    "Himachal Pradesh",
    "Jharkhand",
    "Karnataka",
    "Kerala",
    "Madhya Pradesh",
    "Maharashtra",
    "Manipur",
    "Meghalaya",
    "Mizoram",
    "Nagaland",
    "Odisha",
    "Punjab",
    "Rajasthan",
    "Sikkim",
    "Tamil Nadu",
    "Telangana",
    "Tripura",
    "Uttar Pradesh",
    "Uttarakhand",
    "West Bengal",
]


class ServiceError(Exception):
    """Domain validation or business rule error with HTTP status code."""

    def __init__(self, message: str, status_code: int = 400) -> None:
        super().__init__(message)
        self.message = message
        self.status_code = status_code


def format_inr(amount: int | float) -> str:
    """Format an integer amount in Indian Rupees with Indian numbering commas."""
    value = int(round(amount))
    negative = value < 0
    s = str(abs(value))
    if len(s) > 3:
        last3 = s[-3:]
        rest = s[:-3]
        groups = []
        while len(rest) > 2:
            groups.append(rest[-2:])
            rest = rest[:-2]
        if rest:
            groups.append(rest)
        formatted = ",".join(reversed(groups)) + "," + last3
    else:
        formatted = s
    return f"-₹{formatted}" if negative else f"₹{formatted}"


def normalize_phone(raw_phone: str) -> str:
    """Strip spaces, hyphens, and optional +91/0 prefix from an Indian mobile number."""
    digits = re.sub(r"[\s\-()]+", "", raw_phone.strip())
    if digits.startswith("+91"):
        digits = digits[3:]
    elif digits.startswith("91") and len(digits) == 12:
        digits = digits[2:]
    elif digits.startswith("0") and len(digits) == 11:
        digits = digits[1:]
    return digits


def validate_email(email: str) -> str | None:
    """Return error message if email is invalid, else None."""
    cleaned = email.strip().lower()
    if not cleaned or not EMAIL_RE.match(cleaned):
        return "Please enter a valid email address."
    return None


def validate_password(password: str) -> str | None:
    """Enforce reasonable password strength (at least 8 chars with letter and digit)."""
    if len(password) < 8:
        return "Password must be at least 8 characters long."
    if not re.search(r"[A-Za-z]", password) or not re.search(r"[0-9]", password):
        return "Password must contain at least one letter and one number."
    return None


def compute_shipping(subtotal: int) -> int:
    """Return ₹0 for empty cart or orders above threshold, else standard shipping fee."""
    if subtotal <= 0:
        return 0
    if subtotal > Config.FREE_SHIPPING_THRESHOLD:
        return 0
    return Config.STANDARD_SHIPPING_FEE


# ---------------------------------------------------------------------------
# Authentication & Server-Managed Sessions
# ---------------------------------------------------------------------------


def register_user(
    name: str,
    email: str,
    password: str,
    confirm_password: str,
    phone: str = "",
    db_path: str | None = None,
) -> dict[str, Any]:
    """Validate input, hash password securely, and create a new customer account."""
    clean_name = name.strip()
    clean_email = email.strip().lower()
    clean_phone = normalize_phone(phone) if phone.strip() else ""

    if len(clean_name) < 2:
        raise ServiceError("Full name must be at least 2 characters long.", 400)
    if err := validate_email(clean_email):
        raise ServiceError(err, 400)
    if err := validate_password(password):
        raise ServiceError(err, 400)
    if password != confirm_password:
        raise ServiceError("Passwords do not match.", 400)
    if clean_phone and not PHONE_RE.match(clean_phone):
        raise ServiceError("Please enter a valid 10-digit Indian mobile number.", 400)

    pw_hash = generate_password_hash(password)

    with db_session(db_path) as conn:
        existing = conn.execute(
            "SELECT id FROM users WHERE email = ?", (clean_email,)
        ).fetchone()
        if existing:
            raise ServiceError("An account with this email already exists.", 409)

        cur = conn.execute(
            """
            INSERT INTO users (name, email, password_hash, phone)
            VALUES (?, ?, ?, ?)
            """,
            (clean_name, clean_email, pw_hash, clean_phone),
        )
        user_row = conn.execute(
            "SELECT id, name, email, phone, created_at FROM users WHERE id = ?",
            (cur.lastrowid,),
        ).fetchone()
        return dict(user_row)


def authenticate_user(
    email: str, password: str, db_path: str | None = None
) -> dict[str, Any]:
    """Verify credentials against hashed password and return user record."""
    clean_email = email.strip().lower()
    if not clean_email or not password:
        raise ServiceError("Email and password are required.", 400)

    conn = get_connection(db_path)
    try:
        user = conn.execute(
            "SELECT id, name, email, password_hash, phone, created_at FROM users WHERE email = ?",
            (clean_email,),
        ).fetchone()
        if not user or not check_password_hash(user["password_hash"], password):
            raise ServiceError("Invalid email or password.", 401)

        return {
            "id": user["id"],
            "name": user["name"],
            "email": user["email"],
            "phone": user["phone"],
            "created_at": user["created_at"],
        }
    finally:
        conn.close()


def create_session(user_id: int, db_path: str | None = None) -> str:
    """Create a server-side session token stored in SQLite."""
    token = secrets.token_urlsafe(32)
    expires_at = (
        datetime.now(timezone.utc) + timedelta(days=Config.SESSION_TTL_DAYS)
    ).strftime("%Y-%m-%d %H:%M:%S")
    with db_session(db_path) as conn:
        conn.execute(
            "INSERT INTO sessions (token, user_id, expires_at) VALUES (?, ?, ?)",
            (token, user_id, expires_at),
        )
    return token


def get_user_by_session(
    token: str | None, db_path: str | None = None
) -> dict[str, Any] | None:
    """Look up an active server-managed session and return the user, or None."""
    if not token:
        return None
    now_str = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
    conn = get_connection(db_path)
    try:
        row = conn.execute(
            """
            SELECT u.id, u.name, u.email, u.phone, u.created_at, s.expires_at
            FROM sessions s
            JOIN users u ON u.id = s.user_id
            WHERE s.token = ?
            """,
            (token,),
        ).fetchone()
        if not row:
            return None
        if row["expires_at"] <= now_str:
            conn.execute("DELETE FROM sessions WHERE token = ?", (token,))
            conn.commit()
            return None
        return {
            "id": row["id"],
            "name": row["name"],
            "email": row["email"],
            "phone": row["phone"],
            "created_at": row["created_at"],
        }
    finally:
        conn.close()


def destroy_session(token: str | None, db_path: str | None = None) -> None:
    """Remove a session token from the server store."""
    if not token:
        return
    with db_session(db_path) as conn:
        conn.execute("DELETE FROM sessions WHERE token = ?", (token,))


def update_user_profile(
    user_id: int,
    name: str,
    phone: str = "",
    db_path: str | None = None,
) -> dict[str, Any]:
    """Update authenticated customer profile fields."""
    clean_name = name.strip()
    clean_phone = normalize_phone(phone) if phone.strip() else ""
    if len(clean_name) < 2:
        raise ServiceError("Full name must be at least 2 characters long.", 400)
    if clean_phone and not PHONE_RE.match(clean_phone):
        raise ServiceError("Please enter a valid 10-digit Indian mobile number.", 400)

    with db_session(db_path) as conn:
        conn.execute(
            "UPDATE users SET name = ?, phone = ? WHERE id = ?",
            (clean_name, clean_phone, user_id),
        )
        row = conn.execute(
            "SELECT id, name, email, phone, created_at FROM users WHERE id = ?",
            (user_id,),
        ).fetchone()
        return dict(row)


# ---------------------------------------------------------------------------
# Catalogue & Product Queries
# ---------------------------------------------------------------------------


def _serialize_product(row: sqlite3.Row) -> dict[str, Any]:
    data = dict(row)
    try:
        data["gallery_images"] = json.loads(data.get("gallery_images") or "[]")
    except json.JSONDecodeError:
        data["gallery_images"] = [data["image"]]
    if not data["gallery_images"]:
        data["gallery_images"] = [data["image"]]
    data["price_formatted"] = format_inr(data["price"])
    data["compare_at_price_formatted"] = (
        format_inr(data["compare_at_price"]) if data.get("compare_at_price") else None
    )
    data["discount_percent"] = (
        round(
            (data["compare_at_price"] - data["price"]) / data["compare_at_price"] * 100
        )
        if data.get("compare_at_price") and data["compare_at_price"] > data["price"]
        else 0
    )
    return data


def list_products(
    category: str | None = None,
    query: str | None = None,
    sort: str = "newest",
    in_stock_only: bool = False,
    db_path: str | None = None,
) -> list[dict[str, Any]]:
    """Query products with dynamic category filtering, text search, and sorting."""
    sql = "SELECT * FROM products WHERE 1=1"
    params: list[Any] = []

    if category and category in ALLOWED_CATEGORIES:
        sql += " AND category = ?"
        params.append(category)

    if query and query.strip():
        like = f"%{query.strip()}%"
        sql += " AND (name LIKE ? OR description LIKE ? OR category LIKE ?)"
        params.extend([like, like, like])

    if in_stock_only:
        sql += " AND stock > 0"

    order_map = {
        "newest": "is_new_arrival DESC, id DESC",
        "price_asc": "price ASC, id DESC",
        "price_desc": "price DESC, id DESC",
        "featured": "is_trending DESC, is_new_arrival DESC, id DESC",
    }
    sql += f" ORDER BY {order_map.get(sort, order_map['newest'])}"

    conn = get_connection(db_path)
    try:
        rows = conn.execute(sql, params).fetchall()
        return [_serialize_product(r) for r in rows]
    finally:
        conn.close()


def get_product_by_slug(
    slug: str, db_path: str | None = None
) -> dict[str, Any] | None:
    """Fetch a single product along with all its size/colour variants."""
    conn = get_connection(db_path)
    try:
        row = conn.execute("SELECT * FROM products WHERE slug = ?", (slug,)).fetchone()
        if not row:
            return None
        product = _serialize_product(row)
        variants = conn.execute(
            """
            SELECT id, product_id, size, colour, colour_hex, stock
            FROM product_variants
            WHERE product_id = ?
            ORDER BY id ASC
            """,
            (product["id"],),
        ).fetchall()
        product["variants"] = [dict(v) for v in variants]
        return product
    finally:
        conn.close()


def get_home_highlights(db_path: str | None = None) -> dict[str, Any]:
    """Return trending products, new arrivals, and category counts for homepage."""
    conn = get_connection(db_path)
    try:
        trending = [
            _serialize_product(r)
            for r in conn.execute(
                "SELECT * FROM products WHERE is_trending = 1 ORDER BY id DESC LIMIT 4"
            ).fetchall()
        ]
        new_arrivals = [
            _serialize_product(r)
            for r in conn.execute(
                "SELECT * FROM products WHERE is_new_arrival = 1 ORDER BY id DESC LIMIT 4"
            ).fetchall()
        ]
        counts_raw = conn.execute(
            "SELECT category, COUNT(*) AS cnt FROM products GROUP BY category"
        ).fetchall()
        category_counts = {r["category"]: r["cnt"] for r in counts_raw}
        return {
            "trending": trending,
            "new_arrivals": new_arrivals,
            "category_counts": category_counts,
        }
    finally:
        conn.close()


# ---------------------------------------------------------------------------
# Shopping Cart Management
# ---------------------------------------------------------------------------


def _cart_owner_clause(
    user_id: int | None, guest_token: str | None
) -> tuple[str, list[Any]]:
    if user_id is not None:
        return "c.user_id = ?", [user_id]
    if guest_token:
        return "c.guest_token = ? AND c.user_id IS NULL", [guest_token]
    return "1 = 0", []


def merge_guest_cart_into_user(
    guest_token: str | None, user_id: int, db_path: str | None = None
) -> None:
    """Merge guest cart items into authenticated user's cart upon login/registration."""
    if not guest_token:
        return
    with db_session(db_path) as conn:
        guest_rows = conn.execute(
            """
            SELECT c.id, c.product_id, c.variant_id, c.quantity, pv.stock AS variant_stock
            FROM cart_items c
            JOIN product_variants pv ON pv.id = c.variant_id
            WHERE c.guest_token = ? AND c.user_id IS NULL
            """,
            (guest_token,),
        ).fetchall()

        for g in guest_rows:
            if g["variant_stock"] <= 0:
                conn.execute("DELETE FROM cart_items WHERE id = ?", (g["id"],))
                continue
            existing = conn.execute(
                "SELECT id, quantity FROM cart_items WHERE user_id = ? AND variant_id = ?",
                (user_id, g["variant_id"]),
            ).fetchone()
            if existing:
                merged_qty = min(
                    existing["quantity"] + g["quantity"], g["variant_stock"]
                )
                conn.execute(
                    "UPDATE cart_items SET quantity = ? WHERE id = ?",
                    (merged_qty, existing["id"]),
                )
                conn.execute("DELETE FROM cart_items WHERE id = ?", (g["id"],))
            else:
                clamped_qty = min(g["quantity"], g["variant_stock"])
                conn.execute(
                    """
                    UPDATE cart_items
                    SET user_id = ?, guest_token = NULL, quantity = ?
                    WHERE id = ?
                    """,
                    (user_id, clamped_qty, g["id"]),
                )


def get_cart_summary(
    user_id: int | None, guest_token: str | None, db_path: str | None = None
) -> dict[str, Any]:
    """Retrieve cart items and calculate subtotal, shipping, and total on the server."""
    where_clause, params = _cart_owner_clause(user_id, guest_token)
    conn = get_connection(db_path)
    try:
        rows = conn.execute(
            f"""
            SELECT
                c.id AS cart_item_id,
                c.product_id,
                c.variant_id,
                c.quantity,
                p.name AS product_name,
                p.slug AS product_slug,
                p.price AS unit_price,
                p.image AS product_image,
                p.category AS category,
                pv.size AS size,
                pv.colour AS colour,
                pv.colour_hex AS colour_hex,
                pv.stock AS available_stock
            FROM cart_items c
            JOIN products p ON p.id = c.product_id
            JOIN product_variants pv ON pv.id = c.variant_id
            WHERE {where_clause}
            ORDER BY c.id DESC
            """,
            params,
        ).fetchall()

        items = []
        subtotal = 0
        item_count = 0
        has_stock_issue = False

        for r in rows:
            line_total = r["unit_price"] * r["quantity"]
            subtotal += line_total
            item_count += r["quantity"]
            stock_issue = r["available_stock"] < r["quantity"] or r["available_stock"] == 0
            if stock_issue:
                has_stock_issue = True
            items.append(
                {
                    "id": r["cart_item_id"],
                    "product_id": r["product_id"],
                    "variant_id": r["variant_id"],
                    "product_name": r["product_name"],
                    "product_slug": r["product_slug"],
                    "product_image": r["product_image"],
                    "category": r["category"],
                    "size": r["size"],
                    "colour": r["colour"],
                    "colour_hex": r["colour_hex"],
                    "unit_price": r["unit_price"],
                    "unit_price_formatted": format_inr(r["unit_price"]),
                    "quantity": r["quantity"],
                    "available_stock": r["available_stock"],
                    "line_total": line_total,
                    "line_total_formatted": format_inr(line_total),
                    "stock_issue": stock_issue,
                }
            )

        shipping = compute_shipping(subtotal)
        total = subtotal + shipping
        free_shipping_remaining = max(
            0, (Config.FREE_SHIPPING_THRESHOLD + 1) - subtotal
        ) if subtotal > 0 else Config.FREE_SHIPPING_THRESHOLD + 1

        return {
            "items": items,
            "item_count": item_count,
            "subtotal": subtotal,
            "subtotal_formatted": format_inr(subtotal),
            "shipping": shipping,
            "shipping_formatted": "Free" if shipping == 0 and subtotal > 0 else format_inr(shipping),
            "total": total,
            "total_formatted": format_inr(total),
            "free_shipping_threshold": Config.FREE_SHIPPING_THRESHOLD,
            "free_shipping_remaining": free_shipping_remaining,
            "free_shipping_remaining_formatted": format_inr(free_shipping_remaining),
            "has_stock_issue": has_stock_issue,
        }
    finally:
        conn.close()


def add_to_cart(
    user_id: int | None,
    guest_token: str | None,
    product_id: int,
    variant_id: int,
    quantity: int,
    db_path: str | None = None,
) -> dict[str, Any]:
    """Validate variant and stock, then add or increment cart item."""
    if quantity <= 0:
        raise ServiceError("Quantity must be at least 1.", 400)
    if user_id is None and not guest_token:
        raise ServiceError("Shopping session could not be established.", 400)

    with db_session(db_path) as conn:
        variant = conn.execute(
            """
            SELECT pv.id, pv.product_id, pv.size, pv.colour, pv.stock, p.name AS product_name
            FROM product_variants pv
            JOIN products p ON p.id = pv.product_id
            WHERE pv.id = ? AND pv.product_id = ?
            """,
            (variant_id, product_id),
        ).fetchone()

        if not variant:
            raise ServiceError("Selected product variant does not exist.", 404)
        if variant["stock"] <= 0:
            raise ServiceError(
                f"{variant['product_name']} ({variant['size']} / {variant['colour']}) is out of stock.",
                400,
            )

        if user_id is not None:
            existing = conn.execute(
                "SELECT id, quantity FROM cart_items WHERE user_id = ? AND variant_id = ?",
                (user_id, variant_id),
            ).fetchone()
        else:
            existing = conn.execute(
                "SELECT id, quantity FROM cart_items WHERE guest_token = ? AND user_id IS NULL AND variant_id = ?",
                (guest_token, variant_id),
            ).fetchone()

        new_qty = (existing["quantity"] if existing else 0) + quantity
        if new_qty > variant["stock"]:
            raise ServiceError(
                f"Only {variant['stock']} unit(s) available for {variant['size']} / {variant['colour']}.",
                400,
            )

        if existing:
            conn.execute(
                "UPDATE cart_items SET quantity = ? WHERE id = ?",
                (new_qty, existing["id"]),
            )
        else:
            conn.execute(
                """
                INSERT INTO cart_items (user_id, guest_token, product_id, variant_id, quantity)
                VALUES (?, ?, ?, ?, ?)
                """,
                (user_id, None if user_id is not None else guest_token, product_id, variant_id, quantity),
            )

    return get_cart_summary(user_id, guest_token, db_path)


def update_cart_item_quantity(
    user_id: int | None,
    guest_token: str | None,
    cart_item_id: int,
    quantity: int,
    db_path: str | None = None,
) -> dict[str, Any]:
    """Update quantity of an owned cart item with strict stock and positive-int checks."""
    if quantity <= 0:
        raise ServiceError("Quantity must be at least 1. Remove the item to delete it.", 400)

    where_owner, owner_params = _cart_owner_clause(user_id, guest_token)
    with db_session(db_path) as conn:
        row = conn.execute(
            f"""
            SELECT c.id, pv.stock AS available_stock, p.name AS product_name
            FROM cart_items c
            JOIN product_variants pv ON pv.id = c.variant_id
            JOIN products p ON p.id = c.product_id
            WHERE c.id = ? AND {where_owner}
            """,
            [cart_item_id, *owner_params],
        ).fetchone()

        if not row:
            raise ServiceError("Cart item not found.", 404)
        if row["available_stock"] <= 0:
            raise ServiceError(f"{row['product_name']} is currently out of stock.", 400)
        if quantity > row["available_stock"]:
            raise ServiceError(
                f"Only {row['available_stock']} unit(s) available in stock.", 400
            )

        conn.execute(
            "UPDATE cart_items SET quantity = ? WHERE id = ?", (quantity, cart_item_id)
        )

    return get_cart_summary(user_id, guest_token, db_path)


def remove_cart_item(
    user_id: int | None,
    guest_token: str | None,
    cart_item_id: int,
    db_path: str | None = None,
) -> dict[str, Any]:
    """Remove an owned cart item."""
    where_owner, owner_params = _cart_owner_clause(user_id, guest_token)
    with db_session(db_path) as conn:
        deleted = conn.execute(
            f"DELETE FROM cart_items WHERE id = ? AND {where_owner.replace('c.', '')}",
            [cart_item_id, *owner_params],
        ).rowcount
        if deleted == 0:
            raise ServiceError("Cart item not found.", 404)
    return get_cart_summary(user_id, guest_token, db_path)


# ---------------------------------------------------------------------------
# Transactional Checkout & Order History
# ---------------------------------------------------------------------------


def place_cod_order(
    user_id: int,
    shipping_data: dict[str, str],
    db_path: str | None = None,
) -> dict[str, Any]:
    """Validate shipping, re-verify stock and prices inside a transaction, and place COD order."""
    customer_name = (shipping_data.get("full_name") or "").strip()
    email = (shipping_data.get("email") or "").strip().lower()
    raw_phone = shipping_data.get("phone") or ""
    phone = normalize_phone(raw_phone)
    address = (shipping_data.get("address") or "").strip()
    city = (shipping_data.get("city") or "").strip()
    state = (shipping_data.get("state") or "").strip()
    pin_code = (shipping_data.get("pin_code") or "").strip()

    if len(customer_name) < 2:
        raise ServiceError("Please enter your full name.", 400)
    if err := validate_email(email):
        raise ServiceError(err, 400)
    if not PHONE_RE.match(phone):
        raise ServiceError("Please enter a valid 10-digit Indian mobile number.", 400)
    if len(address) < 6:
        raise ServiceError("Please enter a complete street address.", 400)
    if len(city) < 2:
        raise ServiceError("Please enter your city.", 400)
    if len(state) < 2:
        raise ServiceError("Please select your state.", 400)
    if not PIN_RE.match(pin_code):
        raise ServiceError("Please enter a valid 6-digit Indian PIN code.", 400)

    conn = get_connection(db_path)
    try:
        conn.execute("BEGIN IMMEDIATE")

        cart_rows = conn.execute(
            """
            SELECT
                c.id AS cart_item_id,
                c.product_id,
                c.variant_id,
                c.quantity,
                p.name AS product_name,
                p.price AS unit_price,
                p.image AS product_image,
                pv.size AS size,
                pv.colour AS colour,
                pv.stock AS available_stock
            FROM cart_items c
            JOIN products p ON p.id = c.product_id
            JOIN product_variants pv ON pv.id = c.variant_id
            WHERE c.user_id = ?
            ORDER BY c.id ASC
            """,
            (user_id,),
        ).fetchall()

        if not cart_rows:
            raise ServiceError("Your shopping bag is empty.", 400)

        subtotal = 0
        for row in cart_rows:
            if row["available_stock"] < row["quantity"] or row["available_stock"] <= 0:
                raise ServiceError(
                    f"Insufficient stock for {row['product_name']} ({row['size']} / {row['colour']}). Available: {row['available_stock']}.",
                    409,
                )
            subtotal += row["unit_price"] * row["quantity"]

        shipping = compute_shipping(subtotal)
        total = subtotal + shipping

        date_part = datetime.now(timezone.utc).strftime("%Y%m%d")
        order_number = f"MDV-{date_part}-{secrets.token_hex(3).upper()}"

        ord_cur = conn.execute(
            """
            INSERT INTO orders (
                user_id, order_number, customer_name, email, phone,
                shipping_address, city, state, pin_code,
                subtotal, shipping, total, payment_method, status
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'Cash on Delivery', 'Pending')
            """,
            (
                user_id,
                order_number,
                customer_name,
                email,
                phone,
                address,
                city,
                state,
                pin_code,
                subtotal,
                shipping,
                total,
            ),
        )
        order_id = ord_cur.lastrowid

        touched_products: set[int] = set()
        for row in cart_rows:
            conn.execute(
                """
                INSERT INTO order_items (
                    order_id, product_id, variant_id, product_name, product_image,
                    selected_size, selected_colour, quantity, unit_price
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    order_id,
                    row["product_id"],
                    row["variant_id"],
                    row["product_name"],
                    row["product_image"],
                    row["size"],
                    row["colour"],
                    row["quantity"],
                    row["unit_price"],
                ),
            )
            updated = conn.execute(
                """
                UPDATE product_variants
                SET stock = stock - ?
                WHERE id = ? AND stock >= ?
                """,
                (row["quantity"], row["variant_id"], row["quantity"]),
            ).rowcount
            if updated != 1:
                raise ServiceError(
                    f"Stock changed for {row['product_name']}. Please review your bag.",
                    409,
                )
            touched_products.add(row["product_id"])

        for pid in touched_products:
            conn.execute(
                """
                UPDATE products
                SET stock = (
                    SELECT COALESCE(SUM(stock), 0)
                    FROM product_variants
                    WHERE product_id = ?
                )
                WHERE id = ?
                """,
                (pid, pid),
            )

        conn.execute("DELETE FROM cart_items WHERE user_id = ?", (user_id,))
        conn.commit()

        return get_user_order_detail(user_id, order_number, db_path) or {
            "order_number": order_number
        }
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def get_user_orders(user_id: int, db_path: str | None = None) -> list[dict[str, Any]]:
    """Return all orders belonging exclusively to the specified user."""
    conn = get_connection(db_path)
    try:
        rows = conn.execute(
            """
            SELECT o.*,
                   (SELECT COALESCE(SUM(oi.quantity), 0) FROM order_items oi WHERE oi.order_id = o.id) AS total_items
            FROM orders o
            WHERE o.user_id = ?
            ORDER BY o.id DESC
            """,
            (user_id,),
        ).fetchall()
        results = []
        for r in rows:
            d = dict(r)
            d["subtotal_formatted"] = format_inr(d["subtotal"])
            d["shipping_formatted"] = "Free" if d["shipping"] == 0 else format_inr(d["shipping"])
            d["total_formatted"] = format_inr(d["total"])
            results.append(d)
        return results
    finally:
        conn.close()


def get_user_order_detail(
    user_id: int, order_number: str, db_path: str | None = None
) -> dict[str, Any] | None:
    """Fetch full order details + line items, strictly scoped to owning user."""
    conn = get_connection(db_path)
    try:
        row = conn.execute(
            "SELECT * FROM orders WHERE order_number = ? AND user_id = ?",
            (order_number, user_id),
        ).fetchone()
        if not row:
            return None
        order = dict(row)
        order["subtotal_formatted"] = format_inr(order["subtotal"])
        order["shipping_formatted"] = (
            "Free" if order["shipping"] == 0 else format_inr(order["shipping"])
        )
        order["total_formatted"] = format_inr(order["total"])

        item_rows = conn.execute(
            "SELECT * FROM order_items WHERE order_id = ? ORDER BY id ASC",
            (order["id"],),
        ).fetchall()
        items = []
        for ir in item_rows:
            item = dict(ir)
            item["unit_price_formatted"] = format_inr(item["unit_price"])
            item["line_total"] = item["unit_price"] * item["quantity"]
            item["line_total_formatted"] = format_inr(item["line_total"])
            items.append(item)
        order["items"] = items
        return order
    finally:
        conn.close()


def subscribe_newsletter(email: str, db_path: str | None = None) -> tuple[bool, str]:
    """Save validated email to newsletter_subscribers table."""
    clean_email = email.strip().lower()
    if err := validate_email(clean_email):
        raise ServiceError(err, 400)
    with db_session(db_path) as conn:
        existing = conn.execute(
            "SELECT id FROM newsletter_subscribers WHERE email = ?", (clean_email,)
        ).fetchone()
        if existing:
            return False, "You are already subscribed to MODAVÉ editorial updates."
        conn.execute(
            "INSERT INTO newsletter_subscribers (email) VALUES (?)", (clean_email,)
        )
    return True, "Welcome to MODAVÉ. Your inbox is now subscribed to private previews."
