#!/bin/bash

echo "🚀 Initializing Advanced Browser MCP Git repository..."

# Initialize git repository
git init

# Add all files
git add .

# Create initial commit
git commit -m "feat: initial project structure and documentation

- Add comprehensive README with project overview
- Create detailed roadmap and todo list (CLAUDE.md)
- Set up GitHub templates and workflows
- Add development documentation and guidelines
- Configure project structure with proper Python packaging
- Include CI/CD pipeline configuration
- Add security and performance testing setup

🤖 Generated with Claude Code (https://claude.ai/code)

Co-Authored-By: Claude <noreply@anthropic.com>"

echo "✅ Git repository initialized!"
echo ""
echo "Next steps:"
echo "1. Create GitHub repository"
echo "2. git remote add origin https://github.com/yourusername/advanced-browser-mcp.git"
echo "3. git branch -M main"
echo "4. git push -u origin main"
echo ""
echo "📚 Don't forget to:"
echo "- Update README.md with your GitHub username"
echo "- Configure GitHub secrets for CI/CD"
echo "- Set up project boards and milestones"