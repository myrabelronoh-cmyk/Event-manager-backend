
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
from datetime import date as Date, time as Time

from pydantic import BaseModel, Field, field_validator, model_validator


class EventCreate(BaseModel):
    title: str = Field(min_length=3)
    description: str = Field(min_length=1)
    category: str = Field(min_length=1)
    date: Date
    start_time: Time
    end_time: Time
    venue: str = Field(min_length=1)
    capacity: int = Field(gt=0)

    @field_validator("title", "description", "category", "venue")
    @classmethod
    def validate_text_fields(cls, value):
        """Reject text fields containing only whitespace."""
        if not value.strip():
            raise ValueError("This field cannot be empty")

        return value.strip()

    @model_validator(mode="after")
    def validate_event_times(self):
        """Ensure the event ends after it starts."""
        if self.end_time <= self.start_time:
            raise ValueError("End time must be later than start time")

        return self


class EventUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=3)
    description: str | None = Field(default=None, min_length=1)
    category: str | None = Field(default=None, min_length=1)
    date: Date | None = None
    start_time: Time | None = None
    end_time: Time | None = None
    venue: str | None = Field(default=None, min_length=1)
    capacity: int | None = Field(default=None, gt=0)

    @field_validator("title", "description", "category", "venue")
    @classmethod
    def validate_text_fields(cls, value):
        """Reject text fields containing only whitespace."""
        if value is not None:
            if not value.strip():
                raise ValueError("This field cannot be empty")

            return value.strip()

        return value

    @model_validator(mode="after")
    def validate_event_times(self):
        """Check time ordering when both times are supplied."""
        if (
            self.start_time is not None
            and self.end_time is not None
            and self.end_time <= self.start_time
        ):
            raise ValueError("End time must be later than start time")

        return self
