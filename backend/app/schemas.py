"""Pydantic v2 request and response schemas for Swiggy CampusBite."""

from __future__ import annotations

from typing import Literal, Optional

from pydantic import BaseModel, Field


DietaryPref = Literal["all", "veg", "non-veg"]
SpiceLevel = Literal["mild", "medium", "spicy"]
SplitMode = Literal["itemized", "equal"]
MealType = Literal["breakfast", "lunch", "snacks", "dinner", "late_night", "any"]


# ---------- Profile & Orders ----------


class UserProfileOut(BaseModel):
    id: str
    name: str
    email: str = ""
    campus_name: str
    hostel_block: str
    default_budget: int
    dietary_pref: DietaryPref
    spice_level: SpiceLevel
    favorite_cuisines: list[str] = []
    favorite_tags: list[str] = []
    updated_at: str


class UserProfileUpdate(BaseModel):
    name: Optional[str] = Field(default=None, min_length=1, max_length=60)
    hostel_block: Optional[str] = None
    default_budget: Optional[int] = Field(default=None, ge=50, le=2000)
    dietary_pref: Optional[DietaryPref] = None
    spice_level: Optional[SpiceLevel] = None
    favorite_cuisines: Optional[list[str]] = None
    favorite_tags: Optional[list[str]] = None


class SoloOrderItem(BaseModel):
    menu_item_id: str
    item_name: str
    unit_price: int = Field(ge=1)
    quantity: int = Field(ge=1, le=20)
    is_veg: bool = True


class SoloOrderCreate(BaseModel):
    user_id: str = "student_1"
    restaurant_name: str
    hostel_block: str = ""
    coupon_code: str = ""
    items: list[SoloOrderItem] = Field(min_length=1)


# ---------- Catalog ----------


class MenuItemOut(BaseModel):
    id: str
    restaurant_id: str
    restaurant_name: str = ""
    restaurant_eta: int = 20
    restaurant_is_open: bool = True
    name: str
    description: str
    category: str
    price: int
    original_price: Optional[int] = None
    discount_pct: int = 0
    is_veg: bool
    is_bestseller: bool
    is_late_night: bool
    is_student_deal: bool
    spice_level: str
    calories: int
    prep_mins: int
    rating: float
    tags: list[str] = []
    image_url: str
    score: Optional[float] = None
    match_reason: Optional[str] = None
    data_source: str = "simulated"


class RestaurantOut(BaseModel):
    id: str
    name: str
    cuisine: str
    tagline: str
    image_url: str
    rating: float
    rating_count: int
    avg_price_for_one: int
    delivery_mins: int
    distance_km: float
    is_veg_only: bool
    is_open_now: bool
    is_late_night: bool
    open_hours: str
    open_until: str
    hostel_gate_only: bool
    offer_badge: str
    campus_zone: str
    data_source: str = "simulated"


class RestaurantDetailOut(RestaurantOut):
    menu: list[MenuItemOut] = []


# ---------- GroupFeast ----------


class GroupCreate(BaseModel):
    title: str = Field(min_length=2, max_length=60)
    host_name: str = Field(default="Aarav", min_length=1, max_length=40)
    host_user_id: str = "student_1"
    restaurant_id: Optional[str] = None
    hostel_block_id: Optional[str] = None
    split_mode: SplitMode = "itemized"
    notes: str = ""


class GroupJoin(BaseModel):
    name: str = Field(min_length=1, max_length=40)


class GroupCartItemAdd(BaseModel):
    member_id: str
    menu_item_id: Optional[str] = None
    restaurant_id: Optional[str] = None
    restaurant_name: str = ""
    item_name: str = Field(min_length=1, max_length=100)
    unit_price: int = Field(ge=1, le=10000)
    quantity: int = Field(default=1, ge=1, le=20)
    is_veg: bool = True
    note: str = ""


class GroupCartItemUpdate(BaseModel):
    quantity: int = Field(ge=0, le=20)
    note: Optional[str] = None


class GroupSplitModeUpdate(BaseModel):
    split_mode: SplitMode


class GroupPaySimulate(BaseModel):
    member_id: Optional[str] = None
    pay_all: bool = False
    coupon_code: str = ""


# ---------- Hostel Hours ----------


class AlertCreate(BaseModel):
    user_id: str = "student_1"
    restaurant_id: str
    hostel_block_id: Optional[str] = None
    notify_type: Literal["back_open", "late_night_deal", "fast_eta"] = "back_open"


# ---------- Food Intelligence (AI) ----------


class AIContextInput(BaseModel):
    budget: Optional[int] = Field(default=None, ge=50, le=5000)
    dietary_pref: Optional[DietaryPref] = None
    meal_type: MealType = "any"
    group_size: int = Field(default=1, ge=1, le=25)
    is_late_night: Optional[bool] = None
    active_group_id: Optional[str] = None
    hostel_block: Optional[str] = None


class AIChatRequest(BaseModel):
    user_id: str = "student_1"
    session_id: str = "default"
    message: str = Field(min_length=1, max_length=1000)
    context: AIContextInput = Field(default_factory=AIContextInput)


class AIRecommendRequest(BaseModel):
    user_id: str = "student_1"
    budget: Optional[int] = Field(default=None, ge=50, le=5000)
    dietary_pref: Optional[DietaryPref] = None
    meal_type: MealType = "any"
    group_size: int = Field(default=1, ge=1, le=25)
    craving: str = ""
    is_late_night: Optional[bool] = None
    limit: int = Field(default=6, ge=1, le=15)
