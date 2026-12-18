from datetime import date
from decimal import Decimal
from typing import Literal
from pydantic import BaseModel, EmailStr, Field, model_validator


class GuestIn(BaseModel):
    name: str = Field(min_length=1)
    email: EmailStr
    phone: str
    country: str


class RoomIn(BaseModel):
    number: str = Field(min_length=1, max_length=10)
    type: Literal["standard", "deluxe", "suite"]
    price: Decimal = Field(gt=0, max_digits=10, decimal_places=2)
    status: Literal["available", "occupied", "dirty", "maintenance"] = "available"


class ReservationIn(BaseModel):
    guest_id: int
    room_id: int
    check_in: date
    check_out: date
    source: Literal["direct", "website", "agent", "ota"] = "direct"

    @model_validator(mode="after")
    def dates(self):
        if self.check_out <= self.check_in:
            raise ValueError("check_out must be after check_in")
        return self


class PaymentIn(BaseModel):
    invoice_id: int
    amount: Decimal = Field(gt=0, max_digits=10, decimal_places=2)
    method: Literal["cash", "card", "upi"]


class TaskIn(BaseModel):
    room_id: int
    assigned_to: str = "Unassigned"
    notes: str = ""
    status: Literal["pending", "in_progress", "done"] = "pending"


class UserIn(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=72)
    role: Literal["admin", "staff"] = "staff"
