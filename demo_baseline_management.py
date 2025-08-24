#!/usr/bin/env python3
"""Demonstration of Baseline Management Features.

This script demonstrates the advanced baseline management system with:
- Self-healing baseline storage and retrieval
- Drift detection and adaptation
- Performance tracking and health metrics
- AI-powered visual comparison
"""

import asyncio
import tempfile
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
import io

from src.visual.baseline_management import BaselineManager, BaselineConfig
from src.visual.comparator import ScreenshotComparator
from src.visual.layout_shift import LayoutShiftDetector
from src.visual.element_recognition import ElementRecognizer


def create_demo_screenshot(
    text: str = "Homepage", 
    color: str = "white", 
    elements: list = None,
    size: tuple = (800, 600)
) -> bytes:
    """Create a demo screenshot for testing."""
    img = Image.new('RGB', size, color)
    draw = ImageDraw.Draw(img)
    
    try:
        # Try to use a font
        font = ImageFont.truetype("arial.ttf", 24)
    except:
        # Fallback to default font
        font = ImageFont.load_default()
    
    # Draw title
    draw.text((50, 50), text, fill="black", font=font)
    
    # Draw demo elements
    if elements:
        for elem in elements:
            x, y = elem['x'], elem['y']
            width, height = elem['width'], elem['height']
            elem_color = elem.get('color', 'blue')
            draw.rectangle([x, y, x + width, y + height], fill=elem_color)
            
            # Add element label if provided
            if 'label' in elem:
                draw.text((x + 5, y + 5), elem['label'], fill="white", font=font)
    
    # Convert to bytes
    buffer = io.BytesIO()
    img.save(buffer, format='PNG')
    return buffer.getvalue()


async def demo_basic_operations():
    """Demonstrate basic baseline operations."""
    print("\n🔧 === BASIC BASELINE OPERATIONS ===")
    
    with tempfile.TemporaryDirectory() as temp_dir:
        # Configure baseline manager
        config = BaselineConfig(
            storage_path=str(Path(temp_dir) / "baselines"),
            database_path=str(Path(temp_dir) / "baselines.db"),
            auto_update_enabled=True,
            learning_enabled=True
        )
        
        manager = BaselineManager(config)
        await manager.initialize()
        print("✅ Baseline manager initialized")
        
        # Create demo screenshots
        homepage_v1 = create_demo_screenshot(
            "Homepage v1.0",
            elements=[
                {'x': 100, 'y': 150, 'width': 200, 'height': 50, 'color': '#0066cc', 'label': 'Header'},
                {'x': 100, 'y': 250, 'width': 150, 'height': 40, 'color': '#28a745', 'label': 'Button'},
                {'x': 300, 'y': 250, 'width': 200, 'height': 40, 'color': '#ffc107', 'label': 'Input'},
            ]
        )
        
        # Store baseline
        baseline_id = await manager.store_baseline(
            name="homepage",
            screenshot_bytes=homepage_v1,
            metadata={
                'environment': 'demo',
                'viewport_size': {'width': 800, 'height': 600},
                'device_info': {'browser': 'chrome', 'version': '120.0'}
            }
        )
        print(f"✅ Stored baseline: {baseline_id}")
        
        # Create slightly modified version
        homepage_v1_1 = create_demo_screenshot(
            "Homepage v1.1",
            elements=[
                {'x': 100, 'y': 150, 'width': 200, 'height': 50, 'color': '#0066cc', 'label': 'Header'},
                {'x': 100, 'y': 250, 'width': 150, 'height': 40, 'color': '#28a745', 'label': 'Button'},
                {'x': 305, 'y': 255, 'width': 200, 'height': 40, 'color': '#ffc107', 'label': 'Input'},  # Slight move
            ]
        )
        
        # Compare with baseline
        comparison_result, drift_info = await manager.compare_with_baseline(
            "homepage", homepage_v1_1
        )
        
        print(f"📊 Comparison similarity: {comparison_result.similarity_score:.3f}")
        if drift_info:
            print(f"⚠️  Drift detected: {drift_info.drift_type} (score: {drift_info.drift_score:.3f})")
            print(f"   Recommended action: {drift_info.recommended_action}")
        else:
            print("✅ No significant drift detected")
        
        return manager


