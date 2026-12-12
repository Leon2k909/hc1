import json
import run_compare as R

results = json.loads((R.OUT / 'results.json').read_text())
view = R.VIEWS['depot'][0]


def record(variant):
    result = R.measure('depot', 9, 4, view, variant)
    if not result['valid']:
        raise RuntimeError('Diagnostic contaminated: ' + variant)
    results.append(result)
    R.save('results', results)


record('renderers-on-a')
R.save('bot-visual-toggle', {'restore': False})
print(R.script('bot-visuals.cs'), flush=True)
try:
    record('bot-renderers-off')
finally:
    R.save('bot-visual-toggle', {'restore': True})
    print(R.script('bot-visuals.cs'), flush=True)
record('renderers-restored')
print('Diagnostic completed; bot visuals restored.', flush=True)
