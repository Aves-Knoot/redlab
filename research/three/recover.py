"""Recover one or two missing cells using the imported satwire power history."""
import argparse
import itertools
import json
import subprocess
import tempfile
from hashlib import sha256
from pathlib import Path
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / 'records/redstonepedia/63'
SLOTS = [(4, 8, 0), (5, 8, 0)]
PALETTE = {'air': None, 'solid': 'minecraft:smooth_stone', 'power': 'minecraft:redstone_block'}
for direction, delay, powered in itertools.product(('east', 'west'), range(1, 5), (False, True)):
    key = f'{direction[0]}{delay}{"+" if powered else "-"}'
    PALETTE[key] = f'minecraft:repeater[delay={delay},facing={direction},locked=false,powered={str(powered).lower()}]'


def require(ok, message):
    if not ok:
        raise ValueError(message)


def source_grid():
    manifest = json.loads((SOURCE.parent / 'manifest.json').read_bytes())
    require(sha256((SOURCE / 'source.txt').read_bytes()).hexdigest()
            == manifest['designs']['63']['sha256'], 'Reference changed')
    layout = json.loads((SOURCE / 'layout.json').read_bytes())
    return sorted([x, y, 0, layout['palette'][c]] for y, layer in enumerate(layout['layers'])
                  for x, c in enumerate(layer[0]) if c != '.')


def observed(archive, blocks):
    with ZipFile(archive) as z:
        name = 'ctrl63_00@r0'
        raw = z.read(f'vanilla/{name}.json')
        record = json.loads(z.read('results.json'))['results'][name]
        require(record['vanilla_sha256'] == sha256(raw).hexdigest() and record['match'],
                'Not the matched Java control')
    trace = json.loads(raw)
    require(sorted(trace['initial']) == blocks and trace['origin'] == [-2, -3, 0]
            and trace['fixture'] == name and trace['source'] == 'vanilla'
            and trace['mc_version'] == '26.3' and trace['ticks'] == 102
            and trace['probe']['settle'] == 1 and trace['probe']['flips'] == list(range(1, 103, 17))
            and len(trace['probe']['powers']) == 103, 'Unexpected Java protocol')
    return trace


def erase(blocks, n):
    return [b for b in blocks if tuple(b[:3]) not in SLOTS[:n]]


def complete(partial, choices):
    return sorted(partial + [[*pos, PALETTE[k]] for pos, k in zip(SLOTS, choices) if PALETTE[k]])


def fixture(blocks, trace, ticks):
    return dict(format=1, id='recover63@r0', name='recover63', transform='r0',
                origin=trace['origin'], levels=trace['levels'], size=[8, 9, 1], margin=5,
                ticks=ticks, blocks=blocks, settle=trace['probe']['settle'],
                stimuli=[dict(tick=t, action='use', pos=[7, 8, 0])
                         for t in trace['probe']['flips'] if t <= ticks])


def batch(engine, dest, inputs):
    # One Rust process per batch. Keep at most a single batch of traces on disk.
    with tempfile.TemporaryDirectory(dir=dest) as tmp:
        src, out = Path(tmp) / 'in', Path(tmp) / 'out'
        src.mkdir()
        for i, f in enumerate(inputs):
            (src / f'{i}.json').write_text(json.dumps(f))
        subprocess.run([engine, src, out], check=True)
        for i, f in enumerate(inputs):
            trace = json.loads((out / f'{i}.json').read_bytes())
            require('unsupported' not in trace, f"unsupported simulation {trace.get('unsupported')}")
            require(trace['ticks'] == f['ticks'] and len(trace['powers']) == f['ticks'] + 1
                    and trace['origin'] == f['origin'] and trace['fixture'] == f['id'],
                    'Incomplete or mismatched probe')
            yield trace


def material_grid(rows):
    return {tuple(b[:3]): b[3] for b in rows}


def score(reference, actual, f):
    expected = reference['probe']['powers'][:f['ticks'] + 1]
    # Compare local coordinates as well as masks. An absent moving base must
    # not be treated as a stationary, unpowered base.
    differences = [t for t, frame in enumerate(actual['powers']) if frame != expected[t]]
    initial = material_grid(f['blocks'])
    world = material_grid(actual['initial'])
    stable = world == initial
    writes = iter(e for e in actual['entries'] if e['kind'] == 'set')
    event = next(writes, None)
    aperture = {(x, y, 0) for x in range(2, 5) for y in range(3, 6)}
    frame = {(x, y, 0) for x in range(1, 6) for y in range(2, 7)
             if (x in (1, 5)) ^ (y in (2, 6))}
    endpoints = []
    for end in range(17, f['ticks'] + 1, 17):
        while event and event['tick'] <= end:
            p = tuple(event['pos'])
            if event['state'] == 'minecraft:air':
                world.pop(p, None)
            else:
                world[p] = event['state']
            event = next(writes, None)
        if end % 34:
            endpoints.append(aperture.isdisjoint(world)
                             and all(world.get(p) == 'minecraft:oak_log[axis=y]' for p in frame))
        else:
            endpoints.append(world == initial)
    target = [e for e in reference['entries'] if e['tick'] <= f['ticks']]
    return dict(setup=stable, endpoints=all(endpoints), power_misses=len(differences),
                first_miss=differences[0] if differences else None,
                same_order=actual['entries'] == target)


