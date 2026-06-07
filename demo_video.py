import sys
from orthogonal_guards.demo_video import run_demo
if __name__ == '__main__':
    example = sys.argv[1] if len(sys.argv) > 1 else 'examples/plus_shape.txt'
    run_demo(example=example)
