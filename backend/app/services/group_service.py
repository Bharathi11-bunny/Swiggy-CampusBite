"""GroupFeast shared cart & payment split calculations."""

from __future__ import annotations

import math
from typing import Any

from ..database import db_session

AVATAR_PALETTE = ["#FC8019", "#0F8A65", "#2563EB", "#7C3AED", "#DB2777", "#D97706", "#0891B2"]

COUPON_RULES: dict[str, tuple[int, int, str]] = {
    # CODE: (min_subtotal, flat_discount, label)
    "CAMPUS40": (250, 40, "₹40 off on orders above ₹250"),
    "SQUAD60": (450, 60, "₹60 off on group feasts above ₹450"),
    "HOSTEL25": (150, 25, "₹25 off late-night hostel orders"),
    "FIRST50": (149, 50, "₹50 student welcome discount"),
}


def compute_discount(subtotal: int, coupon_code: str) -> tuple[int, str]:
    code = (coupon_code or "").strip().upper()
    if not code or code not in COUPON_RULES:
        return 0, ""
    min_subtotal, flat_off, _ = COUPON_RULES[code]
    if subtotal >= min_subtotal:
        return flat_off, code
    return 0, ""


def build_group_detail(group_id: str) -> dict[str, Any] | None:
    """Return full GroupFeast state including itemized & equal contribution breakdown."""
    with db_session() as conn:
        group = conn.execute(
            """
            SELECT g.*, r.name AS restaurant_name, r.delivery_mins AS restaurant_eta,
                   r.image_url AS restaurant_image, h.name AS hostel_block_name,
                   h.gate_name AS hostel_gate_name
            FROM groups g
            LEFT JOIN restaurants r ON r.id = g.restaurant_id
            LEFT JOIN hostel_blocks h ON h.id = g.hostel_block_id
            WHERE g.id = ?
            """,
            (group_id,),
        ).fetchone()
        if not group:
            return None

        members = conn.execute(
            "SELECT * FROM group_members WHERE group_id = ? ORDER BY is_host DESC, joined_at ASC",
            (group_id,),
        ).fetchall()

        cart_rows = conn.execute(
            "SELECT * FROM group_cart_items WHERE group_id = ? ORDER BY created_at ASC",
            (group_id,),
        ).fetchall()

    member_map: dict[str, dict[str, Any]] = {}
    for m in members:
        member_map[m["id"]] = {
            "id": m["id"],
            "name": m["name"],
            "avatar_color": m["avatar_color"],
            "is_host": bool(m["is_host"]),
            "payment_status": m["payment_status"],
            "joined_at": m["joined_at"],
            "items": [],
            "item_subtotal": 0,
            "fee_share": 0,
            "discount_share": 0,
            "amount_due": 0,
        }

    cart_items: list[dict[str, Any]] = []
    subtotal = 0
    for row in cart_rows:
        line_total = int(row["unit_price"]) * int(row["quantity"])
        subtotal += line_total
        item = {
            "id": row["id"],
            "group_id": row["group_id"],
            "member_id": row["member_id"],
            "member_name": member_map.get(row["member_id"], {}).get("name", "Member"),
            "menu_item_id": row["menu_item_id"],
            "restaurant_id": row["restaurant_id"],
            "restaurant_name": row["restaurant_name"],
            "item_name": row["item_name"],
            "unit_price": int(row["unit_price"]),
            "quantity": int(row["quantity"]),
            "line_total": line_total,
            "is_veg": bool(row["is_veg"]),
            "note": row["note"] or "",
            "created_at": row["created_at"],
        }
        cart_items.append(item)
        if row["member_id"] in member_map:
            member_map[row["member_id"]]["items"].append(item)
            member_map[row["member_id"]]["item_subtotal"] += line_total

    delivery_fee = int(group["delivery_fee"]) if subtotal > 0 else 0
    coupon_code = group["coupon_code"] or ""
    discount, valid_coupon = compute_discount(subtotal, coupon_code)
    if not valid_coupon and group["discount_amount"] and subtotal > 0:
        # Preserve stored demo discount if applicable
        discount = min(int(group["discount_amount"]), subtotal)

    grand_total = max(0, subtotal + delivery_fee - discount)
    member_list = list(member_map.values())
    count = len(member_list)

    if count > 0 and grand_total > 0:
        if group["split_mode"] == "equal":
            base = grand_total // count
            remainder = grand_total - (base * count)
            for idx, m in enumerate(member_list):
                m["fee_share"] = round(delivery_fee / count)
                m["discount_share"] = round(discount / count)
                m["amount_due"] = base + (1 if idx < remainder else 0)
        else:
            # Itemized: each member pays their own items + proportional/equal fee minus discount
            active_members = [m for m in member_list if m["item_subtotal"] > 0]
            if active_members:
                fee_each = delivery_fee / len(active_members)
                running_total = 0
                for idx, m in enumerate(active_members):
                    share_ratio = m["item_subtotal"] / subtotal if subtotal > 0 else 0
                    disc_share = round(discount * share_ratio)
                    fee_share = math.floor(fee_each) if idx < len(active_members) - 1 else (
                        delivery_fee - math.floor(fee_each) * (len(active_members) - 1)
                    )
                    m["fee_share"] = int(fee_share)
                    m["discount_share"] = int(disc_share)
                    due = max(0, m["item_subtotal"] + int(fee_share) - int(disc_share))
                    m["amount_due"] = due
                    running_total += due
                # Absorb 1-2 rupee rounding delta into host/first active member
                delta = grand_total - running_total
                if delta != 0:
                    active_members[0]["amount_due"] = max(0, active_members[0]["amount_due"] + delta)

    all_paid = count > 0 and all(m["payment_status"] == "paid_simulated" for m in member_list)

    return {
        "id": group["id"],
        "code": group["code"],
        "share_link": group["share_link"],
        "title": group["title"],
        "host_user_id": group["host_user_id"],
        "restaurant_id": group["restaurant_id"],
        "restaurant_name": group["restaurant_name"] or "Any Campus Restaurant",
        "restaurant_eta": group["restaurant_eta"] or 22,
        "restaurant_image": group["restaurant_image"] or "",
        "hostel_block_id": group["hostel_block_id"],
        "hostel_block_name": group["hostel_block_name"] or "Campus Gate",
        "hostel_gate_name": group["hostel_gate_name"] or "Main Gate",
        "status": "simulated_paid" if all_paid and subtotal > 0 else group["status"],
        "split_mode": group["split_mode"],
        "coupon_code": valid_coupon or coupon_code,
        "notes": group["notes"] or "",
        "members": member_list,
        "member_count": count,
        "cart_items": cart_items,
        "item_count": sum(i["quantity"] for i in cart_items),
        "subtotal": subtotal,
        "delivery_fee": delivery_fee,
        "discount": discount,
        "grand_total": grand_total,
        "available_coupons": [
            {"code": k, "min_order": v[0], "discount": v[1], "label": v[2]}
            for k, v in COUPON_RULES.items()
        ],
        "is_simulated": True,
        "created_at": group["created_at"],
    }
