"""
Generate deterministic fixture files for WaveDiff testing.

Seed=42. Creates:
  - baseline_signals.csv  : 5 signals x ~100 time steps, all clean
  - candidate_signals.csv : same but with 2 injected bugs
  - baseline_junit.xml    : 8 tests, all pass except 1 known failure
  - candidate_junit.xml   : same 8 tests; 1 extra failure (regression), same known failure
"""

import csv
import os
import random
import xml.etree.ElementTree as ET
from xml.dom import minidom

SIGNALS = ["clk", "reset_n", "data_in", "data_out", "fifo_full"]
NUM_STEPS = 100           # 100 clock edge events per signal pair
CLK_PERIOD = 10           # 10 ns half-period
SEED = 42

# Bug injection timestamps (ns)
BUG1_TIME = 350   # data_out wrong value
BUG2_TIME = 480   # fifo_full wrong value


def _generate_baseline_events(rng: random.Random):
    """Return list of (time_ns, signal, value) rows for baseline."""
    rows = []
    for step in range(NUM_STEPS):
        t_rise = step * CLK_PERIOD * 2 + CLK_PERIOD
        t_fall = step * CLK_PERIOD * 2

        # clk toggles
        rows.append((t_fall, "clk", "0"))
        rows.append((t_rise, "clk", "1"))

        # reset_n deasserts after step 2
        reset_val = "0" if step < 2 else "1"
        rows.append((t_fall, "reset_n", reset_val))

        # data_in: pseudo-random 8-bit value every step
        data_in_val = rng.randint(0, 255)
        rows.append((t_rise, "data_in", str(data_in_val)))

        # data_out: lags data_in by 1 step (registered)
        data_out_val = 0 if step == 0 else rng.randint(0, 255)
        rows.append((t_rise, "data_out", str(data_out_val)))

        # fifo_full: goes high when step > 60, low otherwise
        fifo_full_val = "1" if step > 60 else "0"
        rows.append((t_rise, "fifo_full", fifo_full_val))

    rows.sort(key=lambda r: (r[0], r[1]))
    return rows


def _generate_candidate_events(baseline_rows):
    """Return candidate rows with 2 bugs injected."""
    rows = []
    for time_ns, signal, value in baseline_rows:
        new_value = value
        # Bug 1: data_out diverges at BUG1_TIME
        if signal == "data_out" and time_ns >= BUG1_TIME:
            # inject a wrong value: flip bits
            try:
                new_value = str(int(value) ^ 0xFF)
            except ValueError:
                new_value = value
        # Bug 2: fifo_full wrong at BUG2_TIME
        elif signal == "fifo_full" and time_ns >= BUG2_TIME:
            new_value = "0" if value == "1" else "1"
        rows.append((time_ns, signal, new_value))
    return rows


def write_csv(path, rows):
    with open(path, "w", encoding="utf-8", newline="") as fh:
        writer = csv.writer(fh)
        writer.writerow(["time_ns", "signal", "value"])
        for row in rows:
            writer.writerow(row)


def _build_junit_xml(test_cases):
    """Build a JUnit XML string from list of (name, passed, message) tuples."""
    root = ET.Element("testsuites")
    suite = ET.SubElement(root, "testsuite", name="wavediff_fixture_suite",
                          tests=str(len(test_cases)))
    for name, passed, message in test_cases:
        tc = ET.SubElement(suite, "testcase", name=name, classname="fixture")
        if not passed:
            fail = ET.SubElement(tc, "failure", message=message or "assertion failed")
            fail.text = message or "assertion failed"

    xml_str = ET.tostring(root, encoding="unicode")
    # Pretty-print
    reparsed = minidom.parseString(xml_str)
    return reparsed.toprettyxml(indent="  ")


def generate(output_dir=None):
    if output_dir is None:
        output_dir = os.path.dirname(os.path.abspath(__file__))

    rng = random.Random(SEED)

    # --- Signal CSVs ---
    baseline_rows = _generate_baseline_events(rng)
    candidate_rows = _generate_candidate_events(baseline_rows)

    write_csv(os.path.join(output_dir, "baseline_signals.csv"), baseline_rows)
    write_csv(os.path.join(output_dir, "candidate_signals.csv"), candidate_rows)

    # --- JUnit XMLs ---
    # 8 tests total:
    #   test_01..test_06: pass in both
    #   test_07: fails in both (known flaky test)
    #   test_08: passes in baseline, FAILS in candidate (new regression)

    baseline_cases = [
        ("test_fifo_basic_write",          True,  None),
        ("test_fifo_basic_read",           True,  None),
        ("test_fifo_full_flag",            True,  None),
        ("test_fifo_empty_flag",           True,  None),
        ("test_counter_increment",         True,  None),
        ("test_counter_reset",             True,  None),
        ("test_uart_tx_byte",              False, "timeout waiting for TX ready"),
        ("test_fifo_data_integrity",       True,  None),
    ]

    candidate_cases = [
        ("test_fifo_basic_write",          True,  None),
        ("test_fifo_basic_read",           True,  None),
        ("test_fifo_full_flag",            False, "fifo_full did not assert at expected time"),
        ("test_fifo_empty_flag",           True,  None),
        ("test_counter_increment",         True,  None),
        ("test_counter_reset",             True,  None),
        ("test_uart_tx_byte",              False, "timeout waiting for TX ready"),
        ("test_fifo_data_integrity",       False, "data_out mismatch at time 350 ns"),
    ]

    with open(os.path.join(output_dir, "baseline_junit.xml"), "w", encoding="utf-8") as fh:
        fh.write(_build_junit_xml(baseline_cases))

    with open(os.path.join(output_dir, "candidate_junit.xml"), "w", encoding="utf-8") as fh:
        fh.write(_build_junit_xml(candidate_cases))

    print("Fixtures generated in:", output_dir)


if __name__ == "__main__":
    generate()