async def demo_drift_detection_and_adaptation():
    """Demonstrate drift detection and adaptive baseline management."""
    print("\n🎯 === DRIFT DETECTION & ADAPTATION ===")
    
    with tempfile.TemporaryDirectory() as temp_dir:
        config = BaselineConfig(
            storage_path=str(Path(temp_dir) / "baselines"),
            database_path=str(Path(temp_dir) / "baselines.db"),
            drift_threshold=0.1,  # Lower threshold for demo
            adaptation_threshold=0.7,
            auto_update_enabled=True
        )
        
        manager = BaselineManager(config)
        await manager.initialize()
        
        # Store initial baseline
        original = create_demo_screenshot(
            "Original Layout",
            elements=[
                {'x': 50, 'y': 100, 'width': 300, 'height': 60, 'color': '#007bff', 'label': 'Navigation'},
                {'x': 50, 'y': 200, 'width': 200, 'height': 100, 'color': '#28a745', 'label': 'Content'},
                {'x': 300, 'y': 200, 'width': 150, 'height': 100, 'color': '#ffc107', 'label': 'Sidebar'},
            ]
        )
        
        await manager.store_baseline("layout_test", original)
        print("✅ Stored original layout baseline")
        
        # Simulate significant changes over time
        changes = [
            {
                "name": "Minor color change",
                "elements": [
                    {'x': 50, 'y': 100, 'width': 300, 'height': 60, 'color': '#0056b3', 'label': 'Navigation'},  # Darker blue
                    {'x': 50, 'y': 200, 'width': 200, 'height': 100, 'color': '#28a745', 'label': 'Content'},
                    {'x': 300, 'y': 200, 'width': 150, 'height': 100, 'color': '#ffc107', 'label': 'Sidebar'},
                ]
            },
            {
                "name": "Layout shift",
                "elements": [
                    {'x': 50, 'y': 100, 'width': 300, 'height': 60, 'color': '#0056b3', 'label': 'Navigation'},
                    {'x': 70, 'y': 220, 'width': 200, 'height': 100, 'color': '#28a745', 'label': 'Content'},  # Moved
                    {'x': 320, 'y': 180, 'width': 150, 'height': 100, 'color': '#ffc107', 'label': 'Sidebar'},  # Moved
                ]
            },
            {
                "name": "Major redesign",
                "elements": [
                    {'x': 0, 'y': 0, 'width': 800, 'height': 80, 'color': '#343a40', 'label': 'New Header'},
                    {'x': 50, 'y': 120, 'width': 700, 'height': 300, 'color': '#f8f9fa', 'label': 'Main Area'},
                    {'x': 50, 'y': 450, 'width': 700, 'height': 100, 'color': '#6c757d', 'label': 'Footer'},
                ]
            }
        ]
        
        for i, change in enumerate(changes):
            print(f"\n📸 Testing change {i+1}: {change['name']}")
            
            modified_screenshot = create_demo_screenshot(
                f"Modified Layout {i+1}",
                elements=change['elements']
            )
            
            result, drift = await manager.compare_with_baseline(
                "layout_test", modified_screenshot
            )
            
            print(f"   Similarity: {result.similarity_score:.3f}")
            if drift:
                print(f"   Drift: {drift.drift_type} (score: {drift.drift_score:.3f})")
                print(f"   Action: {drift.recommended_action}")
            
            # Show adaptation decision for significant changes
            if drift and drift.drift_score > 0.15:
                decision = await manager._evaluate_adaptation(
                    "test_baseline", modified_screenshot, drift, {}
                )
                print(f"   🤖 AI Decision: {decision.action} (confidence: {decision.confidence:.2f})")
                print(f"   Reasoning: {decision.reasoning}")


