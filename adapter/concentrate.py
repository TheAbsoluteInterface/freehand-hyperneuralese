"""Offer compact, isolated plans from plain chat. No model is used for routing."""
import csv
import json
import os
from pathlib import Path
import re
import subprocess
import sys

GUIDE = '''Hyperhand · just ask   ≧ ω ≦
Fix the off-by-one in src/lib.rs
Group sales.csv by store, sum price as total, round cents half-up and save to totals.json
Fix failing Python tests in src
Say “show my usage”, “start a new chat” or “close Hyperhand”.
Quick tasks use a fresh context. Choose normal chat for follow-ups or multi-file work.'''

# No shell splitting, absolute paths, traversal, or filename guessing. Match only
# direct requests. More complex paths, attachments, questions and commands stay native.
_FILE = re.compile(r'(?<![^\s`\'"])((?:[\w-][\w.-]*/)*[\w-][\w.-]*\.(?:rs|csv|json))(?=$|[\s,;:`\'"]|\.$)')
_START = r'^(?:(?:can|could|would) you )?(?:please\s+)?'
_ACTIONS = {'show my usage': '/usage', 'show my session status': '/status',
            'start a new chat': '/new', 'close hyperhand': '/quit',
            'switch to deepseek': '/deepseek', 'switch to my default model': '/default'}


def classify(text):
    if re.match(r'^(can|could|would) you ', text, re.I):
        text = text.removesuffix('?')
    if not text or len(text) > 1200 or text[0].isspace() or re.search(r'[\n\r?!$|<>\\]|://|\.\./|\[Image #', text):
        return None
    q = text.casefold()
    if re.search(r"\b(?:don't|do not|never|explain|instead of|without|hypothetical)\b", q):
        return None
    files = _FILE.findall(text)
    if len(files) != len(re.findall(r'\.(?:rs|csv|json)\b', q)):
        return None
    if (len(files) == 1 and files[0].endswith('.rs') and
            re.match(_START + r'(?:fix|repair|edit|patch|update|change|modify)\b', q)):
        return 'rust', files[0], None
    if (len(files) == 2 and all(f.endswith(('.csv', '.json')) for f in files) and files[0] != files[1]
            and re.match(_START + r'(?:group|sum|total|aggregate|save|write|generate|create|read|use|from|in)\b', q)
            and re.search(r'\b(?:sum|totals?|sums)\b', q) and re.search(r'\b(?:by|per)\b', q)):
        before, _, after = text.partition(files[0])
        direction = r'\b(?:to|into|as|save|write|output|export)\s+[`\'"]?$'
        if not re.search(direction, before, re.I) and re.search(direction, after.partition(files[1])[0], re.I):
            return 'table', *files
    match = re.fullmatch(_START + r'(?:fix|repair|resolve) (?:the )?(?:failing|broken) '
                         r'(?:python (?:unit ?)?tests?|unit ?tests?) (?:in|under|for) '
                         r'([\w-]+(?:/[\w-]+)*)/?\.?', text, re.I)
    if match:
        return 'python', match[1], None
    return None


def worker():
    # Freehand's planner temporarily disables tools and redirects output. Keep
    # these process-wide changes out of the interactive agent, even on Escape.
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import launch
    from table_plan import request
    payload = json.load(sys.stdin)
    cli = launch.configure(table=True)
    result = request(cli, payload['prompt'], connection=payload['connection'])[-1]
    print(json.dumps(result))


