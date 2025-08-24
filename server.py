#!/usr/bin/env python3
"""Advanced Browser MCP Server.

This is the main entry point for the Advanced Browser MCP server that provides
AI-powered visual intelligence capabilities for browser automation and testing.
"""

import asyncio
import logging
from contextlib import asynccontextmanager
from typing import Any, Sequence
import sys
from pathlib import Path

# Add src to path for imports
sys.path.insert(0, str(Path(__file__).parent / "src"))

from mcp.server import Server
from mcp.server.models import InitializationOptions
from mcp.server.stdio import stdio_server
from mcp.types import (
    CallToolRequest,
    CallToolResult,
    ListToolsRequest,
    ListToolsResult,
    Tool,
    TextContent,
    ImageContent,
    EmbeddedResource,
)

# Import our visual intelligence modules
from visual.comparator import ScreenshotComparator, ComparisonConfig
from visual.layout_shift import LayoutShiftDetector, LayoutShiftConfig
from visual.element_recognition import ElementRecognizer, RecognitionConfig
from visual.baseline_management import BaselineManager, BaselineConfig
from visual.dynamic_selectors import DynamicSelectorGenerator, GenerationConfig

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("advanced-browser-mcp")

# Global instances (will be initialized in server setup)
screenshot_comparator = None
layout_shift_detector = None
element_recognizer = None
baseline_manager = None
selector_generator = None


async def setup_components():
    """Initialize all AI visual intelligence components."""
    global screenshot_comparator, layout_shift_detector, element_recognizer
    global baseline_manager, selector_generator
    
    # Initialize components with default configurations
    screenshot_comparator = ScreenshotComparator(ComparisonConfig())
    layout_shift_detector = LayoutShiftDetector(LayoutShiftConfig())
    element_recognizer = ElementRecognizer(RecognitionConfig())
    
    # Initialize baseline manager with local storage
    baseline_config = BaselineConfig(
        storage_path="./baselines",
        database_path="./baselines/metadata.db",
        auto_update_enabled=True,
        learning_enabled=True
    )
    baseline_manager = BaselineManager(baseline_config)
    await baseline_manager.initialize()
    
    # Initialize selector generator with storage
    selector_config = GenerationConfig(
        enable_storage=True,
        storage_path="./selector_chains",
        database_path="./selector_chains/chains.db"
    )
    selector_generator = DynamicSelectorGenerator(selector_config)
    await selector_generator.initialize_storage()
    
    logger.info("All AI visual intelligence components initialized successfully")


# Create the server instance
server = Server("advanced-browser-mcp")