async def demo_baseline_health_monitoring():
    """Demonstrate baseline health monitoring and metrics."""
    print("\n💊 === BASELINE HEALTH MONITORING ===")
    
    with tempfile.TemporaryDirectory() as temp_dir:
        config = BaselineConfig(
            storage_path=str(Path(temp_dir) / "baselines"),
            database_path=str(Path(temp_dir) / "baselines.db")
        )
        
        manager = BaselineManager(config)
        await manager.initialize()
        
        # Create and store baseline
        screenshot = create_demo_screenshot(
            "Health Demo",
            elements=[
                {'x': 100, 'y': 100, 'width': 200, 'height': 50, 'color': '#28a745', 'label': 'Healthy App'},
            ]
        )
        
        baseline_id = await manager.store_baseline("health_demo", screenshot)
        print("✅ Created baseline for health monitoring")
        
        # Simulate performance history
        performance_data = [0.95, 0.92, 0.88, 0.85, 0.82, 0.78, 0.75]  # Declining performance
        manager._performance_metrics[baseline_id] = performance_data
        
        # Get health report
        health_report = await manager.get_baseline_health(baseline_id)
        
        print(f"\n📊 Baseline Health Report:")
        print(f"   Overall Health Score: {health_report['health_score']:.2f}")
        print(f"   Success Rate: {health_report['factors']['success_rate']:.2f}")
        print(f"   Performance Trend: {health_report['factors']['performance_trend']:.2f}")
        print(f"   Confidence: {health_report['factors']['confidence']:.2f}")
        print(f"   Freshness: {health_report['factors']['freshness']:.2f}")
        
        print(f"\n💡 Recommendations:")
        for rec in health_report['recommendations']:
            print(f"   • {rec}")


async def demo_visual_intelligence():
    """Demonstrate AI-powered visual intelligence features."""
    print("\n🧠 === VISUAL INTELLIGENCE FEATURES ===")
    
    # Create screenshots with different visual characteristics
    screenshots = {
        "clean": create_demo_screenshot(
            "Clean Design",
            color="#f8f9fa",
            elements=[
                {'x': 200, 'y': 150, 'width': 400, 'height': 60, 'color': '#007bff', 'label': 'Clean Header'},
                {'x': 200, 'y': 250, 'width': 120, 'height': 40, 'color': '#28a745', 'label': 'Button'},
            ]
        ),
        "busy": create_demo_screenshot(
            "Busy Design",
            color="#ffffff",
            elements=[
                {'x': 50, 'y': 50, 'width': 100, 'height': 30, 'color': '#dc3545', 'label': 'Alert'},
                {'x': 200, 'y': 50, 'width': 100, 'height': 30, 'color': '#ffc107', 'label': 'Warning'},
                {'x': 350, 'y': 50, 'width': 100, 'height': 30, 'color': '#17a2b8', 'label': 'Info'},
                {'x': 50, 'y': 120, 'width': 700, 'height': 200, 'color': '#e9ecef', 'label': 'Content Area'},
                {'x': 50, 'y': 350, 'width': 150, 'height': 100, 'color': '#6f42c1', 'label': 'Panel 1'},
                {'x': 250, 'y': 350, 'width': 150, 'height': 100, 'color': '#fd7e14', 'label': 'Panel 2'},
                {'x': 450, 'y': 350, 'width': 150, 'height': 100, 'color': '#20c997', 'label': 'Panel 3'},
            ]
        )
    }
    
    # Test visual comparison
    comparator = ScreenshotComparator()
    
    print("🔍 Visual Comparison Analysis:")
    result = await comparator.compare_screenshots(
        screenshots["clean"], screenshots["busy"]
    )
    
    print(f"   Similarity Score: {result.similarity_score:.3f}")
    print(f"   SSIM Score: {result.ssim_score:.3f}")
    print(f"   MSE Score: {result.mse_score:.1f}")
    print(f"   Change Regions: {len(result.change_regions)}")
    print(f"   Significant Changes: {result.has_significant_changes}")
    print(f"   Analysis Time: {result.analysis_time_ms:.1f}ms")
    
    # Test layout shift detection
    shift_detector = LayoutShiftDetector()
    
    print(f"\n🔄 Layout Shift Analysis:")
    shift_result = await shift_detector.detect_layout_shifts(
        screenshots["clean"], screenshots["busy"],
        viewport_size={'width': 800, 'height': 600}
    )
    
    print(f"   CLS Score: {shift_result.cls_score:.3f}")
    print(f"   Total Shifted Elements: {shift_result.total_shift_elements}")
    print(f"   Significant Shifts: {len(shift_result.significant_shifts)}")
    print(f"   Shift Severity: {shift_result.shift_severity}")
    print(f"   Dominant Direction: {shift_result.dominant_shift_direction}")
    
    # Test element recognition
    recognizer = ElementRecognizer()
    
    print(f"\n👁️  Element Recognition:")
    recognition_result = await recognizer.recognize_elements(screenshots["busy"])
    
    print(f"   Elements Found: {recognition_result.total_elements_found}")
    print(f"   Classified Elements: {len(recognition_result.elements)}")
    print(f"   Average Confidence: {recognition_result.classification_confidence:.2f}")
    print(f"   Analysis Time: {recognition_result.analysis_time_ms:.1f}ms")
    
    if recognition_result.elements:
        print("   Detected Element Types:")
        element_types = {}
        for elem in recognition_result.elements:
            elem_type = elem.classification.element_type
            element_types[elem_type] = element_types.get(elem_type, 0) + 1
        
        for elem_type, count in element_types.items():
            print(f"     • {elem_type}: {count}")


