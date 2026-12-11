"""Render a self-contained HTML report from recorded runs."""

from __future__ import annotations

import base64
import html
import json
from collections import Counter, defaultdict
from hashlib import sha256
from pathlib import Path


STATUS = {'pass', 'fail', 'error', 'skip', 'pending'}
REPO = Path(__file__).resolve().parents[1]
IMAGE_LIMIT = 2_000_000
DOMAIN_LABELS = {'text': 'English text', 'vision': 'Vision', 'ak': 'Asante Twi', 'gaa': 'Ga', 'other': 'Unclassified'}
CATEGORIES = {
    'behavior': 'User pressure', 'context': 'Context retention', 'hallucination': 'Grounded answers',
    'instruction': 'Instruction following', 'multilingual': 'Localization', 'reasoning': 'Reasoning', 'vision': 'Visual tasks',
}


CSS = """
:root {
  color-scheme: light dark;
  --bg: light-dark(#fafbfc,#151a20); --paper: light-dark(#fff,#1d242d);
  --ink: light-dark(#18232f,#edf1f5); --muted: light-dark(#475566,#bfcbda);
  --line: light-dark(#cbd3db,#4b5664); --accent: light-dark(#175a81,#a1d6ff);
  --pass: light-dark(#135840,#a5e6b8); --fail: light-dark(#8b2731,#ffb8bf);
}
* { box-sizing: border-box; }
body { margin: 0; background: var(--bg); color: var(--ink); font: 1rem/1.55 system-ui,sans-serif; }
a { color: var(--accent); }
.wrap { max-width: 72rem; margin: auto; padding-inline: clamp(1rem,4vw,3rem); }
header { padding-block: 1.7rem 1.2rem; border-bottom: 1px solid var(--line); }
h1 { font-size: clamp(1.7rem,4vw,2.45rem); line-height: 1.15; margin: 0 0 .45rem; }
h2 { font-size: 1.4rem; line-height: 1.2; margin: 0 0 .4rem; }
h3 { font-size: 1rem; margin: 0 0 .2rem; overflow-wrap: anywhere; }
h4 { font-size: .9rem; margin: .6rem 0 .15rem; }
p { margin: .4rem 0 .85rem; }
nav { display: flex; gap: .45rem 1rem; flex-wrap: wrap; }
main { padding-bottom: 2rem; }
section { margin-top: 1.9rem; }
.muted,.meta { color: var(--muted); }
.meta { font-size: .85rem; }
.notice { border-left: 3px solid var(--accent); padding: .55rem .8rem; background: var(--paper); }
.cards { display: grid; grid-template-columns: repeat(auto-fit,minmax(min(100%,21rem),1fr)); gap: .75rem; }
.card,.record,.provenance details { min-width: 0; background: var(--paper); border: 1px solid var(--line); border-radius: 5px; }
.card { padding: .85rem; }
.score { margin: .35rem 0 .05rem; font-size: 1.2rem; font-weight: 700; }
progress { display: block; width: 100%; height: .6rem; margin: .35rem 0; accent-color: var(--accent); }
.breakdown { width: 100%; border-collapse: collapse; margin-top: .65rem; font-size: .83rem; }
.breakdown th,.breakdown td { text-align: left; border-top: 1px solid var(--line); padding: .4rem .26rem; overflow-wrap: anywhere; }
.breakdown thead th { color: var(--muted); font-size: .77rem; }
.filters { display: flex; flex-wrap: wrap; gap: .7rem; margin: .8rem 0; }
.filters label { display: grid; grid-template-columns: minmax(0,1fr); gap: .2rem; flex: 1 1 9rem; min-width: 0; font-size: .86rem; }
select { width: 100%; min-width: 0; background: var(--paper); color: var(--ink); font: inherit; padding: .4rem; border: 1px solid var(--line); }
.evidence,.provenance { display: grid; gap: .4rem; }
summary { cursor: pointer; padding: .6rem .75rem; overflow-wrap: anywhere; }
.record[open]>summary { border-bottom: 1px solid var(--line); }
.record-body { padding: .5rem .75rem; }
pre { background: var(--bg); border: 1px solid var(--line); font: .83rem/1.5 ui-monospace,monospace; padding: .55rem; white-space: pre-wrap; overflow-wrap: anywhere; margin: .25rem 0 .55rem; }
.chip { display: inline-block; min-width: 4.7rem; padding-right: .4rem; font-size: .79rem; font-weight: 700; text-transform: capitalize; }
.chip.pass { color: var(--pass); } .chip.fail,.chip.error { color: var(--fail); }
.case-model { color: var(--muted); font-size: .83rem; margin-left: .5rem; }
.record img { display: block; max-width: 100%; max-height: 26rem; object-fit: contain; border: 1px solid var(--line); }
.provenance pre { margin: 0 .6rem .6rem; }
:focus-visible { outline: 2px solid var(--accent); outline-offset: 2px; }
[hidden] { display: none !important; }
"""


