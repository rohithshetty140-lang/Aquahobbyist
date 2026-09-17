from pydantic import BaseModel, Field, ConfigDict

class CategoryInput(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    name: str = Field(min_length=2, max_length=100)
    sort_order: int = Field(default=0, ge=0)
    is_active: bool = True

class ProductInput(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, allow_inf_nan=False)
    name: str = Field(min_length=2, max_length=150)
    description: str = Field(default="", max_length=3000)
    price: float = Field(ge=0)
    cost_price: float | None = Field(default=None, ge=0)
    stock: int = Field(default=0, ge=0)
    image_url: str | None = Field(default="", max_length=2000)
    category: str = Field(default="General", max_length=100)
    category_id: str | None = None
    is_active: bool = True