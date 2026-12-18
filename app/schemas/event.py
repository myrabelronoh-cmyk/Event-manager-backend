from datetime import date as Date, time as Time
from typing import Optional

from pydantic import BaseModel, Field, field_validator, model_validator


class EventCreate(BaseModel):
    title: str = Field(min_length=3)
    description: str
    category: str
    date: Date
    start_time: Time
    end_time: Time
    venue: str
    capacity: int = Field(gt=0)

    @field_validator("title", "description", "category", "venue")
    @classmethod
    def validate_text(cls, value):
        if not value.strip():
            raise ValueError("This field cannot be empty")
        return value.strip()

    @model_validator(mode="after")
    def validate_times(self):
        if self.end_time <= self.start_time:
            raise ValueError("End time must be after start time")
        return self


class EventUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    category: Optional[str] = None
    date: Optional[Date] = None
    start_time: Optional[Time] = None
    end_time: Optional[Time] = None
    venue: Optional[str] = None
    capacity: Optional[int] = Field(default=None, gt=0)

    @field_validator("title", "description", "category", "venue")
    @classmethod
    def validate_text(cls, value):
        if value is not None and not value.strip():
            raise ValueError("This field cannot be empty")
        return value.strip() if value is not None else value

    @model_validator(mode="after")
    def validate_times(self):
        if self.start_time is not None and self.end_time is not None:
            if self.end_time <= self.start_time:
                raise ValueError("End time must be after start time")
        return self
