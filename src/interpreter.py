"""Интерпретатор УВМ варианта 23 с CSV-дампом памяти данных."""

import argparse
import csv
from pathlib import Path

from uvm import MIN_VALUE, execute


def parse_range(value: str):
    """Разбирает включительный диапазон адресов START:END."""
    try:
        start_text, end_text = value.split(":", maxsplit=1)
        start, end = int(start_text), int(end_text)
    except ValueError as error:
        raise argparse.ArgumentTypeError(
            "диапазон должен иметь формат НАЧАЛО:КОНЕЦ"
        ) from error
    if start < MIN_VALUE or end < start:
        raise argparse.ArgumentTypeError("некорректный диапазон адресов")
    return start, end


def write_dump(path: Path, memory, address_range):
    """Записывает указанный диапазон памяти в CSV."""
    start, end = address_range
    if end >= len(memory):
        raise ValueError(f"адрес {end} выходит за границы памяти")
    with path.open("w", encoding="utf-8", newline="") as output:
        writer = csv.writer(output)
        writer.writerow(["address", "value"])
        for address in range(start, end + 1):
            writer.writerow([address, memory[address]])


def main():
    """Запускает бинарную программу и сохраняет дамп данных."""
    parser = argparse.ArgumentParser(
        description="Интерпретатор УВМ, вариант 23"
    )
    parser.add_argument("program", help="путь к бинарному файлу")
    parser.add_argument("dump", help="путь к CSV-дампу")
    parser.add_argument(
        "--range", required=True, type=parse_range,
        help="диапазон данных, например 0:255"
    )
    args = parser.parse_args()

    try:
        binary = Path(args.program).read_bytes()
        registers, memory = execute(binary)
        write_dump(Path(args.dump), memory, args.range)
    except (OSError, ValueError) as error:
        parser.error(str(error))

    print(f"Выполнено команд: {len(binary) // 5}")
    print(f"CSV-дамп сохранён: {args.dump}")
    nonzero = [
        f"R{i}={value}" for i, value in enumerate(registers) if value
    ]
    print("Регистры:", ", ".join(nonzero))


if __name__ == "__main__":
    main()
