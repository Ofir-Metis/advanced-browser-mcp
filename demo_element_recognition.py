#!/usr/bin/env python3
"""Demo of the Advanced Browser MCP element recognition capabilities."""

import asyncio
import logging
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
import io

from src.visual.element_recognition import ElementRecognizer, RecognitionConfig

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def create_complex_ui_mockup(size=(800, 600)):
    """Create a complex UI mockup with various element types."""
    img = Image.new('RGB', size, '#f8f9fa')  # Light gray background
    draw = ImageDraw.Draw(img)
    
    # Header bar
    draw.rectangle([0, 0, size[0], 60], fill='#343a40', outline='#343a40')
    draw.text((20, 20), "MyApp Dashboard", fill='white')
    
    # Navigation menu
    draw.rectangle([20, 80, 200, 550], fill='#e9ecef', outline='#dee2e6', width=1)
    draw.text((30, 100), "Navigation", fill='#495057')
    
    # Navigation buttons
    nav_items = ["Dashboard", "Users", "Settings", "Reports"]
    for i, item in enumerate(nav_items):
        y_pos = 130 + i * 40
        draw.rectangle([30, y_pos, 190, y_pos + 30], 
                      fill='#6c757d', outline='#5a6268', width=1)
        draw.text((40, y_pos + 8), item, fill='white')
    
    # Main content area
    draw.rectangle([220, 80, 780, 550], fill='white', outline='#dee2e6', width=1)
    
    # Title
    draw.text((240, 100), "User Management", fill='#212529')
    
    # Search input
    draw.rectangle([240, 140, 500, 170], fill='white', outline='#ced4da', width=2)
    draw.text((250, 150), "Search users...", fill='#6c757d')
    
    # Search button
    draw.rectangle([520, 140, 600, 170], fill='#007bff', outline='#0056b3', width=1)
    draw.text((545, 150), "Search", fill='white')
    
    # Add User button
    draw.rectangle([640, 140, 740, 170], fill='#28a745', outline='#1e7e34', width=1)
    draw.text((655, 150), "Add User", fill='white')
    
    # Table headers
    headers = ["Name", "Email", "Role", "Actions"]
    header_positions = [250, 400, 550, 650]
    for i, (header, x_pos) in enumerate(zip(headers, header_positions)):
        draw.text((x_pos, 200), header, fill='#495057')
    
    # Table rows with data
    users = [
        ("John Doe", "john@example.com", "Admin"),
        ("Jane Smith", "jane@example.com", "User"), 
        ("Bob Wilson", "bob@example.com", "Moderator")
    ]
    
    for i, (name, email, role) in enumerate(users):
        y_pos = 230 + i * 40
        # Row background
        bg_color = '#f8f9fa' if i % 2 == 0 else 'white'
        draw.rectangle([240, y_pos, 760, y_pos + 35], fill=bg_color)
        
        # User data
        draw.text((250, y_pos + 10), name, fill='#212529')
        draw.text((400, y_pos + 10), email, fill='#6c757d')
        draw.text((550, y_pos + 10), role, fill='#495057')
        
        # Action buttons
        draw.rectangle([650, y_pos + 5, 700, y_pos + 25], 
                      fill='#ffc107', outline='#e0a800', width=1)
        draw.text((665, y_pos + 10), "Edit", fill='#212529')
        
        draw.rectangle([710, y_pos + 5, 760, y_pos + 25], 
                      fill='#dc3545', outline='#c82333', width=1)
        draw.text((720, y_pos + 10), "Delete", fill='white')
    
    # Image placeholder
    draw.rectangle([240, 400, 360, 520], fill='#e9ecef', outline='#ced4da', width=1)
    draw.text((275, 450), "User Avatar", fill='#6c757d')
    draw.text((285, 470), "Preview", fill='#6c757d')
    
    # Text content area
    draw.rectangle([380, 400, 760, 520], fill='white', outline='#dee2e6', width=1)
    draw.text((390, 420), "User Details:", fill='#495057')
    draw.text((390, 450), "Lorem ipsum dolor sit amet, consectetur", fill='#6c757d')
    draw.text((390, 470), "adipiscing elit. Sed do eiusmod tempor", fill='#6c757d')
    draw.text((390, 490), "incididunt ut labore et dolore magna", fill='#6c757d')
    
    return img


