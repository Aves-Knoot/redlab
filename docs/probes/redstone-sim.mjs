// Run from the redstone-sim checkout with its vendor/tickwright link in place.
import { pathToFileURL } from 'node:url';
import assert from 'node:assert/strict';
const { loadTraces, readTrace, runTrace, compare } =
    await import(pathToFileURL('./conformance/run.js'));
for (const name of ['lever_lamp', 'sticky_piston_pull', 'piston_door_2x2']) {
    const hit = loadTraces(name).find(x => x.endsWith('/' + name + '@r0.json.gz'));
    const fixed = readTrace(hit);
    const run = runTrace(fixed);
    assert.equal(compare(fixed, run).order, null);
    const entries = run.actual.length;
    assert(entries > 0);
    function batch(n) {
        for (let i = 0; i < n; i++) assert.equal(runTrace(fixed).actual.length, entries);
    }
    batch(32);
    const rates = [];
    for (let i = 0; i < 5; i++) {
        const start = performance.now();
        batch(128);
        rates.push(128000 / (performance.now() - start));
    }
    rates.sort((a, b) => a - b);
    console.log(name, fixed.ticks, 'gt,', entries, 'entries, runs/s', rates.map(x=>x.toFixed(1)));
}
