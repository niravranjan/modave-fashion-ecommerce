"""End-to-end automated QA suite for MODAVÉ authentication, catalogue, cart, and COD checkout."""

from __future__ import annotations

import os
import tempfile
import unittest
from pathlib import Path

from app import create_app
from db import get_connection
from seed import seed_database


class ModaveE2ETestCase(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp_dir = tempfile.TemporaryDirectory()
        self.db_path = str(Path(self.tmp_dir.name) / "test_modave.db")
        seed_database(self.db_path, reset=True)
        self.app = create_app(self.db_path)
        self.app.config["TESTING"] = True
        self.client = self.app.test_client()

    def tearDown(self) -> None:
        self.tmp_dir.cleanup()

    def _register_and_login(self, client, name: str, email: str, password: str = "TestPass123"):
        return client.post(
            "/api/auth/register",
            json={
                "name": name,
                "email": email,
                "phone": "9876543210",
                "password": password,
                "confirm_password": password,
            },
        )

    def test_homepage_and_catalogue_categories_search_sort(self) -> None:
        res = self.client.get("/")
        self.assertEqual(res.status_code, 200)
        self.assertIn(b"Wear Your Style.", res.data)
        self.assertIn(b"Define Your Identity.", res.data)

        for cat in ("Men", "Women", "Kids", "Accessories"):
            cat_res = self.client.get(f"/catalogue?category={cat}")
            self.assertEqual(cat_res.status_code, 200)
            self.assertIn(cat.encode(), cat_res.data)

        # Search match
        search_res = self.client.get("/api/products?q=Overshirt")
        self.assertEqual(search_res.status_code, 200)
        products = search_res.get_json()["products"]
        self.assertTrue(any(p["slug"] == "aurelius-linen-overshirt" for p in products))

        # Empty state
        empty_res = self.client.get("/catalogue?q=nonexistentpiecexyz")
        self.assertEqual(empty_res.status_code, 200)
        self.assertIn(b"No pieces match your selection", empty_res.data)

        # Price ascending sort
        sorted_res = self.client.get("/api/products?sort=price_asc")
        prices = [p["price"] for p in sorted_res.get_json()["products"]]
        self.assertEqual(prices, sorted(prices))

    def test_auth_lifecycle_and_duplicate_guard(self) -> None:
        # Register new user
        r1 = self._register_and_login(self.client, "Riya Kapoor", "riya@example.com")
        self.assertEqual(r1.status_code, 201)

        # Duplicate email rejected
        r_dup = self._register_and_login(self.client, "Riya Two", "riya@example.com")
        self.assertEqual(r_dup.status_code, 409)

        # Session persists
        me = self.client.get("/api/auth/me")
        self.assertEqual(me.get_json()["user"]["email"], "riya@example.com")

        # Protected account page works
        acc = self.client.get("/account")
        self.assertEqual(acc.status_code, 200)
        self.assertIn(b"Riya Kapoor", acc.data)

        # Profile update works
        upd = self.client.post(
            "/account/profile",
            data={"name": "Riya Kapoor-Singh", "phone": "9811122233"},
            follow_redirects=True,
        )
        self.assertEqual(upd.status_code, 200)
        self.assertIn(b"Riya Kapoor-Singh", upd.data)

        # Logout invalidates server session
        self.client.post("/api/auth/logout")
        me_after = self.client.get("/api/auth/me")
        self.assertIsNone(me_after.get_json()["user"])
        acc_after = self.client.get("/account")
        self.assertEqual(acc_after.status_code, 302)

        # Invalid login rejected
        bad_login = self.client.post(
            "/api/auth/login",
            json={"email": "riya@example.com", "password": "WrongPassword1"},
        )
        self.assertEqual(bad_login.status_code, 401)

        # Valid login succeeds
        good_login = self.client.post(
            "/api/auth/login",
            json={"email": "riya@example.com", "password": "TestPass123"},
        )
        self.assertEqual(good_login.status_code, 200)

    def test_product_variants_and_stock_validation(self) -> None:
        # Out-of-stock product cannot be added
        oos_prod = self.client.get("/api/products/cannes-wide-leg-palazzo").get_json()["product"]
        oos_var = oos_prod["variants"][0]
        r_oos = self.client.post(
            "/api/cart/add",
            json={"product_id": oos_prod["id"], "variant_id": oos_var["id"], "quantity": 1},
        )
        self.assertEqual(r_oos.status_code, 400)

        # Mismatched product_id and variant_id rejected
        overshirt = self.client.get("/api/products/aurelius-linen-overshirt").get_json()["product"]
        r_bad_var = self.client.post(
            "/api/cart/add",
            json={"product_id": oos_prod["id"], "variant_id": overshirt["variants"][0]["id"], "quantity": 1},
        )
        self.assertEqual(r_bad_var.status_code, 404)

        # Exceeding stock rejected
        v0 = overshirt["variants"][0]
        r_excess = self.client.post(
            "/api/cart/add",
            json={"product_id": overshirt["id"], "variant_id": v0["id"], "quantity": v0["stock"] + 5},
        )
        self.assertEqual(r_excess.status_code, 400)

    def test_cart_variant_separation_totals_and_checkout_transaction(self) -> None:
        # Guest adds Tee (₹1,499 -> shipping ₹99 -> total ₹1,598)
        tee = self.client.get("/api/products/verona-supima-crewneck-tee").get_json()["product"]
        v1 = tee["variants"][0]
        v2 = tee["variants"][1]

        add1 = self.client.post(
            "/api/cart/add",
            json={"product_id": tee["id"], "variant_id": v1["id"], "quantity": 1},
        )
        self.assertEqual(add1.status_code, 200)
        cart1 = add1.get_json()["cart"]
        self.assertEqual(cart1["subtotal"], 1499)
        self.assertEqual(cart1["shipping"], 99)
        self.assertEqual(cart1["total"], 1598)

        # Add different variant -> separate line item; subtotal becomes 2998 -> Free shipping!
        add2 = self.client.post(
            "/api/cart/add",
            json={"product_id": tee["id"], "variant_id": v2["id"], "quantity": 1},
        )
        self.assertEqual(add2.status_code, 200)
        cart2 = add2.get_json()["cart"]
        self.assertEqual(len(cart2["items"]), 2)
        self.assertEqual(cart2["subtotal"], 2998)
        self.assertEqual(cart2["shipping"], 0)
        self.assertEqual(cart2["total"], 2998)

        # Add same variant v1 again -> merges quantity to 2
        add3 = self.client.post(
            "/api/cart/add",
            json={"product_id": tee["id"], "variant_id": v1["id"], "quantity": 1},
        )
        cart3 = add3.get_json()["cart"]
        self.assertEqual(len(cart3["items"]), 2)
        self.assertEqual(cart3["item_count"], 3)

        # Reject zero quantity on update
        item_v1_id = next(i["id"] for i in cart3["items"] if i["variant_id"] == v1["id"])
        bad_upd = self.client.patch(f"/api/cart/item/{item_v1_id}", json={"quantity": 0})
        self.assertEqual(bad_upd.status_code, 400)

        # Remove item v2
        item_v2_id = next(i["id"] for i in cart3["items"] if i["variant_id"] == v2["id"])
        rm_res = self.client.delete(f"/api/cart/item/{item_v2_id}")
        self.assertEqual(rm_res.status_code, 200)
        self.assertEqual(len(rm_res.get_json()["cart"]["items"]), 1)

        # Register & login -> guest cart merges automatically
        reg = self._register_and_login(self.client, "Kabir Nair", "kabir@example.com")
        self.assertEqual(reg.status_code, 201)
        merged_cart = self.client.get("/api/cart").get_json()
        self.assertEqual(merged_cart["item_count"], 2)

        # Invalid PIN rejected on checkout
        bad_order = self.client.post(
            "/api/orders",
            json={
                "full_name": "Kabir Nair",
                "email": "kabir@example.com",
                "phone": "9876543210",
                "address": "12 Marine Drive",
                "city": "Mumbai",
                "state": "Maharashtra",
                "pin_code": "000123",
            },
        )
        self.assertEqual(bad_order.status_code, 400)

        # Valid COD order succeeds, decrements stock, clears cart
        initial_stock = v1["stock"]
        good_order = self.client.post(
            "/api/orders",
            json={
                "full_name": "Kabir Nair",
                "email": "kabir@example.com",
                "phone": "+91 9876543210",
                "address": "12 Marine Drive, Churchgate",
                "city": "Mumbai",
                "state": "Maharashtra",
                "pin_code": "400020",
            },
        )
        self.assertEqual(good_order.status_code, 201)
        order = good_order.get_json()["order"]
        self.assertTrue(order["order_number"].startswith("MDV-"))
        self.assertEqual(order["payment_method"], "Cash on Delivery")
        self.assertEqual(order["status"], "Pending")
        self.assertEqual(order["total"], 2998)

        # Cart cleared
        self.assertEqual(self.client.get("/api/cart").get_json()["item_count"], 0)

        # Stock decremented in DB
        conn = get_connection(self.db_path)
        new_stock = conn.execute(
            "SELECT stock FROM product_variants WHERE id = ?", (v1["id"],)
        ).fetchone()["stock"]
        conn.close()
        self.assertEqual(new_stock, initial_stock - 2)

        # Order confirmation page renders
        conf_page = self.client.get(f"/orders/{order['order_number']}?confirmed=1")
        self.assertEqual(conf_page.status_code, 200)
        self.assertIn(order["order_number"].encode(), conf_page.data)

        # Another customer CANNOT access Kabir's order
        other_client = self.app.test_client()
        self._register_and_login(other_client, "Other User", "other@example.com")
        denied_api = other_client.get(f"/api/orders/{order['order_number']}")
        self.assertEqual(denied_api.status_code, 404)
        denied_page = other_client.get(f"/orders/{order['order_number']}")
        self.assertEqual(denied_page.status_code, 404)

    def test_newsletter_subscription(self) -> None:
        r1 = self.client.post("/api/newsletter", json={"email": "style@example.com"})
        self.assertEqual(r1.status_code, 201)
        r2 = self.client.post("/api/newsletter", json={"email": "style@example.com"})
        self.assertEqual(r2.status_code, 200)
        r_bad = self.client.post("/api/newsletter", json={"email": "not-an-email"})
        self.assertEqual(r_bad.status_code, 400)


if __name__ == "__main__":
    unittest.main()
