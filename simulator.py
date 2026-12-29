"""
CSIS2083 Simple Computer System Simulator
A small 16-bit-style educational machine with 4 registers and 16 memory cells.

Usage:
    python simulator.py
    python simulator.py example.asm
    python simulator.py example.asm --quiet

Assembly syntax:
    LOAD R1, 10       # immediate value
    LOAD R1, [5]       # load from memory address 5
    STORE 5, R1       # store register in memory
    MOV R1, R2
    ADD R3, R1, R2
    SUB R3, R1, R2
    AND R3, R1, R2
    OR R3, R1, R2
    NOT R1
    CMP R1, R2
    INPUT R1
    OUTPUT R1
    JMP 4
    JZ 4
    HALT
"""

from dataclasses import dataclass
from pathlib import Path
import argparse
import sys

REGISTER_NAMES = ("R0", "R1", "R2", "R3")
MEMORY_SIZE = 16
WORD_MIN = -(2 ** 15)
WORD_MAX = (2 ** 15) - 1


class SimulatorError(Exception):
    """Raised when an assembly instruction or machine operation is invalid."""


@dataclass
class Instruction:
    opcode: str
    operands: list
    source_line: int
    source_text: str


class SimpleComputer:
    def __init__(self, input_fn=input, output_fn=print):
        self.registers = {name: 0 for name in REGISTER_NAMES}
        self.memory = [0] * MEMORY_SIZE
        self.pc = 0
        self.zero_flag = False
        self.negative_flag = False
        self.halted = False
        self.input_fn = input_fn
        self.output_fn = output_fn
        self.output_log = []
        self.steps = 0

    @staticmethod
    def _clean_operand(value):
        return value.strip().upper()

    def _register(self, name):
        name = self._clean_operand(name)
        if name not in self.registers:
            raise SimulatorError(f"Invalid register '{name}'. Valid registers: {', '.join(REGISTER_NAMES)}")
        return name

    def _address(self, value):
        try:
            address = int(value, 0)
        except ValueError:
            raise SimulatorError(f"Memory address '{value}' is not an integer.")
        if not 0 <= address < MEMORY_SIZE:
            raise SimulatorError(f"Memory address {address} is out of range (0–{MEMORY_SIZE - 1}).")
        return address

    def _value(self, operand):
        operand = operand.strip()
        if operand.startswith("[") and operand.endswith("]"):
            address = self._address(operand[1:-1].strip())
            return self.memory[address]
        upper = operand.upper()
        if upper in self.registers:
            return self.registers[upper]
        try:
            return int(operand, 0)
        except ValueError:
            raise SimulatorError(f"Invalid value '{operand}'. Use a register, integer, or [memory_address].")

    @staticmethod
    def _check_word(value):
        if not WORD_MIN <= value <= WORD_MAX:
            raise SimulatorError(f"16-bit signed result overflow: {value}.")
        return value

    def load_program(self, path):
        text = Path(path).read_text(encoding="utf-8")
        return self.parse_program(text)

    def parse_program(self, text):
        program = []
        for line_number, raw_line in enumerate(text.splitlines(), start=1):
            line = raw_line.split("#", 1)[0].split(";", 1)[0].strip()
            if not line:
                continue
            parts = line.replace(",", " ").split()
            opcode = parts[0].upper()
            operands = parts[1:]
            program.append(Instruction(opcode, operands, line_number, line))
        if not program:
            raise SimulatorError("The assembly program is empty.")
        return program

    def _require_count(self, instruction, count):
        if len(instruction.operands) != count:
            raise SimulatorError(
                f"Line {instruction.source_line}: {instruction.opcode} expects {count} operand(s), "
                f"but received {len(instruction.operands)}."
            )

    def execute_one(self, program):
        if self.halted:
            return
        if not 0 <= self.pc < len(program):
            raise SimulatorError(f"Program counter {self.pc} is outside the program. Did the program miss HALT?")
        instruction = program[self.pc]
        old_pc = self.pc
        self.pc += 1
        op = instruction.opcode
        a = instruction.operands

        if op == "LOAD":
            self._require_count(instruction, 2)
            destination = self._register(a[0])
            self.registers[destination] = self._check_word(self._value(a[1]))
        elif op == "STORE":
            self._require_count(instruction, 2)
            address = self._address(a[0])
            source = self._register(a[1])
            self.memory[address] = self.registers[source]
        elif op == "MOV":
            self._require_count(instruction, 2)
            destination, source = self._register(a[0]), self._register(a[1])
            self.registers[destination] = self.registers[source]
        elif op in ("ADD", "SUB", "AND", "OR"):
            self._require_count(instruction, 3)
            destination = self._register(a[0])
            left, right = self._value(a[1]), self._value(a[2])
            if op == "ADD":
                result = left + right
            elif op == "SUB":
                result = left - right
            elif op == "AND":
                result = left & right
            else:
                result = left | right
            self.registers[destination] = self._check_word(result)
            self.zero_flag = result == 0
            self.negative_flag = result < 0
        elif op == "NOT":
            self._require_count(instruction, 1)
            register = self._register(a[0])
            result = (~self.registers[register]) & 0xFFFF
            if result >= 0x8000:
                result -= 0x10000
            self.registers[register] = result
            self.zero_flag = result == 0
            self.negative_flag = result < 0
        elif op == "CMP":
            self._require_count(instruction, 2)
            left, right = self._value(a[0]), self._value(a[1])
            difference = left - right
            self.zero_flag = difference == 0
            self.negative_flag = difference < 0
        elif op == "INPUT":
            self._require_count(instruction, 1)
            register = self._register(a[0])
            raw = self.input_fn(f"Enter an integer for {register}: ")
            try:
                value = int(raw)
            except (TypeError, ValueError):
                raise SimulatorError("Input must be a whole number.")
            self.registers[register] = self._check_word(value)
        elif op == "OUTPUT":
            self._require_count(instruction, 1)
            value = self._value(a[0])
            message = f"OUTPUT: {value}"
            self.output_log.append(value)
            self.output_fn(message)
        elif op == "JMP":
            self._require_count(instruction, 1)
            self.pc = self._jump_target(a[0], program)
        elif op == "JZ":
            self._require_count(instruction, 1)
            if self.zero_flag:
                self.pc = self._jump_target(a[0], program)
        elif op == "HALT":
            self._require_count(instruction, 0)
            self.halted = True
        else:
            raise SimulatorError(f"Line {instruction.source_line}: unknown instruction '{op}'.")

        self.steps += 1
        return old_pc, instruction

    def _jump_target(self, operand, program):
        try:
            target = int(operand, 0)
        except ValueError:
            raise SimulatorError(f"Invalid jump target '{operand}'. Use an instruction index.")
        if not 0 <= target < len(program):
            raise SimulatorError(f"Jump target {target} is outside the program (0–{len(program)-1}).")
        return target

    def show_state(self):
        regs = " | ".join(f"{name}={self.registers[name]}" for name in REGISTER_NAMES)
        self.output_fn(f"PC={self.pc} | {regs}")
        self.output_fn("MEMORY: " + " ".join(f"{i}:{v}" for i, v in enumerate(self.memory)))
        self.output_fn(f"FLAGS: ZERO={self.zero_flag}, NEGATIVE={self.negative_flag}, HALTED={self.halted}")

    def run(self, program, trace=True, max_steps=1000):
        while not self.halted:
            if self.steps >= max_steps:
                raise SimulatorError(f"Execution stopped after {max_steps} steps (possible infinite loop).")
            old_pc, instruction = self.execute_one(program)
            if trace:
                self.output_fn(f"\nStep {self.steps}: [{old_pc}] {instruction.source_text}")
                self.show_state()
        self.output_fn("\nProgram halted successfully.")


def main():
    parser = argparse.ArgumentParser(description="CSIS2083 Simple Computer System Simulator")
    parser.add_argument("program", nargs="?", default="example.asm", help="Assembly program file (default: example.asm)")
    parser.add_argument("--quiet", action="store_true", help="Hide the register and memory trace after each instruction")
    args = parser.parse_args()

    computer = SimpleComputer()
    try:
        program = computer.load_program(args.program)
        print("=== CSIS2083 SIMPLE COMPUTER SYSTEM SIMULATOR ===")
        print(f"Loaded {len(program)} instructions from {args.program}\n")
        computer.run(program, trace=not args.quiet)
        print("\nFinal machine state:")
        computer.show_state()
    except (OSError, SimulatorError) as error:
        print(f"SIMULATOR ERROR: {error}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
