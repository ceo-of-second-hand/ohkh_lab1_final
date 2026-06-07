from __future__ import annotations
import time
from typing import Dict, List, Optional, Set
import matplotlib.pyplot as plt
from matplotlib.widgets import Button, CheckButtons, RadioButtons, TextBox
from . import generation as gen
from . import geometry as geom
from . import placement as place
from . import postprocess as post
from . import validation as valid
from . import visibility as vis
Point = geom.Point

class OrthogonalGuardApp:

    def __init__(self) -> None:
        self.vertices: List[Point] = []
        self.snap_to_int: bool = True
        self.test_points: List[Point] = []
        self.vmap: Dict[int, Set[int]] = {}
        self.base_idx: List[int] = []
        self.final_idx: List[int] = []
        self.uncovered: Set[int] = set()
        self.have_solution: bool = False
        self.method: str = ''
        self.quads: list = []
        self.coverage_proven: bool = False
        self.show_test_points: bool = False
        self.show_visibility: bool = False
        self.show_quads: bool = True
        self.fig = plt.figure(figsize=(13, 8))
        self.fig.canvas.manager.set_window_title('Видимість ортогонального тюремного двору — vertex guards')
        self.ax = self.fig.add_axes([0.05, 0.3, 0.62, 0.65])
        self.ax.set_title('Клікайте, щоб додати вершини полігона (у порядку обходу)')
        self.ax.set_aspect('equal', adjustable='box')
        self.ax.grid(True, linestyle=':', alpha=0.5)
        self.ax.set_xlim(0, 20)
        self.ax.set_ylim(0, 20)
        self.ax_info = self.fig.add_axes([0.7, 0.3, 0.28, 0.65])
        self.ax_info.axis('off')
        self._info_text = self.ax_info.text(0.0, 1.0, '', va='top', ha='left', family='monospace', fontsize=9)
        self._build_widgets()
        self._connect()
        self._set_info('Готово. Додайте вершини кліком або згенеруйте полігон.')
        self.redraw()

    def _build_widgets(self) -> None:
        self.btn_clear = Button(self.fig.add_axes([0.05, 0.2, 0.12, 0.06]), 'Очистити')
        self.btn_validate = Button(self.fig.add_axes([0.18, 0.2, 0.12, 0.06]), 'Перевірити')
        self.btn_run = Button(self.fig.add_axes([0.31, 0.2, 0.12, 0.06]), 'Запустити')
        self.btn_post = Button(self.fig.add_axes([0.44, 0.2, 0.15, 0.06]), 'Post-processing')
        self.btn_clear.on_clicked(self.clear)
        self.btn_validate.on_clicked(self.validate)
        self.btn_run.on_clicked(self.run)
        self.btn_post.on_clicked(self.run_postprocessing)
        self.fig.text(0.05, 0.145, 'Генерація полігона:', fontsize=9, weight='bold')
        self.radio = RadioButtons(self.fig.add_axes([0.05, 0.02, 0.16, 0.11]), ('гребінець', 'вип. гребінець', 'сходинка'), active=0)
        self.fig.text(0.235, 0.1, 'n (вершин):', fontsize=9)
        self.txt_n = TextBox(self.fig.add_axes([0.235, 0.05, 0.1, 0.05]), '', initial='40')
        self.btn_generate = Button(self.fig.add_axes([0.35, 0.05, 0.12, 0.06]), 'Згенерувати')
        self.btn_generate.on_clicked(self.generate)
        self.fig.text(0.49, 0.1, 'Файл полігона:', fontsize=9)
        self.txt_file = TextBox(self.fig.add_axes([0.49, 0.05, 0.18, 0.05]), '', initial='examples/L_shape.txt')
        self.btn_load = Button(self.fig.add_axes([0.68, 0.05, 0.1, 0.06]), 'Завантажити')
        self.btn_load.on_clicked(self.load_file)
        self.check = CheckButtons(self.fig.add_axes([0.7, 0.12, 0.28, 0.14]), ['тестові точки', 'лінії видимості', 'розбиття (чотирикутники)'], [self.show_test_points, self.show_visibility, self.show_quads])
        self.check.on_clicked(self._on_check)

    def _connect(self) -> None:
        self.fig.canvas.mpl_connect('button_press_event', self.on_click)

    def on_click(self, event) -> None:
        if event.inaxes is not self.ax:
            return
        if self.fig.canvas.toolbar is not None and getattr(self.fig.canvas.toolbar, 'mode', ''):
            return
        if event.xdata is None or event.ydata is None:
            return
        x, y = (event.xdata, event.ydata)
        if self.snap_to_int:
            x, y = (round(x), round(y))
        self.vertices.append((float(x), float(y)))
        self.have_solution = False
        self._set_info(f'Додано вершину ({x:g}, {y:g}). Усього: {len(self.vertices)}.')
        self.redraw()

    def clear(self, _event=None) -> None:
        self.vertices = []
        self._reset_solution()
        self._set_info('Полотно очищено.')
        self.redraw()

    def validate(self, _event=None) -> None:
        if len(self.vertices) < 3:
            self._set_info('Замало вершин для перевірки.')
            return
        res = valid.validate_polygon(self.vertices)
        if res.ok:
            n = len(geom.ensure_ccw(self.vertices))
            msg = ['Полігон КОРЕКТНИЙ.', f'n = {n}', f'floor(n/4) = {place.upper_bound(n)}']
            if res.warnings:
                msg.append('Попередження:')
                msg += [f'  - {w}' for w in res.warnings]
        else:
            msg = ['Полігон НЕКОРЕКТНИЙ:'] + [f'  - {e}' for e in res.errors]
        self._set_info('\n'.join(msg))
        self.redraw()

    def run(self, _event=None) -> None:
        res = valid.validate_polygon(self.vertices)
        if not res.ok:
            self._set_info('Неможливо запустити:\n' + '\n'.join((f'  - {e}' for e in res.errors)))
            return
        t0 = time.perf_counter()
        sr = place.place_cameras_structural(self.vertices)
        t_struct = time.perf_counter() - t0
        verts = sr.verts
        self.vertices = verts
        polygon = valid.make_polygon(verts)
        n = len(verts)
        self.test_points = vis.generate_test_points(verts, polygon, max_points=2500)
        num_t = len(self.test_points)
        self.quads = sr.quads
        self.coverage_proven = sr.method == 'kkk-quadrilateralization'
        t_fallback = 0.0
        if sr.camera_indices is not None:
            self.base_idx = sr.camera_indices
            self.method = sr.method
        else:
            comb_idx = place.comb_structural_indices(verts)
            accepted = False
            if comb_idx and len(comb_idx) <= place.upper_bound(n):
                vmap_comb = vis.compute_visibility_for_cameras(verts, comb_idx, self.test_points, polygon)
                covered_c, _ = vis.coverage_status(comb_idx, vmap_comb, num_t)
                if covered_c:
                    self.base_idx = comb_idx
                    self.method = 'comb-structural'
                    accepted = True
            if not accepted:
                self.method = 'greedy-fallback'
                t0 = time.perf_counter()
                vmap_full = vis.compute_visibility_map(verts, self.test_points, polygon)
                self.base_idx = place.greedy_placement(vmap_full, num_t)
                t_fallback = time.perf_counter() - t0
        self.vmap = vis.compute_visibility_for_cameras(verts, self.base_idx, self.test_points, polygon)
        self.final_idx = list(self.base_idx)
        covered, uncovered = vis.coverage_status(self.final_idx, self.vmap, num_t)
        self.uncovered = uncovered
        self.have_solution = True
        cov_line = 'ДОВЕДЕНЕ структурно (розбиття)' if self.coverage_proven else f"дискретно |T|={num_t}: {('повне' if covered else 'НЕ повне')}"
        info = ['БАЗОВА РОЗСТАНОВКА', f'метод: {self.method}', f'n = {n}', f'floor(n/4) = {place.upper_bound(n)}', f'камер (базово) = {len(self.base_idx)}', f"<= floor(n/4): {('так' if len(self.base_idx) <= place.upper_bound(n) else 'НІ')}", f'покриття: {cov_line}', f'час структурної розстановки = {t_struct:.4f} c']
        if t_fallback:
            info.append(f'час greedy-fallback = {t_fallback:.4f} c')
        info += ['', 'Натисніть Post-processing для скорочення.']
        self._set_info('\n'.join(info))
        self.redraw()

    def run_postprocessing(self, _event=None) -> None:
        if not self.have_solution or not self.base_idx:
            self._set_info("Спочатку натисніть 'Запустити'.")
            return
        num_t = len(self.test_points)
        t0 = time.perf_counter()
        self.final_idx = post.postprocess_cameras(self.base_idx, self.vmap, num_t)
        t_post = time.perf_counter() - t0
        covered, uncovered = vis.coverage_status(self.final_idx, self.vmap, num_t)
        self.uncovered = uncovered
        n = len(self.vertices)
        self._set_info('\n'.join(['ПІСЛЯ POST-PROCESSING', f'метод базового: {self.method}', f'n = {n}', f'floor(n/4) = {place.upper_bound(n)}', f'камер було = {len(self.base_idx)}', f'камер стало = {len(self.final_idx)}', f"повне покриття (дискретно): {('так' if covered else 'НІ')}", f'час post-processing = {t_post:.4f} c']))
        self.redraw()

    def generate(self, _event=None) -> None:
        try:
            n = int(self.txt_n.text.strip())
        except ValueError:
            self._set_info('Некоректне значення n.')
            return
        kind = self.radio.value_selected
        try:
            if kind == 'гребінець':
                self.vertices = gen.comb_for_n(n)
            elif kind == 'вип. гребінець':
                self.vertices = gen.random_comb_for_n(n, seed=None)
            else:
                self.vertices = gen.staircase_for_n(n, seed=None)
        except ValueError as exc:
            self._set_info(f'Помилка генерації: {exc}')
            return
        self._reset_solution()
        self._autoscale()
        self._set_info(f"Згенеровано '{kind}', n = {len(self.vertices)} (floor(n/4) = {place.upper_bound(len(self.vertices))}).\nНатисніть 'Запустити'.")
        self.redraw()

    def load_file(self, _event=None) -> None:
        path = self.txt_file.text.strip()
        try:
            verts = load_polygon_from_file(path)
        except Exception as exc:
            self._set_info(f"Не вдалося завантажити '{path}': {exc}")
            return
        self.vertices = verts
        self._reset_solution()
        self._autoscale()
        self._set_info(f"Завантажено '{path}', вершин: {len(verts)}.")
        self.redraw()

    def _on_check(self, label: str) -> None:
        if label == 'тестові точки':
            self.show_test_points = not self.show_test_points
        elif label == 'лінії видимості':
            self.show_visibility = not self.show_visibility
        elif label == 'розбиття (чотирикутники)':
            self.show_quads = not self.show_quads
        self.redraw()

    def _reset_solution(self) -> None:
        self.test_points = []
        self.vmap = {}
        self.base_idx = []
        self.final_idx = []
        self.uncovered = set()
        self.have_solution = False
        self.method = ''
        self.quads = []
        self.coverage_proven = False

    def _autoscale(self) -> None:
        if not self.vertices:
            self.ax.set_xlim(0, 20)
            self.ax.set_ylim(0, 20)
            return
        xmin, ymin, xmax, ymax = geom.bounding_box(self.vertices)
        mx = max((xmax - xmin) * 0.08, 1)
        my = max((ymax - ymin) * 0.08, 1)
        self.ax.set_xlim(xmin - mx, xmax + mx)
        self.ax.set_ylim(ymin - my, ymax + my)

    def _set_info(self, text: str) -> None:
        self._info_text.set_text(text)

    def redraw(self) -> None:
        self.ax.clear()
        self.ax.set_aspect('equal', adjustable='box')
        self.ax.grid(True, linestyle=':', alpha=0.5)
        self.ax.set_title('Клікайте, щоб додати вершини полігона (у порядку обходу)')
        self._autoscale()
        if self.vertices:
            xs = [p[0] for p in self.vertices]
            ys = [p[1] for p in self.vertices]
            if self.show_quads and self.have_solution and self.quads:
                for q in self.quads:
                    qx = [self.vertices[k][0] for k in q]
                    qy = [self.vertices[k][1] for k in q]
                    self.ax.fill(qx, qy, facecolor='#eaf2fb', edgecolor='#7fa8d0', lw=0.8, zorder=1)
            self.ax.plot(xs + [xs[0]], ys + [ys[0]], '-', color='#1f4e79', lw=1.6, zorder=3)
            self.ax.plot(xs, ys, 'o', color='#1f4e79', ms=4, zorder=4)
        if self.show_test_points and self.test_points:
            tx = [p[0] for p in self.test_points]
            ty = [p[1] for p in self.test_points]
            self.ax.plot(tx, ty, '.', color='#9bbbd4', ms=2, zorder=1, label='тестові точки')
        cams_idx = self.final_idx if self.final_idx else self.base_idx
        if self.show_visibility and self.have_solution and cams_idx:
            for ci in cams_idx:
                cam = self.vertices[ci]
                for j in self.vmap.get(ci, set()):
                    q = self.test_points[j]
                    self.ax.plot([cam[0], q[0]], [cam[1], q[1]], '-', color='#cfe3b8', lw=0.4, alpha=0.5, zorder=2)
        if self.have_solution and self.uncovered:
            ux = [self.test_points[j][0] for j in self.uncovered]
            uy = [self.test_points[j][1] for j in self.uncovered]
            self.ax.plot(ux, uy, 'x', color='red', ms=5, zorder=5, label='непокриті')
        if self.have_solution and cams_idx:
            cx = [self.vertices[i][0] for i in cams_idx]
            cy = [self.vertices[i][1] for i in cams_idx]
            self.ax.plot(cx, cy, 's', color='#c00000', ms=10, mfc='none', mew=2, zorder=6, label='камери')
        if self.ax.get_legend_handles_labels()[1]:
            self.ax.legend(loc='upper right', fontsize=8)
        self.fig.canvas.draw_idle()

    def show(self) -> None:
        plt.show()

def load_polygon_from_file(path: str) -> List[Point]:
    verts: List[Point] = []
    with open(path, 'r', encoding='utf-8') as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith('#'):
                continue
            line = line.replace(',', ' ')
            parts = line.split()
            if len(parts) < 2:
                continue
            verts.append((float(parts[0]), float(parts[1])))
    if len(verts) < 3:
        raise ValueError('у файлі замало вершин')
    return verts

def run_app() -> None:
    app = OrthogonalGuardApp()
    app.show()
