#!/usr/bin/env python3
"""
CLI interface for GitHub Comments Fetcher Python version.
"""

import argparse
import asyncio
import os
import sys
from pathlib import Path

from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

# Add src directory to path for imports
sys.path.append(str(Path(__file__).parent))

from fetcher import GitHubCommentsFetcher
from utils import (
    analyze_comments,
    export_to_single_file,
    format_file_size,
    get_directory_size,
    search_comments,
    validate_github_token,
)


async def fetch_command(args):
    """Handle the fetch command."""
    try:
        token = args.token or os.getenv('GITHUB_TOKEN')

        if not token:
            print('❌ GitHub token is required. Use --token option or set GITHUB_TOKEN environment variable.')
            sys.exit(1)

        validation = validate_github_token(token)
        if not validation['valid']:
            print(f'⚠️  Token validation warning: {validation["message"]}')

        fetcher = GitHubCommentsFetcher(token)
        await fetcher.display_rate_limit()

        print(f'\n🔍 Fetching comments for {args.user} in {args.owner}/{args.repo}')
        if args.days:
            print(f'📅 Filtering PRs from the last {args.days} days')

        enable_ai = not args.no_ai
        if enable_ai:
            print('🤖 AI analysis enabled')
        else:
            print('🤖 AI analysis disabled')

        # Use the new combined method if AI is enabled
        if enable_ai:
            result = await fetcher.fetch_and_analyze_user_comments(
                args.owner,
                args.repo,
                args.user,
                args.output_dir,
                args.days,
                enable_ai_analysis=True
            )
        else:
            result = await fetcher.fetch_user_comments(
                args.owner,
                args.repo,
                args.user,
                args.output_dir,
                args.days
            )

        print('\n📊 Results:', result)

    except Exception as error:
        print(f'❌ Error: {error}')
        sys.exit(1)


async def ai_analyze_command(args):
    """Handle the ai-analyze command."""
    try:
        token = args.token or os.getenv('GITHUB_TOKEN')

        if not token:
            print('❌ GitHub token is required. Use --token option or set GITHUB_TOKEN environment variable.')
            sys.exit(1)

        print(f'🤖 Running AI analysis on comments in {args.dir}...')

        fetcher = GitHubCommentsFetcher(token)

        # Extract owner and repo from directory path if possible
        dir_path = Path(args.dir)
        if len(dir_path.parts) >= 2:
            # Try to extract from path like comments/username/owner_repo
            repo_part = dir_path.parts[-1]  # owner_repo
            if '_' in repo_part:
                owner, repo = repo_part.split('_', 1)
            else:
                owner = args.owner or input('Repository owner: ').strip()
                repo = args.repo or input('Repository name: ').strip()
        else:
            owner = args.owner or input('Repository owner: ').strip()
            repo = args.repo or input('Repository name: ').strip()

        username = args.user or input('Username: ').strip()

        result = await fetcher.analyze_comments_with_ai(
            owner, repo, username, args.dir
        )

        print('\n🎯 AI Analysis Results:')
        print(f'   📋 Total rules extracted: {result["rules_count"]}')
        print(f'   🗂️  Categories: {", ".join(result["categories"])}')
        print(f'   � Instructions file: {result.get("instructions_file", "N/A")}')
        print(f'   📄 JSON file: {result.get("json_file", "N/A")}')
        print(f'   📁 Output directory: {result["output_dir"]}')

    except Exception as error:
        print(f'❌ Error: {error}')
        sys.exit(1)


