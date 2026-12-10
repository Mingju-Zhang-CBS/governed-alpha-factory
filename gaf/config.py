"""Frozen study configuration."""
from dataclasses import dataclass
from pathlib import Path
import tomllib

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
CONFIG_PATH = ROOT / "configs" / "study.toml"


@dataclass(frozen=True)
class Study:
    raw: dict

    @classmethod
    def load(cls, path: Path = CONFIG_PATH) -> "Study":
        with open(path, "rb") as fh:
            return cls(tomllib.load(fh))

    def __getitem__(self, key):
        return self.raw[key]

    def period(self, date) -> str:
        date = pd.Timestamp(date)
        if date <= pd.Timestamp(self["split"]["research_end"]):
            return "research"
        if date <= pd.Timestamp(self["split"]["validation_end"]):
            return "validation"
        return "holdout"
