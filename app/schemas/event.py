from pydantic import BaseModel, field_validator
from typing import Optional

def _not_blank(v, name: str):
    if v is None or not str(v).strip():
        raise ValueError(f"{name} cannot be empty or whitespace-only")
    return str(v).strip()

class EventCreate(BaseModel):
    title: str
    description: str
    category: str
    venue: str
    location: Optional[str] = None
    date: str

    @field_validator("title")
    @classmethod
    def v_title(cls, v): return _not_blank(v, "title")
    @field_validator("description")
    @classmethod
    def v_desc(cls, v): return _not_blank(v, "description")
    @field_validator("category")
    @classmethod
    def v_cat(cls, v): return _not_blank(v, "category")
    @field_validator("venue")
    @classmethod
    def v_venue(cls, v): return _not_blank(v, "venue")

    @field_validator("location")
    @classmethod
    def validate_location(cls, value: Optional[str]) -> Optional[str]:
        if value is None:
            return None
        return _not_blank(value, "location")

class EventUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    category: Optional[str] = None
    venue: Optional[str] = None
    location: Optional[str] = None
    date: Optional[str] = None

    @field_validator("title", "description", "category", "venue", "location")
    @classmethod
    def v_opt(cls, v):
        if v is None: return v
        return _not_blank(v, "field")