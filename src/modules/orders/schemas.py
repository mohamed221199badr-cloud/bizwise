from pydantic import BaseModel, Field


class OrderItemRequest(BaseModel):
    product_id: str
    variant_id: str | None = None
    option_ids: list[str] = Field(default_factory=list)
    quantity: int = Field(default=1, ge=1, le=1000)


class OrderCreateRequest(BaseModel):
    customer_name: str = Field(min_length=1, max_length=160)
    customer_phone: str = Field(min_length=5, max_length=32)
    items: list[OrderItemRequest] = Field(min_length=1, max_length=100)


class OrderStatusUpdateRequest(BaseModel):
    status: str
