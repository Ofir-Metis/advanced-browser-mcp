"""Tests for the ScreenshotComparator module."""

import pytest
import numpy as np
from PIL import Image
import io
from unittest.mock import patch, MagicMock

from src.visual.comparator import (
    ScreenshotComparator, 
    ComparisonConfig, 
    ComparisonResult,
    ComparisonError
)


class TestComparisonConfig:
    """Test ComparisonConfig dataclass."""
    
    def test_default_config(self):
        """Test default configuration values."""
        config = ComparisonConfig()
        
        assert config.similarity_threshold == 0.95
        assert config.ssim_threshold == 0.98
        assert config.mse_threshold == 100.0
        assert config.hash_threshold == 5
        assert config.noise_filter_enabled is True
        assert config.gaussian_blur_sigma == 0.5
        assert config.min_change_area == 100
        assert config.ignore_anti_aliasing is True
        assert "header" in config.semantic_regions
        assert "footer" in config.semantic_regions
    
    def test_custom_config(self):
        """Test custom configuration values."""
        config = ComparisonConfig(
            similarity_threshold=0.90,
            ssim_threshold=0.95,
            noise_filter_enabled=False
        )
        
        assert config.similarity_threshold == 0.90
        assert config.ssim_threshold == 0.95
        assert config.noise_filter_enabled is False


class TestComparisonResult:
    """Test ComparisonResult dataclass."""
    
    def test_to_dict(self):
        """Test conversion to dictionary."""
        result = ComparisonResult(
            similarity_score=0.95,
            ssim_score=0.98,
            mse_score=50.0,
            hash_difference=2,
            has_significant_changes=False,
            change_regions=[],
            analysis_time_ms=125.5,
            noise_filtered=True,
            confidence_score=0.92
        )
        
        result_dict = result.to_dict()
        
        assert result_dict["similarity_score"] == 0.95
        assert result_dict["ssim_score"] == 0.98
        assert result_dict["mse_score"] == 50.0
        assert result_dict["hash_difference"] == 2
        assert result_dict["has_significant_changes"] is False
        assert result_dict["change_regions"] == []
        assert result_dict["analysis_time_ms"] == 125.5
        assert result_dict["noise_filtered"] is True
        assert result_dict["confidence_score"] == 0.92


