"""Self-Healing Baseline Management System.

This module provides intelligent baseline management with automatic
adaptation, drift detection, and self-healing capabilities for visual testing.
"""

import asyncio
import logging
import hashlib
import json
import time
from datetime import datetime, timedelta
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Dict, List, Optional, Tuple, Any, Union
import numpy as np
import cv2
from PIL import Image
import sqlite3
import aiosqlite

from .comparator import ScreenshotComparator, ComparisonResult
from .layout_shift import LayoutShiftDetector, LayoutShiftResult
from .element_recognition import ElementRecognizer, RecognitionResult

logger = logging.getLogger(__name__)


@dataclass
class BaselineMetadata:
    """Metadata for a visual baseline."""
    id: str
    name: str
    created_at: str
    updated_at: str
    version: int
    environment: str
    viewport_size: Dict[str, int]
    device_info: Dict[str, Any]
    confidence_score: float
    usage_count: int
    success_rate: float
    last_verified: Optional[str] = None


@dataclass
class BaselineDrift:
    """Information about baseline drift detection."""
    baseline_id: str
    drift_score: float
    drift_type: str  # "visual", "layout", "elements"
    detected_at: str
    confidence: float
    affected_regions: List[Dict[str, Any]]
    recommended_action: str  # "update", "ignore", "flag"


@dataclass
class AdaptationDecision:
    """Decision made by the adaptation algorithm."""
    baseline_id: str
    action: str  # "update", "create_variant", "ignore", "flag_review"
    confidence: float
    reasoning: str
    supporting_evidence: Dict[str, Any]
    created_at: str


@dataclass
class BaselineConfig:
    """Configuration for baseline management."""
    storage_path: str = "./baselines"
    database_path: str = "./baselines/metadata.db"
    max_versions: int = 10
    drift_threshold: float = 0.15
    adaptation_threshold: float = 0.8
    verification_interval: int = 24  # hours
    auto_update_enabled: bool = True
    learning_enabled: bool = True
    confidence_threshold: float = 0.7


