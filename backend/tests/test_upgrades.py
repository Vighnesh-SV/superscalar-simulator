"""Best-possible schedule, scaled units, reorder buffer size, width x units sweep."""
import itertools
import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from simulator.analysis import ideal_schedule, run_program, sweep
from simulator.assembler import execute, parse
from simulator.errors import unsafe_data_results
from simulator.samples import SAMPLES
from simulator.scheduler import make_config

ALL_ON = {'fwd': True, 'rename': True, 'ooo': True, 'pipe': True, 'bp': '2bit'}


def trace_of(src):
    prog = parse(src)['prog']
    return prog, execute(prog)['trace']


# ---------- dependencies recorded in the trace ----------
def test_trace_records_true_dependencies():
    _, tr = trace_of('ADDI R1, R0, 5\nADD R2, R1, R1\nADD R1, R0, R0\nADD R3, R1, R2')
    assert [t['deps'] for t in tr] == [[], [0], [], [2, 1]]      # I4 needs the *new* R1 (I3) and R2 (I2)


def test_load_depends_on_earlier_store_to_same_word():
    _, tr = trace_of('ADDI R1, R0, 9\nSW R1, 4(R0)\nLW R2, 4(R0)\nLW R3, 5(R0)')
    assert tr[2]['deps'] == [1] and tr[3]['deps'] == []


# ---------- best possible schedule ----------
def test_ideal_single_instruction_is_five_cycles():
    prog, tr = trace_of('ADD R1, R2, R3')
    assert ideal_schedule(prog, tr, make_config())['cycles'] == 5


def test_ideal_independent_work_needs_only_the_slowest_instruction():
    prog, tr = trace_of('ADD R1, R0, R0\nMUL R2, R0, R0\nLW R3, 0(R0)\nADD R4, R0, R0')
    ideal = ideal_schedule(prog, tr, make_config())           # MUL = 3 EX cycles
    assert ideal['critical_path'] == 3 and ideal['cycles'] == 7 and ideal['path'] == [1]


def test_ideal_chain_adds_latencies_and_reports_the_path():
    prog, tr = trace_of('ADDI R1, R0, 1\nMUL R2, R1, R1\nADD R3, R2, R2\nADD R9, R0, R0')
    ideal = ideal_schedule(prog, tr, make_config())           # 1 + 3 + 1
    assert ideal['critical_path'] == 5 and ideal['cycles'] == 9 and ideal['path'] == [0, 1, 2]


def test_ideal_with_width_limits_how_fast_instructions_enter():
    src = '\n'.join(f'ADD R{i}, R0, R0' for i in range(1, 9))  # 8 independent 1-cycle ops
    prog, tr = trace_of(src)
    cfg = make_config()
    assert [ideal_schedule(prog, tr, cfg, w)['cycles'] for w in (1, 2, 4, 8)] == [12, 8, 6, 5]


def test_no_configuration_beats_the_ideal_schedule():
    for src in SAMPLES.values():
        prog, tr = trace_of(src)
        for w, ooo, units in itertools.product((1, 2, 4, 8), (False, True), (1, 4)):
            cfg = {**ALL_ON, 'ooo': ooo, 'width': w, 'window': 32, 'units': dict.fromkeys(['ALU', 'MUL', 'MEM', 'BR'], units)}
            r = run_program(src, cfg, with_compare=False)
            full = make_config(cfg)
            assert r['sim']['cycles'] >= ideal_schedule(prog, tr, full, w)['cycles'] >= ideal_schedule(prog, tr, full)['cycles']


# ---------- units scaled with width ----------
def test_scaled_units_remove_the_hardware_limit():
    r = run_program(SAMPLES['Independent ops (high ILP)'], {})   # default: 2 ALU, 1 MUL, 1 LSU
    rows = {x['w']: x for x in r['compare']['widths']}
    assert rows[1]['scaled']['cycles'] == rows[1]['r']['cycles']            # nothing to scale at width 1
    assert rows[8]['scaled']['units'] == {'ALU': 8, 'MUL': 8, 'MEM': 8, 'BR': 8}
    assert rows[8]['scaled']['cycles'] < rows[8]['r']['cycles']             # fixed units were the limit
    assert all(x['scaled']['cycles'] >= x['ideal_cycles'] for x in rows.values())
    assert all(x['scaled']['cycles'] <= x['r']['cycles'] for x in rows.values())


def test_dependency_chain_gains_nothing_even_with_scaled_units():
    r = run_program(SAMPLES['Dependency chain (no ILP)'], ALL_ON)
    assert len({x['scaled']['cycles'] for x in r['compare']['widths']}) == 1
    assert r['compare']['ideal']['cycles'] == r['compare']['widths'][-1]['scaled']['cycles']


# ---------- reorder buffer ----------
def test_small_reorder_buffer_stalls_decode():
    src = 'MUL R1, R2, R3\n' + '\n'.join(f'ADD R{i}, R0, R0' for i in range(2, 14))
    cfg = {**ALL_ON, 'width': 4, 'lat': {'MUL': 10}, 'units': {'ALU': 4}}
    big = run_program(src, {**cfg, 'rob': 64}, with_compare=False)['sim']
    small = run_program(src, {**cfg, 'rob': 4}, with_compare=False)['sim']
    assert big['st']['ROBFULL'] == 0
    assert small['st']['ROBFULL'] > 0 and small['cycles'] > big['cycles']
    assert small['committed'] == big['committed'] == 13
    assert any(r['k'] == 'ROBFULL' for s in small['snaps'] for r in s['reasons'].values())


