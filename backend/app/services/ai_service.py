"""Backend-only Gemini AI Food Intelligence service with grounded catalog prompts."""

from __future__ import annotations

import json
import uuid
from datetime import datetime, timezone
from typing import Any

from ..config import settings
from ..database import db_session, parse_json_dict, parse_json_list
from ..schemas import AIContextInput
from .group_service import build_group_detail
from .recommendation import get_user_profile_dict, score_recommendations

try:
    from google import genai
    from google.genai import types as genai_types
except Exception:  # pragma: no cover - optional runtime dependency fallback
    genai = None
    genai_types = None


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _extract_craving_keywords(message: str) -> str:
    stopwords = {
        "i", "me", "my", "want", "need", "suggest", "recommend", "something", "food",
        "for", "under", "below", "with", "and", "the", "a", "an", "to", "in", "of",
        "is", "are", "can", "you", "give", "what", "should", "eat", "order", "best",
    }
    cleaned = []
    for raw in message.lower().replace(",", " ").replace("?", " ").replace("!", " ").split():
        word = "".join(ch for ch in raw if ch.isalnum() or ch == "-")
        if len(word) >= 3 and word not in stopwords:
            cleaned.append(word)
    return " ".join(cleaned[:6])


def _infer_filters_from_message(message: str, ctx: AIContextInput, profile: dict[str, Any]) -> dict[str, Any]:
    low = message.lower()

    # Budget extraction (e.g., "under 150", "₹120", "budget 200")
    budget = ctx.budget if ctx.budget is not None else profile["default_budget"]
    import re
    budget_match = re.search(r"(?:under|below|within|budget|₹|rs\.?)\s*(\d{2,4})", low)
    if budget_match:
        parsed_budget = int(budget_match.group(1))
        if 40 <= parsed_budget <= 5000:
            budget = parsed_budget

    # Dietary preference override when explicitly mentioned
    diet = ctx.dietary_pref if ctx.dietary_pref is not None else profile["dietary_pref"]
    if "non-veg" in low or "non veg" in low or "chicken" in low or "egg" in low:
        diet = "non-veg"
    elif "pure veg" in low or "vegetarian" in low or ("veg" in low and "non" not in low):
        diet = "veg"

    # Late night detection
    late_night = ctx.is_late_night
    if late_night is None and any(k in low for k in ("late night", "midnight", "2am", "3am", "hostel", "night")):
        late_night = True

    # Group size extraction
    group_size = ctx.group_size
    grp_match = re.search(r"(\d+)\s*(?:friends|people|members|students|of us)", low)
    if grp_match:
        group_size = max(1, min(20, int(grp_match.group(1))))

    # Meal type detection
    meal_type = ctx.meal_type
    if meal_type == "any":
        if any(k in low for k in ("breakfast", "morning", "tiffin")):
            meal_type = "breakfast"
        elif any(k in low for k in ("lunch", "afternoon")):
            meal_type = "lunch"
        elif any(k in low for k in ("snack", "evening", "chai")):
            meal_type = "snacks"
        elif any(k in low for k in ("dinner", "tonight")):
            meal_type = "dinner"
        elif late_night:
            meal_type = "late_night"

    return {
        "budget": budget,
        "dietary_pref": diet,
        "meal_type": meal_type,
        "group_size": group_size,
        "is_late_night": late_night,
    }


def _build_system_prompt(
    profile: dict[str, Any],
    inferred: dict[str, Any],
    group_summary: dict[str, Any] | None,
    candidates: list[dict[str, Any]],
) -> str:
    compact_catalog = [
        {
            "id": item["id"],
            "name": item["name"],
            "restaurant": item["restaurant_name"],
            "price_inr": item["price"],
            "is_veg": item["is_veg"],
            "category": item["category"],
            "rating": item["rating"],
            "is_late_night": item["is_late_night"],
            "is_open_simulated": item["restaurant_is_open"],
            "student_deal": item["is_student_deal"],
        }
        for item in candidates
    ]

    group_info = (
        f"Active GroupFeast Order: '{group_summary['title']}' ({group_summary['member_count']} members, "
        f"code {group_summary['code']}, subtotal ₹{group_summary['subtotal']})."
        if group_summary
        else "No active GroupFeast cart linked."
    )

    return f"""You are **Campus Chef AI**, the intelligent food assistant inside **Swiggy CampusBite**.

USER CONTEXT:
- Name: {profile['name']}
- Hostel Block: {profile['hostel_block']}
- Budget Target: ₹{inferred['budget']}
- Dietary Preference: {inferred['dietary_pref']}
- Spice Preference: {profile['spice_level']}
- Meal Type: {inferred['meal_type']}
- Group Size: {inferred['group_size']}
- Late Night Mode: {bool(inferred['is_late_night'])}
- Favourite Cuisines: {', '.join(profile.get('favorite_cuisines', [])) or 'Open to all'}
- {group_info}

VERIFIED SIMULATED PROTOTYPE MENU (ONLY recommend items from this exact list):
{json.dumps(compact_catalog, ensure_ascii=False)}

STRICT RULES:
1. Be friendly, concise, crisp, and student-smart (3–6 short lines max, bullet points encouraged).
2. NEVER invent restaurants, dishes, prices, discounts, or real-time restaurant availability outside the list above.
3. Always state clearly that restaurant availability and orders are **simulated prototype data** if the user asks about live availability or ordering.
4. Respect budget (₹{inferred['budget']}) and dietary preference ({inferred['dietary_pref']}).
5. Highlight prices in ₹ and mention why each pick fits their mood/budget/group size."""


