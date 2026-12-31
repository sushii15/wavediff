"""Parse JUnit XML to extract test pass/fail results."""

import xml.etree.ElementTree as ET
from dataclasses import dataclass
from typing import List, Optional


@dataclass
class TestCase:
    name: str
    passed: bool
    failure_message: Optional[str]

    def __repr__(self):
        return (
            f"TestCase(name={self.name!r}, passed={self.passed}, "
            f"failure_message={self.failure_message!r})"
        )


def parse_junit(path: str) -> List[TestCase]:
    """Parse a JUnit XML file and return a list of TestCase objects."""
    tree = ET.parse(path)
    root = tree.getroot()

    cases: List[TestCase] = []

    # Handle both <testsuites><testsuite>... and <testsuite>... roots
    if root.tag == "testsuites":
        suites = root.findall("testsuite")
    elif root.tag == "testsuite":
        suites = [root]
    else:
        suites = root.findall(".//testsuite")

    for suite in suites:
        for tc in suite.findall("testcase"):
            name = tc.get("name", "")
            failure_elem = tc.find("failure")
            error_elem = tc.find("error")

            if failure_elem is not None:
                msg = failure_elem.get("message") or failure_elem.text or "FAILED"
                cases.append(TestCase(name=name, passed=False, failure_message=msg))
            elif error_elem is not None:
                msg = error_elem.get("message") or error_elem.text or "ERROR"
                cases.append(TestCase(name=name, passed=False, failure_message=msg))
            else:
                cases.append(TestCase(name=name, passed=True, failure_message=None))

    return cases
