import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parents[1] / "plugin"))

from jyotish.engine.places import Place  # noqa: E402


@pytest.fixture
def delhi():
    return Place("New Delhi, India", 28.6358, 77.2245, "Asia/Kolkata")