def _local_fallback_reply(
    user_message: str,
    profile: dict[str, Any],
    inferred: dict[str, Any],
    picks: list[dict[str, Any]],
    group_summary: dict[str, Any] | None,
) -> str:
    if not picks:
        return (
            f"I couldn't find a simulated menu item matching ₹{inferred['budget']} "
            f"with **{inferred['dietary_pref']}** preference right now. Try increasing your budget slightly "
            "or switching filters to **All**! *(Simulated prototype data)*"
        )

    header_parts = [f"budget ₹{inferred['budget']}"]
    if inferred["dietary_pref"] != "all":
        header_parts.append(inferred["dietary_pref"])
    if inferred["is_late_night"]:
        header_parts.append("late-night hostel delivery")
    if inferred["group_size"] > 1:
        header_parts.append(f"group of {inferred['group_size']}")

    lines = [
        f"Here are my top picks for **{', '.join(header_parts)}** *(Demo Chef mode — simulated campus catalog)*:"
    ]
    for item in picks[:3]:
        diet_tag = "Veg" if item["is_veg"] else "Non-Veg"
        status_tag = "Open (Sim)" if item["restaurant_is_open"] else "Closed now (Sim)"
        lines.append(
            f"• **{item['name']}** — ₹{item['price']} at *{item['restaurant_name']}* "
            f"({diet_tag} • ★{item['rating']} • {status_tag})"
        )

    if group_summary:
        lines.append(
            f"\nTip: Tap **+ Add** on any card below to drop it straight into **{group_summary['title']}** "
            f"(code `{group_summary['code']}`)."
        )
    else:
        lines.append("\nTap any suggested dish below to explore its restaurant or start a split order.")

    return "\n".join(lines)


def generate_chat_response(
    *,
    user_id: str,
    session_id: str,
    message: str,
    context: AIContextInput,
) -> dict[str, Any]:
    """Generate a context-aware Food Intelligence reply using Gemini (or transparent fallback)."""
    profile = get_user_profile_dict(user_id)
    inferred = _infer_filters_from_message(message, context, profile)
    craving = _extract_craving_keywords(message)

    group_summary = None
    if context.active_group_id:
        group_summary = build_group_detail(context.active_group_id)

    picks = score_recommendations(
        user_id=user_id,
        budget=inferred["budget"],
        dietary_pref=inferred["dietary_pref"],
        meal_type=inferred["meal_type"],
        group_size=inferred["group_size"],
        craving=craving,
        is_late_night=inferred["is_late_night"],
        limit=6,
    )

    provider = "local_fallback"
    reply_text = ""

    if settings.gemini_configured and genai is not None:
        try:
            system_prompt = _build_system_prompt(profile, inferred, group_summary, picks)
            client = genai.Client(api_key=settings.gemini_api_key)
            config = None
            if genai_types is not None:
                config = genai_types.GenerateContentConfig(
                    system_instruction=system_prompt,
                    temperature=0.5,
                    max_output_tokens=450,
                )
            response = client.models.generate_content(
                model=settings.gemini_model,
                contents=message,
                config=config,
            )
            candidate_text = (getattr(response, "text", None) or "").strip()
            if candidate_text:
                reply_text = candidate_text
                provider = f"gemini:{settings.gemini_model}"
        except Exception:
            # Never leak backend API keys or tracebacks to mobile client
            provider = "local_fallback"

    if not reply_text:
        reply_text = _local_fallback_reply(message, profile, inferred, picks, group_summary)

    now = _now_iso()
    user_msg_id = f"msg_{uuid.uuid4().hex[:10]}"
    bot_msg_id = f"msg_{uuid.uuid4().hex[:10]}"
    suggested_cards = picks[:4]

    with db_session() as conn:
        conn.execute(
            """
            INSERT INTO chat_messages
            (id, user_id, session_id, role, content, suggested_items_json, context_json, provider, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (user_msg_id, user_id, session_id, "user", message, "[]", json.dumps(inferred), "user", now),
        )
        conn.execute(
            """
            INSERT INTO chat_messages
            (id, user_id, session_id, role, content, suggested_items_json, context_json, provider, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                bot_msg_id, user_id, session_id, "assistant", reply_text,
                json.dumps(suggested_cards), json.dumps(inferred), provider, now,
            ),
        )

    return {
        "id": bot_msg_id,
        "role": "assistant",
        "content": reply_text,
        "provider": provider,
        "is_gemini_live": provider.startswith("gemini:"),
        "is_simulated_catalog": True,
        "applied_context": inferred,
        "suggested_items": suggested_cards,
        "created_at": now,
    }


def get_chat_history(user_id: str, session_id: str = "default", limit: int = 40) -> list[dict[str, Any]]:
    with db_session() as conn:
        rows = conn.execute(
            """
            SELECT * FROM chat_messages
            WHERE user_id = ? AND session_id = ?
            ORDER BY created_at ASC, rowid ASC
            LIMIT ?
            """,
            (user_id, session_id, limit),
        ).fetchall()
    return [
        {
            "id": r["id"],
            "role": r["role"],
            "content": r["content"],
            "suggested_items": parse_json_list(r["suggested_items_json"]),
            "applied_context": parse_json_dict(r["context_json"]),
            "provider": r["provider"],
            "is_gemini_live": r["provider"].startswith("gemini:"),
            "created_at": r["created_at"],
        }
        for r in rows
    ]


def clear_chat_history(user_id: str, session_id: str = "default") -> int:
    with db_session() as conn:
        cur = conn.execute(
            "DELETE FROM chat_messages WHERE user_id = ? AND session_id = ?",
            (user_id, session_id),
        )
        return cur.rowcount
