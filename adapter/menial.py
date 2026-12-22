"""Hyperhand hand-off controller. See ARTIST.md."""

import fcntl
import hashlib
import json
import os
import re
import tempfile
from contextlib import contextmanager
from pathlib import Path

import artist
import menial_budget as budget
import pen_local
from compatibility import DATA_ROOT

ROOT = DATA_ROOT / 'menial'
SETTINGS = ROOT / 'settings.json'
DEFAULT = {
    'enabled': False,
    'split': 50,
    'slots': 4,
    'openai': 'gpt-6-luna',
    'deepseek': 'deepseek-flash',
    'effort': 'low',
}
USAGE = '/menial true|false · model ID · deepseek ID · split 0–100 · slots 1–16 · effort low|medium|high'
MODEL = re.compile(r'[A-Za-z0-9][A-Za-z0-9_.:-]{0,79}')


def write(path, value):
    path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    with tempfile.NamedTemporaryFile('w', dir=path.parent, delete=False) as f:
        json.dump(value, f)
    os.replace(f.name, path)


def settings():
    if not SETTINGS.exists():
        return DEFAULT.copy()
    try:
        s = json.loads(SETTINGS.read_text())
        if (
            set(s) == set(DEFAULT)
            and type(s['enabled']) is bool
            and type(s['split']) is int
            and 0 <= s['split'] <= 100
            and type(s['slots']) is int
            and 1 <= s['slots'] <= 16
            and all(MODEL.fullmatch(s[k]) for k in ('openai', 'deepseek'))
            and s['effort'] in ('low', 'medium', 'high')
        ):
            return s
    except (OSError, ValueError, TypeError, KeyError):
        pass
    raise budget.Stop('Invalid Menial settings. Restore menial/settings.json before continuing.')


def control(arg):
    try:
        s = settings()
    except budget.Stop as e:
        if arg.strip() != 'false':
            return str(e)
        s = DEFAULT.copy()
    args = arg.strip().split()
    if args:
        if args in (['true'], ['false']):
            s['enabled'] = args[0] == 'true'
        elif len(args) == 2:
            k, v = args
            if k in ('model', 'deepseek') and MODEL.fullmatch(v):
                s['openai' if k == 'model' else k] = v
            elif k == 'effort' and v in ('low', 'medium', 'high'):
                s[k] = v
            elif (
                k in ('split', 'slots')
                and re.fullmatch('[0-9]{1,3}', v)
                and (0 <= int(v) <= 100 if k == 'split' else 1 <= int(v) <= 16)
            ):
                s[k] = int(v)
            else:
                return USAGE
        else:
            return USAGE
        write(SETTINGS, s)
    status = (
        f'Menial {"on" if s["enabled"] else "off"} · OpenAI {s["openai"]} · DeepSeek {s["deepseek"]} · {s["effort"]}\n'
        f'Pen {"on" if pen_local.ENABLED.is_file() else "off"} · split {s["split"]}% remote / {100 - s["split"]}% local when paired. '
        f'Unbudgeted: {s["slots"]} helper slots.\n'
        'Say “Use only 10% of the Codex usage on this task”. Five-hour account meter, not a hard cap. '
        'Remote input goes to your active service. No automatic cross-provider fallback.\n' + USAGE
    )
    try:
        status += '\nLast task: ' + (ROOT / 'last').read_text()[:250]
    except OSError:
        pass
    return status


def service(cfg):
    from freehand.runtime import providers

    url = str(cfg.get('api_base') or '').rstrip('/')
    if cfg.get('provider') == providers.RESPONSES and url == 'https://api.openai.com/v1':
        return 'openai'
    if cfg.get('provider') == providers.CHAT and url in (
        'https://api.deepseek.com',
        'https://api.deepseek.com/v1',
    ):
        return 'deepseek'
    return None


def state_path(session):
    # No user content in the shared state. No command, endpoint or credentials from the workspace.
    return ROOT / 'run' / (hashlib.sha256(os.fsencode(Path(session).resolve())).hexdigest() + '.json')


