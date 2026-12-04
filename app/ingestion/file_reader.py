import json
from pathlib import Path
from typing import Iterator

def read_jsonl(file_path: Path) -> Iterator[tuple[int, dict | str, str|None]]:
    with file_path.open("r", encoding="utf-8") as file:
        for line_number, line in enumerate(file, start = 1):
            raw_line = line.rstrip("\r\n")
            try:
                record = json.loads(raw_line)
                yield line_number, record, None
            except json.JSONDecodeError as error:
                yield line_number, raw_line, str(error)