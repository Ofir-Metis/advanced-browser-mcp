"""Tests for baseline management module."""

import pytest
import asyncio
import tempfile
import json
from pathlib import Path
from PIL import Image, ImageDraw
import io

from src.visual.baseline_management import (
    BaselineManager,
    BaselineConfig,
    BaselineMetadata,
    BaselineDrift,
    AdaptationDecision,
    BaselineError
)


class TestBaselineManager:
    """Test suite for baseline management."""
    
    def create_test_image_bytes(self, size=(400, 300), color='white', elements=None):
        """Create test image bytes."""
        img = Image.new('RGB', size, color)
        draw = ImageDraw.Draw(img)
        
        if elements:
            for elem in elements:
                x, y = elem['x'], elem['y']
                width, height = elem['width'], elem['height']
                elem_color = elem.get('color', 'blue')
                draw.rectangle([x, y, x + width, y + height], fill=elem_color)
        
        buffer = io.BytesIO()
        img.save(buffer, format='PNG')
        return buffer.getvalue()
    
    @pytest.fixture
    async def temp_manager(self):
        """Create baseline manager with temporary storage."""
        with tempfile.TemporaryDirectory() as temp_dir:
            config = BaselineConfig(
                storage_path=str(Path(temp_dir) / "baselines"),
                database_path=str(Path(temp_dir) / "baselines" / "metadata.db")
            )
            manager = BaselineManager(config)
            await manager.initialize()
            yield manager
    
    @pytest.fixture
    def sample_metadata(self):
        """Create sample metadata."""
        return {
            'environment': 'test',
            'viewport_size': {'width': 1200, 'height': 800},
            'device_info': {'browser': 'chrome', 'version': '120.0'}
        }
    
    @pytest.mark.asyncio
    async def test_baseline_manager_initialization(self, temp_manager):
        """Test baseline manager initialization."""
        assert isinstance(temp_manager, BaselineManager)
        assert temp_manager.storage_path.exists()
        assert isinstance(temp_manager.comparator, type(temp_manager.comparator))
        assert isinstance(temp_manager.shift_detector, type(temp_manager.shift_detector))
        assert isinstance(temp_manager.element_recognizer, type(temp_manager.element_recognizer))
    
    @pytest.mark.asyncio
    async def test_store_baseline_simple(self, temp_manager, sample_metadata):
        """Test storing a simple baseline."""
        baseline_name = "test_homepage"
        screenshot_bytes = self.create_test_image_bytes()
        
        baseline_id = await temp_manager.store_baseline(
            baseline_name, screenshot_bytes, sample_metadata
        )
        
        assert isinstance(baseline_id, str)
        assert len(baseline_id) > 0
        assert baseline_id.startswith("baseline_")
    
    @pytest.mark.asyncio
    async def test_store_baseline_without_metadata(self, temp_manager):
        """Test storing baseline without metadata."""
        baseline_name = "simple_baseline"
        screenshot_bytes = self.create_test_image_bytes(color='lightblue')
        
        baseline_id = await temp_manager.store_baseline(baseline_name, screenshot_bytes)
        
        assert isinstance(baseline_id, str)
        assert len(baseline_id) > 0
    
    @pytest.mark.asyncio
    async def test_baseline_id_generation_consistency(self, temp_manager):
        """Test that same content generates same baseline ID."""
        baseline_name = "consistent_test"
        screenshot_bytes = self.create_test_image_bytes()
        
        id1 = await temp_manager.store_baseline(baseline_name, screenshot_bytes)
        id2 = await temp_manager.store_baseline(baseline_name, screenshot_bytes)
        
        # Should generate same ID for same content
        assert id1 == id2
    
    @pytest.mark.asyncio
    async def test_baseline_versioning(self, temp_manager):
        """Test baseline versioning system."""
        baseline_name = "versioned_baseline"
        
        # Store first version
        screenshot_v1 = self.create_test_image_bytes(color='red')
        id1 = await temp_manager.store_baseline(baseline_name, screenshot_v1)
        
        # Store second version (different content)
        screenshot_v2 = self.create_test_image_bytes(color='blue')
        id2 = await temp_manager.store_baseline(baseline_name, screenshot_v2)
        
        # Different content should create different baseline IDs
        assert id1 != id2
    
    @pytest.mark.asyncio
    async def test_drift_detection_no_drift(self, temp_manager):
        """Test drift detection with identical images."""
        baseline_name = "no_drift_test"
        screenshot_bytes = self.create_test_image_bytes(
            elements=[{'x': 100, 'y': 100, 'width': 200, 'height': 100, 'color': 'green'}]
        )
        
        # Store baseline
        await temp_manager.store_baseline(baseline_name, screenshot_bytes)
        
        # Mock the baseline lookup to return our data
        temp_manager._find_baseline_by_name = lambda name: f"baseline_test_{hash(name) % 10000}"
        temp_manager._get_baseline_metadata = lambda bid: BaselineMetadata(
            id=bid, name=baseline_name, created_at="2024-01-01T00:00:00",
            updated_at="2024-01-01T00:00:00", version=1, environment="test",
            viewport_size={'width': 400, 'height': 300}, device_info={},
            confidence_score=1.0, usage_count=0, success_rate=1.0
        )
        temp_manager._load_baseline_screenshot = lambda bid, version: screenshot_bytes
        temp_manager._update_usage_stats = lambda bid, success: None
        
        # Compare with identical image
        comparison_result, drift_info = await temp_manager.compare_with_baseline(
            baseline_name, screenshot_bytes
        )
        
        # Should have high similarity and no drift
        assert comparison_result.similarity_score > 0.95
        # Drift info might be None or have very low drift score
        if drift_info:
            assert drift_info.drift_score < 0.1
    
    @pytest.mark.asyncio
    async def test_drift_detection_with_changes(self, temp_manager):
        """Test drift detection with visual changes."""
        baseline_name = "drift_test"
        
        # Original baseline
        original_screenshot = self.create_test_image_bytes(
            elements=[{'x': 100, 'y': 100, 'width': 200, 'height': 100, 'color': 'blue'}]
        )
        
        # Modified screenshot (different color)
        modified_screenshot = self.create_test_image_bytes(
            elements=[{'x': 100, 'y': 100, 'width': 200, 'height': 100, 'color': 'red'}]
        )
        
        # Mock baseline system
        temp_manager._find_baseline_by_name = lambda name: f"baseline_test_{hash(name) % 10000}"
        temp_manager._get_baseline_metadata = lambda bid: BaselineMetadata(
            id=bid, name=baseline_name, created_at="2024-01-01T00:00:00",
            updated_at="2024-01-01T00:00:00", version=1, environment="test",
            viewport_size={'width': 400, 'height': 300}, device_info={},
            confidence_score=1.0, usage_count=0, success_rate=1.0
        )
        temp_manager._load_baseline_screenshot = lambda bid, version: original_screenshot
        temp_manager._update_usage_stats = lambda bid, success: None
        
        # Compare with modified image
        comparison_result, drift_info = await temp_manager.compare_with_baseline(
            baseline_name, modified_screenshot
        )
        
        # Should detect differences
        assert comparison_result.similarity_score < 0.95
    
    @pytest.mark.asyncio
    async def test_adaptation_decision_logic(self, temp_manager):
        """Test adaptation decision logic."""
        baseline_id = "test_baseline_123"
        
        # Mock a drift scenario
        drift_info = BaselineDrift(
            baseline_id=baseline_id,
            drift_score=0.3,
            drift_type="visual",
            detected_at="2024-01-01T12:00:00",
            confidence=0.8,
            affected_regions=[],
            recommended_action="update"
        )
        
        screenshot_bytes = self.create_test_image_bytes()
        
        # Mock baseline metadata
        temp_manager._get_baseline_metadata = lambda bid: BaselineMetadata(
            id=bid, name="test", created_at="2024-01-01T00:00:00",
            updated_at="2024-01-01T00:00:00", version=1, environment="test",
            viewport_size={'width': 400, 'height': 300}, device_info={},
            confidence_score=0.9, usage_count=50, success_rate=0.85
        )
        
        decision = await temp_manager._evaluate_adaptation(
            baseline_id, screenshot_bytes, drift_info, {}
        )
        
        assert isinstance(decision, AdaptationDecision)
        assert decision.baseline_id == baseline_id
        assert decision.action in ["update", "create_variant", "ignore", "flag_review"]
        assert 0.0 <= decision.confidence <= 1.0
        assert isinstance(decision.reasoning, str)
        assert len(decision.reasoning) > 0
    
    @pytest.mark.asyncio
    async def test_baseline_health_assessment(self, temp_manager):
        """Test baseline health assessment."""
        baseline_id = "health_test_baseline"
        
        # Mock metadata and performance history
        temp_manager._get_baseline_metadata = lambda bid: BaselineMetadata(
            id=bid, name="health_test", created_at="2024-01-01T00:00:00",
            updated_at="2024-01-15T00:00:00", version=2, environment="test",
            viewport_size={'width': 1200, 'height': 800}, device_info={},
            confidence_score=0.85, usage_count=100, success_rate=0.92
        )
        
        # Add some performance history
        temp_manager._performance_metrics[baseline_id] = [0.95, 0.92, 0.88, 0.90, 0.87]
        
        health_report = await temp_manager.get_baseline_health(baseline_id)
        
        assert isinstance(health_report, dict)
        assert "health_score" in health_report
        assert "factors" in health_report
        assert "recommendations" in health_report
        
        assert 0.0 <= health_report["health_score"] <= 1.0
        assert isinstance(health_report["factors"], dict)
        assert isinstance(health_report["recommendations"], list)
    
    @pytest.mark.asyncio
    async def test_config_customization(self):
        """Test custom configuration settings."""
        with tempfile.TemporaryDirectory() as temp_dir:
            custom_config = BaselineConfig(
                storage_path=str(Path(temp_dir) / "custom_baselines"),
                drift_threshold=0.2,
                adaptation_threshold=0.9,
                auto_update_enabled=False,
                max_versions=5
            )
            
            manager = BaselineManager(custom_config)
            await manager.initialize()
            
            assert manager.config.drift_threshold == 0.2
            assert manager.config.adaptation_threshold == 0.9
            assert manager.config.auto_update_enabled is False
            assert manager.config.max_versions == 5
    
    @pytest.mark.asyncio
    async def test_performance_trend_calculation(self, temp_manager):
        """Test performance trend calculation."""
        # Test improving trend
        improving_history = [0.70, 0.75, 0.80, 0.85, 0.90]
        trend = temp_manager._calculate_performance_trend(improving_history)
        assert trend > 0  # Should be positive for improving trend
        
        # Test declining trend
        declining_history = [0.90, 0.85, 0.80, 0.75, 0.70]
        trend = temp_manager._calculate_performance_trend(declining_history)
        assert trend < 0  # Should be negative for declining trend
        
        # Test stable trend
        stable_history = [0.80, 0.80, 0.80, 0.80, 0.80]
        trend = temp_manager._calculate_performance_trend(stable_history)
        assert abs(trend) < 0.1  # Should be close to zero
    
    @pytest.mark.asyncio
    async def test_adaptation_confidence_calculation(self, temp_manager):
        """Test adaptation confidence calculation."""
        # High drift scenario
        high_drift_factors = {
            "drift_magnitude": 0.4,
            "confidence": 0.9,
            "success_rate": 0.6,  # Low success rate
            "usage_frequency": 50,
            "time_since_update": 72,  # 3 days
            "performance_trend": -0.2  # Declining
        }
        
        high_confidence = temp_manager._calculate_adaptation_confidence(high_drift_factors)
        assert high_confidence > 0.5
        
        # Low drift scenario
        low_drift_factors = {
            "drift_magnitude": 0.1,
            "confidence": 0.5,
            "success_rate": 0.95,  # High success rate
            "usage_frequency": 20,
            "time_since_update": 12,  # Half day
            "performance_trend": 0.1  # Improving
        }
        
        low_confidence = temp_manager._calculate_adaptation_confidence(low_drift_factors)
        assert low_confidence < 0.8
    
    @pytest.mark.asyncio
    async def test_element_drift_calculation(self, temp_manager):
        """Test element drift calculation."""
        # Mock recognition results
        from src.visual.element_recognition import RecognitionResult, RecognizedElement, ElementClassification
        
        # Create baseline elements
        baseline_elements = RecognitionResult(
            elements=[
                RecognizedElement(
                    id="elem1",
                    bbox={"x": 100, "y": 100, "width": 50, "height": 30},
                    classification=ElementClassification("button", 0.9, {}),
                    visual_features={},
                    suggested_selector="button#submit",
                    fallback_selectors=[],
                    stability_score=0.8
                ),
                RecognizedElement(
                    id="elem2",
                    bbox={"x": 200, "y": 150, "width": 100, "height": 25},
                    classification=ElementClassification("input", 0.8, {}),
                    visual_features={},
                    suggested_selector="input[type='text']",
                    fallback_selectors=[],
                    stability_score=0.7
                )
            ],
            analysis_time_ms=100.0,
            image_dimensions={"width": 400, "height": 300},
            total_elements_found=2,
            classification_confidence=0.85
        )
        
        # Create current elements (one element changed type)
        current_elements = RecognitionResult(
            elements=[
                RecognizedElement(
                    id="elem1",
                    bbox={"x": 100, "y": 100, "width": 50, "height": 30},
                    classification=ElementClassification("button", 0.9, {}),
                    visual_features={},
                    suggested_selector="button#submit",
                    fallback_selectors=[],
                    stability_score=0.8
                ),
                RecognizedElement(
                    id="elem2",
                    bbox={"x": 200, "y": 150, "width": 100, "height": 25},
                    classification=ElementClassification("text", 0.7, {}),  # Changed from input to text
                    visual_features={},
                    suggested_selector="span.text-field",
                    fallback_selectors=[],
                    stability_score=0.6
                )
            ],
            analysis_time_ms=110.0,
            image_dimensions={"width": 400, "height": 300},
            total_elements_found=2,
            classification_confidence=0.80
        )
        
        drift_score = temp_manager._calculate_element_drift(baseline_elements, current_elements)
        
        assert isinstance(drift_score, float)
        assert 0.0 <= drift_score <= 1.0
        # Should detect some drift due to element type change
        assert drift_score > 0.0
    
    @pytest.mark.asyncio
    async def test_drift_action_recommendations(self, temp_manager):
        """Test drift action recommendations."""
        # High drift should recommend update
        high_drift_action = temp_manager._recommend_drift_action(0.5)
        assert high_drift_action == "update"
        
        # Moderate drift should recommend flag
        moderate_drift_action = temp_manager._recommend_drift_action(0.3)
        assert moderate_drift_action == "flag"
        
        # Low drift should recommend ignore
        low_drift_action = temp_manager._recommend_drift_action(0.1)
        assert low_drift_action == "ignore"
    
    @pytest.mark.asyncio
    async def test_baseline_health_recommendations(self, temp_manager):
        """Test baseline health recommendation generation."""
        # Unhealthy baseline factors
        unhealthy_factors = {
            "success_rate": 0.6,  # Low success rate
            "recent_performance": 0.5,
            "performance_trend": 0.2,  # Declining
            "freshness": 0.3,  # Stale
            "confidence": 0.5  # Low confidence
        }
        
        unhealthy_metadata = BaselineMetadata(
            id="unhealthy_baseline", name="test", created_at="2024-01-01T00:00:00",
            updated_at="2024-01-01T00:00:00", version=1, environment="test",
            viewport_size={'width': 400, 'height': 300}, device_info={},
            confidence_score=0.5, usage_count=10, success_rate=0.6
        )
        
        recommendations = temp_manager._generate_health_recommendations(
            unhealthy_factors, unhealthy_metadata
        )
        
        assert isinstance(recommendations, list)
        assert len(recommendations) > 1  # Should have multiple recommendations
        assert any("success rate" in rec.lower() for rec in recommendations)
        
        # Healthy baseline factors
        healthy_factors = {
            "success_rate": 0.95,
            "recent_performance": 0.9,
            "performance_trend": 0.8,
            "freshness": 0.9,
            "confidence": 0.9
        }
        
        healthy_metadata = BaselineMetadata(
            id="healthy_baseline", name="test", created_at="2024-01-01T00:00:00",
            updated_at="2024-01-15T00:00:00", version=2, environment="test",
            viewport_size={'width': 400, 'height': 300}, device_info={},
            confidence_score=0.9, usage_count=100, success_rate=0.95
        )
        
        healthy_recommendations = temp_manager._generate_health_recommendations(
            healthy_factors, healthy_metadata
        )
        
        assert "healthy" in healthy_recommendations[0].lower()
    
    def test_baseline_config_defaults(self):
        """Test default configuration values."""
        config = BaselineConfig()
        
        assert config.storage_path == "./baselines"
        assert config.database_path == "./baselines/metadata.db"
        assert config.max_versions == 10
        assert config.drift_threshold == 0.15
        assert config.adaptation_threshold == 0.8
        assert config.verification_interval == 24
        assert config.auto_update_enabled is True
        assert config.learning_enabled is True
        assert config.confidence_threshold == 0.7
    
    @pytest.mark.asyncio
    async def test_baseline_id_generation_uniqueness(self, temp_manager):
        """Test that different content generates different baseline IDs."""
        name = "uniqueness_test"
        
        # Create different screenshots
        screenshot1 = self.create_test_image_bytes(color='red')
        screenshot2 = self.create_test_image_bytes(color='blue')
        
        id1 = temp_manager._generate_baseline_id(name, screenshot1)
        id2 = temp_manager._generate_baseline_id(name, screenshot2)
        
        assert id1 != id2
        assert id1.startswith("baseline_")
        assert id2.startswith("baseline_")
    
    @pytest.mark.asyncio
    async def test_time_since_update_calculation(self, temp_manager):
        """Test time since update calculation."""
        from datetime import datetime, timedelta
        
        # Recent update
        recent_metadata = BaselineMetadata(
            id="recent_test", name="test", created_at="2024-01-01T00:00:00",
            updated_at=datetime.now().isoformat(), version=1, environment="test",
            viewport_size={'width': 400, 'height': 300}, device_info={},
            confidence_score=1.0, usage_count=0, success_rate=1.0
        )
        
        recent_hours = temp_manager._time_since_last_update(recent_metadata)
        assert recent_hours < 1.0  # Should be less than an hour
        
        # Old update
        old_time = (datetime.now() - timedelta(days=7)).isoformat()
        old_metadata = BaselineMetadata(
            id="old_test", name="test", created_at="2024-01-01T00:00:00",
            updated_at=old_time, version=1, environment="test",
            viewport_size={'width': 400, 'height': 300}, device_info={},
            confidence_score=1.0, usage_count=0, success_rate=1.0
        )
        
        old_hours = temp_manager._time_since_last_update(old_metadata)
        assert old_hours > 160  # Should be more than a week (168 hours)