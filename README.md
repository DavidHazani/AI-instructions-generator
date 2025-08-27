# GitHub Comments Fetcher

A comprehensive Python application to fetch all PR comments from specific users in GitHub repositories and store them as JSON files locally.

## Features

- 🔍 Fetch PR comments from specific users in repositories
- 💾 Store comments as individual JSON files organized by user and repository
- 🔑 Support for GitHub personal access tokens
- 📄 Pagination support for large repositories with many PRs
- ⚡ Rate limiting awareness and monitoring
- 📅 Date filtering - fetch comments only from PRs created in the last N days
- 🔍 Search functionality for saved comments
- 📊 Analysis and reporting of fetched comments
- 🚀 CLI interface for advanced operations
- 📦 Batch processing for multiple repositories
- 📤 Export to consolidated JSON files
- 🐍 Async Python implementation for better performance

## Requirements

- Python 3.7 or higher
- GitHub personal access token

## Installation

1. Clone the repository:
   ```bash
   git clone <repository-url>
   cd gh-comments-fetcher
   ```

2. Create a virtual environment using virtualenv:
   ```bash
   # Install virtualenv if you haven't already
   pip install virtualenv

   # Create a virtual environment
   virtualenv .venv

   # Activate the virtual environment
   # On macOS/Linux:
   source .venv/bin/activate
   # On Windows:
   # .venv\Scripts\activate
   ```

3. Install Python dependencies:
   ```bash
   pip install -r requirements.txt
   ```

## Setup

### GitHub Token

You need a GitHub personal access token with appropriate permissions:

