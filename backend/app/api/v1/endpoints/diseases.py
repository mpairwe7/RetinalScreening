"""Disease catalog endpoint."""

from __future__ import annotations

from fastapi import APIRouter

from app.schemas.disease import DiseaseListResponse
from app.services import disease_catalog

router = APIRouter(tags=["diseases"])


@router.get(
    "/diseases",
    response_model=DiseaseListResponse,
    summary="Catalog of all 45 detectable retinal conditions",
)
async def list_diseases() -> DiseaseListResponse:
    diseases = list(disease_catalog.all_diseases())
    return DiseaseListResponse(total=len(diseases), diseases=diseases)
