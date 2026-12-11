"""Database initialization and idempotent seed script for MODAVÉ."""

from __future__ import annotations

import json
from werkzeug.security import generate_password_hash

from db import db_session, init_db

PRODUCTS = [
    # --- MEN ---
    {
        "name": "Aurelius Linen Overshirt",
        "slug": "aurelius-linen-overshirt",
        "description": "Tailored from breathable European flax linen with tonal corozo buttons and dual chest patch pockets. Designed to transition effortlessly from crisp morning layering to relaxed evening wear.",
        "price": 3499,
        "compare_at_price": 4299,
        "category": "Men",
        "image": "/static/images/products/aurelius-linen-overshirt.jpg",
        "gallery_images": [
            "/static/images/products/aurelius-linen-overshirt.jpg",
            "/static/images/cat-men.jpg",
        ],
        "is_trending": 1,
        "is_new_arrival": 1,
        "fabric_care": "100% European Flax Linen · Gentle cold wash · Steam inside out",
        "variants": [
            ("S", "Olive", "#5B6049", 8),
            ("M", "Olive", "#5B6049", 12),
            ("L", "Olive", "#5B6049", 10),
            ("XL", "Olive", "#5B6049", 5),
            ("M", "Sand", "#D6CBB8", 9),
            ("L", "Sand", "#D6CBB8", 7),
            ("M", "Charcoal", "#2B2A27", 6),
            ("L", "Charcoal", "#2B2A27", 0),
        ],
    },
    {
        "name": "Sienna Tailored Wool Trousers",
        "slug": "sienna-tailored-wool-trousers",
        "description": "Single-pleat tapered trousers cut from superfine tropical wool-blend suiting. Features an extended waistband tab, horn buttons, and clean drape for year-round Indian climates.",
        "price": 4199,
        "compare_at_price": None,
        "category": "Men",
        "image": "/static/images/products/sienna-tailored-wool-trousers.jpg",
        "gallery_images": [
            "/static/images/products/sienna-tailored-wool-trousers.jpg",
            "/static/images/cat-men.jpg",
        ],
        "is_trending": 1,
        "is_new_arrival": 0,
        "fabric_care": "70% Merino Wool, 30% Recycled Polyester · Dry clean recommended",
        "variants": [
            ("30", "Espresso", "#3D2E27", 6),
            ("32", "Espresso", "#3D2E27", 11),
            ("34", "Espresso", "#3D2E27", 9),
            ("36", "Espresso", "#3D2E27", 4),
            ("30", "Charcoal", "#2B2A27", 5),
            ("32", "Charcoal", "#2B2A27", 8),
            ("34", "Charcoal", "#2B2A27", 7),
        ],
    },
    {
        "name": "Verona Supima Crewneck Tee",
        "slug": "verona-supima-crewneck-tee",
        "description": "Heavyweight 240 GSM combed Supima cotton jersey with a structured ribbed collar and clean architectural drape. Pre-shrunk and enzyme-washed for lasting softness.",
        "price": 1499,
        "compare_at_price": None,
        "category": "Men",
        "image": "/static/images/products/verona-supima-crewneck-tee.jpg",
        "gallery_images": [
            "/static/images/products/verona-supima-crewneck-tee.jpg",
        ],
        "is_trending": 0,
        "is_new_arrival": 1,
        "fabric_care": "100% Supima Cotton (240 GSM) · Machine wash cold",
        "variants": [
            ("S", "Off-White", "#F4F0E8", 14),
            ("M", "Off-White", "#F4F0E8", 18),
            ("L", "Off-White", "#F4F0E8", 15),
            ("XL", "Off-White", "#F4F0E8", 8),
            ("S", "Onyx", "#171614", 10),
            ("M", "Onyx", "#171614", 14),
            ("L", "Onyx", "#171614", 12),
            ("M", "Sage", "#7D8471", 9),
        ],
    },
    {
        "name": "Milan Double-Breasted Trench",
        "slug": "milan-double-breasted-trench",
        "description": "Our signature architectural trench coat crafted from water-repellent organic cotton gabardine. Detailed with storm flaps, raglan sleeves, and a detachable tonal waist belt.",
        "price": 8999,
        "compare_at_price": 10999,
        "category": "Men",
        "image": "/static/images/products/milan-double-breasted-trench.jpg",
        "gallery_images": [
            "/static/images/products/milan-double-breasted-trench.jpg",
            "/static/images/hero-editorial.jpg",
        ],
        "is_trending": 1,
        "is_new_arrival": 0,
        "fabric_care": "100% Water-Repellent Cotton Gabardine · Specialist dry clean",
        "variants": [
            ("M", "Camel", "#C19A6B", 6),
            ("L", "Camel", "#C19A6B", 7),
            ("XL", "Camel", "#C19A6B", 4),
            ("M", "Deep Slate", "#2E3236", 5),
            ("L", "Deep Slate", "#2E3236", 6),
        ],
    },
    {
        "name": "Cortona Merino Knit Polo",
        "slug": "cortona-merino-knit-polo",
        "description": "Fine-gauge 12gg knit polo with an open-placket johnny collar and ribbed cuffs. Lightweight warmth that layers smoothly beneath tailored outerwear.",
        "price": 2899,
        "compare_at_price": None,
        "category": "Men",
        "image": "/static/images/products/cortona-merino-knit-polo.jpg",
        "gallery_images": [
            "/static/images/products/cortona-merino-knit-polo.jpg",
        ],
        "is_trending": 0,
        "is_new_arrival": 0,
        "fabric_care": "85% Extra-Fine Merino Wool, 15% Silk · Hand wash cold, dry flat",
        "variants": [
            ("S", "Oat Beige", "#DDD2C0", 7),
            ("M", "Oat Beige", "#DDD2C0", 10),
            ("L", "Oat Beige", "#DDD2C0", 8),
            ("S", "Forest Olive", "#4A5240", 5),
            ("M", "Forest Olive", "#4A5240", 6),
            ("L", "Forest Olive", "#4A5240", 0),
        ],
    },
    # --- WOMEN ---
    {
        "name": "Atelier Silk-Blend Wrap Trench",
        "slug": "atelier-silk-wrap-trench",
        "description": "Fluid drape meets timeless tailoring. Cut from a lustrous mulberry silk and Tencel twill that moves gracefully with an adjustable self-tie waist belt.",
        "price": 7499,
        "compare_at_price": 8999,
        "category": "Women",
        "image": "/static/images/products/atelier-silk-wrap-trench.jpg",
        "gallery_images": [
            "/static/images/products/atelier-silk-wrap-trench.jpg",
            "/static/images/cat-women.jpg",
        ],
        "is_trending": 1,
        "is_new_arrival": 1,
        "fabric_care": "60% Tencel Lyocell, 40% Mulberry Silk · Dry clean only",
        "variants": [
            ("XS", "Ivory Cream", "#F5F1E8", 5),
            ("S", "Ivory Cream", "#F5F1E8", 9),
            ("M", "Ivory Cream", "#F5F1E8", 11),
            ("L", "Ivory Cream", "#F5F1E8", 6),
            ("S", "Warm Taupe", "#B6A898", 7),
            ("M", "Warm Taupe", "#B6A898", 8),
        ],
    },
    {
        "name": "Solis Pleated Linen Midi Dress",
        "slug": "solis-pleated-linen-midi-dress",
        "description": "Sculpted bodice with crisp knife pleats cascading into an effortless A-line midi skirt. Concealed side zip, deep side-seam pockets, and breathable cotton voile lining.",
        "price": 4699,
        "compare_at_price": None,
        "category": "Women",
        "image": "/static/images/products/solis-pleated-linen-midi-dress.jpg",
        "gallery_images": [
            "/static/images/products/solis-pleated-linen-midi-dress.jpg",
            "/static/images/cat-women.jpg",
        ],
        "is_trending": 0,
        "is_new_arrival": 1,
        "fabric_care": "100% Organic Linen · Machine wash gentle cold",
        "variants": [
            ("XS", "Soft Olive", "#707760", 6),
            ("S", "Soft Olive", "#707760", 10),
            ("M", "Soft Olive", "#707760", 9),
            ("L", "Soft Olive", "#707760", 5),
            ("S", "Warm Sand", "#D9CEBE", 8),
            ("M", "Warm Sand", "#D9CEBE", 7),
        ],
    },
    {
        "name": "Novi Structured Wool Blazer",
        "slug": "novi-structured-wool-blazer",
        "description": "Sharp single-breasted silhouette with softly padded shoulders, peak lapels, and satin cupro lining. Tailored for both boardroom poise and off-duty styling.",
        "price": 6299,
        "compare_at_price": None,
        "category": "Women",
        "image": "/static/images/products/novi-structured-wool-blazer.jpg",
        "gallery_images": [
            "/static/images/products/novi-structured-wool-blazer.jpg",
        ],
        "is_trending": 1,
        "is_new_arrival": 0,
        "fabric_care": "75% Virgin Wool, 25% Silk · Dry clean only",
        "variants": [
            ("XS", "Obsidian", "#1A1918", 5),
            ("S", "Obsidian", "#1A1918", 8),
            ("M", "Obsidian", "#1A1918", 10),
            ("L", "Obsidian", "#1A1918", 6),
            ("S", "Bone", "#EAE3D5", 7),
            ("M", "Bone", "#EAE3D5", 6),
        ],
    },
    {
        "name": "Lucca Ribbed Cashmere Cardigan",
        "slug": "lucca-ribbed-cashmere-cardigan",
        "description": "Sumptuously soft Grade-A Mongolian cashmere knit in an airy vertical rib. Finished with smoked mother-of-pearl buttons and relaxed drop shoulders.",
        "price": 3899,
        "compare_at_price": 4599,
        "category": "Women",
        "image": "/static/images/products/lucca-ribbed-cashmere-cardigan.jpg",
        "gallery_images": [
            "/static/images/products/lucca-ribbed-cashmere-cardigan.jpg",
        ],
        "is_trending": 0,
        "is_new_arrival": 1,
        "fabric_care": "100% Pure Cashmere · Hand wash cold with wool detergent",
        "variants": [
            ("S", "Oatmeal", "#DFD6C7", 8),
            ("M", "Oatmeal", "#DFD6C7", 11),
            ("L", "Oatmeal", "#DFD6C7", 6),
            ("S", "Terracotta Clay", "#A8624D", 5),
            ("M", "Terracotta Clay", "#A8624D", 7),
        ],
    },
    {
        "name": "Cannes Wide-Leg Palazzo Trousers",
        "slug": "cannes-wide-leg-palazzo",
        "description": "High-waisted palazzo trousers with sweeping wide legs and crisp front creases. Currently archived from our seasonal run — restocking soon.",
        "price": 3199,
        "compare_at_price": None,
        "category": "Women",
        "image": "/static/images/products/cannes-wide-leg-palazzo.jpg",
        "gallery_images": [
            "/static/images/products/cannes-wide-leg-palazzo.jpg",
        ],
        "is_trending": 0,
        "is_new_arrival": 0,
        "fabric_care": "100% Linen Viscose Blend · Gentle cold wash",
        "variants": [
            ("XS", "Chalk White", "#F4F1EA", 0),
            ("S", "Chalk White", "#F4F1EA", 0),
            ("M", "Chalk White", "#F4F1EA", 0),
            ("S", "Espresso", "#3D2E27", 0),
            ("M", "Espresso", "#3D2E27", 0),
        ],
    },
    # --- KIDS ---
    {
        "name": "Piccolo Organic Knit Cardigan",
        "slug": "piccolo-organic-knit-cardigan",
        "description": "GOTS-certified organic cotton knit cardigan crafted for everyday comfort and movement. Features natural wood buttons and softly ribbed cuffs.",
        "price": 1899,
        "compare_at_price": None,
        "category": "Kids",
        "image": "/static/images/products/piccolo-organic-knit-cardigan.jpg",
        "gallery_images": [
            "/static/images/products/piccolo-organic-knit-cardigan.jpg",
            "/static/images/cat-kids.jpg",
        ],
        "is_trending": 1,
        "is_new_arrival": 1,
        "fabric_care": "100% GOTS Organic Cotton · Machine wash cold gentle",
        "variants": [
            ("4-5Y", "Warm Beige", "#D8CBB8", 10),
            ("6-7Y", "Warm Beige", "#D8CBB8", 12),
            ("8-9Y", "Warm Beige", "#D8CBB8", 9),
            ("10-11Y", "Warm Beige", "#D8CBB8", 6),
            ("4-5Y", "Sage Green", "#7D8770", 8),
            ("6-7Y", "Sage Green", "#7D8770", 9),
        ],
    },
    {
        "name": "Aria Poplin Peter Pan Shirt",
        "slug": "aria-poplin-peter-pan-shirt",
        "description": "Crisp breathable organic cotton poplin shirt with a softly rounded collar and pleat back yoke for unrestricted play and festive gatherings.",
        "price": 1399,
        "compare_at_price": None,
        "category": "Kids",
        "image": "/static/images/products/aria-poplin-peter-pan-shirt.jpg",
        "gallery_images": [
            "/static/images/products/aria-poplin-peter-pan-shirt.jpg",
        ],
        "is_trending": 0,
        "is_new_arrival": 1,
        "fabric_care": "100% Organic Cotton Poplin · Warm iron",
        "variants": [
            ("4-5Y", "Crisp Ivory", "#F7F4EC", 11),
            ("6-7Y", "Crisp Ivory", "#F7F4EC", 14),
            ("8-9Y", "Crisp Ivory", "#F7F4EC", 10),
            ("4-5Y", "Sky Mist", "#BAC7D1", 7),
            ("6-7Y", "Sky Mist", "#BAC7D1", 8),
        ],
    },
    {
        "name": "Luca Relaxed Twill Chinos",
        "slug": "luca-relaxed-twill-chinos",
        "description": "Soft brushed cotton twill chinos with an interior adjustable elastic waistband and reinforced knee seams built for active comfort.",
        "price": 1599,
        "compare_at_price": None,
        "category": "Kids",
        "image": "/static/images/products/luca-relaxed-twill-chinos.jpg",
        "gallery_images": [
            "/static/images/products/luca-relaxed-twill-chinos.jpg",
            "/static/images/cat-kids.jpg",
        ],
        "is_trending": 0,
        "is_new_arrival": 0,
        "fabric_care": "98% Cotton, 2% Elastane · Machine wash cold",
        "variants": [
            ("4-5Y", "Olive", "#5B6049", 9),
            ("6-7Y", "Olive", "#5B6049", 12),
            ("8-9Y", "Olive", "#5B6049", 10),
            ("10-11Y", "Olive", "#5B6049", 7),
            ("6-7Y", "Khaki", "#C5B49A", 8),
            ("8-9Y", "Khaki", "#C5B49A", 9),
        ],
    },
    {
        "name": "Bambino Quilted Field Jacket",
        "slug": "bambino-quilted-field-jacket",
        "description": "Lightweight diamond-quilted transitional jacket with corduroy collar trim, snap-storm placket, and cozy recycled fleece lining.",
        "price": 2699,
        "compare_at_price": 3199,
        "category": "Kids",
        "image": "/static/images/products/bambino-quilted-field-jacket.jpg",
        "gallery_images": [
            "/static/images/products/bambino-quilted-field-jacket.jpg",
        ],
        "is_trending": 1,
        "is_new_arrival": 0,
        "fabric_care": "100% Recycled Nylon Shell · Machine wash cold",
        "variants": [
            ("6-7Y", "Camel", "#C19A6B", 7),
            ("8-9Y", "Camel", "#C19A6B", 8),
            ("10-11Y", "Camel", "#C19A6B", 5),
            ("6-7Y", "Charcoal", "#2B2A27", 6),
            ("8-9Y", "Charcoal", "#2B2A27", 7),
        ],
    },
    {
        "name": "Mira Linen Ruffle Dress",
        "slug": "mira-linen-ruffle-dress",
        "description": "Airy linen-cotton dress featuring delicate shoulder flutter details and a relaxed tiered skirt that stays cool through warm afternoons.",
        "price": 1999,
        "compare_at_price": None,
        "category": "Kids",
        "image": "/static/images/products/mira-linen-ruffle-dress.jpg",
        "gallery_images": [
            "/static/images/products/mira-linen-ruffle-dress.jpg",
        ],
        "is_trending": 0,
        "is_new_arrival": 1,
        "fabric_care": "55% Linen, 45% Organic Cotton · Gentle wash cold",
        "variants": [
            ("4-5Y", "Blush Cream", "#EADCD4", 9),
            ("6-7Y", "Blush Cream", "#EADCD4", 11),
            ("8-9Y", "Blush Cream", "#EADCD4", 7),
            ("4-5Y", "Soft Oat", "#DED4C4", 8),
            ("6-7Y", "Soft Oat", "#DED4C4", 6),
        ],
    },
    # --- ACCESSORIES ---
    {
        "name": "Palazzo Sculpted Leather Tote",
        "slug": "palazzo-sculpted-leather-tote",
        "description": "Hand-crafted from full-grain vegetable-tanned leather with architectural gussets, suede-lined interior, and padded 14-inch laptop sleeve.",
        "price": 5499,
        "compare_at_price": 6499,
        "category": "Accessories",
        "image": "/static/images/products/palazzo-sculpted-leather-tote.jpg",
        "gallery_images": [
            "/static/images/products/palazzo-sculpted-leather-tote.jpg",
            "/static/images/cat-accessories.jpg",
        ],
        "is_trending": 1,
        "is_new_arrival": 1,
        "fabric_care": "100% Full-Grain Vegetable-Tanned Leather · Wipe with dry soft cloth",
        "variants": [
            ("One Size", "Cognac", "#9E5B34", 10),
            ("One Size", "Espresso Black", "#211E1C", 8),
        ],
    },
    {
        "name": "Como Tortoiseshell Sunglasses",
        "slug": "como-tortoiseshell-sunglasses",
        "description": "Hand-polished Italian Mazzucchelli bio-acetate frames paired with UV400 polarized CR-39 lenses and five-barrel gold hinges.",
        "price": 2499,
        "compare_at_price": None,
        "category": "Accessories",
        "image": "/static/images/products/como-tortoiseshell-sunglasses.jpg",
        "gallery_images": [
            "/static/images/products/como-tortoiseshell-sunglasses.jpg",
            "/static/images/cat-accessories.jpg",
        ],
        "is_trending": 1,
        "is_new_arrival": 0,
        "fabric_care": "Bio-Acetate Frame · Includes linen hard case and microfiber cloth",
        "variants": [
            ("One Size", "Amber Tortoise", "#7A4B2A", 14),
            ("One Size", "Matte Onyx", "#1A1A1A", 11),
        ],
    },
    {
        "name": "Bologna Woven Cashmere Scarf",
        "slug": "bologna-woven-cashmere-scarf",
        "description": "Generously proportioned unisex scarf loomed from brushed cashmere with fine eyelash-fringe edges. Featherlight warmth for travel and evening wear.",
        "price": 2199,
        "compare_at_price": None,
        "category": "Accessories",
        "image": "/static/images/products/bologna-woven-cashmere-scarf.jpg",
        "gallery_images": [
            "/static/images/products/bologna-woven-cashmere-scarf.jpg",
        ],
        "is_trending": 0,
        "is_new_arrival": 1,
        "fabric_care": "100% Brushed Cashmere · Dry clean or cold hand soak",
        "variants": [
            ("One Size", "Warm Camel", "#C7A67B", 12),
            ("One Size", "Heather Grey", "#9E9B95", 9),
        ],
    },
    {
        "name": "Modena Braided Calfskin Belt",
        "slug": "modena-braided-calfskin-belt",
        "description": "Supple hand-plaited calfskin belt with a brushed solid-brass buckle. Adjustable weave fastens comfortably at any point for an exact fit.",
        "price": 1699,
        "compare_at_price": None,
        "category": "Accessories",
        "image": "/static/images/products/modena-braided-calfskin-belt.jpg",
        "gallery_images": [
            "/static/images/products/modena-braided-calfskin-belt.jpg",
        ],
        "is_trending": 0,
        "is_new_arrival": 0,
        "fabric_care": "100% Italian Calfskin · Condition seasonally",
        "variants": [
            ("S/M", "Dark Espresso", "#3D2B22", 10),
            ("M/L", "Dark Espresso", "#3D2B22", 12),
            ("S/M", "Tan", "#B88454", 8),
            ("M/L", "Tan", "#B88454", 9),
        ],
    },
    {
        "name": "Riviera Canvas Weekender Bag",
        "slug": "riviera-canvas-weekender-bag",
        "description": "Structured 18oz organic cotton canvas duffle reinforced with saddle leather handles, brass feet, and a detachable webbing shoulder strap.",
        "price": 4899,
        "compare_at_price": None,
        "category": "Accessories",
        "image": "/static/images/products/riviera-canvas-weekender-bag.jpg",
        "gallery_images": [
            "/static/images/products/riviera-canvas-weekender-bag.jpg",
        ],
        "is_trending": 0,
        "is_new_arrival": 1,
        "fabric_care": "18oz Organic Cotton Canvas & Saddle Leather · Spot clean only",
        "variants": [
            ("One Size", "Natural Ecru", "#EAE4D7", 7),
            ("One Size", "Olive Canvas", "#59604B", 6),
        ],
    },
]


