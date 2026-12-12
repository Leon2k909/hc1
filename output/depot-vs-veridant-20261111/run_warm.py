from pathlib import Path
import json
import run_compare as R

results = json.loads((R.OUT / 'results.json').read_text())
for map_name in ('veridant', 'depot'):
    if map_name == 'depot':
        R.call('play_stop')
        R.call('switch_scene', {'scene': 'scenes/maps/depot/depot.scene'})
        R.call('play_start')
        R.wait_ready()
        R.script('prepare.cs')
    for bots in (0, 9):
        for view in R.VIEWS[map_name]:
            for attempt in range(3):
                result = R.measure(map_name, bots, 3, view)
                results.append(result)
                R.save('results', results)
                if result['valid']:
                    break
            else:
                raise RuntimeError('Repeated invalid warm sample: ' + result['label'])
print('Warm comparison finished; Depot remains running for targeted diagnostics.', flush=True)
