#!/usr/bin/env python3
"""Demo of the Advanced Browser MCP layout shift detection capabilities."""

import asyncio
import logging
from pathlib import Path
from PIL import Image, ImageDraw
import io

from src.visual.layout_shift import LayoutShiftDetector, LayoutShiftConfig

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def create_webpage_mockup(size=(800, 600), layout="default"):
    """Create a mockup webpage layout for demonstration."""
    img = Image.new('RGB', size, color='white')
    draw = ImageDraw.Draw(img)
    
    if layout == "default":
        # Header
        draw.rectangle([0, 0, size[0], 80], fill='#2c3e50', outline='black')
        draw.text((20, 30), "Website Header", fill='white')
        
        # Navigation
        draw.rectangle([0, 80, size[0], 120], fill='#34495e', outline='black')
        draw.text((20, 90), "Navigation Menu", fill='white')
        
        # Main content
        draw.rectangle([20, 140, 580, 400], fill='#ecf0f1', outline='black')
        draw.text((30, 160), "Main Content Area", fill='black')
        draw.rectangle([50, 200, 200, 300], fill='lightblue', outline='blue')
        draw.rectangle([250, 200, 400, 280], fill='lightgreen', outline='green')
        draw.rectangle([450, 220, 550, 320], fill='lightcoral', outline='red')
        
        # Sidebar
        draw.rectangle([600, 140, 780, 500], fill='#bdc3c7', outline='black')
        draw.text((610, 160), "Sidebar", fill='black')
        draw.rectangle([620, 200, 760, 280], fill='gold', outline='orange')
        draw.rectangle([620, 300, 760, 380], fill='lightpink', outline='red')
        
        # Footer
        draw.rectangle([0, 520, size[0], size[1]], fill='#7f8c8d', outline='black')
        draw.text((20, 540), "Website Footer", fill='white')
    
    elif layout == "content_shift":
        # Same as default but main content elements shifted
        # Header (unchanged)
        draw.rectangle([0, 0, size[0], 80], fill='#2c3e50', outline='black')
        draw.text((20, 30), "Website Header", fill='white')
        
        # Navigation (unchanged)
        draw.rectangle([0, 80, size[0], 120], fill='#34495e', outline='black')
        draw.text((20, 90), "Navigation Menu", fill='white')
        
        # Main content with shifted elements
        draw.rectangle([20, 140, 580, 400], fill='#ecf0f1', outline='black')
        draw.text((30, 160), "Main Content Area", fill='black')
        # Elements shifted down by 40px and right by 30px
        draw.rectangle([80, 240, 230, 340], fill='lightblue', outline='blue')
        draw.rectangle([280, 240, 430, 320], fill='lightgreen', outline='green')
        draw.rectangle([480, 260, 580, 360], fill='lightcoral', outline='red')
        
        # Sidebar (unchanged)
        draw.rectangle([600, 140, 780, 500], fill='#bdc3c7', outline='black')
        draw.text((610, 160), "Sidebar", fill='black')
        draw.rectangle([620, 200, 760, 280], fill='gold', outline='orange')
        draw.rectangle([620, 300, 760, 380], fill='lightpink', outline='red')
        
        # Footer (unchanged)
        draw.rectangle([0, 520, size[0], size[1]], fill='#7f8c8d', outline='black')
        draw.text((20, 540), "Website Footer", fill='white')
    
    elif layout == "sidebar_collapse":
        # Sidebar collapsed, content expanded
        # Header (unchanged)
        draw.rectangle([0, 0, size[0], 80], fill='#2c3e50', outline='black')
        draw.text((20, 30), "Website Header", fill='white')
        
        # Navigation (unchanged)
        draw.rectangle([0, 80, size[0], 120], fill='#34495e', outline='black')
        draw.text((20, 90), "Navigation Menu", fill='white')
        
        # Expanded main content
        draw.rectangle([20, 140, 780, 400], fill='#ecf0f1', outline='black')
        draw.text((30, 160), "Main Content Area (Expanded)", fill='black')
        draw.rectangle([50, 200, 200, 300], fill='lightblue', outline='blue')
        draw.rectangle([250, 200, 400, 280], fill='lightgreen', outline='green')
        draw.rectangle([450, 220, 550, 320], fill='lightcoral', outline='red')
        # Additional content that appeared when sidebar collapsed
        draw.rectangle([580, 200, 760, 350], fill='lightyellow', outline='orange')
        draw.text((590, 220), "New Content", fill='black')
        
        # No sidebar (collapsed)
        
        # Footer (unchanged)
        draw.rectangle([0, 520, size[0], size[1]], fill='#7f8c8d', outline='black')
        draw.text((20, 540), "Website Footer", fill='white')
    
    return img


