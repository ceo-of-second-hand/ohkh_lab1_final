from __future__ import annotations
from typing import Dict, List, Set
from .visibility import coverage_status

def postprocess_cameras(cameras: List[int], vis: Dict[int, Set[int]], num_test_points: int, max_passes: int=5) -> List[int]:
    current = list(cameras)
    for _ in range(max_passes):
        removed_something = False
        order = sorted(current, key=lambda c: len(vis.get(c, set())))
        for cam in order:
            if cam not in current:
                continue
            trial = [c for c in current if c != cam]
            fully_covered, _ = coverage_status(trial, vis, num_test_points)
            if fully_covered:
                current = trial
                removed_something = True
        if not removed_something:
            break
    return current
