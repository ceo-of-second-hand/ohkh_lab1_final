from __future__ import annotations
import argparse

def main() -> None:
    parser = argparse.ArgumentParser(description='Видимість ортогонального тюремного двору (vertex guards).')
    parser.add_argument('--benchmark', action='store_true', help='запустити перевірку ефективності (до 10^4 вершин)')
    parser.add_argument('--demo-video', action='store_true', help='покрокова демонстрація для відео (паузи на Enter між етапами)')
    parser.add_argument('--demo-example', type=str, default='examples/plus_shape.txt', help='який приклад показувати в демо (за замовчуванням plus-shape)')
    parser.add_argument('--file', type=str, default=None, help='проаналізувати полігон із файлу (без GUI)')
    parser.add_argument('--no-gui', action='store_true', help='не відкривати вікно; лише консольний вивід')
    args = parser.parse_args()
    if args.demo_video:
        from .demo_video import run_demo
        run_demo(example=args.demo_example)
        return
    if args.benchmark:
        from .benchmark import run_benchmark
        run_benchmark()
        return
    if args.file:
        from .app import load_polygon_from_file
        from .core import analyze
        verts = load_polygon_from_file(args.file)
        res = analyze(verts)
        print(res.summary())
        if res.ok:
            print('\nКоординати камер (після post-processing):')
            for c in res.final_cameras:
                print(f'  {c}')
        if args.no_gui:
            return
        from .app import OrthogonalGuardApp
        app = OrthogonalGuardApp()
        app.vertices = verts
        app.run()
        app.run_postprocessing()
        app.show()
        return
    from .app import run_app
    run_app()
if __name__ == '__main__':
    main()
