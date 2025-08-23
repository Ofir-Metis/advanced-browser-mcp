# Contributing to Advanced Browser MCP

Thank you for your interest in contributing to Advanced Browser MCP! This guide will help you get started.

## 🎯 Ways to Contribute

- 🐛 **Bug Reports**: Help us identify and fix issues
- ✨ **Feature Requests**: Suggest new functionality
- 💻 **Code Contributions**: Submit fixes and new features
- 📚 **Documentation**: Improve docs and examples
- 🧪 **Testing**: Add tests and improve coverage
- 🎨 **Design**: UI/UX improvements and visual assets

## 🚀 Getting Started

### Prerequisites

- Python 3.9 or higher
- Node.js 16+
- Git
- Chrome/Chromium browser

### Development Setup

1. **Fork and Clone**
   ```bash
   git clone https://github.com/yourusername/advanced-browser-mcp.git
   cd advanced-browser-mcp
   ```

2. **Create Virtual Environment**
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

3. **Install Dependencies**
   ```bash
   pip install -r requirements.txt
   pip install -r requirements-dev.txt
   playwright install chromium
   ```

4. **Run Tests**
   ```bash
   pytest tests/ -v
   ```

5. **Start Development Server**
   ```bash
   python -m advanced_browser_mcp.server
   ```

## 📋 Development Workflow

### 1. Create a Branch

```bash
git checkout -b feature/your-feature-name
# or
git checkout -b fix/issue-number
```

### 2. Make Changes

- Follow the coding standards (see below)
- Add tests for new functionality
- Update documentation as needed
- Ensure all tests pass

### 3. Test Your Changes

```bash
# Run all tests
pytest

# Run specific test categories
pytest tests/unit/
pytest tests/integration/
pytest tests/e2e/

# Run with coverage
pytest --cov=src --cov-report=html

# Run linting
flake8 src/ tests/
mypy src/

# Run security checks
bandit -r src/
safety check
```

### 4. Commit Changes

