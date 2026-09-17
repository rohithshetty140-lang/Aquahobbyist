from typing import Literal
from pydantic import BaseModel, Field, ConfigDict

class CartLine(BaseModel):
    product_id: str = Field(min_length=1, max_length=100)
    quantity: int = Field(ge=1, le=100, strict=True)

class CheckoutInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    items: list[CartLine] = Field(min_length=1, max_length=50)
    payment_method: Literal['cod', 'razorpay', 'upi']
    checkout_key: str = Field(min_length=10, max_length=100, pattern=r'^[a-zA-Z0-9_-]+$')
    expected_total_paise: int = Field(ge=0, strict=True)
    notes: str = Field(default='', max_length=1000)

class OrderStatusInput(BaseModel):
    status: Literal['pending', 'confirmed', 'packed', 'out_for_delivery', 'delivered', 'cancelled']

class PaymentVerification(BaseModel):
    razorpay_order_id: str
    razorpay_payment_id: str
    razorpay_signature: str

class CollectionInput(BaseModel):
    amount_paise: int = Field(ge=0, strict=True)
    reference: str = Field(default='', max_length=150)