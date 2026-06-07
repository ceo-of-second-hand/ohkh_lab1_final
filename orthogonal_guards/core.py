from __future__ import annotations
import time
from dataclasses import dataclass, field
from typing import Dict, List, Set
from . import geometry as geom
from . import placement as place
from . import postprocess as post
from . import validation as valid
from . import visibility as vis
Point = geom.Point

@dataclass
class AnalysisResult:
    ok: bool
    errors: List[str] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)
    n: int = 0
    bound: int = 0
    method_used: str = ''
    quads: list = field(default_factory=list)
    test_points: List[Point] = field(default_factory=list)
    base_cameras: List[Point] = field(default_factory=list)
    final_cameras: List[Point] = field(default_factory=list)
    base_count: int = 0
    final_count: int = 0
    coverage_proven: bool = False
    fully_covered_testpoints: bool = False
    uncovered_points: List[Point] = field(default_factory=list)
    time_structural: float = 0.0
    time_visibility: float = 0.0
    time_base: float = 0.0
    time_post: float = 0.0

    def summary(self) -> str:
        if not self.ok:
            return 'Полігон некоректний:\n  - ' + '\n  - '.join(self.errors)
        lines = [f'Вершин n = {self.n}', f'Межа floor(n/4) = {self.bound}', f'Метод розстановки: {self.method_used}', f'Камер (базово) = {self.base_count}', f'Камер (після post-processing) = {self.final_count}', f"<= floor(n/4): {('так' if self.base_count <= self.bound else 'НІ')}"]
        if self.coverage_proven:
            lines.append('Покриття: ДОВЕДЕНЕ структурно (розбиття на опуклі чотирикутники)')
        else:
            lines.append(f"Покриття (дискретна перевірка |T|={len(self.test_points)}): {('повне' if self.fully_covered_testpoints else 'НЕ повне')}")
        lines += [f'Час структурної розстановки = {self.time_structural:.4f} c']
        if self.time_visibility:
            lines.append(f'Час карти видимості = {self.time_visibility:.4f} c')
        if self.time_post:
            lines.append(f'Час post-processing = {self.time_post:.4f} c')
        return '\n'.join(lines)

def analyze(vertices: List[Point], grid_step: float | None=None, max_test_points: int=3000, include_grid: bool=True, run_postprocessing: bool=True, allow_greedy_fallback: bool=True) -> AnalysisResult:
    res = AnalysisResult(ok=True)
    v = valid.validate_polygon(vertices)
    res.errors = v.errors
    res.warnings = v.warnings
    if not v.ok:
        res.ok = False
        return res
    t0 = time.perf_counter()
    sr = place.place_cameras_structural(vertices)
    res.time_structural = time.perf_counter() - t0
    verts = sr.verts
    res.n = len(verts)
    res.bound = place.upper_bound(res.n)
    polygon = valid.make_polygon(verts)
    base_idx: List[int]
    if sr.camera_indices is not None:
        base_idx = sr.camera_indices
        res.method_used = sr.method
        res.quads = sr.quads
        res.coverage_proven = True
    else:
        res.test_points = vis.generate_test_points(verts, polygon, grid_step=grid_step, max_points=max_test_points, include_grid=include_grid)
        num_t = len(res.test_points)
        comb_idx = place.comb_structural_indices(verts)
        accepted = False
        if comb_idx and len(comb_idx) <= res.bound:
            vmap_comb = vis.compute_visibility_for_cameras(verts, comb_idx, res.test_points, polygon)
            covered, _ = vis.coverage_status(comb_idx, vmap_comb, num_t)
            if covered:
                base_idx = comb_idx
                res.method_used = 'comb-structural'
                accepted = True
        if not accepted:
            if not allow_greedy_fallback:
                res.ok = False
                res.errors.append(f'Структурний метод не застосовний ({sr.note}), а fallback вимкнено.')
                return res
            res.method_used = 'greedy-fallback'
            t0 = time.perf_counter()
            vmap_full = vis.compute_visibility_map(verts, res.test_points, polygon)
            res.time_visibility += time.perf_counter() - t0
            t0 = time.perf_counter()
            base_idx = place.greedy_placement(vmap_full, num_t)
            res.time_base = time.perf_counter() - t0
    res.base_cameras = [verts[i] for i in base_idx]
    res.base_count = len(base_idx)
    if not res.test_points:
        res.test_points = vis.generate_test_points(verts, polygon, grid_step=grid_step, max_points=max_test_points, include_grid=include_grid)
    num_t = len(res.test_points)
    t0 = time.perf_counter()
    vmap = vis.compute_visibility_for_cameras(verts, base_idx, res.test_points, polygon)
    res.time_visibility += time.perf_counter() - t0
    final_idx = list(base_idx)
    if run_postprocessing:
        t0 = time.perf_counter()
        final_idx = post.postprocess_cameras(base_idx, vmap, num_t)
        res.time_post = time.perf_counter() - t0
    res.final_cameras = [verts[i] for i in final_idx]
    res.final_count = len(final_idx)
    vmap_final = {i: vmap[i] for i in final_idx if i in vmap}
    covered, uncovered = vis.coverage_status(final_idx, vmap_final, num_t)
    res.fully_covered_testpoints = covered
    res.uncovered_points = [res.test_points[j] for j in uncovered]
    return res
