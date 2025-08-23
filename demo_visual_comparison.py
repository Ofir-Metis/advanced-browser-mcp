#!/usr/bin/env python3
"""Demo of the Advanced Browser MCP visual comparison capabilities."""

import asyncio
import logging
from pathlib import Path
from PIL import Image, ImageDraw
import io

from src.visual.comparator import ScreenshotComparator, ComparisonConfig

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def create_test_image(size=(200, 150), color='white', add_elements=False):
    """Create a test image for demonstration."""
    img = Image.new('RGB', size, color=color)
    
    if add_elements:
        draw = ImageDraw.Draw(img)
        # Add some visual elements
        draw.rectangle([20, 20, 80, 80], fill='red', outline='black')
        draw.ellipse([120, 30, 180, 90], fill='blue', outline='darkblue')
        draw.rectangle([50, 100, 150, 120], fill='green')
    
    return img


def image_to_bytes(img):
    """Convert PIL Image to bytes."""
    buffer = io.BytesIO()
    img.save(buffer, format='PNG')
    return buffer.getvalue()


async def demo_identical_images():
    """Demo comparison of identical images."""
    logger.info("=== Demo: Identical Images ===")
    
    # Create identical images
    img1 = create_test_image(add_elements=True)
    img2 = create_test_image(add_elements=True)
    
    bytes1 = image_to_bytes(img1)
    bytes2 = image_to_bytes(img2)
    
    # Compare using the visual comparator
    comparator = ScreenshotComparator()
    result = await comparator.compare_screenshots(bytes1, bytes2)
    
    logger.info(f"Similarity Score: {result.similarity_score:.3f}")
    logger.info(f"SSIM Score: {result.ssim_score:.3f}")
    logger.info(f"MSE Score: {result.mse_score:.3f}")
    logger.info(f"Hash Difference: {result.hash_difference}")
    logger.info(f"Significant Changes: {result.has_significant_changes}")
    logger.info(f"Analysis Time: {result.analysis_time_ms:.1f}ms")
    logger.info(f"Confidence: {result.confidence_score:.3f}")
    logger.info(f"Change Regions: {len(result.change_regions)}")
    
    return result


async def demo_different_images():
    """Demo comparison of different images."""
    logger.info("=== Demo: Different Images ===")
    
    # Create different images
    img1 = create_test_image(color='lightblue', add_elements=True)
    img2 = create_test_image(color='lightgreen', add_elements=True)
    
    # Modify the second image
    draw = ImageDraw.Draw(img2)
    draw.rectangle([100, 50, 140, 90], fill='yellow')  # Add different element
    
    bytes1 = image_to_bytes(img1)
    bytes2 = image_to_bytes(img2)
    
    # Compare using the visual comparator
    comparator = ScreenshotComparator()
    result = await comparator.compare_screenshots(bytes1, bytes2)
    
    logger.info(f"Similarity Score: {result.similarity_score:.3f}")
    logger.info(f"SSIM Score: {result.ssim_score:.3f}")
    logger.info(f"MSE Score: {result.mse_score:.3f}")
    logger.info(f"Hash Difference: {result.hash_difference}")
    logger.info(f"Significant Changes: {result.has_significant_changes}")
    logger.info(f"Analysis Time: {result.analysis_time_ms:.1f}ms")
    logger.info(f"Confidence: {result.confidence_score:.3f}")
    logger.info(f"Change Regions: {len(result.change_regions)}")
    
    if result.change_regions:
        logger.info("Detected change regions:")
        for i, region in enumerate(result.change_regions[:3]):  # Show first 3
            logger.info(
                f"  Region {i+1}: ({region['x']}, {region['y']}) "
                f"{region['width']}x{region['height']}, "
                f"area={region['area']}, intensity={region['intensity']:.1f}"
            )
    
    return result


async def demo_with_masking():
    """Demo comparison with masked regions."""
    logger.info("=== Demo: Masked Comparison ===")
    
    # Create images with differences
    img1 = create_test_image(color='white', add_elements=True)
    img2 = create_test_image(color='white', add_elements=True)
    
    # Add a significant difference in the center
    draw = ImageDraw.Draw(img2)
    draw.rectangle([90, 60, 110, 90], fill='red')
    
    bytes1 = image_to_bytes(img1)
    bytes2 = image_to_bytes(img2)
    
    # First, compare without masking
    comparator = ScreenshotComparator()
    result_no_mask = await comparator.compare_screenshots(bytes1, bytes2)
    
    logger.info("Without masking:")
    logger.info(f"  Similarity: {result_no_mask.similarity_score:.3f}")
    logger.info(f"  Changes: {result_no_mask.has_significant_changes}")
    logger.info(f"  Regions: {len(result_no_mask.change_regions)}")
    
    # Now compare with masking the different area
    mask_regions = [{"x": 85, "y": 55, "width": 30, "height": 40}]
    result_masked = await comparator.compare_screenshots(bytes1, bytes2, mask_regions)
    
    logger.info("With masking:")
    logger.info(f"  Similarity: {result_masked.similarity_score:.3f}")
    logger.info(f"  Changes: {result_masked.has_significant_changes}")
    logger.info(f"  Regions: {len(result_masked.change_regions)}")
    
    return result_no_mask, result_masked


async def demo_noise_filtering():
    """Demo noise filtering effects."""
    logger.info("=== Demo: Noise Filtering ===")
    
    # Create base image
    img = create_test_image(add_elements=True)
    bytes1 = image_to_bytes(img)
    bytes2 = image_to_bytes(img)  # Same image
    
    # Compare with noise filtering enabled
    config_with_filter = ComparisonConfig(noise_filter_enabled=True)
    comparator_filtered = ScreenshotComparator(config_with_filter)
    result_filtered = await comparator_filtered.compare_screenshots(bytes1, bytes2)
    
    # Compare with noise filtering disabled
    config_no_filter = ComparisonConfig(noise_filter_enabled=False)
    comparator_no_filter = ScreenshotComparator(config_no_filter)
    result_no_filter = await comparator_no_filter.compare_screenshots(bytes1, bytes2)
    
    logger.info("With noise filtering:")
    logger.info(f"  Analysis time: {result_filtered.analysis_time_ms:.1f}ms")
    logger.info(f"  Noise filtered: {result_filtered.noise_filtered}")
    
    logger.info("Without noise filtering:")
    logger.info(f"  Analysis time: {result_no_filter.analysis_time_ms:.1f}ms")
    logger.info(f"  Noise filtered: {result_no_filter.noise_filtered}")
    
    return result_filtered, result_no_filter


async def main():
    """Run all demos."""
    logger.info("🚀 Advanced Browser MCP - Visual Comparison Demo")
    logger.info("=" * 60)
    
    try:
        # Demo 1: Identical images
        await demo_identical_images()
        print()
        
        # Demo 2: Different images  
        await demo_different_images()
        print()
        
        # Demo 3: Masked comparison
        await demo_with_masking()
        print()
        
        # Demo 4: Noise filtering
        await demo_noise_filtering()
        print()
        
        logger.info("✅ All demos completed successfully!")
        
    except Exception as e:
        logger.error(f"❌ Demo failed: {e}")
        raise


if __name__ == "__main__":
    asyncio.run(main())