def matches(result):
    return result['setup'] and result['endpoints'] and not result['power_misses']


def cross_check(engine, archive, dest, bare, choices):
    """Hold each survivor fixed and replay all published locations."""
    counts = [dict(assignment=keys, matched=0, same_order=0, failures=[]) for keys in choices]
    with ZipFile(archive) as z:
        reports = json.loads(z.read('results.json'))['results']
        representatives = json.loads(z.read('representatives.json'))
        for index in range(32):
            name = f'ctrl63_{index:02}@r0'
            record = reports[name]
            trace = json.loads(z.read(f'vanilla/{representatives[name]}.json'))
            trace.update(fixture=name, origin=record['origin'])
            data = json.dumps(trace, separators=(',', ':')).encode() + b'\n'
            require(sha256(data).hexdigest() == record['vanilla_sha256'] and record['match'],
                    f'Bad Java reference at {name}')
            tests = [fixture(complete(bare, keys), trace, 102) for keys in choices]
            for r, f, actual in zip(counts, tests, batch(engine, dest, tests), strict=True):
                result = score(trace, actual, f)
                r['matched'] += int(matches(result))
                r['same_order'] += int(result['same_order'])
                if not matches(result):
                    r['failures'].append(dict(offset=index, **result))
    return counts


def solve(engine, archive, dest):
    dest.mkdir(parents=True)
    source = source_grid()
    trace = observed(archive, source)
    pinned = fixture(source, trace, 102)
    check = score(trace, next(batch(engine, dest, [pinned])), pinned)
    require(matches(check) and check['same_order'], 'Pinned control diverged before erasure')
    report = dict(classification='Redstonepedia satwire-63b-49-49b recovery only',
                  slots=SLOTS, palette=PALETTE, pinned=check, searches=[])
    for n in [1, 2]:
        keep = erase(source, n)
        require(len(keep) == len(source)-n, 'Missing target slot')
        rows = []
        for group in itertools.batched(itertools.product(PALETTE, repeat=n), 19):
            cases = [fixture(complete(keep, choices), trace, 34) for choices in group]
            for choices, f, actual in zip(group, cases, batch(engine, dest, cases), strict=True):
                rows.append(dict(assignment=list(choices), **score(trace, actual, f)))
        survivors = [r['assignment'] for r in rows if matches(r)]
        full = [fixture(complete(keep, choices), trace, 102) for choices in survivors]
        confirmed = []
        for choices, f, actual in zip(survivors, full, batch(engine, dest, full), strict=True):
            test = score(trace, actual, f)
            if matches(test):
                confirmed.append(dict(assignment=choices, exact_source=f['blocks'] == source, **test))
        require(any(v['exact_source'] and v['same_order'] for v in confirmed),
                'Original wiring not recovered')
        report['searches'].append(dict(erased=n, tested=len(rows),
                                       unchanged_setup=sum(r['setup'] for r in rows),
                                       power_match=sum(not r['power_misses'] for r in rows),
                                       one_cycle_survivors=survivors, three_cycles=confirmed,
                                       erased_control=rows[0]))
        if n == 2:
            report["all_offsets"] = cross_check(engine, archive, dest, keep,
                                                 [r["assignment"] for r in confirmed])
            report["delay_counterexample"] = next(r for r in rows if r["assignment"] == ["e3+", "e1+"])
        (dest / f'candidates-{n}.json').write_text(json.dumps(rows, indent=2)+'\n')
    (dest / 'recovery.json').write_text(json.dumps(report, indent=2)+'\n')
    return report


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('dest', type=Path)
    parser.add_argument('--engine', type=Path, default=ROOT / 'target/release/examples/control_trace')
    parser.add_argument('--archive', type=Path, default=ROOT / 'evidence/controls.zip')
    args = parser.parse_args()
    print(json.dumps(solve(args.engine.resolve(), args.archive, args.dest)['searches'], indent=2))
