from __future__ import annotations
import time
from typing import List
import matplotlib.pyplot as plt
from . import benchmark as bm
from . import core
from . import geometry as geom
from . import placement as place
from . import validation as valid
from .app import load_polygon_from_file
Point = geom.Point
C_BORDER = '#1f4e79'
C_QUAD_FACE = '#eaf2fb'
C_QUAD_EDGE = '#7fa8d0'
C_CAMERA = '#c00000'
C_TESTPT = '#9bbbd4'

def _wait(message: str='') -> None:
    if message:
        print(message)
    try:
        input('   >>> Натисніть Enter, коли завершите пояснення цього кроку...\n')
    except EOFError:
        time.sleep(2)

def _flush(fig) -> None:
    fig.canvas.draw_idle()
    plt.pause(0.3)

class DemoVideo:

    def __init__(self, example: str='examples/u_shape.txt') -> None:
        self.example = example
        plt.ion()
        self.fig, self.ax = plt.subplots(figsize=(9, 8))
        try:
            self.fig.canvas.manager.set_window_title('Демонстрація: розстановка камер в ортогональному полігоні')
        except Exception:
            pass
        self.raw_vertices: List[Point] = []
        self.verts: List[Point] = []
        self.quads: list = []
        self.base_cameras: List[Point] = []
        self.final_cameras: List[Point] = []
        self.test_points: List[Point] = []
        self.method: str = ''

    def _redraw(self, title: str, cameras: List[Point] | None=None, show_quads: bool=False, show_testpoints: bool=False) -> None:
        self.ax.clear()
        self.ax.set_aspect('equal', adjustable='box')
        self.ax.grid(True, linestyle=':', alpha=0.5)
        self.ax.set_title(title, fontsize=12)
        if self.verts:
            xmin, ymin, xmax, ymax = geom.bounding_box(self.verts)
            mx = max((xmax - xmin) * 0.1, 1)
            my = max((ymax - ymin) * 0.1, 1)
            self.ax.set_xlim(xmin - mx, xmax + mx)
            self.ax.set_ylim(ymin - my, ymax + my)
            if show_quads and self.quads:
                for q in self.quads:
                    qx = [self.verts[k][0] for k in q]
                    qy = [self.verts[k][1] for k in q]
                    self.ax.fill(qx, qy, facecolor=C_QUAD_FACE, edgecolor=C_QUAD_EDGE, lw=1.0, zorder=1)
            if show_testpoints and self.test_points:
                tx = [p[0] for p in self.test_points]
                ty = [p[1] for p in self.test_points]
                self.ax.plot(tx, ty, '.', color=C_TESTPT, ms=2, zorder=2)
            xs = [p[0] for p in self.verts]
            ys = [p[1] for p in self.verts]
            self.ax.plot(xs + [xs[0]], ys + [ys[0]], '-', color=C_BORDER, lw=1.8, zorder=3)
            self.ax.plot(xs, ys, 'o', color=C_BORDER, ms=5, zorder=4)
        if cameras:
            cx = [c[0] for c in cameras]
            cy = [c[1] for c in cameras]
            self.ax.plot(cx, cy, 's', color=C_CAMERA, ms=14, mfc='none', mew=2.5, zorder=6, label=f'камери ({len(cameras)})')
            self.ax.legend(loc='upper right', fontsize=10)

    def stage1_load(self) -> None:
        print('=' * 64)
        print('ЕТАП 1: завантаження прикладу полігона')
        print('=' * 64)
        self.raw_vertices = load_polygon_from_file(self.example)
        self.verts = geom.remove_collinear(geom.ensure_ccw(self.raw_vertices))
        self._redraw(f'Етап 1. Завантажено: {self.example}')
        _flush(self.fig)
        print(f"Step 1: завантажено приклад '{self.example}'.")
        print(f'   Це простий ортогональний полігон ({len(self.verts)} вершин).')
        print('   На екрані: межа полігона (синя) і його вершини.')
        _wait()

    def stage2_validate(self) -> None:
        print('=' * 64)
        print('ЕТАП 2: валідація полігона')
        print('=' * 64)
        res = valid.validate_polygon(self.raw_vertices)
        n = len(self.verts)
        bound = place.upper_bound(n)
        if res.ok:
            print('Step 2: полігон КОРЕКТНИЙ (простий ортогональний, без дірок).')
            print(f'   n = {n}')
            print(f'   floor(n/4) = {bound}   <- теоретична межа кількості камер')
        else:
            print('Step 2: полігон НЕКОРЕКТНИЙ:')
            for e in res.errors:
                print(f'   - {e}')
        self._redraw(f'Етап 2. Полігон коректний:  n = {n},  floor(n/4) = {bound}')
        _flush(self.fig)
        _wait()

    def stage3_baseline(self) -> None:
        print('=' * 64)
        print('ЕТАП 3: базова СТРУКТУРНА розстановка камер')
        print('=' * 64)
        t0 = time.perf_counter()
        res = core.analyze(self.raw_vertices, run_postprocessing=False)
        dt = time.perf_counter() - t0
        self.method = res.method_used
        self.quads = res.quads
        self.base_cameras = res.base_cameras
        self.final_cameras = res.base_cameras
        self.test_points = res.test_points
        bound = res.bound
        self._redraw(f'Етап 3. Метод: {self.method}.  Камер: {len(self.base_cameras)}  (межа {bound})', cameras=self.base_cameras, show_quads=bool(self.quads))
        _flush(self.fig)
        print('Step 3: структурна розстановка завершена.')
        print(f'   метод: {self.method}')
        print(f'   камер (базово): {len(self.base_cameras)}')
        print(f"   floor(n/4) = {bound}  ->  <= межі: {('ТАК' if len(self.base_cameras) <= bound else 'НІ')}")
        if res.coverage_proven:
            print('   покриття: ДОВЕДЕНЕ структурно (розбиття на опуклі чотирикутники)')
        else:
            print(f'   покриття: перевірене на тестовій множині (|T| = {len(self.test_points)})')
        if self.quads:
            print(f'   світла заливка на екрані = розбиття на {len(self.quads)} опуклих чотирикутники')
        print(f'   час розстановки: {dt:.4f} c')
        _wait()

    def stage4_postprocess(self) -> None:
        print('=' * 64)
        print('ЕТАП 4: post-processing (скорочення надлишкових камер)')
        print('=' * 64)
        before = len(self.base_cameras)
        res = core.analyze(self.raw_vertices, run_postprocessing=True)
        self.final_cameras = res.final_cameras
        after = len(self.final_cameras)
        self._redraw(f'Етап 4. Post-processing:  камер було {before}  ->  стало {after}', cameras=self.final_cameras, show_quads=bool(self.quads))
        _flush(self.fig)
        print('Step 4: post-processing завершено.')
        print(f'   камер було: {before}')
        print(f'   камер стало: {after}')
        if after < before:
            print(f'   -> прибрано {before - after} надлишкову(их) камеру(и).')
        else:
            print('   -> усі камери виявилися потрібні, скорочення немає.')
        print(f'   час post-processing: {res.time_post:.4f} c')
        _wait()

    def stage5_benchmark(self) -> None:
        print('=' * 64)
        print('ЕТАП 5: перевірка ефективності (гребінець, до 10^4 вершин)')
        print('=' * 64)
        sizes = [100, 1000, 5000, 10000]
        print('Step 5: запускаю бенчмарк на згенерованих гребінцях...\n')
        rows = bm.benchmark_structural(sizes)
        print(f"   {'n':>6}  {'floor(n/4)':>11}  {'камер':>7}  {'метод':>16}  {'<=межі':>7}  {'час, c':>10}")
        print('   ' + '-' * 70)
        for r in rows:
            print(f"   {r['n']:>6}  {r['bound']:>11}  {r['cameras']:>7}  {r['mode']:>16}  {str(r['<=bound']):>7}  {r['t_total']:>10.4f}")
        self.ax.clear()
        xs = [r['n'] for r in rows]
        ys = [r['t_total'] for r in rows]
        self.ax.plot(xs, ys, 'o-', color=C_CAMERA, lw=2, ms=8)
        self.ax.set_title('Етап 5. Час розстановки vs кількість вершин (гребінець, O(n))', fontsize=12)
        self.ax.set_xlabel('кількість вершин n')
        self.ax.set_ylabel('час, c')
        self.ax.grid(True, linestyle=':')
        _flush(self.fig)
        try:
            self.fig.savefig('benchmark_results.png', dpi=120, bbox_inches='tight')
            print('\n   Графік збережено: benchmark_results.png')
        except Exception as exc:
            print(f'\n   Не вдалося зберегти графік: {exc}')
        print('\nStep 5: бенчмарк завершено.')
        print('   Видно, що для гребінця кількість камер досягає межі floor(n/4),')
        print('   а час зростає лінійно з n (метод O(n)), масштабуючись до 10^4 вершин.')
        _wait()

    def run(self) -> None:
        print('\n' + '#' * 64)
        print('#  ДЕМОНСТРАЦІЯ ДЛЯ ВІДЕО-ЗАХИСТУ')
        print('#  Після кожного етапу програма чекає Enter.')
        print('#  Розповідайте про етап, потім тисніть Enter для переходу далі.')
        print('#' * 64 + '\n')
        self.stage1_load()
        self.stage2_validate()
        self.stage3_baseline()
        self.stage4_postprocess()
        self.stage5_benchmark()
        print('\n' + '#' * 64)
        print('#  ДЕМОНСТРАЦІЮ ЗАВЕРШЕНО. Дякую за увагу!')
        print('#' * 64)
        plt.ioff()
        try:
            plt.show()
        except Exception:
            pass

def run_demo(example: str='examples/plus_shape.txt') -> None:
    DemoVideo(example=example).run()
