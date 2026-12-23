"""Common telemetry sources for demo, replay, model results, and future serial."""
from __future__ import annotations

import functools
from abc import ABC, abstractmethod
from pathlib import Path

import pandas as pd

from simulation.openmodelica_reader import load_result, map_features
from simulation.source import simulate_measurement

class DataSource(ABC):
    """A source that yields canonical PV telemetry dictionaries."""
    name: str

    @abstractmethod
    def read(self) -> dict:
        raise NotImplementedError

class DemoSource(DataSource):
    name = "Demo / synthetic source"

    def __init__(self, condition: str = "Normal", seed: int = 42) -> None:
        self.condition, self.seed = condition, seed

    def read(self) -> dict:
        return simulate_measurement(self.condition, self.seed).to_dict()

@functools.lru_cache(maxsize=3)
def _cached_csv_load(path_str: str, modified_ns: int, size: int) -> pd.DataFrame:
    del modified_ns, size  # These values form the cache key for file changes.
    df_raw = load_result(Path(path_str))
    df_mapped, _, _ = map_features(df_raw)
    if 'time' in df_raw:
        df_mapped['time'] = df_raw['time']
    return df_mapped

class ReplaySource(DataSource):
    name = "Replay Source"

    def __init__(self, path: str | Path) -> None:
        self.path = Path(path).expanduser().resolve()
        stat = self.path.stat()
        self.frame = _cached_csv_load(str(self.path), stat.st_mtime_ns, stat.st_size)
        self.index = 0

    def read(self) -> dict:
        if self.frame.empty:
            raise ValueError("Replay file has no usable telemetry rows.")
        idx = self.index % len(self.frame)
        row = self.frame.iloc[idx].to_dict()
        self.index += 1
        row["source"] = f"REPLAY: {self.path.name}"
        return row

    def get_dataset_length(self) -> int:
        return len(self.frame)

    def reset(self) -> None:
        self.index = 0

class LiveSource(DataSource):
    """Live telemetry source wrapping a hardware TelemetryAdapter."""
    name = "Live Source"

    def __init__(self, adapter=None):
        self.adapter = adapter
        if self.adapter and not self.adapter.connected:
            self.adapter.connect()

    def read(self) -> dict:
        if not self.adapter:
            raise RuntimeError("LIVE SOURCE NOT CONFIGURED")

        if not self.adapter.connected:
            # Try to reconnect
            self.adapter.connect()
            if not self.adapter.connected:
                raise RuntimeError(f"LIVE SOURCE DISCONNECTED: {self.adapter.connection_error}")

        is_valid, quality, packet, msg = self.adapter.read()
        if not is_valid:
            raise RuntimeError(f"Invalid Telemetry: {msg}")

        if not packet:
            # No data available in this tick
            return {}

        return packet.to_dict()


# Aliases for backward compatibility with existing tests
CSVSource = ReplaySource
class OpenModelicaSource(ReplaySource):
    name = "OpenModelica result source"
