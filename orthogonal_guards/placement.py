from __future__ import annotations
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Sequence, Set, Tuple
from . import decomposition as dec
from . import geometry as geom
Point = geom.Point

def upper_bound(n: int) -> int:
    return n // 4

def four_color_quadrilateralization(quads: List[dec.Quad], n: int) -> Optional[List[int]]:
    if not quads:
        return None
    edge_to_quads: Dict[Tuple[int, int], List[int]] = defaultdict(list)
    for qi, q in enumerate(quads):
        for e in range(4):
            u, v = (q[e], q[(e + 1) % 4])
            edge_to_quads[min(u, v), max(u, v)].append(qi)
    adj: Dict[int, List[int]] = defaultdict(list)
    for _, qs in edge_to_quads.items():
        if len(qs) == 2:
            adj[qs[0]].append(qs[1])
            adj[qs[1]].append(qs[0])
    color = [-1] * n
    for k, vtx in enumerate(quads[0]):
        color[vtx] = k
    seen = [False] * len(quads)
    seen[0] = True
    stack = [0]
    while stack:
        u = stack.pop()
        for w in adj[u]:
            if seen[w]:
                continue
            seen[w] = True
            q = quads[w]
            used = {color[v] for v in q if color[v] != -1}
            missing = [c for c in range(4) if c not in used]
            uncolored = [v for v in q if color[v] == -1]
            for v, c in zip(uncolored, missing):
                color[v] = c
            stack.append(w)
    for q in quads:
        if len({color[v] for v in q}) != 4:
            return None
    return color

def smallest_color_class(color: List[int]) -> List[int]:
    counts = Counter((c for c in color if c != -1))
    if not counts:
        return []
    best_color = min(counts, key=lambda c: counts[c])
    return [i for i, c in enumerate(color) if c == best_color]

@dataclass
class StructuralResult:
    camera_indices: Optional[List[int]]
    verts: List[Point] = field(default_factory=list)
    method: str = ''
    quads: List[dec.Quad] = field(default_factory=list)
    note: str = ''

def place_cameras_structural(vertices: List[Point]) -> StructuralResult:
    cverts = geom.remove_collinear(geom.ensure_ccw(vertices))
    qr = dec.quadrilateralize(cverts)
    if qr.ok:
        color = four_color_quadrilateralization(qr.quads, len(qr.verts))
        if color is not None:
            cams = smallest_color_class(color)
            return StructuralResult(camera_indices=cams, verts=qr.verts, method='kkk-quadrilateralization', quads=qr.quads, note='ok')
    return StructuralResult(camera_indices=None, verts=cverts, method='', note=qr.note or 'квадрилатералізація не вдалася')

def comb_structural_cameras(vertices: List[Point]) -> List[Point]:
    n = len(vertices)
    up_edges: List[Tuple[float, Point]] = []
    for i in range(n):
        cur = vertices[i]
        nxt = vertices[(i + 1) % n]
        if abs(nxt[0] - cur[0]) < 1e-06 and nxt[1] > cur[1] + 1e-06:
            up_edges.append((round(cur[1], 6), cur))
    if not up_edges:
        return []
    level_counts = Counter((y for y, _ in up_edges))
    base_top = level_counts.most_common(1)[0][0]
    return [v for y, v in up_edges if abs(y - base_top) < 1e-06]

def comb_structural_indices(verts: List[Point]) -> List[int]:
    cams = comb_structural_cameras(verts)
    coord_to_idx = {(round(p[0], 6), round(p[1], 6)): i for i, p in enumerate(verts)}
    out: List[int] = []
    for c in cams:
        key = (round(c[0], 6), round(c[1], 6))
        if key in coord_to_idx:
            out.append(coord_to_idx[key])
    return out

def greedy_placement(vis: Dict[int, Set[int]], num_test_points: int, candidate_indices: Sequence[int] | None=None) -> List[int]:
    if candidate_indices is None:
        candidate_indices = list(vis.keys())
    uncovered: Set[int] = set(range(num_test_points))
    chosen: List[int] = []
    candidates = list(candidate_indices)
    while uncovered:
        best_idx = -1
        best_gain = -1
        for ci in candidates:
            gain = len(vis[ci] & uncovered)
            if gain > best_gain:
                best_gain = gain
                best_idx = ci
        if best_idx == -1 or best_gain == 0:
            break
        chosen.append(best_idx)
        uncovered -= vis[best_idx]
        candidates.remove(best_idx)
    return chosen