@server.list_tools()
async def handle_list_tools() -> list[Tool]:
    """List available tools for AI-powered visual intelligence."""
    return [
        Tool(
            name="compare_screenshots",
            description="Compare two screenshots using AI-powered visual analysis with SSIM, perceptual hashing, and noise filtering",
            inputSchema={
                "type": "object",
                "properties": {
                    "baseline_image": {
                        "type": "string",
                        "description": "Base64 encoded baseline screenshot"
                    },
                    "current_image": {
                        "type": "string",
                        "description": "Base64 encoded current screenshot"
                    },
                    "config": {
                        "type": "object",
                        "description": "Optional comparison configuration",
                        "properties": {
                            "noise_threshold": {"type": "number", "default": 0.1},
                            "similarity_threshold": {"type": "number", "default": 0.95}
                        }
                    }
                },
                "required": ["baseline_image", "current_image"]
            }
        ),
        Tool(
            name="detect_layout_shifts",
            description="Detect layout shifts between two screenshots using Core Web Vitals CLS measurement",
            inputSchema={
                "type": "object",
                "properties": {
                    "before_image": {
                        "type": "string",
                        "description": "Base64 encoded before screenshot"
                    },
                    "after_image": {
                        "type": "string",
                        "description": "Base64 encoded after screenshot"
                    },
                    "viewport_size": {
                        "type": "object",
                        "properties": {
                            "width": {"type": "number"},
                            "height": {"type": "number"}
                        },
                        "required": ["width", "height"]
                    }
                },
                "required": ["before_image", "after_image", "viewport_size"]
            }
        ),
        Tool(
            name="recognize_elements",
            description="Recognize UI elements in screenshots using computer vision and AI classification",
            inputSchema={
                "type": "object",
                "properties": {
                    "image": {
                        "type": "string",
                        "description": "Base64 encoded screenshot"
                    },
                    "config": {
                        "type": "object",
                        "description": "Optional recognition configuration",
                        "properties": {
                            "confidence_threshold": {"type": "number", "default": 0.7},
                            "max_elements": {"type": "number", "default": 50}
                        }
                    }
                },
                "required": ["image"]
            }
        ),
        Tool(
            name="generate_selectors",
            description="Generate smart CSS selector chains with fallbacks using AI-powered element analysis",
            inputSchema={
                "type": "object",
                "properties": {
                    "element_data": {
                        "type": "object",
                        "properties": {
                            "tag_name": {"type": "string"},
                            "id": {"type": "string"},
                            "classes": {"type": "array", "items": {"type": "string"}},
                            "attributes": {"type": "object"},
                            "text_content": {"type": "string"},
                            "bbox": {
                                "type": "object",
                                "properties": {
                                    "x": {"type": "number"},
                                    "y": {"type": "number"},
                                    "width": {"type": "number"},
                                    "height": {"type": "number"}
                                }
                            }
                        },
                        "required": ["tag_name"]
                    },
                    "dom_context": {
                        "type": "object",
                        "description": "Optional DOM context for better selector generation"
                    }
                },
                "required": ["element_data"]
            }
        ),
        Tool(
            name="manage_baseline",
            description="Store and manage visual baselines with AI-powered drift detection and adaptation",
            inputSchema={
                "type": "object",
                "properties": {
                    "action": {
                        "type": "string",
                        "enum": ["store", "compare", "health_check"],
                        "description": "Action to perform"
                    },
                    "name": {
                        "type": "string",
                        "description": "Baseline name for store/compare actions"
                    },
                    "image": {
                        "type": "string",
                        "description": "Base64 encoded screenshot (required for store/compare)"
                    },
                    "metadata": {
                        "type": "object",
                        "description": "Optional metadata for baseline storage"
                    },
                    "baseline_id": {
                        "type": "string",
                        "description": "Baseline ID for health check"
                    }
                },
                "required": ["action"]
            }
        )
    ]


@server.call_tool()
async def handle_call_tool(name: str, arguments: dict | None) -> list[TextContent | ImageContent | EmbeddedResource]:
    """Handle tool calls for AI visual intelligence operations."""
    if not arguments:
        arguments = {}
    
    try:
        if name == "compare_screenshots":
            return await handle_compare_screenshots(arguments)
        elif name == "detect_layout_shifts":
            return await handle_detect_layout_shifts(arguments)
        elif name == "recognize_elements":
            return await handle_recognize_elements(arguments)
        elif name == "generate_selectors":
            return await handle_generate_selectors(arguments)
        elif name == "manage_baseline":
            return await handle_manage_baseline(arguments)
        else:
            raise ValueError(f"Unknown tool: {name}")
            
    except Exception as e:
        logger.error(f"Tool '{name}' failed: {e}")
        return [TextContent(type="text", text=f"Error: {str(e)}")]


async def handle_compare_screenshots(arguments: dict) -> list[TextContent]:
    """Handle screenshot comparison requests."""
    import base64
    
    # Decode base64 images
    baseline_data = base64.b64decode(arguments["baseline_image"])
    current_data = base64.b64decode(arguments["current_image"])
    
    # Perform comparison
    result = await screenshot_comparator.compare_screenshots(baseline_data, current_data)
    
    # Format response
    response = {
        "similarity_score": result.similarity_score,
        "ssim_score": result.ssim_score,
        "mse_score": result.mse_score,
        "hash_difference": result.hash_difference,
        "has_significant_changes": result.has_significant_changes,
        "change_regions": result.change_regions,
        "analysis_time_ms": result.analysis_time_ms,
        "confidence_score": result.confidence_score
    }
    
    return [TextContent(type="text", text=f"Screenshot comparison completed:\\n{response}")]


