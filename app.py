"""Flask application, SSR pages, and JSON API routes for MODAVÉ."""

from __future__ import annotations

import secrets
from functools import wraps
from typing import Any, Callable

from flask import (
    Flask,
    g,
    jsonify,
    make_response,
    redirect,
    render_template,
    request,
    url_for,
)

from config import Config
from seed import seed_database
from services import (
    ALLOWED_CATEGORIES,
    INDIAN_STATES,
    ServiceError,
    add_to_cart,
    authenticate_user,
    create_session,
    destroy_session,
    format_inr,
    get_cart_summary,
    get_home_highlights,
    get_product_by_slug,
    get_user_by_session,
    get_user_order_detail,
    get_user_orders,
    list_products,
    merge_guest_cart_into_user,
    place_cod_order,
    register_user,
    remove_cart_item,
    subscribe_newsletter,
    update_cart_item_quantity,
    update_user_profile,
)

SESSION_COOKIE_NAME = "modave_session"
GUEST_COOKIE_NAME = "modave_guest_cart"


def create_app(db_path: str | None = None) -> Flask:
    """Application factory creating and configuring the MODAVÉ Flask app."""
    app = Flask(__name__)
    app.config["SECRET_KEY"] = Config.SECRET_KEY
    app.config["DATABASE_PATH"] = db_path or Config.DATABASE_PATH

    # Ensure schema and initial catalog exist on startup
    seed_database(app.config["DATABASE_PATH"])

    def current_db() -> str:
        return app.config["DATABASE_PATH"]

    @app.before_request
    def load_request_context() -> None:
        session_token = request.cookies.get(SESSION_COOKIE_NAME)
        g.user = get_user_by_session(session_token, current_db())
        g.session_token = session_token
        g.guest_token = request.cookies.get(GUEST_COOKIE_NAME)
        g.new_guest_token = None
        if g.user is None and not g.guest_token:
            g.guest_token = secrets.token_urlsafe(24)
            g.new_guest_token = g.guest_token
        g.cart = get_cart_summary(
            g.user["id"] if g.user else None, g.guest_token, current_db()
        )

    @app.after_request
    def attach_guest_cookie(response):
        if getattr(g, "new_guest_token", None):
            response.set_cookie(
                GUEST_COOKIE_NAME,
                g.new_guest_token,
                max_age=60 * 60 * 24 * 30,
                httponly=True,
                samesite="Lax",
            )
        return response

    @app.context_processor
    def inject_globals() -> dict[str, Any]:
        return {
            "current_user": getattr(g, "user", None),
            "cart_summary": getattr(g, "cart", {"item_count": 0, "items": []}),
            "categories": ALLOWED_CATEGORIES,
            "format_inr": format_inr,
            "free_shipping_threshold": Config.FREE_SHIPPING_THRESHOLD,
            "standard_shipping_fee": Config.STANDARD_SHIPPING_FEE,
        }

    def login_required_page(fn: Callable) -> Callable:
        @wraps(fn)
        def wrapper(*args, **kwargs):
            if not g.user:
                return redirect(url_for("login_page", next=request.full_path.rstrip("?")))
            return fn(*args, **kwargs)

        return wrapper

    def login_required_api(fn: Callable) -> Callable:
        @wraps(fn)
        def wrapper(*args, **kwargs):
            if not g.user:
                return jsonify({"error": "Authentication required."}), 401
            return fn(*args, **kwargs)

        return wrapper

    # -----------------------------------------------------------------------
    # Storefront Pages
    # -----------------------------------------------------------------------

    @app.get("/")
    def home_page():
        highlights = get_home_highlights(current_db())
        return render_template("index.html", **highlights)

    @app.get("/catalogue")
    def catalogue_page():
        category = request.args.get("category", "").strip()
        if category not in ALLOWED_CATEGORIES:
            category = ""
        query = request.args.get("q", "").strip()
        sort = request.args.get("sort", "newest").strip()
        in_stock_only = request.args.get("inStock") == "1"

        products = list_products(
            category=category or None,
            query=query or None,
            sort=sort,
            in_stock_only=in_stock_only,
            db_path=current_db(),
        )
        return render_template(
            "catalogue.html",
            products=products,
            active_category=category,
            search_query=query,
            active_sort=sort,
            in_stock_only=in_stock_only,
        )

    @app.get("/product/<slug>")
    def product_detail_page(slug: str):
        product = get_product_by_slug(slug, current_db())
        if not product:
            return render_template("404.html", message="Product not found."), 404
        related = [
            p
            for p in list_products(category=product["category"], db_path=current_db())
            if p["id"] != product["id"]
        ][:4]
        return render_template("product.html", product=product, related_products=related)

    @app.get("/cart")
    def cart_page():
        return render_template("cart.html", cart=g.cart)

    @app.get("/checkout")
    @login_required_page
    def checkout_page():
        if not g.cart["items"]:
            return redirect(url_for("cart_page"))
        return render_template(
            "checkout.html",
            cart=g.cart,
            indian_states=INDIAN_STATES,
            error=None,
            form_data={
                "full_name": g.user["name"],
                "email": g.user["email"],
                "phone": g.user["phone"],
                "address": "",
                "city": "",
                "state": "Maharashtra",
                "pin_code": "",
            },
        )

    @app.post("/checkout")
    @login_required_page
    def checkout_submit():
        form_data = {
            "full_name": request.form.get("full_name", ""),
            "email": request.form.get("email", ""),
            "phone": request.form.get("phone", ""),
            "address": request.form.get("address", ""),
            "city": request.form.get("city", ""),
            "state": request.form.get("state", ""),
            "pin_code": request.form.get("pin_code", ""),
        }
        try:
            order = place_cod_order(g.user["id"], form_data, current_db())
            return redirect(
                url_for(
                    "order_detail_page",
                    order_number=order["order_number"],
                    confirmed="1",
                )
            )
        except ServiceError as exc:
            refreshed_cart = get_cart_summary(
                g.user["id"], g.guest_token, current_db()
            )
            return (
                render_template(
                    "checkout.html",
                    cart=refreshed_cart,
                    indian_states=INDIAN_STATES,
                    error=exc.message,
                    form_data=form_data,
                ),
                exc.status_code,
            )

    @app.get("/orders/<order_number>")
    @login_required_page
    def order_detail_page(order_number: str):
        order = get_user_order_detail(g.user["id"], order_number, current_db())
        if not order:
            return render_template("404.html", message="Order not found."), 404
        confirmed = request.args.get("confirmed") == "1"
        return render_template("order_detail.html", order=order, confirmed=confirmed)

    # -----------------------------------------------------------------------
    # Authentication & Account Pages
    # -----------------------------------------------------------------------

    @app.get("/login")
    def login_page():
        if g.user:
            return redirect(url_for("account_page"))
        return render_template(
            "login.html",
            error=None,
            next_url=request.args.get("next", "/account"),
            email="",
        )

    @app.post("/login")
    def login_submit():
        email = request.form.get("email", "")
        password = request.form.get("password", "")
        next_url = request.form.get("next", "/account") or "/account"
        if not next_url.startswith("/"):
            next_url = "/account"
        try:
            user = authenticate_user(email, password, current_db())
            token = create_session(user["id"], current_db())
            merge_guest_cart_into_user(g.guest_token, user["id"], current_db())
            resp = make_response(redirect(next_url))
            resp.set_cookie(
                SESSION_COOKIE_NAME,
                token,
                max_age=60 * 60 * 24 * Config.SESSION_TTL_DAYS,
                httponly=True,
                samesite="Lax",
            )
            return resp
        except ServiceError as exc:
            return (
                render_template(
                    "login.html",
                    error=exc.message,
                    next_url=next_url,
                    email=email,
                ),
                exc.status_code,
            )

    @app.get("/register")
    def register_page():
        if g.user:
            return redirect(url_for("account_page"))
        return render_template(
            "register.html",
            error=None,
            next_url=request.args.get("next", "/account"),
            form_data={"name": "", "email": "", "phone": ""},
        )

    @app.post("/register")
    def register_submit():
        name = request.form.get("name", "")
        email = request.form.get("email", "")
        phone = request.form.get("phone", "")
        password = request.form.get("password", "")
        confirm_password = request.form.get("confirm_password", "")
        next_url = request.form.get("next", "/account") or "/account"
        if not next_url.startswith("/"):
            next_url = "/account"
        try:
            user = register_user(
                name, email, password, confirm_password, phone, current_db()
            )
            token = create_session(user["id"], current_db())
            merge_guest_cart_into_user(g.guest_token, user["id"], current_db())
            resp = make_response(redirect(next_url))
            resp.set_cookie(
                SESSION_COOKIE_NAME,
                token,
                max_age=60 * 60 * 24 * Config.SESSION_TTL_DAYS,
                httponly=True,
                samesite="Lax",
            )
            return resp
        except ServiceError as exc:
            return (
                render_template(
                    "register.html",
                    error=exc.message,
                    next_url=next_url,
                    form_data={"name": name, "email": email, "phone": phone},
                ),
                exc.status_code,
            )

    @app.post("/logout")
    def logout_submit():
        destroy_session(g.session_token, current_db())
        resp = make_response(redirect(url_for("home_page")))
        resp.delete_cookie(SESSION_COOKIE_NAME)
        return resp

    @app.get("/account")
    @login_required_page
    def account_page():
        orders = get_user_orders(g.user["id"], current_db())
        updated = request.args.get("updated") == "1"
        return render_template(
            "account.html",
            orders=orders,
            profile_updated=updated,
            profile_error=None,
        )

    @app.post("/account/profile")
    @login_required_page
    def account_profile_submit():
        name = request.form.get("name", "")
        phone = request.form.get("phone", "")
        try:
            g.user = update_user_profile(g.user["id"], name, phone, current_db())
            return redirect(url_for("account_page", updated="1"))
        except ServiceError as exc:
            orders = get_user_orders(g.user["id"], current_db())
            return (
                render_template(
                    "account.html",
                    orders=orders,
                    profile_updated=False,
                    profile_error=exc.message,
                ),
                exc.status_code,
            )

    # -----------------------------------------------------------------------
    # JSON API Endpoints
    # -----------------------------------------------------------------------

    @app.get("/api/health")
    def api_health():
        return jsonify({"status": "ok", "brand": "MODAVÉ"})

    @app.get("/api/products")
    def api_products():
        category = request.args.get("category", "").strip()
        query = request.args.get("q", "").strip()
        sort = request.args.get("sort", "newest").strip()
        in_stock_only = request.args.get("inStock") == "1"
        products = list_products(
            category=category or None,
            query=query or None,
            sort=sort,
            in_stock_only=in_stock_only,
            db_path=current_db(),
        )
        return jsonify({"products": products, "count": len(products)})

    @app.get("/api/products/<slug>")
    def api_product_detail(slug: str):
        product = get_product_by_slug(slug, current_db())
        if not product:
            return jsonify({"error": "Product not found."}), 404
        return jsonify({"product": product})

    @app.post("/api/auth/register")
    def api_register():
        data = request.get_json(silent=True) or {}
        try:
            user = register_user(
                data.get("name", ""),
                data.get("email", ""),
                data.get("password", ""),
                data.get("confirm_password", ""),
                data.get("phone", ""),
                current_db(),
            )
            token = create_session(user["id"], current_db())
            merge_guest_cart_into_user(g.guest_token, user["id"], current_db())
            resp = make_response(jsonify({"user": user}), 201)
            resp.set_cookie(
                SESSION_COOKIE_NAME,
                token,
                max_age=60 * 60 * 24 * Config.SESSION_TTL_DAYS,
                httponly=True,
                samesite="Lax",
            )
            return resp
        except ServiceError as exc:
            return jsonify({"error": exc.message}), exc.status_code

    @app.post("/api/auth/login")
    def api_login():
        data = request.get_json(silent=True) or {}
        try:
            user = authenticate_user(
                data.get("email", ""), data.get("password", ""), current_db()
            )
            token = create_session(user["id"], current_db())
            merge_guest_cart_into_user(g.guest_token, user["id"], current_db())
            resp = make_response(jsonify({"user": user}), 200)
            resp.set_cookie(
                SESSION_COOKIE_NAME,
                token,
                max_age=60 * 60 * 24 * Config.SESSION_TTL_DAYS,
                httponly=True,
                samesite="Lax",
            )
            return resp
        except ServiceError as exc:
            return jsonify({"error": exc.message}), exc.status_code

    @app.post("/api/auth/logout")
    def api_logout():
        destroy_session(g.session_token, current_db())
        resp = make_response(jsonify({"ok": True}), 200)
        resp.delete_cookie(SESSION_COOKIE_NAME)
        return resp

    @app.get("/api/auth/me")
    def api_me():
        if not g.user:
            return jsonify({"user": None}), 200
        return jsonify({"user": g.user}), 200

    @app.get("/api/cart")
    def api_get_cart():
        return jsonify(g.cart)

    @app.post("/api/cart/add")
    def api_cart_add():
        data = request.get_json(silent=True) or {}
        try:
            product_id = int(data.get("product_id"))
            variant_id = int(data.get("variant_id"))
            quantity = int(data.get("quantity", 1))
        except (TypeError, ValueError):
            return jsonify({"error": "Invalid product, variant, or quantity."}), 400

        try:
            cart = add_to_cart(
                g.user["id"] if g.user else None,
                g.guest_token,
                product_id,
                variant_id,
                quantity,
                current_db(),
            )
            return jsonify({"cart": cart, "message": "Added to your shopping bag."})
        except ServiceError as exc:
            return jsonify({"error": exc.message}), exc.status_code

    @app.patch("/api/cart/item/<int:item_id>")
    def api_cart_update(item_id: int):
        data = request.get_json(silent=True) or {}
        try:
            quantity = int(data.get("quantity"))
        except (TypeError, ValueError):
            return jsonify({"error": "Quantity must be a valid integer."}), 400

        try:
            cart = update_cart_item_quantity(
                g.user["id"] if g.user else None,
                g.guest_token,
                item_id,
                quantity,
                current_db(),
            )
            return jsonify({"cart": cart})
        except ServiceError as exc:
            return jsonify({"error": exc.message}), exc.status_code

    @app.delete("/api/cart/item/<int:item_id>")
    def api_cart_delete(item_id: int):
        try:
            cart = remove_cart_item(
                g.user["id"] if g.user else None,
                g.guest_token,
                item_id,
                current_db(),
            )
            return jsonify({"cart": cart})
        except ServiceError as exc:
            return jsonify({"error": exc.message}), exc.status_code

    @app.post("/api/orders")
    @login_required_api
    def api_create_order():
        data = request.get_json(silent=True) or {}
        try:
            order = place_cod_order(g.user["id"], data, current_db())
            return jsonify({"order": order}), 201
        except ServiceError as exc:
            return jsonify({"error": exc.message}), exc.status_code

    @app.get("/api/orders")
    @login_required_api
    def api_list_orders():
        orders = get_user_orders(g.user["id"], current_db())
        return jsonify({"orders": orders})

    @app.get("/api/orders/<order_number>")
    @login_required_api
    def api_get_order(order_number: str):
        order = get_user_order_detail(g.user["id"], order_number, current_db())
        if not order:
            return jsonify({"error": "Order not found."}), 404
        return jsonify({"order": order})

    @app.post("/api/newsletter")
    def api_newsletter():
        data = request.get_json(silent=True) or {}
        email = data.get("email", "")
        try:
            created, message = subscribe_newsletter(email, current_db())
            return jsonify({"subscribed": True, "created": created, "message": message}), (
                201 if created else 200
            )
        except ServiceError as exc:
            return jsonify({"error": exc.message}), exc.status_code

    @app.errorhandler(404)
    def not_found(_err):
        if request.path.startswith("/api/"):
            return jsonify({"error": "Endpoint not found."}), 404
        return render_template("404.html", message="The requested page could not be found."), 404

    return app


app = create_app()

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=Config.PORT, debug=Config.FLASK_ENV == "development")
