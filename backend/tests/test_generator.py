"""The hazard-targeted program generator in index.html.

Every generated program must assemble, finish, show the hazard it is named for,
and get faster when its matching solution is switched on.
"""
import json
from pathlib import Path

import pytest

quickjs = pytest.importorskip('quickjs')

from simulator.analysis import run_program

HTML = (Path(__file__).resolve().parents[2] / 'index.html').read_text(encoding='utf8')
ctx = quickjs.Context()
ctx.eval(HTML[HTML.index('/* ================= PROGRAM GENERATOR'):HTML.index('/* ================= END PROGRAM GENERATOR')])
CASES = json.loads(ctx.eval('JSON.stringify(GEN_CASES)'))
SIZES = (6, 12, 24)


def generate(key, size):
    return ctx.eval(f'generatedProgram({json.dumps(key)}, {size})')


def merge(a, b):
    c = json.loads(json.dumps(a))
    for k, v in b.items():
        if isinstance(v, dict):
            c.setdefault(k, {}).update(v)
        else:
            c[k] = v
    return c


def before_after(key, size):
    src, c = generate(key, size), CASES[key]
    a = run_program(src, c['base'], with_compare=False)
    assert not a['errs'], a['errs']
    b = run_program(src, merge(c['base'], c['fix']), with_compare=False)
    return a, b


@pytest.mark.parametrize('key', list(CASES))
def test_program_is_valid_and_its_solution_helps(key):
    for size in SIZES:
        a, b = before_after(key, size)
        assert not a['trunc'] and not a['sim']['limit'] and not b['sim']['limit']
        assert len(a['prog']) <= 24
        assert b['sim']['cycles'] < a['sim']['cycles'], f'{key} size {size}: the fix saved nothing'


@pytest.mark.parametrize('key', ['s-mul', 's-mem', 's-alu'])
def test_structural_programs_have_no_data_or_control_hazards(key):
    for size in SIZES:
        a, _ = before_after(key, size)
        st = a['sim']['st']
        assert a['hazards'] == []                                  # nothing in the dependency graph
        assert st['STRUCT'] > 0
        assert st['RAW'] == st['WAR'] == st['WAW'] == st['CTRL'] == 0


def test_raw_chain_has_only_raw():
    for size in SIZES:
        a, b = before_after('d-raw', size)
        assert {h['t'] for h in a['hazards']} == {'RAW'}
        st = a['sim']['st']
        assert st['RAW'] > 0 and st['WAR'] == st['WAW'] == st['STRUCT'] == st['CTRL'] == 0
        assert b['sim']['st']['RAW'] < st['RAW']


def test_false_dependency_program_is_fixed_by_renaming():
    for size in SIZES:
        a, b = before_after('d-false', size)
        assert {'WAR', 'WAW'} <= {h['t'] for h in a['hazards']}
        assert a['sim']['st']['WAR'] + a['sim']['st']['WAW'] > 0
        assert b['sim']['st']['WAR'] + b['sim']['st']['WAW'] == 0


def test_blocking_program_is_fixed_by_out_of_order_issue():
    for size in SIZES:
        a, b = before_after('d-ooo', size)
        assert a['sim']['st']['ORDER'] > 0 and b['sim']['st']['ORDER'] == 0


def test_control_programs():
    for size in SIZES:
        a, b = before_after('c-loop', size)
        assert a['sim']['st']['CTRL'] > 0 and b['sim']['st']['CTRL'] == 0
        assert b['sim']['mispred'] <= 2                            # the loop branch is learned
        a, b = before_after('c-alt', size)
        assert a['sim']['st']['CTRL'] > 0
        assert b['sim']['mispred'] >= b['sim']['branches'] // 2    # the alternating branch is not


def test_combined_program_has_all_three_classes():
    for size in SIZES:
        a, _ = before_after('all', size)
        st = a['sim']['st']
        assert st['STRUCT'] > 0 and st['RAW'] > 0 and st['WAW'] + st['WAR'] > 0 and st['CTRL'] > 0


def test_other_patterns_still_generate_valid_programs():
    for key in ('mix', 'raw', 'ilp', 'memory', 'loop'):
        for size in SIZES:
            r = run_program(generate(key, size), {}, with_compare=False)
            assert not r['errs'] and not r['trunc']