async def analyze_command(args):
    """Handle the analyze command."""
    try:
        print(f'🔍 Analyzing comments in {args.dir}...')

        stats = await analyze_comments(args.dir)
        dir_size = await get_directory_size(args.dir)

        print('\n📊 Comment Analysis Report')
        print('==========================')
        print(f'📁 Directory: {args.dir}')
        print(f'💾 Directory size: {format_file_size(dir_size)}')
        print(f'💬 Total comments: {stats["total_comments"]}')
        print(f'📝 Review comments: {stats["comment_types"]["review"]}')
        print(f'💭 Issue comments: {stats["comment_types"]["issue"]}')
        print(f'📅 Date range: {stats["date_range"]["earliest"]} to {stats["date_range"]["latest"]}')
        print(f'📏 Average comment length: {stats["average_length"]:.1f} characters')

        if stats['top_files']:
            print('\n📋 Most commented files:')
            for file_info in stats['top_files'][:5]:
                print(f'   {file_info["file"]}: {file_info["count"]} comments')

        if stats['daily_activity']:
            print('\n📊 Daily comment activity (last 7 days):')
            for day_info in stats['daily_activity'][-7:]:
                print(f'   {day_info["date"]}: {day_info["count"]} comments')

    except Exception as error:
        print(f'❌ Error: {error}')
        sys.exit(1)
    """Handle the analyze command."""
    try:
        print(f'🔍 Analyzing comments in {args.dir}...')

        stats = await analyze_comments(args.dir)
        dir_size = await get_directory_size(args.dir)

        print('\n📊 Comment Analysis Report')
        print('==========================')
        print(f'📁 Directory: {args.dir}')
        print(f'💾 Directory size: {format_file_size(dir_size)}')
        print(f'💬 Total comments: {stats["total_comments"]}')
        print(f'📝 Review comments: {stats["comment_types"]["review"]}')
        print(f'💭 Issue comments: {stats["comment_types"]["issue"]}')
        print(f'🔢 PRs with comments: {stats["pr_numbers"]}')
        print(f'📏 Average comment length: {stats["avg_comment_length"]} characters')
        print(f'📅 Date range: {stats["date_range"]["earliest"]} to {stats["date_range"]["latest"]}')
        print(f'📅 Date span: {stats["date_range"]["span"]} days')

        if stats["date_range"]["latest"]:
            print(f'📅 Most recent comment: {stats["date_range"]["latest"]}')

    except Exception as error:
        print(f'❌ Error analyzing comments: {error}')
        sys.exit(1)


async def search_command(args):
    """Handle the search command."""
    try:
        print(f'🔍 Searching for "{args.keyword}" in {args.dir}...')

        results = await search_comments(args.dir, args.keyword, args.case_sensitive)
        limit = int(args.limit)

        print(f'\n📊 Found {len(results)} matching comments')

        if results:
            print('\n🔍 Search Results:')
            print('=================')

            for i, result in enumerate(results[:limit]):
                print(f'\n{i + 1}. PR #{result["pr_number"]} ({result["comment_type"]})')
                print(f'   📅 {result["created_at"]}')
                print(f'   🔗 {result["url"]}')
                print(f'   📝 {result["preview"]}')

            if len(results) > limit:
                print(f'\n... and {len(results) - limit} more results.')
                print(f'Use --limit {len(results)} to see all results.')

    except Exception as error:
        print(f'❌ Error searching comments: {error}')
        sys.exit(1)


async def export_command(args):
    """Handle the export command."""
    try:
        print(f'📦 Exporting comments from {args.dir} to {args.output}...')

        metadata = await export_to_single_file(args.dir, args.output)

        print('\n✅ Export completed!')
        print(f'📊 Exported {metadata["total_comments"]} comments')
        print(f'📁 Output: {args.output}')

        file_size = Path(args.output).stat().st_size
        print(f'💾 File size: {format_file_size(file_size)}')

    except Exception as error:
        print(f'❌ Error exporting comments: {error}')
        sys.exit(1)


async def validate_token_command(args):
    """Handle the validate-token command."""
    try:
        token = args.token or os.getenv('GITHUB_TOKEN')

        if not token:
            print('❌ No token provided. Use --token option or set GITHUB_TOKEN environment variable.')
            sys.exit(1)

        validation = validate_github_token(token)

        if validation['valid']:
            print('✅ Token format appears valid')

            # Test the token with GitHub API
            fetcher = GitHubCommentsFetcher(token)
            await fetcher.display_rate_limit()
            print('✅ Token is working with GitHub API')

        else:
            print(f'❌ Token validation failed: {validation["message"]}')
            sys.exit(1)

    except Exception as error:
        if hasattr(error, 'status') and error.status == 401:
            print('❌ Token is invalid or expired')
        else:
            print(f'❌ Error validating token: {error}')
        sys.exit(1)


def presets_command(args):
    """Handle the presets command."""
    print('📅 Common Date Filter Presets:')
    print('==============================\n')

    print('--days 1   📅 Last 24 hours')
    print('--days 7   📅 Last week')
    print('--days 14  📅 Last 2 weeks')
    print('--days 30  📅 Last month')
    print('--days 90  📅 Last quarter')
    print('--days 180 📅 Last 6 months')
    print('--days 365 📅 Last year')
    print('(omit)     📅 All time (no filter)\n')

    print('💡 Examples:')
    print('python cli.py fetch --owner microsoft --repo vscode --user username --days 7')
    print('python cli.py fetch --owner facebook --repo react --user username --days 30')


