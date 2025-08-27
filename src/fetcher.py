"""
GitHub Comments Fetcher - Python Version
A comprehensive Python application to fetch all PR comments from specific users in GitHub repositories.
"""

import asyncio
import json
import logging
import os
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

import aiofiles
import aiohttp

# Import AI analyzer
from .ai_analyzer import AICommentAnalyzer

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


class GitHubCommentsFetcher:
    """Main class for fetching GitHub PR comments."""

    def __init__(self, token: str, output_dir: str = "./comments"):
        """
        Initialize the fetcher.

        Args:
            token: GitHub personal access token
            output_dir: Base output directory for saving comments
        """
        if not token:
            raise ValueError("GitHub token is required")

        self.token = token
        self.output_dir = Path(output_dir)
        self.base_url = "https://api.github.com"
        self.headers = {
            "Authorization": f"token {token}",
            "Accept": "application/vnd.github.v3+json",
            "User-Agent": "GitHub-Comments-Fetcher-Python/1.0"
        }

    async def fetch_user_comments(
        self,
        owner: str,
        repo: str,
        username: str,
        output_dir: Optional[str] = None,
        days_limit: Optional[int] = None
    ) -> Dict[str, Any]:
        """
        Fetch all PR comments from a specific user in a repository.

        Args:
            owner: Repository owner
            repo: Repository name
            username: Username whose comments to fetch
            output_dir: Custom output directory (optional)
            days_limit: Only fetch comments from PRs created in the last N days (optional)

        Returns:
            Dictionary with fetch results
        """
        try:
            print(f"\n🔍 Fetching PR comments for user \"{username}\" in {owner}/{repo}...")

            if days_limit:
                print(f"📅 Filtering PRs created in the last {days_limit} days")

            # Setup output directory
            base_output_dir = Path(output_dir) if output_dir else self.output_dir
            user_dir = base_output_dir / owner / repo / username
            user_dir.mkdir(parents=True, exist_ok=True)

            # Calculate date cutoff if days_limit is specified
            date_cutoff = None
            if days_limit:
                date_cutoff = datetime.now().replace(tzinfo=timezone.utc) - timedelta(days=days_limit)


            # Get all pull requests
            pull_requests = await self.get_all_pull_requests(owner, repo, date_cutoff)
            days_text = f" (from last {days_limit} days)" if days_limit else ""
            print(f"📋 Found {len(pull_requests)} pull requests{days_text}")

            total_comments = 0
            user_comments = 0

            async with aiohttp.ClientSession() as session:
                for pr in pull_requests:
                    print(f"\n📝 Processing PR #{pr['number']}: {pr['title']}")

                    # Get PR review comments
                    review_comments = await self.get_pr_review_comments(
                        session, owner, repo, pr['number']
                    )

                    # Get general issue comments on the PR
                    issue_comments = await self.get_pr_issue_comments(
                        session, owner, repo, pr['number']
                    )

                    all_comments = review_comments + issue_comments
                    total_comments += len(all_comments)

                    # Filter comments by the specified user
                    user_comments_for_pr = [
                        comment for comment in all_comments
                        if comment.get('user', {}).get('login') == username
                    ]

                    user_comments += len(user_comments_for_pr)

                    if user_comments_for_pr:
                        print(f"   💬 Found {len(user_comments_for_pr)} comments from {username}")

                        # Save each comment as a separate JSON file
                        for comment in user_comments_for_pr:
                            await self.save_comment(comment, pr['number'], user_dir)

                    # Add a small delay to respect rate limits
                    await asyncio.sleep(0.1)

            print(f"\n✅ Fetch completed!")
            print(f"📊 Total PRs processed: {len(pull_requests)}")
            print(f"📊 Total comments found: {total_comments}")
            print(f"📊 Comments from {username}: {user_comments}")
            print(f"📁 Comments saved to: {user_dir}")

            return {
                "total_prs": len(pull_requests),
                "total_comments": total_comments,
                "user_comments": user_comments,
                "output_dir": str(user_dir)
            }

        except Exception as error:
            logger.error(f"Error fetching comments: {error}")
            raise

    async def analyze_comments_with_ai(
        self,
        owner: str,
        repo: str,
        username: str,
        comments_dir: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Analyze fetched comments with AI to extract meaningful rules.

        Args:
            owner: Repository owner
            repo: Repository name
            username: Username whose comments were fetched
            comments_dir: Directory containing the fetched comments (optional)

        Returns:
            Dictionary with analysis results
        """
        try:
            print(f"\n🤖 Starting AI analysis for {username}'s comments in {owner}/{repo}...")

            # Determine comments directory
            if comments_dir:
                user_comments_dir = Path(comments_dir)
            else:
                user_comments_dir = self.output_dir / username / f"{owner}_{repo}"

            if not user_comments_dir.exists():
                raise Exception(f"Comments directory not found: {user_comments_dir}")

            # Initialize AI analyzer
            analyzer = AICommentAnalyzer(
                self.token,
                ai_provider=os.getenv('AI_PROVIDER', 'openai'),
                ai_api_key=os.getenv('OPENAI_API_KEY') or os.getenv('ANTHROPIC_API_KEY')
            )

            # Perform analysis
            analysis_result = await analyzer.analyze_repository_comments(
                owner, repo, user_comments_dir
            )

            return analysis_result

        except Exception as error:
            logger.error(f"Error analyzing comments with AI: {error}")
            raise

    async def fetch_and_analyze_user_comments(
        self,
        owner: str,
        repo: str,
        username: str,
        output_dir: Optional[str] = None,
        days_limit: Optional[int] = None,
        enable_ai_analysis: bool = True
    ) -> Dict[str, Any]:
        """
        Fetch user comments and optionally analyze them with AI.

        Args:
            owner: Repository owner
            repo: Repository name
            username: Username whose comments to fetch
            output_dir: Custom output directory (optional)
            days_limit: Only fetch comments from PRs created in the last N days (optional)
            enable_ai_analysis: Whether to perform AI analysis after fetching

        Returns:
            Dictionary with fetch and analysis results
        """
        # First, fetch the comments
        fetch_result = await self.fetch_user_comments(
            owner, repo, username, output_dir, days_limit
        )

        result = {
            "fetch_result": fetch_result,
            "ai_analysis": None
        }

        # Perform AI analysis if enabled and we have comments
        if enable_ai_analysis and fetch_result.get("user_comments", 0) > 0:
            try:
                ai_result = await self.analyze_comments_with_ai(
                    owner, repo, username, fetch_result["output_dir"]
                )
                result["ai_analysis"] = ai_result

                print(f"\n🎯 AI Analysis Summary:")
                print(f"   📋 Extracted {ai_result['rules_count']} rules")
                print(f"   🗂️  Organized into {len(ai_result['categories'])} categories")
                print(f"   📁 AI rules saved to: {ai_result['output_dir']}")

            except Exception as e:
                logger.warning(f"AI analysis failed, but fetch was successful: {e}")
                result["ai_analysis"] = {"error": str(e)}

        return result

    async def get_all_pull_requests(
        self,
        owner: str,
        repo: str,
        date_cutoff: Optional[datetime] = None
    ) -> List[Dict[str, Any]]:
        """
        Get all pull requests from a repository.

        Args:
            owner: Repository owner
            repo: Repository name
            date_cutoff: Only include PRs created after this date (optional)

        Returns:
            List of pull request dictionaries
        """
        pull_requests = []
        page = 1
        per_page = 100

        async with aiohttp.ClientSession() as session:
            # First, verify the repository exists and is accessible
            print(f"   🔍 Verifying repository {owner}/{repo}...")
            repo_url = f"{self.base_url}/repos/{owner}/{repo}"

            async with session.get(repo_url, headers=self.headers) as response:
                if response.status == 404:
                    raise Exception(f"Repository {owner}/{repo} not found. Please check:\n"
                                  f"  - Repository name is correct\n"
                                  f"  - Repository owner is correct\n"
                                  f"  - Repository exists and is public, or you have access to it\n"
                                  f"  - Your GitHub token has the required permissions")
                elif response.status == 403:
                    raise Exception(f"Access denied to repository {owner}/{repo}. Please check:\n"
                                  f"  - Your GitHub token has the required permissions\n"
                                  f"  - You have access to this repository\n"
                                  f"  - Rate limit hasn't been exceeded")
                elif response.status != 200:
                    raise Exception(f"Error accessing repository: {response.status}")

            print(f"   ✅ Repository {owner}/{repo} is accessible")

            while True:
                url = f"{self.base_url}/repos/{owner}/{repo}/pulls"
                params = {
                    "state": "all",
                    "per_page": per_page,
                    "page": page,
                    "sort": "created",
                    "direction": "desc"
                }

                async with session.get(url, headers=self.headers, params=params) as response:
                    if response.status != 200:
                        raise Exception(f"Error fetching pull requests: {response.status}")

                    data = await response.json()

                    if not data:
                        break

                    # Filter by date if date_cutoff is provided
                    filtered_prs = data
                    if date_cutoff:
                        filtered_prs = []
                        for pr in data:
                            created_at = datetime.fromisoformat(
                                pr['created_at'].replace('Z', '+00:00')
                            )
                            if created_at >= date_cutoff:
                                filtered_prs.append(pr)

                        # If all PRs in this page are older than cutoff, stop
                        if not filtered_prs and data:
                            oldest_pr = data[-1]
                            oldest_date = datetime.fromisoformat(
                                oldest_pr['created_at'].replace('Z', '+00:00')
                            )
                            if oldest_date < date_cutoff:
                                print(f"   📅 Reached PRs older than {date_cutoff.date()}, stopping...")
                                break

                    pull_requests.extend(filtered_prs)

                    if len(data) < per_page:
                        break

                    page += 1
                    print(f"   📄 Loaded {len(pull_requests)} PRs...")

                    # If we have a date cutoff and the last PR is older than cutoff, stop
                    if date_cutoff and data:
                        last_pr = data[-1]
                        last_date = datetime.fromisoformat(
                            last_pr['created_at'].replace('Z', '+00:00')
                        )
                        if last_date < date_cutoff:
                            print(f"   📅 Reached PRs older than {date_cutoff.date()}, stopping...")
                            break

        return pull_requests

    async def get_pr_review_comments(
        self,
        session: aiohttp.ClientSession,
        owner: str,
        repo: str,
        pr_number: int
    ) -> List[Dict[str, Any]]:
        """Get review comments for a specific PR."""
        comments = []
        page = 1
        per_page = 100

        while True:
            url = f"{self.base_url}/repos/{owner}/{repo}/pulls/{pr_number}/comments"
            params = {"per_page": per_page, "page": page}

            try:
                async with session.get(url, headers=self.headers, params=params) as response:
                    if response.status == 404:
                        break
                    elif response.status != 200:
                        logger.warning(f"Error fetching review comments for PR {pr_number}: {response.status}")
                        break

                    data = await response.json()

                    if not data:
                        break

                    # Mark these as review comments
                    review_comments = [
                        {**comment, "comment_type": "review"}
                        for comment in data
                    ]
                    comments.extend(review_comments)

                    if len(data) < per_page:
                        break

                    page += 1

            except Exception as e:
                logger.warning(f"Error fetching review comments for PR {pr_number}: {e}")
                break

        return comments

    async def get_pr_issue_comments(
        self,
        session: aiohttp.ClientSession,
        owner: str,
        repo: str,
        pr_number: int
    ) -> List[Dict[str, Any]]:
        """Get issue comments for a specific PR."""
        comments = []
        page = 1
        per_page = 100

        while True:
            url = f"{self.base_url}/repos/{owner}/{repo}/issues/{pr_number}/comments"
            params = {"per_page": per_page, "page": page}

            try:
                async with session.get(url, headers=self.headers, params=params) as response:
                    if response.status == 404:
                        break
                    elif response.status != 200:
                        logger.warning(f"Error fetching issue comments for PR {pr_number}: {response.status}")
                        break

                    data = await response.json()

                    if not data:
                        break

                    # Mark these as issue comments
                    issue_comments = [
                        {**comment, "comment_type": "issue"}
                        for comment in data
                    ]
                    comments.extend(issue_comments)

                    if len(data) < per_page:
                        break

                    page += 1

            except Exception as e:
                logger.warning(f"Error fetching issue comments for PR {pr_number}: {e}")
                break

        return comments

    async def save_comment(self, comment: Dict[str, Any], pr_number: int, output_dir: Path) -> None:
        """Save a comment to a JSON file."""
        filename = f"pr_{pr_number}_{comment['comment_type']}_comment_{comment['id']}.json"
        filepath = output_dir / filename

        # Add metadata
        comment_data = {
            **comment,
            "metadata": {
                "fetched_at": datetime.now().isoformat(),
                "pr_number": pr_number,
                "comment_type": comment['comment_type']
            }
        }

        async with aiofiles.open(filepath, 'w') as f:
            await f.write(json.dumps(comment_data, indent=2, ensure_ascii=False))

    async def get_rate_limit(self) -> Optional[Dict[str, Any]]:
        """Get current rate limit status."""
        try:
            async with aiohttp.ClientSession() as session:
                url = f"{self.base_url}/rate_limit"
                async with session.get(url, headers=self.headers) as response:
                    if response.status == 200:
                        return await response.json()
        except Exception as e:
            logger.warning(f"Could not fetch rate limit info: {e}")
        return None

    async def display_rate_limit(self) -> None:
        """Display rate limit information."""
        rate_limit = await self.get_rate_limit()
        if rate_limit and 'rate' in rate_limit:
            rate = rate_limit['rate']
            reset_time = datetime.fromtimestamp(rate['reset'])
            print(f"📊 Rate limit: {rate['remaining']}/{rate['limit']} requests remaining")
            print(f"⏰ Resets at: {reset_time.strftime('%Y-%m-%d %H:%M:%S')}")

    async def test_repository_access(self, owner: str, repo: str) -> bool:
        """Test if repository is accessible."""
        try:
            async with aiohttp.ClientSession() as session:
                url = f"{self.base_url}/repos/{owner}/{repo}"
                async with session.get(url, headers=self.headers) as response:
                    if response.status == 200:
                        repo_data = await response.json()
                        print(f"✅ Repository {owner}/{repo} is accessible")
                        print(f"   📝 Description: {repo_data.get('description', 'No description')}")
                        print(f"   🌟 Stars: {repo_data.get('stargazers_count', 0)}")
                        print(f"   🍴 Forks: {repo_data.get('forks_count', 0)}")
                        print(f"   📅 Created: {repo_data.get('created_at', 'N/A')}")
                        return True
                    elif response.status == 404:
                        print(f"❌ Repository {owner}/{repo} not found")
                        return False
                    elif response.status == 403:
                        print(f"❌ Access denied to repository {owner}/{repo}")
                        return False
                    else:
                        print(f"❌ Error accessing repository: {response.status}")
                        return False
        except Exception as e:
            print(f"❌ Error testing repository access: {e}")
            return False
