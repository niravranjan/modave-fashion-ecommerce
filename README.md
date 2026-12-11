# MODAVÉ — B2C Fashion E-Commerce Platform

> **Wear Your Style. Define Your Identity.**

MODAVÉ is a full-stack B2C fashion e-commerce platform built for Men, Women, Kids, and Accessories. It pairs an editorial minimalist storefront with persistent SQLite inventory management, server-managed customer sessions, variant-level stock enforcement, and transactional Cash on Delivery (COD) checkout.

---

## 1. Project Overview

MODAVÉ provides an end-to-end online retail experience:

- Editorial storefront featuring curated categories, trending pieces, new arrivals, brand story, and a database-backed newsletter dispatch.
- Dynamic product catalogue across **Men**, **Women**, **Kids**, and **Accessories** with keyword search, category filters, sorting (`newest`, `featured`, `price_asc`, `price_desc`), and in-stock filtering.
- Variant-aware Product Details Pages enforcing colour/size selection, out-of-stock variant locking, and live stock caps.
- Persistent shopping bag with guest-to-authenticated cart merging, variant-level line items, quantity controls, and server-side INR subtotal/shipping/total calculation.
- Transactional Cash on Delivery (COD) checkout with Indian mobile & 6-digit PIN validation, atomic inventory deduction, price-snapshot order items, and private customer order history.

---

## 2. Technology Stack

- **Backend:** Python 3.13, Flask 3.1.3, Werkzeug 3.1.8, Jinja2 3.1.6
- **Database:** SQLite 3 (relational schema with `PRAGMA foreign_keys = ON` and `BEGIN IMMEDIATE` checkout transactions)
- **Authentication:** Salted cryptographic password hashing (`werkzeug.security`) + server-managed expiring session tokens stored in SQLite (`HttpOnly`, `SameSite=Lax` cookies)
- **Frontend:** Semantic HTML5, custom editorial CSS design system, Vanilla ES6+ JavaScript

> *Architecture Note:* Python + Flask + SQLite was selected for zero-config reliability, deterministic transactional locking, and fast local execution without external runtime dependencies.

---

## 3. Prerequisites

- **Python 3.11+** (verified on Python 3.13)
- **pip** (Python package manager)
- **Git** (optional, for version control)

---

## 4. Installation Instructions

Clone the repository and install Python dependencies inside a virtual environment:

```bash
git clone <your-public-repo-url>/modave-fashion-ecommerce.git
cd modave-fashion-ecommerce

python3 -m venv .venv
source .venv/bin/activate   # On Windows: .venv\Scripts\activate

pip install -r requirements.txt
```

---

## 5. Environment Configuration

Copy `.env.example` to `.env` and set a strong secret key before starting the server:

```bash
cp .env.example .env
```

Available variables in `.env`:

| Variable | Description | Default |
|---|---|---|
| `FLASK_ENV` | Runtime mode (`development` or `production`) | `development` |
| `PORT` | Local HTTP port | `5050` |
| `SECRET_KEY` | Cryptographic secret used by Flask | Ephemeral random hex if unset |
| `DATABASE_PATH` | SQLite database file path | `modave.db` |
| `SESSION_TTL_DAYS` | Server-managed login session lifetime | `7` |
| `FREE_SHIPPING_THRESHOLD` | Order subtotal (INR) above which shipping is free | `1999` |
| `STANDARD_SHIPPING_FEE` | Standard shipping fee (INR) at or below threshold | `99` |

---

## 6. Database Setup

The relational SQLite schema is defined in `db.py` across 8 tables: `users`, `sessions`, `products`, `product_variants`, `cart_items`, `orders`, `order_items`, and `newsletter_subscribers`.

Running the seed script (or starting `app.py`) automatically initializes all tables and foreign-key indexes.

---

## 7. Database Seeding

Run the idempotent seed script to populate **20 products** across Men (5), Women (5), Kids (5), and Accessories (5) with size/colour variants, plus a demo customer account and sample order:

```bash
python3 seed.py
```

