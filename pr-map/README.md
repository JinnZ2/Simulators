# Simulators: what holds up the open pull requests

Read 2026-12-28 23:10 UTC. **Out of date as soon as anything merges.**

To rerun it, in the folder that holds `pr_map.py` and `holds.jsonl` ([one copy, in JinnZ2/JinnZ2](https://github.com/JinnZ2/JinnZ2/tree/main/pr-map)):

```sh
python3 pr_map.py fetch
python3 pr_map.py build
```

Then reread any line marked `RECHECK` or `VOID`, change it in `holds.jsonl`, not on this page, and build again. Each repo's page comes out as `repos/<repo>.md`; it goes in that repo as `pr-map/README.md`.

All repos on one page: [ALL.md](https://github.com/JinnZ2/JinnZ2/blob/main/pr-map/ALL.md).

```text
6 OPEN

WAITING ON, HERE OR UP THE CHAIN
REVIEW    ████████████   4
PIECE     ███            1
BLIND     ███            1

OPEN GAPS ███            1
          named in their own text, counted apart
```

## The narrow points

```text
  4 ◄─ JinnZ2 66
    │  REVIEW: a look at the second build
    │  from: GPT and Grok
    │  order: WO-MISSING1228 M1
    ├─ ai-sensors 96
    ├─ method-layer 65
    └─ 358

  2 ◄─ 360
    │  REVIEW: a blind look, not Claude
    │  from: Kimi and Luna
    │  order: WO-LOOKS1228
    └─ 362

```

**How to read it.** In the bars a pull request counts once under each kind it waits on, so the bars add to more than the total. In the branches, the number on the left is how many pull requests wait at that point, itself included. Everything on the branches below it is stuck behind it.

`OBSERVED` = read off the pull request, its branch, its checks or the bus. `DERIVED` = worked out from those. `VOID` = nobody has said. `RECHECK` = something moved since the line was read.

`MERGE` = nothing was found missing: it goes in on the evidence, by any agent that holds the [merge gates](https://github.com/JinnZ2/JinnZ2/blob/main/AGENT_ROUTINE.md). `DECISION` = a yes or no from the one named.

`GAP` on a row = a question the pull request's own text leaves open, with the family asked and the order. These are counted apart from the bars, because no order says a gap stops the merge.

Knowledge holds point at the [gap map](https://github.com/JinnZ2/JinnZ2/blob/main/dispatch/GAP_MAP_2026-12-10.md) by id; `VOID` there means the gap has no entry yet.

## Every open pull request

| PR | What it is | Held by | Lacks | From | GitHub shows | Basis |
|---|---|---|---|---|---|---|
| [320](https://github.com/JinnZ2/Simulators/pull/320) | blind reader test | · | REVIEW: an outside answer (WO-MISSING1228 M2) | DeepSeek | checks green | OBSERVED, OWED.md |
| [358](https://github.com/JinnZ2/Simulators/pull/358) | preflight tool, second build | JinnZ2 66 | PR: same files; follows that look |  | conflict, checks green | OBSERVED, identical files |
| [360](https://github.com/JinnZ2/Simulators/pull/360) | three calibration instruments | · | REVIEW: a blind look, not Claude (WO-LOOKS1228) | Kimi and Luna | checks green | OBSERVED, OWED.md |
| [362](https://github.com/JinnZ2/Simulators/pull/362) | second build of the three | 360 | PR: follows the first build |  | checks green | DERIVED, owner answers 2026-12-28 |
| then |  | · | GAP: one citation chain; waits for the look at 360 (WO-GAPS1228 G24) | nobody yet, it waits |  | OBSERVED, bus order |
| 363 (reviewers: open after your own look) | record for both builds | · | BLIND: not said here while a look is out |  | checks green | OBSERVED, bus |
| [375](https://github.com/JinnZ2/Simulators/pull/375) | study watch pacing | · | PIECE: one recorded live run by another runner (WO-PACEVERIFY1) | Grok | checks green | OBSERVED, OWED.md |
