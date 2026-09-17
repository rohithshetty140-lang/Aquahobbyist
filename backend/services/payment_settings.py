"""The existing shop upi_settings document is the ONLY payment configuration."""
import os
from datetime import datetime, timezone
from fastapi import HTTPException
from pydantic import BaseModel, Field, ConfigDict, model_validator
from database import db

class PaymentSettingsInput(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid", allow_inf_nan=False)
    upi_enabled: bool = False
    upi_id: str = Field(default="", max_length=150)
    upi_number: str = Field(default="", max_length=20)
    upi_qr_url: str = Field(default="", max_length=500)
    cod_enabled: bool = True
    online_enabled: bool = False
    min_product_order_value: float = Field(default=0, ge=0)
    delivery_charge: float = Field(default=0, ge=0)

    @model_validator(mode="after")
    def valid_upi(self):
        if self.upi_enabled and ("@" not in self.upi_id or any(c.isspace() for c in self.upi_id)):
            raise ValueError("Enter a valid UPI ID before enabling UPI")
        return self


def gateway_bound(shop_id):
    return shop_id == os.environ.get('RAZORPAY_SHOP_ID') and bool(os.environ.get('RAZORPAY_KEY_ID') and os.environ.get('RAZORPAY_KEY_SECRET'))


async def get_payment_settings(shop_id):
    current = await db.settings.find_one({"type": "upi_settings", "shop_id": shop_id}, {"_id": 0})
    # Effective fallback is only for older shops until the consolidation migration runs.
    old = await db.settings.find_one({"type": "shop_config", "shop_id": shop_id}, {"_id": 0, "min_product_order_value": 1})
    data = {"upi_enabled": False, "upi_id": "", "upi_number": "", "upi_qr_url": "", "cod_enabled": True, "online_enabled": False,
        "min_product_order_value": (old or {}).get("min_product_order_value", 0), "delivery_charge": 0, **(current or {})}
    allowed = {field: data.get(field) for field in PaymentSettingsInput.model_fields}
    return {**allowed, "shop_id": shop_id, "configured": current is not None,
        "razorpay_configured": gateway_bound(shop_id), "test_mode": gateway_bound(shop_id) and os.environ['RAZORPAY_KEY_ID'].startswith('rzp_test_'),
        "webhook_configured": gateway_bound(shop_id) and bool(os.environ.get('RAZORPAY_WEBHOOK_SECRET'))}


async def save_payment_settings(shop_id, actor, data):
    if data.online_enabled and not gateway_bound(shop_id):
        raise HTTPException(422, detail="Razorpay is not connected to this shop")
    fields = {**data.model_dump(), "type": "upi_settings", "shop_id": shop_id, "updated_by": actor, "updated_at": datetime.now(timezone.utc).isoformat()}
    await db.settings.update_one({"type": "upi_settings", "shop_id": shop_id}, {"$set": fields}, upsert=True)
    # Minimum checkout value now belongs to this canonical configuration, not a second record.
    await db.settings.update_one({"type": "shop_config", "shop_id": shop_id}, {"$unset": {"min_product_order_value": ""}})
    return await get_payment_settings(shop_id)