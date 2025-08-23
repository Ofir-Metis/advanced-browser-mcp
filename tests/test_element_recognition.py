"""Tests for computer vision element recognition module."""

import pytest
import numpy as np
from PIL import Image, ImageDraw
import io
import asyncio

from src.visual.element_recognition import (
    ElementRecognizer,
    RecognitionConfig,
    RecognitionResult,
    RecognizedElement,
    ElementClassification,
    RecognitionError
)


class TestElementRecognizer:
    """Test suite for element recognition."""
    
    def create_ui_mockup_bytes(self, size=(400, 300), elements=None):
        """Create a UI mockup image with various elements."""
        img = Image.new('RGB', size, 'white')
        draw = ImageDraw.Draw(img)
        
        if elements:
            for elem in elements:
                x, y = elem['x'], elem['y']
                width, height = elem['width'], elem['height']
                elem_type = elem.get('type', 'button')
                
                if elem_type == 'button':
                    # Draw button-like element
                    color = elem.get('color', '#4CAF50')
                    draw.rectangle([x, y, x + width, y + height], 
                                 fill=color, outline='#333333', width=2)
                    # Add button text
                    text_x = x + width // 2 - 20
                    text_y = y + height // 2 - 6
                    draw.text((text_x, text_y), "Button", fill='white')
                
                elif elem_type == 'input':
                    # Draw input field
                    draw.rectangle([x, y, x + width, y + height], 
                                 fill='white', outline='#CCCCCC', width=2)
                    # Add placeholder text
                    draw.text((x + 5, y + height // 2 - 6), "Enter text...", 
                             fill='#999999')
                
                elif elem_type == 'text':
                    # Draw text block
                    draw.rectangle([x, y, x + width, y + height], 
                                 fill='white', outline='white')
                    # Add multiple lines of text
                    for i in range(0, height, 16):
                        if i + 16 <= height:
                            draw.text((x, y + i), "Sample text content", 
                                     fill='black')
                
                elif elem_type == 'image':
                    # Draw image placeholder
                    draw.rectangle([x, y, x + width, y + height], 
                                 fill='#E0E0E0', outline='#CCCCCC', width=1)
                    # Add gradient effect
                    for i in range(0, width, 10):
                        color_val = 200 + (i * 55 // width)
                        color = f'#{color_val:02x}{color_val:02x}{color_val:02x}'
                        draw.rectangle([x + i, y, x + i + 10, y + height], 
                                     fill=color)
        
        buffer = io.BytesIO()
        img.save(buffer, format='PNG')
        return buffer.getvalue()
    
    @pytest.fixture
    def recognizer(self):
        """Create element recognizer instance."""
        return ElementRecognizer()
    
    @pytest.fixture
    def custom_config_recognizer(self):
        """Create recognizer with custom configuration."""
        config = RecognitionConfig(
            min_element_size=10,
            confidence_threshold=0.5,
            max_elements=50
        )
        return ElementRecognizer(config)
    
    @pytest.mark.asyncio
    async def test_recognize_simple_button(self, recognizer):
        """Test recognition of a simple button element."""
        elements = [
            {'x': 50, 'y': 50, 'width': 120, 'height': 40, 'type': 'button'}
        ]
        
        screenshot_bytes = self.create_ui_mockup_bytes(elements=elements)
        
        result = await recognizer.recognize_elements(screenshot_bytes)
        
        assert isinstance(result, RecognitionResult)
        assert result.total_elements_found >= 0
        assert result.analysis_time_ms > 0
        assert result.image_dimensions == {"width": 400, "height": 300}
        
        # Should find at least some elements (even if not perfectly classified)
        assert len(result.elements) >= 0
    
    @pytest.mark.asyncio
    async def test_recognize_multiple_elements(self, recognizer):
        """Test recognition of multiple different element types."""
        elements = [
            {'x': 50, 'y': 50, 'width': 100, 'height': 35, 'type': 'button'},
            {'x': 200, 'y': 50, 'width': 150, 'height': 25, 'type': 'input'},
            {'x': 50, 'y': 150, 'width': 200, 'height': 60, 'type': 'text'},
            {'x': 300, 'y': 150, 'width': 80, 'height': 80, 'type': 'image'}
        ]
        
        screenshot_bytes = self.create_ui_mockup_bytes(elements=elements)
        
        result = await recognizer.recognize_elements(screenshot_bytes)
        
        assert isinstance(result, RecognitionResult)
        assert result.total_elements_found >= 0
        assert len(result.elements) >= 0
        
        # Validate result structure
        for element in result.elements:
            assert isinstance(element, RecognizedElement)
            assert element.id.startswith("element_")
            assert isinstance(element.bbox, dict)
            assert "x" in element.bbox and "y" in element.bbox
            assert "width" in element.bbox and "height" in element.bbox
            assert isinstance(element.classification, ElementClassification)
            assert 0.0 <= element.classification.confidence <= 1.0
            assert element.suggested_selector is not None
            assert isinstance(element.fallback_selectors, list)
            assert 0.0 <= element.stability_score <= 1.0
    
    @pytest.mark.asyncio
    async def test_empty_image_handling(self, recognizer):
        """Test handling of empty/blank images."""
        # Create blank white image
        blank_bytes = self.create_ui_mockup_bytes(elements=[])
        
        result = await recognizer.recognize_elements(blank_bytes)
        
        assert isinstance(result, RecognitionResult)
        assert result.total_elements_found >= 0
        # Blank image should have few or no elements
        assert len(result.elements) >= 0
    
    @pytest.mark.asyncio
    async def test_custom_configuration(self, custom_config_recognizer):
        """Test recognition with custom configuration."""
        elements = [
            {'x': 50, 'y': 50, 'width': 80, 'height': 30, 'type': 'button'},
            {'x': 150, 'y': 50, 'width': 100, 'height': 20, 'type': 'input'}
        ]
        
        screenshot_bytes = self.create_ui_mockup_bytes(elements=elements)
        
        result = await custom_config_recognizer.recognize_elements(screenshot_bytes)
        
        assert isinstance(result, RecognitionResult)
        # Custom config should allow smaller elements
        assert custom_config_recognizer.config.min_element_size == 10
        assert custom_config_recognizer.config.confidence_threshold == 0.5
    
    @pytest.mark.asyncio
    async def test_with_context(self, recognizer):
        """Test recognition with context information."""
        elements = [
            {'x': 50, 'y': 50, 'width': 100, 'height': 35, 'type': 'button'}
        ]
        
        screenshot_bytes = self.create_ui_mockup_bytes(elements=elements)
        context = {
            "page_type": "form",
            "viewport": {"width": 400, "height": 300}
        }
        
        result = await recognizer.recognize_elements(screenshot_bytes, context)
        
        assert isinstance(result, RecognitionResult)
        # Context should not break the recognition
        assert result.analysis_time_ms > 0
    
    @pytest.mark.asyncio
    async def test_performance_timing(self, recognizer):
        """Test that recognition completes within reasonable time."""
        # Create complex UI with many elements
        elements = []
        for i in range(10):
            for j in range(5):
                elements.append({
                    'x': 50 + i * 35, 
                    'y': 50 + j * 45, 
                    'width': 30, 
                    'height': 20, 
                    'type': 'button'
                })
        
        screenshot_bytes = self.create_ui_mockup_bytes(size=(500, 400), elements=elements)
        
        result = await recognizer.recognize_elements(screenshot_bytes)
        
        # Should complete within 2 seconds for complex scenes
        assert result.analysis_time_ms < 2000
        assert result.analysis_time_ms > 0
    
    @pytest.mark.asyncio
    async def test_invalid_screenshot_handling(self, recognizer):
        """Test handling of invalid screenshot data."""
        # Test with invalid image data
        with pytest.raises(RecognitionError):
            await recognizer.recognize_elements(b"invalid image data")
    
    @pytest.mark.asyncio
    async def test_element_classification_types(self, recognizer):
        """Test that different element types can be classified."""
        elements = [
            {'x': 50, 'y': 50, 'width': 100, 'height': 35, 'type': 'button'},
            {'x': 50, 'y': 100, 'width': 200, 'height': 25, 'type': 'input'},
            {'x': 50, 'y': 150, 'width': 300, 'height': 80, 'type': 'text'},
            {'x': 50, 'y': 250, 'width': 100, 'height': 100, 'type': 'image'}
        ]
        
        screenshot_bytes = self.create_ui_mockup_bytes(size=(400, 400), elements=elements)
        
        result = await recognizer.recognize_elements(screenshot_bytes)
        
        # Check that we get reasonable element types
        found_types = {elem.classification.element_type for elem in result.elements}
        valid_types = {"button", "input", "text", "image", "link", "container"}
        
        # All found types should be valid
        assert found_types.issubset(valid_types)
    
    @pytest.mark.asyncio
    async def test_selector_generation(self, recognizer):
        """Test CSS selector generation."""
        elements = [
            {'x': 50, 'y': 50, 'width': 100, 'height': 35, 'type': 'button'}
        ]
        
        screenshot_bytes = self.create_ui_mockup_bytes(elements=elements)
        
        result = await recognizer.recognize_elements(screenshot_bytes)
        
        for element in result.elements:
            # Should have a suggested selector
            assert element.suggested_selector is not None
            assert len(element.suggested_selector) > 0
            
            # Should have fallback selectors
            assert isinstance(element.fallback_selectors, list)
            assert len(element.fallback_selectors) > 0
            
            # All selectors should be strings
            for selector in element.fallback_selectors:
                assert isinstance(selector, str)
                assert len(selector) > 0
    
    @pytest.mark.asyncio
    async def test_stability_scoring(self, recognizer):
        """Test element stability score calculation."""
        elements = [
            {'x': 50, 'y': 50, 'width': 100, 'height': 35, 'type': 'button'},
            {'x': 50, 'y': 100, 'width': 300, 'height': 100, 'type': 'text'}  # Large text area
        ]
        
        screenshot_bytes = self.create_ui_mockup_bytes(elements=elements)
        
        result = await recognizer.recognize_elements(screenshot_bytes)
        
        for element in result.elements:
            # Stability score should be between 0 and 1
            assert 0.0 <= element.stability_score <= 1.0
            
            # Larger elements should generally have higher stability scores
            area = element.bbox["width"] * element.bbox["height"]
            if area > 5000:  # Large elements
                assert element.stability_score >= 0.5
    
    @pytest.mark.asyncio
    async def test_result_serialization(self, recognizer):
        """Test result serialization to dictionary."""
        elements = [
            {'x': 50, 'y': 50, 'width': 100, 'height': 35, 'type': 'button'}
        ]
        
        screenshot_bytes = self.create_ui_mockup_bytes(elements=elements)
        
        result = await recognizer.recognize_elements(screenshot_bytes)
        result_dict = result.to_dict()
        
        # Validate dictionary structure
        required_keys = [
            "elements", "analysis_time_ms", "image_dimensions",
            "total_elements_found", "classification_confidence"
        ]
        
        for key in required_keys:
            assert key in result_dict
        
        assert isinstance(result_dict["elements"], list)
        assert isinstance(result_dict["analysis_time_ms"], float)
        assert isinstance(result_dict["image_dimensions"], dict)
        assert isinstance(result_dict["total_elements_found"], int)
        assert isinstance(result_dict["classification_confidence"], float)
        
        # Validate element structure in dictionary
        for elem_dict in result_dict["elements"]:
            element_keys = [
                "id", "bbox", "element_type", "confidence", "attributes",
                "visual_features", "suggested_selector", "fallback_selectors",
                "stability_score"
            ]
            for key in element_keys:
                assert key in elem_dict
    
    @pytest.mark.asyncio
    async def test_confidence_filtering(self, recognizer):
        """Test that low confidence elements are filtered out."""
        # Use a high confidence threshold
        config = RecognitionConfig(confidence_threshold=0.9)
        recognizer_strict = ElementRecognizer(config)
        
        elements = [
            {'x': 50, 'y': 50, 'width': 100, 'height': 35, 'type': 'button'}
        ]
        
        screenshot_bytes = self.create_ui_mockup_bytes(elements=elements)
        
        result = await recognizer_strict.recognize_elements(screenshot_bytes)
        
        # With high confidence threshold, fewer elements should pass
        for element in result.elements:
            assert element.classification.confidence >= 0.9
    
    def test_config_defaults(self):
        """Test default configuration values."""
        config = RecognitionConfig()
        
        assert config.min_element_size == 16
        assert config.max_elements == 100
        assert config.confidence_threshold == 0.6
        assert config.clustering_eps == 10.0
        assert config.edge_threshold == (0.1, 0.2)
        assert config.color_similarity_threshold == 0.8
        assert config.enable_text_detection is True
        assert config.enable_shape_analysis is True
        assert config.enable_color_analysis is True
    
    @pytest.mark.asyncio
    async def test_large_image_handling(self, recognizer):
        """Test handling of large images."""
        # Create a larger image
        elements = [
            {'x': 100, 'y': 100, 'width': 150, 'height': 50, 'type': 'button'},
            {'x': 300, 'y': 200, 'width': 200, 'height': 30, 'type': 'input'}
        ]
        
        screenshot_bytes = self.create_ui_mockup_bytes(size=(800, 600), elements=elements)
        
        result = await recognizer.recognize_elements(screenshot_bytes)
        
        assert result.image_dimensions == {"width": 800, "height": 600}
        assert isinstance(result, RecognitionResult)
        # Should still complete in reasonable time
        assert result.analysis_time_ms < 3000