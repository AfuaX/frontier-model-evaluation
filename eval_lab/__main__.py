import argparse
import json
import re
from pathlib import Path

from .runner import load_suite, run_suite, save_run


def read_json(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))


def main():
    parser = argparse.ArgumentParser(description='Frontier Model Evaluation Lab')
    commands = parser.add_subparsers(dest='command', required=True)
    run = commands.add_parser('run')
    run.add_argument('--model', required=True)
    run.add_argument('--registry', default='models/registry.json')
    run.add_argument('--suite', type=Path, default=Path('cases/suite.json'))
    run.add_argument('--out', type=Path, required=True)
    run.add_argument('--threads', type=int, default=4)
    run.add_argument('--max-tokens', type=int, default=40)
    dash = commands.add_parser('dashboard')
    dash.add_argument('--runs', type=Path, default=Path('runs'))
    dash.add_argument('--out', type=Path, default=Path('dashboard.html'))
    reg = commands.add_parser('regression')
    reg.add_argument('baseline')
    reg.add_argument('candidate')
    args = parser.parse_args()

    try:
        if args.command == 'run':
            if args.out.exists():
                raise ValueError('Output already exists; use a new path')
            if args.threads < 1 or args.max_tokens < 1:
                raise ValueError('threads and max-tokens must be positive')
            model = read_json(args.registry).get(args.model)
            if model is None:
                raise ValueError(f'Unknown model: {args.model}')
            if not isinstance(model.get('revision'), str) or not re.fullmatch(r'[0-9a-f]{40}', model['revision']):
                raise ValueError('Model revision must be a full Hugging Face commit SHA')
            if model.get('capability') not in {'text', 'vision'}:
                raise ValueError('Model capability must be text or vision')
            cases, images, digest = load_suite(args.suite, Path.cwd())

            from .backends import HFBackend

            backend = HFBackend(model, args.threads)
            record = run_suite(cases, images, digest, model, backend, args.max_tokens,
                               args.threads, progress=lambda line: print(line, flush=True))
            save_run(args.out, record)
        elif args.command == 'dashboard':
            from .dashboard import build_dashboard

            files = sorted(args.runs.glob('*.json'))
            if not files:
                raise ValueError(f'No run records in {args.runs}')
            build_dashboard([read_json(f) for f in files], args.out)
        else:
            from .regression import compare

            report = compare(read_json(args.baseline), read_json(args.candidate))
            print(json.dumps(report, indent=2))
            return int(any(report['counts'].get(x) for x in ('regression', 'coverage_change')))
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
