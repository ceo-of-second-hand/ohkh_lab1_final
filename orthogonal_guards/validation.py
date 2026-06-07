from __future__ import annotations
from dataclasses import dataclass, field
from typing import List
from shapely.geometry import Polygon
from . import geometry as geom
Point = geom.Point

@dataclass
class ValidationResult:
    ok: bool
    errors: List[str] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)

    def __bool__(self) -> bool:
        return self.ok

def validate_polygon(vertices: List[Point]) -> ValidationResult:
    errors: List[str] = []
    warnings: List[str] = []
    n = len(vertices)
    if n < 4:
        errors.append(f'Замало вершин: n = {n}. Для ортогонального полігона потрібно n >= 4.')
        return ValidationResult(False, errors, warnings)
    if geom.has_degenerate_edge(vertices):
        errors.append('Є ребро нульової довжини: сусідні вершини збігаються.')
    if not geom.is_orthogonal(vertices):
        errors.append('Полігон не ортогональний: є ребро, яке не горизонтальне і не вертикальне.')
    if errors:
        return ValidationResult(False, errors, warnings)
    try:
        poly = Polygon(vertices)
    except Exception as exc:
        errors.append(f'Не вдалося побудувати полігон: {exc}')
        return ValidationResult(False, errors, warnings)
    if poly.area <= geom.EPS:
        errors.append('Площа полігона дорівнює нулю (вершини вироджені або колінеарні).')
    if not poly.is_valid:
        from shapely.validation import explain_validity
        errors.append(f'Полігон не простий (самоперетин): {explain_validity(poly)}')
    elif not poly.is_simple:
        errors.append('Полігон має самоперетин межі.')
    if len(poly.interiors) > 0:
        errors.append('Полігон містить внутрішні дірки — не підтримується.')
    if errors == [] and (not geom.is_ccw(vertices)):
        warnings.append('Обхід вершин за годинниковою стрілкою (CW); буде нормалізовано до CCW.')
    return ValidationResult(len(errors) == 0, errors, warnings)

def make_polygon(vertices: List[Point]) -> Polygon:
    return Polygon(geom.ensure_ccw(vertices))