@contextmanager
def locked(path):
    with path.with_suffix('.lock').open('a') as f:
        fcntl.flock(f, fcntl.LOCK_EX)
        state = json.loads(path.read_text())
        yield state
        write(path, state)


def begin(agent, text, s):
    from freehand.runtime.agent import plan_signs

    family = service(agent.cfg)
    amount = budget.allocation(text)
    plan = family == 'openai' and plan_signs(agent.cfg)
    if amount is not None and not plan:
        raise budget.Stop('A Codex percentage requires a ChatGPT plan session. No calls sent.')
    if not family:
        return None
    # Only built-in credentials. Never exchange a custom account or gateway for a default worker.
    if not plan and agent.cfg.get('api_key_env') not in (
        None,
        '',
        {'openai': 'OPENAI_API_KEY', 'deepseek': 'DEEPSEEK_API_KEY'}[family],
    ):
        return None
    base, reset = budget.meter() if amount is not None else (0, None)
    if amount is not None and base + amount > 100:
        raise budget.Stop('Requested allowance exceeds the five-hour balance. Specify a smaller budget.')
    from freehand.runtime import auth

    signin = hashlib.sha256(os.fsencode(auth.Store().root)).hexdigest()
    path = state_path(agent.h)
    s.update(
        signin=signin,
        owner=os.getpid(),
        family=family,
        plan=plan,
        paired=pen_local.ENABLED.is_file(),
        budget=amount,
        base=base,
        last=base,
        reset=reset,
        remote=0,
        local=0,
        tokens=0,
    )
    write(path, s)
    return path


def finish(path):
    try:
        with locked(path) as s:
            summary = f'{s[s["family"]]}: {s["remote"]} attempts · {s["tokens"]} helper tokens · Pen: {s["local"]} attempts'
            if s['budget'] is not None:
                summary += f' · last observed +{s["last"] - s["base"]:g}/{s["budget"]:g} Codex points before a call'
            (ROOT / 'last').write_text(summary)
    finally:
        path.unlink(missing_ok=True)
        path.with_suffix('.lock').unlink(missing_ok=True)


def install(Agent):
    from freehand.runtime.agent import ModelError

    submit, turn, send, tools = Agent.submit, Agent.run_turn, Agent._send_once, Agent.tools.fget

    def message(self, text, *a, **kw):
        self._menial_input = text
        try:
            return submit(self, text, *a, **kw)
        finally:
            self._menial_input = None

    def task(self, *a, **kw):
        try:
            options = settings()
            if not options['enabled']:
                return turn(self, *a, **kw)
            text = getattr(self, '_menial_input', None)
            if text is None:
                file = self.h / 'task.md'
                text = file.read_text() if file.is_file() else ''
            path = begin(self, text, options)
        except budget.Stop as e:
            return 'error', str(e)
        self._menial_path = path
        try:
            return turn(self, *a, **kw)
        finally:
            self._menial_path = None
            if path:
                finish(path)

    def checked(self, token, kind):
        path = getattr(self, '_menial_path', None)
        if path:
            try:
                with locked(path) as s:
                    if service(self.cfg) != s['family'] or (
                        s['budget'] is not None and kind != 'chatgpt'
                    ):
                        raise budget.Stop('Provider changed during the task; start a fresh task.')
                    route = budget.phase(s, pen_local.ENABLED.is_file())
                    self._menial_route = route
            except budget.Stop as exc:
                raise ModelError(0, str(exc)) from exc
        return send(self, token, kind)

    @property
    def hints(self):
        specs = tools(self)
        if getattr(self, '_menial_path', None):
            helper = 'hh-menial' if getattr(self, '_menial_route', 'cloud') != 'off' else None
        else:
            helper = 'hh-pen' if pen_local.ENABLED.is_file() else None
        for spec in specs:
            if spec['name'] == 'bash':
                spec['description'] += artist.guide(helper)
        return specs

    Agent.submit, Agent.run_turn, Agent._send_once, Agent.tools = message, task, checked, hints
