"""Evaluate the data values produced when data-hazard interlocks are removed.

The timing schedule and control-flow trace stay fixed to the reference run.
This deliberately isolates RAW/WAR/WAW data hazards from branch recovery and
structural-resource conflicts, which remain protected by the main scheduler.
"""
from .assembler import i32, MEM_WORDS


def unsafe_data_results(prog, sim, expected):
    regs = [0] * 16
    mem = [i + 1 for i in range(MEM_WORDS)]
    values, stores, pending_stores = {}, {}, {}
    by_issue, by_commit = {}, {}
    for x in sim['all']:
        if x.wrong or x.tr is None:
            continue
        if x.s is not None:
            by_issue.setdefault(x.s, []).append(x)
        if x.wb is not None:
            by_commit.setdefault(x.wb, []).append(x)

    branch_divergences = []
    instruction_errors = []
    for cycle in range(1, sim['cycles'] + 1):
        # Match the simulator's stage order: write-back occurs before issue.
        for x in by_commit.get(cycle, []):
            if x.dest:
                regs[x.dest] = values.get(x.id, 0)
            if x.I['op'] == 'SW' and x.id in stores:
                address, value = stores[x.id]
                mem[address] = value
                pending_stores[address] = [entry for entry in pending_stores.get(address, []) if entry[0] != x.id]

        for x in by_issue.get(cycle, []):
            I = x.I
            src_values = [regs[r] if r else 0 for r in I['srcs']]
            expected_regs = sim['snaps'][cycle]['regs']
            producers = {p['r']: p['p'] for p in (x.prod or [])}
            expected_values = []
            for r in I['srcs']:
                producer = producers.get(r)
                if r and producer is not None and producer.tr is not None:
                    expected_values.append(producer.tr['result'])
                else:
                    expected_values.append(expected_regs[r] if r else 0)
            read_details = [{'register': r, 'actual': actual, 'expected': reference}
                            for r, actual, reference in zip(I['srcs'], src_values, expected_values)]
            a = src_values[0] if src_values else 0
            b = src_values[1] if len(src_values) > 1 else 0
            op, imm = I['op'], I['imm']
            result, taken = None, False
            if op == 'ADD': result = a + b
            elif op == 'SUB': result = a - b
            elif op == 'AND': result = a & b
            elif op == 'OR': result = a | b
            elif op == 'XOR': result = a ^ b
            elif op == 'SLT': result = int(a < b)
            elif op == 'ADDI': result = a + imm
            elif op == 'SUBI': result = a - imm
            elif op == 'ANDI': result = a & imm
            elif op == 'ORI': result = a | imm
            elif op == 'MUL': result = a * b
            elif op == 'DIV': result = 0 if b == 0 else int(a / b)
            elif op == 'LW':
                address = (a + imm) % MEM_WORDS
                pending = pending_stores.get(address, [])
                result = pending[-1][1] if pending else mem[address]
            elif op == 'SW':
                address = (b + imm) % MEM_WORDS
                stores[x.id] = (address, a)
                expected_address = ((expected_values[1] if len(expected_values) > 1 else 0) + imm) % MEM_WORDS
                expected_value = expected_values[0] if expected_values else 0
                if address != expected_address or a != expected_value:
                    instruction_errors.append({
                        'id': x.id, 'pc': x.pc, 'text': I['text'], 'cycle': cycle,
                        'expected': f'mem[{expected_address}] = {expected_value}',
                        'actual': f'mem[{address}] = {a}', 'reads': read_details,
                    })
                pending_stores.setdefault(address, []).append((x.id, a))
            elif op == 'BEQ': taken = a == b
            elif op == 'BNE': taken = a != b
            elif op == 'BLT': taken = a < b
            elif op == 'J': taken = True

            if result is not None:
                values[x.id] = i32(result)
                expected_result = x.tr['result']
                if values[x.id] != expected_result:
                    instruction_errors.append({
                        'id': x.id, 'pc': x.pc, 'text': I['text'], 'cycle': cycle,
                        'expected': expected_result, 'actual': values[x.id],
                        'reads': read_details,
                    })
            if x.cond and taken != x.tr['taken']:
                branch_divergences.append({
                    'id': x.id, 'pc': x.pc, 'text': I['text'], 'cycle': cycle,
                    'reference_taken': x.tr['taken'], 'unsafe_taken': taken,
                    'reads': read_details,
                })

    changed_regs = [{'register': f'R{r}', 'expected': expected['regs'][r], 'actual': regs[r]}
                    for r in range(1, len(regs)) if expected['regs'][r] != regs[r]]
    changed_mem = [{'word': i, 'expected': expected['mem'][i], 'actual': mem[i]}
                   for i in range(len(mem)) if expected['mem'][i] != mem[i]]
    return {
        'expected_regs': expected['regs'], 'actual_regs': regs,
        'changed_regs': changed_regs, 'changed_mem': changed_mem,
        'instruction_errors': instruction_errors,
        'branch_divergences': branch_divergences,
        'control_flow_reference_only': True,
        'cycles': sim['cycles'], 'complete': not sim['limit'],
    }
