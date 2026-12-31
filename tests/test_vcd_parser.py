"""Tests for wavediff.vcd_parser."""

import csv
import os
import tempfile
import pytest

from wavediff.vcd_parser import parse_signal_csv, get_signal_history, SignalEvent


def _write_csv(rows, tmpdir):
    path = os.path.join(tmpdir, "signals.csv")
    with open(path, "w", encoding="utf-8", newline="") as fh:
        writer = csv.writer(fh)
        writer.writerow(["time_ns", "signal", "value"])
        for row in rows:
            writer.writerow(row)
    return path


def test_parse_simple(tmp_path):
    rows = [
        (0, "clk", "0"),
        (5, "clk", "1"),
        (5, "data_out", "0"),
        (10, "clk", "0"),
        (15, "clk", "1"),
        (15, "data_out", "42"),
    ]
    path = _write_csv(rows, str(tmp_path))
    events = parse_signal_csv(path)
    assert len(events) == 6
    assert events[0] == SignalEvent(time_ns=0, signal="clk", value="0")
    assert events[2] == SignalEvent(time_ns=5, signal="data_out", value="0")
    assert events[5] == SignalEvent(time_ns=15, signal="data_out", value="42")


def test_signal_history(tmp_path):
    rows = [
        (0, "clk", "0"),
        (5, "clk", "1"),
        (10, "clk", "0"),
        (5, "data_out", "7"),
        (15, "data_out", "99"),
    ]
    path = _write_csv(rows, str(tmp_path))
    events = parse_signal_csv(path)
    clk_hist = get_signal_history(events, "clk")
    assert clk_hist == [(0, "0"), (5, "1"), (10, "0")]
    dout_hist = get_signal_history(events, "data_out")
    assert dout_hist == [(5, "7"), (15, "99")]


def test_empty_file(tmp_path):
    path = os.path.join(str(tmp_path), "empty.csv")
    with open(path, "w", encoding="utf-8") as fh:
        fh.write("time_ns,signal,value\n")
    events = parse_signal_csv(path)
    assert events == []


def test_duplicate_times(tmp_path):
    rows = [
        (10, "clk", "0"),
        (10, "data_out", "5"),
        (10, "reset_n", "1"),
    ]
    path = _write_csv(rows, str(tmp_path))
    events = parse_signal_csv(path)
    assert len(events) == 3
    times = [e.time_ns for e in events]
    assert all(t == 10 for t in times)
    signals = {e.signal for e in events}
    assert signals == {"clk", "data_out", "reset_n"}


def test_signal_history_nonexistent_signal(tmp_path):
    rows = [(0, "clk", "0")]
    path = _write_csv(rows, str(tmp_path))
    events = parse_signal_csv(path)
    hist = get_signal_history(events, "nonexistent")
    assert hist == []