We use [Conventional Commits](https://www.conventionalcommits.org/):

```bash
git add .
git commit -m "feat: add visual regression detection"
# or
git commit -m "fix: resolve memory leak in DOM monitoring"
# or  
git commit -m "docs: update API documentation"
```

**Commit Types:**
- `feat`: New features
- `fix`: Bug fixes
- `docs`: Documentation changes
- `test`: Test additions/changes
- `refactor`: Code refactoring
- `perf`: Performance improvements
- `ci`: CI/CD changes
- `chore`: Maintenance tasks

### 5. Push and Create PR

```bash
git push origin feature/your-feature-name
```

Then create a Pull Request on GitHub.

## 🎨 Coding Standards

### Python Style Guide

We follow [PEP 8](https://pep8.org/) with some modifications:

- **Line Length**: 88 characters (Black formatter default)
- **Imports**: Use `isort` for import organization
- **Type Hints**: Required for all public functions
- **Docstrings**: Google style docstrings

### Example Code Style

```python
from typing import List, Optional, Dict, Any
import asyncio
import logging

logger = logging.getLogger(__name__)


class VisualAnalyzer:
    """Analyzes visual changes in web pages.
    
    This class provides methods for detecting visual regressions,
    layout shifts, and other visual anomalies.
    
    Args:
        config: Configuration dictionary for the analyzer
        threshold: Similarity threshold for comparisons (default: 0.95)
    """
    
    def __init__(self, config: Dict[str, Any], threshold: float = 0.95) -> None:
        self.config = config
        self.threshold = threshold
        self._initialized = False
    
    async def analyze_screenshot(
        self, 
        current: bytes, 
        baseline: bytes,
        mask_areas: Optional[List[Dict[str, int]]] = None
    ) -> Dict[str, Any]:
        """Analyze differences between two screenshots.
        
        Args:
            current: Current screenshot bytes
            baseline: Baseline screenshot bytes  
            mask_areas: Areas to ignore during comparison
            
        Returns:
            Dictionary containing analysis results with similarity score,
            differences found, and recommendations.
            
        Raises:
            ValueError: If screenshots are invalid or incompatible
            AnalysisError: If analysis fails
        """
        if not self._initialized:
            await self._initialize()
        
        try:
            # Analysis logic here
            result = await self._perform_analysis(current, baseline, mask_areas)
            logger.info(f"Analysis completed with similarity: {result['similarity']}")
            return result
        except Exception as e:
            logger.error(f"Analysis failed: {e}")
            raise AnalysisError(f"Screenshot analysis failed: {e}") from e
```

### JavaScript/TypeScript Style

For client-side code:

- Use TypeScript when possible
- Follow Prettier formatting
- Use ESLint configuration provided
- Prefer async/await over promises
- Use proper error handling

## 🧪 Testing Guidelines

### Test Structure

```
tests/
├── unit/           # Unit tests
├── integration/    # Integration tests  
├── e2e/           # End-to-end tests
├── performance/   # Performance benchmarks
├── fixtures/      # Test data and fixtures
└── conftest.py    # Pytest configuration
```

### Writing Tests

```python
import pytest
from unittest.mock import AsyncMock, patch
from advanced_browser_mcp.visual import VisualAnalyzer


class TestVisualAnalyzer:
    """Test suite for VisualAnalyzer class."""
    
    @pytest.fixture
    async def analyzer(self):
        """Create analyzer instance for testing."""
        config = {"threshold": 0.95}
        analyzer = VisualAnalyzer(config)
        yield analyzer
        await analyzer.cleanup()
    
    @pytest.mark.asyncio
    async def test_analyze_screenshot_success(self, analyzer):
        """Test successful screenshot analysis."""
        # Arrange
        current = b"mock_current_image"
        baseline = b"mock_baseline_image"
        expected_result = {"similarity": 0.98, "differences": []}
        
        # Act
        result = await analyzer.analyze_screenshot(current, baseline)
        
        # Assert
        assert result["similarity"] > 0.95
        assert isinstance(result["differences"], list)
    
    @pytest.mark.asyncio
    async def test_analyze_screenshot_with_differences(self, analyzer):
        """Test analysis when differences are found."""
        # Test implementation
        pass
    
    @pytest.mark.asyncio 
    async def test_analyze_screenshot_invalid_input(self, analyzer):
        """Test analysis with invalid input."""
        with pytest.raises(ValueError):
            await analyzer.analyze_screenshot(b"", b"invalid")
```

### Test Categories

1. **Unit Tests**: Test individual functions/methods
2. **Integration Tests**: Test component interactions
3. **E2E Tests**: Test complete user workflows
4. **Performance Tests**: Benchmark critical operations

## 📚 Documentation

### Code Documentation

- All public classes and methods must have docstrings
- Use Google style docstrings
- Include examples for complex functionality
- Document parameters, returns, and exceptions

### User Documentation

- Update relevant documentation in `docs/`
- Add examples to demonstrate new features
- Update API reference for new endpoints
- Include migration guides for breaking changes

## 🐛 Bug Reports

When reporting bugs, include:

1. **Description**: Clear description of the issue
2. **Reproduction Steps**: Exact steps to reproduce
3. **Expected vs Actual**: What should happen vs what does happen
4. **Environment**: OS, Python version, browser version
5. **Logs**: Relevant error messages and logs
6. **Screenshots**: If applicable

Use the bug report template in GitHub Issues.

## ✨ Feature Requests

When requesting features, include:

1. **Problem**: What problem does this solve?
2. **Solution**: Proposed solution
3. **Alternatives**: Alternative approaches considered
4. **Use Cases**: How would this be used?
5. **Examples**: Mockups, code examples, or references

Use the feature request template in GitHub Issues.

## 📊 Performance Considerations

### Performance Guidelines

- Profile code changes that might impact performance
- Include benchmarks for new features
- Consider memory usage implications
- Test with realistic data sizes
- Document performance characteristics

### Benchmarking

```python
import pytest
from advanced_browser_mcp.performance import measure_time


@pytest.mark.benchmark
def test_visual_analysis_performance(benchmark):
    """Benchmark visual analysis performance."""
    def run_analysis():
        # Your analysis code here
        return analyze_large_screenshot()
    
    result = benchmark(run_analysis)
    assert result is not None
```

## 🔒 Security Guidelines

### Security Best Practices

- Never commit secrets or credentials
- Validate all inputs
- Use parameterized queries
- Follow OWASP guidelines
- Regular dependency updates

### Security Review

Security-sensitive changes require additional review:

- Authentication/authorization changes
- Input validation modifications
- Network communication changes
- File system access changes
- Dependency updates

## 📦 Release Process

### Version Numbering

We use [Semantic Versioning](https://semver.org/):

- `MAJOR.MINOR.PATCH`
- Major: Breaking changes
- Minor: New features (backward compatible)
- Patch: Bug fixes (backward compatible)

### Release Checklist

- [ ] All tests pass
- [ ] Documentation updated
- [ ] Changelog updated
- [ ] Version number bumped
- [ ] Performance benchmarks run
- [ ] Security scan completed

## 🤝 Community Guidelines

### Code of Conduct

We follow the [Contributor Covenant](https://www.contributor-covenant.org/):

- Be respectful and inclusive
- Welcome newcomers
- Focus on constructive feedback
- Respect different viewpoints
- Report inappropriate behavior

### Communication

- **Issues**: Bug reports and feature requests
- **Discussions**: Questions and general discussion
- **Discord**: Real-time chat (link in README)
- **Email**: security@yourproject.com for security issues

## 🎖️ Recognition

Contributors are recognized in:

- GitHub contributors list
- Release notes for significant contributions
- `CONTRIBUTORS.md` file
- Special recognition for major features

## 📞 Getting Help

Need help contributing?

- Check existing issues and discussions
- Join our Discord community
- Read the documentation
- Ask questions in GitHub Discussions

## 📄 License

By contributing, you agree that your contributions will be licensed under the same license as the project (MIT License).

---

Thank you for contributing to Advanced Browser MCP! Your contributions help make web testing better for everyone. 🚀