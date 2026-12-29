# CSIS2083 Simple Computer System Simulator

## Requirements covered
- Four CPU registers: R0, R1, R2, R3
- Sixteen memory locations: address 0 to 15
- Arithmetic: ADD and SUB
- Logical operations: AND, OR and NOT
- Comparison: CMP (sets ZERO and NEGATIVE flags)
- Program counter (PC)
- Fetch/decode/execute instruction cycle
- INPUT and OUTPUT
- HALT
- Validation for invalid registers, memory addresses, operands, jump targets and numeric input
- Execution trace showing PC, registers, memory and flags after each instruction

## Requirements
Python 3.9 or later. No external packages are required.

## Run
Open a terminal in this folder and run:

```bash
python simulator.py
```

Run a different assembly program:

```bash
python simulator.py input_example.asm
```

Hide the trace:

```bash
python simulator.py example.asm --quiet
```

## Instruction reference

| Instruction | Format | Meaning |
|---|---|---|
| LOAD | `LOAD register, value` | Load an integer, register value, or `[memory_address]` into a register |
| STORE | `STORE address, register` | Copy a register value to memory |
| MOV | `MOV destination, source` | Copy one register to another |
| ADD | `ADD destination, left, right` | Add two values |
| SUB | `SUB destination, left, right` | Subtract right from left |
| AND | `AND destination, left, right` | Bitwise AND |
| OR | `OR destination, left, right` | Bitwise OR |
| NOT | `NOT register` | Invert all 16 bits in a register |
| CMP | `CMP left, right` | Compare values; sets ZERO and NEGATIVE flags |
| INPUT | `INPUT register` | Read an integer from the keyboard |
| OUTPUT | `OUTPUT value` | Display a register or integer value |
| JMP | `JMP instruction_index` | Unconditionally jump to an instruction index |
| JZ | `JZ instruction_index` | Jump when ZERO flag is true |
| HALT | `HALT` | Stop program execution |

Comments begin with `#` or `;`. Commas between operands are optional.
Memory references in LOAD use square brackets, for example `LOAD R1, [5]`.
Jump targets are zero-based instruction indexes after blank lines and comments are removed.

## Example program walkthrough
`example.asm` loads 10 and 20, adds them into R3, stores the result in memory address 5, outputs it, compares it with 30 and conditionally jumps to HALT.

Expected output includes:

```text
OUTPUT: 30
Program halted successfully.
```

Expected final values:
- R1 = 10
- R2 = 20
- R3 = 30
- Memory[5] = 30
- ZERO flag = True after CMP R3, 30
- HALTED = True

## Notes / design choices
- Values are represented as signed 16-bit integers (-32768 to 32767).
- The PC identifies the next instruction index. It increments before an instruction's effect; JMP/JZ may replace it with a target index.
- The simulator executes instructions sequentially until HALT or an error occurs.
- A maximum of 1000 executed instructions prevents accidental infinite loops.
- This is an educational model, not a full commercial CPU. It does not model clock cycles, cache, pipelines, interrupts or binary machine-code encoding.

## Suggested test cases
1. Addition: `LOAD R1, 10`; `LOAD R2, 20`; `ADD R3, R1, R2`; expect R3 = 30.
2. Subtraction: load 20 and 7; `SUB R3, R1, R2`; expect R3 = 13.
3. Memory: `STORE 5, R1`; `LOAD R2, [5]`; expect R2 equals R1.
4. Comparison: `CMP R1, R2`; equal operands should set ZERO = True.
5. Input/output: enter 12, add 5 and output; expect 17.
6. Invalid register: `LOAD R9, 1`; expect an invalid-register error.
7. Invalid memory: `STORE 16, R1`; expect an out-of-range error.
8. Halt: execute `HALT`; expect execution to stop.
