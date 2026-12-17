"""Synthetic session load/save checks, without credentials or a model connection."""
import json
import os
from pathlib import Path
import sys

from freehand import session
from freehand.runtime.agent import Agent

profile = Path(os.environ['FREEHAND_HOME'])
phase = sys.argv[1]
if phase == 'create':
    profile.mkdir(parents=True, exist_ok=True)
    (profile / 'config.json').write_text(json.dumps({'model': 'synthetic-model', 'reasoning_effort': 'high'}))
    directory = session.create(Path.cwd(), interactive=True, project=False)
    agent = Agent(directory)
    agent.start()
    agent.items = [agent.provider.user([{'type': 'input_text', 'text': 'synthetic old conversation'}])]
    agent.meta['status'] = 'idle'
    agent.save_transcript()
    agent.save_meta()
    (profile / 'fixture-id').write_text(directory.name)
else:
    directory = profile / 'sessions' / (profile / 'fixture-id').read_text()
    agent = Agent(directory)
    assert agent.start(), 'Existing state was not resumed'
    assert 'synthetic old conversation' in json.dumps(agent.items)
    assert agent.cfg['model'] == 'synthetic-model'
    assert session.info(directory)['id'] == directory.name
    if phase == 'append':
        agent.items.append(agent.provider.user([{'type': 'input_text', 'text': 'synthetic newer work'}]))
        agent.save_transcript()
        agent.save_meta()
    elif phase == 'check-new':
        assert 'synthetic newer work' in json.dumps(agent.items)
    else:
        assert phase == 'check'
print('Synthetic persistence check:', phase)
