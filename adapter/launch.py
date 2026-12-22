"""Hyper Neuralese for the maintainer-approved Freehand. Process-local patches only."""
from pathlib import Path
import os
import re
import sys

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
from compatibility import DATA_ROOT, FREEHAND_VERSION

PROFILE = DATA_ROOT / 'profile'
HELP = (ROOT / 'help.txt').read_text(encoding='utf-8').rstrip('\n')


# Full-match only the numeric usage note. Leave every warning, instruction,
# unknown format, log and provider counter alone. Same format on both pins.
_NUMBER = r'([0-9]{1,3}(?:,[0-9]{3})*)'
_USAGE = re.compile(
    rf'\[harness\] turn ([0-9]+) \| context {_NUMBER}(?: / {_NUMBER})? tokens '
    rf'\| total in {_NUMBER} \(cached {_NUMBER}\) out {_NUMBER}'
    r'(?: \| (\$[0-9]+\.[0-9]{2}))? \| ([0-9]+\.[0-9]) min elapsed')


def compact_usage(text):
    match = _USAGE.fullmatch(text)
    if not match:
        return text
    turn, context, window, total, cached, output, cost, elapsed = match.groups()
    prefix = f'T{turn} ctx{context}' + (f'/{window}' if window else '')
    usage = f' total in{total} cached{cached} out{output}' + (f' {cost}' if cost else '')
    return (prefix + usage + f' {elapsed}min').replace(',', '')


def optimize(text):
    """No instructions, extra calls, reads or execution on unrelated prompts."""
    q = text.strip().casefold()
    if (not q or q.startswith(('/', '!')) or len(q) > 4000 or 'hn group' in q
            or not re.search(r'\.(?:csv|json)\b', q)
            or not re.search(r'\b(?:group(?:ed)? by|for each|per (?:group|store|zone)|one row per)\b', q)
            or not re.search(r'\b(?:sum|sums|summation|totals?)\b', q)
            or not re.search(r'\b(?:create|write|save|export|generate)\b', q)
            or not re.search(r'\b(?:verify|check|validate)\b', q)):
        return text
    rules = set(re.findall(r'\bhalf[- ](even|up)\b', q))
    if len(rules) != 1 or not re.search(r'\b(?:cents|(?:two|2) (?:decimals|decimal places))\b', q):
        return text
    rule = rules.pop()
    # Show a usable example, not a second description of the requested report.
    opts = '--count N ' if re.search(r'\bcount(?:s)?\b', q) else ''
    if 'integer' in q and 'integer count' not in q:
        opts += '--sum U=A --integer U '
    return text + f"\ne.g. hn group IN KEY OUT {opts}--sum 'S=A*B' --round 2 half-{rule} --verify"



def brief(cwd, package, task):
    """Keep discovery in a child with its own cwd, not the UI thread's directory."""
    import subprocess
    args = [str(DATA_ROOT / 'bin/hn'), 'brief', '--run']
    if (cwd / 'README.md').is_file():
        args.extend(['--include', 'README.md'])
    args.extend(['--', package])
    proc = subprocess.run(args, input=task, text=True, encoding='utf-8', errors='replace',
                          capture_output=True, cwd=cwd, timeout=145)
    if proc.returncode or not proc.stdout.strip():
        raise ValueError((proc.stderr.strip().splitlines() or ['No stable failing source found.'])[-1][:360])
    return proc.stdout.rstrip('\n')


