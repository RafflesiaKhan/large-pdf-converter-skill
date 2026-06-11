import os
import sys
from pathlib import Path
import pytest

# Pipeline modules live in the skill's scripts directory
SCRIPTS_DIR = Path(__file__).parent.parent / ".claude" / "skills" / "large-pdf-converter" / "scripts"
sys.path.insert(0, str(SCRIPTS_DIR))

# Set TEST_PDF=/path/to/file.pdf to run integration tests
_TEST_PDF = os.environ.get("TEST_PDF", "")


@pytest.fixture
def sample_pdf() -> Path:
    if not _TEST_PDF:
        pytest.skip("Set TEST_PDF=/path/to/file.pdf to run integration tests")
    p = Path(_TEST_PDF)
    if not p.exists():
        pytest.skip(f"TEST_PDF not found: {p}")
    return p