class TestScreenshotComparator:
    """Test ScreenshotComparator class."""
    
    def create_test_image_bytes(self, color: str = "red", size: tuple = (100, 100)) -> bytes:
        """Create test image bytes."""
        img = Image.new('RGB', size, color=color)
        buffer = io.BytesIO()
        img.save(buffer, format='PNG')
        return buffer.getvalue()
    
    def test_init_default_config(self):
        """Test initialization with default config."""
        comparator = ScreenshotComparator()
        
        assert comparator.config is not None
        assert comparator.config.similarity_threshold == 0.95
        assert isinstance(comparator._cache, dict)
    
    def test_init_custom_config(self):
        """Test initialization with custom config."""
        config = ComparisonConfig(similarity_threshold=0.90)
        comparator = ScreenshotComparator(config)
        
        assert comparator.config.similarity_threshold == 0.90
    
    @pytest.mark.asyncio
    async def test_compare_identical_screenshots(self):
        """Test comparison of identical screenshots."""
        comparator = ScreenshotComparator()
        image_bytes = self.create_test_image_bytes("red", (50, 50))
        
        result = await comparator.compare_screenshots(image_bytes, image_bytes)
        
        assert isinstance(result, ComparisonResult)
        assert result.similarity_score > 0.99
        assert result.ssim_score > 0.99
        assert result.mse_score < 1.0
        assert result.hash_difference == 0
        assert not result.has_significant_changes
        assert len(result.change_regions) == 0
        assert result.analysis_time_ms > 0
        assert result.confidence_score > 0.9
    
    @pytest.mark.asyncio
    async def test_compare_different_screenshots(self):
        """Test comparison of different screenshots."""
        comparator = ScreenshotComparator()
        red_image = self.create_test_image_bytes("red", (50, 50))
        blue_image = self.create_test_image_bytes("blue", (50, 50))
        
        result = await comparator.compare_screenshots(red_image, blue_image)
        
        assert result.similarity_score < 0.9
        assert result.ssim_score < 0.9
        assert result.mse_score > 100
        assert result.hash_difference > 0
        assert result.has_significant_changes
        assert result.analysis_time_ms > 0
    
    @pytest.mark.asyncio
    async def test_compare_with_mask_regions(self):
        """Test comparison with masked regions."""
        comparator = ScreenshotComparator()
        red_image = self.create_test_image_bytes("red", (100, 100))
        blue_image = self.create_test_image_bytes("blue", (100, 100))
        
        # Mask the entire image
        mask_regions = [{"x": 0, "y": 0, "width": 100, "height": 100}]
        
        result = await comparator.compare_screenshots(
            red_image, blue_image, mask_regions
        )
        
        # With full masking, images should appear identical
        assert result.similarity_score > 0.99
        assert not result.has_significant_changes
    
    @pytest.mark.asyncio
    async def test_compare_incompatible_sizes(self):
        """Test comparison of images with different sizes."""
        comparator = ScreenshotComparator()
        small_image = self.create_test_image_bytes("red", (50, 50))
        large_image = self.create_test_image_bytes("red", (100, 100))
        
        with pytest.raises(ValueError, match="Image dimensions don't match"):
            await comparator.compare_screenshots(small_image, large_image)
    
    @pytest.mark.asyncio
    async def test_compare_invalid_image_data(self):
        """Test comparison with invalid image data."""
        comparator = ScreenshotComparator()
        valid_image = self.create_test_image_bytes("red")
        invalid_data = b"not an image"
        
        with pytest.raises(ValueError, match="Invalid image data"):
            await comparator.compare_screenshots(valid_image, invalid_data)
    
    def test_bytes_to_array_valid_image(self):
        """Test conversion of valid image bytes to array."""
        comparator = ScreenshotComparator()
        image_bytes = self.create_test_image_bytes("red", (10, 10))
        
        array = comparator._bytes_to_array(image_bytes)
        
        assert isinstance(array, np.ndarray)
        assert array.shape == (10, 10, 3)  # RGB image
        assert array.dtype == np.uint8
    
    def test_bytes_to_array_invalid_data(self):
        """Test conversion of invalid data raises error."""
        comparator = ScreenshotComparator()
        
        with pytest.raises(ValueError, match="Invalid image data"):
            comparator._bytes_to_array(b"invalid data")
    
    def test_apply_noise_filter(self):
        """Test noise filtering application."""
        comparator = ScreenshotComparator()
        test_array = np.random.randint(0, 255, (50, 50, 3), dtype=np.uint8)
        
        filtered = comparator._apply_noise_filter(test_array)
        
        assert isinstance(filtered, np.ndarray)
        assert filtered.shape == test_array.shape
        # Filtered image should be slightly different
        assert not np.array_equal(test_array, filtered.astype(np.uint8))
    
    def test_apply_masks(self):
        """Test mask application."""
        comparator = ScreenshotComparator()
        test_array = np.ones((100, 100, 3), dtype=np.uint8) * 255  # White image
        mask_regions = [{"x": 25, "y": 25, "width": 50, "height": 50}]
        
        masked = comparator._apply_masks(test_array, mask_regions)
        
        # Check that masked region is black (0)
        assert np.all(masked[25:75, 25:75] == 0)
        # Check that unmasked regions are still white
        assert np.all(masked[0:25, 0:25] == 255)
    
    def test_calculate_ssim(self):
        """Test SSIM calculation."""
        comparator = ScreenshotComparator()
        img1 = np.ones((50, 50, 3), dtype=np.uint8) * 255
        img2 = np.ones((50, 50, 3), dtype=np.uint8) * 255
        
        ssim_score = comparator._calculate_ssim(img1, img2)
        
        assert isinstance(ssim_score, float)
        assert ssim_score == 1.0  # Identical images
    
    def test_calculate_mse(self):
        """Test MSE calculation."""
        comparator = ScreenshotComparator()
        img1 = np.ones((50, 50, 3), dtype=np.uint8) * 255
        img2 = np.ones((50, 50, 3), dtype=np.uint8) * 255
        
        mse_score = comparator._calculate_mse(img1, img2)
        
        assert isinstance(mse_score, float)
        assert mse_score == 0.0  # Identical images
    
    def test_detect_change_regions_no_changes(self):
        """Test change region detection with identical images."""
        comparator = ScreenshotComparator()
        img1 = np.ones((100, 100, 3), dtype=np.uint8) * 128
        img2 = np.ones((100, 100, 3), dtype=np.uint8) * 128
        
        regions = comparator._detect_change_regions(img1, img2)
        
        assert isinstance(regions, list)
        assert len(regions) == 0
    
    def test_detect_change_regions_with_changes(self):
        """Test change region detection with different images."""
        comparator = ScreenshotComparator()
        img1 = np.zeros((100, 100, 3), dtype=np.uint8)
        img2 = np.zeros((100, 100, 3), dtype=np.uint8)
        
        # Create a significant change in the center
        img2[25:75, 25:75] = 255
        
        regions = comparator._detect_change_regions(img1, img2)
        
        assert len(regions) >= 1
        if len(regions) > 0:
            region = regions[0]
            assert "x" in region
            assert "y" in region  
            assert "width" in region
            assert "height" in region
            assert "area" in region
            assert "intensity" in region
    
    def test_calculate_weighted_similarity(self):
        """Test weighted similarity calculation."""
        comparator = ScreenshotComparator()
        
        # Test perfect similarity
        similarity = comparator._calculate_weighted_similarity(1.0, 0.0, 0)
        assert similarity > 0.95
        
        # Test poor similarity
        similarity = comparator._calculate_weighted_similarity(0.5, 5000.0, 30)
        assert similarity < 0.5
    
    def test_evaluate_significance_no_changes(self):
        """Test significance evaluation with no changes."""
        comparator = ScreenshotComparator()
        
        is_significant = comparator._evaluate_significance(
            similarity=0.99, ssim=0.99, mse=1.0, hash_diff=0, regions=[]
        )
        
        assert not is_significant
    
    def test_evaluate_significance_with_changes(self):
        """Test significance evaluation with changes."""
        comparator = ScreenshotComparator()
        
        is_significant = comparator._evaluate_significance(
            similarity=0.80, ssim=0.85, mse=500.0, hash_diff=10, regions=[]
        )
        
        assert is_significant
    
    def test_calculate_confidence(self):
        """Test confidence calculation."""
        comparator = ScreenshotComparator()
        
        # High confidence scenario
        confidence = comparator._calculate_confidence(0.99, 1.0, 0)
        assert confidence > 0.8
        
        # Low confidence scenario  
        confidence = comparator._calculate_confidence(0.5, 10000.0, 20)
        assert confidence < 0.5
    
    @pytest.mark.asyncio
    async def test_noise_filter_disabled(self):
        """Test comparison with noise filtering disabled."""
        config = ComparisonConfig(noise_filter_enabled=False)
        comparator = ScreenshotComparator(config)
        image_bytes = self.create_test_image_bytes("red")
        
        result = await comparator.compare_screenshots(image_bytes, image_bytes)
        
        assert not result.noise_filtered
    
    @pytest.mark.asyncio
    async def test_noise_filter_enabled(self):
        """Test comparison with noise filtering enabled.""" 
        config = ComparisonConfig(noise_filter_enabled=True)
        comparator = ScreenshotComparator(config)
        image_bytes = self.create_test_image_bytes("red")
        
        result = await comparator.compare_screenshots(image_bytes, image_bytes)
        
        assert result.noise_filtered


