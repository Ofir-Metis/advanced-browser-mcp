"""Visual Intelligence module for Advanced Browser MCP.

This module provides AI-powered visual testing capabilities including:
- Smart visual regression testing
- Computer vision element recognition  
- Layout shift detection
- Self-healing baseline management
"""

from .comparator import ScreenshotComparator, ComparisonConfig, ComparisonResult
from .layout_shift import LayoutShiftDetector, LayoutShiftConfig, LayoutShiftResult, LayoutShiftElement
from .element_recognition import ElementRecognizer, RecognitionConfig, RecognitionResult, RecognizedElement

__all__ = [
    "ScreenshotComparator", 
    "ComparisonConfig",
    "ComparisonResult",
    "LayoutShiftDetector",
    "LayoutShiftConfig", 
    "LayoutShiftResult",
    "LayoutShiftElement",
    "ElementRecognizer",
    "RecognitionConfig",
    "RecognitionResult", 
    "RecognizedElement"
]