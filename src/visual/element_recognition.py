"""Computer Vision Element Recognition System.

This module provides AI-powered element recognition capabilities to identify
and classify UI components using computer vision techniques.
"""

import asyncio
import logging
import time
from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple, Any, Union
import numpy as np
import cv2
from PIL import Image
from skimage import feature, measure, filters, segmentation
from skimage.color import rgb2gray, rgb2hsv
from sklearn.cluster import DBSCAN
import imagehash

logger = logging.getLogger(__name__)


@dataclass
class ElementClassification:
    """Classification information for a detected element."""
    element_type: str  # button, input, text, image, etc.
    confidence: float  # 0.0 to 1.0
    attributes: Dict[str, Any]  # color, size, position, etc.
    

@dataclass
class RecognizedElement:
    """A recognized UI element with classification and properties."""
    id: str
    bbox: Dict[str, float]  # x, y, width, height
    classification: ElementClassification
    visual_features: Dict[str, Any]
    suggested_selector: str
    fallback_selectors: List[str]
    stability_score: float  # How stable this element is likely to be
    

@dataclass
class RecognitionResult:
    """Result of element recognition analysis."""
    elements: List[RecognizedElement]
    analysis_time_ms: float
    image_dimensions: Dict[str, int]
    total_elements_found: int
    classification_confidence: float
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary representation."""
        return {
            "elements": [
                {
                    "id": elem.id,
                    "bbox": elem.bbox,
                    "element_type": elem.classification.element_type,
                    "confidence": float(elem.classification.confidence),
                    "attributes": elem.classification.attributes,
                    "visual_features": elem.visual_features,
                    "suggested_selector": elem.suggested_selector,
                    "fallback_selectors": elem.fallback_selectors,
                    "stability_score": float(elem.stability_score)
                }
                for elem in self.elements
            ],
            "analysis_time_ms": float(self.analysis_time_ms),
            "image_dimensions": self.image_dimensions,
            "total_elements_found": int(self.total_elements_found),
            "classification_confidence": float(self.classification_confidence)
        }


@dataclass
class RecognitionConfig:
    """Configuration for element recognition."""
    min_element_size: int = 16  # Minimum element dimension
    max_elements: int = 100  # Maximum elements to process
    confidence_threshold: float = 0.6  # Minimum confidence to include
    clustering_eps: float = 10.0  # DBSCAN clustering parameter
    edge_threshold: Tuple[float, float] = (0.1, 0.2)  # Canny edge detection
    color_similarity_threshold: float = 0.8
    enable_text_detection: bool = True
    enable_shape_analysis: bool = True
    enable_color_analysis: bool = True


class ElementRecognizer:
    """Computer vision-based UI element recognition system."""
    
    def __init__(self, config: Optional[RecognitionConfig] = None):
        """Initialize the element recognizer.
        
        Args:
            config: Configuration for recognition behavior
        """
        self.config = config or RecognitionConfig()
        self._element_templates = self._init_element_templates()
        self._feature_cache: Dict[str, Any] = {}
        
    async def recognize_elements(
        self, 
        screenshot_bytes: bytes,
        context: Optional[Dict[str, Any]] = None
    ) -> RecognitionResult:
        """Recognize UI elements in a screenshot.
        
        Args:
            screenshot_bytes: Screenshot image as bytes
            context: Optional context (viewport size, page type, etc.)
            
        Returns:
            RecognitionResult with detected elements
            
        Raises:
            ValueError: If screenshot is invalid
            RecognitionError: If recognition fails
        """
        start_time = time.time()
        
        try:
            # Convert screenshot to array
            image = self._bytes_to_array(screenshot_bytes)
            image_dimensions = {"width": image.shape[1], "height": image.shape[0]}
            
            # Extract basic visual regions
            regions = await self._extract_regions(image)
            
            # Classify each region
            elements = []
            for i, region in enumerate(regions):
                classification = await self._classify_region(region, image)
                
                # Skip low confidence classifications
                if classification.confidence < self.config.confidence_threshold:
                    continue
                    
                # Generate selectors
                suggested_selector, fallback_selectors = self._generate_selectors(
                    region, classification, context
                )
                
                # Calculate stability score
                stability_score = self._calculate_stability_score(region, classification)
                
                element = RecognizedElement(
                    id=f"element_{i}",
                    bbox=region["bbox"],
                    classification=classification,
                    visual_features=region["features"],
                    suggested_selector=suggested_selector,
                    fallback_selectors=fallback_selectors,
                    stability_score=stability_score
                )
                elements.append(element)
            
            analysis_time_ms = (time.time() - start_time) * 1000
            
            # Calculate overall confidence
            avg_confidence = (
                sum(elem.classification.confidence for elem in elements) / len(elements)
                if elements else 0.0
            )
            
            result = RecognitionResult(
                elements=elements,
                analysis_time_ms=analysis_time_ms,
                image_dimensions=image_dimensions,
                total_elements_found=len(regions),
                classification_confidence=avg_confidence
            )
            
            logger.info(
                f"Element recognition completed: {len(elements)} elements classified, "
                f"avg confidence={avg_confidence:.2f}, time={analysis_time_ms:.1f}ms"
            )
            
            return result
            
        except Exception as e:
            logger.error(f"Element recognition failed: {e}")
            raise RecognitionError(f"Recognition failed: {e}") from e
    
    async def _extract_regions(self, image: np.ndarray) -> List[Dict[str, Any]]:
        """Extract potential UI element regions from image."""
        regions = []
        
        # Convert to different color spaces for analysis
        gray = rgb2gray(image) if len(image.shape) == 3 else image
        
        # Method 1: Edge-based region detection
        edge_regions = self._find_edge_regions(gray)
        regions.extend(edge_regions)
        
        # Method 2: Color-based segmentation
        if self.config.enable_color_analysis and len(image.shape) == 3:
            color_regions = self._find_color_regions(image)
            regions.extend(color_regions)
        
        # Method 3: Shape-based detection
        if self.config.enable_shape_analysis:
            shape_regions = self._find_shape_regions(gray)
            regions.extend(shape_regions)
        
        # Merge overlapping regions and filter by size
        merged_regions = self._merge_overlapping_regions(regions)
        filtered_regions = self._filter_regions_by_size(merged_regions)
        
        return filtered_regions[:self.config.max_elements]
    
    def _find_edge_regions(self, gray_image: np.ndarray) -> List[Dict[str, Any]]:
        """Find regions using edge detection."""
        # Apply Canny edge detection
        edges = feature.canny(
            gray_image, 
            sigma=2, 
            low_threshold=self.config.edge_threshold[0],
            high_threshold=self.config.edge_threshold[1]
        )
        
        # Find contours
        contours = measure.find_contours(edges, level=0.5)
        
        regions = []
        for contour in contours:
            bbox = self._contour_to_bbox(contour)
            if self._is_valid_bbox(bbox):
                features = self._extract_edge_features(contour, bbox)
                regions.append({
                    "bbox": bbox,
                    "features": features,
                    "source": "edges"
                })
        
        return regions
    
    def _find_color_regions(self, image: np.ndarray) -> List[Dict[str, Any]]:
        """Find regions using color segmentation."""
        # Convert to HSV for better color segmentation
        hsv = rgb2hsv(image)
        
        # Use watershed segmentation
        # First, find markers using local maxima
        distance = filters.rank.gradient(rgb2gray(image), np.ones((3, 3)))
        local_maxima_coords = feature.peak_local_max(
            distance, min_distance=20, threshold_abs=0.3
        )
        local_maxima = np.zeros_like(distance, dtype=bool)
        if len(local_maxima_coords) > 0:
            local_maxima[tuple(local_maxima_coords.T)] = True
        markers = measure.label(local_maxima)
        
        # Apply watershed
        segmented = segmentation.watershed(distance, markers)
        
        # Extract regions from segmentation
        regions = []
        for region_id in np.unique(segmented):
            if region_id == 0:  # Skip background
                continue
                
            mask = segmented == region_id
            bbox = self._mask_to_bbox(mask)
            
            if self._is_valid_bbox(bbox):
                features = self._extract_color_features(image, mask, bbox)
                regions.append({
                    "bbox": bbox,
                    "features": features,
                    "source": "color"
                })
        
        return regions
    
    def _find_shape_regions(self, gray_image: np.ndarray) -> List[Dict[str, Any]]:
        """Find regions using shape analysis."""
        # Apply threshold to get binary image
        binary = gray_image > filters.threshold_otsu(gray_image)
        
        # Label connected components
        labeled = measure.label(binary)
        
        regions = []
        for region in measure.regionprops(labeled):
            if region.area < self.config.min_element_size:
                continue
                
            bbox = {
                "x": float(region.bbox[1]),
                "y": float(region.bbox[0]), 
                "width": float(region.bbox[3] - region.bbox[1]),
                "height": float(region.bbox[2] - region.bbox[0])
            }
            
            if self._is_valid_bbox(bbox):
                features = self._extract_shape_features(region)
                regions.append({
                    "bbox": bbox,
                    "features": features,
                    "source": "shape"
                })
        
        return regions
    
    async def _classify_region(
        self, 
        region: Dict[str, Any], 
        full_image: np.ndarray
    ) -> ElementClassification:
        """Classify a region as a UI element type."""
        features = region["features"]
        bbox = region["bbox"]
        
        # Extract region image for detailed analysis
        x, y, w, h = int(bbox["x"]), int(bbox["y"]), int(bbox["width"]), int(bbox["height"])
        region_image = full_image[y:y+h, x:x+w]
        
        # Rule-based classification
        scores = {}
        
        # Button classification
        scores["button"] = self._score_as_button(features, region_image)
        
        # Input field classification
        scores["input"] = self._score_as_input(features, region_image)
        
        # Text classification
        scores["text"] = self._score_as_text(features, region_image)
        
        # Image classification
        scores["image"] = self._score_as_image(features, region_image)
        
        # Link classification
        scores["link"] = self._score_as_link(features, region_image)
        
        # Container classification
        scores["container"] = self._score_as_container(features, region_image)
        
        # Find best classification
        best_type = max(scores.keys(), key=lambda k: scores[k])
        confidence = scores[best_type]
        
        # Extract attributes based on classification
        attributes = self._extract_element_attributes(
            best_type, features, region_image
        )
        
        return ElementClassification(
            element_type=best_type,
            confidence=confidence,
            attributes=attributes
        )
    
    def _score_as_button(self, features: Dict[str, Any], image: np.ndarray) -> float:
        """Score region as a button element."""
        score = 0.0
        
        # Buttons tend to be rectangular
        if "aspect_ratio" in features:
            # Buttons are usually wider than tall, but not extremely so
            ratio = features["aspect_ratio"]
            if 1.0 <= ratio <= 4.0:
                score += 0.3
        
        # Buttons often have uniform colors
        if "color_uniformity" in features and features["color_uniformity"] > 0.7:
            score += 0.2
        
        # Buttons have defined edges
        if "edge_density" in features and features["edge_density"] > 0.5:
            score += 0.2
        
        # Buttons are typically medium-sized
        area = features.get("area", 0)
        if 500 <= area <= 10000:  # Reasonable button size
            score += 0.3
        
        return min(score, 1.0)
    
    def _score_as_input(self, features: Dict[str, Any], image: np.ndarray) -> float:
        """Score region as an input field."""
        score = 0.0
        
        # Input fields are typically rectangular and wide
        if "aspect_ratio" in features:
            ratio = features["aspect_ratio"]
            if 2.0 <= ratio <= 8.0:  # Wide rectangles
                score += 0.4
        
        # Input fields often have borders (high edge density at perimeter)
        if "edge_density" in features and features["edge_density"] > 0.6:
            score += 0.3
        
        # Input fields are usually light colored (high brightness)
        if "brightness" in features and features["brightness"] > 0.7:
            score += 0.3
        
        return min(score, 1.0)
    
    def _score_as_text(self, features: Dict[str, Any], image: np.ndarray) -> float:
        """Score region as text content."""
        score = 0.0
        
        # Text regions can have various aspect ratios but tend to be wide
        if "aspect_ratio" in features:
            ratio = features["aspect_ratio"]
            if ratio >= 1.5:  # Text is usually wider than tall
                score += 0.2
        
        # Text has moderate edge density (not too high, not too low)
        if "edge_density" in features:
            edge_density = features["edge_density"]
            if 0.2 <= edge_density <= 0.6:
                score += 0.3
        
        # Text regions often have varied colors (letters vs background)
        if "color_variance" in features and features["color_variance"] > 0.3:
            score += 0.3
        
        # Text areas can be large
        area = features.get("area", 0)
        if area >= 200:
            score += 0.2
        
        return min(score, 1.0)
    
    def _score_as_image(self, features: Dict[str, Any], image: np.ndarray) -> float:
        """Score region as an image element."""
        score = 0.0
        
        # Images can have various aspect ratios
        if "aspect_ratio" in features:
            ratio = features["aspect_ratio"]
            if 0.5 <= ratio <= 3.0:  # Reasonable image proportions
                score += 0.2
        
        # Images often have high color variance
        if "color_variance" in features and features["color_variance"] > 0.6:
            score += 0.4
        
        # Images are typically larger elements
        area = features.get("area", 0)
        if area >= 2000:
            score += 0.4
        
        return min(score, 1.0)
    
    def _score_as_link(self, features: Dict[str, Any], image: np.ndarray) -> float:
        """Score region as a link element."""
        score = 0.0
        
        # Links are often text-like (wide aspect ratio)
        if "aspect_ratio" in features:
            ratio = features["aspect_ratio"]
            if ratio >= 2.0:
                score += 0.3
        
        # Links are typically small to medium sized
        area = features.get("area", 0)
        if 100 <= area <= 2000:
            score += 0.3
        
        # Links may have distinctive colors (blues, etc.)
        # This would require more sophisticated color analysis
        score += 0.2  # Base score for now
        
        return min(score, 1.0)
    
    def _score_as_container(self, features: Dict[str, Any], image: np.ndarray) -> float:
        """Score region as a container element."""
        score = 0.0
        
        # Containers are typically large
        area = features.get("area", 0)
        if area >= 5000:
            score += 0.4
        
        # Containers often have low edge density (mostly background)
        if "edge_density" in features and features["edge_density"] < 0.3:
            score += 0.3
        
        # Containers tend to be rectangular
        if "aspect_ratio" in features:
            ratio = features["aspect_ratio"]
            if 0.5 <= ratio <= 3.0:
                score += 0.3
        
        return min(score, 1.0)
    
    # Helper methods for feature extraction and utilities
    def _bytes_to_array(self, image_bytes: bytes) -> np.ndarray:
        """Convert image bytes to numpy array."""
        try:
            import io
            img = Image.open(io.BytesIO(image_bytes))
            if img.mode != 'RGB':
                img = img.convert('RGB')
            return np.array(img)
        except Exception as e:
            raise ValueError(f"Invalid image data: {e}")
    
    def _contour_to_bbox(self, contour: np.ndarray) -> Dict[str, float]:
        """Convert contour to bounding box."""
        min_row, min_col = np.min(contour, axis=0)
        max_row, max_col = np.max(contour, axis=0)
        return {
            "x": float(min_col),
            "y": float(min_row),
            "width": float(max_col - min_col),
            "height": float(max_row - min_row)
        }
    
    def _mask_to_bbox(self, mask: np.ndarray) -> Dict[str, float]:
        """Convert binary mask to bounding box."""
        coords = np.where(mask)
        min_y, max_y = coords[0].min(), coords[0].max()
        min_x, max_x = coords[1].min(), coords[1].max()
        return {
            "x": float(min_x),
            "y": float(min_y), 
            "width": float(max_x - min_x + 1),
            "height": float(max_y - min_y + 1)
        }
    
    def _is_valid_bbox(self, bbox: Dict[str, float]) -> bool:
        """Check if bounding box meets minimum size requirements."""
        return (bbox["width"] >= self.config.min_element_size and 
                bbox["height"] >= self.config.min_element_size)
    
    def _extract_edge_features(self, contour: np.ndarray, bbox: Dict[str, float]) -> Dict[str, Any]:
        """Extract features from edge-detected regions."""
        area = bbox["width"] * bbox["height"]
        return {
            "area": area,
            "aspect_ratio": bbox["width"] / bbox["height"] if bbox["height"] > 0 else 1.0,
            "edge_density": len(contour) / area if area > 0 else 0,
            "source": "edges"
        }
    
    def _extract_color_features(self, image: np.ndarray, mask: np.ndarray, bbox: Dict[str, float]) -> Dict[str, Any]:
        """Extract color-based features."""
        masked_pixels = image[mask]
        area = bbox["width"] * bbox["height"]
        
        features = {
            "area": area,
            "aspect_ratio": bbox["width"] / bbox["height"] if bbox["height"] > 0 else 1.0,
            "source": "color"
        }
        
        if len(masked_pixels) > 0:
            # Color statistics
            features["brightness"] = np.mean(rgb2gray(masked_pixels))
            features["color_variance"] = np.var(masked_pixels)
            features["color_uniformity"] = 1.0 - (features["color_variance"] / 255**2)
        
        return features
    
    def _extract_shape_features(self, region) -> Dict[str, Any]:
        """Extract shape-based features."""
        return {
            "area": float(region.area),
            "aspect_ratio": float(region.bbox[3] - region.bbox[1]) / float(region.bbox[2] - region.bbox[0]),
            "solidity": float(region.solidity),
            "extent": float(region.extent),
            "eccentricity": float(region.eccentricity),
            "source": "shape"
        }
    
    def _merge_overlapping_regions(self, regions: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Merge overlapping regions to avoid duplicates."""
        if not regions:
            return []
        
        # Simple approach: remove regions with high overlap
        merged = []
        for region in regions:
            bbox = region["bbox"]
            overlaps = False
            
            for existing in merged:
                if self._bbox_overlap_ratio(bbox, existing["bbox"]) > 0.7:
                    overlaps = True
                    break
            
            if not overlaps:
                merged.append(region)
        
        return merged
    
    def _bbox_overlap_ratio(self, bbox1: Dict[str, float], bbox2: Dict[str, float]) -> float:
        """Calculate overlap ratio between two bounding boxes."""
        x1_min, y1_min = bbox1["x"], bbox1["y"]
        x1_max, y1_max = x1_min + bbox1["width"], y1_min + bbox1["height"]
        
        x2_min, y2_min = bbox2["x"], bbox2["y"]
        x2_max, y2_max = x2_min + bbox2["width"], y2_min + bbox2["height"]
        
        # Calculate intersection
        x_overlap = max(0, min(x1_max, x2_max) - max(x1_min, x2_min))
        y_overlap = max(0, min(y1_max, y2_max) - max(y1_min, y2_min))
        intersection = x_overlap * y_overlap
        
        # Calculate union
        area1 = bbox1["width"] * bbox1["height"]
        area2 = bbox2["width"] * bbox2["height"]
        union = area1 + area2 - intersection
        
        return intersection / union if union > 0 else 0
    
    def _filter_regions_by_size(self, regions: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Filter regions by size constraints."""
        return [r for r in regions if self._is_valid_bbox(r["bbox"])]
    
    def _extract_element_attributes(
        self, 
        element_type: str, 
        features: Dict[str, Any], 
        image: np.ndarray
    ) -> Dict[str, Any]:
        """Extract type-specific attributes."""
        attributes = {
            "size": features.get("area", 0),
            "aspect_ratio": features.get("aspect_ratio", 1.0)
        }
        
        if "brightness" in features:
            attributes["brightness"] = features["brightness"]
        if "color_variance" in features:
            attributes["color_variance"] = features["color_variance"]
            
        return attributes
    
    def _generate_selectors(
        self, 
        region: Dict[str, Any], 
        classification: ElementClassification,
        context: Optional[Dict[str, Any]]
    ) -> Tuple[str, List[str]]:
        """Generate CSS selectors for the element."""
        element_type = classification.element_type
        bbox = region["bbox"]
        
        # Primary selector based on element type
        suggested_selector = f"{element_type}"
        
        # Add positional information
        x, y = int(bbox["x"]), int(bbox["y"])
        suggested_selector += f":nth-of-type({x//100 + 1})"
        
        # Fallback selectors
        fallback_selectors = [
            f"*:nth-child({x//50 + 1})",
            f"[style*='position']",
            f".{element_type}-like"
        ]
        
        return suggested_selector, fallback_selectors
    
    def _calculate_stability_score(
        self, 
        region: Dict[str, Any], 
        classification: ElementClassification
    ) -> float:
        """Calculate how stable this element is likely to be."""
        score = 0.5  # Base score
        
        # Larger elements tend to be more stable
        area = region["features"].get("area", 0)
        if area > 2000:
            score += 0.2
        
        # Certain element types are more stable
        stable_types = ["container", "text", "image"]
        if classification.element_type in stable_types:
            score += 0.2
        
        # High confidence classifications are more stable
        score += classification.confidence * 0.1
        
        return min(score, 1.0)
    
    def _init_element_templates(self) -> Dict[str, Any]:
        """Initialize element templates for pattern matching."""
        # Placeholder for future ML model integration
        return {
            "button": {"typical_colors": ["blue", "green", "gray"]},
            "input": {"typical_colors": ["white", "light_gray"]},
            "text": {"typical_properties": ["varied_colors", "horizontal"]},
            "image": {"typical_properties": ["high_variance", "rectangular"]},
            "link": {"typical_colors": ["blue", "purple"]},
            "container": {"typical_properties": ["large", "low_edge_density"]}
        }


class RecognitionError(Exception):
    """Exception raised when element recognition fails."""
    pass