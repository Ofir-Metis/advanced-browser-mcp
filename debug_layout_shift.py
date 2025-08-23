#!/usr/bin/env python3
"""Debug layout shift detection."""

import asyncio
import numpy as np
from PIL import Image, ImageDraw
import io

from src.visual.layout_shift import LayoutShiftDetector, LayoutShiftConfig


def create_test_image_bytes(size=(200, 150), elements=None):
    """Create test image with optional elements."""
    img = Image.new('RGB', size, 'white')
    draw = ImageDraw.Draw(img)
    
    if elements:
        for elem in elements:
            x, y, width, height = elem['x'], elem['y'], elem['width'], elem['height']
            color = elem.get('color', 'blue')
            draw.rectangle([x, y, x + width, y + height], fill=color, outline=color, width=2)
    
    # Save for debugging
    img.save('debug_image.png')
    
    buffer = io.BytesIO()
    img.save(buffer, format='PNG')
    return buffer.getvalue()


async def debug_element_detection():
    """Debug element detection."""
    print("=== Debug Element Detection ===")
    
    # Create simple test case
    before_elements = [
        {'x': 50, 'y': 50, 'width': 100, 'height': 80, 'color': 'red'}
    ]
    after_elements = [
        {'x': 100, 'y': 50, 'width': 100, 'height': 80, 'color': 'red'}
    ]
    
    before_bytes = create_test_image_bytes(size=(200, 150), elements=before_elements)
    after_bytes = create_test_image_bytes(size=(200, 150), elements=after_elements)
    
    detector = LayoutShiftDetector()
    viewport_size = {"width": 200, "height": 150}
    
    print(f"Configuration thresholds:")
    print(f"  CLS threshold: {detector.config.cls_threshold}")
    print(f"  Impact threshold: {detector.config.impact_threshold}")
    print(f"  Distance threshold: {detector.config.shift_distance_threshold}")
    print(f"  Min element size: {detector.config.min_element_size}")
    print()
    
    # Test element detection directly
    before_img = detector._bytes_to_array(before_bytes)
    after_img = detector._bytes_to_array(after_bytes)
    
    print(f"Image shapes: before={before_img.shape}, after={after_img.shape}")
    
    before_elements_found = detector._find_visual_elements(before_img)
    after_elements_found = detector._find_visual_elements(after_img)
    
    print(f"Elements found: before={len(before_elements_found)}, after={len(after_elements_found)}")
    
    for i, elem in enumerate(before_elements_found):
        print(f"Before element {i}: {elem['bbox']}, area={elem['area']}, centroid={elem['centroid']}")
        
    for i, elem in enumerate(after_elements_found):
        print(f"After element {i}: {elem['bbox']}, area={elem['area']}, centroid={elem['centroid']}")
    
    # Test element matching
    if before_elements_found and after_elements_found:
        similarity = detector._calculate_element_similarity(before_elements_found[0], after_elements_found[0])
        print(f"Element similarity: {similarity}")
        
        matches = detector._match_elements(before_elements_found, after_elements_found)
        print(f"Matches found: {len(matches)}")
        for i, (before, after) in enumerate(matches):
            if before and after:
                print(f"Match {i}: before={before['bbox']}, after={after['bbox']}")
                # Test shift calculation
                shift_elem = detector._calculate_element_shift(
                    before, after, viewport_size, f"test_element_{i}"
                )
                if shift_elem:
                    print(f"  Shift: dx={shift_elem.displacement['dx']}, dy={shift_elem.displacement['dy']}, distance={shift_elem.displacement['distance']}")
                    print(f"  Impact: {shift_elem.impact_fraction}, Score: {shift_elem.shift_score}")
                    print(f"  Passes distance threshold ({shift_elem.displacement['distance']} >= {detector.config.shift_distance_threshold}): {shift_elem.displacement['distance'] >= detector.config.shift_distance_threshold}")
                    print(f"  Passes impact threshold ({shift_elem.shift_score} >= {detector.config.impact_threshold}): {shift_elem.shift_score >= detector.config.impact_threshold}")
                else:
                    print(f"  No shift calculated")
            else:
                print(f"Match {i}: before={before is not None}, after={after is not None}")
    
    # Run full detection
    result = await detector.detect_layout_shifts(
        before_bytes, after_bytes, viewport_size
    )
    
    print(f"\nFull detection result:")
    print(f"CLS Score: {result.cls_score}")
    print(f"Total elements: {result.total_shift_elements}")
    print(f"Significant shifts: {len(result.significant_shifts)}")


if __name__ == "__main__":
    asyncio.run(debug_element_detection())