def test_reorder_buffer_never_holds_more_than_its_size():
    for rob in (4, 6, 9):
        s = run_program(SAMPLES['Dot product loop'], {**ALL_ON, 'width': 8, 'rob': rob}, with_compare=False)['sim']
        for snap in s['snaps']:
            held = len(snap['ID']) + len(snap['IS']) + len(snap['ROB']) + sum(len(u['ids']) for u in snap['EX'])
            assert held <= rob
        assert not s['limit'] and s['committed'] > 0


def test_default_reorder_buffer_does_not_change_sample_results():
    for src in SAMPLES.values():
        a = run_program(src, {'width': 4}, with_compare=False)['sim']
        b = run_program(src, {'width': 4, 'rob': 128}, with_compare=False)['sim']
        assert a['cycles'] == b['cycles'] and a['st']['ROBFULL'] == 0


# ---------- sweep ----------
def test_sweep_grid():
    prog, tr = trace_of(SAMPLES['Independent ops (high ILP)'])
    g = sweep(prog, tr, make_config(ALL_ON))
    assert g['widths'] == [1, 2, 4, 8] and g['units'] == [1, 2, 3, 4] and len(g['cells']) == 16
    cell = {(c['w'], c['k']): c for c in g['cells']}
    assert cell[(1, 1)]['speedup'] == 1
    assert cell[(8, 4)]['cycles'] < cell[(8, 1)]['cycles'] < cell[(1, 1)]['cycles']
    assert all(c['speedup'] == cell[(1, 1)]['cycles'] / c['cycles'] for c in g['cells'])


# ---------- API ----------
@pytest.fixture()
def client(tmp_path, monkeypatch):
    import app as app_module
    monkeypatch.setattr(app_module, 'DB_PATH', tmp_path / 'test.db')
    return TestClient(app_module.app)


def test_api_exposes_new_results(client):
    src = SAMPLES['Hazard showcase']
    d = client.post('/api/simulate', json={'source': src, 'config': {'rob': 8}}).json()
    assert d['cfg']['rob'] == 8 and 'deps' in d['trace'][0]
    assert d['compare']['ideal']['cycles'] <= d['sim']['cycles']
    assert len(d['compare']['sweep']['cells']) == 16 and 'scaled' in d['compare']['widths'][0]
    assert len(client.post('/api/sweep', json={'source': src}).json()['cells']) == 16
    assert client.post('/api/simulate', json={'source': src, 'config': {'rob': 2}}).status_code == 422
    csv_text = client.post('/api/report', json={'source': src}).text
    assert 'Best possible cycles' in csv_text and 'Speedup with units scaled' in csv_text


# ---------- parity with the browser engine ----------
quickjs = pytest.importorskip('quickjs')
HTML = (Path(__file__).resolve().parents[2] / 'index.html').read_text(encoding='utf8')
ctx = quickjs.Context()
ctx.eval(HTML[HTML.index('const SAMPLES = {'):HTML.index('/* ================= STATE')] + r"""
function upRun(src,cfgJson){
  const cfg=JSON.parse(cfgJson), p=parse(src), ex=execute(p.prog), s=simulate(p.prog,ex.trace,cfg);
  const u=simulate(p.prog,ex.trace,Object.assign({},cfg,{unsafe:true}));
  return JSON.stringify({trace:ex.trace, cycles:s.cycles, st:s.st, ideal:idealSchedule(p.prog,ex.trace,cfg),
    idealW:[1,2,4,8].map(w=>idealSchedule(p.prog,ex.trace,cfg,w)),
    unsafe:unsafeDataResults(p.prog,u,{regs:ex.regs,mem:ex.mem})});
}
""")


@pytest.mark.parametrize('name', list(SAMPLES))
def test_new_features_match_browser_engine(name):
    src = SAMPLES[name]
    for w, rob, ooo, fwd in itertools.product((1, 4, 8), (4, 7, 64), (False, True), (False, True)):
        cfg = make_config({'width': w, 'rob': rob, 'ooo': ooo, 'fwd': fwd, 'rename': ooo, 'pipe': fwd})
        js = json.loads(ctx.eval(f'upRun({json.dumps(src)}, {json.dumps(json.dumps(cfg))})'))
        r = run_program(src, cfg, with_compare=False)
        prog, tr = r['prog'], r['trace']
        u = run_program(src, {**cfg, 'unsafe': True}, with_compare=False)
        py = {'trace': tr, 'cycles': r['sim']['cycles'], 'st': r['sim']['st'],
              'ideal': ideal_schedule(prog, tr, cfg),
              'idealW': [ideal_schedule(prog, tr, cfg, x) for x in (1, 2, 4, 8)],
              'unsafe': unsafe_data_results(prog, u['sim'], u['final'])}
        assert json.loads(json.dumps(py)) == js, f'{name} differs with {cfg}'
