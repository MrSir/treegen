from treegen.constants import (
    BYTE_MAX,
    SRGB_GAMMA,
    SRGB_LINEAR_LIMIT,
    SRGB_LINEAR_SCALE,
    SRGB_OFFSET,
    SRGB_SCALE,
)


def clamp_unit(value: float) -> float:
    return min(1.0, max(0.0, value))


def linear_to_srgb(value: float) -> float:
    unit = clamp_unit(value)
    if unit <= SRGB_LINEAR_LIMIT:
        return unit * SRGB_LINEAR_SCALE
    return SRGB_SCALE * unit ** (1.0 / SRGB_GAMMA) - SRGB_OFFSET


def to_byte(value: float) -> int:
    return int(round(clamp_unit(value) * BYTE_MAX))