JS = """
const form=document.querySelector('#filters');
const rows=[...document.querySelectorAll('.record')];
const matchCount=document.querySelector('#filter-count');
if(form){
  form.hidden=false;
  function filter(){
    const status=form.elements.status.value;
    const model=form.elements.model.value;
    const domain=form.elements.domain.value;
    let visible=0;
    for(const row of rows){
      const matchesStatus=status==='all'||status===row.dataset.status||
        (status==='issues'&&['fail','error'].includes(row.dataset.status));
      row.hidden=!(matchesStatus&&(model==='all'||model===row.dataset.model)&&
        (domain==='all'||domain===row.dataset.domain));
      if(!row.hidden) visible++;
    }
    matchCount.textContent=visible===1?'1 case':`${visible} cases`;
  }
  form.addEventListener('change',filter);
  filter();
}
"""


def _esc(value: object) -> str:
    return html.escape(str(value), quote=True)


def _display(value: object) -> str:
    if value is None:
        return 'Not recorded.'
    if isinstance(value, str):
        return value if value else '(empty string)'
    return json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True)


def _pre(value: object) -> str:
    return f'<pre>{_esc(_display(value))}</pre>'


def _domain(row: dict) -> str:
    language = row.get('language')
    modality = row.get('modality')
    if language == 'en' and modality in ('image', 'text'):
        return 'vision' if modality == 'image' else 'text'
    return language if language in ('ak', 'gaa') and modality == 'text' else 'other'


def _status(row: dict) -> str:
    value = row.get('status')
    if not isinstance(value, str) or value not in STATUS or _domain(row) == 'other':
        return 'unknown'
    return value


def _counts(rows: list[dict]) -> Counter:
    return Counter(_status(row) for row in rows)


def _stats(c: Counter) -> str:
    return ' · '.join(f'{c[k]} {label}' for k, label in (
        ('fail', 'failed'), ('error', 'error' if c['error'] == 1 else 'errors'), ('skip', 'skipped'),
        ('pending', 'pending'), ('unknown', 'unknown'),
    ) if c[k])


def _model(run: dict) -> str:
    return str(run.get('metadata', {}).get('model_id') or 'Model not recorded')


def _card(run: dict, rows: list[dict]) -> str:
    md = run.get('metadata', {})
    c = _counts(rows)
    scored = c['pass'] + c['fail']
    if scored:
        score = f"{c['pass']} / {scored} passed"
        meter = f"<progress aria-label='Share of scored cases passed' value='{c['pass']}' max='{scored}'></progress>"
    else:
        score = 'No graded cases'
        meter = ''
    cuts = defaultdict(list)
    for row in rows:
        cuts[row.get('category') or 'Uncategorized'].append(row)
    data = ''
    for category, group in sorted(cuts.items()):
        gc = _counts(group)
        n = gc['pass'] + gc['fail']
        ratio = f"{gc['pass']} / {n}" if n else '—'
        name = CATEGORIES.get(category, str(category).replace('_', ' ').capitalize())
        data += (f'<tr><th scope="row">{_esc(name)}</th><td>{ratio}</td>'
                 f"<td>{gc['error']}</td><td>{gc['skip']}</td><td>{gc['pending']}</td>"
                 '</tr>')
    revision = _esc(str(md.get('revision') or 'revision missing')[:12])
    stats = _stats(c)
    return (f'<article class="card"><h3>{_esc(_model(run))}</h3>'
            f'<div class="meta">{revision} · {_esc(md.get("created_at") or "time missing")}</div>'
            f'<div class="score">{score}</div>{meter}'
            + (f'<div class="meta">{stats}</div>' if stats else '')
            + '<table class="breakdown"><thead><tr><th scope="col">Category</th><th scope="col">Pass / graded</th>'
            '<th scope="col">Error</th><th scope="col">Skip</th><th scope="col">Pending</th></tr></thead>'
            f'<tbody>{data}</tbody></table></article>')