def image_to_bytes(img):
    """Convert PIL Image to bytes."""
    buffer = io.BytesIO()
    img.save(buffer, format='PNG')
    return buffer.getvalue()


async def demo_no_layout_shift():
    """Demo with no layout shifts."""
    logger.info("=== Demo: No Layout Shifts ===")
    
    # Create identical layouts
    img1 = create_webpage_mockup(layout="default")
    img2 = create_webpage_mockup(layout="default")
    
    bytes1 = image_to_bytes(img1)
    bytes2 = image_to_bytes(img2)
    
    # Detect layout shifts
    detector = LayoutShiftDetector()
    viewport_size = {"width": 800, "height": 600}
    result = await detector.detect_layout_shifts(bytes1, bytes2, viewport_size)
    
    logger.info(f"CLS Score: {result.cls_score:.3f}")
    logger.info(f"Total Shift Elements: {result.total_shift_elements}")
    logger.info(f"Significant Shifts: {len(result.significant_shifts)}")
    logger.info(f"Has Layout Shifts: {result.has_layout_shifts}")
    logger.info(f"Shift Severity: {result.shift_severity}")
    logger.info(f"Dominant Direction: {result.dominant_shift_direction}")
    logger.info(f"Analysis Time: {result.analysis_time_ms:.1f}ms")
    
    return result


async def demo_content_shift():
    """Demo with content element shifts."""
    logger.info("=== Demo: Content Element Shifts ===")
    
    # Before and after with shifted content elements
    before_img = create_webpage_mockup(layout="default")
    after_img = create_webpage_mockup(layout="content_shift")
    
    before_bytes = image_to_bytes(before_img)
    after_bytes = image_to_bytes(after_img)
    
    # Detect layout shifts
    detector = LayoutShiftDetector()
    viewport_size = {"width": 800, "height": 600}
    result = await detector.detect_layout_shifts(before_bytes, after_bytes, viewport_size)
    
    logger.info(f"CLS Score: {result.cls_score:.3f}")
    logger.info(f"Total Shift Elements: {result.total_shift_elements}")
    logger.info(f"Significant Shifts: {len(result.significant_shifts)}")
    logger.info(f"Has Layout Shifts: {result.has_layout_shifts}")
    logger.info(f"Shift Severity: {result.shift_severity}")
    logger.info(f"Dominant Direction: {result.dominant_shift_direction}")
    logger.info(f"Analysis Time: {result.analysis_time_ms:.1f}ms")
    
    # Show details of detected shifts
    if result.significant_shifts:
        logger.info("Detected significant shifts:")
        for i, shift in enumerate(result.significant_shifts[:3]):  # Show first 3
            logger.info(
                f"  Shift {i+1}: {shift.selector} moved "
                f"dx={shift.displacement['dx']:.1f}px, dy={shift.displacement['dy']:.1f}px "
                f"(distance={shift.displacement['distance']:.1f}px), "
                f"impact={shift.impact_fraction:.3f}, score={shift.shift_score:.4f}"
            )
    
    return result


async def demo_sidebar_collapse():
    """Demo with sidebar collapse causing content shifts."""
    logger.info("=== Demo: Sidebar Collapse Layout Shift ===")
    
    # Before: with sidebar, After: sidebar collapsed
    before_img = create_webpage_mockup(layout="default")
    after_img = create_webpage_mockup(layout="sidebar_collapse")
    
    before_bytes = image_to_bytes(before_img)
    after_bytes = image_to_bytes(after_img)
    
    # Detect layout shifts
    detector = LayoutShiftDetector()
    viewport_size = {"width": 800, "height": 600}
    result = await detector.detect_layout_shifts(before_bytes, after_bytes, viewport_size)
    
    logger.info(f"CLS Score: {result.cls_score:.3f}")
    logger.info(f"Total Shift Elements: {result.total_shift_elements}")
    logger.info(f"Significant Shifts: {len(result.significant_shifts)}")
    logger.info(f"Has Layout Shifts: {result.has_layout_shifts}")
    logger.info(f"Shift Severity: {result.shift_severity}")
    logger.info(f"Dominant Direction: {result.dominant_shift_direction}")
    logger.info(f"Analysis Time: {result.analysis_time_ms:.1f}ms")
    
    # Analyze the type of shift
    if result.cls_score > 0.1:
        logger.info("🚨 CLS score exceeds Google's 'good' threshold (0.1)")
    elif result.cls_score > 0.05:
        logger.info("⚠️  CLS score is in the 'needs improvement' range")
    else:
        logger.info("✅ CLS score is in the 'good' range")
    
    return result


