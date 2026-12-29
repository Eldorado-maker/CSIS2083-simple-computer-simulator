"""Basic automated tests for the CSIS2083 simulator. Run: python -m unittest test_simulator.py"""
import unittest
from simulator import SimpleComputer, SimulatorError

class SimulatorTests(unittest.TestCase):
    def run_text(self, source, input_values=None):
        values = iter(input_values or [])
        outputs = []
        computer = SimpleComputer(
            input_fn=lambda prompt: next(values),
            output_fn=outputs.append
        )
        program = computer.parse_program(source)
        computer.run(program, trace=False)
        return computer, outputs

    def test_add_and_store(self):
        c, out = self.run_text("LOAD R1, 10\nLOAD R2, 20\nADD R3, R1, R2\nSTORE 5, R3\nOUTPUT R3\nHALT")
        self.assertEqual(c.registers["R3"], 30)
        self.assertEqual(c.memory[5], 30)
        self.assertIn("OUTPUT: 30", out)

    def test_subtraction(self):
        c, _ = self.run_text("LOAD R1, 20\nLOAD R2, 7\nSUB R3, R1, R2\nHALT")
        self.assertEqual(c.registers["R3"], 13)

    def test_compare_and_conditional_jump(self):
        c, _ = self.run_text("LOAD R1, 8\nLOAD R2, 8\nCMP R1, R2\nJZ 5\nLOAD R3, 99\nHALT")
        self.assertEqual(c.registers["R3"], 0)
        self.assertTrue(c.zero_flag)

    def test_input(self):
        c, out = self.run_text("INPUT R1\nLOAD R2, 5\nADD R3, R1, R2\nOUTPUT R3\nHALT", ["12"])
        self.assertEqual(c.registers["R3"], 17)
        self.assertIn("OUTPUT: 17", out)

    def test_invalid_register(self):
        c = SimpleComputer(output_fn=lambda _: None)
        p = c.parse_program("LOAD R9, 1\nHALT")
        with self.assertRaises(SimulatorError):
            c.run(p, trace=False)

    def test_invalid_memory_address(self):
        c = SimpleComputer(output_fn=lambda _: None)
        p = c.parse_program("LOAD R1, 5\nSTORE 16, R1\nHALT")
        with self.assertRaises(SimulatorError):
            c.run(p, trace=False)

if __name__ == "__main__":
    unittest.main()
