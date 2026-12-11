"""Автоматические проверки кодирования и исполнения УВМ варианта 23."""

import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from assembler import parse_source
from interpreter import write_dump
from uvm import BIT_NOT, LOAD, READ, WRITE, decode, encode, execute


ROOT = Path(__file__).resolve().parents[1]


class EncodingTests(unittest.TestCase):
    def test_specification_byte_sequences(self):
        """Проверяет четыре эталонные последовательности байтов."""
        expected = [
            bytes.fromhex("39 8D 54 00 00"),
            bytes.fromhex("31 FC 64 08 00"),
            bytes.fromhex("16 D4 C9 01 00"),
            bytes.fromhex("85 40 03 00 00"),
        ]
        source = ROOT / "tests/specification.asm"
        actual = [item[4] for item in parse_source(source)]
        self.assertEqual(actual, expected)

    def test_decode_round_trip(self):
        """Проверяет декодирование каждой команды варианта."""
        cases = [
            (LOAD, 13, 676, 0),
            (READ, 28, 807, 16),
            (WRITE, 468, 18, 3),
            (BIT_NOT, 0, 26, 0),
        ]
        for opcode, b, c, d in cases:
            self.assertEqual(decode(encode(opcode, b, c, d)).opcode, opcode)


class ExecutionTests(unittest.TestCase):
    def test_memory_is_separate_and_indirect_operations_work(self):
        """Проверяет раздельную память и адресацию READ/WRITE."""
        # R1=50, R2=0x1234; DATA[53]=0x1234; READ R3 from DATA[R1+3].
        program = b"".join([
            encode(LOAD, 1, 50),
            encode(LOAD, 2, 0x1234),
            encode(WRITE, 3, 1, 2),
            encode(READ, 4, 3, 1),
            encode(BIT_NOT, 5, 4),
        ])
        registers, memory = execute(program)
        self.assertEqual(memory[53], 0x1234)
        self.assertEqual(registers[4], 0x1234)
        self.assertEqual(registers[5], (~0x1234) & 0xFFFFFFFF)
        self.assertEqual(memory[0], 0)

    def test_variant_23_vector_and_scalar_task(self):
        """Проверяет вектор из семи элементов и число 180."""
        source = ROOT / "examples/variant23_task.asm"
        binary = b"".join(item[4] for item in parse_source(source))
        _, memory = execute(binary)
        expected = [((~value) & 0xFFFFFFFF) for value in range(1, 8)]
        self.assertEqual(memory[200:207], expected)
        self.assertEqual(memory[207], (~180) & 0xFFFFFFFF)
        self.assertEqual(memory[100:107], list(range(1, 8)))

    def test_csv_dump(self):
        """Проверяет CSV-формат дампа памяти."""
        _, memory = execute(encode(LOAD, 0, 1))
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory) / "dump.csv"
            write_dump(target, memory, (0, 2))
            self.assertEqual(
                target.read_text(encoding="utf-8").splitlines(),
                ["address,value", "0,0", "1,0", "2,0"],
            )


if __name__ == "__main__":
    unittest.main()
