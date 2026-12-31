# WaveDiff

WaveDiff compares two RTL simulation regression runs (cocotb/JUnit XML + VCD-style signal event logs)
for toy FIFO/counter/UART examples. It finds the first divergent event timestamp, identifies which
signals changed between baseline and candidate, and produces a compact evidence bundle.

## Features

- Parse simplified VCD-style signal event logs (CSV format)
- Parse JUnit XML test results
- Detect first signal divergence timestamp
- Identify changed signals and new test failures
- Generate JSON, Markdown, and optional HTML reports
- CLI with exit code 0 (clean) or 1 (divergence/failures found)

## Installation

```bash
pip install -r requirements.txt
```

## Usage

```bash
python -m wavediff.cli \
  --baseline-signals wavediff/fixtures/baseline_signals.csv \
  --candidate-signals wavediff/fixtures/candidate_signals.csv \
  --baseline-junit wavediff/fixtures/baseline_junit.xml \
  --candidate-junit wavediff/fixtures/candidate_junit.xml \
  --output-dir wd_report \
  [--html]
```

Exit code 0 = no new failures and no signal divergence.
Exit code 1 = new test failures or signal divergence found.

## Signal Event CSV Format

```
time_ns,signal,value
0,clk,0
5,clk,1
5,data_out,0
10,clk,0
15,clk,1
15,data_out,42
```

## Project Structure

```
wavediff/
  wavediff/
    __init__.py
    vcd_parser.py       # parse simplified VCD-style signal event log
    junit_parser.py     # parse JUnit XML to extract test pass/fail
    differ.py           # compute first divergence, changed signals list
    report.py           # JSON + Markdown + HTML report
    cli.py              # argparse CLI, sys.exit(0/1)
    fixtures/
      baseline_signals.csv
      candidate_signals.csv
      baseline_junit.xml
      candidate_junit.xml
      generate_fixtures.py   # seed=42 deterministic generator
  tests/
    test_vcd_parser.py
    test_differ.py
    test_cli.py
  requirements.txt
  README.md
```

## Running Tests

```bash
pytest tests/ -v
```

## Generating Fixtures

```bash
python wavediff/fixtures/generate_fixtures.py
```

## License

MIT
