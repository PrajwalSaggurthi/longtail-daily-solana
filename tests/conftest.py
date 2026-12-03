from datetime import datetime, timezone
from pathlib import Path

import pytest

from brief.build import build
from brief.offline import FixtureCG, FixtureRpc

FIX = Path(__file__).parent / "fixtures"
NOW = datetime(2026, 12, 2, 12, 0, tzinfo=timezone.utc)


@pytest.fixture
def edition(tmp_path):
    out = build("2026-12-02", 12, FixtureCG(FIX), FixtureRpc(FIX), NOW, tmp_path)
    return out
