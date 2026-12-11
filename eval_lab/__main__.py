import argparse
import json
from pathlib import Path

from .runner import load_suite, run_suite, save_run


def read(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))


def main():
    p = argparse.ArgumentParser(description='Frontier Model Evaluation Lab')
    sub = p.add_subparsers(dest='command', required=True)
    run = sub.add_parser('run')
    run.add_argument('--model', required=True)
    run.add_argument('--registry', default='models/registry.json')
    run.add_argument('--suite', default='cases/suite.json')
    run.add_argument('--out', type=Path, required=True)
    run.add_argument('--threads', type=int, default=4)
    run.add_argument('--max-tokens', type=int, default=40)
    dash = sub.add_parser('dashboard')
    dash.add_argument('--runs', type=Path, default=Path('runs'))
    dash.add_argument('--out', type=Path, default=Path('dashboard.html'))
    reg = sub.add_parser('regression')
    reg.add_argument('baseline')
    reg.add_argument('candidate')
    args = p.parse_args()
    if args.command == 'run':
        from .backends import HFBackend
        if args.out.exists():
            p.error('Output already exists; use a new path')
        if args.threads < 1 or args.max_tokens < 1:
            p.error('threads and max-tokens must be positive')
        model = read(args.registry).get(args.model)
        if not model:
            p.error(f'Unknown model: {args.model}')
        cases, images, digest = load_suite(Path(args.suite), Path.cwd())
        backend = HFBackend(model, args.threads)
        try:
            record = run_suite(cases, images, digest, model, backend, args.max_tokens,
                               args.threads, progress=lambda line: print(line, flush=True))
            save_run(args.out, record)
        except (ValueError, FileExistsError) as exc:
            p.error(str(exc))
    elif args.command == 'dashboard':
        from .dashboard import build_dashboard
        build_dashboard([read(f) for f in sorted(args.runs.glob('*.json'))], args.out)
    else:
        from .regression import compare
        try:
            report = compare(read(args.baseline), read(args.candidate))
        except ValueError as exc:
            p.error(str(exc))
        print(json.dumps(report, indent=2))
        return int(any(report['counts'].get(x) for x in ('regression', 'coverage_change')))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
