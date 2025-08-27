#!/usr/bin/env python3
"""
Interactive GitHub Comments Fetcher - Python Version
Main entry point for the interactive mode.
"""

import asyncio
import os
import sys
from pathlib import Path

from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

# Add src directory to path for imports
sys.path.append(str(Path(__file__).parent / 'src'))

from src.fetcher import GitHubCommentsFetcher


def get_input(prompt: str) -> str:
    """Get user input with prompt."""
    return input(prompt).strip()


def get_yes_no(prompt: str) -> bool:
    """Get yes/no input from user."""
    while True:
        response = input(prompt).strip().lower()
        if response in ['y', 'yes']:
            return True
        elif response in ['n', 'no', '']:
            return False
        else:
            print("Please enter 'y' for yes or 'n' for no.")


def get_integer(prompt: str) -> int:
    """Get integer input from user."""
    while True:
        try:
            value = input(prompt).strip()
            if not value:
                return None
            parsed = int(value)
            if parsed <= 0:
                print("Please enter a positive number.")
                continue
            return parsed
        except ValueError:
            print("Please enter a valid number.")


async def main():
    """Main interactive function."""
    try:
        print('🚀 GitHub PR Comments Fetcher - Python Version')
        print('===============================================\n')

        # Check for GitHub token
        token = os.getenv('GITHUB_TOKEN')
        if not token:
            print('❌ GitHub token not found!')
            print('Please set GITHUB_TOKEN in your environment variables or create a .env file.')
            print('You can create a personal access token at: https://github.com/settings/tokens')
            sys.exit(1)

        # Initialize fetcher
        fetcher = GitHubCommentsFetcher(token)

        # Display current rate limit
        await fetcher.display_rate_limit()
        print()

        # Get user inputs
        owner = get_input('👤 Enter repository owner (e.g., microsoft): ')
        repo = get_input('📦 Enter repository name (e.g., vscode): ')
        username = get_input('🔍 Enter username whose comments to fetch: ')

        use_custom_dir = get_yes_no('📁 Use custom output directory? (y/N): ')
        output_dir = None

        if use_custom_dir:
            output_dir = get_input('📂 Enter output directory path: ')

        use_date_filter = get_yes_no('📅 Filter PRs by creation date? (y/N): ')
        days_limit = None

        if use_date_filter:
            days_limit = get_integer('📅 Enter number of days (only PRs created in last N days): ')
            if days_limit is None:
                print('⚠️  Invalid number of days, proceeding without date filter')

        enable_ai_analysis = get_yes_no('🤖 Enable AI analysis to extract rules from comments? (Y/n): ')
        if enable_ai_analysis is None:
            enable_ai_analysis = True  # Default to True

        print('\n📋 Configuration:')
        print(f'   Repository: {owner}/{repo}')
        print(f'   Username: {username}')
        print(f'   Output: {output_dir or "./comments"}')
        if days_limit:
            print(f'   Date filter: Last {days_limit} days')
        print(f'   AI Analysis: {"Enabled" if enable_ai_analysis else "Disabled"}')

        proceed = get_yes_no('\n✅ Proceed with fetching? (Y/n): ')

        if not proceed:
            print('❌ Operation cancelled.')
            return

        print('\n🔄 Starting fetch process...')
        start_time = asyncio.get_event_loop().time()

        # Fetch comments (and analyze if enabled)
        if enable_ai_analysis:
            result = await fetcher.fetch_and_analyze_user_comments(
                owner, repo, username, output_dir, days_limit, enable_ai_analysis
            )
            fetch_result = result["fetch_result"]
            ai_result = result.get("ai_analysis")
        else:
            fetch_result = await fetcher.fetch_user_comments(
                owner, repo, username, output_dir, days_limit
            )
            ai_result = None

        end_time = asyncio.get_event_loop().time()
        duration = round(end_time - start_time, 2)

        print(f'\n🎉 Process completed in {duration} seconds!')
        print('📊 Summary:')

        # Handle results based on whether AI analysis was enabled
        if enable_ai_analysis and isinstance(result, dict) and "fetch_result" in result:
            fetch_result = result["fetch_result"]
            ai_result = result.get("ai_analysis")

            print(f'   - Total PRs: {fetch_result["total_prs"]}')
            print(f'   - Total comments: {fetch_result["total_comments"]}')
            print(f'   - User comments: {fetch_result["user_comments"]}')
            print(f'   - Saved to: {fetch_result["output_dir"]}')

            if ai_result and not ai_result.get("error"):
                print(f'   - AI rules extracted: {ai_result["rules_count"]}')
                print(f'   - Rule categories: {len(ai_result["categories"])}')
                print(f'   - Instructions saved to: {ai_result.get("instructions_file", "N/A")}')
                print(f'   - JSON rules saved to: {ai_result.get("json_file", "N/A")}')
            elif ai_result and ai_result.get("error"):
                print(f'   - AI analysis failed: {ai_result["error"]}')
        else:
            # Handle simple fetch result
            if isinstance(result, dict):
                print(f'   - Total PRs: {result["total_prs"]}')
                print(f'   - Total comments: {result["total_comments"]}')
                print(f'   - User comments: {result["user_comments"]}')
                print(f'   - Saved to: {result["output_dir"]}')
            else:
                # Fallback for fetch_result variable
                print(f'   - Total PRs: {fetch_result["total_prs"]}')
                print(f'   - Total comments: {fetch_result["total_comments"]}')
                print(f'   - User comments: {fetch_result["user_comments"]}')
                print(f'   - Saved to: {fetch_result["output_dir"]}')

        # Display final rate limit
        print()
        await fetcher.display_rate_limit()

    except KeyboardInterrupt:
        print('\n\n👋 Goodbye! Process interrupted by user.')
        sys.exit(0)
    except Exception as error:
        print(f'\n❌ An error occurred: {error}')

        if hasattr(error, 'status'):
            if error.status == 401:
                print('🔑 This might be due to an invalid or expired GitHub token.')
            elif error.status == 403:
                print('🚫 This might be due to rate limiting or insufficient permissions.')
            elif error.status == 404:
                print('🔍 Repository not found or you don\'t have access to it.')

        sys.exit(1)


if __name__ == '__main__':
    asyncio.run(main())
