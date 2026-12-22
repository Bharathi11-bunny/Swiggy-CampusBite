"""Deterministic recommendation scoring engine shared across all 4 modules."""

from __future__ import annotations

from typing import Any

from ..adapters.swiggy_mcp import get_swiggy_adapter
from ..database import db_session, parse_json_list


def get_user_profile_dict(user_id: str = "student_1") -> dict[str, Any]:
    with db_session() as conn:
        row = conn.execute(
            "SELECT * FROM user_profiles WHERE id = ?", (user_id,)
        ).fetchone()
    if not row:
        return {
            "id": user_id,
            "name": "Student",
            "hostel_block": "Block A (Men)",
            "default_budget": 180,
            "dietary_pref": "all",
            "spice_level": "medium",
            "favorite_cuisines": [],
            "favorite_tags": ["budget"],
        }
    return {
        "id": row["id"],
        "name": row["name"],
        "email": row["email"],
        "campus_name": row["campus_name"],
        "hostel_block": row["hostel_block"],
        "default_budget": int(row["default_budget"]),
        "dietary_pref": row["dietary_pref"],
        "spice_level": row["spice_level"],
        "favorite_cuisines": parse_json_list(row["favorite_cuisines"]),
        "favorite_tags": parse_json_list(row["favorite_tags"]),
        "updated_at": row["updated_at"],
    }


def score_recommendations(
    *,
    user_id: str = "student_1",
    budget: int | None = None,
    dietary_pref: str | None = None,
    meal_type: str = "any",
    group_size: int = 1,
    craving: str = "",
    is_late_night: bool | None = None,
    limit: int = 6,
) -> list[dict[str, Any]]:
    """Score real SQLite menu items using budget, diet, spice, meal, group & craving signals."""
    profile = get_user_profile_dict(user_id)
    effective_budget = budget if budget is not None else profile["default_budget"]
    effective_diet = dietary_pref if dietary_pref is not None else profile["dietary_pref"]
    favorite_tags = {t.lower() for t in profile.get("favorite_tags", [])}
    preferred_spice = (profile.get("spice_level") or "medium").lower()
    craving_tokens = [tok.strip().lower() for tok in craving.split() if len(tok.strip()) >= 2]

    adapter = get_swiggy_adapter()
    # Allow slightly higher item prices when ordering for a group (shareable combos!)
    price_cap = effective_budget * max(1, min(group_size, 4)) if group_size > 1 else effective_budget
    candidates = adapter.search_menu(
        dietary_pref=effective_diet,
        late_night_only=bool(is_late_night),
    )

    scored: list[dict[str, Any]] = []
    for item in candidates:
        price = item["price"]
        tags = {t.lower() for t in item.get("tags", [])}
        haystack = " ".join([
            item["name"], item["description"], item["category"],
            item["restaurant_name"], " ".join(tags)
        ]).lower()

        score = item["rating"] * 12.0
        reasons: list[str] = []

        # Availability boost
        if item["restaurant_is_open"]:
            score += 18
        else:
            score -= 22

        # Budget fit (strong signal)
        if group_size > 1 and ("group" in tags or price >= 250):
            if price <= price_cap:
                score += 24
                reasons.append(f"Great to split for {group_size}")
        elif price <= effective_budget:
            headroom = effective_budget - price
            score += 22 + min(headroom / 12.0, 6.0)
            reasons.append(f"Fits ₹{effective_budget} budget")
        elif price <= effective_budget + 25:
            score += 4
            reasons.append("Slightly over budget")
        else:
            score -= 28

        # Deals & bestsellers
        if item["is_student_deal"]:
            score += 9
            reasons.append("Student deal")
        if item["is_bestseller"]:
            score += 7

        # Meal type fit
        if meal_type and meal_type != "any":
            meal_key = meal_type.replace("_", "-").lower()
            if meal_key in tags or (meal_key == "late-night" and item["is_late_night"]):
                score += 18
                reasons.append(f"Ideal for {meal_key.replace('-', ' ')}")

        # Late night mode
        if is_late_night and item["is_late_night"]:
            score += 12

        # Taste / spice preference
        if item["spice_level"].lower() == preferred_spice:
            score += 6
        if favorite_tags & tags:
            score += 8

        # Craving keyword match
        matched_tokens = [tok for tok in craving_tokens if tok in haystack]
        if matched_tokens:
            score += 16 * len(matched_tokens)
            reasons.append(f"Matches '{matched_tokens[0]}'")

        enriched = dict(item)
        enriched["score"] = round(score, 1)
        enriched["match_reason"] = reasons[0] if reasons else "Campus favourite"
        scored.append(enriched)

    scored.sort(key=lambda x: (x["score"], x["rating"]), reverse=True)
    return scored[:limit]
