"""Tests for wavediff.differ."""

import pytest

from wavediff.vcd_parser import SignalEvent
from wavediff.junit_parser import TestCase
from wavediff.differ import diff_runs, DiffResult


def make_events(*tuples):
    """Helper: list of (time_ns, signal, value) -> list of SignalEvent."""
    return [SignalEvent(time_ns=t, signal=s, value=v) for t, s, v in tuples]


def make_tests(*tuples):
    """Helper: list of (name, passed) -> list of TestCase."""
    return [TestCase(name=n, passed=p, failure_message=None if p else "failed") for n, p in tuples]


def test_no_divergence_identical():
    events = make_events((0, "clk", "0"), (5, "clk", "1"), (10, "clk", "0"))
    tests = make_tests(("test_a", True), ("test_b", True))
    result = diff_runs(events, events, tests, tests)
    assert result.first_divergence_ns is None
    assert result.changed_signals == []
    assert result.new_failures == []
    assert result.fixed_tests == []


def test_first_divergence_time():
    base = make_events(
        (0, "clk", "0"),
        (5, "clk", "1"),
        (10, "data_out", "42"),
        (20, "data_out", "43"),
    )
    cand = make_events(
        (0, "clk", "0"),
        (5, "clk", "1"),
        (10, "data_out", "42"),    # same at t=10
        (20, "data_out", "99"),    # diverges at t=20
    )
    tests = make_tests(("test_a", True))
    result = diff_runs(base, cand, tests, tests)
    assert result.first_divergence_ns == 20


def test_changed_signals_list():
    base = make_events(
        (0, "clk", "0"),
        (5, "data_out", "1"),
        (5, "fifo_full", "0"),
    )
    cand = make_events(
        (0, "clk", "0"),
        (5, "data_out", "99"),    # changed
        (5, "fifo_full", "0"),    # same
    )
    tests = make_tests(("test_a", True))
    result = diff_runs(base, cand, tests, tests)
    assert "data_out" in result.changed_signals
    assert "fifo_full" not in result.changed_signals
    assert "clk" not in result.changed_signals


def test_new_failures_detected():
    base_events = make_events((0, "clk", "0"))
    cand_events = make_events((0, "clk", "0"))
    base_tests = make_tests(("test_x", True), ("test_y", True))
    cand_tests = make_tests(("test_x", True), ("test_y", False))
    result = diff_runs(base_events, cand_events, base_tests, cand_tests)
    assert "test_y" in result.new_failures
    assert "test_x" not in result.new_failures


def test_fixed_tests_detected():
    base_events = make_events((0, "clk", "0"))
    cand_events = make_events((0, "clk", "0"))
    base_tests = make_tests(("test_a", False), ("test_b", True))
    cand_tests = make_tests(("test_a", True), ("test_b", True))
    result = diff_runs(base_events, cand_events, base_tests, cand_tests)
    assert "test_a" in result.fixed_tests
    assert "test_b" not in result.fixed_tests


def test_all_signals_unchanged():
    events = make_events(
        (0, "clk", "0"),
        (5, "clk", "1"),
        (10, "reset_n", "1"),
    )
    tests = make_tests(("t1", True))
    result = diff_runs(events, events, tests, tests)
    assert result.changed_signals == []
    assert result.first_divergence_ns is None


def test_all_tests_unchanged():
    events = make_events((0, "clk", "0"))
    tests = make_tests(("t1", True), ("t2", False))
    result = diff_runs(events, events, tests, tests)
    assert result.new_failures == []
    assert result.fixed_tests == []


def test_multiple_changed_signals():
    base = make_events(
        (0, "sig_a", "0"),
        (0, "sig_b", "0"),
        (0, "sig_c", "0"),
    )
    cand = make_events(
        (0, "sig_a", "1"),   # changed
        (0, "sig_b", "0"),   # same
        (0, "sig_c", "1"),   # changed
    )
    tests = make_tests(("t1", True))
    result = diff_runs(base, cand, tests, tests)
    assert set(result.changed_signals) == {"sig_a", "sig_c"}
    assert result.first_divergence_ns == 0


def test_first_divergence_picks_earliest():
    base = make_events(
        (100, "sig_a", "0"),
        (200, "sig_b", "0"),
        (300, "sig_c", "0"),
    )
    cand = make_events(
        (100, "sig_a", "0"),    # same
        (200, "sig_b", "5"),    # diverge at 200
        (300, "sig_c", "7"),    # diverge at 300
    )
    tests = make_tests(("t1", True))
    result = diff_runs(base, cand, tests, tests)
    assert result.first_divergence_ns == 200
