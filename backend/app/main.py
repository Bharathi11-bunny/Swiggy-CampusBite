"""FastAPI application for Swiggy CampusBite's four-module prototype."""
from __future__ import annotations

import json
import uuid
import secrets
import re
from datetime import datetime, timezone, timedelta
from typing import Any

from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from .adapters.swiggy_mcp import get_swiggy_adapter
from .config import settings
from .database import db_session, init_db
from .schemas import (
    AIChatRequest, AIRecommendRequest, AlertCreate, GroupCartItemAdd,
    GroupCartItemUpdate, GroupCreate, GroupJoin, GroupPaySimulate,
    GroupSplitModeUpdate, SoloOrderCreate, UserProfileUpdate,
)
from .seed import seed_db
from .services.ai_service import clear_chat_history, generate_chat_response, get_chat_history
from .services.group_service import build_group_detail, compute_discount
from .services.recommendation import get_user_profile_dict, score_recommendations


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def new_id(prefix: str) -> str:
    return f"{prefix}_{uuid.uuid4().hex[:12]}"


def profile_out(user_id: str) -> dict[str, Any]:
    p = get_user_profile_dict(user_id)
    if not p.get("updated_at"):
        p["updated_at"] = now_iso()
    return p


app = FastAPI(
    title="Swiggy CampusBite API",
    version="1.0.0",
    description="Campus food discovery prototype with CampusBite, GroupFeast, Hostel Hours and Food Intelligence.",
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=settings.cors_origin_list != ["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def require_demo_login(request: Request, call_next):
    path = request.url.path
    if path.startswith("/api/") and path not in {"/api/config"} and not path.startswith("/api/auth/") and request.method != "OPTIONS":
        auth = request.headers.get("authorization", "")
        token = auth.removeprefix("Bearer ").strip()
        if not token:
            return JSONResponse(status_code=401, content={"detail": "Please log in to continue."})
        with db_session() as conn:
            session = conn.execute("SELECT user_id FROM auth_tokens WHERE token=?", (token,)).fetchone()
        if not session:
            return JSONResponse(status_code=401, content={"detail": "Your session has expired. Please log in again."})
    return await call_next(request)


@app.post("/api/auth/send-otp")
def send_login_otp(payload: dict[str, Any]) -> dict[str, Any]:
    phone = re.sub(r"\D", "", str(payload.get("phone", "")))[-10:]
    if len(phone) != 10:
        raise HTTPException(422, "Enter a valid 10-digit mobile number.")
    # Local development OTP. Connect an SMS provider (e.g. MSG91/Twilio) before production.
    otp = "123456"
    expires = (datetime.now(timezone.utc) + timedelta(minutes=5)).isoformat()
    with db_session() as conn:
        conn.execute("INSERT OR REPLACE INTO auth_otps(phone, otp, expires_at) VALUES(?,?,?)", (phone, otp, expires))
    return {"message": "Demo OTP generated. SMS delivery is not configured yet.", "demo_otp": otp, "expires_in_seconds": 300}


@app.post("/api/auth/verify-otp")
def verify_login_otp(payload: dict[str, Any]) -> dict[str, Any]:
    phone = re.sub(r"\D", "", str(payload.get("phone", "")))[-10:]
    otp = str(payload.get("otp", "")).strip()
    name = str(payload.get("name", "Campus Student")).strip()[:80] or "Campus Student"
    if len(phone) != 10:
        raise HTTPException(422, "Enter a valid 10-digit mobile number.")
    with db_session() as conn:
        saved = conn.execute("SELECT otp, expires_at FROM auth_otps WHERE phone=?", (phone,)).fetchone()
        if not saved or saved["otp"] != otp or datetime.fromisoformat(saved["expires_at"]) < datetime.now(timezone.utc):
            raise HTTPException(400, "Invalid or expired OTP. Use the demo OTP shown on screen.")
        user = conn.execute("SELECT id, name FROM auth_users WHERE phone=?", (phone,)).fetchone()
        if user:
            user_id = user["id"]
            conn.execute("UPDATE auth_users SET name=? WHERE id=?", (name, user_id))
            conn.execute("UPDATE user_profiles SET name=?, updated_at=? WHERE id=?", (name, now_iso(), user_id))
        else:
            user_id = new_id("student")
            conn.execute("INSERT INTO auth_users(id, phone, name, created_at) VALUES(?,?,?,?)", (user_id, phone, name, now_iso()))
            conn.execute("INSERT INTO user_profiles(id, name, email, campus_name, hostel_block, default_budget, dietary_pref, spice_level, favorite_cuisines, favorite_tags, updated_at) VALUES(?,?,?,?,?,?,?,?,?,?,?)", (user_id, name, "", "Greenfield Tech Campus", "Block A (Men)", 180, "all", "medium", "[]", "[]", now_iso()))
        token = secrets.token_urlsafe(36)
        conn.execute("INSERT INTO auth_tokens(token, user_id, created_at) VALUES(?,?,?)", (token, user_id, now_iso()))
        conn.execute("DELETE FROM auth_otps WHERE phone=?", (phone,))
    return {"access_token": token, "token_type": "bearer", "user": {"id": user_id, "name": name, "phone": phone}}


@app.post("/api/auth/logout")
def logout(request: Request) -> dict[str, str]:
    token = request.headers.get("authorization", "").removeprefix("Bearer ").strip()
    if token:
        with db_session() as conn:
            conn.execute("DELETE FROM auth_tokens WHERE token=?", (token,))
    return {"message": "Logged out successfully."}


@app.on_event("startup")
def startup() -> None:
    settings.database_path.parent.mkdir(parents=True, exist_ok=True)
    init_db()
    seed_db()


@app.get("/")
def root() -> dict[str, str]:
    return {"app": "Swiggy CampusBite", "status": "running", "docs": "/docs", "health": "/health"}


@app.get("/health")
def health() -> dict[str, Any]:
    adapter = get_swiggy_adapter()
    return {"status": "ok", "service": "campusbite-api", "database": "sqlite", "swiggy": adapter.status()}


@app.get("/api/config")
def public_config() -> dict[str, Any]:
    return {"app_name": "Swiggy CampusBite", "modules": ["CampusBite", "GroupFeast", "Hostel Hours", "Food Intelligence"], "ai_available": settings.gemini_configured, "swiggy": get_swiggy_adapter().status(), "orders_and_payments": "simulated_prototype"}


# CampusBite: profile, restaurant/menu discovery and prototype ordering.
@app.get("/api/profile/{user_id}")
def get_profile(user_id: str) -> dict[str, Any]:
    return profile_out(user_id)


@app.patch("/api/profile/{user_id}")
def update_profile(user_id: str, payload: UserProfileUpdate) -> dict[str, Any]:
    updates = payload.model_dump(exclude_unset=True)
    if not updates:
        return profile_out(user_id)
    allowed = {"name", "hostel_block", "default_budget", "dietary_pref", "spice_level", "favorite_cuisines", "favorite_tags"}
    updates = {k: v for k, v in updates.items() if k in allowed}
    with db_session() as conn:
        exists = conn.execute("SELECT id FROM user_profiles WHERE id=?", (user_id,)).fetchone()
        if not exists:
            raise HTTPException(404, "Student profile not found")
        for key in ("favorite_cuisines", "favorite_tags"):
            if key in updates:
                updates[key] = json.dumps(updates[key])
        updates["updated_at"] = now_iso()
        clause = ", ".join(f"{key}=?" for key in updates)
        conn.execute(f"UPDATE user_profiles SET {clause} WHERE id=?", (*updates.values(), user_id))
    return profile_out(user_id)


@app.get("/api/restaurants")
def restaurants(q: str = "", late_night: bool = False) -> list[dict[str, Any]]:
    return get_swiggy_adapter().search_restaurants(query=q, late_night_only=late_night)


@app.get("/api/restaurants/{restaurant_id}")
def restaurant_detail(restaurant_id: str) -> dict[str, Any]:
    result = get_swiggy_adapter().get_restaurant_menu(restaurant_id)
    if not result:
        raise HTTPException(404, "Restaurant not found")
    return result


@app.get("/api/menu")
def menu(q: str = "", max_price: int | None = Query(default=None, ge=1), dietary_pref: str = "all", late_night: bool = False) -> list[dict[str, Any]]:
    if dietary_pref not in {"all", "veg", "non-veg"}:
        raise HTTPException(422, "dietary_pref must be all, veg or non-veg")
    return get_swiggy_adapter().search_menu(query=q, max_price=max_price, dietary_pref=dietary_pref, late_night_only=late_night)


@app.post("/api/orders", status_code=201)
def create_solo_order(payload: SoloOrderCreate) -> dict[str, Any]:
    subtotal = sum(item.unit_price * item.quantity for item in payload.items)
    discount, valid_coupon = compute_discount(subtotal, payload.coupon_code)
    delivery_fee = 25 if subtotal else 0
    order_id = new_id("ord")
    order_items = [item.model_dump() for item in payload.items]
    with db_session() as conn:
        conn.execute(
            "INSERT INTO orders (id,user_id,order_type,restaurant_name,items_json,subtotal,discount,delivery_fee,total,hostel_block,status,is_simulated,created_at) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (order_id, payload.user_id, "solo", payload.restaurant_name, json.dumps(order_items), subtotal, discount, delivery_fee, subtotal + delivery_fee - discount, payload.hostel_block, "simulated_confirmed", 1, now_iso()),
        )
    return {"id": order_id, "restaurant_name": payload.restaurant_name, "items": order_items, "subtotal": subtotal, "discount": discount, "coupon_code": valid_coupon, "delivery_fee": delivery_fee, "total": subtotal + delivery_fee - discount, "status": "simulated_confirmed", "is_simulated": True, "message": "Prototype order recorded locally; no real Swiggy order or payment was placed."}


@app.get("/api/orders")
def order_history(user_id: str = "student_1") -> list[dict[str, Any]]:
    with db_session() as conn:
        rows = conn.execute("SELECT * FROM orders WHERE user_id=? ORDER BY created_at DESC", (user_id,)).fetchall()
    return [{**dict(r), "items": json.loads(r["items_json"]), "is_simulated": bool(r["is_simulated"])} for r in rows]


# GroupFeast: shared group creation, joining, cart and split/payment simulation.
@app.post("/api/groups", status_code=201)
def create_group(payload: GroupCreate) -> dict[str, Any]:
    group_id, code, member_id = new_id("grp"), uuid.uuid4().hex[:7].upper(), new_id("mem")
    share_link = f"campusbite://group/{code}"
    with db_session() as conn:
        if payload.restaurant_id and not conn.execute("SELECT id FROM restaurants WHERE id=?", (payload.restaurant_id,)).fetchone():
            raise HTTPException(404, "Restaurant not found")
        conn.execute("INSERT INTO groups (id,code,share_link,title,host_user_id,restaurant_id,hostel_block_id,status,split_mode,delivery_fee,notes,created_at) VALUES (?,?,?,?,?,?,?,?,?,?,?,?)", (group_id, code, share_link, payload.title, payload.host_user_id, payload.restaurant_id, payload.hostel_block_id, "open", payload.split_mode, 25, payload.notes, now_iso()))
        conn.execute("INSERT INTO group_members (id,group_id,name,avatar_color,is_host,payment_status,joined_at) VALUES (?,?,?,?,?,?,?)", (member_id, group_id, payload.host_name, "#FC8019", 1, "pending", now_iso()))
    return build_group_detail(group_id) or {}


@app.get("/api/groups/{group_id}")
def get_group(group_id: str) -> dict[str, Any]:
    result = build_group_detail(group_id)
    if not result:
        raise HTTPException(404, "Group not found")
    return result


@app.post("/api/groups/{group_id}/join", status_code=201)
def join_group(group_id: str, payload: GroupJoin) -> dict[str, Any]:
    with db_session() as conn:
        group = conn.execute("SELECT id,status FROM groups WHERE id=?", (group_id,)).fetchone()
        if not group:
            raise HTTPException(404, "Group not found")
        if group["status"] != "open":
            raise HTTPException(409, "This group is no longer open")
        member_id = new_id("mem")
        count = conn.execute("SELECT COUNT(*) AS n FROM group_members WHERE group_id=?", (group_id,)).fetchone()["n"]
        colors = ["#0F8A65", "#2563EB", "#7C3AED", "#DB2777", "#D97706"]
        conn.execute("INSERT INTO group_members (id,group_id,name,avatar_color,is_host,payment_status,joined_at) VALUES (?,?,?,?,0,'pending',?)", (member_id, group_id, payload.name, colors[count % len(colors)], now_iso()))
    return build_group_detail(group_id) or {}


@app.post("/api/groups/{group_id}/items", status_code=201)
def add_group_item(group_id: str, payload: GroupCartItemAdd) -> dict[str, Any]:
    with db_session() as conn:
        group = conn.execute("SELECT status,restaurant_id FROM groups WHERE id=?", (group_id,)).fetchone()
        if not group:
            raise HTTPException(404, "Group not found")
        if group["status"] != "open":
            raise HTTPException(409, "Group is not open")
        member = conn.execute("SELECT id FROM group_members WHERE id=? AND group_id=?", (payload.member_id, group_id)).fetchone()
        if not member:
            raise HTTPException(404, "Group member not found")
        restaurant_id = payload.restaurant_id or group["restaurant_id"]
        if group["restaurant_id"] and restaurant_id and group["restaurant_id"] != restaurant_id:
            raise HTTPException(409, "All items in this group must be from the selected restaurant")
        if payload.menu_item_id:
            found = conn.execute("SELECT name,price,is_veg,restaurant_id FROM menu_items WHERE id=?", (payload.menu_item_id,)).fetchone()
            if not found:
                raise HTTPException(404, "Menu item not found")
            if restaurant_id and found["restaurant_id"] != restaurant_id:
                raise HTTPException(409, "Menu item belongs to a different restaurant")
            item_name, unit_price, is_veg, restaurant_id = found["name"], found["price"], found["is_veg"], found["restaurant_id"]
        else:
            item_name, unit_price, is_veg = payload.item_name, payload.unit_price, int(payload.is_veg)
        if not group["restaurant_id"] and restaurant_id:
            conn.execute("UPDATE groups SET restaurant_id=? WHERE id=?", (restaurant_id, group_id))
        conn.execute("INSERT INTO group_cart_items (id,group_id,member_id,menu_item_id,restaurant_id,restaurant_name,item_name,unit_price,quantity,is_veg,note,created_at) VALUES (?,?,?,?,?,?,?,?,?,?,?,?)", (new_id("ci"), group_id, payload.member_id, payload.menu_item_id, restaurant_id, payload.restaurant_name, item_name, unit_price, payload.quantity, is_veg, payload.note, now_iso()))
    return build_group_detail(group_id) or {}


@app.patch("/api/groups/{group_id}/items/{item_id}")
def update_group_item(group_id: str, item_id: str, payload: GroupCartItemUpdate) -> dict[str, Any]:
    with db_session() as conn:
        row = conn.execute("SELECT id FROM group_cart_items WHERE id=? AND group_id=?", (item_id, group_id)).fetchone()
        if not row:
            raise HTTPException(404, "Cart item not found")
        if payload.quantity == 0:
            conn.execute("DELETE FROM group_cart_items WHERE id=?", (item_id,))
        else:
            conn.execute("UPDATE group_cart_items SET quantity=?, note=COALESCE(?,note) WHERE id=?", (payload.quantity, payload.note, item_id))
    return build_group_detail(group_id) or {}


@app.patch("/api/groups/{group_id}/split")
def update_group_split(group_id: str, payload: GroupSplitModeUpdate) -> dict[str, Any]:
    with db_session() as conn:
        cur = conn.execute("UPDATE groups SET split_mode=? WHERE id=?", (payload.split_mode, group_id))
        if cur.rowcount == 0:
            raise HTTPException(404, "Group not found")
    return build_group_detail(group_id) or {}


@app.post("/api/groups/{group_id}/coupon")
def apply_group_coupon(group_id: str, coupon_code: str = Query(min_length=1, max_length=30)) -> dict[str, Any]:
    detail = build_group_detail(group_id)
    if not detail:
        raise HTTPException(404, "Group not found")
    discount, valid = compute_discount(detail["subtotal"], coupon_code)
    if not valid:
        raise HTTPException(400, "Coupon is invalid or the minimum order value is not met")
    with db_session() as conn:
        conn.execute("UPDATE groups SET coupon_code=? WHERE id=?", (valid, group_id))
    return build_group_detail(group_id) or {}


@app.post("/api/groups/{group_id}/pay")
def simulate_group_payment(group_id: str, payload: GroupPaySimulate) -> dict[str, Any]:
    detail = build_group_detail(group_id)
    if not detail:
        raise HTTPException(404, "Group not found")
    if detail["subtotal"] <= 0:
        raise HTTPException(400, "Add items before simulating payment")
    with db_session() as conn:
        if payload.pay_all:
            conn.execute("UPDATE group_members SET payment_status='paid_simulated' WHERE group_id=?", (group_id,))
        elif payload.member_id:
            cur = conn.execute("UPDATE group_members SET payment_status='paid_simulated' WHERE id=? AND group_id=?", (payload.member_id, group_id))
            if cur.rowcount == 0:
                raise HTTPException(404, "Group member not found")
        else:
            raise HTTPException(422, "Provide member_id or set pay_all=true")
    result = build_group_detail(group_id) or {}
    result["payment_notice"] = "Payment status is simulated for the prototype. No money was collected."
    return result


# Hostel Hours: availability alerts (prototype records alerts; no push/SMS is sent yet).
@app.get("/api/hostel-blocks")
def hostel_blocks() -> list[dict[str, Any]]:
    with db_session() as conn:
        rows = conn.execute("SELECT * FROM hostel_blocks ORDER BY name").fetchall()
    return [{**dict(r), "is_active_now": bool(r["is_active_now"])} for r in rows]


@app.get("/api/alerts")
def list_alerts(user_id: str = "student_1") -> list[dict[str, Any]]:
    with db_session() as conn:
        rows = conn.execute("SELECT a.*,r.name AS restaurant_name,h.name AS hostel_block_name FROM availability_alerts a JOIN restaurants r ON r.id=a.restaurant_id LEFT JOIN hostel_blocks h ON h.id=a.hostel_block_id WHERE a.user_id=? ORDER BY a.created_at DESC", (user_id,)).fetchall()
    return [{**dict(r), "is_active": bool(r["is_active"])} for r in rows]


@app.post("/api/alerts", status_code=201)
def create_alert(payload: AlertCreate) -> dict[str, Any]:
    alert_id = new_id("alt")
    with db_session() as conn:
        if not conn.execute("SELECT id FROM restaurants WHERE id=?", (payload.restaurant_id,)).fetchone():
            raise HTTPException(404, "Restaurant not found")
        if payload.hostel_block_id and not conn.execute("SELECT id FROM hostel_blocks WHERE id=?", (payload.hostel_block_id,)).fetchone():
            raise HTTPException(404, "Hostel block not found")
        conn.execute("INSERT INTO availability_alerts (id,user_id,restaurant_id,hostel_block_id,notify_type,is_active,created_at) VALUES (?,?,?,?,?,1,?)", (alert_id, payload.user_id, payload.restaurant_id, payload.hostel_block_id, payload.notify_type, now_iso()))
        row = conn.execute("SELECT a.*,r.name AS restaurant_name FROM availability_alerts a JOIN restaurants r ON r.id=a.restaurant_id WHERE a.id=?", (alert_id,)).fetchone()
    return {**dict(row), "is_active": True, "delivery": "in_app_prototype_only", "message": "Alert saved. Push/SMS delivery is not configured in this prototype."}


@app.delete("/api/alerts/{alert_id}")
def deactivate_alert(alert_id: str, user_id: str = "student_1") -> dict[str, Any]:
    with db_session() as conn:
        cur = conn.execute("UPDATE availability_alerts SET is_active=0 WHERE id=? AND user_id=?", (alert_id, user_id))
        if cur.rowcount == 0:
            raise HTTPException(404, "Alert not found")
    return {"id": alert_id, "is_active": False}


# Food Intelligence: AI chat and recommendation endpoints.
@app.post("/api/ai/chat")
def ai_chat(payload: AIChatRequest) -> dict[str, Any]:
    return generate_chat_response(user_id=payload.user_id, session_id=payload.session_id, message=payload.message, context=payload.context)


@app.get("/api/ai/history")
def ai_history(user_id: str = "student_1", session_id: str = "default", limit: int = Query(default=40, ge=1, le=100)) -> list[dict[str, Any]]:
    return get_chat_history(user_id, session_id, limit)


@app.delete("/api/ai/history")
def delete_ai_history(user_id: str = "student_1", session_id: str = "default") -> dict[str, int]:
    return {"deleted": clear_chat_history(user_id, session_id)}


@app.post("/api/ai/recommendations")
def ai_recommendations(payload: AIRecommendRequest) -> dict[str, Any]:
    results = score_recommendations(user_id=payload.user_id, budget=payload.budget, dietary_pref=payload.dietary_pref, meal_type=payload.meal_type, group_size=payload.group_size, craving=payload.craving, is_late_night=payload.is_late_night, limit=payload.limit)
    return {"recommendations": results, "count": len(results), "data_source": "simulated" if any(x.get("data_source") == "simulated" for x in results) else "swiggy_mcp"}
