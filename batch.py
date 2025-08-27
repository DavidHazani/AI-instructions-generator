#!/usr/bin/env python3
"""
Batch processing script for GitHub Comments Fetcher Python version.
"""

import asyncio
import json
import os
import sys
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List

from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

# Add src directory to path for imports
sys.path.append(str(Path(__file__).parent / 'src'))

from src.fetcher import GitHubCommentsFetcher


async def batch_process(config_path: str = "./config.json") -> None:
    """
    Batch process multiple repositories and users based on configuration file.

    Args:
        config_path: Path to configuration JSON file
    """
    try:
        print('🚀 Starting batch processing...')

        token = os.getenv('GITHUB_TOKEN')
        if not token:
            raise Exception('GitHub token is required. Set GITHUB_TOKEN environment variable.')

        fetcher = GitHubCommentsFetcher(token)
        await fetcher.display_rate_limit()

        # Load configuration
        config_file = Path(config_path)
        if not config_file.exists():
            raise Exception(f'Configuration file {config_path} not found')

        with open(config_file, 'r') as f:
            config = json.load(f)

        print(f'📋 Loaded configuration with {len(config["repositories"])} repositories')

        results: List[Dict[str, Any]] = []

        for repo_config in config['repositories']:
            print(f'\n📦 Processing repository: {repo_config["owner"]}/{repo_config["repo"]}')

            for user in repo_config['users']:
                print(f'👤 Processing user: {user}')

                try:
                    # Check if AI analysis is enabled for this repository
                    enable_ai = repo_config.get('enableAI', config['settings'].get('enableAI', True))

                    if enable_ai:
                        result = await fetcher.fetch_and_analyze_user_comments(
                            repo_config['owner'],
                            repo_config['repo'],
                            user,
                            repo_config.get('outputDir') or config['settings']['defaultOutputDir'],
                            repo_config.get('daysLimit') or config['settings'].get('daysLimit'),
                            enable_ai_analysis=True
                        )
                        # Extract fetch results for compatibility
                        if isinstance(result, dict) and "fetch_result" in result:
                            fetch_result = result["fetch_result"]
                            ai_result = result.get("ai_analysis")

                            results.append({
                                'repository': f"{repo_config['owner']}/{repo_config['repo']}",
                                'user': user,
                                'success': True,
                                'ai_enabled': True,
                                'ai_rules_count': ai_result.get('rules_count', 0) if ai_result else 0,
                                **fetch_result
                            })
                        else:
                            # Fallback for unexpected result format
                            results.append({
                                'repository': f"{repo_config['owner']}/{repo_config['repo']}",
                                'user': user,
                                'success': True,
                                'ai_enabled': True,
                                **result
                            })
                    else:
                        result = await fetcher.fetch_user_comments(
                            repo_config['owner'],
                            repo_config['repo'],
                            user,
                            repo_config.get('outputDir') or config['settings']['defaultOutputDir'],
                            repo_config.get('daysLimit') or config['settings'].get('daysLimit')
                        )

                        results.append({
                            'repository': f"{repo_config['owner']}/{repo_config['repo']}",
                            'user': user,
                            'success': True,
                            'ai_enabled': False,
                            **result
                        })

                    # Add delay between users if configured
                    delay = config['settings'].get('delayBetweenRequests', 0)
                    if delay:
                        await asyncio.sleep(delay / 1000)  # Convert ms to seconds

                except Exception as error:
                    print(f'❌ Error processing {user} in {repo_config["owner"]}/{repo_config["repo"]}: {error}')

                    results.append({
                        'repository': f"{repo_config['owner']}/{repo_config['repo']}",
                        'user': user,
                        'success': False,
                        'error': str(error)
                    })

        # Generate summary report
        print('\n📊 Batch Processing Summary')
        print('============================')

        successful = [r for r in results if r['success']]
        failed = [r for r in results if not r['success']]

        print(f'✅ Successful: {len(successful)}')
        print(f'❌ Failed: {len(failed)}')

        total_comments = sum(r.get('user_comments', 0) for r in successful)
        total_ai_rules = sum(r.get('ai_rules_count', 0) for r in successful)
        ai_enabled_count = len([r for r in successful if r.get('ai_enabled')])

        print(f'📊 Total user comments fetched: {total_comments}')
        print(f'🤖 AI analysis enabled for: {ai_enabled_count}/{len(successful)} operations')
        if total_ai_rules > 0:
            print(f'🎯 Total AI rules extracted: {total_ai_rules}')

        if failed:
            print('\n❌ Failed operations:')
            for f in failed:
                print(f'   - {f["user"]} in {f["repository"]}: {f["error"]}')

        # Save detailed results
        report_path = f"./reports/batch-report-{datetime.now().date().isoformat()}.json"
        os.makedirs(os.path.dirname(report_path), exist_ok=True)
        report_data = {
            'timestamp': datetime.now().isoformat(),
            'config': config_path,
            'results': results,
            'summary': {
                'successful': len(successful),
                'failed': len(failed),
                'total_comments': total_comments,
                'total_ai_rules': total_ai_rules,
                'ai_enabled_operations': ai_enabled_count
            }
        }

        with open(report_path, 'w') as f:
            json.dump(report_data, f, indent=2, ensure_ascii=False)

        print(f'📄 Detailed report saved to: {report_path}')

    except Exception as error:
        print(f'❌ Batch processing failed: {error}')
        raise


async def main():
    """Main entry point for batch processing."""
    try:
        config_path = sys.argv[1] if len(sys.argv) > 1 else './config.json'
        await batch_process(config_path)
    except KeyboardInterrupt:
        print('\n\n👋 Goodbye! Process interrupted by user.')
        sys.exit(0)
    except Exception as error:
        print(f'Fatal error: {error}')
        sys.exit(1)


if __name__ == '__main__':
    asyncio.run(main())