async def test_repo_command(args):
    """Handle the test-repo command."""
    try:
        token = args.token or os.getenv('GITHUB_TOKEN')

        if not token:
            print('❌ GitHub token is required. Use --token option or set GITHUB_TOKEN environment variable.')
            sys.exit(1)

        fetcher = GitHubCommentsFetcher(token)
        success = await fetcher.test_repository_access(args.owner, args.repo)

        if not success:
            sys.exit(1)

    except Exception as error:
        print(f'❌ Error testing repository: {error}')
        sys.exit(1)


def main():
    """Main CLI entry point."""
    parser = argparse.ArgumentParser(
        description='Fetch GitHub PR comments from specific users',
        prog='gh-comments-fetcher'
    )
    parser.add_argument('--version', action='version', version='1.0.0')

    subparsers = parser.add_subparsers(dest='command', help='Available commands')

    # Fetch command
    fetch_parser = subparsers.add_parser('fetch', help='Fetch PR comments from a specific user')
    fetch_parser.add_argument('-o', '--owner', required=True, help='Repository owner')
    fetch_parser.add_argument('-r', '--repo', required=True, help='Repository name')
    fetch_parser.add_argument('-u', '--user', required=True, help='Username whose comments to fetch')
    fetch_parser.add_argument('-d', '--output-dir', default='./comments', help='Output directory')
    fetch_parser.add_argument('-t', '--token', help='GitHub token (can also use GITHUB_TOKEN env var)')
    fetch_parser.add_argument('--days', type=int, help='Only fetch comments from PRs created in the last N days')
    fetch_parser.add_argument('--no-ai', action='store_true', help='Disable AI analysis of comments')

    # Analyze command
    analyze_parser = subparsers.add_parser('analyze', help='Analyze saved comments and generate report')
    analyze_parser.add_argument('-d', '--dir', required=True, help='Directory containing saved comments')

    # AI analyze command
    ai_analyze_parser = subparsers.add_parser('ai-analyze', help='Run AI analysis on saved comments to extract rules')
    ai_analyze_parser.add_argument('-d', '--dir', required=True, help='Directory containing saved comments')
    ai_analyze_parser.add_argument('-o', '--owner', help='Repository owner (auto-detected if not provided)')
    ai_analyze_parser.add_argument('-r', '--repo', help='Repository name (auto-detected if not provided)')
    ai_analyze_parser.add_argument('-u', '--user', help='Username (auto-detected if not provided)')
    ai_analyze_parser.add_argument('-t', '--token', help='GitHub token (can also use GITHUB_TOKEN env var)')

    # Search command
    search_parser = subparsers.add_parser('search', help='Search comments by keyword')
    search_parser.add_argument('-d', '--dir', required=True, help='Directory containing saved comments')
    search_parser.add_argument('-k', '--keyword', required=True, help='Keyword to search for')
    search_parser.add_argument('-c', '--case-sensitive', action='store_true', help='Case sensitive search')
    search_parser.add_argument('-l', '--limit', default='10', help='Limit results')

    # Export command
    export_parser = subparsers.add_parser('export', help='Export all comments to a single JSON file')
    export_parser.add_argument('-d', '--dir', required=True, help='Directory containing saved comments')
    export_parser.add_argument('-o', '--output', required=True, help='Output JSON file')

    # Validate token command
    validate_parser = subparsers.add_parser('validate-token', help='Validate GitHub token format')
    validate_parser.add_argument('-t', '--token', help='GitHub token to validate (can also use GITHUB_TOKEN env var)')

    # Presets command
    subparsers.add_parser('presets', help='Show common date filter presets')

    # Test repo command
    test_repo_parser = subparsers.add_parser('test-repo', help='Test repository access')
    test_repo_parser.add_argument('-o', '--owner', required=True, help='Repository owner')
    test_repo_parser.add_argument('-r', '--repo', required=True, help='Repository name')
    test_repo_parser.add_argument('-t', '--token', help='GitHub token (can also use GITHUB_TOKEN env var)')

    args = parser.parse_args()

    if not args.command:
        parser.print_help()
        return

    # Run the appropriate command
    if args.command == 'fetch':
        asyncio.run(fetch_command(args))
    elif args.command == 'analyze':
        asyncio.run(analyze_command(args))
    elif args.command == 'ai-analyze':
        asyncio.run(ai_analyze_command(args))
    elif args.command == 'search':
        asyncio.run(search_command(args))
    elif args.command == 'export':
        asyncio.run(export_command(args))
    elif args.command == 'validate-token':
        asyncio.run(validate_token_command(args))
    elif args.command == 'presets':
        presets_command(args)
    elif args.command == 'test-repo':
        asyncio.run(test_repo_command(args))


if __name__ == '__main__':
    main()