class BaselineManager:
    """Self-healing baseline management with AI-powered adaptation."""
    
    def __init__(self, config: Optional[BaselineConfig] = None):
        """Initialize the baseline manager.
        
        Args:
            config: Configuration for baseline behavior
        """
        self.config = config or BaselineConfig()
        self.storage_path = Path(self.config.storage_path)
        self.storage_path.mkdir(parents=True, exist_ok=True)
        
        # Initialize AI components
        self.comparator = ScreenshotComparator()
        self.shift_detector = LayoutShiftDetector()
        self.element_recognizer = ElementRecognizer()
        
        # Learning data
        self._adaptation_history: List[AdaptationDecision] = []
        self._performance_metrics: Dict[str, List[float]] = {}
        
    async def initialize(self):
        """Initialize the baseline manager and database."""
        await self._init_database()
        await self._load_adaptation_history()
        logger.info("Baseline manager initialized")
    
    async def store_baseline(
        self,
        name: str,
        screenshot_bytes: bytes,
        metadata: Optional[Dict[str, Any]] = None
    ) -> str:
        """Store a new baseline or update existing one.
        
        Args:
            name: Baseline name/identifier
            screenshot_bytes: Screenshot image data
            metadata: Additional metadata
            
        Returns:
            Baseline ID
            
        Raises:
            BaselineError: If storage fails
        """
        try:
            baseline_id = self._generate_baseline_id(name, screenshot_bytes)
            
            # Check if baseline exists
            existing = await self._get_baseline_metadata(baseline_id)
            version = (existing.version + 1) if existing else 1
            
            # Store screenshot
            screenshot_path = self._get_screenshot_path(baseline_id, version)
            screenshot_path.parent.mkdir(parents=True, exist_ok=True)
            
            with open(screenshot_path, 'wb') as f:
                f.write(screenshot_bytes)
            
            # Extract visual features for future comparisons
            visual_features = await self._extract_visual_features(screenshot_bytes)
            
            # Create metadata
            baseline_metadata = BaselineMetadata(
                id=baseline_id,
                name=name,
                created_at=datetime.now().isoformat(),
                updated_at=datetime.now().isoformat(),
                version=version,
                environment=metadata.get('environment', 'default') if metadata else 'default',
                viewport_size=metadata.get('viewport_size', {}) if metadata else {},
                device_info=metadata.get('device_info', {}) if metadata else {},
                confidence_score=1.0,  # New baseline starts with full confidence
                usage_count=0,
                success_rate=1.0
            )
            
            # Store metadata
            await self._store_baseline_metadata(baseline_metadata)
            await self._store_visual_features(baseline_id, version, visual_features)
            
            logger.info(f"Stored baseline {name} (ID: {baseline_id}, version: {version})")
            return baseline_id
            
        except Exception as e:
            logger.error(f"Failed to store baseline {name}: {e}")
            raise BaselineError(f"Storage failed: {e}") from e
    
    async def compare_with_baseline(
        self,
        baseline_name: str,
        current_screenshot: bytes,
        context: Optional[Dict[str, Any]] = None
    ) -> Tuple[ComparisonResult, Optional[BaselineDrift]]:
        """Compare current screenshot with baseline and detect drift.
        
        Args:
            baseline_name: Name of baseline to compare against
            current_screenshot: Current screenshot bytes
            context: Additional context information
            
        Returns:
            Tuple of (comparison_result, drift_info)
            
        Raises:
            BaselineError: If comparison fails
        """
        try:
            baseline_id = await self._find_baseline_by_name(baseline_name)
            if not baseline_id:
                raise BaselineError(f"Baseline '{baseline_name}' not found")
            
            # Get baseline screenshot
            baseline_metadata = await self._get_baseline_metadata(baseline_id)
            baseline_screenshot = await self._load_baseline_screenshot(baseline_id, baseline_metadata.version)
            
            # Perform visual comparison
            comparison_result = await self.comparator.compare_screenshots(
                current_screenshot, baseline_screenshot
            )
            
            # Update usage statistics
            await self._update_usage_stats(baseline_id, comparison_result.similarity_score > 0.8)
            
            # Check for drift
            drift_info = await self._detect_drift(
                baseline_id, baseline_screenshot, current_screenshot, comparison_result
            )
            
            # Consider adaptation if drift is significant
            if drift_info and drift_info.drift_score > self.config.drift_threshold:
                adaptation_decision = await self._evaluate_adaptation(
                    baseline_id, current_screenshot, drift_info, context
                )
                
                if adaptation_decision.action == "update" and self.config.auto_update_enabled:
                    await self._apply_adaptation(baseline_id, current_screenshot, adaptation_decision)
            
            logger.info(
                f"Compared with baseline {baseline_name}: "
                f"similarity={comparison_result.similarity_score:.3f}, "
                f"drift={'detected' if drift_info else 'none'}"
            )
            
            return comparison_result, drift_info
            
        except Exception as e:
            logger.error(f"Baseline comparison failed: {e}")
            raise BaselineError(f"Comparison failed: {e}") from e
    
    async def _detect_drift(
        self,
        baseline_id: str,
        baseline_screenshot: bytes,
        current_screenshot: bytes,
        comparison_result: ComparisonResult
    ) -> Optional[BaselineDrift]:
        """Detect if baseline has drifted significantly."""
        
        # Visual drift detection
        visual_drift_score = 1.0 - comparison_result.similarity_score
        
        # Layout shift detection
        viewport_size = {"width": 1200, "height": 800}  # Default, should come from context
        layout_result = await self.shift_detector.detect_layout_shifts(
            baseline_screenshot, current_screenshot, viewport_size
        )
        
        layout_drift_score = layout_result.cls_score
        
        # Element recognition drift
        baseline_elements = await self.element_recognizer.recognize_elements(baseline_screenshot)
        current_elements = await self.element_recognizer.recognize_elements(current_screenshot)
        
        element_drift_score = self._calculate_element_drift(baseline_elements, current_elements)
        
        # Combined drift score
        weights = {"visual": 0.4, "layout": 0.3, "elements": 0.3}
        total_drift_score = (
            weights["visual"] * visual_drift_score +
            weights["layout"] * layout_drift_score +
            weights["elements"] * element_drift_score
        )
        
        # Determine dominant drift type
        drift_scores = {
            "visual": visual_drift_score,
            "layout": layout_drift_score, 
            "elements": element_drift_score
        }
        dominant_drift_type = max(drift_scores.keys(), key=lambda k: drift_scores[k])
        
        if total_drift_score > self.config.drift_threshold:
            return BaselineDrift(
                baseline_id=baseline_id,
                drift_score=total_drift_score,
                drift_type=dominant_drift_type,
                detected_at=datetime.now().isoformat(),
                confidence=min(1.0, total_drift_score * 2),  # Confidence based on drift magnitude
                affected_regions=comparison_result.change_regions,
                recommended_action=self._recommend_drift_action(total_drift_score)
            )
        
        return None
    
    def _calculate_element_drift(
        self, 
        baseline_elements: RecognitionResult, 
        current_elements: RecognitionResult
    ) -> float:
        """Calculate drift in element recognition."""
        baseline_types = [elem.classification.element_type for elem in baseline_elements.elements]
        current_types = [elem.classification.element_type for elem in current_elements.elements]
        
        # Simple approach: compare element type distributions
        baseline_counts = {}
        current_counts = {}
        
        for elem_type in baseline_types:
            baseline_counts[elem_type] = baseline_counts.get(elem_type, 0) + 1
        
        for elem_type in current_types:
            current_counts[elem_type] = current_counts.get(elem_type, 0) + 1
        
        # Calculate difference in element counts
        all_types = set(baseline_counts.keys()) | set(current_counts.keys())
        total_diff = 0
        total_elements = len(baseline_types) + len(current_types)
        
        for elem_type in all_types:
            baseline_count = baseline_counts.get(elem_type, 0)
            current_count = current_counts.get(elem_type, 0)
            total_diff += abs(baseline_count - current_count)
        
        return total_diff / max(1, total_elements)
    
    def _recommend_drift_action(self, drift_score: float) -> str:
        """Recommend action based on drift score."""
        if drift_score > 0.4:
            return "update"
        elif drift_score > 0.25:
            return "flag"
        else:
            return "ignore"
    
    async def _evaluate_adaptation(
        self,
        baseline_id: str,
        current_screenshot: bytes,
        drift_info: BaselineDrift,
        context: Optional[Dict[str, Any]]
    ) -> AdaptationDecision:
        """Evaluate whether to adapt the baseline."""
        
        # Get baseline history and performance
        baseline_metadata = await self._get_baseline_metadata(baseline_id)
        performance_history = self._performance_metrics.get(baseline_id, [])
        
        # Factors influencing adaptation decision
        factors = {
            "drift_magnitude": drift_info.drift_score,
            "confidence": drift_info.confidence,
            "success_rate": baseline_metadata.success_rate,
            "usage_frequency": baseline_metadata.usage_count,
            "time_since_update": self._time_since_last_update(baseline_metadata),
            "performance_trend": self._calculate_performance_trend(performance_history)
        }
        
        # AI-powered decision making
        adaptation_confidence = self._calculate_adaptation_confidence(factors)
        
        # Decision logic
        if adaptation_confidence > self.config.adaptation_threshold:
            if drift_info.drift_score > 0.3:
                action = "update"
                reasoning = f"High drift detected ({drift_info.drift_score:.2f}), updating baseline"
            else:
                action = "create_variant"
                reasoning = f"Moderate drift detected, creating baseline variant"
        elif adaptation_confidence > 0.5:
            action = "flag_review"
            reasoning = f"Uncertain adaptation decision, flagging for manual review"
        else:
            action = "ignore"
            reasoning = f"Drift within acceptable range, ignoring"
        
        decision = AdaptationDecision(
            baseline_id=baseline_id,
            action=action,
            confidence=adaptation_confidence,
            reasoning=reasoning,
            supporting_evidence=factors,
            created_at=datetime.now().isoformat()
        )
        
        # Store decision for learning
        self._adaptation_history.append(decision)
        
        return decision
    
    def _calculate_adaptation_confidence(self, factors: Dict[str, float]) -> float:
        """Calculate confidence for adaptation decision using ML-like approach."""
        
        # Weighted scoring
        weights = {
            "drift_magnitude": 0.3,
            "confidence": 0.2,
            "success_rate": -0.15,  # Lower success rate increases adaptation likelihood
            "usage_frequency": 0.1,
            "time_since_update": 0.15,
            "performance_trend": -0.1  # Declining trend increases adaptation likelihood
        }
        
        score = 0.0
        for factor, weight in weights.items():
            factor_value = factors.get(factor, 0.0)
            
            # Normalize factors to 0-1 range
            if factor == "drift_magnitude":
                normalized_value = min(1.0, factor_value)
            elif factor == "confidence":
                normalized_value = factor_value
            elif factor == "success_rate":
                normalized_value = 1.0 - factor_value  # Invert for weight calculation
            elif factor == "usage_frequency":
                normalized_value = min(1.0, factor_value / 100.0)  # Normalize by assumed max
            elif factor == "time_since_update":
                normalized_value = min(1.0, factor_value / 168.0)  # Normalize by hours in a week
            elif factor == "performance_trend":
                normalized_value = max(0.0, -factor_value)  # Convert negative trend to positive weight
            else:
                normalized_value = factor_value
            
            score += weight * normalized_value
        
        # Apply sigmoid function to get 0-1 confidence
        confidence = 1 / (1 + np.exp(-score * 3))  # Scale factor for sensitivity
        
        return float(confidence)
    
    def _time_since_last_update(self, metadata: BaselineMetadata) -> float:
        """Calculate hours since last update."""
        try:
            last_update = datetime.fromisoformat(metadata.updated_at)
            now = datetime.now()
            return (now - last_update).total_seconds() / 3600
        except:
            return 0.0
    
    def _calculate_performance_trend(self, history: List[float]) -> float:
        """Calculate performance trend (-1 to 1, where -1 is declining)."""
        if len(history) < 3:
            return 0.0
        
        # Simple linear regression slope
        n = len(history)
        x = list(range(n))
        y = history
        
        x_mean = sum(x) / n
        y_mean = sum(y) / n
        
        numerator = sum((x[i] - x_mean) * (y[i] - y_mean) for i in range(n))
        denominator = sum((x[i] - x_mean) ** 2 for i in range(n))
        
        if denominator == 0:
            return 0.0
        
        slope = numerator / denominator
        return max(-1.0, min(1.0, slope))  # Clamp to [-1, 1]
    
    async def _apply_adaptation(
        self,
        baseline_id: str,
        new_screenshot: bytes,
        decision: AdaptationDecision
    ):
        """Apply the adaptation decision."""
        try:
            if decision.action == "update":
                await self._update_baseline(baseline_id, new_screenshot)
                logger.info(f"Updated baseline {baseline_id}: {decision.reasoning}")
            
            elif decision.action == "create_variant":
                variant_id = await self._create_baseline_variant(baseline_id, new_screenshot)
                logger.info(f"Created baseline variant {variant_id}: {decision.reasoning}")
            
            # Record the adaptation
            await self._record_adaptation(decision)
            
        except Exception as e:
            logger.error(f"Failed to apply adaptation: {e}")
    
    async def _update_baseline(self, baseline_id: str, new_screenshot: bytes):
        """Update existing baseline with new screenshot."""
        metadata = await self._get_baseline_metadata(baseline_id)
        new_version = metadata.version + 1
        
        # Store new screenshot
        screenshot_path = self._get_screenshot_path(baseline_id, new_version)
        with open(screenshot_path, 'wb') as f:
            f.write(new_screenshot)
        
        # Update metadata
        metadata.version = new_version
        metadata.updated_at = datetime.now().isoformat()
        metadata.confidence_score = 1.0  # Reset confidence after update
        
        await self._store_baseline_metadata(metadata)
        
        # Clean up old versions if needed
        await self._cleanup_old_versions(baseline_id)
    
    async def get_baseline_health(self, baseline_id: str) -> Dict[str, Any]:
        """Get health metrics for a baseline."""
        metadata = await self._get_baseline_metadata(baseline_id)
        performance_history = self._performance_metrics.get(baseline_id, [])
        
        # Calculate health metrics
        recent_performance = performance_history[-10:] if performance_history else []
        avg_performance = sum(recent_performance) / len(recent_performance) if recent_performance else 1.0
        
        performance_trend = self._calculate_performance_trend(performance_history)
        time_since_update = self._time_since_last_update(metadata)
        
        # Overall health score
        health_factors = {
            "success_rate": metadata.success_rate,
            "recent_performance": avg_performance,
            "performance_trend": max(0, performance_trend + 1) / 2,  # Convert to 0-1
            "freshness": max(0, 1 - (time_since_update / (24 * 7))),  # Fresher is better
            "confidence": metadata.confidence_score
        }
        
        health_score = sum(health_factors.values()) / len(health_factors)
        
        return {
            "baseline_id": baseline_id,
            "health_score": health_score,
            "factors": health_factors,
            "metadata": asdict(metadata),
            "recommendations": self._generate_health_recommendations(health_factors, metadata)
        }
    
    def _generate_health_recommendations(
        self, 
        health_factors: Dict[str, float], 
        metadata: BaselineMetadata
    ) -> List[str]:
        """Generate recommendations based on baseline health."""
        recommendations = []
        
        if health_factors["success_rate"] < 0.8:
            recommendations.append("Consider updating baseline due to low success rate")
        
        if health_factors["performance_trend"] < 0.3:
            recommendations.append("Performance is declining, investigate or update baseline")
        
        if health_factors["freshness"] < 0.5:
            recommendations.append("Baseline is stale, consider verification or update")
        
        if health_factors["confidence"] < 0.7:
            recommendations.append("Low confidence score, baseline may need attention")
        
        if not recommendations:
            recommendations.append("Baseline is healthy")
        
        return recommendations
    
    # Database operations
    async def _init_database(self):
        """Initialize the SQLite database."""
        db_path = Path(self.config.database_path)
        db_path.parent.mkdir(parents=True, exist_ok=True)
        
        async with aiosqlite.connect(self.config.database_path) as db:
            await db.execute("""
                CREATE TABLE IF NOT EXISTS baselines (
                    id TEXT PRIMARY KEY,
                    name TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL,
                    version INTEGER NOT NULL,
                    environment TEXT NOT NULL,
                    viewport_size TEXT NOT NULL,
                    device_info TEXT NOT NULL,
                    confidence_score REAL NOT NULL,
                    usage_count INTEGER NOT NULL,
                    success_rate REAL NOT NULL,
                    last_verified TEXT
                )
            """)
            
            await db.execute("""
                CREATE TABLE IF NOT EXISTS visual_features (
                    baseline_id TEXT,
                    version INTEGER,
                    features TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    PRIMARY KEY (baseline_id, version)
                )
            """)
            
            await db.execute("""
                CREATE TABLE IF NOT EXISTS adaptations (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    baseline_id TEXT NOT NULL,
                    action TEXT NOT NULL,
                    confidence REAL NOT NULL,
                    reasoning TEXT NOT NULL,
                    supporting_evidence TEXT NOT NULL,
                    created_at TEXT NOT NULL
                )
            """)
            
            await db.commit()
    
    # Helper methods
    def _generate_baseline_id(self, name: str, screenshot_bytes: bytes) -> str:
        """Generate unique baseline ID."""
        content_hash = hashlib.md5(screenshot_bytes).hexdigest()[:8]
        name_hash = hashlib.md5(name.encode()).hexdigest()[:8]
        return f"baseline_{name_hash}_{content_hash}"
    
    def _get_screenshot_path(self, baseline_id: str, version: int) -> Path:
        """Get path for baseline screenshot."""
        return self.storage_path / baseline_id / f"v{version}.png"
    
    async def _extract_visual_features(self, screenshot_bytes: bytes) -> Dict[str, Any]:
        """Extract visual features for comparison."""
        # This would include advanced feature extraction
        # For now, return basic features
        return {
            "size": len(screenshot_bytes),
            "timestamp": datetime.now().isoformat(),
            "hash": hashlib.md5(screenshot_bytes).hexdigest()
        }
    
    # Additional database operations would be implemented here
    async def _get_baseline_metadata(self, baseline_id: str) -> Optional[BaselineMetadata]:
        """Get baseline metadata from database."""
        try:
            async with aiosqlite.connect(self.config.database_path) as db:
                async with db.execute(
                    "SELECT * FROM baselines WHERE id = ?", (baseline_id,)
                ) as cursor:
                    row = await cursor.fetchone()
                    if row:
                        return BaselineMetadata(
                            id=row[0],
                            name=row[1],
                            created_at=row[2],
                            updated_at=row[3],
                            version=row[4],
                            environment=row[5],
                            viewport_size=json.loads(row[6]),
                            device_info=json.loads(row[7]),
                            confidence_score=row[8],
                            usage_count=row[9],
                            success_rate=row[10],
                            last_verified=row[11]
                        )
                    return None
        except Exception as e:
            logger.error(f"Failed to get baseline metadata: {e}")
            return None
    
    async def _store_baseline_metadata(self, metadata: BaselineMetadata):
        """Store baseline metadata in database."""
        try:
            async with aiosqlite.connect(self.config.database_path) as db:
                await db.execute(
                    """
                    INSERT OR REPLACE INTO baselines 
                    (id, name, created_at, updated_at, version, environment, 
                     viewport_size, device_info, confidence_score, usage_count, 
                     success_rate, last_verified)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        metadata.id, metadata.name, metadata.created_at,
                        metadata.updated_at, metadata.version, metadata.environment,
                        json.dumps(metadata.viewport_size), json.dumps(metadata.device_info),
                        metadata.confidence_score, metadata.usage_count,
                        metadata.success_rate, metadata.last_verified
                    )
                )
                await db.commit()
        except Exception as e:
            logger.error(f"Failed to store baseline metadata: {e}")
            raise BaselineError(f"Metadata storage failed: {e}") from e
    
    async def _find_baseline_by_name(self, name: str) -> Optional[str]:
        """Find baseline ID by name."""
        try:
            async with aiosqlite.connect(self.config.database_path) as db:
                async with db.execute(
                    "SELECT id FROM baselines WHERE name = ? ORDER BY version DESC LIMIT 1",
                    (name,)
                ) as cursor:
                    row = await cursor.fetchone()
                    return row[0] if row else None
        except Exception as e:
            logger.error(f"Failed to find baseline by name: {e}")
            return None
    
    async def _load_baseline_screenshot(self, baseline_id: str, version: int) -> bytes:
        """Load baseline screenshot from storage."""
        screenshot_path = self._get_screenshot_path(baseline_id, version)
        if screenshot_path.exists():
            return screenshot_path.read_bytes()
        raise BaselineError(f"Screenshot not found: {screenshot_path}")
    
    async def _update_usage_stats(self, baseline_id: str, success: bool):
        """Update usage statistics for baseline."""
        try:
            async with aiosqlite.connect(self.config.database_path) as db:
                # Get current stats
                async with db.execute(
                    "SELECT usage_count, success_rate FROM baselines WHERE id = ?",
                    (baseline_id,)
                ) as cursor:
                    row = await cursor.fetchone()
                    if row:
                        current_count, current_rate = row
                        
                        # Calculate new stats
                        new_count = current_count + 1
                        total_successes = current_rate * current_count
                        if success:
                            total_successes += 1
                        new_rate = total_successes / new_count
                        
                        # Update database
                        await db.execute(
                            "UPDATE baselines SET usage_count = ?, success_rate = ? WHERE id = ?",
                            (new_count, new_rate, baseline_id)
                        )
                        await db.commit()
        except Exception as e:
            logger.error(f"Failed to update usage stats: {e}")
    
    async def _store_visual_features(self, baseline_id: str, version: int, features: Dict[str, Any]):
        """Store visual features in database."""
        try:
            async with aiosqlite.connect(self.config.database_path) as db:
                await db.execute(
                    """
                    INSERT OR REPLACE INTO visual_features 
                    (baseline_id, version, features, created_at)
                    VALUES (?, ?, ?, ?)
                    """,
                    (
                        baseline_id, version, json.dumps(features),
                        datetime.now().isoformat()
                    )
                )
                await db.commit()
        except Exception as e:
            logger.error(f"Failed to store visual features: {e}")
    
    async def _load_adaptation_history(self):
        """Load adaptation history from database."""
        try:
            async with aiosqlite.connect(self.config.database_path) as db:
                async with db.execute(
                    "SELECT * FROM adaptations ORDER BY created_at DESC LIMIT 100"
                ) as cursor:
                    rows = await cursor.fetchall()
                    self._adaptation_history = []
                    for row in rows:
                        decision = AdaptationDecision(
                            baseline_id=row[1],
                            action=row[2],
                            confidence=row[3],
                            reasoning=row[4],
                            supporting_evidence=json.loads(row[5]),
                            created_at=row[6]
                        )
                        self._adaptation_history.append(decision)
        except Exception as e:
            logger.error(f"Failed to load adaptation history: {e}")
    
    async def _record_adaptation(self, decision: AdaptationDecision):
        """Record adaptation decision in database."""
        try:
            async with aiosqlite.connect(self.config.database_path) as db:
                await db.execute(
                    """
                    INSERT INTO adaptations 
                    (baseline_id, action, confidence, reasoning, supporting_evidence, created_at)
                    VALUES (?, ?, ?, ?, ?, ?)
                    """,
                    (
                        decision.baseline_id, decision.action, decision.confidence,
                        decision.reasoning, json.dumps(decision.supporting_evidence),
                        decision.created_at
                    )
                )
                await db.commit()
        except Exception as e:
            logger.error(f"Failed to record adaptation: {e}")
    
    async def _create_baseline_variant(self, baseline_id: str, screenshot: bytes) -> str:
        """Create a variant of existing baseline."""
        try:
            # Get original baseline metadata
            original = await self._get_baseline_metadata(baseline_id)
            if not original:
                raise BaselineError(f"Original baseline {baseline_id} not found")
            
            # Create variant ID
            variant_id = f"{baseline_id}_variant_{int(time.time())}"
            
            # Store variant screenshot
            screenshot_path = self._get_screenshot_path(variant_id, 1)
            screenshot_path.parent.mkdir(parents=True, exist_ok=True)
            with open(screenshot_path, 'wb') as f:
                f.write(screenshot)
            
            # Create variant metadata
            variant_metadata = BaselineMetadata(
                id=variant_id,
                name=f"{original.name}_variant",
                created_at=datetime.now().isoformat(),
                updated_at=datetime.now().isoformat(),
                version=1,
                environment=original.environment,
                viewport_size=original.viewport_size,
                device_info=original.device_info,
                confidence_score=0.8,  # Variants start with lower confidence
                usage_count=0,
                success_rate=1.0
            )
            
            # Store variant metadata
            await self._store_baseline_metadata(variant_metadata)
            
            return variant_id
        except Exception as e:
            logger.error(f"Failed to create baseline variant: {e}")
            raise BaselineError(f"Variant creation failed: {e}") from e
    
    async def _cleanup_old_versions(self, baseline_id: str):
        """Clean up old versions beyond max_versions."""
        try:
            baseline_dir = self.storage_path / baseline_id
            if not baseline_dir.exists():
                return
            
            # Get all version files
            version_files = list(baseline_dir.glob("v*.png"))
            if len(version_files) <= self.config.max_versions:
                return
            
            # Sort by version number (descending) and keep only max_versions
            version_files.sort(key=lambda p: int(p.stem[1:]), reverse=True)
            files_to_delete = version_files[self.config.max_versions:]
            
            # Delete old version files
            for file_path in files_to_delete:
                file_path.unlink()
                logger.info(f"Deleted old version: {file_path}")
                
        except Exception as e:
            logger.error(f"Failed to cleanup old versions: {e}")


class BaselineError(Exception):
    """Exception raised when baseline operations fail."""
    pass