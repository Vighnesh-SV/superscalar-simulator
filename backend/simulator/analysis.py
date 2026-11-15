"""Static hazard analysis and performance comparisons."""
from .assembler import parse, execute
from .scheduler import simulate, summary, make_config, UNAME

NO_SOLUTIONS = {'fwd': False, 'rename': False, 'ooo': False, 'pipe': False, 'bp': 'stall'}
ALL_SOLUTIONS = {'fwd': True, 'rename': True, 'ooo': True, 'pipe': True, 'bp': '2bit'}


def static_hazards(prog):
    """Every RAW / WAR / WAW / control hazard visible in the program text."""
    out, seen = [], set()
    last_writer = {}
    readers_since_write = {r: [] for r in range(1, 16)}

    def add(t, i, j, r):
        k = (t, i, j, r)
        if k not in seen:
            seen.add(k)
            out.append({'t': t, 'i': i, 'j': j, 'r': r})

    for j, J in enumerate(prog):
        srcs = list(dict.fromkeys(r for r in J['srcs'] if r))
        for r in srcs:
            if r in last_writer:
                add('RAW', last_writer[r], j, r)
        dest = J['dest']
        if dest:
            if dest in last_writer:
                add('WAW', last_writer[dest], j, dest)
            for i in readers_since_write[dest]:
                add('WAR', i, j, dest)
            readers_since_write[dest].clear()
        for r in srcs:
            readers_since_write[r].append(j)
        if dest:
            last_writer[dest] = j
        if J['kind'] in ('B', 'J'):
            add('CTRL', j, j, 0)
    return out


def dependency_graph(prog):
    """Nodes and edges in a plain format (for reports or other front ends)."""
    nodes = [{'id': i, 'label': f'I{i + 1}', 'text': I['text'], 'unit': UNAME[I['type']]} for i, I in enumerate(prog)]
    edges = [{'from': h['i'], 'to': h['j'], 'type': h['t'], 'reg': f'R{h["r"]}'}
             for h in static_hazards(prog) if h['t'] != 'CTRL']
    return {'nodes': nodes, 'edges': edges}


def compare(prog, trace, cfg, widths=(1, 2, 4, 8)):
    """Compare non-pipelined execution, issue widths, and hazard solutions."""
    def run(over):
        return summary(simulate(prog, trace, make_config({**cfg, **over})))

    # A non-pipelined processor completes all stages of one dynamic instruction
    # before beginning the next. This uses the same architectural trace and EX
    # latencies as the pipeline runs, so the comparison isolates overlap.
    nonpiped_cycles = sum(3 + (1 if I['type'] == 'BR' else cfg['lat'][I['type']])
                          for I in (prog[t['pc']] for t in trace))
    nonpiped = {
        'cycles': nonpiped_cycles,
        'instructions': len(trace),
        'cpi': nonpiped_cycles / max(1, len(trace)),
        'ipc': len(trace) / max(1, nonpiped_cycles),
    }

    wr = [{'w': w, 'r': run({'width': w})} for w in widths]
    base = wr[0]['r']['cycles']
    for x in wr:
        x['speedup'] = base / x['r']['cycles']
        x['speedup_vs_nonpipelined'] = nonpiped_cycles / x['r']['cycles']
        x['efficiency'] = x['speedup'] / x['w']
    sols = [('No solutions (stall only)', NO_SOLUTIONS),
            ('+ Forwarding', {**NO_SOLUTIONS, 'fwd': True}),
            ('+ Renaming', {**NO_SOLUTIONS, 'rename': True}),
            ('+ Out-of-order', {**NO_SOLUTIONS, 'ooo': True}),
            ('+ Pipelined units', {**NO_SOLUTIONS, 'pipe': True})]
    if any(I['kind'] == 'B' for I in prog):
        sols.append(('+ 2-bit prediction', {**NO_SOLUTIONS, 'bp': '2bit'}))
    sols.append(('All solutions', ALL_SOLUTIONS))
    return {'nonpipelined': nonpiped, 'widths': wr,
            'solutions': [{'l': l, 'r': run(o)} for l, o in sols]}


def run_program(source, cfg_over=None, with_compare=True):
    """Assemble, execute and simulate. The single entry point used by the API and CLI."""
    p = parse(source)
    if p['errs']:
        return {'errs': p['errs']}
    cfg = make_config(cfg_over)
    ex = execute(p['prog'])
    sim = simulate(p['prog'], ex['trace'], cfg)
    out = {'errs': [], 'cfg': cfg, 'prog': p['prog'], 'trace': ex['trace'], 'trunc': ex['trunc'],
           'final': {'regs': ex['regs'], 'mem': ex['mem']},
           'sim': sim, 'hazards': static_hazards(p['prog'])}
    if with_compare:
        out['compare'] = compare(p['prog'], ex['trace'], cfg)
    return out
