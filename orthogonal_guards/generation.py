from __future__ import annotations
import random
from typing import List, Tuple
from . import geometry as geom
Point = geom.Point

def generate_comb(teeth: int, tooth_height: int=6, base_height: int=1) -> List[Point]:
    if teeth < 1:
        raise ValueError('teeth має бути >= 1')
    b = base_height
    t_top = base_height + tooth_height
    width = 2 * teeth + 1
    verts: List[Point] = []
    verts.append((0, b))
    for i in range(teeth):
        x_left = 2 * i + 1
        x_right = 2 * i + 2
        verts.append((x_left, b))
        verts.append((x_left, t_top))
        verts.append((x_right, t_top))
        verts.append((x_right, b))
    verts.append((width, b))
    verts.append((width, 0))
    verts.append((0, 0))
    verts = geom.remove_collinear(verts)
    return geom.ensure_ccw(verts)

def generate_random_comb(teeth: int, min_tooth: int=3, max_tooth: int=10, base_height: int=1, seed: int | None=None) -> List[Point]:
    if teeth < 1:
        raise ValueError('teeth має бути >= 1')
    rng = random.Random(seed)
    b = base_height
    width = 2 * teeth + 1
    verts: List[Point] = []
    verts.append((0, b))
    for i in range(teeth):
        x_left = 2 * i + 1
        x_right = 2 * i + 2
        h = rng.randint(min_tooth, max_tooth)
        top = b + h
        verts.append((x_left, b))
        verts.append((x_left, top))
        verts.append((x_right, top))
        verts.append((x_right, b))
    verts.append((width, b))
    verts.append((width, 0))
    verts.append((0, 0))
    verts = geom.remove_collinear(verts)
    return geom.ensure_ccw(verts)

def generate_staircase(steps: int, min_height: int=1, max_height: int=12, seed: int | None=None) -> List[Point]:
    if steps < 2:
        raise ValueError('steps має бути >= 2')
    rng = random.Random(seed)
    heights: List[int] = []
    prev = None
    for _ in range(steps):
        h = rng.randint(min_height, max_height)
        if prev is not None and h == prev:
            h = h + 1 if h < max_height else h - 1
        heights.append(h)
        prev = h
    verts: List[Point] = []
    verts.append((0, 0))
    verts.append((steps, 0))
    for i in range(steps - 1, -1, -1):
        verts.append((i + 1, heights[i]))
        verts.append((i, heights[i]))
    verts = geom.remove_collinear(verts)
    return geom.ensure_ccw(verts)

def comb_for_n(n: int, **kwargs) -> List[Point]:
    teeth = max(1, round((n - 4) / 4))
    return generate_comb(teeth, **kwargs)

def random_comb_for_n(n: int, **kwargs) -> List[Point]:
    teeth = max(1, round((n - 4) / 4))
    return generate_random_comb(teeth, **kwargs)

def staircase_for_n(n: int, **kwargs) -> List[Point]:
    steps = max(2, round((n - 2) / 2))
    return generate_staircase(steps, **kwargs)
