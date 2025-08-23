"""Screenshot comparison engine with AI-powered noise filtering.

This module provides advanced screenshot comparison capabilities using
multiple algorithms including SSIM, perceptual hashing, and computer vision
techniques to detect meaningful visual changes while filtering out noise.
"""

import asyncio
import hashlib
import logging
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Optional, Tuple, Any
import numpy as np
import cv2
from PIL import Image
from skimage import metrics, feature, measure
from skimage.filters import gaussian
from skimage.color import rgb2gray
import imagehash

logger = logging.getLogger(__name__)


@dataclass
class ComparisonResult:
    """Result of a screenshot comparison."""
    similarity_score: float
    ssim_score: float  
    mse_score: float
    hash_difference: int
    has_significant_changes: bool
    change_regions: List[Dict[str, Any]]
    analysis_time_ms: float
    noise_filtered: bool
    confidence_score: float
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary representation."""
        return {
            "similarity_score": self.similarity_score,
            "ssim_score": self.ssim_score,
            "mse_score": self.mse_score, 
            "hash_difference": self.hash_difference,
            "has_significant_changes": self.has_significant_changes,
            "change_regions": self.change_regions,
            "analysis_time_ms": self.analysis_time_ms,
            "noise_filtered": self.noise_filtered,
            "confidence_score": self.confidence_score
        }


@dataclass
class ComparisonConfig:
    """Configuration for screenshot comparison."""
    similarity_threshold: float = 0.95
    ssim_threshold: float = 0.98
    mse_threshold: float = 100.0
    hash_threshold: int = 5
    noise_filter_enabled: bool = True
    gaussian_blur_sigma: float = 0.5
    min_change_area: int = 100
    ignore_anti_aliasing: bool = True
    semantic_regions: List[str] = None
    
    def __post_init__(self):
        if self.semantic_regions is None:
            self.semantic_regions = ["header", "footer", "content", "sidebar"]


class ScreenshotComparator:
    """Advanced screenshot comparison with AI-powered analysis."""
    
    def __init__(self, config: Optional[ComparisonConfig] = None):
        """Initialize the comparator.
        
        Args:
            config: Configuration for comparison behavior
        """
        self.config = config or ComparisonConfig()
        self._cache: Dict[str, Any] = {}
        
    async def compare_screenshots(
        self,
        current_bytes: bytes,
        baseline_bytes: bytes,
        mask_regions: Optional[List[Dict[str, int]]] = None
    ) -> ComparisonResult:
        """Compare two screenshots with advanced analysis.
        
        Args:
            current_bytes: Current screenshot as bytes
            baseline_bytes: Baseline screenshot as bytes  
            mask_regions: Regions to ignore during comparison
            
        Returns:
            ComparisonResult with detailed analysis
            
        Raises:
            ValueError: If screenshots are invalid or incompatible
            ComparisonError: If comparison fails
        """
        start_time = time.time()
        
        try:
            # Convert bytes to numpy arrays
            current_img = self._bytes_to_array(current_bytes)
            baseline_img = self._bytes_to_array(baseline_bytes)
            
            # Validate images are compatible
            if current_img.shape != baseline_img.shape:
                raise ValueError(
                    f"Image dimensions don't match: {current_img.shape} vs {baseline_img.shape}"
                )
            
            # Apply noise filtering if enabled
            if self.config.noise_filter_enabled:
                current_img = self._apply_noise_filter(current_img)
                baseline_img = self._apply_noise_filter(baseline_img)
                noise_filtered = True
            else:
                noise_filtered = False
            
            # Apply masks if provided
            if mask_regions:
                current_img = self._apply_masks(current_img, mask_regions)
                baseline_img = self._apply_masks(baseline_img, mask_regions)
            
            # Run multiple comparison algorithms
            ssim_score = self._calculate_ssim(current_img, baseline_img)
            mse_score = self._calculate_mse(current_img, baseline_img)
            hash_diff = self._calculate_hash_difference(current_bytes, baseline_bytes)
            
            # Detect change regions
            change_regions = self._detect_change_regions(current_img, baseline_img)
            
            # Calculate overall similarity score (weighted combination)
            similarity_score = self._calculate_weighted_similarity(
                ssim_score, mse_score, hash_diff
            )
            
            # Determine if changes are significant
            has_significant_changes = self._evaluate_significance(
                similarity_score, ssim_score, mse_score, hash_diff, change_regions
            )
            
            # Calculate confidence score
            confidence_score = self._calculate_confidence(
                ssim_score, mse_score, len(change_regions)
            )
            
            analysis_time_ms = (time.time() - start_time) * 1000
            
            result = ComparisonResult(
                similarity_score=similarity_score,
                ssim_score=ssim_score,
                mse_score=mse_score,
                hash_difference=hash_diff,
                has_significant_changes=has_significant_changes,
                change_regions=change_regions,
                analysis_time_ms=analysis_time_ms,
                noise_filtered=noise_filtered,
                confidence_score=confidence_score
            )
            
            logger.info(
                f"Screenshot comparison completed: similarity={similarity_score:.3f}, "
                f"changes={has_significant_changes}, time={analysis_time_ms:.1f}ms"
            )
            
            return result
            
        except Exception as e:
            logger.error(f"Screenshot comparison failed: {e}")
            raise ComparisonError(f"Comparison failed: {e}") from e
    
    def _bytes_to_array(self, image_bytes: bytes) -> np.ndarray:
        """Convert image bytes to numpy array."""
        try:
            # Convert bytes to PIL Image
            img = Image.open(io.BytesIO(image_bytes))
            # Convert to RGB if not already
            if img.mode != 'RGB':
                img = img.convert('RGB')
            # Convert to numpy array
            return np.array(img)
        except Exception as e:
            raise ValueError(f"Invalid image data: {e}")
    
    def _apply_noise_filter(self, image: np.ndarray) -> np.ndarray:
        """Apply noise filtering to reduce anti-aliasing effects."""
        if self.config.gaussian_blur_sigma > 0:
            # Apply slight Gaussian blur to reduce noise
            return gaussian(image, sigma=self.config.gaussian_blur_sigma, preserve_range=True)
        return image
    
    def _apply_masks(self, image: np.ndarray, mask_regions: List[Dict[str, int]]) -> np.ndarray:
        """Apply masks to ignore specified regions."""
        masked_img = image.copy()
        for region in mask_regions:
            x, y, width, height = region['x'], region['y'], region['width'], region['height']
            masked_img[y:y+height, x:x+width] = 0  # Black out the region
        return masked_img
    
    def _calculate_ssim(self, img1: np.ndarray, img2: np.ndarray) -> float:
        """Calculate Structural Similarity Index."""
        # Convert to grayscale if color
        if len(img1.shape) == 3:
            img1_gray = rgb2gray(img1)
            img2_gray = rgb2gray(img2)
        else:
            img1_gray = img1
            img2_gray = img2
        
        # Calculate data range, handle case where images are identical
        data_range = max(img1_gray.max() - img1_gray.min(), img2_gray.max() - img2_gray.min())
        if data_range == 0:
            # Images are identical (or both are uniform)
            return 1.0
        
        # Calculate SSIM
        try:
            ssim_score = metrics.structural_similarity(
                img1_gray, img2_gray, data_range=data_range
            )
            return float(ssim_score)
        except Exception as e:
            logger.warning(f"SSIM calculation failed: {e}")
            # Fallback: if images are identical, return 1.0
            if np.array_equal(img1_gray, img2_gray):
                return 1.0
            return 0.0
    
    def _calculate_mse(self, img1: np.ndarray, img2: np.ndarray) -> float:
        """Calculate Mean Squared Error."""
        return float(metrics.mean_squared_error(img1, img2))
    
    def _calculate_hash_difference(self, bytes1: bytes, bytes2: bytes) -> int:
        """Calculate perceptual hash difference."""
        try:
            img1 = Image.open(io.BytesIO(bytes1))
            img2 = Image.open(io.BytesIO(bytes2))
            
            hash1 = imagehash.phash(img1)
            hash2 = imagehash.phash(img2)
            
            return int(hash1 - hash2)
        except Exception as e:
            logger.warning(f"Hash calculation failed: {e}")
            return 0
    
    def _detect_change_regions(self, img1: np.ndarray, img2: np.ndarray) -> List[Dict[str, Any]]:
        """Detect regions where changes occurred."""
        # Calculate absolute difference
        diff = np.abs(img1.astype(float) - img2.astype(float))
        
        # Convert to grayscale for analysis
        if len(diff.shape) == 3:
            diff_gray = np.mean(diff, axis=2)
        else:
            diff_gray = diff
        
        # Threshold to find significant changes
        threshold = np.std(diff_gray) * 2
        binary_diff = diff_gray > threshold
        
        # Find connected components (regions)
        labeled_regions = measure.label(binary_diff)
        regions = []
        
        for region in measure.regionprops(labeled_regions):
            if region.area >= self.config.min_change_area:
                minr, minc, maxr, maxc = region.bbox
                regions.append({
                    "x": int(minc),
                    "y": int(minr), 
                    "width": int(maxc - minc),
                    "height": int(maxr - minr),
                    "area": int(region.area),
                    "intensity": float(np.mean(diff_gray[minr:maxr, minc:maxc]))
                })
        
        return regions
    
    def _calculate_weighted_similarity(
        self, ssim_score: float, mse_score: float, hash_diff: int
    ) -> float:
        """Calculate weighted similarity score from multiple metrics."""
        # Normalize MSE (inverse relationship - lower MSE = higher similarity)
        normalized_mse = max(0, 1.0 - (mse_score / 10000.0))
        
        # Normalize hash difference (inverse relationship)  
        normalized_hash = max(0, 1.0 - (hash_diff / 64.0))
        
        # Weighted combination (SSIM is most important for visual similarity)
        weights = {"ssim": 0.6, "mse": 0.3, "hash": 0.1}
        
        weighted_score = (
            weights["ssim"] * ssim_score +
            weights["mse"] * normalized_mse + 
            weights["hash"] * normalized_hash
        )
        
        return min(1.0, max(0.0, weighted_score))
    
    def _evaluate_significance(
        self, 
        similarity: float, 
        ssim: float, 
        mse: float, 
        hash_diff: int,
        regions: List[Dict[str, Any]]
    ) -> bool:
        """Evaluate if changes are visually significant."""
        # Check individual thresholds
        if similarity < self.config.similarity_threshold:
            return True
        if ssim < self.config.ssim_threshold:
            return True  
        if mse > self.config.mse_threshold:
            return True
        if hash_diff > self.config.hash_threshold:
            return True
            
        # Check if there are significant change regions
        significant_regions = [
            r for r in regions 
            if r["area"] >= self.config.min_change_area
        ]
        
        return len(significant_regions) > 0
    
    def _calculate_confidence(self, ssim: float, mse: float, num_regions: int) -> float:
        """Calculate confidence score for the comparison."""
        # Higher confidence when metrics agree
        ssim_confidence = ssim
        mse_confidence = max(0, 1.0 - (mse / 5000.0))
        region_confidence = max(0, 1.0 - (num_regions / 10.0))
        
        return (ssim_confidence + mse_confidence + region_confidence) / 3.0


class ComparisonError(Exception):
    """Exception raised when screenshot comparison fails."""
    pass


# Import required modules
import io