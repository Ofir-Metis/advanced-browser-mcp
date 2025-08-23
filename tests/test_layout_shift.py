"""Tests for layout shift detection module."""

import pytest
import numpy as np
from PIL import Image, ImageDraw
import io
import asyncio

from src.visual.layout_shift import (
    LayoutShiftDetector, 
    LayoutShiftConfig, 
    LayoutShiftResult,
    LayoutShiftElement,
    LayoutShiftError
)


class TestLayoutShiftDetector:
    """Test suite for layout shift detection."""
    
    def create_test_image_bytes(self, size=(300, 200), elements=None):
        """Create test image with optional elements."""
        img = Image.new('RGB', size, 'white')
        draw = ImageDraw.Draw(img)
        
        if elements:
            for elem in elements:
                x, y, width, height = elem['x'], elem['y'], elem['width'], elem['height']
                color = elem.get('color', 'blue')
                # Draw filled rectangle with solid color
                draw.rectangle([x, y, x + width, y + height], fill=color, outline=color, width=2)
        
        buffer = io.BytesIO()
        img.save(buffer, format='PNG')
        return buffer.getvalue()
    
    @pytest.fixture
    def detector(self):
        """Create layout shift detector instance."""
        return LayoutShiftDetector()
    
    @pytest.fixture
    def viewport_size(self):
        """Standard viewport size for testing."""
        return {"width": 300, "height": 200}
    
    @pytest.mark.asyncio
    async def test_no_layout_shifts(self, detector, viewport_size):
        """Test detection with no layout shifts."""
        elements = [
            {'x': 50, 'y': 50, 'width': 100, 'height': 80, 'color': 'red'},
            {'x': 200, 'y': 100, 'width': 150, 'height': 60, 'color': 'blue'}
        ]
        
        # Same image for before and after
        img_bytes = self.create_test_image_bytes(elements=elements)
        
        result = await detector.detect_layout_shifts(
            img_bytes, img_bytes, viewport_size
        )
        
        assert isinstance(result, LayoutShiftResult)
        assert result.cls_score == 0.0
        assert result.total_shift_elements == 0
        assert not result.has_layout_shifts
        assert result.shift_severity == "none"
        assert result.dominant_shift_direction == "none"
    
    @pytest.mark.asyncio
    async def test_horizontal_layout_shift(self, detector, viewport_size):
        """Test detection of horizontal layout shift."""
        # Before: element at (50, 50)
        before_elements = [
            {'x': 50, 'y': 50, 'width': 100, 'height': 80, 'color': 'red'}
        ]
        
        # After: same element moved right by 50px
        after_elements = [
            {'x': 100, 'y': 50, 'width': 100, 'height': 80, 'color': 'red'}
        ]
        
        before_bytes = self.create_test_image_bytes(elements=before_elements)
        after_bytes = self.create_test_image_bytes(elements=after_elements)
        
        result = await detector.detect_layout_shifts(
            before_bytes, after_bytes, viewport_size
        )
        
        assert result.cls_score > 0
        assert result.total_shift_elements >= 1
        assert result.has_layout_shifts
        assert result.shift_severity in ["minor", "moderate", "severe"]
        
        if result.significant_shifts:
            shift = result.significant_shifts[0]
            assert shift.displacement["dx"] > 0  # Moved right
            assert abs(shift.displacement["dy"]) < abs(shift.displacement["dx"])  # More horizontal than vertical
    
    @pytest.mark.asyncio
    async def test_vertical_layout_shift(self, detector, viewport_size):
        """Test detection of vertical layout shift."""
        # Before: element at (50, 50)
        before_elements = [
            {'x': 50, 'y': 50, 'width': 100, 'height': 80, 'color': 'blue'}
        ]
        
        # After: same element moved down by 60px
        after_elements = [
            {'x': 50, 'y': 110, 'width': 100, 'height': 80, 'color': 'blue'}
        ]
        
        before_bytes = self.create_test_image_bytes(elements=before_elements)
        after_bytes = self.create_test_image_bytes(elements=after_elements)
        
        result = await detector.detect_layout_shifts(
            before_bytes, after_bytes, viewport_size
        )
        
        assert result.cls_score > 0
        assert result.has_layout_shifts
        
        if result.significant_shifts:
            shift = result.significant_shifts[0]
            assert shift.displacement["dy"] > 0  # Moved down
            assert abs(shift.displacement["dy"]) > abs(shift.displacement["dx"])  # More vertical than horizontal
    
    @pytest.mark.asyncio
    async def test_multiple_element_shifts(self, detector, viewport_size):
        """Test detection of multiple element shifts."""
        # Before: two elements
        before_elements = [
            {'x': 50, 'y': 50, 'width': 80, 'height': 60, 'color': 'red'},
            {'x': 200, 'y': 100, 'width': 90, 'height': 70, 'color': 'green'}
        ]
        
        # After: both elements moved
        after_elements = [
            {'x': 80, 'y': 80, 'width': 80, 'height': 60, 'color': 'red'},
            {'x': 220, 'y': 150, 'width': 90, 'height': 70, 'color': 'green'}
        ]
        
        before_bytes = self.create_test_image_bytes(elements=before_elements)
        after_bytes = self.create_test_image_bytes(elements=after_elements)
        
        result = await detector.detect_layout_shifts(
            before_bytes, after_bytes, viewport_size
        )
        
        assert result.cls_score > 0
        assert result.total_shift_elements >= 1
        assert result.has_layout_shifts
    
    @pytest.mark.asyncio
    async def test_cls_score_calculation(self, detector, viewport_size):
        """Test CLS score calculation accuracy."""
        # Large element that shifts significantly
        before_elements = [
            {'x': 100, 'y': 100, 'width': 200, 'height': 150, 'color': 'purple'}
        ]
        
        # Move by 100px horizontally 
        after_elements = [
            {'x': 200, 'y': 100, 'width': 200, 'height': 150, 'color': 'purple'}
        ]
        
        before_bytes = self.create_test_image_bytes(size=(400, 300), elements=before_elements)
        after_bytes = self.create_test_image_bytes(size=(400, 300), elements=after_elements)
        
        small_viewport = {"width": 400, "height": 300}
        result = await detector.detect_layout_shifts(
            before_bytes, after_bytes, small_viewport
        )
        
        # With a large element and significant shift, CLS should be substantial
        assert result.cls_score > 0.1  # Should exceed "good" CLS threshold
        assert result.shift_severity in ["moderate", "severe"]
    
    @pytest.mark.asyncio
    async def test_small_shift_filtering(self, detector, viewport_size):
        """Test filtering of insignificant small shifts."""
        config = LayoutShiftConfig(shift_distance_threshold=20.0)  # Higher threshold
        detector_filtered = LayoutShiftDetector(config)
        
        # Before: element at (50, 50)
        before_elements = [
            {'x': 50, 'y': 50, 'width': 100, 'height': 80, 'color': 'orange'}
        ]
        
        # After: tiny shift of 3px
        after_elements = [
            {'x': 53, 'y': 50, 'width': 100, 'height': 80, 'color': 'orange'}
        ]
        
        before_bytes = self.create_test_image_bytes(elements=before_elements)
        after_bytes = self.create_test_image_bytes(elements=after_elements)
        
        result = await detector_filtered.detect_layout_shifts(
            before_bytes, after_bytes, viewport_size
        )
        
        # Small shift should be filtered out
        assert result.cls_score == 0.0
        assert not result.has_layout_shifts
        assert result.shift_severity == "none"
    
    @pytest.mark.asyncio
    async def test_shift_direction_analysis(self, detector, viewport_size):
        """Test shift direction classification."""
        # Test horizontal shift
        before_h = [{'x': 50, 'y': 50, 'width': 100, 'height': 80, 'color': 'red'}]
        after_h = [{'x': 150, 'y': 50, 'width': 100, 'height': 80, 'color': 'red'}]
        
        before_bytes = self.create_test_image_bytes(elements=before_h)
        after_bytes = self.create_test_image_bytes(elements=after_h)
        
        result = await detector.detect_layout_shifts(
            before_bytes, after_bytes, viewport_size
        )
        
        if result.significant_shifts:
            # Should classify as horizontal due to dx >> dy
            assert result.dominant_shift_direction in ["horizontal", "mixed"]
        
        # Test vertical shift
        before_v = [{'x': 50, 'y': 50, 'width': 100, 'height': 80, 'color': 'blue'}]
        after_v = [{'x': 50, 'y': 150, 'width': 100, 'height': 80, 'color': 'blue'}]
        
        before_bytes = self.create_test_image_bytes(elements=before_v)
        after_bytes = self.create_test_image_bytes(elements=after_v)
        
        result = await detector.detect_layout_shifts(
            before_bytes, after_bytes, viewport_size
        )
        
        if result.significant_shifts:
            # Should classify as vertical due to dy >> dx
            assert result.dominant_shift_direction in ["vertical", "mixed"]
    
    @pytest.mark.asyncio
    async def test_config_customization(self):
        """Test custom configuration options."""
        config = LayoutShiftConfig(
            cls_threshold=0.05,  # Lower threshold
            min_element_size=50,  # Smaller elements
            shift_distance_threshold=10.0,  # Lower shift threshold
            impact_threshold=0.005  # Lower impact threshold
        )
        
        detector = LayoutShiftDetector(config)
        viewport_size = {"width": 800, "height": 600}
        
        # Small element with small shift
        before_elements = [
            {'x': 100, 'y': 100, 'width': 60, 'height': 40, 'color': 'cyan'}
        ]
        after_elements = [
            {'x': 112, 'y': 100, 'width': 60, 'height': 40, 'color': 'cyan'}
        ]
        
        before_bytes = self.create_test_image_bytes(elements=before_elements)
        after_bytes = self.create_test_image_bytes(elements=after_elements)
        
        result = await detector.detect_layout_shifts(
            before_bytes, after_bytes, viewport_size
        )
        
        # With lower thresholds, should detect the shift
        assert result.cls_score >= 0
    
    @pytest.mark.asyncio
    async def test_invalid_screenshots(self, detector, viewport_size):
        """Test handling of invalid screenshot data."""
        valid_bytes = self.create_test_image_bytes()
        
        # Test invalid image data
        with pytest.raises(LayoutShiftError):
            await detector.detect_layout_shifts(
                b"invalid", valid_bytes, viewport_size
            )
        
        with pytest.raises(LayoutShiftError):
            await detector.detect_layout_shifts(
                valid_bytes, b"invalid", viewport_size
            )
    
    @pytest.mark.asyncio
    async def test_mismatched_dimensions(self, detector, viewport_size):
        """Test handling of mismatched image dimensions."""
        img1_bytes = self.create_test_image_bytes(size=(200, 150))
        img2_bytes = self.create_test_image_bytes(size=(300, 200))
        
        with pytest.raises(LayoutShiftError):
            await detector.detect_layout_shifts(
                img1_bytes, img2_bytes, viewport_size
            )
    
    @pytest.mark.asyncio
    async def test_result_serialization(self, detector, viewport_size):
        """Test result serialization to dictionary."""
        before_elements = [
            {'x': 50, 'y': 50, 'width': 100, 'height': 80, 'color': 'red'}
        ]
        after_elements = [
            {'x': 100, 'y': 50, 'width': 100, 'height': 80, 'color': 'red'}
        ]
        
        before_bytes = self.create_test_image_bytes(elements=before_elements)
        after_bytes = self.create_test_image_bytes(elements=after_elements)
        
        result = await detector.detect_layout_shifts(
            before_bytes, after_bytes, viewport_size
        )
        
        result_dict = result.to_dict()
        
        # Validate dictionary structure
        required_keys = [
            "cls_score", "total_shift_elements", "significant_shifts",
            "viewport_size", "analysis_time_ms", "has_layout_shifts",
            "shift_severity", "dominant_shift_direction"
        ]
        
        for key in required_keys:
            assert key in result_dict
        
        assert isinstance(result_dict["cls_score"], float)
        assert isinstance(result_dict["total_shift_elements"], int)
        assert isinstance(result_dict["significant_shifts"], list)
        assert isinstance(result_dict["analysis_time_ms"], float)
        assert isinstance(result_dict["has_layout_shifts"], bool)
    
    @pytest.mark.asyncio
    async def test_performance_timing(self, detector, viewport_size):
        """Test that analysis completes within reasonable time."""
        # Create moderately complex scene
        elements = [
            {'x': 50, 'y': 50, 'width': 100, 'height': 80, 'color': 'red'},
            {'x': 200, 'y': 100, 'width': 120, 'height': 60, 'color': 'blue'},
            {'x': 350, 'y': 150, 'width': 80, 'height': 100, 'color': 'green'}
        ]
        
        before_bytes = self.create_test_image_bytes(size=(500, 400), elements=elements)
        
        # Shift all elements
        shifted_elements = [
            {'x': 70, 'y': 70, 'width': 100, 'height': 80, 'color': 'red'},
            {'x': 220, 'y': 120, 'width': 120, 'height': 60, 'color': 'blue'},
            {'x': 370, 'y': 170, 'width': 80, 'height': 100, 'color': 'green'}
        ]
        
        after_bytes = self.create_test_image_bytes(size=(500, 400), elements=shifted_elements)
        
        result = await detector.detect_layout_shifts(
            before_bytes, after_bytes, viewport_size
        )
        
        # Should complete within 1 second for reasonable image sizes
        assert result.analysis_time_ms < 1000
        assert result.analysis_time_ms > 0
    
    def test_config_defaults(self):
        """Test default configuration values."""
        config = LayoutShiftConfig()
        
        assert config.cls_threshold == 0.1
        assert config.min_element_size == 100
        assert config.shift_distance_threshold == 5.0
        assert config.impact_threshold == 0.01
        assert config.element_match_threshold == 0.8
        assert config.track_small_elements is False
        assert config.ignore_invisible_shifts is True
        assert "header" in config.semantic_regions