#!/usr/bin/env python3
"""Native Borg measurement driver adapted for the toolkit. See ATTRIBUTION.md."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import subprocess
import tarfile
import time
import re

ADAPTER_DIR = Path(__file__).resolve().parent
ORIGINAL_HARNESS_REVISION = 'cc4c3e43aa0a863ad2fc4adab8f930277d181900'
OBSERVER_FILES = ('native-observer.c', 'native-observer.h')
RECORDER_FILES = ('terminal-recorder.c', 'terminal-recorder.h')
FRAME_FORMAT = 'angband-tooling/legacy-c-frames/v1'
FRAME_FILE = 'frames.jsonl'
LOADED_RUNNER_SHA256 = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
HARNESS_PROVENANCE = {'source_revision': ORIGINAL_HARNESS_REVISION,
                      'sha256': LOADED_RUNNER_SHA256}


def sha(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def calendar_snapshot():
    local = datetime.now().astimezone()
    return {'utc': local.astimezone(timezone.utc).isoformat(), 'local': local.isoformat(),
            'timezone_name': local.tzname(), 'TZ_environment': os.environ.get('TZ')}


def write(path, data):
    path.write_text(json.dumps(data, indent=2, sort_keys=True) + '\n')


def replace(path, old, new):
    text = path.read_text()
    if text.count(old) != 1:
        raise ValueError(f'Expected one instrumentation site: {path}: {old}')
    path.write_text(text.replace(old, new))


def named_play_bridge(source):
    """Provide the activation hook linked by the observer."""
    path = source / 'src/borg/borg-commands.c'
    if 'void measure_activate_borg(void)' not in path.read_text():
        with path.open('a') as saved:
            saved.write('\n#ifdef ALLOW_BORG\nvoid measure_activate_borg(void) { borg_cmd_start(); }\n#endif\n')


def prepare(args):
    out = args.output.resolve()
    out.mkdir(parents=True, exist_ok=args.retry)
    if args.retry:
        previous = out / ('attempt-' + str(time.time_ns()))
        previous.mkdir()
        for name in ('build.json', 'configure.log', 'build.log'):
            if (out / name).exists():
                (out / name).rename(previous / name)
    source = out / 'source'
    source.mkdir(exist_ok=args.retry)
    commit = subprocess.check_output(
        ['git', 'rev-parse', args.ref + '^{commit}'], cwd=args.source, text=True,
    ).strip()
    archive = out / 'source.tar'
    subprocess.run(['git', 'archive', '--format=tar', '-o', str(archive), commit], cwd=args.source, check=True)
    with tarfile.open(archive) as tar:
        tar.extractall(source, filter='data')
    source_provenance = ({'kind': 'git_remote', 'url': args.source_url} if args.source_url
                         else {'kind': 'local_checkout', 'path': str(args.source.resolve())})
    manifest = {'source_commit': commit, 'source_archive_sha256': sha(archive),
                'source_provenance': source_provenance,
                'harness_commit': ORIGINAL_HARNESS_REVISION,
                'harness': HARNESS_PROVENANCE,
                'instrumented': args.observe, 'commands': [], 'complete': False,
                'compiler': subprocess.check_output(['cc', '--version'], text=True).splitlines()[0],
                'platform': subprocess.check_output(['uname', '-sm'], text=True).strip(),
                'tools_sha256': {name: sha(ADAPTER_DIR / name) for name in ('measure-native.py', *OBSERVER_FILES)}}
    if args.record:
        manifest['terminal_frame_format'] = FRAME_FORMAT
        manifest['tools_sha256'].update({name: sha(ADAPTER_DIR / name) for name in RECORDER_FILES})
    write(out / 'build.json', manifest)
    if args.observe:
        for name in OBSERVER_FILES:
            (source / 'src' / name).write_bytes((ADAPTER_DIR / name).read_bytes())
        for file in ('main.c', 'main-test.c', 'game-world.c', 'ui-game.c', 'ui-input.c', 'borg/borg.c', 'borg/borg-io.c'):
            p = source / 'src' / file
            p.write_text('#include "native-observer.h"\n' + p.read_text())
        replace(source / 'src/main.c', '\t/* Catch nasty signals */', '\tif (getenv("BORG_MEASURE_VISIBLE")) measure_init();\n\n\t/* Catch nasty signals */')
        replace(source / 'src/main-test.c', 'term_data_link(0);', 'measure_init();\n\tterm_data_link(0);')
        replace(source / 'src/game-world.c', '\t\t\tturn++;', '\t\t\tturn++;\n\t\t\tmeasure_tick();')
        replace(source / 'src/ui-game.c', '\t\t\tpre_turn_refresh();', '\t\t\tmeasure_boundary();\n\t\t\tpre_turn_refresh();')
        replace(source / 'src/ui-game.c', '\t\tclose_game(true);', '\t\tmeasure_end();\n\t\tclose_game(true);')
        replace(source / 'src/ui-input.c', 'if ((!OPT(player, auto_more)) && !keymap_auto_more)',
                'if ((!OPT(player, auto_more)) && !keymap_auto_more && !measure_skip_prompt())')
        replace(source / 'src/borg/borg.c', 'while (!borg_think())', 'while (!(measure_decision(), borg_think()))')
        replace(source / 'src/borg/borg-io.c', '    /* Log the message */', '    measure_note(what);\n\n    /* Log the message */')
        # Named play invokes the same native activation routine without UI
        # confirmation keys; ordinary measurement still uses its original input.
        named_play_bridge(source)
        with (source / 'CMakeLists.txt').open('a') as f:
            f.write('\ntarget_sources(OurExecutable PRIVATE src/native-observer.c)\n')
    if args.record:
        for name in RECORDER_FILES:
            (source / 'src' / name).write_bytes((ADAPTER_DIR / name).read_bytes())
        for name in ('main-test.c', 'ui-game.c'):
            path = source / 'src' / name
            path.write_text('#include "terminal-recorder.h"\n' + path.read_text())
        replace(source / 'src/main-test.c', 'term_data_link(0);',
                'term_data_link(0);\n\trecord_terminal_init();')
        replace(source / 'src/ui-game.c', '\t\t\tpre_turn_refresh();',
                '\t\t\tpre_turn_refresh();\n\t\t\trecord_terminal_frame();')
        with (source / 'CMakeLists.txt').open('a') as f:
            f.write('\ntarget_sources(OurExecutable PRIVATE src/terminal-recorder.c)\n')
    with (source / 'CMakeLists.txt').open('a') as f:
        f.write(f'\nadd_compile_definitions(PRIVATE_USER_PATH="{out / "private-user"}")\n')
    env = os.environ.copy()
    (source / 'version').write_text(commit + ('-observer' if args.observe else '') )
    env.update(LC_ALL='C.UTF-8', LANG='C.UTF-8', GIT_CEILING_DIRECTORIES=str(source))
    env.pop('FORCE_PATH', None)
    env.pop('VERBOSE', None)
    for label, command in [
        ('configure', ['cmake', '-S', str(source), '-B', str(out / 'build'),
                       '-DSUPPORT_BORG=ON', '-DSUPPORT_TEST_FRONTEND=ON',
                       '-DSUPPORT_X11_FRONTEND=ON', '-DCMAKE_BUILD_TYPE=Debug']),
        ('build', ['cmake', '--build', str(out / 'build'), '--target', 'OurExecutable', '--parallel', '2'])]:
        manifest['commands'].append(command)
        write(out / 'build.json', manifest)
        print(label, out, flush=True)
        with (out / (label + '.log')).open('w') as log:
            subprocess.run(command, env=env, stdout=log, stderr=subprocess.STDOUT, check=True)
    manifest.update(binary_sha256=sha(out / 'build/game/angband'), complete=True,
                    data_sha256={str(p.relative_to(source)): sha(p) for d in ('gamedata', 'customize', 'screens', 'help')
                                 for p in sorted((source / 'lib' / d).rglob('*')) if p.is_file()})
    write(out / 'build.json', manifest)


INPUT = '''key space
key a
key a
key a
key enter
key enter
key enter
key enter
key space
key C-z
key space
key space
key y
key z
'''


def birth_keys(random_birth=False):
    # Use the native UI's random choices; its seeded game RNG determines them.
    # Regression cohorts retain the original fixed Human Warrior input.
    return INPUT.replace('key a\nkey a\n', 'key *\nkey *\n', 1) if random_birth else INPUT


def parse_states(text):
    states = []
    for line in text.splitlines(keepends=True):
        # A concurrent read may stop in the middle of one native fprintf record.
        if line.endswith('\n') and line.startswith('STATE '):
            parts = line.split()
            states.append({'kind': parts[1], **{k: int(v) if len(v) < 20 and v.lstrip('-').isdigit() else v
                                               for k, v in (p.split('=', 1) for p in parts[2:])}})
    return states


def classify(code, states, interrupted=None):
    if interrupted:
        return interrupted
    if code < 0:
        return 'crash'
    if code == 0 and states and states[-1]['kind'] in ('death', 'completion', 'turn_cap', 'saved'):
        return states[-1]['kind']
    return 'harness_failure'


def monitor(process, trace_path, wall_limit, stall_limit):
    """Watch a native run and stop it at the wall or stall limit.

    Enforcement precedes each iteration's file work and the trace is read
    incrementally from a byte offset: a run that appends state records
    continuously, or never reaches another decision boundary, once made a
    whole-file re-parse the slowest step and delayed the wall check far past
    its limit (issue 392)."""
    start = changed = time.monotonic()
    last_turn = None
    offset = 0
    pending = b''
    while True:
        now = time.monotonic()
        if now - start >= wall_limit:
            reason = 'wall_timeout'
        elif last_turn is not None and now - changed >= stall_limit:
            reason = 'stalled'
        else:
            reason = None
        if reason:
            process.terminate()
            try:
                process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait()
            return reason
        if process.poll() is not None:
            return None
        if trace_path.exists():
            with trace_path.open('rb') as stream:
                stream.seek(offset)
                chunk = stream.read(8 * 1024 * 1024)
            offset += len(chunk)
            pending += chunk
            if b'\n' in pending:
                complete, _, pending = pending.rpartition(b'\n')
                # A newline never appears inside a UTF-8 sequence, so whole
                # lines can be split at byte level even mid-character.
                records = parse_states((complete + b'\n').decode('utf-8', errors='replace'))
                if records and records[-1]['turn'] != last_turn:
                    last_turn = records[-1]['turn']
                    changed = now
        time.sleep(0.1)


def run(args):
    build = args.build.resolve()
    manifest = json.loads((build / 'build.json').read_text())
    if not manifest['complete'] or not manifest['instrumented']:
        raise ValueError('Require complete observer build')
    if args.record and manifest.get('terminal_frame_format') != FRAME_FORMAT:
        raise ValueError('Build lacks the terminal recording hooks; rebuild with prepare --record')
    if sha(build / 'build/game/angband') != manifest['binary_sha256']:
        raise ValueError('Binary no longer matches build manifest')
    for name, digest in manifest['data_sha256'].items():
        if sha(build / 'source' / name) != digest:
            raise ValueError(f'Data changed: {name}')
    out = args.output.resolve()
    out.mkdir(parents=True, exist_ok=False)
    for d in ('user', 'archive', 'save', 'scores', 'panic'):
        (out / d).mkdir()
    play_turns = getattr(args, 'play_turns', None)
    config = getattr(args, 'configuration', None)
    config = (config + '\n' if config is not None else '') + 'borg_cheat_death = FALSE\nborg_respawn_winners = FALSE\n'
    (out / 'user/borg.txt').write_text(config)
    birth_input = birth_keys(getattr(args, 'random_birth', False))
    run_input = ('key space\n' if args.load else birth_input)
    if play_turns:
        run_input = 'key space\n' if args.load else birth_input.split('key C-z')[0]
    (out / 'input.txt').write_text(run_input)
    command = [str(build / 'build/game/angband'), '-mtest', '-u' + getattr(args, 'save_name', 'Measure')]
    command += [f'-d{d}={out / d}' for d in ('user', 'archive', 'save', 'scores', 'panic')]
    command += [f'-d{key}={build / "source/lib" / directory}' for key, directory in (('gamedata', 'gamedata'), ('pref', 'customize'))]
    env = os.environ.copy()
    for key in list(env):
        if key.startswith(('BORG_RECORD_', 'BORG_REPLAY_')):
            env.pop(key)
    env.update(BORG_MEASURE_SEED=str(args.seed), BORG_MEASURE_CAP=str(args.cap),
               BORG_MEASURE_DIR=str(out), LC_ALL='C.UTF-8', LANG='C.UTF-8')
    if args.record:
        env['BORG_RECORD_FRAMES'] = str(out / FRAME_FILE)
    for key in ('BORG_MEASURE_NO_SAVES', 'BORG_MEASURE_LOAD', 'BORG_MEASURE_KEEP_SAVE_RNG'):
        env.pop(key, None)
    for key in ('BORG_MEASURE_PLAY_TURNS', 'BORG_MEASURE_FINAL_SAVE'):
        env.pop(key, None)
    if play_turns:
        env.update(BORG_MEASURE_PLAY_TURNS=str(play_turns),
                   BORG_MEASURE_FINAL_SAVE=str(out / 'final.save'))
    if args.load:
        env['BORG_MEASURE_LOAD'] = str(args.load.resolve())
    keep_save_rng = getattr(args, 'keep_save_rng', False)
    if keep_save_rng:
        env['BORG_MEASURE_KEEP_SAVE_RNG'] = '1'
    if args.no_saves:
        env['BORG_MEASURE_NO_SAVES'] = '1'
    result = {'runner_sha256': LOADED_RUNNER_SHA256, 'harness_commit': ORIGINAL_HARNESS_REVISION,
              'harness': HARNESS_PROVENANCE,
              'harness_dirty': None,
              'input_sha256': sha(out / 'input.txt'),
              'starting_save_sha256': sha(args.load) if args.load else None,
              'seed': args.seed, 'turn_cap': args.cap, 'wall_limit_seconds': args.timeout, 'stall_limit_seconds': args.stall_timeout,
              'checkpoint_saves': not args.no_saves,
              'calendar_context': {'status': 'recorded', 'clock_policy': 'Native system clock unchanged',
                                   'start': calendar_snapshot()},
              'command': command, 'cwd': str(build / 'source'),
              'environment': {k: env[k] for k in ('BORG_MEASURE_SEED', 'BORG_MEASURE_CAP', 'BORG_MEASURE_DIR', 'LC_ALL', 'LANG', 'BORG_MEASURE_NO_SAVES', 'BORG_MEASURE_LOAD', 'BORG_MEASURE_KEEP_SAVE_RNG') if k in env},
              'build': manifest, 'frontend': 'test', 'run_kind':'headless-observer', 'character': 'unknown',
              'configuration_sha256': sha(out / 'user/borg.txt'), 'outcome': 'harness_failure'}
    if args.load:
        result['random_state'] = {'policy': 'preserve_loaded_engine_rng' if keep_save_rng else 'reseeded_from_seed',
                                  'applied_after_load': not keep_save_rng, 'seed': args.seed}
    if args.record:
        result['terminal_frame_format'] = FRAME_FORMAT
    if play_turns:
        result.update(turn_cap=None, requested_additional_turns=play_turns,
                      stop_boundary='first command boundary at or after the additional-turn target',
                      activation='native borg_cmd_start via observer bridge; no UI key automation',
                      continuation='Native save restored; complete Borg memory is not serialized')
    write(out / 'result.json', result)
    start = time.monotonic()
    p = None
    try:
        with (out / 'input.txt').open() as inp, (out / 'terminal.log').open('w') as log:
            p = subprocess.Popen(command, cwd=build / 'source', env=env, stdin=inp,
                                 stdout=log, stderr=subprocess.STDOUT)
            interrupted = monitor(p, out / 'trace.txt', args.timeout, args.stall_timeout)
            result['exit_code'] = p.returncode
        trace = (out / 'trace.txt').read_text() if (out / 'trace.txt').exists() else ''
        states = parse_states(trace)
        result['states'] = states
        result['outcome'] = classify(p.returncode, states, interrupted)
        if args.record and result['outcome'] in ('turn_cap', 'death', 'completion'):
            frames = out / FRAME_FILE
            if not frames.is_file() or not frames.stat().st_size:
                result['outcome'] = 'recording_failure'
                result['error'] = 'No terminal frames captured by the native recording hooks'
                print(result['error'], flush=True)
        lines = trace.splitlines()
        result['cause'] = next((line[6:] for line in lines if line.startswith('CAUSE ')), None)
        result['character'] = next((line[10:] for line in lines if line.startswith('CHARACTER ')), 'unknown')
        if getattr(args, 'random_birth', False) and not args.load:
            result['birth_policy'] = 'native random race and class; default point buy; game-seed reproducible'
        if play_turns:
            result['requested_additional_turns'] = play_turns
            result['input_sha256'] = sha(out / 'input.txt')
            if states:
                result['actual_additional_turns'] = states[-1]['turn'] - states[0]['turn']
                result['turn_cap'] = states[0]['turn'] + play_turns
            maps = list((out / 'archive').glob('*.map'))
            if len(maps) == 1:
                result['native_map'] = str(maps[0].relative_to(out))
    except (OSError, ValueError) as exc:
        result['error'] = str(exc)
    finally:
        # A trace/reader failure must not abandon an owned native process.
        if p is not None and p.poll() is None:
            p.terminate()
            try:
                p.wait(timeout=5)
            except subprocess.TimeoutExpired:
                p.kill()
                p.wait()
        result['calendar_context']['end'] = calendar_snapshot()
        result['wall_seconds'] = time.monotonic() - start
        result['files_sha256'] = {str(p.relative_to(out)): sha(p) for p in sorted(out.rglob('*'))
                                  if p.is_file() and p.name != 'result.json'}
        write(out / 'result.json', result)
    print(json.dumps({k: result.get(k) for k in ('seed', 'outcome', 'wall_seconds', 'cause')}), flush=True)
    return 0 if result['outcome'] in ('death', 'completion', 'turn_cap') else 1


def main():
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest='action', required=True)
    prep = sub.add_parser('prepare')
    prep.add_argument('--source', type=Path, required=True)
    prep.add_argument('--source-url', help='Git URL from which the caller fetched the source')
    prep.add_argument('--ref', required=True)
    prep.add_argument('--output', type=Path, required=True)
    prep.add_argument('--observe', action='store_true')
    prep.add_argument('--record', action='store_true', help='compile in terminal recording hooks')
    prep.add_argument('--retry', action='store_true', help='retain failed attempt receipts and rebuild same output')
    r = sub.add_parser('run')
    r.add_argument('--build', type=Path, required=True)
    r.add_argument('--output', type=Path, required=True)
    r.add_argument('--seed', type=int, required=True)
    r.add_argument('--cap', type=int, required=True)
    r.add_argument('--timeout', type=int, default=120)
    r.add_argument('--stall-timeout', type=int, default=30)
    r.add_argument('--random-birth', action='store_true', help='native random race and class for a NEW character; fixed cohort defaults unchanged')
    r.add_argument('--load', type=Path, help='native savefile to start from; loaded saves are reseeded from --seed at the first command boundary')
    r.add_argument('--keep-save-rng', action='store_true', help='preserve the loaded engine RNG')
    r.add_argument('--record', action='store_true', help='write a legacy terminal frame stream')
    r.add_argument('--no-saves', action='store_true', help='observer non-interference control')
    args = p.parse_args()
    if args.action == 'run' and (not 0 <= args.seed <= 0xffffffff or args.cap < 2 or args.timeout < 1):
        p.error('seed must be uint32, cap >=2 and timeout positive')
    if args.action == 'run' and args.keep_save_rng and args.load is None:
        p.error('--keep-save-rng requires --load')
    if args.action == 'prepare':
        if args.record and not args.observe:
            p.error('--record requires --observe')
        return prepare(args)
    existed = args.output.exists()
    try:
        return run(args)
    except (OSError, ValueError, KeyError) as exc:
        if existed:
            raise
        args.output.mkdir(parents=True, exist_ok=True)
        write(args.output / 'result.json', {'outcome': 'harness_failure', 'phase': 'preflight',
              'seed': args.seed, 'turn_cap': args.cap, 'error': str(exc),
              'runner_sha256': LOADED_RUNNER_SHA256, 'harness': HARNESS_PROVENANCE})
        print(str(exc), flush=True)
        return 1


if __name__ == '__main__':
    raise SystemExit(main())