def create_form_ui_mockup(size=(600, 500)):
    """Create a form UI mockup."""
    img = Image.new('RGB', size, 'white')
    draw = ImageDraw.Draw(img)
    
    # Form container
    draw.rectangle([50, 50, 550, 450], fill='#f8f9fa', outline='#dee2e6', width=2)
    
    # Form title
    draw.text((70, 70), "Contact Form", fill='#212529')
    
    # Input fields with labels
    fields = [
        ("Name:", 100),
        ("Email:", 160), 
        ("Subject:", 220),
        ("Message:", 280)
    ]
    
    for label, y_pos in fields:
        # Label
        draw.text((70, y_pos), label, fill='#495057')
        
        # Input field
        field_height = 60 if label == "Message:" else 30
        draw.rectangle([70, y_pos + 20, 480, y_pos + 20 + field_height], 
                      fill='white', outline='#ced4da', width=2)
        
        if label != "Message:":
            draw.text((80, y_pos + 28), f"Enter your {label.lower()[:-1]}...", 
                     fill='#6c757d')
    
    # Checkbox
    draw.rectangle([70, 370, 85, 385], fill='white', outline='#6c757d', width=1)
    draw.text((95, 375), "I agree to the terms and conditions", fill='#495057')
    
    # Submit button
    draw.rectangle([70, 400, 180, 430], fill='#007bff', outline='#0056b3', width=1)
    draw.text((105, 408), "Submit Form", fill='white')
    
    # Cancel link
    draw.text((200, 408), "Cancel", fill='#007bff')
    
    return img


def image_to_bytes(img):
    """Convert PIL Image to bytes."""
    buffer = io.BytesIO()
    img.save(buffer, format='PNG')
    return buffer.getvalue()


async def demo_complex_ui_recognition():
    """Demo recognition on complex UI layout."""
    logger.info("=== Demo: Complex UI Recognition ===")
    
    # Create complex UI mockup
    ui_img = create_complex_ui_mockup()
    ui_bytes = image_to_bytes(ui_img)
    
    # Save for reference
    ui_img.save('demo_complex_ui.png')
    
    # Recognize elements
    recognizer = ElementRecognizer()
    result = await recognizer.recognize_elements(ui_bytes)
    
    logger.info(f"Analysis completed in {result.analysis_time_ms:.1f}ms")
    logger.info(f"Image dimensions: {result.image_dimensions}")
    logger.info(f"Total elements found: {result.total_elements_found}")
    logger.info(f"Elements classified: {len(result.elements)}")
    logger.info(f"Average confidence: {result.classification_confidence:.2f}")
    
    # Show top elements
    sorted_elements = sorted(result.elements, 
                           key=lambda x: x.classification.confidence, 
                           reverse=True)
    
    logger.info("\nTop 5 recognized elements:")
    for i, elem in enumerate(sorted_elements[:5]):
        logger.info(
            f"  {i+1}. {elem.classification.element_type.upper()} "
            f"({elem.classification.confidence:.2f}) "
            f"at ({elem.bbox['x']:.0f}, {elem.bbox['y']:.0f}) "
            f"size {elem.bbox['width']:.0f}x{elem.bbox['height']:.0f}"
        )
        logger.info(f"     Selector: {elem.suggested_selector}")
        logger.info(f"     Stability: {elem.stability_score:.2f}")
        
    return result


async def demo_form_recognition():
    """Demo recognition on form layout."""
    logger.info("=== Demo: Form Element Recognition ===")
    
    # Create form UI mockup
    form_img = create_form_ui_mockup()
    form_bytes = image_to_bytes(form_img)
    
    # Save for reference
    form_img.save('demo_form_ui.png')
    
    # Recognize elements with context
    recognizer = ElementRecognizer()
    context = {"page_type": "form", "viewport": {"width": 600, "height": 500}}
    result = await recognizer.recognize_elements(form_bytes, context)
    
    logger.info(f"Analysis completed in {result.analysis_time_ms:.1f}ms")
    logger.info(f"Elements classified: {len(result.elements)}")
    logger.info(f"Average confidence: {result.classification_confidence:.2f}")
    
    # Group by element type
    by_type = {}
    for elem in result.elements:
        elem_type = elem.classification.element_type
        if elem_type not in by_type:
            by_type[elem_type] = []
        by_type[elem_type].append(elem)
    
    logger.info("\nElements by type:")
    for elem_type, elements in by_type.items():
        logger.info(f"  {elem_type.upper()}: {len(elements)} found")
        for elem in elements[:2]:  # Show first 2 of each type
            logger.info(
                f"    - Confidence: {elem.classification.confidence:.2f}, "
                f"Size: {elem.bbox['width']:.0f}x{elem.bbox['height']:.0f}, "
                f"Selector: {elem.suggested_selector}"
            )
    
    return result