async def demo_integration_workflow():
    """Demonstrate complete integration workflow."""
    print("\n🚀 === COMPLETE INTEGRATION WORKFLOW ===")
    
    with tempfile.TemporaryDirectory() as temp_dir:
        # Setup
        config = BaselineConfig(
            storage_path=str(Path(temp_dir) / "baselines"),
            database_path=str(Path(temp_dir) / "baselines.db"),
            auto_update_enabled=True,
            learning_enabled=True,
            drift_threshold=0.12,
            adaptation_threshold=0.75
        )
        
        manager = BaselineManager(config)
        await manager.initialize()
        
        print("🎬 Simulating web application development lifecycle...")
        
        # Phase 1: Initial development
        print("\n📦 Phase 1: Initial Release (v1.0)")
        initial_release = create_demo_screenshot(
            "MyApp v1.0",
            elements=[
                {'x': 0, 'y': 0, 'width': 800, 'height': 60, 'color': '#2c3e50', 'label': 'Header'},
                {'x': 50, 'y': 100, 'width': 700, 'height': 400, 'color': '#ecf0f1', 'label': 'Main Content'},
                {'x': 50, 'y': 520, 'width': 700, 'height': 60, 'color': '#34495e', 'label': 'Footer'},
            ]
        )
        
        baseline_id = await manager.store_baseline("myapp", initial_release)
        print(f"✅ Baseline stored: {baseline_id}")
        
        # Phase 2: Minor updates
        print("\n🔧 Phase 2: Minor Updates (v1.1-1.3)")
        updates = [
            {
                "version": "v1.1",
                "changes": "Button color update",
                "elements": [
                    {'x': 0, 'y': 0, 'width': 800, 'height': 60, 'color': '#34495e', 'label': 'Header'},  # Slightly darker
                    {'x': 50, 'y': 100, 'width': 700, 'height': 400, 'color': '#ecf0f1', 'label': 'Main Content'},
                    {'x': 50, 'y': 520, 'width': 700, 'height': 60, 'color': '#34495e', 'label': 'Footer'},
                ]
            },
            {
                "version": "v1.2", 
                "changes": "Content padding adjustment",
                "elements": [
                    {'x': 0, 'y': 0, 'width': 800, 'height': 60, 'color': '#34495e', 'label': 'Header'},
                    {'x': 60, 'y': 110, 'width': 680, 'height': 380, 'color': '#ecf0f1', 'label': 'Main Content'},  # More padding
                    {'x': 50, 'y': 520, 'width': 700, 'height': 60, 'color': '#34495e', 'label': 'Footer'},
                ]
            },
            {
                "version": "v1.3",
                "changes": "Footer enhancement", 
                "elements": [
                    {'x': 0, 'y': 0, 'width': 800, 'height': 60, 'color': '#34495e', 'label': 'Header'},
                    {'x': 60, 'y': 110, 'width': 680, 'height': 370, 'color': '#ecf0f1', 'label': 'Main Content'},
                    {'x': 50, 'y': 510, 'width': 700, 'height': 70, 'color': '#2c3e50', 'label': 'Enhanced Footer'},  # Bigger footer
                ]
            }
        ]
        
        for update in updates:
            screenshot = create_demo_screenshot(f"MyApp {update['version']}", elements=update['elements'])
            result, drift = await manager.compare_with_baseline("myapp", screenshot)
            
            print(f"   {update['version']}: {update['changes']}")
            print(f"     Similarity: {result.similarity_score:.3f}")
            
            if drift:
                print(f"     Drift: {drift.drift_score:.3f} ({drift.recommended_action})")
            else:
                print("     ✅ No significant drift")
        
        # Phase 3: Major redesign
        print("\n🎨 Phase 3: Major Redesign (v2.0)")
        redesign = create_demo_screenshot(
            "MyApp v2.0 - Redesigned",
            color="#ffffff",
            elements=[
                {'x': 0, 'y': 0, 'width': 800, 'height': 80, 'color': '#3498db', 'label': 'Modern Header'},
                {'x': 0, 'y': 80, 'width': 200, 'height': 520, 'color': '#2c3e50', 'label': 'Sidebar'},
                {'x': 200, 'y': 80, 'width': 600, 'height': 520, 'color': '#ffffff', 'label': 'Content Area'},
            ]
        )
        
        result, drift = await manager.compare_with_baseline("myapp", redesign)
        print(f"   Major redesign similarity: {result.similarity_score:.3f}")
        
        if drift:
            print(f"   🚨 Significant drift detected: {drift.drift_score:.3f}")
            decision = await manager._evaluate_adaptation(baseline_id, redesign, drift, {})
            print(f"   🤖 AI Recommendation: {decision.action}")
            print(f"   Reasoning: {decision.reasoning}")
            print(f"   Confidence: {decision.confidence:.2f}")
        
        # Phase 4: Health assessment
        print("\n💊 Phase 4: Health Assessment")
        health = await manager.get_baseline_health(baseline_id)
        print(f"   Overall Health: {health['health_score']:.2f}")
        print(f"   Top Recommendation: {health['recommendations'][0]}")
        
        print("\n🎉 Integration workflow complete!")


async def main():
    """Run all baseline management demos."""
    print("🎯 Advanced Browser MCP - Baseline Management Demo")
    print("=" * 60)
    
    try:
        await demo_basic_operations()
        await demo_drift_detection_and_adaptation()
        await demo_baseline_health_monitoring()
        await demo_visual_intelligence()
        await demo_integration_workflow()
        
        print("\n" + "=" * 60)
        print("🎉 All demos completed successfully!")
        print("\n💡 Key Features Demonstrated:")
        print("   ✅ Self-healing baseline storage")
        print("   ✅ AI-powered drift detection")
        print("   ✅ Adaptive baseline management")
        print("   ✅ Health monitoring & metrics")
        print("   ✅ Visual intelligence integration")
        print("   ✅ Complete workflow automation")
        
    except Exception as e:
        print(f"\n❌ Demo failed with error: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    asyncio.run(main())