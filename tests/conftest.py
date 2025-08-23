"""Pytest configuration and shared fixtures for Advanced Browser MCP tests."""

import asyncio
import pytest
from pathlib import Path
from typing import AsyncGenerator, Generator
import tempfile
import shutil
from unittest.mock import AsyncMock, MagicMock

# Test data directory
TEST_DATA_DIR = Path(__file__).parent / "fixtures"
TEST_DATA_DIR.mkdir(exist_ok=True)


@pytest.fixture(scope="session") 
def event_loop() -> Generator[asyncio.AbstractEventLoop, None, None]:
    """Create an instance of the default event loop for the test session."""
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()


@pytest.fixture
async def temp_dir() -> AsyncGenerator[Path, None]:
    """Create a temporary directory for test files."""
    temp_path = Path(tempfile.mkdtemp())
    try:
        yield temp_path
    finally:
        shutil.rmtree(temp_path, ignore_errors=True)


@pytest.fixture
def sample_screenshot_bytes() -> bytes:
    """Provide sample screenshot bytes for testing."""
    # Create a simple 100x100 RGB image
    from PIL import Image
    import io
    
    img = Image.new('RGB', (100, 100), color='red')
    buffer = io.BytesIO()
    img.save(buffer, format='PNG')
    return buffer.getvalue()


@pytest.fixture
def different_screenshot_bytes() -> bytes:
    """Provide a different screenshot for comparison testing."""
    from PIL import Image
    import io
    
    img = Image.new('RGB', (100, 100), color='blue')
    buffer = io.BytesIO()
    img.save(buffer, format='PNG')
    return buffer.getvalue()


@pytest.fixture
def mock_browser_session() -> AsyncMock:
    """Provide a mocked browser session."""
    session = AsyncMock()
    session.session_id = "test-session-123"
    session.page = AsyncMock()
    session.page.screenshot = AsyncMock()
    session.page.evaluate = AsyncMock()
    return session


@pytest.fixture
def mock_page() -> AsyncMock:
    """Provide a mocked Playwright page object."""
    page = AsyncMock()
    page.screenshot = AsyncMock(return_value=b"mock_screenshot_data")
    page.evaluate = AsyncMock(return_value={"width": 1280, "height": 720})
    page.url = "https://example.com"
    return page


@pytest.fixture
def visual_test_config() -> dict:
    """Provide configuration for visual testing."""
    return {
        "similarity_threshold": 0.95,
        "noise_filter": True,
        "baseline_auto_update": False,
        "max_pixel_difference": 100,
        "ignore_regions": [],
        "comparison_method": "ssim"
    }


@pytest.fixture
def performance_test_config() -> dict:
    """Provide configuration for performance testing."""
    return {
        "budget_lcp": 2500,
        "budget_inp": 200, 
        "budget_cls": 0.1,
        "memory_limit_mb": 100,
        "enable_memory_tracking": True
    }


# Pytest markers for different test categories
def pytest_configure(config):
    """Configure pytest markers."""
    config.addinivalue_line(
        "markers", "visual: mark test as visual regression test"
    )
    config.addinivalue_line(
        "markers", "performance: mark test as performance test"  
    )
    config.addinivalue_line(
        "markers", "integration: mark test as integration test"
    )
    config.addinivalue_line(
        "markers", "slow: mark test as slow running"
    )


# Test collection hooks
def pytest_collection_modifyitems(config, items):
    """Modify test collection to add markers automatically."""
    for item in items:
        # Add slow marker to tests that might be slow
        if "visual" in item.nodeid or "performance" in item.nodeid:
            item.add_marker(pytest.mark.slow)
        
        # Add integration marker to integration tests
        if "integration" in item.nodeid:
            item.add_marker(pytest.mark.integration)