---

## 8. Running the Application

Start the Flask server locally:

```bash
python3 app.py
```

Then open your browser at:

- **Storefront:** `http://127.0.0.1:5050`

To run the automated test suite:

```bash
python3 -m unittest discover -s tests -v
```

---

## 9. Project Structure

```text
modave-fashion-ecommerce/
├── app.py                        # Flask application, SSR routes, and JSON APIs
├── config.py                     # Environment variable and .env loader
├── db.py                         # SQLite connection, schema DDL, and transaction helpers
├── services.py                   # Auth, sessions, catalogue, cart, and COD checkout logic
├── seed.py                       # Idempotent 20-product + demo customer database seeder
├── requirements.txt              # Python dependencies
├── .env.example                  # Environment configuration template
├── MODAVE_Project_Proposal.pdf   # Client freelance project proposal (13 sections)
├── MODAVE_Marketing_Poster.png   # 4:5 Instagram-ready promotional poster (PNG)
├── MODAVE_Marketing_Poster.jpg   # 4:5 Instagram-ready promotional poster (JPG)
├── static/
│   ├── css/styles.css            # Editorial design system (warm cream, charcoal, olive)
│   ├── js/app.js                 # Mobile menu, newsletter form, header cart badge
│   └── images/                   # Editorial hero, category, and 20 product images + SVG fallback
├── templates/
│   ├── base.html                 # Shared header, announcement bar, mobile drawer, footer
│   ├── index.html                # Editorial homepage
│   ├── catalogue.html            # Filterable/searchable product catalogue
│   ├── product.html              # Variant-aware product details page
│   ├── cart.html                 # Persistent shopping bag
│   ├── checkout.html             # Indian address + Cash on Delivery checkout
│   ├── order_detail.html         # Order confirmation & itemized receipt
│   ├── login.html                # Customer sign-in
│   ├── register.html             # Customer registration
│   ├── account.html              # Customer profile editor & private order history
│   └── 404.html                  # Graceful not-found view
└── tests/
    └── test_app.py               # Automated API, auth, cart, and checkout QA suite
```

---

## 10. Implemented Features

- **Homepage:** Announcement bar, responsive navigation with mobile drawer, live search, cart item badge, editorial hero (`"Wear Your Style. Define Your Identity."`), featured categories, trending & new arrival grids, promotional banner, brand story, functional newsletter subscription, and footer.
- **Catalogue:** Dynamic SQLite filtering across Men, Women, Kids, and Accessories, keyword search, sorting, in-stock filter, clear out-of-stock indicators, and empty-state recovery.
- **Product Details:** Multi-image gallery, interactive colour & size selection, invalid/out-of-stock variant blocking, stock-capped quantity selector, and Add to Bag feedback.
- **Authentication & Profile:** Validated registration & login, duplicate email prevention, salted password hashing, server-side SQLite sessions, guest-to-user cart merging, profile updates, and user-isolated order history.
- **Shopping Bag & Checkout:** Server-computed INR prices, variant separation, Indian mobile/PIN validation, Cash on Delivery (COD), atomic stock deduction, and order confirmation receipts.

---

## 11. Demo Account Instructions

A seeded demo customer account is included for immediate testing:

- **Email:** `demo@modave.in`
- **Password:** `Modave@2026`

Signing in with these credentials gives immediate access to `/account` with pre-populated profile details and an existing sample order (`MDV-20261201-1042`), or you may register a fresh customer account at `/register`.

---

## 12. Known Limitations

- **Payment Gateway:** Configured for **Cash on Delivery (COD)** only; online payment gateways (UPI/cards via Razorpay/Stripe) are intentionally excluded for local demo execution without third-party merchant credentials.
- **Database Scale:** Uses SQLite 3 for zero-setup local portability; high-concurrency multi-instance production deployments should migrate `db.py` to PostgreSQL.
- **Admin Inventory UI:** Product creation and stock replenishment are managed via `seed.py` and SQLite rather than a separate admin back-office panel.
