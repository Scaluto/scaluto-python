from __future__ import annotations

import pytest

from scaluto import Scaluto

from .helpers.mock_transport import MockOpener


@pytest.fixture
def mock_opener() -> MockOpener:
    return MockOpener()


@pytest.fixture
def client(mock_opener: MockOpener) -> Scaluto:
    return Scaluto(
        api_key="scl_test_123",
        max_retries=0,
        timeout=5.0,
        _opener=mock_opener,
    )