@pytest.mark.integration
class TestScreenshotComparatorIntegration:
    """Integration tests for ScreenshotComparator."""
    
    @pytest.mark.asyncio
    async def test_end_to_end_comparison_workflow(self):
        """Test complete comparison workflow."""
        comparator = ScreenshotComparator()
        
        # Create test images with subtle differences
        img1 = Image.new('RGB', (200, 150), color='white')
        img2 = Image.new('RGB', (200, 150), color='white')
        
        # Add a small red rectangle to second image
        from PIL import ImageDraw
        draw = ImageDraw.Draw(img2)
        draw.rectangle([50, 50, 100, 100], fill='red')
        
        # Convert to bytes
        buffer1 = io.BytesIO()
        buffer2 = io.BytesIO() 
        img1.save(buffer1, format='PNG')
        img2.save(buffer2, format='PNG')
        
        bytes1 = buffer1.getvalue()
        bytes2 = buffer2.getvalue()
        
        # Run comparison
        result = await comparator.compare_screenshots(bytes1, bytes2)
        
        # Verify results
        assert result.has_significant_changes
        assert result.similarity_score < 0.95
        assert len(result.change_regions) >= 1
        assert result.analysis_time_ms > 0
        assert result.confidence_score > 0
        
        # Check that change region approximately matches the red rectangle
        if result.change_regions:
            region = result.change_regions[0]
            assert 40 <= region["x"] <= 60  # Approximate location
            assert 40 <= region["y"] <= 60
            assert region["area"] >= 1000  # Significant area