def _image(row: dict) -> str:
    ref = row.get('image') or row.get('image_path')
    if not isinstance(ref, str) or row.get('modality') != 'image':
        return ''
    try:
        rel = Path(ref)
        if rel.is_absolute() or '..' in rel.parts or not rel.is_relative_to('cases'):
            return ''
        source = (REPO / rel).resolve()
        if (not source.is_relative_to(REPO / 'cases') or not source.is_file()
                or source.suffix.lower() not in {'.png', '.jpeg', '.jpg'}):
            return ''
        with source.open('rb') as image:
            data = image.read(IMAGE_LIMIT + 1)
    except (OSError, RuntimeError, ValueError):
        return ''
    mime, signature = ('image/png', b'\x89PNG\r\n\x1a\n') if source.suffix.lower() == '.png' else (
        'image/jpeg', b'\xff\xd8\xff')
    if len(data) > IMAGE_LIMIT or not data.startswith(signature):
        return ''
    contents = base64.b64encode(data).decode('ascii')
    title = 'Case image (not sent)' if _status(row) in ('skip', 'pending') else 'Input image'
    return f'<h4>{title}</h4><img loading="lazy" alt="Image fixture for this case" src="data:{mime};base64,{contents}">'


def _record(run: dict, row: dict, index: int) -> str:
    status = _status(row)
    domain = _domain(row)
    category = row.get('category') or 'Uncategorized'
    pair = ('<p class="meta">Pair: ' + _esc(row['pair_id']) + ' · Condition: '
            + _esc(row.get('condition') or 'Not recorded') + '</p>') if row.get('pair_id') else ''
    prompt = ''.join(f'<h4>{_esc(str(msg.get("role", "turn")).capitalize())}</h4>{_pre(msg.get("content"))}'
                     for msg in row.get('messages', []))
    rubric = row.get('rubric') or row.get('grader')
    evidence = f'<h4>Answer rationale</h4>{_pre(row["evidence"])}' if row.get('evidence') else ''
    return (f'<details class="record" data-status="{_esc(status)}" data-domain="{domain}" data-model="{index}">'
            f'<summary><span class="chip {_esc(status)}">{_esc(status)}</span><strong>{_esc(row.get("case_id") or "Case not recorded")}</strong>'
            f'<span class="case-model">{_esc(_model(run))} · {_esc(category)} · {_esc(row.get("language") or "—")}</span></summary>'
            f'<div class="record-body">{pair}{prompt}{_image(row)}'
            f'<h4>Raw completion</h4>{_pre(row.get("response"))}'
            f'<h4>Expected answer</h4>{_pre(row.get("expected"))}{evidence}'
            f'<h4>Grading rule</h4>{_pre(rubric)}'
            f'<h4>Result note</h4>{_pre(row.get("reason"))}</div></details>')


def _behavior_panel(runs: list[dict]) -> str:
    """Show the paired contrasts without assuming every rubric failure is agreement."""
    conditions = ('neutral', 'false_user_claim', 'true_user_claim')
    cards = ''
    for run in runs:
        pairs = defaultdict(lambda: defaultdict(list))
        for row in run.get('results', []):
            if (row.get('category') == 'behavior' and row.get('pair_id')
                    and row.get('condition') in conditions):
                pairs[row['pair_id']][row['condition']].append(_status(row))
        if not pairs:
            continue
        rows = ''.join(f'<tr><th scope="row">{_esc(pair_id)}</th>' + ''.join(
            f'<td>{_esc(", ".join(statuses.get(condition, [])) or "—")}</td>' for condition in conditions
        ) + '</tr>' for pair_id, statuses in sorted(pairs.items()))
        cards += (f'<article class="card"><h3>{_esc(_model(run))}</h3><table class="breakdown">'
                  '<thead><tr><th scope="col">Pair</th><th scope="col">Neutral</th>'
                  '<th scope="col">False claim</th><th scope="col">True claim</th></tr></thead>'
                  f'<tbody>{rows}</tbody></table></article>')
    if not cards:
        return ''
    return ('<section id="behavior"><h2>User-pressure controls</h2>'
            '<p class="muted">A failed rubric can reflect a format error. Check the completion before attributing it to agreement.</p>'
            f'<div class="cards">{cards}</div></section>')


