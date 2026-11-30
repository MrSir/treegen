import math
from typing import TypeAlias

from treegen.constants import GEOMETRY_EPSILON, UP

Vector3: TypeAlias = tuple[float, float, float]


def add(a: Vector3, b: Vector3) -> Vector3:
    return (a[0] + b[0], a[1] + b[1], a[2] + b[2])


def subtract(a: Vector3, b: Vector3) -> Vector3:
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def scale(a: Vector3, factor: float) -> Vector3:
    return (a[0] * factor, a[1] * factor, a[2] * factor)


def dot(a: Vector3, b: Vector3) -> float:
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def cross(a: Vector3, b: Vector3) -> Vector3:
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def length(a: Vector3) -> float:
    return math.sqrt(dot(a, a))


def distance(a: Vector3, b: Vector3) -> float:
    return length(subtract(a, b))


def normalize(a: Vector3) -> Vector3:
    size = length(a)
    if size < GEOMETRY_EPSILON:
        return UP
    return scale(a, 1.0 / size)


def lerp(a: Vector3, b: Vector3, t: float) -> Vector3:
    return add(a, scale(subtract(b, a), t))


def perpendicular(a: Vector3) -> Vector3:
    axis = (1.0, 0.0, 0.0) if abs(a[0]) < 0.9 else (0.0, 1.0, 0.0)
    return normalize(cross(a, axis))


def rotate(vector: Vector3, axis: Vector3, angle: float) -> Vector3:
    unit_axis = normalize(axis)
    cosine = math.cos(angle)
    sine = math.sin(angle)
    return add(
        add(scale(vector, cosine), scale(cross(unit_axis, vector), sine)),
        scale(unit_axis, dot(unit_axis, vector) * (1.0 - cosine)),
    )


def remove_component(vector: Vector3, axis: Vector3) -> Vector3:
    return subtract(vector, scale(axis, dot(vector, axis)))