def fix(app, argument):
    import subprocess
    package, _, task = argument.strip().partition(' ')
    if not package or package.startswith('-') or not re.fullmatch(r'[\w./-]+', package):
        app.say('Usage: /hnfix PACKAGE [task]   e.g. /hnfix src Fix the failing tests.')
        return
    if not app.trusted():
        app.say('Not run: this session does not trust the project. No message sent.', 'warn')
        return
    task = task.strip() or 'Fix the failing tests per the project contract. Preserve the API and tests. Rerun tests after editing and report the result.'
    if app.select('Run local unittest discovery with your permissions?',
                  [('Cancel', 'nothing runs'), ('Run trusted tests', 'preview only, no model call')],
                  subtitle=f'{app.cwd} · tests/ · {package} · README.md if present', filterable=False) != 1:
        return
    try:
        done, prompt = app.wait('Preparing local failure brief', lambda: brief(app.cwd, package, task))
        if not done:
            app.say('Canceled preview. Local tests may still finish. Nothing sent.', 'warn')
            return
    except (OSError, ValueError, subprocess.TimeoutExpired) as e:
        app.say(f'No message sent. {e}', 'warn')
        return
    # No command expansion or attachment parsing of test/source text. The review is local.
    app.say('Review before sharing · source and exceptions can contain private data.\n' + prompt)
    if app.select('Send this brief to the model for editing?',
                  [('Keep local', 'discard'), ('Send', 'include the displayed source, README and failures')],
                  filterable=False) == 1:
        app.renderer.user(task)
        app.start_turn(prompt)


def check_version():
    import freehand
    if freehand.__version__ != FREEHAND_VERSION:
        raise SystemExit(f'Unsupported Freehand {freehand.__version__}; this adapter needs {FREEHAND_VERSION}. '
                         'Close Hyperhand and inspect python3 install.py --status and the README recovery instructions. '
                         'Do not upgrade private packages independently.')
    return freehand.__version__


def select_prompt(session, *, table=False):
    """Only new sessions with the reviewed upstream template. Never rewrite saved prompts."""
    from hashlib import sha256
    stock = 'aea7a9a804c2c1fa32fc42b90b36dd4cc49cc320afddf1f8ea624766e010802c'
    if sha256(session.PROMPT.read_bytes()).hexdigest() == stock:
        session.PROMPT = ROOT / ('table.md' if table else 'coding.md')


def handle_invalid_prompt():
    """A provider rejection inside a successful stream isn't a transport error."""
    from freehand.runtime import agent
    if 'invalid_prompt' in agent.NON_RETRYABLE_CODES:
        return
    agent.NON_RETRYABLE_CODES.add('invalid_prompt')
    original = agent.Agent.failure_text

    def failure_text(self, exc):
        if exc.code == 'invalid_prompt':
            return 'Provider rejected the prompt (invalid_prompt): ' + agent.error_detail(exc.body)
        return original(self, exc)

    agent.Agent.failure_text = failure_text


