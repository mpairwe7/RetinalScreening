"""Single source of truth for the 45 retinal disease classes.

Order MUST match the model's output dimension; do not reorder without retraining.
Categorization and referral priority are derived from clinical conventions and the
co-occurrence graph in `src/models/vignn.py::ClinicalKnowledgeGraph`.
"""

from __future__ import annotations

from functools import lru_cache

from app.schemas.disease import Disease, DiseaseCategory, ReferralPriority

_RAW: tuple[tuple[str, str, DiseaseCategory, ReferralPriority], ...] = (
    ("DR", "Diabetic Retinopathy", "vascular", "urgent"),
    ("ARMD", "Age-Related Macular Degeneration", "structural", "soon"),
    ("MH", "Macular Hole", "structural", "soon"),
    ("DN", "Diabetic Neuropathy", "vascular", "soon"),
    ("MYA", "Myopic Retinopathy", "myopia", "routine"),
    ("BRVO", "Branch Retinal Vein Occlusion", "vascular", "urgent"),
    ("TSLN", "Tessellation (Myopic Fundus Changes)", "myopia", "routine"),
    ("ERM", "Epiretinal Membrane", "structural", "routine"),
    ("LS", "Laser Scars (Photocoagulation)", "structural", "follow_up"),
    ("MS", "Macular Scars", "structural", "follow_up"),
    ("CSR", "Central Serous Retinopathy", "structural", "soon"),
    ("ODC", "Optic Disc Cupping", "glaucoma", "soon"),
    ("CRVO", "Central Retinal Vein Occlusion", "vascular", "urgent"),
    ("TV", "Tortuous Vessels", "vascular", "routine"),
    ("AH", "Asteroid Hyalosis", "other", "routine"),
    ("ODP", "Optic Disc Pallor", "other", "soon"),
    ("ODE", "Optic Disc Edema", "other", "urgent"),
    ("ST", "Optociliary Shunt Vessels", "vascular", "soon"),
    ("AION", "Anterior Ischemic Optic Neuropathy", "vascular", "urgent"),
    ("PT", "Parafoveal Telangiectasia", "vascular", "routine"),
    ("RT", "Retinal Traction Detachment", "structural", "urgent"),
    ("RS", "Retinitis (Inflammatory Retinal Disease)", "inflammatory", "urgent"),
    ("CRS", "Chorioretinal Scars", "structural", "follow_up"),
    ("EDN", "Exudative Retinal Detachment", "structural", "urgent"),
    ("RPEC", "Retinal Pigment Epithelial Changes", "structural", "routine"),
    ("MHL", "Lamellar Macular Hole", "structural", "soon"),
    ("RP", "Retinitis Pigmentosa", "structural", "follow_up"),
    ("CWS", "Cotton Wool Spots", "vascular", "soon"),
    ("CB", "Coats Disease", "vascular", "urgent"),
    ("ODPM", "Optic Disc Pit Maculopathy", "structural", "soon"),
    ("PRH", "Preretinal Hemorrhage", "vascular", "urgent"),
    ("MNF", "Myelinated Nerve Fibers", "other", "routine"),
    ("HR", "Hemorrhagic Retinopathy", "vascular", "urgent"),
    ("CRAO", "Central Retinal Artery Occlusion", "vascular", "urgent"),
    ("TD", "Tilted Disc (Congenital Disc Anomaly)", "other", "routine"),
    ("CME", "Cystoid Macular Edema", "structural", "soon"),
    ("PTCR", "Post-Traumatic Chorioretinopathy", "structural", "soon"),
    ("CF", "Choroidal Folds", "structural", "routine"),
    ("VH", "Vitreous Hemorrhage", "vascular", "urgent"),
    ("MCA", "Retinal Macroaneurysm", "vascular", "soon"),
    ("VS", "Vasculitis (Vessel Sheathing)", "inflammatory", "urgent"),
    ("BRAO", "Branch Retinal Artery Occlusion", "vascular", "urgent"),
    ("PLQ", "Optic Disc Drusen", "other", "routine"),
    ("HPED", "Hemorrhagic Pigment Epithelial Detachment", "vascular", "urgent"),
    ("CL", "Choroidal Lesion", "neoplastic", "soon"),
)


@lru_cache(maxsize=1)
def _build() -> tuple[tuple[Disease, ...], dict[str, Disease]]:
    diseases = tuple(
        Disease(code=code, name=name, category=cat, referral_priority=prio)
        for code, name, cat, prio in _RAW
    )
    by_code = {d.code: d for d in diseases}
    return diseases, by_code


def all_diseases() -> tuple[Disease, ...]:
    return _build()[0]


def disease_codes() -> tuple[str, ...]:
    return tuple(d.code for d in _build()[0])


def disease_by_code(code: str) -> Disease:
    by_code = _build()[1]
    if code not in by_code:
        raise KeyError(f"Unknown disease code: {code}")
    return by_code[code]


NUM_CLASSES: int = len(_RAW)
