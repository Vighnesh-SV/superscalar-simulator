from simulator.analysis import run_program
from simulator.errors import unsafe_data_results
from simulator.samples import SAMPLES
from simulator.scheduler import make_config, simulate


def test_unsafe_data_mode_exposes_stale_load_use_value():
    source = 'LW R1, 0(R0)\nADD R2, R1, R1'
    safe = run_program(source, with_compare=False)
    unsafe_cfg = make_config({**safe['cfg'], 'unsafe': True})
    unsafe_sim = simulate(safe['prog'], safe['trace'], unsafe_cfg)
    result = unsafe_data_results(safe['prog'], unsafe_sim, safe['final'])

    assert safe['final']['regs'][2] == 2
    assert result['actual_regs'][2] == 0
    assert result['changed_regs'] == [{'register': 'R2', 'expected': 2, 'actual': 0}]
    assert any(x['text'].startswith('ADD') and x['expected'] == 2 and x['actual'] == 0
               for x in result['instruction_errors'])


def test_unsafe_data_mode_reports_corrupted_store_values():
    safe = run_program('LW R1, 0(R0)\nSW R1, 0(R0)',
                       {'units': {'MEM': 2}}, with_compare=False)
    unsafe_cfg = make_config({**safe['cfg'], 'unsafe': True})
    unsafe_sim = simulate(safe['prog'], safe['trace'], unsafe_cfg)
    result = unsafe_data_results(safe['prog'], unsafe_sim, safe['final'])

    assert safe['final']['mem'][0] == 1
    assert result['changed_mem'] == [{'word': 0, 'expected': 1, 'actual': 0}]
    assert any(x['text'].startswith('SW') and x['expected'] == 'mem[0] = 1'
               and x['actual'] == 'mem[0] = 0' for x in result['instruction_errors'])


def test_error_mode_preserves_store_to_load_memory_order():
    safe = run_program('SW R0, 0(R0)\nLW R1, 0(R0)',
                       {'units': {'MEM': 2}}, with_compare=False)
    unsafe_cfg = make_config({**safe['cfg'], 'unsafe': True})
    unsafe_sim = simulate(safe['prog'], safe['trace'], unsafe_cfg)
    result = unsafe_data_results(safe['prog'], unsafe_sim, safe['final'])

    assert safe['final']['regs'][1] == 0
    assert result['actual_regs'][1] == 0
    assert result['changed_mem'] == []


def test_unsafe_mode_reports_branch_divergence_without_changing_reference_path():
    safe = run_program(SAMPLES['Array sum loop (branches)'], with_compare=False)
    unsafe_cfg = make_config({**safe['cfg'], 'unsafe': True})
    unsafe_sim = simulate(safe['prog'], safe['trace'], unsafe_cfg)
    result = unsafe_data_results(safe['prog'], unsafe_sim, safe['final'])

    assert result['control_flow_reference_only'] is True
    assert any(x['text'].startswith('BNE') and x['reference_taken'] != x['unsafe_taken']
               for x in result['branch_divergences'])
