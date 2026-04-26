"""Disease catalog schemas."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

DiseaseCategory = Literal[
    "vascular",
    "structural",
    "inflammatory",
    "infectious",
    "glaucoma",
    "myopia",
    "neoplastic",
    "other",
]

ReferralPriority = Literal["urgent", "soon", "routine", "follow_up"]


class Disease(BaseModel):
    model_config = ConfigDict(frozen=True)

    code: str = Field(description="Short disease code, e.g. 'DR'")
    name: str = Field(description="Full clinical name")
    category: DiseaseCategory
    referral_priority: ReferralPriority


class DiseaseListResponse(BaseModel):
    model_config = ConfigDict(frozen=True)

    total: int
    diseases: list[Disease]
