"""Compute first divergence point and changed signals between two RTL runs."""

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple

from .vcd_parser import SignalEvent
from .junit_parser import TestCase


@dataclass
class DiffResult:
    """Result of comparing two simulation runs."""

    first_divergence_ns: Optional[int]
    changed_signals: List[str]
    new_failures: List[str]   # tests that pass in baseline but fail in candidate
    fixed_tests: List[str]    # tests that fail in baseline but pass in candidate


def _build_signal_map(
    events: List[SignalEvent],
) -> Dict[str, List[Tuple[int, str]]]:
    """Build a mapping from signal name to sorted list of (time_ns, value)."""
    result: Dict[str, List[Tuple[int, str]]] = {}
    for e in events:
        result.setdefault(e.signal, []).append((e.time_ns, e.value))
    # Sort each signal's history by time
    for sig in result:
        result[sig].sort(key=lambda x: x[0])
    return result


def _value_at_time(
    history: List[Tuple[int, str]], time_ns: int
) -> Optional[str]:
    """Return the signal value at or before time_ns (last-known value semantics)."""
    val = None
    for t, v in history:
        if t <= time_ns:
            val = v
        else:
            break
    return val


def diff_runs(
    baseline_events: List[SignalEvent],
    candidate_events: List[SignalEvent],
    baseline_tests: List[TestCase],
    candidate_tests: List[TestCase],
) -> DiffResult:
    """Compare two simulation runs and return a DiffResult.

    First divergence is the earliest time_ns where any signal value differs
    between baseline and candidate.

    Changed signals are all signals where any value differs at any time.
    """
    base_map = _build_signal_map(baseline_events)
    cand_map = _build_signal_map(candidate_events)

    all_signals = set(base_map.keys()) | set(cand_map.keys())

    changed_signals: List[str] = []
    first_divergence_ns: Optional[int] = None

    for sig in sorted(all_signals):
        base_hist = base_map.get(sig, [])
        cand_hist = cand_map.get(sig, [])

        # Collect all timestamps for this signal from both runs
        all_times = sorted(
            set(t for t, _ in base_hist) | set(t for t, _ in cand_hist)
        )

        signal_diverged = False
        for t in all_times:
            bv = _value_at_time(base_hist, t)
            cv = _value_at_time(cand_hist, t)
            if bv != cv:
                signal_diverged = True
                if first_divergence_ns is None or t < first_divergence_ns:
                    first_divergence_ns = t

        if signal_diverged:
            changed_signals.append(sig)

    # Build test name -> result maps
    base_test_map: Dict[str, bool] = {tc.name: tc.passed for tc in baseline_tests}
    cand_test_map: Dict[str, bool] = {tc.name: tc.passed for tc in candidate_tests}

    all_test_names = set(base_test_map.keys()) | set(cand_test_map.keys())

    new_failures: List[str] = []
    fixed_tests: List[str] = []

    for name in sorted(all_test_names):
        base_passed = base_test_map.get(name, False)
        cand_passed = cand_test_map.get(name, True)

        if base_passed and not cand_passed:
            new_failures.append(name)
        elif not base_passed and cand_passed:
            fixed_tests.append(name)

    return DiffResult(
        first_divergence_ns=first_divergence_ns,
        changed_signals=changed_signals,
        new_failures=new_failures,
        fixed_tests=fixed_tests,
    )
