from pathlib import Path

import pytest


@pytest.fixture
def demo_path() -> Path:
    return Path(__file__).parents[1] / "examples" / "demo_repository"
