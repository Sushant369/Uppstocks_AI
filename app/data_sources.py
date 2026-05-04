from __future__ import annotations

import csv
from pathlib import Path

from app.models import Tick


class CsvTickSource:
    def __init__(self, file_path: str) -> None:
        self.file_path = Path(file_path)

    def load_ticks(self) -> list[Tick]:
        if not self.file_path.exists():
            raise FileNotFoundError(f"Tick file not found: {self.file_path}")

        ticks: list[Tick] = []
        with self.file_path.open("r", encoding="utf-8", newline="") as handle:
            reader = csv.DictReader(handle)
            for row in reader:
                ticks.append(
                    Tick(
                        timestamp=row["timestamp"],
                        price=float(row["price"]),
                    )
                )
        if not ticks:
            raise ValueError("Tick file is empty.")
        return ticks
