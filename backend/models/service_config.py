from typing import Literal, Optional
from pydantic import BaseModel, Field, ConfigDict, model_validator


class Pricing(BaseModel):
    model_config = ConfigDict(allow_inf_nan=False)
    small_min: float = Field(0, ge=0)
    small_max: float = Field(0, ge=0)
    medium_min: float = Field(0, ge=0)
    medium_max: float = Field(0, ge=0)
    large_min: float = Field(0, ge=0)
    large_max: float = Field(0, ge=0)

    @model_validator(mode="after")
    def valid_ranges(self):
        for size in ("small", "medium", "large"):
            if getattr(self, size + "_max") < getattr(self, size + "_min"):
                raise ValueError(f"{size.title()} maximum must be at least the minimum")
        return self


class ServiceInput(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, allow_inf_nan=False)
    name: str = Field(min_length=1, max_length=150)
    service_key: str = Field(min_length=1, max_length=100, pattern=r"^[a-z0-9_-]+$")
    description: str = Field(default="", max_length=2000)
    category: Literal["setup", "maintenance"] = "maintenance"
    tank_size: str = Field(default="", max_length=100)
    unit: Literal["litre", "gallon"] = "litre"
    price: Optional[float] = Field(default=None, ge=0)
    pricing: Pricing = Field(default_factory=Pricing)
    is_active: bool = True


class ChargeInput(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, allow_inf_nan=False)
    name: str = Field(min_length=1, max_length=150)
    description: str = Field(default="", max_length=2000)
    price: float = Field(ge=0)
    is_active: bool = True