async def handle_detect_layout_shifts(arguments: dict) -> list[TextContent]:
    """Handle layout shift detection requests."""
    import base64
    
    # Decode base64 images
    before_data = base64.b64decode(arguments["before_image"])
    after_data = base64.b64decode(arguments["after_image"])
    viewport_size = arguments["viewport_size"]
    
    # Detect layout shifts
    result = await layout_shift_detector.detect_layout_shifts(
        before_data, after_data, viewport_size
    )
    
    # Format response
    response = {
        "cls_score": result.cls_score,
        "total_shift_elements": result.total_shift_elements,
        "shift_severity": result.shift_severity,
        "dominant_shift_direction": result.dominant_shift_direction,
        "has_layout_shifts": result.has_layout_shifts,
        "analysis_time_ms": result.analysis_time_ms
    }
    
    return [TextContent(type="text", text=f"Layout shift analysis completed:\\n{response}")]


async def handle_recognize_elements(arguments: dict) -> list[TextContent]:
    """Handle element recognition requests."""
    import base64
    
    # Decode base64 image
    image_data = base64.b64decode(arguments["image"])
    
    # Recognize elements
    result = await element_recognizer.recognize_elements(image_data)
    
    # Format response
    response = {
        "total_elements_found": result.total_elements_found,
        "classification_confidence": result.classification_confidence,
        "analysis_time_ms": result.analysis_time_ms,
        "elements": [
            {
                "id": elem.id,
                "bbox": elem.bbox,
                "classification": {
                    "element_type": elem.classification.element_type,
                    "confidence": elem.classification.confidence
                },
                "suggested_selector": elem.suggested_selector
            }
            for elem in result.elements[:10]  # Limit to first 10 elements
        ]
    }
    
    return [TextContent(type="text", text=f"Element recognition completed:\\n{response}")]


async def handle_generate_selectors(arguments: dict) -> list[TextContent]:
    """Handle selector generation requests."""
    element_data = arguments["element_data"]
    dom_context = arguments.get("dom_context")
    
    # Generate selector chain
    chain = await selector_generator.generate_selector_chain(element_data, dom_context)
    
    # Format response
    response = {
        "primary_selector": chain.primary_selector,
        "fallback_selectors": chain.fallback_selectors,
        "confidence_score": chain.confidence_score,
        "context_selectors": chain.context_selectors,
        "visual_selectors": chain.visual_selectors,
        "position_selectors": chain.position_selectors
    }
    
    return [TextContent(type="text", text=f"Selector generation completed:\\n{response}")]


async def handle_manage_baseline(arguments: dict) -> list[TextContent]:
    """Handle baseline management requests."""
    import base64
    
    action = arguments["action"]
    
    if action == "store":
        name = arguments["name"]
        image_data = base64.b64decode(arguments["image"])
        metadata = arguments.get("metadata", {})
        
        baseline_id = await baseline_manager.store_baseline(name, image_data, metadata)
        response = {"action": "store", "baseline_id": baseline_id, "name": name}
        
    elif action == "compare":
        name = arguments["name"]
        image_data = base64.b64decode(arguments["image"])
        
        comparison_result, drift_info = await baseline_manager.compare_with_baseline(name, image_data)
        
        response = {
            "action": "compare",
            "similarity_score": comparison_result.similarity_score,
            "has_drift": drift_info is not None,
            "drift_score": drift_info.drift_score if drift_info else 0.0,
            "recommended_action": drift_info.recommended_action if drift_info else "none"
        }
        
    elif action == "health_check":
        baseline_id = arguments["baseline_id"]
        health_report = await baseline_manager.get_baseline_health(baseline_id)
        response = {"action": "health_check", "health_report": health_report}
        
    else:
        raise ValueError(f"Unknown baseline action: {action}")
    
    return [TextContent(type="text", text=f"Baseline management completed:\\n{response}")]


async def main():
    """Main server entry point."""
    # Setup components
    await setup_components()
    
    # Start stdio server
    async with stdio_server() as (read_stream, write_stream):
        await server.run(
            read_stream,
            write_stream,
            InitializationOptions(
                server_name="advanced-browser-mcp",
                server_version="1.0.0",
                capabilities=server.get_capabilities(
                    notification_options=None,
                    experimental_capabilities={}
                )
            )
        )


if __name__ == "__main__":
    asyncio.run(main())