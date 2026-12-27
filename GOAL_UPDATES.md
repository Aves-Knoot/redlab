# Research goals informed by prior work

This is the living research addendum to [the original brief](REDSTONE_GOAL.md). All 25 sections and milestone gates still apply. Workstream E maintains the evidence, priority and acceptance tests below. The lead integrates changes. Update this file when new evidence changes the next experiment, keeping a dated explanation and preserving unsuccessful results.

## 2026-12-27 · Test both halves of an evolved door

**Priority 1 for the 2×3 campaign.** Compare evolutionary search with the existing mechanical search under the same output contract. [Jogobeny's project](https://github.com/jogobeny/Minecraft-Piston-Door-Optimization-via-Evolutionary-Algorithms/tree/f0d66354d89517cd032a2ed75afb1a5ff957af24) already evolves a three-high piston door half. Its [fitness code](https://github.com/jogobeny/Minecraft-Piston-Door-Optimization-via-Evolutionary-Algorithms/blob/f0d66354d89517cd032a2ed75afb1a5ff957af24/src/pipeline.py#L120-L197) rewards the best boundary column in two snapshots. The central research question is how often that signal survives assembly, timing and reset.

1. Retain a reproducible upstream comparison or a clearly labeled reimplementation of its scoring rule. Log the source revision, platform, seed, evaluation budget, unique candidates, runtime and duplicates. Compare equal budgets against random sampling, local mutation and the current mechanical search. Report each platform separately.
2. Use partial column credit for exploration. Track how many high-scoring halves still work in pairs under a single ordinary input. Test independent sides as well as reflections. Save the smallest mismatch between the partial score and the full assembly.
3. Accept a campaign finalist only after checking the six closed and six cleared positions, complete reset, and every counted support. Compare order-level traces with Java 26.3 across eight transforms, two locations and at least two input intervals. Include placement and reload evidence. Keep missing checks explicit.
4. Record occupied blocks, swept dimensions and latency separately. Distinguish a reproduced half, a functioning door, benchmark improvement and a record. Require matching public rules and current evidence before a record comparison.

The direction-sensitive failure in [the local three-piston control](fixtures/doors/README.md) motivates the paired test. The comparison is pending until measured.