async def demo_custom_configuration():
    """Demo with custom recognition configuration."""
    logger.info("=== Demo: Custom Configuration ===")
    
    # Create strict configuration
    config = RecognitionConfig(
        min_element_size=20,
        confidence_threshold=0.8,  # Higher confidence threshold
        max_elements=20,  # Limit to top elements
        enable_text_detection=True,
        enable_shape_analysis=True,
        enable_color_analysis=True
    )
    
    strict_recognizer = ElementRecognizer(config)
    
    # Create UI
    ui_img = create_complex_ui_mockup()
    ui_bytes = image_to_bytes(ui_img)
    
    # Compare default vs strict
    default_recognizer = ElementRecognizer()
    
    default_result = await default_recognizer.recognize_elements(ui_bytes)
    strict_result = await strict_recognizer.recognize_elements(ui_bytes)
    
    logger.info("Default Configuration:")
    logger.info(f"  Elements found: {len(default_result.elements)}")
    logger.info(f"  Avg confidence: {default_result.classification_confidence:.2f}")
    logger.info(f"  Analysis time: {default_result.analysis_time_ms:.1f}ms")
    
    logger.info("Strict Configuration:")
    logger.info(f"  Elements found: {len(strict_result.elements)}")
    logger.info(f"  Avg confidence: {strict_result.classification_confidence:.2f}")
    logger.info(f"  Analysis time: {strict_result.analysis_time_ms:.1f}ms")
    
    # Show quality difference
    if strict_result.elements:
        logger.info("\nHigh-confidence elements (strict config):")
        for elem in strict_result.elements[:3]:
            logger.info(
                f"  {elem.classification.element_type} "
                f"({elem.classification.confidence:.2f}) - "
                f"{elem.suggested_selector}"
            )
    
    return default_result, strict_result


async def demo_selector_generation():
    """Demo CSS selector generation capabilities."""
    logger.info("=== Demo: Selector Generation ===")
    
    form_img = create_form_ui_mockup()
    form_bytes = image_to_bytes(form_img)
    
    recognizer = ElementRecognizer()
    result = await recognizer.recognize_elements(form_bytes)
    
    logger.info("Generated selectors for detected elements:")
    
    for elem in result.elements[:8]:  # Show first 8
        logger.info(f"\n{elem.classification.element_type.upper()} Element:")
        logger.info(f"  Position: ({elem.bbox['x']:.0f}, {elem.bbox['y']:.0f})")
        logger.info(f"  Size: {elem.bbox['width']:.0f}x{elem.bbox['height']:.0f}")
        logger.info(f"  Primary selector: {elem.suggested_selector}")
        logger.info(f"  Fallback selectors:")
        for i, fallback in enumerate(elem.fallback_selectors[:3]):
            logger.info(f"    {i+1}. {fallback}")
        logger.info(f"  Stability score: {elem.stability_score:.2f}")
    
    return result


async def demo_performance_analysis():
    """Demo performance analysis with different image sizes."""
    logger.info("=== Demo: Performance Analysis ===")
    
    sizes = [(400, 300), (800, 600), (1200, 800)]
    recognizer = ElementRecognizer()
    
    for width, height in sizes:
        logger.info(f"\nTesting {width}x{height} image:")
        
        # Create appropriately sized UI
        if width <= 400:
            ui_img = create_form_ui_mockup(size=(width, height))
        else:
            ui_img = create_complex_ui_mockup(size=(width, height))
        
        ui_bytes = image_to_bytes(ui_img)
        
        result = await recognizer.recognize_elements(ui_bytes)
        
        logger.info(f"  Analysis time: {result.analysis_time_ms:.1f}ms")
        logger.info(f"  Elements found: {len(result.elements)}")
        logger.info(f"  Avg confidence: {result.classification_confidence:.2f}")
        logger.info(f"  Time per element: {result.analysis_time_ms/max(1, len(result.elements)):.1f}ms")


async def main():
    """Run all element recognition demos."""
    logger.info("🚀 Advanced Browser MCP - Element Recognition Demo")
    logger.info("=" * 70)
    
    try:
        # Demo 1: Complex UI recognition
        await demo_complex_ui_recognition()
        print()
        
        # Demo 2: Form element recognition
        await demo_form_recognition()
        print()
        
        # Demo 3: Custom configuration
        await demo_custom_configuration()
        print()
        
        # Demo 4: Selector generation
        await demo_selector_generation()
        print()
        
        # Demo 5: Performance analysis
        await demo_performance_analysis()
        print()
        
        logger.info("✅ All element recognition demos completed successfully!")
        logger.info("📁 Check demo_complex_ui.png and demo_form_ui.png for generated UI mockups")
        
    except Exception as e:
        logger.error(f"❌ Demo failed: {e}")
        raise


if __name__ == "__main__":
    asyncio.run(main())