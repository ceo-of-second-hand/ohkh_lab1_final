from __future__ import annotations
from typing import List, Tuple
Point = Tuple[float, float]
Edge = Tuple[Point, Point]
EPS = 1e-09

def edges_from_vertices(vertices: List[Point]) -> List[Edge]:
    n = len(vertices)
    return [(vertices[i], vertices[(i + 1) % n]) for i in range(n)]

def is_horizontal(a: Point, b: Point) -> bool:
    return abs(a[1] - b[1]) < EPS

def is_vertical(a: Point, b: Point) -> bool:
    return abs(a[0] - b[0]) < EPS

def is_orthogonal(vertices: List[Point]) -> bool:
    if len(vertices) < 4:
        return False
    for a, b in edges_from_vertices(vertices):
        if not (is_horizontal(a, b) or is_vertical(a, b)):
            return False
    return True

def has_degenerate_edge(vertices: List[Point]) -> bool:
    for a, b in edges_from_vertices(vertices):
        if abs(a[0] - b[0]) < EPS and abs(a[1] - b[1]) < EPS:
            return True
    return False

def signed_area(vertices: List[Point]) -> float:
    n = len(vertices)
    s = 0.0
    for i in range(n):
        x1, y1 = vertices[i]
        x2, y2 = vertices[(i + 1) % n]
        s += x1 * y2 - x2 * y1
    return s / 2.0

def polygon_area(vertices: List[Point]) -> float:
    return abs(signed_area(vertices))

def is_ccw(vertices: List[Point]) -> bool:
    return signed_area(vertices) > 0

def ensure_ccw(vertices: List[Point]) -> List[Point]:
    if is_ccw(vertices):
        return list(vertices)
    return list(reversed(vertices))

def remove_collinear(vertices: List[Point]) -> List[Point]:
    n = len(vertices)
    if n < 3:
        return list(vertices)
    out: List[Point] = []
    for i in range(n):
        prev = vertices[(i - 1) % n]
        cur = vertices[i]
        nxt = vertices[(i + 1) % n]
        cross = (cur[0] - prev[0]) * (nxt[1] - prev[1]) - (cur[1] - prev[1]) * (nxt[0] - prev[0])
        if abs(cross) > EPS:
            out.append(cur)
    return out

def bounding_box(vertices: List[Point]) -> Tuple[float, float, float, float]:
    xs = [p[0] for p in vertices]
    ys = [p[1] for p in vertices]
    return (min(xs), min(ys), max(xs), max(ys))

def edge_midpoint(a: Point, b: Point) -> Point:
    return ((a[0] + b[0]) / 2.0, (a[1] + b[1]) / 2.0)
