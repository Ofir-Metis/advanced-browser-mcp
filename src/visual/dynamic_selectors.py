"""Dynamic Selector Generation with Fallback Chains.

This module provides intelligent CSS selector generation with self-healing
capabilities and robust fallback strategies for reliable element targeting.
"""

import asyncio
import logging
import hashlib
import re
import json
import sqlite3
import aiosqlite
from dataclasses import dataclass, asdict
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Tuple, Any, Union
import numpy as np
from urllib.parse import urljoin

logger = logging.getLogger(__name__)


@dataclass
class SelectorCandidate:
    """A candidate CSS selector with metadata."""
    selector: str
    specificity: int
    stability_score: float
    uniqueness_score: float
    performance_score: float
    element_context: Dict[str, Any]
    

@dataclass
class SelectorChain:
    """A chain of fallback selectors for an element."""
    primary_selector: str
    fallback_selectors: List[str]
    context_selectors: List[str]  # Contextual selectors (parent-based)
    visual_selectors: List[str]   # Visual property-based selectors
    position_selectors: List[str] # Position-based selectors
    confidence_score: float
    last_verified: Optional[str] = None
    element_fingerprint: Optional[str] = None  # Unique identifier for element
    created_at: Optional[str] = None
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for serialization."""
        return asdict(self)
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'SelectorChain':
        """Create instance from dictionary."""
        return cls(**data)
    

@dataclass
class GenerationConfig:
    """Configuration for dynamic selector generation."""
    max_fallbacks: int = 8
    min_specificity: int = 10
    prefer_semantic_selectors: bool = True
    enable_visual_selectors: bool = True
    enable_position_selectors: bool = True
    stability_weight: float = 0.4
    uniqueness_weight: float = 0.3
    performance_weight: float = 0.3
    avoid_fragile_patterns: List[str] = None
    # Storage configuration
    enable_storage: bool = True
    storage_path: str = "./selector_chains"
    database_path: str = "./selector_chains/chains.db"
    max_stored_chains: int = 1000
    chain_ttl_days: int = 30
    
    def __post_init__(self):
        if self.avoid_fragile_patterns is None:
            self.avoid_fragile_patterns = [
                r'nth-child\(\d+\)',  # Avoid specific nth-child
                r'nth-of-type\(\d+\)', # Avoid specific nth-of-type
                r'\[style\*=',         # Avoid inline styles
                r'\.css-[a-zA-Z0-9]+', # Avoid CSS-in-JS classes
                r'#react-[a-zA-Z0-9]+' # Avoid React generated IDs
            ]


class DynamicSelectorGenerator:
    """Advanced dynamic selector generation with AI-powered fallback chains."""
    
    def __init__(self, config: Optional[GenerationConfig] = None):
        """Initialize the selector generator.
        
        Args:
            config: Configuration for generation behavior
        """
        self.config = config or GenerationConfig()
        self._element_cache: Dict[str, Any] = {}
        self._selector_performance: Dict[str, float] = {}
        self._stored_chains: Dict[str, SelectorChain] = {}  # In-memory cache
        
        # Initialize storage if enabled
        if self.config.enable_storage:
            self.storage_path = Path(self.config.storage_path)
            self.storage_path.mkdir(parents=True, exist_ok=True)
        
    async def generate_selector_chain(
        self,
        element_data: Dict[str, Any],
        dom_context: Optional[Dict[str, Any]] = None,
        visual_context: Optional[Dict[str, Any]] = None
    ) -> SelectorChain:
        """Generate a comprehensive selector chain for an element.
        
        Args:
            element_data: Element information (bbox, type, attributes, etc.)
            dom_context: DOM tree context and element relationships
            visual_context: Visual properties and neighboring elements
            
        Returns:
            SelectorChain with primary and fallback selectors
            
        Raises:
            SelectorGenerationError: If generation fails
        """
        try:
            # Generate all possible selector candidates
            candidates = await self._generate_selector_candidates(
                element_data, dom_context, visual_context
            )
            
            # Score and rank candidates
            scored_candidates = self._score_candidates(candidates)
            
            # Build selector chain with different strategies
            chain = self._build_selector_chain(scored_candidates, element_data)
            
            logger.info(
                f"Generated selector chain with {len(chain.fallback_selectors)} fallbacks, "
                f"confidence: {chain.confidence_score:.2f}"
            )
            
            # Store chain if storage is enabled
            if self.config.enable_storage:
                await self._store_selector_chain(chain, element_data)
            
            return chain
            
        except Exception as e:
            logger.error(f"Selector generation failed: {e}")
            raise SelectorGenerationError(f"Generation failed: {e}") from e
    
    async def _generate_selector_candidates(
        self,
        element_data: Dict[str, Any],
        dom_context: Optional[Dict[str, Any]],
        visual_context: Optional[Dict[str, Any]]
    ) -> List[SelectorCandidate]:
        """Generate all possible selector candidates."""
        candidates = []
        
        # 1. Semantic selectors (highest priority)
        semantic_candidates = self._generate_semantic_selectors(element_data, dom_context)
        candidates.extend(semantic_candidates)
        
        # 2. Attribute-based selectors
        attribute_candidates = self._generate_attribute_selectors(element_data, dom_context)
        candidates.extend(attribute_candidates)
        
        # 3. Content-based selectors
        content_candidates = self._generate_content_selectors(element_data, dom_context)
        candidates.extend(content_candidates)
        
        # 4. Visual selectors (if enabled)
        if self.config.enable_visual_selectors and visual_context:
            visual_candidates = self._generate_visual_selectors(element_data, visual_context)
            candidates.extend(visual_candidates)
        
        # 5. Position selectors (if enabled)
        if self.config.enable_position_selectors:
            position_candidates = self._generate_position_selectors(element_data, dom_context)
            candidates.extend(position_candidates)
        
        # 6. Hybrid selectors (combinations)
        hybrid_candidates = self._generate_hybrid_selectors(candidates, element_data)
        candidates.extend(hybrid_candidates)
        
        return candidates
    
    def _generate_semantic_selectors(
        self, 
        element_data: Dict[str, Any], 
        dom_context: Optional[Dict[str, Any]]
    ) -> List[SelectorCandidate]:
        """Generate semantic HTML selectors."""
        candidates = []
        
        # Extract element information
        tag_name = element_data.get('tag_name', 'div')
        element_id = element_data.get('id')
        classes = element_data.get('classes', [])
        attributes = element_data.get('attributes', {})
        
        # ID selector (highest specificity)
        if element_id and self._is_stable_id(element_id):
            candidates.append(SelectorCandidate(
                selector=f"#{element_id}",
                specificity=100,
                stability_score=0.9,
                uniqueness_score=1.0,
                performance_score=1.0,
                element_context={'type': 'id', 'value': element_id}
            ))
        
        # Class selectors
        for class_name in classes:
            if self._is_stable_class(class_name):
                candidates.append(SelectorCandidate(
                    selector=f".{class_name}",
                    specificity=10,
                    stability_score=0.7,
                    uniqueness_score=0.6,
                    performance_score=0.8,
                    element_context={'type': 'class', 'value': class_name}
                ))
        
        # Tag + class combinations
        for class_name in classes[:3]:  # Limit to first 3 classes
            if self._is_stable_class(class_name):
                candidates.append(SelectorCandidate(
                    selector=f"{tag_name}.{class_name}",
                    specificity=11,
                    stability_score=0.8,
                    uniqueness_score=0.8,
                    performance_score=0.7,
                    element_context={'type': 'tag_class', 'tag': tag_name, 'class': class_name}
                ))
        
        return candidates
    
    def _generate_attribute_selectors(
        self,
        element_data: Dict[str, Any],
        dom_context: Optional[Dict[str, Any]]
    ) -> List[SelectorCandidate]:
        """Generate attribute-based selectors."""
        candidates = []
        attributes = element_data.get('attributes', {})
        tag_name = element_data.get('tag_name', 'div')
        
        # Common stable attributes
        stable_attributes = ['data-testid', 'data-cy', 'data-test', 'role', 'aria-label', 'name', 'type']
        
        for attr_name, attr_value in attributes.items():
            if attr_name in stable_attributes and attr_value:
                # Exact match
                candidates.append(SelectorCandidate(
                    selector=f"[{attr_name}='{attr_value}']",
                    specificity=10,
                    stability_score=0.9,
                    uniqueness_score=0.8,
                    performance_score=0.6,
                    element_context={'type': 'attribute', 'name': attr_name, 'value': attr_value}
                ))
                
                # Tag + attribute combination
                candidates.append(SelectorCandidate(
                    selector=f"{tag_name}[{attr_name}='{attr_value}']",
                    specificity=11,
                    stability_score=0.85,
                    uniqueness_score=0.9,
                    performance_score=0.7,
                    element_context={'type': 'tag_attribute', 'tag': tag_name, 'attr': attr_name}
                ))
        
        # Partial attribute matching for longer values
        for attr_name, attr_value in attributes.items():
            if attr_name in stable_attributes and isinstance(attr_value, str) and len(attr_value) > 10:
                # Contains match
                safe_value = attr_value[:20]  # Truncate for stability
                candidates.append(SelectorCandidate(
                    selector=f"[{attr_name}*='{safe_value}']",
                    specificity=9,
                    stability_score=0.7,
                    uniqueness_score=0.7,
                    performance_score=0.5,
                    element_context={'type': 'attribute_partial', 'name': attr_name}
                ))
        
        return candidates
    
    def _generate_content_selectors(
        self,
        element_data: Dict[str, Any],
        dom_context: Optional[Dict[str, Any]]
    ) -> List[SelectorCandidate]:
        """Generate content-based selectors."""
        candidates = []
        text_content = element_data.get('text_content', '').strip()
        tag_name = element_data.get('tag_name', 'div')
        
        if not text_content or len(text_content) > 100:
            return candidates
        
        # Exact text match (for short, stable text)
        if len(text_content) <= 30 and self._is_stable_text(text_content):
            # Using xpath-style text matching (would need conversion to CSS)
            candidates.append(SelectorCandidate(
                selector=f"[text()='{text_content}']",  # Pseudo-selector, needs conversion
                specificity=8,
                stability_score=0.6,
                uniqueness_score=0.8,
                performance_score=0.4,
                element_context={'type': 'text_exact', 'text': text_content}
            ))
        
        # Partial text match for longer content
        if len(text_content) > 10:
            # Use first few words
            words = text_content.split()[:3]
            partial_text = ' '.join(words)
            candidates.append(SelectorCandidate(
                selector=f"[text()*='{partial_text}']",  # Pseudo-selector
                specificity=7,
                stability_score=0.5,
                uniqueness_score=0.6,
                performance_score=0.3,
                element_context={'type': 'text_partial', 'text': partial_text}
            ))
        
        return candidates
    
    def _generate_visual_selectors(
        self,
        element_data: Dict[str, Any],
        visual_context: Dict[str, Any]
    ) -> List[SelectorCandidate]:
        """Generate selectors based on visual properties."""
        candidates = []
        
        # Size-based selectors
        bbox = element_data.get('bbox', {})
        if bbox:
            width, height = bbox.get('width', 0), bbox.get('height', 0)
            
            # Elements with specific size ranges
            if 80 <= width <= 120 and 30 <= height <= 50:  # Button-like size
                candidates.append(SelectorCandidate(
                    selector="[data-visual='button-size']",  # Pseudo-selector for concept
                    specificity=5,
                    stability_score=0.4,
                    uniqueness_score=0.5,
                    performance_score=0.3,
                    element_context={'type': 'visual_size', 'width': width, 'height': height}
                ))
        
        # Color-based selectors (if available)
        visual_features = element_data.get('visual_features', {})
        if 'dominant_color' in visual_features:
            color = visual_features['dominant_color']
            candidates.append(SelectorCandidate(
                selector=f"[data-visual-color='{color}']",  # Pseudo-selector
                specificity=4,
                stability_score=0.3,
                uniqueness_score=0.4,
                performance_score=0.2,
                element_context={'type': 'visual_color', 'color': color}
            ))
        
        return candidates
    
    def _generate_position_selectors(
        self,
        element_data: Dict[str, Any],
        dom_context: Optional[Dict[str, Any]]
    ) -> List[SelectorCandidate]:
        """Generate position-based selectors."""
        candidates = []
        
        # Parent-child relationships
        if dom_context and 'parent' in dom_context:
            parent = dom_context['parent']
            parent_selector = parent.get('selector', 'div')
            
            # Direct child
            candidates.append(SelectorCandidate(
                selector=f"{parent_selector} > *",
                specificity=12,
                stability_score=0.6,
                uniqueness_score=0.4,
                performance_score=0.6,
                element_context={'type': 'parent_child', 'parent': parent_selector}
            ))
            
            # Descendant
            candidates.append(SelectorCandidate(
                selector=f"{parent_selector} *",
                specificity=11,
                stability_score=0.5,
                uniqueness_score=0.3,
                performance_score=0.7,
                element_context={'type': 'descendant', 'parent': parent_selector}
            ))
        
        # Sibling relationships
        if dom_context and 'siblings' in dom_context:
            siblings = dom_context['siblings']
            for i, sibling in enumerate(siblings[:3]):  # Check first 3 siblings
                if 'selector' in sibling:
                    # Adjacent sibling
                    candidates.append(SelectorCandidate(
                        selector=f"{sibling['selector']} + *",
                        specificity=13,
                        stability_score=0.5,
                        uniqueness_score=0.6,
                        performance_score=0.5,
                        element_context={'type': 'sibling', 'sibling': sibling['selector']}
                    ))
        
        return candidates
    
    def _generate_hybrid_selectors(
        self,
        existing_candidates: List[SelectorCandidate],
        element_data: Dict[str, Any]
    ) -> List[SelectorCandidate]:
        """Generate hybrid selectors combining multiple strategies."""
        candidates = []
        
        # Group candidates by type
        by_type = {}
        for candidate in existing_candidates:
            context_type = candidate.element_context.get('type', 'unknown')
            if context_type not in by_type:
                by_type[context_type] = []
            by_type[context_type].append(candidate)
        
        # Combine semantic + attribute
        if 'class' in by_type and 'attribute' in by_type:
            for class_candidate in by_type['class'][:2]:
                for attr_candidate in by_type['attribute'][:2]:
                    class_selector = class_candidate.selector
                    attr_selector = attr_candidate.selector
                    
                    combined_selector = f"{class_selector}{attr_selector}"
                    candidates.append(SelectorCandidate(
                        selector=combined_selector,
                        specificity=class_candidate.specificity + attr_candidate.specificity,
                        stability_score=(class_candidate.stability_score + attr_candidate.stability_score) / 2,
                        uniqueness_score=min(class_candidate.uniqueness_score + 0.2, 1.0),
                        performance_score=(class_candidate.performance_score + attr_candidate.performance_score) / 2.2,
                        element_context={'type': 'hybrid_class_attribute'}
                    ))
        
        return candidates[:5]  # Limit hybrid candidates
    
    def _score_candidates(self, candidates: List[SelectorCandidate]) -> List[SelectorCandidate]:
        """Score and rank selector candidates."""
        for candidate in candidates:
            # Check if selector matches fragile patterns
            fragility_penalty = 0.0
            for pattern in self.config.avoid_fragile_patterns:
                if re.search(pattern, candidate.selector):
                    fragility_penalty += 0.3
            
            # Historical performance (if available)
            performance_boost = self._selector_performance.get(candidate.selector, 0.0)
            
            # Calculate final score
            final_score = (
                self.config.stability_weight * candidate.stability_score +
                self.config.uniqueness_weight * candidate.uniqueness_score +
                self.config.performance_weight * candidate.performance_score +
                performance_boost - fragility_penalty
            )
            
            candidate.stability_score = max(0.0, min(1.0, final_score))
        
        # Sort by score (descending)
        return sorted(candidates, key=lambda x: x.stability_score, reverse=True)
    
    def _build_selector_chain(
        self, 
        candidates: List[SelectorCandidate], 
        element_data: Dict[str, Any]
    ) -> SelectorChain:
        """Build the final selector chain from candidates."""
        if not candidates:
            # Fallback to basic tag selector
            tag_name = element_data.get('tag_name', 'div')
            return SelectorChain(
                primary_selector=tag_name,
                fallback_selectors=[],
                context_selectors=[],
                visual_selectors=[],
                position_selectors=[],
                confidence_score=0.1
            )
        
        # Primary selector (highest scored)
        primary = candidates[0]
        
        # Categorize fallback selectors
        fallback_selectors = []
        context_selectors = []
        visual_selectors = []
        position_selectors = []
        
        for candidate in candidates[1:self.config.max_fallbacks + 1]:
            context_type = candidate.element_context.get('type', 'unknown')
            
            fallback_selectors.append(candidate.selector)
            
            if context_type in ['parent_child', 'descendant', 'sibling']:
                context_selectors.append(candidate.selector)
            elif context_type.startswith('visual_'):
                visual_selectors.append(candidate.selector)
            elif context_type in ['parent_child', 'sibling']:
                position_selectors.append(candidate.selector)
        
        # Calculate overall confidence
        avg_score = sum(c.stability_score for c in candidates[:5]) / min(5, len(candidates))
        confidence_score = min(1.0, avg_score * 1.2)  # Boost confidence slightly
        
        return SelectorChain(
            primary_selector=primary.selector,
            fallback_selectors=fallback_selectors,
            context_selectors=context_selectors,
            visual_selectors=visual_selectors,
            position_selectors=position_selectors,
            confidence_score=confidence_score
        )
    
    def _is_stable_id(self, element_id: str) -> bool:
        """Check if an ID is likely to be stable."""
        # Avoid generated/dynamic IDs
        unstable_patterns = [
            r'^react-',
            r'^ember\d+',
            r'^ext-gen\d+',
            r'^\d+$',  # Pure numbers
            r'-\d{10,}',  # Timestamps
            r'[a-f0-9]{8,}',  # Hash-like strings
        ]
        
        for pattern in unstable_patterns:
            if re.search(pattern, element_id, re.IGNORECASE):
                return False
        
        return True
    
    def _is_stable_class(self, class_name: str) -> bool:
        """Check if a class name is likely to be stable."""
        # Avoid CSS-in-JS and generated classes
        unstable_patterns = [
            r'^css-[a-zA-Z0-9]+',  # CSS-in-JS
            r'^sc-[a-zA-Z0-9]+',   # Styled-components
            r'^c\d+',              # Generated classes
            r'^_[a-zA-Z0-9]{5,}',  # Webpack/build tool classes
        ]
        
        for pattern in unstable_patterns:
            if re.search(pattern, class_name):
                return False
        
        return True
    
    def _is_stable_text(self, text: str) -> bool:
        """Check if text content is likely to be stable."""
        # Avoid dynamic content
        if re.search(r'\d{4}-\d{2}-\d{2}', text):  # Dates
            return False
        if re.search(r'\d+:\d+', text):  # Times
            return False
        if re.search(r'\$\d+\.?\d*', text):  # Prices
            return False
        
        # Prefer semantic text
        semantic_words = ['save', 'cancel', 'submit', 'login', 'logout', 'menu', 'home']
        return any(word in text.lower() for word in semantic_words)
    
    async def validate_selector_chain(
        self, 
        chain: SelectorChain, 
        dom_context: Dict[str, Any]
    ) -> Tuple[bool, List[str]]:
        """Validate a selector chain against current DOM.
        
        Args:
            chain: Selector chain to validate
            dom_context: Current DOM context
            
        Returns:
            Tuple of (is_valid, working_selectors)
        """
        working_selectors = []
        
        # Test primary selector
        if await self._test_selector(chain.primary_selector, dom_context):
            working_selectors.append(chain.primary_selector)
        
        # Test fallback selectors
        for selector in chain.fallback_selectors:
            if await self._test_selector(selector, dom_context):
                working_selectors.append(selector)
        
        is_valid = len(working_selectors) > 0
        
        # Update performance tracking
        for selector in working_selectors:
            self._selector_performance[selector] = self._selector_performance.get(selector, 0) + 0.1
        
        return is_valid, working_selectors
    
    async def _test_selector(self, selector: str, dom_context: Dict[str, Any]) -> bool:
        """Test if a selector works in the current DOM context."""
        # This would integrate with actual DOM testing
        # For now, return basic validation
        
        # Basic syntax validation
        if not selector or len(selector) < 1:
            return False
        
        # Avoid obviously broken selectors
        if selector.count('[') != selector.count(']'):
            return False
        if selector.count('(') != selector.count(')'):
            return False
        
        # Pseudo-selector conversion would happen here
        # For now, assume most selectors work
        return True
    
    def update_selector_performance(self, selector: str, success: bool, response_time: float):
        """Update performance tracking for a selector."""
        if success:
            # Boost successful selectors
            boost = min(0.2, 1.0 / response_time) if response_time > 0 else 0.1
            self._selector_performance[selector] = self._selector_performance.get(selector, 0) + boost
        else:
            # Penalize failed selectors
            self._selector_performance[selector] = max(0, self._selector_performance.get(selector, 0) - 0.1)
    
    async def _store_selector_chain(
        self, 
        chain: SelectorChain, 
        element_data: Dict[str, Any]
    ):
        """Store selector chain for future use."""
        try:
            # Generate element fingerprint
            fingerprint = self._generate_element_fingerprint(element_data)
            chain.element_fingerprint = fingerprint
            chain.created_at = datetime.now().isoformat()
            
            # Store in memory cache
            self._stored_chains[fingerprint] = chain
            
            # Store in database
            await self._store_chain_in_database(chain)
            
            logger.info(f"Stored selector chain for element {fingerprint}")
            
        except Exception as e:
            logger.error(f"Failed to store selector chain: {e}")
    
    def _generate_element_fingerprint(self, element_data: Dict[str, Any]) -> str:
        """Generate unique fingerprint for element."""
        # Combine key identifying features
        fingerprint_data = {
            'tag_name': element_data.get('tag_name', ''),
            'id': element_data.get('id', ''),
            'classes': sorted(element_data.get('classes', [])),
            'stable_attributes': self._extract_stable_attributes(
                element_data.get('attributes', {})
            ),
            'text_content': element_data.get('text_content', '')[:50],  # First 50 chars
            'bbox_size': self._normalize_bbox(element_data.get('bbox', {}))
        }
        
        # Create hash
        fingerprint_str = json.dumps(fingerprint_data, sort_keys=True)
        return hashlib.md5(fingerprint_str.encode()).hexdigest()
    
    def _extract_stable_attributes(self, attributes: Dict[str, Any]) -> Dict[str, Any]:
        """Extract stable attributes for fingerprinting."""
        stable_attrs = ['data-testid', 'data-cy', 'data-test', 'role', 'aria-label', 
                       'name', 'type', 'for', 'alt', 'title']
        
        return {k: v for k, v in attributes.items() if k in stable_attrs}
    
    def _normalize_bbox(self, bbox: Dict[str, Any]) -> Dict[str, int]:
        """Normalize bounding box to size categories."""
        if not bbox:
            return {'width_cat': 0, 'height_cat': 0}
        
        width = bbox.get('width', 0)
        height = bbox.get('height', 0)
        
        # Categorize sizes (small, medium, large)
        width_cat = 0 if width < 50 else (1 if width < 200 else 2)
        height_cat = 0 if height < 30 else (1 if height < 100 else 2)
        
        return {'width_cat': width_cat, 'height_cat': height_cat}
    
    async def _store_chain_in_database(self, chain: SelectorChain):
        """Store selector chain in database."""
        await self._init_database()
        
        async with aiosqlite.connect(self.config.database_path) as db:
            await db.execute(
                """
                INSERT OR REPLACE INTO selector_chains
                (fingerprint, primary_selector, fallback_selectors, context_selectors,
                 visual_selectors, position_selectors, confidence_score, created_at, last_verified)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    chain.element_fingerprint,
                    chain.primary_selector,
                    json.dumps(chain.fallback_selectors),
                    json.dumps(chain.context_selectors),
                    json.dumps(chain.visual_selectors),
                    json.dumps(chain.position_selectors),
                    chain.confidence_score,
                    chain.created_at,
                    chain.last_verified
                )
            )
            await db.commit()
    
    async def _init_database(self):
        """Initialize the SQLite database for storing selector chains."""
        db_path = Path(self.config.database_path)
        db_path.parent.mkdir(parents=True, exist_ok=True)
        
        async with aiosqlite.connect(self.config.database_path) as db:
            await db.execute(
                """
                CREATE TABLE IF NOT EXISTS selector_chains (
                    fingerprint TEXT PRIMARY KEY,
                    primary_selector TEXT NOT NULL,
                    fallback_selectors TEXT NOT NULL,
                    context_selectors TEXT NOT NULL,
                    visual_selectors TEXT NOT NULL,
                    position_selectors TEXT NOT NULL,
                    confidence_score REAL NOT NULL,
                    created_at TEXT NOT NULL,
                    last_verified TEXT,
                    success_rate REAL DEFAULT 1.0,
                    usage_count INTEGER DEFAULT 0
                )
                """
            )
            
            await db.execute(
                """
                CREATE INDEX IF NOT EXISTS idx_selector_chains_created 
                ON selector_chains(created_at)
                """
            )
            
            await db.commit()


class SelectorGenerationError(Exception):
    """Exception raised when selector generation fails."""
    pass


class SelectorStorageError(Exception):
    """Exception raised when selector storage operations fail."""
    pass