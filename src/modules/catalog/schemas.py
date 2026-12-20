import re

from pydantic import BaseModel, Field, field_validator, model_validator

SLUG_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")


def clean_slug(value: str) -> str:
    value = value.strip().lower()
    if not SLUG_RE.match(value):
        raise ValueError("invalid slug")
    return value


class DomainActivateRequest(BaseModel):
    domain_key: str = Field(min_length=2, max_length=64)

    @field_validator("domain_key")
    @classmethod
    def normalize(cls, v):
        return clean_slug(v)


class CategoryCreateRequest(BaseModel):
    name: str = Field(min_length=1, max_length=160)
    slug: str = Field(min_length=2, max_length=160)
    parent_id: str | None = None
    sort_order: int = 0

    @field_validator("slug")
    @classmethod
    def normalize(cls, v):
        return clean_slug(v)


class ProductCreateRequest(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    slug: str = Field(min_length=2, max_length=200)
    description: str | None = Field(default=None, max_length=2000)
    category_id: str | None = None
    product_type: str = "physical"
    base_price_cents: int = Field(ge=0)
    currency: str = Field(default="EGP", min_length=3, max_length=3)

    @field_validator("slug")
    @classmethod
    def normalize_slug(cls, v):
        return clean_slug(v)

    @field_validator("currency")
    @classmethod
    def normalize_currency(cls, v):
        return v.strip().upper()


class AttributeCreateRequest(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    slug: str = Field(min_length=2, max_length=120)
    value_type: str

    @field_validator("slug")
    @classmethod
    def normalize(cls, v):
        return clean_slug(v)


class ProductAttributeSetRequest(BaseModel):
    attribute_id: str
    value_text: str | None = None
    value_number: float | None = None
    value_boolean: bool | None = None

    @model_validator(mode="after")
    def exactly_one_value(self):
        values = [self.value_text, self.value_number, self.value_boolean]
        if sum(v is not None for v in values) != 1:
            raise ValueError("exactly one value is required")
        return self


class VariantCreateRequest(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    sku: str | None = Field(default=None, max_length=120)
    price_cents: int | None = Field(default=None, ge=0)
    attribute_values: dict[str, str] = Field(default_factory=dict)


class OptionCreateRequest(BaseModel):
    name: str = Field(min_length=1, max_length=160)
    price_delta_cents: int = 0
    sort_order: int = 0


class OptionGroupCreateRequest(BaseModel):
    name: str = Field(min_length=1, max_length=160)
    is_required: bool = False
    min_select: int = Field(default=0, ge=0)
    max_select: int = Field(default=1, ge=1)
    sort_order: int = 0
    options: list[OptionCreateRequest] = Field(default_factory=list)

    @model_validator(mode="after")
    def valid_rules(self):
        if self.max_select < self.min_select:
            raise ValueError("max_select must be >= min_select")
        if self.is_required and self.min_select < 1:
            self.min_select = 1
        return self


class PriceQuoteRequest(BaseModel):
    variant_id: str | None = None
    option_ids: list[str] = Field(default_factory=list)


class ProductUpdateRequest(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=200)
    description: str | None = Field(default=None, max_length=2000)
    base_price_cents: int | None = Field(default=None, ge=0)
    is_active: bool | None = None
