"""Point-in-time Codex windows and per-user-task routing. No key or email is stored."""

import math
import re
import time


class Stop(Exception):
    pass


# Only explicit usage requests, never arbitrary percentages in the task or project instructions.
REQUEST = re.compile(
    r'\b(?:use|spend|allocate|limit(?: yourself)? to|stay (?:under|below)|budget)\s+'
    r'(?:(?:only|up to|at most|no more than|a maximum of)\s+)?(\d+(?:\.\d+)?)\s*%'
    r'\s*(?:of\s+)?(?:(?:my|the|our|your)\s+)?(?:5[- ]hour\s+)?'
    r'(?:codex(?:[’\']s)?(?:\s+(?:usage|quota|budget))?|(?:usage|quota)\b)',
    re.IGNORECASE,
)


def allocation(text):
    if text.startswith('<context>\n'):
        text = text.partition('\n</context>\n\n')[2]
    hits = [float(m[1]) for m in REQUEST.finditer(text)]
    if not hits:
        return None
    value = min(hits)
    if not 0 < value <= 100:
        raise Stop('Invalid or zero usage allowance. No model request sent.')
    return value


def meter():
    from freehand import limits
    from freehand.runtime import auth

    try:
        exe = limits.find_codex()
        if not exe:
            raise ValueError
        identity, usage = limits._rpc(
            [exe, 'app-server'],
            [('account/read', {'refreshToken': True}), ('account/rateLimits/read', None)],
            limits.CODEX_TIMEOUT_S,
        )
        email = identity['result']['account']['email']
        active = (auth.Store().active() or {}).get('email')
        if not active or email.casefold() != active.casefold():
            raise Stop('Codex CLI and Freehand logins do not match. Check both sign-ins.')
        info = usage['result']
        snap = (info.get('rateLimitsByLimitId') or {}).get('codex') or info['rateLimits']
        w = next(w for w in limits._codex_windows(snap) if w['minutes'] == 300)
        if not w['resets_at'] or w['resets_at'] <= time.time() or not math.isfinite(w['used_percent']):
            raise ValueError
        return w['used_percent'], w['resets_at']
    except Stop:
        raise
    except Exception as exc:
        raise Stop('No matching live Codex five-hour usage meter. Paused before sending.') from exc


def phase(s, pen):
    """Return helper route, or stop *all* further billed calls at the observed cap."""
    if s['budget'] is not None:
        used, reset = meter()
        if reset != s['reset'] or used < s['last']:
            raise Stop('Codex window changed or usage fell. Start a new budgeted task.')
        s['last'] = used
        spent = used - s['base']
        if used >= 100 or spent >= s['budget']:
            raise Stop('Observed Codex task allowance reached. No further requests for this turn.')
        crossed = spent >= s['budget'] * s['split'] / 100
    else:
        crossed = s['remote'] >= math.ceil(s['slots'] * s['split'] / 100)
    if s['paired'] and s['split'] < 100 and crossed:
        return 'pen' if pen else 'off'
    if s['budget'] is None and s['remote'] >= s['slots']:
        return 'off'
    return 'cloud'
