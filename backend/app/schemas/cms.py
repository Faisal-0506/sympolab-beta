from pydantic import BaseModel, ConfigDict, EmailStr, Field
from typing import Any

class ORMModel(BaseModel):
    model_config = ConfigDict(from_attributes=True)

class SectionOut(ORMModel):
    id: int
    section_key: str
    title: str
    is_enabled: bool
    sort_order: int
    settings: dict[str, Any]

class SectionCreate(BaseModel):
    section_key: str = Field(min_length=1, max_length=80)
    title: str = Field(min_length=1, max_length=180)
    is_enabled: bool = True
    sort_order: int = 0
    settings: dict[str, Any] = Field(default_factory=dict)

class SectionUpdate(BaseModel):
    title: str | None = Field(default=None, max_length=180)
    is_enabled: bool | None = None
    sort_order: int | None = None
    settings: dict[str, Any] | None = None

class BlockOut(ORMModel):
    id: int
    section_id: int
    block_type: str
    title: str | None
    body: dict[str, Any]
    sort_order: int
    is_published: bool

class BlockCreate(BaseModel):
    section_id: int
    block_type: str = Field(min_length=1, max_length=60)
    title: str | None = None
    body: dict[str, Any] = Field(default_factory=dict)
    sort_order: int = 0
    is_published: bool = True

class BlockUpdate(BaseModel):
    block_type: str | None = None
    title: str | None = None
    body: dict[str, Any] | None = None
    sort_order: int | None = None
    is_published: bool | None = None

class FeatureIn(BaseModel):
    title: str
    description: str | None = None
    sort_order: int = 0

class ServiceCreate(BaseModel):
    title: str
    slug: str
    short_description: str
    description: str = ""
    image_url: str | None = None
    icon: str | None = None
    sort_order: int = 0
    is_published: bool = False
    features: list[FeatureIn] = Field(default_factory=list)

class ServiceUpdate(BaseModel):
    title: str | None = None
    slug: str | None = None
    short_description: str | None = None
    description: str | None = None
    image_url: str | None = None
    icon: str | None = None
    sort_order: int | None = None
    is_published: bool | None = None
    features: list[FeatureIn] | None = None

class ServiceOut(ORMModel):
    id: int
    title: str
    slug: str
    short_description: str
    description: str
    image_url: str | None
    icon: str | None
    sort_order: int
    is_published: bool
    features: list[FeatureIn]

class StepCreate(BaseModel):
    title: str
    description: str
    icon: str | None = None
    image_url: str | None = None
    sort_order: int = 0
    is_published: bool = True

class StepOut(ORMModel):
    id: int
    title: str
    description: str
    icon: str | None
    image_url: str | None
    sort_order: int
    is_published: bool

class TeamCreate(BaseModel):
    name: str
    designation: str
    bio: str | None = None
    photo_url: str | None = None
    sort_order: int = 0
    is_published: bool = True

class TeamOut(ORMModel):
    id: int
    name: str
    designation: str
    bio: str | None
    photo_url: str | None
    sort_order: int
    is_published: bool

class ContactSettingsIn(BaseModel):
    email: EmailStr | None = None
    phone: str | None = None
    whatsapp: str | None = None
    address: str | None = None
    map_url: str | None = None
    social_links: dict[str, Any] = Field(default_factory=dict)

class InquiryCreate(BaseModel):
    name: str
    email: EmailStr
    phone: str | None = None
    service: str | None = None
    project_details: str

class InquiryOut(ORMModel):
    id: int
    name: str
    email: str
    phone: str | None
    service: str | None
    project_details: str
    status: str