def plan(app, prompt, home):
    from freehand import session
    cfg = app.agent.cfg
    keys = ('provider', 'reasoning_effort', 'connection_id', *session.PROVIDER_SETTINGS)
    connection = {k: cfg[k] for k in keys if k in cfg}
    if not connection.get('provider') or not connection.get('model'):
        raise ValueError('no active provider')
    payload = json.dumps(dict(prompt=prompt, connection=connection))

    def work():
        proc = subprocess.run([sys.executable, '-IB', str(Path(__file__).resolve())],
                              cwd=app.cwd, input=payload, capture_output=True, encoding='utf-8',
                              timeout=150, env=dict(os.environ, FREEHAND_HOME=str(home)))
        if proc.returncode:
            raise ValueError('planner unavailable; check sign-in and session logs')
        return json.loads(proc.stdout)

    done, result = app.wait('One-call plan · Esc stops waiting, not billing', work)
    if not done:
        raise ValueError('stopped waiting; request may still finish')
    usage = result.get('usage', {})
    if result.get('status') != 'done' or usage.get('model_calls') != 1 or usage.get('tool_calls') != 0:
        raise ValueError('no valid one-call result; check session logs')
    app.say(f"{connection['model']} · {usage['input_tokens']} in / {usage['output_tokens']} out · separate session", 'dim')
    return result['summary']


def safe_file(root, name):
    path = root / name
    if any(p.is_symlink() for p in (path, *path.parents)) or not path.resolve().is_relative_to(root.resolve()):
        raise ValueError('choose a path inside this folder without symlinks')
    return path


def quick(app, task, route, home):
    kind, name, target = route
    source = safe_file(app.cwd, name)
    if kind == 'rust':
        import rust_patch as rust
        path = Path(name)
        original = rust.read_source(path, root=app.cwd)
        prompt, spans = rust.prepare(original[0], task)
        if spans:
            app.say(f'Sending {len(spans)} targets with supporting context.', 'dim')
        updated = rust.patch(original[0], plan(app, prompt, home), spans)
        app.say(rust.terminal(rust.preview(path, original[0], updated)))
        if app.select('Apply this exact patch?', [('Keep original', 'no changes'), ('Apply', name)],
                      filterable=False) == 1:
            rust.replace(path, original, updated, root=app.cwd)
            app.say(f'Updated {name}. Review and test in a trusted project.')
        else:
            app.say('Original kept.')
        return

    import table_plan as table
    output = safe_file(app.cwd, target)
    if not source.is_file():
        raise ValueError('expected a regular CSV or JSON file')
    fields, original, prompt = table.prepare(source, output, task)
    answer = plan(app, prompt, home)
    options = table.parse_plan(answer, fields)
    app.say('Check the grouped sum before saving:\n' + json.dumps(options, indent=2))
    if app.select('Calculate and verify this plan?', [('Cancel', 'no changes'), ('Save new file', target)],
                  filterable=False) == 1:
        safe_file(app.cwd, name)
        safe_file(app.cwd, target)
        app.say(table.finish(source, output, fields, original, answer))
    else:
        app.say('Nothing saved.')


def install(ui, home, fix):
    native = ui.Interactive.handle

    def handle(app, text):
        if app.busy or not text or text[0].isspace() or text.startswith(('/', '!')):
            return native(app, text)
        if text.strip().casefold() in ('hyperhand help', 'what can hyperhand do?', 'show hyperhand examples'):
            return app.say(GUIDE)
        action = _ACTIONS.get(text.strip().casefold())
        if action in ui.COMMANDS:
            return native(app, action)
        route = classify(text)
        if not route or not app.trusted():
            return native(app, text)
        kind, name, target = route
        if kind == 'python':
            return fix(app, name + ' ' + text)
        label = 'Rust diff' if kind == 'rust' else 'Grouped sum'
        share = f'Rust context (up to whole file): {name}' if kind == 'rust' else f'column names: {name} → {target}'
        choice = app.select(f'{label} · {app.agent.cfg.get("model")}', [
            ('One call', 'send task + ' + share),
            ('Normal chat', 'use conversation history instead'),
            ('Cancel', 'send nothing')], filterable=False,
            subtitle='Fresh Freehand context, no chat history. Review before writing.')
        if choice == 1:
            return native(app, text)
        if choice != 0:
            return None
        app.renderer.user(text)
        try:
            quick(app, text, route, home)
        except (OSError, ValueError, TypeError, KeyError, ArithmeticError, RecursionError,
                csv.Error, subprocess.TimeoutExpired) as exc:
            app.say(f'Quick task stopped: {exc}. No automatic retry.', 'warn')
        return None

    ui.Interactive.handle = handle


if __name__ == '__main__':
    worker()
