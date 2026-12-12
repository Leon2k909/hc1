"""Wait for editor startup, then begin the saved comparison plan."""
import json
from pathlib import Path
import subprocess
import time

CLI = 'C:/Program Files (x86)/Steam/steamapps/common/sbox/bin/managed/sbox-cli.exe'
EX = Path('C:/Users/leon2/AppData/Local/Temp/sbox-cli/depot-comparison')


def call(name, arguments=None):
    run = subprocess.run([CLI, '--call', name, json.dumps(arguments or {})],
                         capture_output=True, text=True, timeout=45)
    if run.returncode:
        raise RuntimeError(run.stdout + run.stderr)
    try:
        return json.loads(run.stdout)
    except json.JSONDecodeError:
        return run.stdout


deadline = time.monotonic() + 600
while True:
    run = subprocess.run([CLI, '--list'], capture_output=True, text=True, timeout=20)
    if run.returncode == 0 and json.loads(run.stdout):
        break
    if time.monotonic() > deadline:
        raise RuntimeError('Editor startup exceeded the bounded wait.')
    time.sleep(10)
status = call('editor_status')
print('Editor ready: ' + json.dumps(status), flush=True)
if status['IsPlaying']:
    call('play_stop')
if status['ActiveScene'] != 'depot':
    call('open_scene', {'path': 'scenes/maps/depot/depot.scene'})
call('run_csharp', {'code': 'Facepunch.GameNetworkManager.EditorLobby=false; Facepunch.GameMode.SetCurrent(GameObject.GetPrefab("prefabs/game_modes/team_deathmatch.prefab").GetComponent<Facepunch.GameMode>()); return true;'})
call('console_command', {'command': 'fps_max_inactive 0'})
call('play_start')
time.sleep(5)
print(call('run_csharp', {'path': str(EX / 'prepare.cs')}), flush=True)
raise SystemExit(subprocess.call(['python', 'output/depot-vs-veridant-20261111/run_compare.py']))
