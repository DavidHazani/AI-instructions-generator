# GitHub Comments AI Analyzer

A powerful Python tool that fetches PR comments from GitHub repositories and uses AI to extract actionable coding rules and best practices from them.

## 🌟 Features

- 📥 **Fetch PR Comments**: Extract comments from specific users across GitHub repositories
- 🤖 **AI-Powered Analysis**: Generate coding guidelines using OpenAI GPT or Anthropic Claude
- 📊 **Batch Processing**: Process multiple repositories and users efficiently (recommended)
- 📅 **Smart Filtering**: Fetch only recent PRs to optimize API usage
- 📝 **Multiple Outputs**: Generate both markdown instructions and JSON rules
- ⚡ **Async Performance**: Built with Python asyncio for speed
- 🔑 **Rate Limit Aware**: Automatically handles GitHub API rate limiting

## 🚀 Quick Start

### 1. Installation

```bash
git clone <repository-url>
cd gh-comments-fetcher
python -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

### 2. Setup Environment

```bash
cp .env.example .env
```

Edit `.env` with your tokens:
```bash
GITHUB_TOKEN=your_github_personal_access_token_here
AI_PROVIDER=openai
OPENAI_API_KEY=your_openai_api_key_here
```

### 3. Run Batch Processing (Recommended)

```bash
cp config.example.json config.json
# Edit config.json with your repositories and users
python batch.py config.json
```

## 📋 Configuration

### GitHub Token Setup

1. Go to [GitHub Settings > Personal Access Tokens](https://github.com/settings/tokens)
2. Generate a token with these scopes:
   - `repo` (for private repositories)
   - `public_repo` (for public repositories)

### Batch Configuration

Edit `config.json` to specify repositories and users:

```json
{
  "repositories": [
    {
      "owner": "microsoft",
      "repo": "vscode",
      "users": ["username1", "username2"],
      "outputDir": "./comments/vscode",
      "daysLimit": 30,
      "enableAI": true
    }
  ],
  "settings": {
    "defaultOutputDir": "./comments",
    "delayBetweenRequests": 100,
    "daysLimit": null,
    "enableAI": true
  }
}
```

### AI Configuration

The tool supports multiple AI providers:

**OpenAI (Recommended)**:
```bash
AI_PROVIDER=openai
OPENAI_API_KEY=your_openai_api_key_here
OPENAI_MODEL=gpt-4o  # Options: gpt-4o, gpt-4-turbo, gpt-4, gpt-3.5-turbo
```

**Anthropic**:
```bash
AI_PROVIDER=anthropic
ANTHROPIC_API_KEY=your_anthropic_api_key_here
```

Install the respective AI provider:
```bash
# For OpenAI
pip install openai>=1.0.0

# For Anthropic  
pip install anthropic>=0.7.0
```

## 💻 Usage Options

### Batch Processing (Recommended)

Process multiple repositories efficiently:

```bash
python batch.py config.json
```

### Interactive Mode

For quick single-repository analysis:

```bash
python main.py
```

### CLI Commands

For advanced users:

```bash
# Fetch comments with AI analysis
python src/cli.py fetch --owner microsoft --repo vscode --user username --days 30

# Run AI analysis on existing comments
python src/cli.py ai-analyze --dir ./comments/username/microsoft_vscode

# Basic comment analysis without AI
python src/cli.py analyze --dir ./comments/username/microsoft_vscode
```

## 📁 Output Structure

The tool generates:

```
comments/
├── username/
│   └── repo-owner_repo-name/
│       ├── pr_123_review_comment_456.json
│       └── pr_124_issue_comment_789.json
└── _ai-rules/
    ├── instructions.md          # Human-readable coding guidelines
    └── rules.json              # Machine-readable rules
```

### AI-Generated Instructions

The `instructions.md` file contains:
- ✅ Actionable coding rules categorized by type (security, performance, style)
- 📊 Priority levels and confidence scores
- 💡 Examples of good vs bad practices
- 🔢 Frequency of rule occurrence in comments

## 🛠 Environment Variables

| Variable | Required | Description |
|----------|----------|-------------|
| `GITHUB_TOKEN` | ✅ | GitHub personal access token |
| `AI_PROVIDER` | ❌ | AI provider: `openai` or `anthropic` (default: `openai`) |
| `OPENAI_API_KEY` | ❌ | OpenAI API key (required for OpenAI) |
| `OPENAI_MODEL` | ❌ | OpenAI model (default: `gpt-4o`) |
| `ANTHROPIC_API_KEY` | ❌ | Anthropic API key (required for Claude) |

## 🔧 Advanced Features

### Date Filtering

Optimize API usage by fetching only recent PRs:

```bash
# Last 30 days only
python src/cli.py fetch --owner microsoft --repo vscode --user username --days 30
```

### Custom Output Directory

```bash
python src/cli.py ai-analyze --dir ./comments/data --output-dir ./my-rules
```

## 📊 Best Practices

1. **Start with batch processing** for multiple repositories
2. **Use date filtering** (`daysLimit: 30`) to reduce API calls
3. **Enable AI analysis** for actionable insights
4. **Use gpt-4o model** for best code analysis quality
5. **Process smaller repositories first** to test setup

## 🔍 Troubleshooting

### Common Issues

- **Rate limiting**: Use date filters and delays between requests
- **Token permissions**: Ensure token has `repo` scope for private repos
- **AI analysis fails**: Check API keys and internet connection
- **No comments found**: Verify user has comments in specified repositories

### Getting Help

```bash
python src/cli.py --help
python src/cli.py fetch --help
python src/cli.py ai-analyze --help
```

## 📄 Requirements

- Python 3.7+
- GitHub personal access token
- OpenAI or Anthropic API key (optional, for AI features)

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Submit a pull request

## 📜 License

MIT License - see LICENSE file for details

