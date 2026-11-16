# Current Project Status

This page supersedes the implementation-status statements in `Planned-Features.docx`. That document is retained as the original planning snapshot.

## Implemented

- Browser and Python implementations of the parser, functional reference executor, cycle-level scheduler, static dependency analysis and performance comparisons.
- IF, ID, issue queue, EX and in-order commit pipeline model with issue-width, unit and latency controls.
- RAW, WAR, WAW, structural, memory-order, width, queue, in-order-issue and conditional-branch stall accounting.
- Forwarding, renaming, out-of-order issue, pipelined units, stall/not-taken/2-bit branch handling, timing visualization, saved experiments and CSV export.
- Non-pipelined baseline, CPI/IPC, speedup versus the baseline and scalar pipeline, and issue-width efficiency.
- A/B comparison of selectable hardware profiles on the same source program, with cycles, IPC, unit utilization, issue-slot use, and speedup.
- Setup B in the A/B comparison can also be customized across issue width, unit counts and latencies, queue capacities, branch handling, forwarding, renaming, issue order and pipelining.
- Named A/B hardware configurations can be saved in browser local storage and reused in either comparison slot.
- Dynamic issue-level parallelism table showing instructions issued together and the observed dependency, ordering, or unit blockers each cycle.
- CSV run report available from both the browser engine and backend, including key metrics and per-instruction stage timing.
- Run-specific issue/fetch stall events and measured hardware-setting comparisons.
- Data-hazard error mode that removes RAW/WAR/WAW interlocks and reports changed registers, memory words, instruction results and branch-value divergences.
- Best possible (dependency-limited) schedule, overall and per issue width, with the longest dependency chain shown in the dependency graph.
- Issue-width comparison with execution units scaled to the width, alongside the fixed-unit comparison.
- Configurable reorder buffer size with its own stall reason and diagnosis entry.
- Issue width × execution units heatmap (16 re-simulated combinations).
- Dependency graph with lane-routed arrows, per-type show/hide, and hover tracing.
- In-browser program generator with hazard-targeted programs (structural, data, control, all three), each paired with the processor setup that exposes the hazard and the setting that resolves it, plus a measured before/after note. Generated programs are parsed and run by the same simulator as hand-written code.

## Model boundaries

- The functional reference trace is calculated before cycle scheduling. In error mode, the scheduler runs without data-hazard interlocks, but it compares results along the reference control-flow path. A branch whose unsafe input would change its direction is reported; the run does not refetch the altered path.
- Structural conflicts and store-to-load ordering remain protected in error mode. Error mode therefore demonstrates register data-hazard corruption, not arbitrary wrong execution from every hardware hazard.
- The reorder buffer still commits writes in order, so the mode does not demonstrate architectural WAW corruption; with in-order commit, its main wrong-value example is a stale RAW read.
- Measured fix suggestions evaluate hardware settings. They do not automatically rewrite assembly or prove that a source-level instruction reordering is safe.
- The best possible schedule assumes unlimited units, perfect branch prediction, forwarding and renaming. It is a lower bound on cycles, not a design that the simulator can be configured to reach in every case (fetch still stops at taken branches, and memory operations still issue in order).
- The reorder buffer counts instructions from decode to commit. Physical registers remain unlimited.
- The processor model uses a small fixed instruction set, 16 architectural registers, 64 wrapping memory words, 32-bit signed arithmetic, a 400-instruction execution trace limit and a 4,000-cycle scheduling limit.
- The non-pipelined reference serially completes IF, ID, EX and WB for each dynamic instruction. It is a teaching baseline, not a cycle-accurate model of a particular commercial processor.

## Still outside the implemented simulator

- Automatic safe assembly rewrites and before/after code comparison.
- Wrong-path instructions committing after disabled branch flush, with dynamically recomputed control flow.
- Project submission report, presentation slides and a prepared viva question set.

These should be presented as future extensions unless completed separately.
