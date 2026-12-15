"""CSV-ассемблер для УВМ варианта 23."""

import argparse
import csv
from pathlib import Path

from uvm import BIT_NOT, LOAD, READ, WRITE, encode


TWO_OPERANDS = 2
THREE_OPERANDS = 3


def parse_source(path: Path):
    """Разбирает CSV-файл в последовательность полей команд."""
    instructions = []
    with path.open("r", encoding="utf-8-sig", newline="") as source:
        for line_number, raw in enumerate(source, start=1):
            if not raw.strip() or raw.lstrip().startswith("#"):
                continue
            try:
                row = next(csv.reader([raw], skipinitialspace=True))
                row = [part.strip() for part in row]
                name = row[0].upper()
                values = [int(value, 0) for value in row[1:]]
                if name == "LOAD" and len(values) == TWO_OPERANDS:
                    opcode, b, c, d = LOAD, values[0], values[1], 0
                elif name == "READ" and len(values) == THREE_OPERANDS:
                    opcode, b, c, d = READ, *values
                elif name == "WRITE" and len(values) == THREE_OPERANDS:
                    opcode, b, c, d = WRITE, *values
                elif name == "NOT" and len(values) == TWO_OPERANDS:
                    opcode, b, c, d = BIT_NOT, values[0], values[1], 0
                else:
                    raise ValueError("неверное имя команды или число полей")
                encoded = encode(opcode, b, c, d)
                instructions.append((opcode, b, c, d, encoded))
            except (ValueError, IndexError, csv.Error) as error:
                raise ValueError(f"строка {line_number}: {error}") from error
    return instructions


def main():
    """Преобразует CSV-программу в машинный код."""
    parser = argparse.ArgumentParser(description="Ассемблер УВМ, вариант 23")
    parser.add_argument("source", help="исходный CSV-файл")
    parser.add_argument("output", help="выходной бинарный файл")
    parser.add_argument(
        "--test", action="store_true", help="показать поля и байты"
    )
    args = parser.parse_args()

    try:
        instructions = parse_source(Path(args.source))
        binary = b"".join(item[4] for item in instructions)
        Path(args.output).write_bytes(binary)
    except (OSError, ValueError) as error:
        parser.error(str(error))

    print(f"Число команд: {len(instructions)}")
    print(f"Размер двоичного файла: {len(binary)} байт")
    if args.test:
        for opcode, b, c, d, encoded in instructions:
            fields = f"A={opcode}, B={b}, C={c}, D={d}"
            byte_text = ", ".join(
                f"0x{byte:02X}" for byte in encoded
            )
            print(f"{fields}: {byte_text}")


if __name__ == "__main__":
    main()
