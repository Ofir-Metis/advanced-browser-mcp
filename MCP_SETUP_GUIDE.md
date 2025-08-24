# Advanced Browser MCP Setup Guide

This guide explains how to set up the Advanced Browser MCP server so that Claude Code can access all the AI-powered visual intelligence capabilities locally.

## 🎯 What This MCP Provides

The Advanced Browser MCP provides Claude Code with access to:

- **AI-powered screenshot comparison** with SSIM, perceptual hashing, and noise filtering
- **Layout shift detection** with Core Web Vitals CLS measurement
- **Computer vision element recognition** with AI classification
- **Dynamic CSS selector generation** with smart fallback chains
- **Self-healing baseline management** with drift detection and adaptation

## 📋 Prerequisites

1. **Python 3.8+** installed and accessible from command line
2. **Claude Code** installed and configured
3. This project cloned/downloaded to your local machine

## 🛠️ Setup Instructions

### Step 1: Install Dependencies

```bash
cd "C:\Users\Ofir\OneDrive\Documents\Advanced-Browser-MCP"
python -m pip install -r requirements.txt
python -m pip install mcp
```

### Step 2: Verify Installation

Test that all components work:

```bash
python phase_1_validation_simple.py
```

You should see:
```
PHASE 1 STATUS: OPERATIONAL
Components: 5/5 fully operational
Tests: 25/25 passed
Success Rate: 100.0%
```

### Step 3: Configure Claude Code

The `.mcp.json` file has already been created in this project directory. It contains:

```json
{
  "mcpServers": {
    "advanced-browser-mcp": {
      "command": "python",
      "args": ["server.py"],
      "cwd": "C:\\Users\\Ofir\\OneDrive\\Documents\\Advanced-Browser-MCP",
      "env": {
        "PYTHONPATH": "C:\\Users\\Ofir\\OneDrive\\Documents\\Advanced-Browser-MCP\\src"
      }
    }
  }
}
```

### Step 4: Start Using in Claude Code

Once configured, Claude Code will automatically detect and connect to the MCP server. You can then use commands like:

```
Compare these two screenshots for visual differences
Detect layout shifts in my website
Generate CSS selectors for this UI element
Create a visual baseline for this page
Check the health of my visual baselines
```

## 🔧 Available Tools

### 1. **compare_screenshots**
Compare two screenshots using AI-powered visual analysis.

**Parameters:**
- `baseline_image` (required): Base64 encoded baseline screenshot
- `current_image` (required): Base64 encoded current screenshot  
- `config` (optional): Configuration with noise/similarity thresholds

**Returns:**
- Similarity score, SSIM score, MSE score
- Hash difference and change regions
- Significance analysis and confidence score

### 2. **detect_layout_shifts**
Detect layout shifts using Core Web Vitals CLS measurement.

**Parameters:**
- `before_image` (required): Base64 encoded before screenshot
- `after_image` (required): Base64 encoded after screenshot
- `viewport_size` (required): Object with width/height

**Returns:**
- CLS score and shift severity classification
- Element displacement tracking
- Shift direction analysis

### 3. **recognize_elements** 
Recognize UI elements using computer vision and AI.

**Parameters:**
- `image` (required): Base64 encoded screenshot
- `config` (optional): Configuration with confidence threshold

**Returns:**
- Detected elements with bounding boxes
- AI classification (button, input, text, etc.)
- Suggested CSS selectors

### 4. **generate_selectors**
Generate smart CSS selector chains with fallbacks.

**Parameters:**
- `element_data` (required): Element information (tag, id, classes, attributes, etc.)
- `dom_context` (optional): DOM context for better generation

**Returns:**
- Primary selector and fallback chains
- Context-aware and visual selectors
- Confidence scoring

### 5. **manage_baseline**
Store and manage visual baselines with AI-powered analysis.

**Parameters:**
- `action` (required): "store", "compare", or "health_check"
- `name` (required for store/compare): Baseline name
- `image` (required for store/compare): Base64 encoded screenshot
- `metadata` (optional): Additional metadata
- `baseline_id` (required for health_check): Baseline identifier

**Returns:**
- Storage confirmation or comparison results
- Drift detection and recommended actions
- Health metrics and recommendations

## 🎮 Usage Examples

### Example 1: Screenshot Comparison
```python
# Claude Code will handle the base64 encoding automatically
result = compare_screenshots(
    baseline_image="path/to/baseline.png",
    current_image="path/to/current.png"
)
```

### Example 2: Element Recognition
```python
elements = recognize_elements(
    image="path/to/screenshot.png",
    config={"confidence_threshold": 0.8}
)
```

### Example 3: Baseline Management
```python
# Store a baseline
baseline_id = manage_baseline(
    action="store",
    name="homepage_v1",
    image="path/to/homepage.png",
    metadata={"version": "1.0", "environment": "production"}
)

# Compare against baseline
comparison = manage_baseline(
    action="compare", 
    name="homepage_v1",
    image="path/to/current_homepage.png"
)
```

## 🚨 Troubleshooting

### Issue: "Module not found" errors
**Solution:** Ensure PYTHONPATH is set correctly in `.mcp.json` and all dependencies are installed.

### Issue: Server won't start
**Solution:** Check that Python path in `.mcp.json` matches your Python installation location.

### Issue: Image processing errors
**Solution:** Ensure OpenCV, PIL, and scikit-image are properly installed:
```bash
python -m pip install opencv-python pillow scikit-image
```

### Issue: Database errors
**Solution:** Make sure the directories exist and are writable:
```bash
mkdir baselines
mkdir selector_chains
```

## 📊 Performance Notes

- **Screenshot comparison**: ~1-2 seconds for typical web screenshots
- **Layout shift detection**: ~3-5 seconds with element tracking  
- **Element recognition**: ~5-10 seconds depending on image complexity
- **Selector generation**: Near-instantaneous (<100ms)
- **Baseline management**: ~2-5 seconds including database operations

## 🔄 Server Management

The MCP server runs automatically when Claude Code needs it and shuts down when idle. Data is persisted in:

- **Baselines**: `./baselines/` directory + SQLite database
- **Selector chains**: `./selector_chains/` directory + SQLite database
- **Logs**: Console output (can be redirected to file)

## 🎉 Ready to Use!

Your Advanced Browser MCP is now configured and ready to provide AI-powered visual intelligence capabilities to Claude Code. All Phase 1 features are fully operational and tested.

For more advanced configuration options or troubleshooting, refer to the project's technical documentation in `CLAUDE.md`.