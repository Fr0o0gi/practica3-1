"""Кодирование и исполнение команд УВМ варианта 23."""

from dataclasses import dataclass
from typing import Iterable


INSTRUCTION_SIZE = 5
REGISTER_COUNT = 32
DATA_MEMORY_SIZE = 4096
WORD_MASK = (1 << 32) - 1

LOAD = 57
READ = 49
WRITE = 22
BIT_NOT = 133


@dataclass(frozen=True)
class Instruction:
    """Промежуточное представление одной команды."""

    opcode: int
    b: int
    c: int
    d: int = 0


FORMATS = {
    LOAD: ((5, 19), "LOAD"),
    READ: ((5, 10, 5), "READ"),
    WRITE: ((10, 5, 5), "WRITE"),
    BIT_NOT: ((5, 5), "NOT"),
}


def _check_field(value: int, width: int, name: str) -> None:
    """Проверяет, что значение помещается в беззнаковое поле."""
    if not isinstance(value, int) or value < 0 or value >= (1 << width):
        raise ValueError(f"{name}={value!r} не помещается в {width} бит")


def encode(opcode: int, b: int, c: int, d: int = 0) -> bytes:
    """Кодирует поля команды в 5 байт little-endian."""
    if opcode not in FORMATS:
        raise ValueError(f"неизвестный opcode: {opcode}")
    widths, _ = FORMATS[opcode]
    values = (b, c, d)[:len(widths)]
    _check_field(opcode, 8, "A")
    word = opcode
    shift = 8
    for value, width, name in zip(values, widths, ("B", "C", "D")):
        _check_field(value, width, name)
        word |= value << shift
        shift += width
    return word.to_bytes(INSTRUCTION_SIZE, "little")


def decode(data: bytes) -> Instruction:
    """Декодирует одну пятибайтовую команду."""
    if len(data) != INSTRUCTION_SIZE:
        raise ValueError("команда должна занимать ровно 5 байт")
    word = int.from_bytes(data, "little")
    opcode = word & 0xFF
    if opcode not in FORMATS:
        raise ValueError(f"неизвестный opcode {opcode}")
    widths, _ = FORMATS[opcode]
    values = []
    shift = 8
    for width in widths:
        values.append((word >> shift) & ((1 << width) - 1))
        shift += width
    values.extend([0] * (3 - len(values)))
    return Instruction(opcode, *values)


def execute(program: bytes, data_memory_size: int = DATA_MEMORY_SIZE):
    """Исполняет программу в раздельных областях команд и данных."""
    if len(program) % INSTRUCTION_SIZE:
        raise ValueError("размер программы не кратен 5 байтам")

    instruction_memory = bytes(program)
    data_memory = [0] * data_memory_size
    registers = [0] * REGISTER_COUNT

    def address(index: int) -> int:
        if not 0 <= index < REGISTER_COUNT:
            raise ValueError(f"недопустимый номер регистра: {index}")
        return index

    def read_data(index: int) -> int:
        if not 0 <= index < len(data_memory):
            raise ValueError(f"адрес данных вне памяти: {index}")
        return data_memory[index]

    def write_data(index: int, value: int) -> None:
        if not 0 <= index < len(data_memory):
            raise ValueError(f"адрес данных вне памяти: {index}")
        data_memory[index] = value & WORD_MASK

    for offset in range(0, len(instruction_memory), INSTRUCTION_SIZE):
        chunk = instruction_memory[offset:offset + INSTRUCTION_SIZE]
        instruction = decode(chunk)
        op = instruction.opcode
        b, c, d = instruction.b, instruction.c, instruction.d

        if op == LOAD:
            registers[address(b)] = c
        elif op == READ:
            effective = registers[address(d)] + c
            registers[address(b)] = read_data(effective)
        elif op == WRITE:
            effective = registers[address(c)] + b
            write_data(effective, registers[address(d)])
        elif op == BIT_NOT:
            registers[address(b)] = (~registers[address(c)]) & WORD_MASK
        else:
            raise ValueError(f"неподдерживаемая команда: {op}")

    return registers, data_memory


def encode_program(instructions: Iterable[Instruction]) -> bytes:
    """Собирает последовательность промежуточных команд."""
    return b"".join(
        encode(item.opcode, item.b, item.c, item.d)
        for item in instructions
    )
