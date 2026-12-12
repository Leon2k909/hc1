"""Sequential native-editor comparison. No tool calls during measured frames."""
from pathlib import Path
import hashlib
import json
import subprocess
import shutil
import time
import psutil

ROOT = Path.cwd()
OUT = ROOT / 'output/depot-vs-veridant-20261111'
EX = Path('C:/Users/leon2/AppData/Local/Temp/sbox-cli/depot-comparison')
CLI = 'C:/Program Files (x86)/Steam/steamapps/common/sbox/bin/managed/sbox-cli.exe'
LOG = Path('C:/Program Files (x86)/Steam/steamapps/common/sbox/logs/sbox-dev.log')
FRAMES = 600


def call(name, args=None):
    process = subprocess.run([CLI, '--call', name, json.dumps(args or {})],
                             capture_output=True, text=True, timeout=90)
    if process.returncode:
        raise RuntimeError(process.stdout + process.stderr)
    try:
        return json.loads(process.stdout)
    except json.JSONDecodeError:
        return process.stdout


def script(name):
    return call('run_csharp', {'path': str(EX / name)})


def save(name, data):
    (OUT / (name + '.json')).write_text(json.dumps(data, indent=2))


def wait_ready():
    deadline = time.monotonic() + 90
    while not call('run_csharp', {'code': 'return Game.IsPlaying && Facepunch.Client.Local?.PlayerPawn is { IsValid: true } && Game.ActiveScene.GetAllComponents<MapInstance>().All(x=>x.IsLoaded);'}):
        if time.monotonic() > deadline:
            raise RuntimeError('Player/map did not become ready')
        time.sleep(2)


def fingerprint():
    paths = list((ROOT / 'Code').rglob('*.cs')) + list((ROOT / 'Code').rglob('*.razor'))
    paths += list((ROOT / 'Assets/shaders').glob('*.shader'))
    return {str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}


def processes():
    result = {}
    for process in psutil.process_iter(['pid', 'name', 'cpu_times']):
        try:
            cpu = process.info['cpu_times']
            result[process.pid] = (process.info['name'], cpu.user + cpu.system)
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            pass
    return result


VIEWS = {
    'depot': [('pump', '-1192,112,888.1', '0,0,0'),
              ('stairs', '132,1060,888.1', '0,-3,0'),
              ('upper', '-16,-764,1032.1', '12,90,0')],
    'veridant': [('courtyard', '140,-250,0.1', '4,-110,0'),
                 ('cafe', '-60,625,0.1', '0,180,0'),
                 ('terrace', '510,-10,128.1', '8,-90,0')],
}


def measure(map_name, bots, repeat, view, variant='baseline'):
    name, position, angles = view
    label = f'{map_name}-{bots}bots-r{repeat}-{name}-{variant}'
    save('current-config', {'map': map_name, 'bots': bots, 'position': position,
                            'angles': angles, 'frames': FRAMES})
    configured = script('configure.cs')
    if repeat == 1 and variant == 'baseline':
        capture = call('bridge_call', {'command': 'screenshot_game'})
        shutil.copy2(capture['path'], OUT / (label + '.png'))
    time.sleep(4)
    before = fingerprint()
    before_processes = processes()
    offset = LOG.stat().st_size
    started = time.monotonic()
    start = script('start.cs')
    save(label + '-start', start)
    print(json.dumps({'sampling': label, 'screen': start['Screen'], 'bots': start['Bots']}), flush=True)
    deadline = time.monotonic() + 90
    while True:
        with LOG.open('rb') as stream:
            stream.seek(offset)
            text = stream.read().decode('utf-8', errors='replace')
        if f'dev_perf over {FRAMES} frames' in text:
            break
        if time.monotonic() > deadline:
            raise RuntimeError('Sample timed out: ' + label)
        time.sleep(1)
    elapsed = time.monotonic() - started
    after_processes = processes()
    details = {key: call(key, {'limit': 120} if key in ('perf_cpu', 'perf_gpu') else {})
               for key in ('perf_overview', 'perf_cpu', 'perf_gpu', 'perf_rendering')}
    save(label + '-details', details)
    sample = script('read.cs')
    save(label + '-frames', sample)
    after = fingerprint()
    changed = [p for p in before.keys() | after.keys() if before.get(p) != after.get(p)]
    compile_activity = [line[:400] for line in text.splitlines()
                        if any(term in line.lower() for term in
                               ('compile of ', 'compiling tools', 'hotload', 'content build:'))]
    def distance(key):
        a = list(map(float, start[key].split(',')))
        b = list(map(float, sample[key].split(',')))
        return sum((x-y)**2 for x, y in zip(a, b))**.5
    competing = sorted([{'pid': pid, 'name': name,
                         'one_core_percent': round(100*(cpu-before_processes[pid][1])/elapsed, 2)}
                        for pid, (name, cpu) in after_processes.items() if pid in before_processes],
                       key=lambda x: x['one_core_percent'], reverse=True)[:12]
    valid = (not changed and not compile_activity and sample['Frames'] == FRAMES
             and sample['MinBots'] == bots and sample['MaxBots'] == bots
             and distance('PlayerPosition') < .5 and distance('CameraPosition') < .5
             and sample['Screen'] == start['Screen'] == '1920,1080'
             and sample['GameAssembly'] == start['GameAssembly'])
    result = {'label': label, 'map': map_name, 'bots': bots, 'repeat': repeat, 'view': name,
              'variant': variant, 'valid': valid, 'configured': configured,
              'start': start, 'summary': {k: v for k, v in sample.items() if not k.endswith('Samples')},
              'source_changes': changed, 'compile_activity': compile_activity,
              'process_activity': competing, 'detail_file': label + '-details.json'}
    save(label, result)
    print(json.dumps({'complete': label, 'valid': valid, 'frame': sample['FrameMs'],
                      'compiles': len(compile_activity), 'bots': [sample['MinBots'], sample['MaxBots']]}), flush=True)
    return result



def main():
    results = []
    try:
        # Depot is already running, offline, in the selected TDM mode.
        for map_name in ('depot', 'veridant'):
            if map_name == 'veridant':
                call('play_stop')
                call('switch_scene', {'scene': 'scenes/maps/veridant/veridant.scene'})
                call('play_start')
                wait_ready()
                script('prepare.cs')
            save(map_name + '-inventory', script('inventory.cs'))
            call('perf_gpu', {'limit': 20})
            for bots in (0, 9):
                for repeat in (1, 2):
                    views = VIEWS[map_name] if repeat == 1 else list(reversed(VIEWS[map_name]))
                    for view in views:
                        for attempt in range(3):
                            result = measure(map_name, bots, repeat, view)
                            results.append(result)
                            save('results', results)
                            if result['valid']:
                                break
                            print('Contaminated sample retained; warming and repeating.', flush=True)
                            time.sleep(5)
                        else:
                            raise RuntimeError('Three invalid samples for ' + result['label'])
            print(map_name + ' complete', flush=True)
    finally:
        save('results', results)
        print('Measurement loop ended. Restore through restore.cs after any extra diagnostics.', flush=True)


if __name__ == "__main__":
    main()
