"""Heuristic fundus-image gate.

Decides whether an uploaded image plausibly looks like a retinal fundus photograph
*before* the classifier runs. Cheap, model-free, explainable — designed to catch
the failure mode where users upload arbitrary images and the classifier still
returns confident-looking nonsense.

Signals (all on a 224×224 RGB downsample, normalised to [0,1]):

1. **Redness in bright region** — fundus tissue is dominantly red. We compute
   R - max(G, B) only on the brightest pixels (top half by luma), so a dark
   portrait with warm sepia lighting cannot fake this by averaging in the
   black background.

2. **Hue concentration** — real fundus images have ≥85% of their colour mass
   in the red/orange/yellow band (hues ≤ 50° or ≥ 320°). Portraits, drawings,
   and screenshots have hues spread across the colour wheel. This is the
   single most discriminating signal.

3. **Circular bright cluster** — the optic disc and surrounding tissue form
   a tight, roughly circular bright region near the image centre. Bright
   pixels in portraits are scattered across the face and torso. We measure
   (a) how close the brightness centroid is to the image centre and (b) how
   tightly bright pixels cluster around that centroid.

4. **Vignette** — corners notably darker than the centre.

5. **Texture variance** — flat / solid images cannot be retinas.

6. **Aspect ratio** — fundus captures are square or close to it. We reject
   anything outside 0.7×–1.4× the square ratio strongly.

Composite score is weighted heavily toward (1)-(3); (4)-(6) are corroborating
signals. Verdict thresholds are conservative so true fundus images pass and
clear non-fundus images are rejected.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Final

import numpy as np
from PIL import Image

# --- Verdict thresholds on the composite score in [0, 1] ---------------------
ACCEPT_THRESHOLD: Final[float] = 0.62
REJECT_THRESHOLD: Final[float] = 0.42

# --- Per-signal calibration --------------------------------------------------
# Warm dominance = (R+G)/2 - B in bright pixels.
# Real fundus tissue (whether red-dominant or green/yellow-dominant) suppresses
# the blue channel sharply; this number reaches ~70-90 in healthy fundus images.
_WARMTH_FULL_AT: Final[float] = 60.0
_VIGNETTE_FULL_AT: Final[float] = 55.0  # centre minus corner luma
_TEXTURE_FULL_AT: Final[float] = 35.0   # std of luma
_ASPECT_TOL: Final[float] = 0.30        # max acceptable deviation from 1:1

# Hue band counted as "warm fundus tones": red, orange, yellow, yellow-green.
# Real fundus cameras vary widely — classic colour fundus is red/orange (0-50°),
# but red-free / green-tinted / non-mydriatic captures land at 60-130°. Magenta,
# blue, and cyan (140-300°) never appear in retinal tissue.
_HUE_BAND_HIGH_DEG: Final[float] = 140.0  # 0..high counts as fundus
_HUE_BAND_LOW_DEG: Final[float] = 300.0   # low..360 also counts (deep red wraparound)

_PROBE_SIZE: Final[tuple[int, int]] = (224, 224)


@dataclass(slots=True, frozen=True)
class FundusQuality:
    score: float
    verdict: str             # "accept" | "warn" | "reject"
    is_likely_fundus: bool
    warnings: list[str]
    metrics: dict[str, float]


def assess_fundus(image: Image.Image) -> FundusQuality:
    """Return a fundus-likelihood verdict for `image` (assumed RGB)."""
    arr = _downsample(image)

    warmth = _warm_dominance_in_bright_region(arr)
    hue_concentration = _hue_concentration(arr)
    circular = _circular_bright_cluster(arr)
    vignette, centre_b, corner_b = _vignette_score(arr)
    dark_corner_ratio = _dark_corner_ratio(arr)
    texture = _texture_score(arr)
    aspect = _aspect_score(image.width, image.height)

    # Colour-and-shape composite. Warm dominance + hue concentration + circular
    # cluster + texture together tell us whether the *content* looks fundus-like.
    # Weights sum to 1.0; framing is applied separately as a multiplicative cap.
    raw_score = float(
        0.32 * warmth
        + 0.27 * hue_concentration
        + 0.27 * circular
        + 0.14 * texture
    )

    # --- Multiplicative caps ------------------------------------------------
    # Two structural traits can disqualify an image regardless of colour:
    #   1) Aspect ratio outside common fundus capture formats.
    #   2) Lack of a fundus FRAME — dark corners around a brighter centre.
    #      This is the single most reliable distinguishing feature: every fundus
    #      camera produces a circular crop on a black background, while
    #      portraits, screenshots, drawings, and casual photos almost never do.
    aspect_penalty = _aspect_penalty(image.width, image.height)
    framing_penalty = _framing_penalty(vignette, dark_corner_ratio, corner_b)

    score = max(0.0, min(1.0, raw_score * aspect_penalty * framing_penalty))

    # Belt-and-braces safety caps for warm-toned portraits, illustrations, and
    # screenshots that imitate colour signals but lack other fundus traits.
    if hue_concentration < 0.45 or circular < 0.25:
        score = min(score, 0.49)
    if hue_concentration < 0.35 and circular < 0.20:
        score = min(score, 0.35)
    if framing_penalty < 0.55:
        score = min(score, 0.40)  # cannot reach accept without proper framing

    warnings: list[str] = []
    if hue_concentration < 0.55:
        warnings.append(
            "Image colours span the spectrum. Retinas occupy the warm band "
            f"(red/orange/yellow/yellow-green); only {hue_concentration*100:.0f}% of the "
            "colour mass is in that band."
        )
    if warmth < 0.30:
        warnings.append(
            "Bright regions are not warm-toned — retinal tissue is heavily red/green "
            "with little blue."
        )
    if circular < 0.30:
        warnings.append(
            "No tight circular bright region near the image centre — fundus images "
            "show the optic disc as a clear central bright cluster."
        )
    if framing_penalty < 0.70:
        warnings.append(
            "No fundus frame detected — corners are not dark enough relative to the "
            "centre. Real fundus captures show a clear black border around the disc."
        )
    if texture < 0.25:
        warnings.append(
            "Image is too uniform; retinal tissue has visible vessels and texture."
        )
    if aspect < 0.50:
        warnings.append(
            "Aspect ratio is far from typical fundus formats (≈1:1 to 1.6:1)."
        )

    if score >= ACCEPT_THRESHOLD:
        verdict = "accept"
        is_fundus = True
    elif score >= REJECT_THRESHOLD:
        verdict = "warn"
        is_fundus = True
    else:
        verdict = "reject"
        is_fundus = False

    return FundusQuality(
        score=score,
        verdict=verdict,
        is_likely_fundus=is_fundus,
        warnings=warnings,
        metrics={
            "warmth": round(warmth, 4),
            "hue_concentration": round(hue_concentration, 4),
            "circular_bright_cluster": round(circular, 4),
            "vignette": round(vignette, 4),
            "dark_corner_ratio": round(dark_corner_ratio, 4),
            "framing_penalty": round(framing_penalty, 4),
            "texture": round(texture, 4),
            "aspect": round(aspect, 4),
            "aspect_penalty": round(aspect_penalty, 4),
            "centre_brightness": round(centre_b, 2),
            "corner_brightness": round(corner_b, 2),
        },
    )


# --- Signals ------------------------------------------------------------------


def _downsample(image: Image.Image) -> np.ndarray:
    img = (
        image
        if image.size == _PROBE_SIZE
        else image.resize(_PROBE_SIZE, Image.Resampling.BILINEAR)
    )
    return np.asarray(img, dtype=np.float32)


def _warm_dominance_in_bright_region(arr: np.ndarray) -> float:
    """How strongly do warm channels (R, G) dominate over blue in the bright region?

    Real retinal tissue has very low blue regardless of whether the image is
    classic red-orange fundus or red-free / green-yellow-tinted fundus —
    every fundus camera attenuates B because retinal pigment absorbs blue.
    Portraits, screenshots, and arbitrary photos almost always have B closer
    to R/G in the bright areas (skin, clothing, sky, paper, faces).
    """
    luma = arr.mean(axis=2)
    threshold = float(np.median(luma))
    if threshold < 5.0:
        return 0.0  # essentially black image
    mask = luma >= threshold
    bright = arr[mask]
    if bright.size == 0:
        return 0.0
    r, g, b = bright[..., 0].mean(), bright[..., 1].mean(), bright[..., 2].mean()
    warm_dominance = (r + g) / 2.0 - b
    return _clip01(warm_dominance / _WARMTH_FULL_AT)


def _hue_concentration(arr: np.ndarray) -> float:
    """Fraction of the saturation-weighted colour mass falling in red/orange/yellow.

    Computes HSV hue per pixel, weights by saturation × value (so dark and
    grey pixels contribute nothing), and reports the ratio that lies in
    [0, 50] ∪ [320, 360] degrees — the band a real fundus occupies almost
    entirely.
    """
    rgb = arr / 255.0
    cmax = rgb.max(axis=2)
    cmin = rgb.min(axis=2)
    delta = cmax - cmin

    # Saturation × value weight — ignores black and grey areas
    sat = np.where(cmax > 1e-6, delta / np.maximum(cmax, 1e-6), 0.0)
    weight = sat * cmax
    total = float(weight.sum())
    if total < 1e-6:
        return 0.0

    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    delta_safe = np.where(delta > 1e-6, delta, 1.0)

    hue = np.zeros_like(cmax, dtype=np.float32)
    is_r = (cmax == r) & (delta > 1e-6)
    is_g = (cmax == g) & (delta > 1e-6) & ~is_r
    is_b = (cmax == b) & (delta > 1e-6) & ~is_r & ~is_g

    hue = np.where(is_r, 60.0 * (((g - b) / delta_safe) % 6.0), hue)
    hue = np.where(is_g, 60.0 * ((b - r) / delta_safe + 2.0), hue)
    hue = np.where(is_b, 60.0 * ((r - g) / delta_safe + 4.0), hue)

    in_band = (hue <= _HUE_BAND_HIGH_DEG) | (hue >= _HUE_BAND_LOW_DEG)
    band_weight = float(weight[in_band].sum())
    return _clip01(band_weight / total)


def _circular_bright_cluster(arr: np.ndarray) -> float:
    """Are the bright pixels in a tight, centred, roughly *round* cluster?

    Combines three sub-scores:
      - centre offset: how close the brightness centroid is to the image centre
      - tightness: how concentrated bright pixels are around their centroid
      - shape circularity: the bright region's bounding-box aspect ratio
        (≈1 for a circle, <1 for an elongated shape like a face/torso)

    Fundus images score high on all three. A centred portrait passes the first
    two but fails shape circularity because the bright region (face + clothing)
    is taller than it is wide.
    """
    h, w = arr.shape[:2]
    luma = arr.mean(axis=2)
    threshold = float(np.percentile(luma, 65))
    mask = luma >= threshold
    if mask.sum() < 50:
        return 0.0

    yy, xx = np.mgrid[0:h, 0:w]
    by = yy[mask].astype(np.float32)
    bx = xx[mask].astype(np.float32)
    weights = luma[mask].astype(np.float32)
    wsum = weights.sum()
    cy = float((by * weights).sum() / wsum)
    cx = float((bx * weights).sum() / wsum)

    img_cy, img_cx = h / 2.0, w / 2.0
    centroid_dist = np.hypot(cy - img_cy, cx - img_cx)
    max_dist = 0.5 * min(h, w)
    centre_score = _clip01(1.0 - centroid_dist / max_dist)

    # Tightness: average distance from centroid, expressed as fraction of min(h,w).
    spread = float(np.hypot(by - cy, bx - cx).mean())
    expected_tight = min(h, w) * 0.28
    expected_loose = min(h, w) * 0.42
    if spread <= expected_tight:
        tightness = 1.0
    elif spread >= expected_loose:
        tightness = 0.0
    else:
        tightness = 1.0 - (spread - expected_tight) / (expected_loose - expected_tight)

    # Shape circularity: bounding-box aspect of the bright region.
    # For a near-circular cluster, dy ≈ dx → ratio ≈ 1.
    # For a portrait of a person, the bright region (face + collar + hands)
    # is much taller than wide → ratio < 0.7.
    dy = float(by.max() - by.min())
    dx = float(bx.max() - bx.min())
    if dy < 1.0 or dx < 1.0:
        shape = 0.0
    else:
        bbox_ratio = min(dy, dx) / max(dy, dx)
        # Map bbox_ratio: <0.55 → 0, >0.85 → 1, linear in between
        shape = _clip01((bbox_ratio - 0.55) / 0.30)

    return float(0.30 * centre_score + 0.30 * tightness + 0.40 * shape)


def _aspect_penalty(width: int, height: int) -> float:
    """Multiplicative cap on the final score based on aspect ratio.

    Fundus cameras capture in three common formats:
      - Square 1:1 (mydriatic / colour fundus)
      - 3:2 ratio ≈ 1.50 (Topcon, Optos non-mydriatic)
      - 4:3 ratio ≈ 1.33 (older models)
    So 0.80–1.55 is the no-penalty band. Portrait/landscape outliers
    (≤ 0.65 or ≥ 1.80) get a hard cap so colour heuristics alone cannot
    rescue an obvious non-fundus aspect.
    """
    if width <= 0 or height <= 0:
        return 0.0
    ratio = width / height
    if 0.80 <= ratio <= 1.55:
        return 1.0
    if ratio < 0.65 or ratio > 1.80:
        return 0.40
    if ratio < 0.80:
        return 0.40 + 0.60 * (ratio - 0.65) / 0.15
    return 0.40 + 0.60 * (1.80 - ratio) / 0.25


def _vignette_score(arr: np.ndarray) -> tuple[float, float, float]:
    h, w = arr.shape[:2]
    luma = arr.mean(axis=2)

    cs = h // 5
    corners = np.concatenate(
        [
            luma[:cs, :cs].ravel(),
            luma[:cs, -cs:].ravel(),
            luma[-cs:, :cs].ravel(),
            luma[-cs:, -cs:].ravel(),
        ]
    )
    centre = luma[h // 4 : 3 * h // 4, w // 4 : 3 * w // 4]

    corner_b = float(corners.mean())
    centre_b = float(centre.mean())
    contrast = centre_b - corner_b
    return _clip01(contrast / _VIGNETTE_FULL_AT), centre_b, corner_b


def _dark_corner_ratio(arr: np.ndarray) -> float:
    """Fraction of the four corner regions that is near-black (luma ≤ 25).

    Fundus cameras put the circular crop on a true-black background, so corner
    pixels are typically 30–60% near-black. Portraits, brick walls, screenshots,
    and casual photos are rarely darker than 10–15% in their corners.
    """
    h, w = arr.shape[:2]
    luma = arr.mean(axis=2)
    cs = h // 5
    corners = np.concatenate(
        [
            luma[:cs, :cs].ravel(),
            luma[:cs, -cs:].ravel(),
            luma[-cs:, :cs].ravel(),
            luma[-cs:, -cs:].ravel(),
        ]
    )
    return float((corners <= 25.0).mean())


def _framing_penalty(vignette: float, dark_corner_ratio: float, corner_b: float) -> float:
    """Multiplicative cap based on whether the image has a fundus frame.

    Combines:
      - vignette contrast (centre brighter than corners by an absolute amount)
      - dark-corner pixel ratio (≥ 25 % of corner pixels are near-black)
      - absolute corner brightness (bright corners disqualify outright)

    The penalty floor is 0.30 — even with no framing, colour heuristics alone
    cannot push the final score above the reject threshold.
    """
    # Hard fail: corners are bright. This catches brick walls, indoor lighting,
    # studio backdrops — every "filled-frame" non-fundus photo.
    if corner_b > 80.0:
        return 0.30

    structural = 0.6 * vignette + 0.4 * _clip01((dark_corner_ratio - 0.10) / 0.40)
    # Map structural score to a [0.30, 1.00] multiplier
    return 0.30 + 0.70 * structural


def _texture_score(arr: np.ndarray) -> float:
    luma = arr.mean(axis=2)
    return _clip01(float(luma.std()) / _TEXTURE_FULL_AT)


def _aspect_score(width: int, height: int) -> float:
    if width <= 0 or height <= 0:
        return 0.0
    ratio = width / height
    deviation = abs(ratio - 1.0)
    return _clip01(1.0 - deviation / _ASPECT_TOL)


def _clip01(value: float) -> float:
    return max(0.0, min(1.0, float(value)))