def configure(spin=False, *, table=False):
    standard_home = Path(os.getenv('FREEHAND_HOME') or Path.home() / '.freehand').expanduser().resolve()
    if standard_home == PROFILE.resolve():
        raise SystemExit('Launch outside the existing Hyper Neuralese session.')
    os.environ['HH_SIGNIN_HOME'] = str(standard_home)
    os.environ['FREEHAND_HOME'] = str(PROFILE)
    os.environ['PATH'] = str(DATA_ROOT / 'bin') + os.pathsep + os.environ.get('PATH', os.defpath)
    os.environ['HN_SCOPE'] = 'freehand-hyperneuralese'
    check_version()
    from freehand.runtime import auth
    # Use Freehand's own locked credential refresh; no copied tokens or fragile auth.json symlink.
    Standard = auth.Store
    class SharedSignIn(Standard):
        def __init__(self, root=None):
            super().__init__(root if root is not None else standard_home)

    auth.Store = SharedSignIn
    from freehand import cli, session, ui
    select_prompt(session, table=table)
    from freehand.runtime.agent import Agent
    handle_invalid_prompt()
    native_note = Agent.append_note

    def append_note(agent, text):
        return native_note(agent, compact_usage(text))

    Agent.append_note = append_note
    from hn_globe import install
    install(ui, spin=spin)
    extra = {'/hn': 'Hyper Neuralese help (offline)', '/hnfix': 'PACKAGE [task] · preview failing unittest source locally'}
    import menial, pen_local
    if not table:
        menial.install(Agent)
    controls = {'/menial': menial.control, '/pen': pen_local.control}
    extra.update({'/menial': 'Artist helpers · true, false, model, split or status',
                  '/pen': 'Local Qwen · true, false or status'})
    ui.COMMAND_GROUPS.append(('Hyper Neuralese', extra))
    ui.COMMANDS.update(extra)
    ui.NEEDS_ARG.add('/hnfix')
    native_command = ui.Interactive.command
    native_compose = ui.Interactive.compose
    native_print = cli.run_print
    native_interactive = cli.run_interactive

    def control(text):
        parts = text.split(maxsplit=1)
        if parts and parts[0] in controls:
            return controls[parts[0]](parts[1] if len(parts) == 2 else '')
        return None

    def command(app, text):
        result = control(text)
        if result is not None:
            return app.say(result)
        name, _, rest = text.partition(' ')
        if name == '/hn':
            return app.say(HELP)
        if name == '/hnfix':
            return fix(app, rest)
        if name in ('/login', '/logout'):
            return app.say('Shared sign-in: use hyperhand login or hyperhand logout in a separate terminal.', 'warn')
        return native_command(app, text)

    def compose(app, text):
        body, images, labels, problems = native_compose(app, text)
        return optimize(body), images, labels, problems

    def run_print(task, *args, **kwargs):
        if task.strip() == '-':
            task = sys.stdin.read()
            if task.strip() == '-':
                print('Expected a task on standard input.', file=sys.stderr)
                return 2
        result = control(task)
        if result is not None:
            print(result)
            return 0
        if task.strip() == '/hn':
            print(HELP)
            return 0
        if task.strip().split(' ', 1)[0] == '/hnfix':
            print('Use /hnfix interactively, or hn brief from Konsole for local review.', file=sys.stderr)
            return 2
        return native_print(task if table else optimize(task), *args, **kwargs)

    def run_interactive(*args, **kwargs):
        if sys.stderr.isatty():
            print('Hyperhand · Just ask. Try “What can Hyperhand do?”   ≧ ω ≦', file=sys.stderr)
        return native_interactive(*args, **kwargs)

    if not table:
        import concentrate
        concentrate.install(ui, standard_home, fix)
    ui.Interactive.command = command
    ui.Interactive.compose = compose
    cli.run_print = run_print
    cli.run_interactive = run_interactive
    def manage_elsewhere(*_):
        print('Use hyperhand login/logout for shared sign-in. To update, close Hyperhand and run '
              'git pull --ff-only && python3 install.py --upgrade from your checkout.', file=sys.stderr)
        return 2
    cli.cmd_login = cli.cmd_logout = cli.cmd_update = manage_elsewhere
    return cli


if __name__ == '__main__':
    args = sys.argv[1:]
    if args[:1] == ['pen-setup']:
        from pen_setup import main
        sys.exit(main(args[1:]))
    if args[:1] == ['--pen-pipe']:
        import runpy
        sys.argv = [str(ROOT / 'pen_local.py'), *args[1:]]
        runpy.run_path(sys.argv[0], run_name='__main__')
        sys.exit(0)
    if args[:1] == ['--menial-pipe']:
        if not os.environ.get('HH_SIGNIN_HOME'):
            sys.exit('No originating Hyperhand sign-in context. No request sent.')
        os.environ['FREEHAND_HOME'] = os.environ['HH_SIGNIN_HOME']
        configure()
        from menial_worker import main
        sys.exit(main(args[1:]))
    if args == ['--version']:
        print('freehand', check_version())
    elif args == ['-p', '/hn']:
        check_version()
        print(HELP)
    elif args[:1] == ['rust']:
        from rust_patch import main
        sys.exit(main(configure(table=True), args[1:]))
    elif args[:1] == ['table']:
        from table_plan import main
        sys.exit(main(configure(table=True), args[1:]))
    elif args[:1] in (['--hn-help'], ['help']):
        print(HELP)
    else:
        if args[:1] in (['-h'], ['--help']):
            print(HELP + '\n')
        spin = args[:1] == ['--spin']
        if spin:
            args = args[1:]
        sys.exit(configure(spin=spin).main(args))
