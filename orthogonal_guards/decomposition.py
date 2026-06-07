from __future__ import annotations
from dataclasses import dataclass, field
from typing import List, Optional, Tuple
from shapely.geometry import Point as ShPoint, Polygon as ShPolygon
from shapely.ops import unary_union
from . import geometry as geom
Point = geom.Point
Quad = Tuple[int, int, int, int]

def _cross(o: Point, a: Point, b: Point) -> float:
    return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])

def is_strictly_convex_quad(quad_pts: List[Point]) -> bool:
    signs = []
    for i in range(4):
        c = _cross(quad_pts[i], quad_pts[(i + 1) % 4], quad_pts[(i + 2) % 4])
        if abs(c) < geom.EPS:
            return False
        signs.append(c > 0)
    return all(signs) or not any(signs)

@dataclass
class Quadrilateralization:
    ok: bool
    quads: List[Quad] = field(default_factory=list)
    verts: List[Point] = field(default_factory=list)
    note: str = ''

def quadrilateralize(verts: List[Point], max_vertices: int=2000) -> Quadrilateralization:
    cverts = geom.remove_collinear(geom.ensure_ccw(verts))
    n = len(cverts)
    if n < 4:
        return Quadrilateralization(False, verts=cverts, note='замало вершин (<4)')
    if n % 2 != 0:
        return Quadrilateralization(False, verts=cverts, note=f'непарна кількість кутів n={n} (не строго ортогональний)')
    if n > max_vertices:
        return Quadrilateralization(False, verts=cverts, note=f'n={n} > {max_vertices}: quad-ear clipping вимкнено (квадратична складність)')
    poly = ShPolygon(cverts)
    idx = list(range(n))
    quads: List[Quad] = []
    guard = 0

    def valid_ear(i: int) -> Optional[Quad]:
        m = len(idx)
        a, b, c, d = (idx[(i - 1) % m], idx[i], idx[(i + 1) % m], idx[(i + 2) % m])
        if len({a, b, c, d}) < 4:
            return None
        qpts = [cverts[a], cverts[b], cverts[c], cverts[d]]
        if not is_strictly_convex_quad(qpts):
            return None
        qpoly = ShPolygon(qpts)
        if not qpoly.is_valid or qpoly.area < geom.EPS:
            return None
        if not poly.covers(qpoly):
            return None
        for k in idx:
            if k in (a, b, c, d):
                continue
            if qpoly.contains(ShPoint(cverts[k])):
                return None
        return (a, b, c, d)
    while len(idx) > 4:
        m = len(idx)
        chosen_pos: Optional[int] = None
        chosen_quad: Optional[Quad] = None
        for i in range(m):
            ear = valid_ear(i)
            if ear is not None:
                chosen_pos = i
                chosen_quad = ear
                break
        if chosen_quad is None:
            return Quadrilateralization(False, quads=quads, verts=cverts, note='не знайдено опуклого чотирикутного вуха (потрібні нелокальні діагоналі)')
        quads.append(chosen_quad)
        ib = chosen_pos
        ic = (chosen_pos + 1) % m
        for rem in sorted([ib, ic], reverse=True):
            idx.pop(rem)
        guard += 1
        if guard > n + 5:
            return Quadrilateralization(False, quads=quads, verts=cverts, note='перевищено ліміт кроків')
    if len(idx) == 4 and is_strictly_convex_quad([cverts[k] for k in idx]):
        quads.append((idx[0], idx[1], idx[2], idx[3]))
    else:
        return Quadrilateralization(False, quads=quads, verts=cverts, note='залишок не є опуклим чотирикутником')
    if not verify_partition(quads, cverts, poly):
        return Quadrilateralization(False, quads=quads, verts=cverts, note='верифікація розбиття не пройдена')
    return Quadrilateralization(True, quads=quads, verts=cverts, note='ok')

def verify_partition(quads: List[Quad], verts: List[Point], poly: ShPolygon) -> bool:
    if not quads:
        return False
    pieces = []
    for q in quads:
        pts = [verts[k] for k in q]
        if not is_strictly_convex_quad(pts):
            return False
        qpoly = ShPolygon(pts)
        if not qpoly.is_valid or qpoly.area < geom.EPS:
            return False
        if not poly.covers(qpoly.buffer(-1e-09)):
            if not poly.covers(qpoly):
                return False
        pieces.append(qpoly)
    union = unary_union(pieces)
    return abs(union.area - poly.area) < 1e-06
