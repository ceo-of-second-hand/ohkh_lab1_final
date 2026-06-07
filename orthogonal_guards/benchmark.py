from __future__ import annotations
import time
from typing import List, Tuple
from . import core
from . import generation as gen
from . import placement as place

def benchmark_structural(sizes: List[int], seed: int=42) -> List[dict]:
    rows: List[dict] = []
    for n in sizes:
        t0 = time.perf_counter()
        verts = gen.random_comb_for_n(n, seed=seed)
        t_gen = time.perf_counter() - t0
        t0 = time.perf_counter()
        cams = place.comb_structural_cameras(verts)
        t_place = time.perf_counter() - t0
        real_n = len(verts)
        rows.append({'mode': 'comb-structural', 'n': real_n, 'bound': place.upper_bound(real_n), 'cameras': len(cams), '<=bound': len(cams) <= place.upper_bound(real_n), 't_generate': t_gen, 't_place': t_place, 't_total': t_gen + t_place})
    return rows

def benchmark_full(sizes: List[int], kind: str='staircase', seed_search: int=15) -> List[dict]:
    rows: List[dict] = []
    for n in sizes:
        chosen = None
        fallback = None
        for seed in range(max(1, seed_search)):
            if kind == 'staircase':
                verts = gen.staircase_for_n(n, seed=seed)
            elif kind == 'comb':
                verts = gen.random_comb_for_n(n, seed=seed)
            else:
                raise ValueError("kind має бути 'staircase' або 'comb'")
            t0 = time.perf_counter()
            res = core.analyze(verts, max_test_points=1200, run_postprocessing=True)
            t_total = time.perf_counter() - t0
            row = {'mode': f'full-{kind}', 'n': res.n, 'bound': res.bound, 'method': res.method_used, 'base': res.base_count, 'final': res.final_count, '<=bound': res.base_count <= res.bound, 'proven': res.coverage_proven, 't_struct': res.time_structural, 't_total': t_total}
            if fallback is None:
                fallback = row
            if res.method_used == 'kkk-quadrilateralization':
                chosen = row
                break
        rows.append(chosen if chosen is not None else fallback)
    return rows

def print_table(rows: List[dict], title: str) -> None:
    print('\n' + '=' * 70)
    print(title)
    print('=' * 70)
    if not rows:
        print('(порожньо)')
        return
    keys = list(rows[0].keys())
    header = '  '.join((f'{k:>16}' for k in keys))
    print(header)
    print('-' * len(header))
    for r in rows:
        line = []
        for k in keys:
            v = r[k]
            if isinstance(v, float):
                line.append(f'{v:16.4f}')
            else:
                line.append(f'{str(v):>16}')
        print('  '.join(line))

def save_plot(structural: List[dict], full: List[dict], path: str='benchmark_results.png') -> None:
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    fig, axes = plt.subplots(1, 2, figsize=(12, 5))
    if structural:
        xs = [r['n'] for r in structural]
        ys = [r['t_total'] for r in structural]
        axes[0].plot(xs, ys, 'o-', color='#c00000')
        axes[0].set_title('Структурна O(n) розстановка (гребінець, worst-case)')
        axes[0].set_xlabel('кількість вершин n')
        axes[0].set_ylabel('час, c')
        axes[0].grid(True, linestyle=':')
    if full:
        xs = [r['n'] for r in full]
        ys = [r['t_total'] for r in full]
        axes[1].plot(xs, ys, 's-', color='#1f4e79')
        axes[1].set_title('Повний структурний конвеєр (core.analyze)')
        axes[1].set_xlabel('кількість вершин n')
        axes[1].set_ylabel('час, c')
        axes[1].grid(True, linestyle=':')
    fig.tight_layout()
    fig.savefig(path, dpi=120)
    print(f'\nГрафік збережено: {path}')

def run_benchmark(structural_sizes: List[int] | None=None, full_sizes: List[int] | None=None, full_kind: str='staircase', make_plot: bool=True) -> Tuple[List[dict], List[dict]]:
    if structural_sizes is None:
        structural_sizes = [100, 1000, 5000, 10000]
    if full_sizes is None:
        full_sizes = [12, 20, 40]
    print('Бенчмарк ефективності розстановки камер')
    print(f'Структурні розміри (гребінець): {structural_sizes}')
    print(f'Повні розміри ({full_kind}): {full_sizes}')
    structural = benchmark_structural(structural_sizes)
    print_table(structural, 'РЕЖИМ 1: структурна O(n) розстановка (гребінець, до 10^4 вершин)')
    full = benchmark_full(full_sizes, kind=full_kind)
    print_table(full, f'РЕЖИМ 2: повний структурний конвеєр ({full_kind})')
    if make_plot:
        try:
            save_plot(structural, full)
        except Exception as exc:
            print(f'Не вдалося зберегти графік: {exc}')
    return (structural, full)
if __name__ == '__main__':
    run_benchmark()
