"""Idempotent seed data for Swiggy CampusBite prototype."""

from __future__ import annotations

import json
from datetime import datetime, timezone

from .database import db_session

IMG_BIRYANI = "https://images.unsplash.com/photo-1563379091339-03b21ab4a4f8?auto=format&fit=crop&w=800&q=80"
IMG_DOSA = "https://images.unsplash.com/photo-1668236543090-82eba5ee5976?auto=format&fit=crop&w=800&q=80"
IMG_BURGER = "https://images.unsplash.com/photo-1568901346375-23c9450c58cd?auto=format&fit=crop&w=800&q=80"
IMG_PIZZA = "https://images.unsplash.com/photo-1513104890138-7c749659a591?auto=format&fit=crop&w=800&q=80"
IMG_NOODLES = "https://images.unsplash.com/photo-1585032226651-759b368d7246?auto=format&fit=crop&w=800&q=80"
IMG_ROLL = "https://images.unsplash.com/photo-1626700051175-6818013e1d4f?auto=format&fit=crop&w=800&q=80"
IMG_PANEER = "https://images.unsplash.com/photo-1631452180519-c014fe946bc7?auto=format&fit=crop&w=800&q=80"
IMG_THALI = "https://images.unsplash.com/photo-1546833999-b9f581a1996d?auto=format&fit=crop&w=800&q=80"
IMG_CHAI = "https://images.unsplash.com/photo-1571934811356-5cc061b6821f?auto=format&fit=crop&w=800&q=80"
IMG_MOMOS = "https://images.unsplash.com/photo-1625220194771-7ebdea0b70b9?auto=format&fit=crop&w=800&q=80"
IMG_BOWL = "https://images.unsplash.com/photo-1512058564366-18510be2db19?auto=format&fit=crop&w=800&q=80"
IMG_MAGGI = "https://images.unsplash.com/photo-1612929633738-8fe44f7ec841?auto=format&fit=crop&w=800&q=80"
IMG_WAFFLE = "https://images.unsplash.com/photo-1562376552-0d160a2f238d?auto=format&fit=crop&w=800&q=80"
IMG_PARATHA = "https://images.unsplash.com/photo-1601050690597-df0568f70950?auto=format&fit=crop&w=800&q=80"
IMG_COFFEE = "https://images.unsplash.com/photo-1461023058943-07fcbe16d735?auto=format&fit=crop&w=800&q=80"
IMG_PASTA = "https://images.unsplash.com/photo-1621996346565-e3dbc646d9a9?auto=format&fit=crop&w=800&q=80"
IMG_SANDWICH = "https://images.unsplash.com/photo-1528735602780-2552fd46c7af?auto=format&fit=crop&w=800&q=80"


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def seed_db() -> None:
    """Populate database once if core catalog is empty."""
    now = _now_iso()
    with db_session() as conn:
        # 1. Default student profile
        existing_user = conn.execute(
            "SELECT id FROM user_profiles WHERE id = ?", ("student_1",)
        ).fetchone()
        if not existing_user:
            conn.execute(
                """
                INSERT INTO user_profiles
                (id, name, email, campus_name, hostel_block, default_budget, dietary_pref,
                 spice_level, favorite_cuisines, favorite_tags, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    "student_1",
                    "Aarav Sharma",
                    "aarav.s@campus.edu",
                    "Greenfield Tech Campus",
                    "Block A (Men)",
                    180,
                    "all",
                    "medium",
                    json.dumps(["South Indian", "Biryani", "Rolls", "North Indian"]),
                    json.dumps(["budget", "filling", "crispy", "late-night"]),
                    now,
                ),
            )

        # 2. Hostel blocks
        if conn.execute("SELECT COUNT(*) AS c FROM hostel_blocks").fetchone()["c"] == 0:
            hostel_blocks = [
                ("blk_a", "Block A (Men)", "BLK-A", "Hostel Gate 1", "02:30 AM", 4, "Drop at Security Desk beside Cycle Stand.", 1),
                ("blk_b", "Block B (Men)", "BLK-B", "Hostel Gate 1", "02:30 AM", 6, "Call on arrival; pick-up at main portico.", 1),
                ("blk_c", "Block C (Women)", "BLK-C", "East Hostel Gate", "01:30 AM", 5, "Drop only at East Gate parcel rack before 1:30 AM.", 1),
                ("blk_d", "PG Annex / North", "BLK-D", "Main Campus Arch", "03:00 AM", 8, "Meet delivery partner near the ATM kiosk.", 1),
                ("blk_e", "Block E (Grad)", "BLK-E", "Library Side Gate", "02:00 AM", 5, "Leave at parcel locker shelf near reception.", 1),
            ]
            conn.executemany(
                """
                INSERT INTO hostel_blocks
                (id, name, code, gate_name, late_night_cutoff, extra_eta_mins, drop_instructions, is_active_now)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                hostel_blocks,
            )

        # 3. Restaurants
        if conn.execute("SELECT COUNT(*) AS c FROM restaurants").fetchone()["c"] == 0:
            restaurants = [
                (
                    "rest_canteen_bowl",
                    "Campus Bowl Co.",
                    "North Indian • Bowls",
                    "Homestyle rajma, paneer & biryani bowls made for student budgets",
                    IMG_BOWL,
                    4.5, 840, 130, 18, 0.4, 0, 1, 1,
                    "10:00 AM - 02:30 AM", "02:30 AM", 1, "₹50 OFF ABOVE ₹149", "Food Court", "simulated"
                ),
                (
                    "rest_dosa_express",
                    "Anna Dosa Express",
                    "South Indian • Tiffin",
                    "Crisp ghee dosas, filter coffee & combo plates from ₹65",
                    IMG_DOSA,
                    4.7, 1320, 95, 14, 0.3, 1, 1, 0,
                    "07:00 AM - 11:00 PM", "11:00 PM", 0, "FLAT 20% STUDENT DEAL", "Main Gate", "simulated"
                ),
                (
                    "rest_midnight_maggi",
                    "Night Owl Maggi & Chai",
                    "Late Night • Snacks",
                    "Exam-week fuel: loaded Maggi, bun maska, sandwiches & adrak chai",
                    IMG_MAGGI,
                    4.4, 960, 85, 16, 0.5, 1, 1, 1,
                    "05:00 PM - 03:30 AM", "03:30 AM", 1, "FREE CHAI ABOVE ₹159", "Hostel Gate 1", "simulated"
                ),
                (
                    "rest_biryani_adda",
                    "Biryani Adda 24",
                    "Biryani • Kebabs",
                    "Hyderabadi dum biryani, single pots & group buckets",
                    IMG_BIRYANI,
                    4.6, 1580, 170, 24, 0.9, 0, 1, 1,
                    "11:30 AM - 02:00 AM", "02:00 AM", 1, "COMBO SAVE ₹60", "East Market", "simulated"
                ),
                (
                    "rest_roll_theory",
                    "Roll Theory",
                    "Rolls • Momos",
                    "Flaky kathi rolls & fiery tandoori momos right off campus",
                    IMG_ROLL,
                    4.5, 670, 115, 19, 0.6, 0, 1, 1,
                    "12:00 PM - 02:00 AM", "02:00 AM", 1, "BUY 2 ROLLS SAVE ₹40", "Main Gate", "simulated"
                ),
                (
                    "rest_wok_n_noodle",
                    "Wok & Noodle Bar",
                    "Chinese • Asian",
                    "Street-style Hakka noodles, chilli paneer & schezwan fried rice",
                    IMG_NOODLES,
                    4.3, 540, 145, 22, 0.8, 0, 1, 1,
                    "12:30 PM - 01:30 AM", "01:30 AM", 0, "FREE MOMOS > ₹249", "Food Court", "simulated"
                ),
                (
                    "rest_crust_lab",
                    "Crust Lab Pizzeria",
                    "Pizza • Pasta",
                    "Thin-crust personal & dorm-share pizzas baked fresh",
                    IMG_PIZZA,
                    4.4, 790, 185, 27, 1.1, 0, 1, 1,
                    "12:00 PM - 02:30 AM", "02:30 AM", 0, "SQUAD BOX ₹399", "East Market", "simulated"
                ),
                (
                    "rest_burger_yard",
                    "Burger Yard",
                    "Burgers • Shakes",
                    "Smash burgers, peri-peri fries & thick cold coffee",
                    IMG_BURGER,
                    4.3, 620, 150, 21, 0.7, 0, 0, 0,
                    "11:00 AM - 10:30 PM", "10:30 PM", 0, "STUDENT COMBO ₹129", "Main Gate", "simulated"
                ),
                (
                    "rest_sweet_crave",
                    "Hostel Waffle & Brew",
                    "Desserts • Coffee",
                    "Late-night Belgian waffles, brownie jars & iced lattes",
                    IMG_WAFFLE,
                    4.6, 480, 125, 20, 0.6, 1, 1, 1,
                    "04:00 PM - 03:00 AM", "03:00 AM", 1, "₹30 OFF DESSERTS", "Hostel Gate 1", "simulated"
                ),
            ]
            conn.executemany(
                """
                INSERT INTO restaurants
                (id, name, cuisine, tagline, image_url, rating, rating_count, avg_price_for_one,
                 delivery_mins, distance_km, is_veg_only, is_open_now, is_late_night, open_hours,
                 open_until, hostel_gate_only, offer_badge, campus_zone, data_source)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                restaurants,
            )

        # 4. Menu items (30 rich student dishes)
        if conn.execute("SELECT COUNT(*) AS c FROM menu_items").fetchone()["c"] == 0:
            items = [
                # Campus Bowl Co.
                ("item_rajma_bowl", "rest_canteen_bowl", "Rajma Chawal Comfort Bowl", "Slow-cooked Punjabi rajma over steamed jeera rice with mint chutney.", "Meals", 99, 129, 1, 1, 1, 1, "mild", 460, 12, 4.6, ["budget", "filling", "comfort", "lunch", "dinner", "protein"], IMG_BOWL),
                ("item_paneer_makhani_bowl", "rest_canteen_bowl", "Paneer Makhani Rice Bowl", "Creamy tomato paneer gravy paired with saffron pulao and crunchy onions.", "Meals", 149, 189, 1, 1, 1, 0, "medium", 540, 15, 4.7, ["filling", "creamy", "dinner", "lunch", "late-night"], IMG_PANEER),
                ("item_chicken_curry_bowl", "rest_canteen_bowl", "Homestyle Chicken Curry Bowl", "Tender boneless chicken simmered in spiced onion gravy with basmati rice.", "Meals", 169, 209, 0, 1, 1, 1, "medium", 590, 16, 4.6, ["protein", "filling", "dinner", "lunch", "late-night"], IMG_THALI),
                ("item_aloo_paratha_duo", "rest_canteen_bowl", "Stuffed Aloo Paratha Duo", "Two ghee-toasted parathas served with thick curd and spicy mango pickle.", "Parathas", 89, 110, 1, 0, 1, 1, "mild", 510, 14, 4.4, ["breakfast", "budget", "filling", "late-night"], IMG_PARATHA),

                # Anna Dosa Express
                ("item_masala_dosa", "rest_dosa_express", "Crispy Ghee Masala Dosa", "Golden fermented dosa stuffed with spiced potato masala, sambar & 2 chutneys.", "South Indian", 79, 99, 1, 1, 0, 1, "medium", 370, 10, 4.8, ["breakfast", "budget", "crispy", "south-indian", "light"], IMG_DOSA),
                ("item_podi_idli", "rest_dosa_express", "Ghee Podi Button Idlis", "Soft steamed mini idlis tossed in roasted gunpowder podi and warm ghee.", "South Indian", 75, 95, 1, 1, 0, 1, "spicy", 320, 8, 4.7, ["breakfast", "snacks", "budget", "south-indian", "quick"], IMG_DOSA),
                ("item_paneer_dosa", "rest_dosa_express", "Pepper Paneer Roast Dosa", "Crisp roast filled with grated paneer, black pepper & fresh coriander.", "South Indian", 125, 150, 1, 0, 0, 0, "medium", 440, 12, 4.5, ["lunch", "dinner", "protein", "south-indian"], IMG_DOSA),
                ("item_filter_coffee", "rest_dosa_express", "Degree Filter Coffee (Tall)", "Authentic brass-frothed South Indian filter coffee for morning lectures.", "Beverages", 49, 60, 1, 0, 0, 1, "mild", 120, 5, 4.8, ["breakfast", "budget", "beverage", "caffeine"], IMG_COFFEE),

                # Night Owl Maggi & Chai
                ("item_cheese_maggi", "rest_midnight_maggi", "Loaded Cheese Masala Maggi", "Double-masala Maggi simmered with butter, sweet corn, chilli flakes & cheese.", "Maggi", 79, 99, 1, 1, 1, 1, "medium", 430, 9, 4.6, ["late-night", "budget", "comfort", "snacks", "quick"], IMG_MAGGI),
                ("item_peri_egg_maggi", "rest_midnight_maggi", "Peri-Peri Egg Maggi", "Fiery masala noodles topped with two soft-scrambled pepper eggs.", "Maggi", 95, 115, 0, 1, 1, 1, "spicy", 470, 10, 4.5, ["late-night", "protein", "budget", "spicy"], IMG_MAGGI),
                ("item_grilled_club", "rest_midnight_maggi", "Bombay Masala Grilled Sandwich", "Toasted double-decker with spiced potato, green chutney, veggies & cheese.", "Sandwiches", 89, 110, 1, 0, 1, 1, "medium", 410, 11, 4.4, ["late-night", "snacks", "budget", "crispy"], IMG_SANDWICH),
                ("item_adrak_chai_flask", "rest_midnight_maggi", "Study Group Adrak Chai Flask (4 Cups)", "Freshly brewed ginger cardamom chai packed hot for late-night group sessions.", "Beverages", 119, 149, 1, 1, 1, 1, "mild", 280, 10, 4.7, ["late-night", "group", "beverage", "caffeine"], IMG_CHAI),

                # Biryani Adda 24
                ("item_veg_biryani_solo", "rest_biryani_adda", "Subz Dum Biryani (Student Box)", "Fragrant layered vegetable biryani served with mirchi salan and cool raita.", "Biryani", 139, 169, 1, 0, 1, 1, "medium", 520, 18, 4.4, ["budget", "filling", "dinner", "lunch", "late-night"], IMG_BIRYANI),
                ("item_chk_biryani_solo", "rest_biryani_adda", "Hyderabadi Chicken Dum Biryani", "Aromatic long-grain basmati with tender spiced chicken leg, salan & raita.", "Biryani", 179, 220, 0, 1, 1, 1, "spicy", 640, 18, 4.8, ["bestseller", "protein", "filling", "dinner", "late-night"], IMG_BIRYANI),
                ("item_egg_biryani", "rest_biryani_adda", "Double Egg Dum Biryani", "Two masala-seared eggs layered into saffron-kissed dum biryani rice.", "Biryani", 135, 160, 0, 0, 1, 1, "medium", 560, 15, 4.5, ["budget", "protein", "filling", "late-night"], IMG_BIRYANI),
                ("item_biryani_bucket", "rest_biryani_adda", "Dorm Squad Chicken Biryani Bucket", "Shareable pot serving 4 hungry friends with extra raita, salan & boiled eggs.", "Group Combos", 549, 649, 0, 1, 1, 0, "spicy", 2400, 25, 4.8, ["group", "dinner", "late-night", "filling"], IMG_BIRYANI),

                # Roll Theory
                ("item_paneer_tikka_roll", "rest_roll_theory", "Smoky Paneer Tikka Roll", "Char-grilled paneer cubes wrapped in laccha paratha with mint mayo & onions.", "Rolls", 119, 145, 1, 1, 1, 1, "medium", 430, 12, 4.6, ["budget", "snacks", "dinner", "late-night", "protein"], IMG_ROLL),
                ("item_chicken_kathi_roll", "rest_roll_theory", "Double Chicken Egg Kathi Roll", "Juicy masala chicken and egg omelette tucked in a crisp flaky paratha.", "Rolls", 139, 169, 0, 1, 1, 1, "spicy", 490, 13, 4.7, ["protein", "snacks", "late-night", "filling"], IMG_ROLL),
                ("item_veg_momos", "rest_roll_theory", "Crispy Tandoori Veg Momos (6 pcs)", "Steamed momos tossed in smoky tandoori marinade with fiery red chutney.", "Momos", 99, 125, 1, 1, 1, 1, "spicy", 340, 12, 4.5, ["snacks", "budget", "late-night", "spicy"], IMG_MOMOS),
                ("item_chicken_momos", "rest_roll_theory", "Juicy Steamed Chicken Momos (8 pcs)", "Thin-skinned chicken dumplings served piping hot with sesame garlic dip.", "Momos", 129, 149, 0, 0, 1, 0, "medium", 390, 12, 4.6, ["snacks", "protein", "late-night"], IMG_MOMOS),

                # Wok & Noodle Bar
                ("item_veg_hakka", "rest_wok_n_noodle", "Street-Style Veg Hakka Noodles", "Wok-tossed smoky noodles with crisp cabbage, bell peppers & soy chilli.", "Chinese", 119, 149, 1, 1, 1, 1, "medium", 480, 14, 4.4, ["budget", "dinner", "late-night", "snacks"], IMG_NOODLES),
                ("item_schezwan_rice_chk", "rest_wok_n_noodle", "Chicken Schezwan Fried Rice", "High-flame garlic rice tossed with roasted chicken and house schezwan sauce.", "Chinese", 159, 189, 0, 1, 1, 0, "spicy", 570, 16, 4.5, ["spicy", "protein", "dinner", "late-night", "filling"], IMG_NOODLES),
                ("item_chilli_paneer", "rest_wok_n_noodle", "Crispy Chilli Paneer Dry", "Golden-fried cottage cheese tossed with green chillies, garlic & spring onion.", "Chinese", 165, 195, 1, 0, 1, 0, "spicy", 450, 15, 4.6, ["spicy", "snacks", "group"], IMG_PANEER),

                # Crust Lab Pizzeria
                ("item_margherita_personal", "rest_crust_lab", "Personal Classic Margherita (7\")", "San Marzano tomato sauce, bubbling mozzarella & fresh basil on thin crust.", "Pizza", 139, 179, 1, 1, 1, 1, "mild", 520, 18, 4.5, ["budget", "late-night", "comfort", "dinner"], IMG_PIZZA),
                ("item_farmhouse_medium", "rest_crust_lab", "Dorm Share Farmhouse Pizza (10\")", "Loaded with peppers, olives, sweet corn, mushrooms & extra cheese pull.", "Pizza", 279, 329, 1, 1, 1, 0, "mild", 980, 22, 4.6, ["group", "late-night", "dinner"], IMG_PIZZA),
                ("item_alfredo_pasta", "rest_crust_lab", "Creamy Alfredo Penne Pasta", "Garlic butter cream sauce with herbs, sweet corn & toasted garlic bread.", "Pasta", 169, 209, 1, 0, 1, 1, "mild", 590, 17, 4.4, ["comfort", "dinner", "late-night", "creamy"], IMG_PASTA),

                # Burger Yard (currently closed for demo of Hostel Hours alert notifications!)
                ("item_crispy_veg_burger", "rest_burger_yard", "Crispy Aloo Crunch Burger", "Spiced potato patty, shredded lettuce, tangy mayo & toasted sesame bun.", "Burgers", 89, 115, 1, 1, 0, 1, "mild", 410, 12, 4.3, ["budget", "snacks", "lunch"], IMG_BURGER),
                ("item_chicken_smash", "rest_burger_yard", "Peri-Peri Chicken Smash Burger", "Juicy grilled smash patty, melted cheddar & house peri-peri sauce.", "Burgers", 149, 185, 0, 1, 0, 0, "spicy", 550, 14, 4.5, ["protein", "lunch", "dinner"], IMG_BURGER),

                # Hostel Waffle & Brew
                ("item_belgian_waffle", "rest_sweet_crave", "Dark Chocolate Belgian Waffle", "Warm crisp waffle drenched in melted dark ganache & roasted hazelnut crunch.", "Desserts", 119, 149, 1, 1, 1, 1, "mild", 460, 11, 4.8, ["dessert", "late-night", "sweet", "budget"], IMG_WAFFLE),
                ("item_iced_coffee", "rest_sweet_crave", "Hazelnut Cold Brew (350ml)", "Smooth slow-steeped cold brew over ice with a hint of roasted hazelnut.", "Beverages", 99, 125, 1, 1, 1, 1, "mild", 180, 5, 4.6, ["beverage", "late-night", "caffeine", "budget"], IMG_COFFEE),
            ]
            conn.executemany(
                """
                INSERT INTO menu_items
                (id, restaurant_id, name, description, category, price, original_price,
                 is_veg, is_bestseller, is_late_night, is_student_deal, spice_level,
                 calories, prep_mins, rating, tags, image_url)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                [(*item[:-2], json.dumps(item[-2]), item[-1]) for item in items],
            )

        # 5. Seed one active GroupFeast demo room so the tab feels alive immediately
        if conn.execute("SELECT COUNT(*) AS c FROM groups").fetchone()["c"] == 0:
            group_id = "grp_demo_squad"
            conn.execute(
                """
                INSERT INTO groups
                (id, code, share_link, title, host_user_id, restaurant_id, hostel_block_id,
                 status, split_mode, delivery_fee, discount_amount, coupon_code, notes, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    group_id,
                    "DORM42",
                    "campusbite://group/DORM42",
                    "Block A Midnight Study Feast",
                    "student_1",
                    "rest_biryani_adda",
                    "blk_a",
                    "open",
                    "itemized",
                    25,
                    40,
                    "CAMPUS40",
                    "Drop at Gate 1 security desk — calling Aarav on arrival.",
                    now,
                ),
            )
            members = [
                ("mem_aarav", group_id, "Aarav", "#FC8019", 1, "pending", now),
                ("mem_riya", group_id, "Riya", "#0F8A65", 0, "pending", now),
                ("mem_kabir", group_id, "Kabir", "#2563EB", 0, "pending", now),
            ]
            conn.executemany(
                """
                INSERT INTO group_members
                (id, group_id, name, avatar_color, is_host, payment_status, joined_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                members,
            )
            cart_items = [
                ("gci_1", group_id, "mem_aarav", "item_chk_biryani_solo", "rest_biryani_adda", "Biryani Adda 24", "Hyderabadi Chicken Dum Biryani", 179, 1, 0, "Extra salan please", now),
                ("gci_2", group_id, "mem_riya", "item_veg_biryani_solo", "rest_biryani_adda", "Biryani Adda 24", "Subz Dum Biryani (Student Box)", 139, 1, 1, "Less spicy", now),
                ("gci_3", group_id, "mem_kabir", "item_egg_biryani", "rest_biryani_adda", "Biryani Adda 24", "Double Egg Dum Biryani", 135, 1, 0, "", now),
            ]
            conn.executemany(
                """
                INSERT INTO group_cart_items
                (id, group_id, member_id, menu_item_id, restaurant_id, restaurant_name,
                 item_name, unit_price, quantity, is_veg, note, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                cart_items,
            )

        # 6. Seed one sample order history item
        if conn.execute("SELECT COUNT(*) AS c FROM orders").fetchone()["c"] == 0:
            conn.execute(
                """
                INSERT INTO orders
                (id, user_id, order_type, group_id, restaurant_name, items_json,
                 subtotal, discount, delivery_fee, total, hostel_block, status, is_simulated, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    "ord_demo_1",
                    "student_1",
                    "solo",
                    None,
                    "Anna Dosa Express",
                    json.dumps([
                        {"item_name": "Crispy Ghee Masala Dosa", "quantity": 1, "unit_price": 79, "is_veg": True},
                        {"item_name": "Degree Filter Coffee (Tall)", "quantity": 1, "unit_price": 49, "is_veg": True},
                    ]),
                    128,
                    25,
                    15,
                    118,
                    "Block A (Men)",
                    "simulated_delivered",
                    1,
                    now,
                ),
            )

        # 7. Seed one default availability alert on currently closed Burger Yard
        if conn.execute("SELECT COUNT(*) AS c FROM availability_alerts").fetchone()["c"] == 0:
            conn.execute(
                """
                INSERT INTO availability_alerts
                (id, user_id, restaurant_id, hostel_block_id, notify_type, is_active, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                ("alert_demo_1", "student_1", "rest_burger_yard", "blk_a", "back_open", 1, now),
            )
