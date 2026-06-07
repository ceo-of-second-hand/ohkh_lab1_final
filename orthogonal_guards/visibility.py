from __future__ import annotations
from typing import Dict, List, Sequence, Set, Tuple
from shapely.geometry import LineString, Point as ShPoint, Polygon
from shapely.prepared import prep
from . import geometry as geom
Point = geom.Point

def is_visible(camera: Point, q: Point, polygon: Polygon) -> bool:
    if abs(camera[0] - q[0]) < geom.EPS and abs(camera[1] - q[1]) < geom.EPS:
        return True
    seg = LineString([camera, q])
    return polygon.covers(seg)

def generate_test_points(vertices: List[Point], polygon: Polygon, grid_step: float | None=None, max_points: int=4000, include_grid: bool=True) -> List[Point]:
    pts: List[Point] = []
    seen: Set[Tuple[float, float]] = set()

    def add(p: Point) -> None:
        key = (round(p[0], 6), round(p[1], 6))
        if key not in seen:
            seen.add(key)
            pts.append((float(p[0]), float(p[1])))
    for v in vertices:
        add(v)
    for a, b in geom.edges_from_vertices(vertices):
        add(geom.edge_midpoint(a, b))
    if include_grid:
        xmin, ymin, xmax, ymax = geom.bounding_box(vertices)
        width = xmax - xmin
        height = ymax - ymin
        if grid_step is None or grid_step <= 0:
            area = max(width * height, geom.EPS)
            grid_step = max((area / max(max_points, 1)) ** 0.5, geom.EPS)
        prepared = prep(polygon)
        x = xmin + grid_step / 2.0
        while x < xmax:
            y = ymin + grid_step / 2.0
            while y < ymax:
                sp = ShPoint(x, y)
                if prepared.contains(sp):
                    add((x, y))
                    if len(pts) >= max_points:
                        return pts
                y += grid_step
            x += grid_step
    return pts

def compute_visibility_map(candidate_vertices: Sequence[Point], test_points: Sequence[Point], polygon: Polygon) -> Dict[int, Set[int]]:
    prepared = prep(polygon)
    vis: Dict[int, Set[int]] = {}
    for i, c in enumerate(candidate_vertices):
        seen: Set[int] = set()
        for j, q in enumerate(test_points):
            if abs(c[0] - q[0]) < geom.EPS and abs(c[1] - q[1]) < geom.EPS:
                seen.add(j)
                continue
            if prepared.covers(LineString([c, q])):
                seen.add(j)
        vis[i] = seen
    return vis

def compute_visibility_for_cameras(camera_vertices: Sequence[Point], camera_indices: Sequence[int], test_points: Sequence[Point], polygon: Polygon) -> Dict[int, Set[int]]:
    prepared = prep(polygon)
    vis: Dict[int, Set[int]] = {}
    for ci in camera_indices:
        c = camera_vertices[ci]
        seen: Set[int] = set()
        for j, q in enumerate(test_points):
            if abs(c[0] - q[0]) < geom.EPS and abs(c[1] - q[1]) < geom.EPS:
                seen.add(j)
                continue
            if prepared.covers(LineString([c, q])):
                seen.add(j)
        vis[ci] = seen
    return vis

def coverage_status(camera_indices: Sequence[int], vis: Dict[int, Set[int]], num_test_points: int) -> Tuple[bool, Set[int]]:
    covered: Set[int] = set()
    for ci in camera_indices:
        covered |= vis.get(ci, set())
    uncovered = set(range(num_test_points)) - covered
    return (len(uncovered) == 0, uncovered)