async def demo_with_custom_config():
    """Demo with custom configuration for sensitive detection."""
    logger.info("=== Demo: Custom Sensitive Configuration ===")
    
    # More sensitive configuration
    config = LayoutShiftConfig(
        cls_threshold=0.05,  # Lower threshold (more sensitive)
        min_element_size=50,  # Track smaller elements
        shift_distance_threshold=3.0,  # Detect smaller shifts
        impact_threshold=0.005  # Lower impact threshold
    )
    
    # Create slight content shift
    before_img = create_webpage_mockup(layout="default")
    after_img = create_webpage_mockup(layout="content_shift")
    
    before_bytes = image_to_bytes(before_img)
    after_bytes = image_to_bytes(after_img)
    
    # Compare with default vs custom config
    default_detector = LayoutShiftDetector()
    custom_detector = LayoutShiftDetector(config)
    
    viewport_size = {"width": 800, "height": 600}
    
    default_result = await default_detector.detect_layout_shifts(
        before_bytes, after_bytes, viewport_size
    )
    custom_result = await custom_detector.detect_layout_shifts(
        before_bytes, after_bytes, viewport_size
    )
    
    logger.info("Default Configuration:")
    logger.info(f"  CLS Score: {default_result.cls_score:.3f}")
    logger.info(f"  Significant Shifts: {len(default_result.significant_shifts)}")
    logger.info(f"  Has Layout Shifts: {default_result.has_layout_shifts}")
    
    logger.info("Custom Sensitive Configuration:")
    logger.info(f"  CLS Score: {custom_result.cls_score:.3f}")
    logger.info(f"  Significant Shifts: {len(custom_result.significant_shifts)}")
    logger.info(f"  Has Layout Shifts: {custom_result.has_layout_shifts}")
    
    return default_result, custom_result


async def demo_cls_severity_classification():
    """Demo CLS severity classification."""
    logger.info("=== Demo: CLS Severity Classification ===")
    
    # Test different shift scenarios
    scenarios = [
        ("no_shift", "default", "default"),
        ("minor_shift", "default", "content_shift"), 
        ("major_shift", "default", "sidebar_collapse")
    ]
    
    detector = LayoutShiftDetector()
    viewport_size = {"width": 800, "height": 600}
    
    for scenario_name, before_layout, after_layout in scenarios:
        before_img = create_webpage_mockup(layout=before_layout)
        after_img = create_webpage_mockup(layout=after_layout)
        
        before_bytes = image_to_bytes(before_img)
        after_bytes = image_to_bytes(after_img)
        
        result = await detector.detect_layout_shifts(
            before_bytes, after_bytes, viewport_size
        )
        
        logger.info(f"{scenario_name.replace('_', ' ').title()}:")
        logger.info(f"  CLS Score: {result.cls_score:.3f}")
        logger.info(f"  Severity: {result.shift_severity}")
        logger.info(f"  Google Classification: {classify_google_cls(result.cls_score)}")
        logger.info("")


def classify_google_cls(cls_score):
    """Classify CLS according to Google's thresholds."""
    if cls_score <= 0.1:
        return "Good"
    elif cls_score <= 0.25:
        return "Needs Improvement"  
    else:
        return "Poor"


async def main():
    """Run all layout shift demos."""
    logger.info("🚀 Advanced Browser MCP - Layout Shift Detection Demo")
    logger.info("=" * 70)
    
    try:
        # Demo 1: No layout shifts
        await demo_no_layout_shift()
        print()
        
        # Demo 2: Content element shifts
        await demo_content_shift()
        print()
        
        # Demo 3: Sidebar collapse
        await demo_sidebar_collapse()
        print()
        
        # Demo 4: Custom configuration
        await demo_with_custom_config()
        print()
        
        # Demo 5: Severity classification
        await demo_cls_severity_classification()
        print()
        
        logger.info("✅ All layout shift demos completed successfully!")
        
    except Exception as e:
        logger.error(f"❌ Demo failed: {e}")
        raise


if __name__ == "__main__":
    asyncio.run(main())