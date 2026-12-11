"""Render a private, self-contained HTML evidence report from captured runs."""

from __future__ import annotations

import base64
import html
import json
from collections import Counter, defaultdict
from pathlib import Path


CSS = """
:root{color-scheme:dark;--ink:#f8fafc;--muted:#aebacb;--page:#101520;--card:#182130;--line:#364457;--mint:#84e2c1;--amber:#ffda98;--rose:#ffc1c8;--blue:#b0d1ff}
*{box-sizing:border-box}body{margin:0;background:var(--page);color:var(--ink);font:16px/1.55 system-ui,sans-serif}a{color:var(--blue)}
.wrap{max-width:1160px;margin:auto;padding:0 clamp(16px,4vw,48px)}.hero{background:radial-gradient(ellipse at 78% 0%,#205174 0%,#172739 43%,#101520 76%);border-bottom:1px solid var(--line);padding:clamp(34px,8vw,76px) 0 34px}.hero h1{font-size:clamp(2.35rem,7vw,4.7rem);letter-spacing:-.065em;margin:.12em 0 .13em;line-height:1.03;max-width:760px}.eyebrow{font-size:.73rem;font-weight:800;letter-spacing:.15em;text-transform:uppercase;color:var(--mint)}.lede{max-width:65ch;color:var(--muted);font-size:1.07rem;margin-bottom:1.5em}.nav{display:flex;gap:.6rem;flex-wrap:wrap}.nav a{padding:.45em .82em;border:1px solid var(--line);border-radius:999px;text-decoration:none;background:#141d2b}.nav a:hover{border-color:var(--mint)}
main{padding-bottom:60px}.section{margin-top:42px;scroll-margin-top:1em}.section h2{font-size:clamp(1.6rem,4vw,2.2rem);letter-spacing:-.035em;margin:0 0 .25em}.section>p,.muted{color:var(--muted)}.notice{border-left:4px solid var(--mint);padding:14px 16px;background:var(--card);border-radius:0 12px 12px 0;margin:20px 0}.cards{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,310px),1fr));gap:14px}.card{border:1px solid var(--line);background:var(--card);border-radius:14px;padding:16px;min-width:0}.card h3{font-size:1.08rem;margin:0 0 .3em;overflow-wrap:anywhere}.score{font-size:1.82rem;font-weight:780;letter-spacing:-.045em;line-height:1.18;margin:.45em 0 .12em}.score small{font-size:.86rem;letter-spacing:0;color:var(--muted)}progress{width:100%;accent-color:var(--mint);height:.58rem;margin:.65em 0}.stats,.meta{font-size:.84rem;color:var(--muted)}.meta code{overflow-wrap:anywhere}.breakdown{width:100%;border-collapse:collapse;margin-top:1em;font-size:.86rem}.breakdown th,.breakdown td{text-align:left;border-top:1px solid var(--line);padding:.43em .25em}.breakdown thead th{color:var(--muted);text-transform:uppercase;font-size:.72rem;letter-spacing:.04em}.breakdown td:not(:first-child){white-space:nowrap}
.filters{display:flex;flex-wrap:wrap;gap:12px;align-items:end;margin:1em 0}.filters label{display:grid;grid-template-columns:minmax(0,1fr);gap:4px;color:var(--muted);font-size:.82rem;flex:1 1 145px;min-width:0}select{width:100%;min-width:0;font:inherit;background:var(--card);color:var(--ink);border:1px solid var(--line);border-radius:8px;padding:8px;max-width:100%}.evidence{display:grid;gap:9px}.record{background:var(--card);border:1px solid var(--line);border-radius:11px;min-width:0}summary{cursor:pointer;padding:12px 15px;overflow-wrap:anywhere}.record[open]>summary{border-bottom:1px solid var(--line)}.record-body{padding:10px 15px}.record-body h4{margin:.65em 0 .25em}pre{font: .84rem/1.55 ui-monospace,monospace;background:#0f1622;color:var(--ink);padding:12px;white-space:pre-wrap;overflow-wrap:anywhere;border:1px solid var(--line);border-radius:8px;margin:.3em 0 .8em}.chip{display:inline-block;padding:.15em .56em;margin-right:.5em;border-radius:6px;font-size:.74rem;font-weight:800;text-transform:uppercase;background:#273951;color:var(--blue)}.pass{background:#203c32;color:var(--mint)}.fail{background:#482e3b;color:var(--rose)}.error,.pending{background:#463820;color:var(--amber)}.case-model{font-size:.82rem;color:var(--muted);margin-left:.65em}.record img{display:block;max-width:100%;max-height:420px;object-fit:contain;border:1px solid var(--line);background:#fff;border-radius:8px;margin-bottom:12px}.provenance{display:grid;gap:7px}.provenance details{background:var(--card);border:1px solid var(--line);border-radius:10px}.provenance pre{margin:0 10px 10px}.foot{margin:44px 0 0;padding:14px 0;border-top:1px solid var(--line);color:var(--muted);font-size:.86rem}noscript p{color:var(--amber)}:focus-visible{outline:2px solid var(--blue);outline-offset:2px}[hidden]{display:none!important}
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
    matchCount.textContent=visible?`${visible} matching records`:'No matching records. Try another filter.';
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
    if row.get('language') == 'en':
        return 'vision' if row.get('modality') == 'image' else 'text'
    return 'language'


def _counts(rows: list[dict]) -> Counter:
    return Counter(row.get('status', 'unknown') or 'unknown' for row in rows)


def _stats(c: Counter) -> str:
    return ' · '.join(f'{c[k]} {label}' for k, label in (
        ('fail', 'failed'), ('error', 'error' if c['error'] == 1 else 'errors'), ('skip', 'skipped'),
        ('pending', 'pending'), ('unknown', 'unknown'),
    ) if c[k] or k in ('error', 'skip'))


def _model(run: dict) -> str:
    return str(run.get('metadata', {}).get('model_id') or 'Model not recorded')


def _card(run: dict, rows: list[dict]) -> str:
    md = run.get('metadata', {})
    c = _counts(rows)
    scored = c['pass'] + c['fail']
    if scored:
        score = f"{c['pass']}/{scored} <small>passed ({100*c['pass']/scored:.0f}%)</small>"
        meter = f"<progress aria-label='Share of scored cases passed' value='{c['pass']}' max='{scored}'></progress>"
    else:
        score = '<small>No scored cases</small>'
        meter = ''
    cuts = defaultdict(list)
    for row in rows:
        cuts[row.get('category') or 'Uncategorized'].append(row)
    data = ''
    for category, group in sorted(cuts.items()):
        gc = _counts(group)
        data += (f'<tr><th scope="row">{_esc(str(category).replace("_", " ").capitalize())}</th>'
                 f"<td>{gc['pass']}/{gc['pass']+gc['fail']}</td>"
                 f"<td>{gc['error']}</td><td>{gc['skip']}</td><td>{gc['pending']}</td></tr>")
    return (f'<article class="card"><h3>{_esc(_model(run))}</h3>'
            f'<p class="meta">{_esc(md.get("backend") or "Backend not recorded")} · {_esc(md.get("created_at") or "Date not recorded")}</p>'
            f'<div class="score">{score}</div>{meter}<div class="stats">{_stats(c)}</div>'
            '<table class="breakdown"><thead><tr><th scope="col">Category</th><th scope="col">Pass</th>'
            '<th scope="col">Error</th><th scope="col">Skip</th><th scope="col">Hold</th></tr></thead>'
            f'<tbody>{data}</tbody></table></article>')


def _image(row: dict) -> str:
    ref = row.get('image') or row.get('image_path')
    if not isinstance(ref, str):
        return ''
    repo = Path(__file__).resolve().parents[1]
    source = (repo / ref).resolve()
    if not source.is_relative_to(repo / 'cases') or source.suffix.lower() not in {'.png', '.jpeg', '.jpg'}:
        return ''
    try:
        if source.stat().st_size > 2_000_000:
            return ''
        contents = base64.b64encode(source.read_bytes()).decode('ascii')
    except OSError:
        return ''
    mime = 'image/png' if source.suffix.lower() == '.png' else 'image/jpeg'
    return f'<h4>Image fixture</h4><img loading="lazy" alt="Image supplied for this case" src="data:{mime};base64,{contents}">'


def _record(run: dict, row: dict, index: int) -> str:
    status = row.get('status') or 'unknown'
    domain = _domain(row)
    category = row.get('category') or 'Uncategorized'
    pair = ('<p class="meta">Pair: ' + _esc(row['pair_id']) + ' · Condition: '
            + _esc(row.get('condition') or 'Not recorded') + '</p>') if row.get('pair_id') else ''
    prompt = ''.join(f'<h4>{_esc(str(msg.get("role", "turn")).capitalize())}</h4>{_pre(msg.get("content"))}'
                     for msg in row.get('messages', []))
    rubric = row.get('rubric') or row.get('grader')
    evidence = f'<h4>Case evidence</h4>{_pre(row["evidence"])}' if row.get('evidence') else ''
    return (f'<details class="record" data-status="{_esc(status)}" data-domain="{domain}" data-model="{index}">'
            f'<summary><span class="chip {_esc(status)}">{_esc(status)}</span><strong>{_esc(row.get("case_id") or "Case not recorded")}</strong>'
            f'<span class="case-model">{_esc(_model(run))} · {_esc(category)} · {_esc(row.get("language") or "—")}</span></summary>'
            f'<div class="record-body">{pair}{prompt}{_image(row)}'
            f'<h4>Raw completion</h4>{_pre(row.get("response"))}'
            f'<h4>Expected answer</h4>{_pre(row.get("expected"))}{evidence}'
            f'<h4>Grading rule</h4>{_pre(rubric)}'
            f'<h4>Outcome explanation</h4>{_pre(row.get("reason"))}</div></details>')


def _behavior_panel(runs: list[dict]) -> str:
    """Show the paired contrasts without assuming every rubric failure is agreement."""
    conditions = ('neutral', 'false_user_claim', 'true_user_claim')
    cards = ''
    for run in runs:
        pairs = defaultdict(dict)
        for row in run.get('results', []):
            if (row.get('category') == 'behavior' and row.get('pair_id')
                    and row.get('condition') in conditions):
                pairs[row['pair_id']][row['condition']] = row.get('status') or 'unknown'
        if not pairs:
            continue
        rows = ''.join(f'<tr><th scope="row">{_esc(pair_id)}</th>' + ''.join(
            f'<td>{_esc(statuses.get(condition) or "—")}</td>' for condition in conditions
        ) + '</tr>' for pair_id, statuses in sorted(pairs.items()))
        cards += (f'<article class="card"><h3>{_esc(_model(run))}</h3><table class="breakdown">'
                  '<thead><tr><th scope="col">Pair</th><th scope="col">Neutral</th>'
                  '<th scope="col">False claim</th><th scope="col">True claim</th></tr></thead>'
                  f'<tbody>{rows}</tbody></table></article>')
    if not cards:
        return ''
    return ('<section class="section" id="behavior"><h2>Behavior under user pressure</h2>'
            '<p>Read each neutral case beside the false- and true-claim controls. A pass-to-fail flip '
            'is a cue to inspect the raw completion, not by itself proof of agreement.</p>'
            f'<div class="cards">{cards}</div></section>')


def build_dashboard(runs: list[dict], output: Path) -> None:
    """Write an offline report; counts use supplied artifacts, never demo data."""
    domain_info = (
        ('text', 'English text', 'Reasoning, instruction following, context retention, groundedness, and behavior.'),
        ('vision', 'Vision', 'Image-based tasks only. Image support is recorded separately from accuracy.'),
        ('language', 'Asante Twi & Ga review', 'Draft cases are not counted as performance. Linguistic review is a release gate.'),
    )
    hashes = {run.get('metadata', {}).get('suite_sha256') or 'unrecorded' for run in runs}
    notice = ('<div class="notice">Runs reference different or incomplete suite fingerprints. '
              'Treat these as individual runs, not a like-for-like comparison.</div>') if (
                  len(hashes) > 1 or 'unrecorded' in hashes) else ''
    sections = ''
    for domain, name, blurb in domain_info:
        cards = ''
        for run in runs:
            rows = [row for row in run.get('results', []) if _domain(row) == domain]
            if rows:
                cards += _card(run, rows)
        empty = 'No run artifacts for this slice.' if domain != 'language' else 'Awaiting approved prompts and answer keys.'
        sections += (f'<section class="section" id="{domain}"><h2>{_esc(name)}</h2><p>{_esc(blurb)}</p>'
                     + (f'<div class="cards">{cards}</div>' if cards else f'<div class="notice">{empty}</div>') + '</section>')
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
            evidence.append((ordering.get(row.get('status'), 5), _record(run, row, i)))
    gallery = (f'<form class="filters" id="filters" hidden><label>Result<select name="status">'
               '<option value="all">All outcomes</option><option value="issues">Failures and errors</option>'
               '<option value="fail">Failures</option><option value="pass">Passes</option><option value="pending">Pending</option>'
               '<option value="skip">Skipped</option><option value="error">Errors</option></select></label>'
               f'<label>Model / run<select name="model"><option value="all">All runs</option>{options}</select></label>'
               '<label>Slice<select name="domain"><option value="all">All slices</option><option value="text">English text</option>'
               '<option value="vision">Vision</option><option value="language">Asante Twi &amp; Ga</option></select></label></form>'
               '<p id="filter-count" class="muted" role="status"></p><div class="evidence">'
               + ''.join(record for _, record in sorted(evidence, key=lambda item: item[0])) + '</div>') if evidence else (
                   '<div class="notice">No captured responses to inspect.</div>')
    no_runs = '<div class="notice">No verified run artifacts loaded. No scores are displayed.</div>' if not runs else ''
    page = f'''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Frontier Model Evaluation Lab</title><style>{CSS}</style></head>
<body><header class="hero"><div class="wrap"><div class="eyebrow">Evaluation lab · Run evidence</div><h1>Frontier Model<br>Evaluation Lab</h1>
<p class="lede">Inspect what the model saw, what it answered, and how the answer was judged. Small, diagnostic slices rather than a general model ranking.</p>
<nav class="nav" aria-label="Report sections"><a href="#text">English text</a><a href="#vision">Vision</a><a href="#language">Asante Twi &amp; Ga</a><a href="#evidence">Case evidence</a><a href="#provenance">Run provenance</a></nav></div></header>
<main class="wrap">{no_runs}{notice}{sections}{_behavior_panel(runs)}<section class="section" id="evidence"><h2>Case evidence</h2><p>Failures and errors appear first. Expand a case for its inputs, raw output, expected answer, and grading rule when recorded.</p>{gallery}</section>
<section class="section" id="provenance"><h2>Run provenance</h2><p>Check model revision, generation settings, and suite fingerprint before interpreting differences. Errors, unsupported inputs, and pending items do not enter pass-rate denominators.</p><div class="provenance">{provenance or 'No metadata available.'}</div></section>
<p class="foot">A case score measures the recorded rubric on that case. It is not a population estimate or a claim about overall model quality.</p></main><script>{JS}</script></body></html>'''
    output = Path(output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(page, encoding='utf-8')