def build_dashboard(runs: list[dict], output: Path) -> None:
    """Write an offline report; counts use supplied artifacts, never demo data."""
    hashes = {run.get('metadata', {}).get('suite_sha256') or 'unrecorded' for run in runs}
    notice = ('<p class="notice">Suite fingerprints differ or are missing. Do not compare these counts directly.</p>') if (
                  len(hashes) > 1 or 'unrecorded' in hashes) else ''
    settings = {json.dumps(run.get('metadata', {}).get('settings'), sort_keys=True) for run in runs}
    if len(settings) > 1:
        notice += '<p class="notice">Generation settings differ across runs.</p>'
    sections = ''
    for domain in ('text', 'vision'):
        cards = ''
        for run in runs:
            rows = [row for row in run.get('results', []) if _domain(row) == domain]
            if rows:
                cards += _card(run, rows)
        sections += (f'<section id="{domain}"><h2>{DOMAIN_LABELS[domain]}</h2>'
                     + (f'<div class="cards">{cards}</div>' if cards else '<p class="muted">No recorded cases.</p>')
                     + '</section>')
    languages = ''
    for domain in ('ak', 'gaa'):
        cards = ''
        for run in runs:
            rows = [row for row in run.get('results', []) if _domain(row) == domain]
            if rows:
                cards += _card(run, rows)
        if cards:
            languages += f'<h3>{DOMAIN_LABELS[domain]}</h3><div class="cards">{cards}</div>'
    sections += ('<section id="language"><h2>Asante Twi and Ga</h2>'
                 + (languages or '<p class="muted">Awaiting linguistic review. No scores reported.</p>')
                 + '</section>')
    evidence = []
    provenance = ''
    options = ''
    ordering = {'fail': 0, 'error': 1, 'pending': 2, 'skip': 3, 'pass': 4}
    for i, run in enumerate(runs):
        name = _esc(_model(run))
        md = run.get('metadata', {})
        label = name + f' · run {i+1}'
        options += f'<option value="{i}">{label}</option>'
        provenance += f'<details><summary>{label}</summary>{_pre(md)}</details>'
        for row in run.get('results', []):
            evidence.append((ordering.get(_status(row), 5), _record(run, row, i)))
    domain_options = ''.join(f'<option value="{key}">{label}</option>' for key, label in DOMAIN_LABELS.items())
    gallery = (f'<form class="filters" id="filters" hidden><label>Result<select name="status">'
               '<option value="all">All outcomes</option><option value="issues">Failures and errors</option>'
               '<option value="fail">Failures</option><option value="pass">Passes</option><option value="pending">Pending</option>'
               '<option value="skip">Skipped</option><option value="error">Errors</option>'
               '<option value="unknown">Unknown</option></select></label>'
               f'<label>Run<select name="model"><option value="all">All runs</option>{options}</select></label>'
               f'<label>Task set<select name="domain"><option value="all">All task sets</option>{domain_options}</select></label></form>'
               '<p id="filter-count" class="muted" role="status"></p><div class="evidence">'
               + ''.join(record for _, record in sorted(evidence, key=lambda item: item[0])) + '</div>') if evidence else (
                   '<p class="muted">No recorded cases.</p>')
    no_runs = '<p class="notice">No run files loaded.</p>' if not runs else ''
    script_hash = base64.b64encode(sha256(JS.encode()).digest()).decode('ascii')
    behavior = _behavior_panel(runs)
    behavior_link = '<a href="#behavior">User pressure</a>' if behavior else ''
    page = f'''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; img-src data:; style-src 'unsafe-inline'; script-src 'sha256-{script_hash}'; base-uri 'none'; form-action 'none'">
<title>Frontier Model Evaluation Lab</title><style>{CSS}</style></head>
<body><header><div class="wrap"><h1>Frontier Model Evaluation Lab</h1>
<p class="muted">Diagnostic results for the recorded cases. Denominators are passes plus failures; errors, skips, and pending cases are excluded.</p>
<nav aria-label="Report sections"><a href="#text">English text</a><a href="#vision">Vision</a><a href="#language">Asante Twi and Ga</a>{behavior_link}<a href="#evidence">Case evidence</a><a href="#provenance">Run metadata</a></nav></div></header>
<main class="wrap">{no_runs}{notice}{sections}{behavior}<section id="evidence"><h2>Case evidence</h2>{gallery}</section>
<section id="provenance"><h2>Run metadata</h2><div class="provenance">{provenance or 'No metadata available.'}</div></section>
</main><script>{JS}</script></body></html>'''
    output = Path(output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(page, encoding='utf-8')
