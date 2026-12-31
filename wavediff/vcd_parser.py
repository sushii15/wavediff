"""Parse simplified VCD-style signal event log (CSV format)."""

import csv
from dataclasses import dataclass
from typing import List, Tuple


@dataclass
class SignalEvent:
    time_ns: int
    signal: str
    value: str

    def __repr__(self):
        return f"SignalEvent(time_ns={self.time_ns}, signal={self.signal!r}, value={self.value!r})"


def parse_signal_csv(path: str) -> List[SignalEvent]:
    """Parse a signal event CSV file and return a list of SignalEvent objects.

    CSV format:
        time_ns,signal,value
        0,clk,0
        5,clk,1
        ...
    """
    events: List[SignalEvent] = []
    with open(path, encoding="utf-8", newline="") as fh:
        reader = csv.DictReader(fh)
        for row in reader:
            events.append(
                SignalEvent(
                    time_ns=int(row["time_ns"]),
                    signal=row["signal"].strip(),
                    value=row["value"].strip(),
                )
            )
    return events


def get_signal_history(
    events: List[SignalEvent], signal_name: str
) -> List[Tuple[int, str]]:
    """Return a list of (time_ns, value) pairs for the given signal name."""
    return [
        (e.time_ns, e.value)
        for e in events
        if e.signal == signal_name
    ]
