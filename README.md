# Superscalar CPU Instruction Scheduling and Performance Simulator

**Live demo:** https://vighnesh-sv.github.io/superscalar-simulator/

This Computer Architecture and Organization project models a superscalar processor executing a simplified RISC-style program. It detects dependencies and resource conflicts, schedules instructions cycle by cycle, and compares a non-pipelined processor with 1-, 2-, 4- and 8-issue pipelines. The simulator reports cycles, CPI, IPC, utilization, issue-width speedup and measured hazard effects.

## Run the simulator

For the full application, use Windows PowerShell or Command Prompt:

```bat
cd backend
python -m venv .venv
.venv\Scripts\activate
python -m pip install -r requirements.txt
python -m uvicorn app:app --port 8000
```

Open http://127.0.0.1:8000. The header should say **Engine: Python backend**. The API reference is at http://127.0.0.1:8000/docs. On Windows, `run.bat` creates the project virtual environment and installs runtime dependencies on first use; `setup.bat` can also be run directly. To stop a server started with `run.bat`, press **Ctrl+C**; if Command Prompt asks `Terminate batch job (Y/N)?`, answer **Y**.

Without Python, open `index.html` directly or use the live demo. The browser engine supports simulation, error mode, diagnosis, A/B setup comparisons and local CSV reports. Saving experiments requires the backend.

Use **Generate** beside the sample selector to build a program from a short questionnaire. Programs are grouped by hazard class: structural (multiplier, load/store unit, ALUs), data (RAW chain, WAR/WAW, a stalled instruction blocking others), control (counted loop, alternating if/else), or all three together. Each program is written so that one hazard dominates. After it runs, a note under the editor gives the cycle count without and with the matching solution and a button that switches the solution on. The earlier general patterns remain under "Other patterns".

## What it models

- Assembly operations: ADD, SUB, AND, OR, XOR, SLT, ADDI, SUBI, ANDI, ORI, MUL, DIV, LW, SW, BEQ, BNE, BLT, J, NOP and HALT.
- Registers R0–R15, with R0 fixed at zero; 64 memory words initialized to their word index plus one; addresses wrap modulo 64; arithmetic wraps to signed 32-bit values.
- Five conceptual stages: fetch, decode/rename, issue queue, execute and in-order write-back/commit.
- Configurable issue width, functional-unit counts and latencies, issue queue size, reorder buffer size, forwarding, register renaming, out-of-order issue, pipelined units and branch prediction.
- Animated cycle view, timing diagram, source-level dependency graph, dynamic issue-level parallelism view, stall diagnosis and measured hardware-fix suggestions.
- Data hazard error mode, which removes RAW/WAR/WAW interlocks and compares expected with unsafe register and memory results. Structural protection and the reference branch path remain fixed; branch outcome differences are reported but do not redirect the unsafe run.
- Performance comparisons against a non-pipelined baseline and across issue widths. The non-pipelined model completes IF, ID, EX and WB for each instruction before starting the next. Its cycle count is the sum of `3 + EX latency` for every dynamically executed instruction. Speedups are reported against both the non-pipelined model and the 1-issue pipeline; width efficiency is the 1-issue speedup divided by issue width.
- Best possible schedule: the fewest cycles any processor could need for the run, given only the program's true dependencies and execute latencies (unlimited units, perfect branch prediction). Reported overall and per issue width, with the longest dependency chain highlighted in the graph.
- Width comparison with units scaled: each width is also run with at least that many units of every type, which separates the program's limit from the hardware's limit.
- Issue width × execution units heatmap: 16 re-simulated combinations showing where extra hardware stops helping.
- A/B comparisons of hardware configurations on the same program, with cycles, IPC, utilization and speedup.
- Setup B can use a preset or a custom configuration with editable issue width, unit counts and latencies, queue sizes, branch handling, and hazard solutions.
- Name and save either A or B hardware configurations in browser storage; saved configurations can be selected on either side of a comparison.
- Printable report: **Report (PDF)** opens a clean A4 report of the current run (summary, program and settings, dependency graph, hazards, schedule, stall causes, width comparison, solution comparison, conclusions). Use the browser's Save as PDF. Works in either engine.
- CSV data export with run metrics and per-instruction timing in either engine; saved experiments use SQLite in the backend.

The simulator is an instructional model, not a complete commercial CPU or a binary-compatible MIPS implementation. Programs stop after 400 dynamically executed instructions; scheduling stops at 4,000 cycles. Incomplete runs are marked in the UI and report.

## Backend API

| Endpoint | Purpose |
|---|---|
| `POST /api/assemble` | Parse instructions and return source-level hazards and graph data |
| `POST /api/simulate` | Run the configured pipeline and return cycle snapshots |
| `POST /api/error-mode` | Compare reference results with data-hazard interlocks removed |
| `POST /api/compare` | Compare non-pipelined execution, issue widths and hazard settings |
| `POST /api/sweep` | Cycles for every issue width × unit count combination |
| `POST /api/report` | Download performance and per-instruction timing as CSV |
| `GET/POST/DELETE /api/experiments` | List, save and delete named experiment records |
| `GET /api/samples`, `/api/config/default`, `/api/health` | Read samples, defaults and service status |

## Tests

From the repository root, install development dependencies and run:

```bash
python -m pip install -r backend/requirements-dev.txt
python -m pytest backend/tests -q
```

The suite covers hand-traced scheduler cases, Python/JavaScript cycle-by-cycle parity across sample programs and hardware settings, API behavior, non-pipelined metrics, and data-hazard error results.

## Project files

- `index.html` — standalone browser application and JavaScript simulator.
- `backend/simulator/` — Python assembler, scheduling engine, analysis and error-mode evaluation.
- `backend/app.py` — FastAPI endpoints and SQLite experiment storage.
- `backend/tests/` — engine, parity and API tests.
- `setup.bat` / `run.bat` — Windows virtual-environment setup and backend launcher.
- `Dockerfile`, `docs/Deploying.md` — putting the backend online so the live demo can use it.
- `.github/workflows/tests.yml` — runs the test suite on every push and pull request.
- `docs/Planned-Features.docx` — original planning snapshot; see `docs/Project-Status.md` for current implementation status.

## Team workflow

```bash
git clone https://github.com/Vighnesh-SV/superscalar-simulator.git
cd superscalar-simulator
git checkout -b your-feature
```

Run the checks above, commit your work on the branch, push it, and open a pull request. The GitHub Pages demo updates when changes reach `main`.
