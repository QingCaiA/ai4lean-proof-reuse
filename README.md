# Proof reuse under refactoring

[中文指南](README.zh-CN.md) · [Historical data](data/README.md) · [Lean example](Example.lean) · [CI](.github/workflows/verify.yml)

This project measures how refactoring changes proof dependencies in Lean. It follows value references between theorems (T), extends the search through the values of arbitrary declarations (V), or includes type references as well (E). Each traversal can be summarized by theorem name or by file.

A small Lean project isolates the effect of splitting a conjunction. The historical calculation reproduces six summary rows from the archived Mathlib #24415 graph.

This self-contained kit reproduces a small part of *Measuring Proof Reuse
Under Refactoring* (local revision, 2026-12-26). It includes two original
theory modules, a new teaching example and one real archived Mathlib
graph. No private archives, API keys, model calls or Mathlib installation.

## Run from an extracted, writable folder

**No installation.** Open [ProofReuse.html](ProofReuse.html) locally in a
recent browser. The Chinese page recomputes the six historical rows using
breadth-first search and enumerates every query pair. No network access
or Lean is needed. Optional rebuild with Node 22+ from this directory
using `node browser/build.cjs` followed by `node browser/check.cjs`.
The regenerated page is written to `results/ProofReuse.html`.

**Python 3.11+ only.** From this folder run the following to recompute all
six rows for Mathlib #24415. Substitute `python3` or `py -3` if needed.

```sh
python -I -B -X utf8 verify.py --data-only
```

**Full mini experiment.** Add the official [Lean 4.19.0 toolchain](https://github.com/leanprover/lean4/releases/tag/v4.19.0).
With [elan](https://github.com/leanprover/elan), run
`elan toolchain install leanprover/lean4:v4.19.0` once. Otherwise extract
the release and append `--lean "/path/to/bin/lean"` (or `lean.exe` on Windows).

```sh
python -I -B -X utf8 verify.py
```

Expect exit code 0 and `PASS full`. The JSON receipt is
`results/full.json`, or `results/data-only.json` for the first command.
Full mode fails if Lean is missing. It uses a new temporary directory
and the bundled standard library. The first use of elan can download the
compiler. Subsequent checks can run offline. Only trusted sources should
be executed. Both scripts use only the Python standard library.

To inspect the three pairs run `python -I -B -X utf8 historical.py`.
Add `--json` for the complete lists including 22 mode-specific changes.
This standalone command checks the graph, roots and result tables. The
unified runner also checks the distribution manifest and runs tests.

## Dependency counts after splitting a conjunction

Both endpoints come from [Facts.lean](Facts.lean). Compare the proof
bodies in [Example.lean](Example.lean).

```text
Packed.direct  → Packed.pair → Facts.right and Facts.left
Packed.chain   → Packed.pair → Facts.right and Facts.left
               → bridge (def) → Facts.left

Split.direct   → Facts.right
Split.chain    → Facts.right
               → bridge (def) → Facts.left
```

Count each reachable external theorem once per client. T follows value
references between theorems, V follows values through any declaration,
and E also follows type references. The file label is the endpoint's
owning module. Repeated paths do not multiply a link.

| Mode | Name links, packed → split | File links | Client losing `Facts.left` |
|---|---:|---:|---|
| T | 4 → 2 | 2 → 2 | direct and chain |
| V | 4 → 3 | 2 → 2 | direct |
| E | 4 → 3 | 2 → 2 | direct |

[Audit.lean](Audit.lean) checks equality of the client types, replays all
25 declarations (19 theorems, 6 definitions) against a fresh Std base,
audits transitive axioms and extracts references from the compiled
declarations. Only `propext`, `Classical.choice` and `Quot.sound` are allowed.
The eight example declarations must use none. The example illustrates
the mechanism. Its two clients do not produce the historical counts.

## Recompute the historical result

The comparison uses the #24415 child source and an experimental split of
one private conjunction. The c1 export is frozen at the declaration and
edge level. Every run recomputes reachability and rankings from that graph.

| Mode | Name links on 12 corollaries | Roots changed out of 87 | Strict reversals on 65 fixed clients |
|---|---:|---:|---:|
| T | 49,422 → 49,404 | 12 | 3 / 9,238,551 |
| V | 94,680 → 94,678 | 1 | 0 / 32,703,828 |
| E | 96,052 → 96,050 | 1 | 0 / 33,730,791 |

In all three modes the **file sets agree for every one of the 87 roots**.
Omitting `le_add_self` goes from 48 to 54 successes in T. Omitting
`nnnorm_zero` stays at 52. This is one strict reversal, with no ties.
These synthetic post hoc comparisons do not measure real search quality,
logical necessity or causal effects on AI performance. The kit does not
compile historical Mathlib or certify extraction. See [source records](data/README.md).

## What is checked

* [ComponentLoss](ComponentLoss.lean) proves that for nested demands
  file sets agree exactly when retained names represent every removed
  name's file. [Separation](Separation.lean) proves single-omission and
  separating-suite results. Both are byte-identical copies from the
  paper's `evidence/bridge-theory/` and `sensitivity/theory/` respectively.
  Lean proves the general statements. Python checks finite observations.
  The extractor and Python code are outside the scope of the Lean proofs.
* The verifier compares per-root searches to root-bit propagation, and
  grouped score comparisons to individual changed queries. It checks
  identities and totals. [Unit tests](tests/test_historical.py) include
  a cycle, ambiguous ownership, a type-only edge, damaged input, a wrong
  identity and a brute-force ranking oracle. Full mode also rejects three
  disposable controls with a proof hole, a fresh axiom and a different
  client statement.
* `SHA256SUMS` detects drift against the supplied manifest. Authenticity
  requires a trusted out-of-band digest. Keep the original kit intact.
  An intentional source edit will fail this check.
* With Actions enabled, push, pull request and manual dispatch run the
  [Linux workflow](.github/workflows/verify.yml). It also compares the
  standalone and unified outputs and saves the JSON receipt. To report a
  replication, share the manifest digest, OS, Python and Lean versions,
  command and first mismatch or receipt. Review logs for personal paths
  before sharing. The local verifier does not transmit your results.

Research direction by QingCaiA. OpenAI Codex implemented the experiment,
proofs and checks. This kit does not claim external human review. Upstream
Mathlib credits, license and experimental changes are documented in
[data](data/README.md). No new license is granted on behalf of third parties.