1. Go to [GitHub Settings > Personal Access Tokens](https://github.com/settings/tokens)
2. Generate a new token with the following scopes:
   - `repo` (for private repositories)
   - `public_repo` (for public repositories)
   - `read:org` (if fetching from organization repositories)

3. Add the token to your `.env` file:
   ```
   GITHUB_TOKEN=your_github_personal_access_token_here
   ```

## Usage

### Interactive Mode

Run the main application interactively:

```bash
python main.py
```

This will prompt you for:
- Repository owner (e.g., "microsoft")
- Repository name (e.g., "vscode")
- Username whose comments to fetch
- Output directory (optional)
- Date filtering (optional) - only fetch from PRs created in the last N days

### CLI Mode

Use the command-line interface for more advanced operations:

#### Fetch Comments
```bash
python src/cli.py fetch --owner microsoft --repo vscode --user username --output-dir ./my-comments
```

#### Fetch Comments with Date Filter
```bash
# Only fetch comments from PRs created in the last 30 days
python src/cli.py fetch --owner microsoft --repo vscode --user username --days 30

# Only fetch comments from PRs created in the last 7 days
python src/cli.py fetch --owner microsoft --repo vscode --user username --days 7 --output-dir ./recent-comments
```

#### Analyze Saved Comments
```bash
python src/cli.py analyze --dir ./comments/username/microsoft_vscode
```

#### AI-Powered Rule Extraction
```bash
# Extract coding rules using AI analysis
python src/cli.py ai-analyze --dir ./comments/username/microsoft_vscode

# Specify custom output directory
python src/cli.py ai-analyze --dir ./comments/username/microsoft_vscode --output-dir ./my-rules
```

#### Search Comments
```bash
python src/cli.py search --dir ./comments/username/microsoft_vscode --keyword "bug" --limit 5
```

#### Export to Single File
```bash
python src/cli.py export --dir ./comments/username/microsoft_vscode --output ./export.json
```

#### Validate GitHub Token
```bash
python src/cli.py validate-token --token your_token_here
```

#### Test Repository Access
```bash
python src/cli.py test-repo --owner microsoft --repo vscode
```

#### Show Date Filter Presets
```bash
python src/cli.py presets
```

### Batch Processing

For processing multiple repositories and users, create a configuration file:

1. Copy the example configuration:
   ```bash
   cp config.example.json config.json
   ```

2. Edit `config.json` with your repositories and users:
   ```json
   {
     "repositories": [
       {
         "owner": "microsoft",
         "repo": "vscode",
         "users": ["username1", "username2"],
         "outputDir": "./comments/vscode",
         "daysLimit": 30
       }
     ],
     "settings": {
       "defaultOutputDir": "./comments",
       "delayBetweenRequests": 100,
       "daysLimit": null
     }
   }
   ```

   Configuration options:
   - `daysLimit`: Only fetch comments from PRs created in the last N days (optional)
   - Set `daysLimit` at repository level to override global setting
   - Set to `null` or omit to fetch from all PRs regardless of creation date

3. Run batch processing:
   ```bash
   python batch.py config.json
   ```

## Output Structure

Comments are stored in the following structure:
```
comments/
├── {username}/
│   ├── {repo-owner}_{repo-name}/
│   │   ├── pr_{pr_number}_review_comment_{comment_id}.json
│   │   ├── pr_{pr_number}_issue_comment_{comment_id}.json
│   │   └── ...
│   └── ...
└── ...
```

### Comment File Format

Each JSON file contains:
```json
{
  "id": 123456789,
  "body": "Comment text...",
  "user": {
    "login": "username",
    "id": 12345
  },
  "created_at": "2023-01-01T12:00:00Z",
  "updated_at": "2023-01-01T12:00:00Z",
  "html_url": "https://github.com/owner/repo/pull/123#issuecomment-123456789",
  "comment_type": "review", // or "issue"
  "metadata": {
    "fetched_at": "2023-01-01T13:00:00Z",
    "pr_number": 123,
    "comment_type": "review"
  }
}
```

## Configuration

### Environment Variables

- `GITHUB_TOKEN`: Your GitHub personal access token (required)
- `OUTPUT_DIR`: Default output directory (default: "./comments")

### AI Configuration (Optional)

For AI-powered rule extraction, configure these environment variables:

- `AI_PROVIDER`: AI provider to use (`openai` or `anthropic`, default: `openai`)
- `OPENAI_API_KEY`: Your OpenAI API key (required for OpenAI)
- `OPENAI_MODEL`: OpenAI model to use (default: `gpt-4o`)
  - Available models: `gpt-4o`, `gpt-4-turbo`, `gpt-4`, `gpt-3.5-turbo`
  - `gpt-4o` recommended for best code analysis quality
- `ANTHROPIC_API_KEY`: Your Anthropic API key (required for Claude)

To set up AI features:

1. Copy the environment template:
   ```bash
   cp .env.example .env
   ```

2. Edit `.env` and add your API keys:
   ```bash
   AI_PROVIDER=openai
   OPENAI_API_KEY=your_openai_api_key_here
   OPENAI_MODEL=gpt-4o
   ```

3. Install AI provider dependencies:
   ```bash
   # For OpenAI
   pip install openai>=1.0.0

   # For Anthropic
   pip install anthropic>=0.7.0
   ```

### CLI Options

Most CLI commands support additional options. Use `--help` for details:

```bash
python src/cli.py --help
python src/cli.py fetch --help
python src/cli.py analyze --help
python src/cli.py ai-analyze --help
```

## API Reference

### GitHubCommentsFetcher Class

```python
import asyncio
from src.fetcher import GitHubCommentsFetcher

async def main():
    fetcher = GitHubCommentsFetcher(token)

    # Fetch comments (all PRs)
    result = await fetcher.fetch_user_comments(owner, repo, username, output_dir)

    # Fetch comments with date filter (last 30 days)
    recent_result = await fetcher.fetch_user_comments(owner, repo, username, output_dir, 30)

    # Check rate limit
    await fetcher.display_rate_limit()

    # Test repository access
    accessible = await fetcher.test_repository_access(owner, repo)

asyncio.run(main())
```

### Utility Functions

```python
import asyncio
from src.utils import analyze_comments, search_comments, export_to_single_file

async def main():
    # Analyze saved comments
    stats = await analyze_comments('./comments/user/repo')

    # Search comments
    results = await search_comments('./comments/user/repo', 'keyword')

    # Export to single file
    await export_to_single_file('./comments/user/repo', './export.json')

asyncio.run(main())
```

## Dependencies

The project uses the following Python packages:

- `aiohttp`: Async HTTP client for GitHub API requests
- `aiofiles`: Async file I/O operations
- `python-dotenv`: Environment variable loading (optional)

Install all dependencies with:
```bash
# Make sure your virtual environment is activated
source .venv/bin/activate  # On macOS/Linux (or .venv\Scripts\activate on Windows)
pip install -r requirements.txt
```

## Rate Limiting

The application respects GitHub's rate limits:
- 5,000 requests per hour for authenticated requests
- Built-in delays between requests
- Rate limit monitoring and display
- Automatic pagination handling

## Error Handling

Common errors and solutions:

- **401 Unauthorized**: Check your GitHub token
- **403 Forbidden**: Rate limit exceeded or insufficient permissions
- **404 Not Found**: Repository doesn't exist or you don't have access
- **Token format errors**: Use `validate-token` command to check

## Troubleshooting

### Common Issues

1. **Import errors**: Make sure you've activated your virtual environment and installed all dependencies:
   ```bash
   source .venv/bin/activate  # On macOS/Linux
   pip install -r requirements.txt
   ```

2. **Permission errors**: Ensure your GitHub token has the required scopes

3. **Rate limiting**: The app will automatically handle rate limits, but you can monitor usage with the rate limit display

4. **Repository not found**: Use the `test-repo` command to verify repository access before fetching

### Debug Mode

For verbose output, you can modify the logging level in the fetcher:

```python
import logging
logging.basicConfig(level=logging.DEBUG)
```

## Performance

The Python async implementation provides several performance benefits:

- Concurrent API requests where possible
- Efficient memory usage with streaming JSON writes
- Non-blocking I/O operations
- Built-in pagination handling

For large repositories, consider using date filtering to reduce the number of PRs processed.

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests if applicable
5. Submit a pull request

## Migration from Node.js Version

If you're migrating from the Node.js version, the Python version maintains the same:
- Command-line interface
- Configuration file format
- Output file structure
- Batch processing capabilities

Simply install Python dependencies and update your scripts to use `python` instead of `node`.

## License

MIT License - see LICENSE file for detailsFetcher

A comprehensive Node.js application to fetch all PR comments from specific users in GitHub repositories and store them as JSON files locally.

## Features

- 🔍 Fetch PR comments from specific users in repositories
- 💾 Store comments as individual JSON files organized by user and repository
- 🔑 Support for GitHub personal access tokens
- 📄 Pagination support for large repositories with many PRs
- ⚡ Rate limiting awareness and monitoring
- � Date filtering - fetch comments only from PRs created in the last N days
- �🔍 Search functionality for saved comments
- 📊 Analysis and reporting of fetched comments
- 🚀 CLI interface for advanced operations
- 📦 Batch processing for multiple repositories
- 📤 Export to consolidated JSON files

## Installation

1. Clone the repository:
   ```bash
   git clone <repository-url>
   cd gh-comments-fetcher
   ```

2. Install dependencies:
   ```bash
   npm install
   ```

3. Create a `.env` file with your GitHub token:
   ```bash
   cp .env.example .env
   # Edit .env and add your GitHub token
   ```

## Setup

### GitHub Token

You need a GitHub personal access token with appropriate permissions:

1. Go to [GitHub Settings > Personal Access Tokens](https://github.com/settings/tokens)
2. Generate a new token with the following scopes:
   - `repo` (for private repositories)
   - `public_repo` (for public repositories)
   - `read:org` (if fetching from organization repositories)

3. Add the token to your `.env` file:
   ```
   GITHUB_TOKEN=your_github_personal_access_token_here
   ```

## Usage

### Interactive Mode

Run the main application interactively:

```bash
npm start
```

This will prompt you for:
- Repository owner (e.g., "microsoft")
- Repository name (e.g., "vscode")
- Username whose comments to fetch
- Output directory (optional)
- Date filtering (optional) - only fetch from PRs created in the last N days

### CLI Mode

Use the command-line interface for more advanced operations:

#### Fetch Comments
```bash
npm run cli fetch --owner microsoft --repo vscode --user username --output-dir ./my-comments
```

#### Fetch Comments with Date Filter
```bash
# Only fetch comments from PRs created in the last 30 days
npm run cli fetch --owner microsoft --repo vscode --user username --days 30

# Only fetch comments from PRs created in the last 7 days
npm run cli fetch --owner microsoft --repo vscode --user username --days 7 --output-dir ./recent-comments
```

#### Analyze Saved Comments
```bash
npm run cli analyze --dir ./comments/username/microsoft_vscode
```

#### Search Comments
```bash
npm run cli search --dir ./comments/username/microsoft_vscode --keyword "bug" --limit 5
```

#### Export to Single File
```bash
npm run cli export --dir ./comments/username/microsoft_vscode --output ./export.json
```

#### Validate GitHub Token
```bash
npm run cli validate-token --token your_token_here
```

#### Test Repository Access
```bash
# Test if you can access a repository before fetching comments
npm run cli test-repo --owner microsoft --repo vscode

# This will show repository info and verify access to pull requests
```

#### Show Examples and Presets
```bash
# Show example public repositories to test with
npm run cli examples

# Show common date filter presets
npm run cli presets
```

### Batch Processing

For processing multiple repositories and users, create a configuration file:

1. Copy the example configuration:
   ```bash
   cp config.example.json config.json
   ```

2. Edit `config.json` with your repositories and users:
   ```json
   {
     "repositories": [
       {
         "owner": "microsoft",
         "repo": "vscode",
         "users": ["username1", "username2"],
         "outputDir": "./comments/vscode",
         "daysLimit": 30
       }
     ],
     "settings": {
       "defaultOutputDir": "./comments",
       "delayBetweenRequests": 100,
       "daysLimit": null
     }
   }
   ```

   Configuration options:
   - `daysLimit`: Only fetch comments from PRs created in the last N days (optional)
   - Set `daysLimit` at repository level to override global setting
   - Set to `null` or omit to fetch from all PRs regardless of creation date

3. Run batch processing:
   ```bash
   npm run batch config.json
   ```

## Output Structure

Comments are stored in the following structure:
```
comments/
├── {username}/
│   ├── {repo-owner}_{repo-name}/
│   │   ├── pr_{pr_number}_review_comment_{comment_id}.json
│   │   ├── pr_{pr_number}_issue_comment_{comment_id}.json
│   │   └── ...
│   └── ...
└── ...
```

### Comment File Format

Each JSON file contains:
```json
{
  "id": 123456789,
  "body": "Comment text...",
  "user": {
    "login": "username",
    "id": 12345
  },
  "created_at": "2023-01-01T12:00:00Z",
  "updated_at": "2023-01-01T12:00:00Z",
  "html_url": "https://github.com/owner/repo/pull/123#issuecomment-123456789",
  "comment_type": "review", // or "issue"
  "metadata": {
    "fetched_at": "2023-01-01T13:00:00Z",
    "pr_number": 123,
    "comment_type": "review"
  }
}
```

## Configuration

### Environment Variables

- `GITHUB_TOKEN`: Your GitHub personal access token (required)
- `OUTPUT_DIR`: Default output directory (default: "./comments")
- `REQUESTS_PER_HOUR`: Rate limiting hint (default: 5000)

### CLI Options

Most CLI commands support additional options. Use `--help` for details:

```bash
npm run cli --help
npm run cli fetch --help
npm run cli analyze --help
```

## API Reference

### GitHubCommentsFetcher Class

```javascript
import GitHubCommentsFetcher from './src/fetcher.js';

const fetcher = new GitHubCommentsFetcher(token);

// Fetch comments (all PRs)
const result = await fetcher.fetchUserComments(owner, repo, username, outputDir);

// Fetch comments with date filter (last 30 days)
const recentResult = await fetcher.fetchUserComments(owner, repo, username, outputDir, 30);

// Check rate limit
await fetcher.displayRateLimit();
```

### Utility Functions

```javascript
import { analyzeComments, searchComments, exportToSingleFile } from './src/utils.js';

// Analyze saved comments
const stats = await analyzeComments('./comments/user/repo');

// Search comments
const results = await searchComments('./comments/user/repo', 'keyword');

// Export to single file
await exportToSingleFile('./comments/user/repo', './export.json');
```

## Rate Limiting

The application respects GitHub's rate limits:
- 5,000 requests per hour for authenticated requests
- Built-in delays between requests
- Rate limit monitoring and display
- Automatic pagination handling

## Error Handling

Common errors and solutions:

- **401 Unauthorized**: Check your GitHub token
- **403 Forbidden**: Rate limit exceeded or insufficient permissions
- **404 Not Found**: Repository doesn't exist or you don't have access
- **Token format errors**: Use `validate-token` command to check

## Troubleshooting

### Repository Not Found (404 Error)

If you get a "Not Found" error when trying to fetch comments:

1. **Verify repository exists**: Check the repository name and owner are correct
2. **Test repository access**: Use the test command first:
   ```bash
   npm run cli test-repo --owner <owner> --repo <repo>
   ```
3. **Check permissions**: Ensure your token has access to the repository
4. **Try public repositories**: Test with known public repositories from the examples:
   ```bash
   npm run cli examples
   ```

### Token Issues

1. **Validate your token**:
   ```bash
   npm run cli validate-token
   ```
2. **Check token permissions**: Ensure your token has `repo` or `public_repo` scope
3. **Token expiration**: Personal access tokens can expire, generate a new one if needed

### Rate Limiting

- GitHub API has rate limits (5,000 requests/hour for authenticated users)
- The tool automatically adds delays and shows rate limit status
- Use date filters (`--days`) to reduce the number of API calls
- Consider processing smaller repositories or fewer users at once

### Date Filtering Tips

- Use `--days 30` to only fetch comments from PRs created in the last 30 days
- This significantly reduces API calls for large repositories
- See common presets with: `npm run cli presets`

### Getting Help

1. Check repository access: `npm run cli test-repo --owner <owner> --repo <repo>`
2. Validate token: `npm run cli validate-token`
3. See examples: `npm run cli examples`
4. Check date presets: `npm run cli presets`

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests if applicable
5. Submit a pull request

## License

MIT License - see LICENSE file for details