def seed_database(db_path: str | None = None, reset: bool = False) -> None:
    """Create tables and populate products, variants, and a demo customer account."""
    init_db(db_path)

    with db_session(db_path) as conn:
        if reset:
            conn.executescript(
                """
                DELETE FROM order_items;
                DELETE FROM orders;
                DELETE FROM cart_items;
                DELETE FROM product_variants;
                DELETE FROM products;
                DELETE FROM sessions;
                DELETE FROM users;
                DELETE FROM newsletter_subscribers;
                """
            )

        existing_count = conn.execute("SELECT COUNT(*) FROM products").fetchone()[0]
        if existing_count == 0:
            for item in PRODUCTS:
                total_stock = sum(v[3] for v in item["variants"])
                cursor = conn.execute(
                    """
                    INSERT INTO products (
                        name, slug, description, price, compare_at_price,
                        category, image, gallery_images, stock,
                        is_trending, is_new_arrival, fabric_care
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        item["name"],
                        item["slug"],
                        item["description"],
                        item["price"],
                        item["compare_at_price"],
                        item["category"],
                        item["image"],
                        json.dumps(item["gallery_images"]),
                        total_stock,
                        item["is_trending"],
                        item["is_new_arrival"],
                        item["fabric_care"],
                    ),
                )
                product_id = cursor.lastrowid
                for size, colour, colour_hex, v_stock in item["variants"]:
                    conn.execute(
                        """
                        INSERT INTO product_variants (product_id, size, colour, colour_hex, stock)
                        VALUES (?, ?, ?, ?, ?)
                        """,
                        (product_id, size, colour, colour_hex, v_stock),
                    )

        # Seed demo customer account if not already present
        demo_email = "demo@modave.in"
        demo_user = conn.execute(
            "SELECT id FROM users WHERE email = ?", (demo_email,)
        ).fetchone()

        if demo_user is None:
            pw_hash = generate_password_hash("Modave@2026")
            cur = conn.execute(
                """
                INSERT INTO users (name, email, password_hash, phone)
                VALUES (?, ?, ?, ?)
                """,
                ("Aarav Mehta", demo_email, pw_hash, "9876543210"),
            )
            demo_user_id = cur.lastrowid

            # Add one realistic past order for the demo user so order history is immediately visible
            prod = conn.execute(
                "SELECT id, name, price, image FROM products WHERE slug = ?",
                ("aurelius-linen-overshirt",),
            ).fetchone()
            var = None
            if prod:
                var = conn.execute(
                    "SELECT id, size, colour FROM product_variants WHERE product_id = ? LIMIT 1",
                    (prod["id"],),
                ).fetchone()

            if prod and var:
                subtotal = prod["price"]
                shipping = 0 if subtotal > 1999 else 99
                total = subtotal + shipping
                ord_cur = conn.execute(
                    """
                    INSERT INTO orders (
                        user_id, order_number, customer_name, email, phone,
                        shipping_address, city, state, pin_code,
                        subtotal, shipping, total, payment_method, status
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        demo_user_id,
                        "MDV-20261201-1042",
                        "Aarav Mehta",
                        demo_email,
                        "9876543210",
                        "402 Horizon Crest, Linking Road, Bandra West",
                        "Mumbai",
                        "Maharashtra",
                        "400050",
                        subtotal,
                        shipping,
                        total,
                        "Cash on Delivery",
                        "Pending",
                    ),
                )
                conn.execute(
                    """
                    INSERT INTO order_items (
                        order_id, product_id, variant_id, product_name,
                        product_image, selected_size, selected_colour,
                        quantity, unit_price
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        ord_cur.lastrowid,
                        prod["id"],
                        var["id"],
                        prod["name"],
                        prod["image"],
                        var["size"],
                        var["colour"],
                        1,
                        prod["price"],
                    ),
                )


if __name__ == "__main__":
    seed_database()
    print("MODAVE database initialized and seeded successfully.")
