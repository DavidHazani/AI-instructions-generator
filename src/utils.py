"""
Utility functions for the GitHub Comments Fetcher Python version.
"""

import json
import re
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, Dict, List, Optional

import aiofiles


async def analyze_comments(comments_dir: str) -> Dict[str, Any]:
    """
    Analyze saved comments and generate a summary report.

    Args:
        comments_dir: Directory containing saved comments

    Returns:
        Dictionary with analysis statistics
    """
    try:
        stats = {
            "total_comments": 0,
            "comment_types": {"review": 0, "issue": 0},
            "pr_numbers": set(),
            "date_range": {"earliest": None, "latest": None},
            "avg_comment_length": 0,
            "total_length": 0
        }

        comments_path = Path(comments_dir)
        if not comments_path.exists():
            raise Exception(f"Directory {comments_dir} does not exist")

        json_files = list(comments_path.glob("*.json"))

        for file_path in json_files:
            async with aiofiles.open(file_path, 'r') as f:
                content = await f.read()
                comment = json.loads(content)

            stats["total_comments"] += 1

            # Count comment types
            if comment.get("comment_type"):
                comment_type = comment["comment_type"]
                if comment_type in stats["comment_types"]:
                    stats["comment_types"][comment_type] += 1

            # Track PR numbers
            if comment.get("metadata", {}).get("pr_number"):
                stats["pr_numbers"].add(comment["metadata"]["pr_number"])

            # Track dates
            if comment.get("created_at"):
                created_at = datetime.fromisoformat(
                    comment["created_at"].replace('Z', '+00:00')
                )
                if not stats["date_range"]["earliest"] or created_at < stats["date_range"]["earliest"]:
                    stats["date_range"]["earliest"] = created_at
                if not stats["date_range"]["latest"] or created_at > stats["date_range"]["latest"]:
                    stats["date_range"]["latest"] = created_at

            # Track comment length
            if comment.get("body"):
                stats["total_length"] += len(comment["body"])

        stats["avg_comment_length"] = (
            round(stats["total_length"] / stats["total_comments"])
            if stats["total_comments"] > 0 else 0
        )

        # Calculate date span
        date_span = 0
        if stats["date_range"]["earliest"] and stats["date_range"]["latest"]:
            date_span = (stats["date_range"]["latest"] - stats["date_range"]["earliest"]).days

        return {
            **stats,
            "pr_numbers": len(stats["pr_numbers"]),
            "date_range": {
                "earliest": stats["date_range"]["earliest"].date().isoformat() if stats["date_range"]["earliest"] else None,
                "latest": stats["date_range"]["latest"].date().isoformat() if stats["date_range"]["latest"] else None,
                "span": date_span
            }
        }

    except Exception as error:
        raise Exception(f"Failed to analyze comments: {error}")


async def search_comments(
    comments_dir: str,
    keyword: str,
    case_sensitive: bool = False
) -> List[Dict[str, Any]]:
    """
    Search comments by keyword.

    Args:
        comments_dir: Directory containing saved comments
        keyword: Keyword to search for
        case_sensitive: Whether search should be case sensitive

    Returns:
        List of matching comments with metadata
    """
    try:
        results = []
        comments_path = Path(comments_dir)

        if not comments_path.exists():
            raise Exception(f"Directory {comments_dir} does not exist")

        json_files = list(comments_path.glob("*.json"))

        for file_path in json_files:
            async with aiofiles.open(file_path, 'r') as f:
                content = await f.read()
                comment = json.loads(content)

            body = comment.get("body", "")
            if not body:
                continue

            search_text = body if case_sensitive else body.lower()
            search_keyword = keyword if case_sensitive else keyword.lower()

            if search_keyword in search_text:
                preview = body[:200] + ("..." if len(body) > 200 else "")
                results.append({
                    "file": file_path.name,
                    "pr_number": comment.get("metadata", {}).get("pr_number"),
                    "comment_type": comment.get("comment_type"),
                    "created_at": comment.get("created_at"),
                    "url": comment.get("html_url"),
                    "preview": preview
                })

        return results

    except Exception as error:
        raise Exception(f"Failed to search comments: {error}")


async def export_to_single_file(comments_dir: str, output_file: str) -> Dict[str, Any]:
    """
    Export comments to a single consolidated JSON file.

    Args:
        comments_dir: Directory containing saved comments
        output_file: Output file path

    Returns:
        Export metadata
    """
    try:
        all_comments = []
        comments_path = Path(comments_dir)

        if not comments_path.exists():
            raise Exception(f"Directory {comments_dir} does not exist")

        json_files = list(comments_path.glob("*.json"))

        for file_path in json_files:
            async with aiofiles.open(file_path, 'r') as f:
                content = await f.read()
                comment = json.loads(content)
                all_comments.append(comment)

        # Sort by creation date
        all_comments.sort(key=lambda x: x.get("created_at", ""))

        export_data = {
            "metadata": {
                "export_date": datetime.now().isoformat(),
                "total_comments": len(all_comments),
                "source_directory": str(comments_path)
            },
            "comments": all_comments
        }

        async with aiofiles.open(output_file, 'w') as f:
            await f.write(json.dumps(export_data, indent=2, ensure_ascii=False))

        return export_data["metadata"]

    except Exception as error:
        raise Exception(f"Failed to export comments: {error}")


def validate_github_token(token: str) -> Dict[str, Any]:
    """
    Validate GitHub token format.

    Args:
        token: GitHub token to validate

    Returns:
        Validation result
    """
    if not token:
        return {"valid": False, "message": "Token is required"}

    # Token patterns for different types
    token_patterns = [
        r"^ghp_[a-zA-Z0-9]{36}$",      # Classic PAT
        r"^github_pat_[a-zA-Z0-9_]{82}$",  # Fine-grained PAT
        r"^ghs_[a-zA-Z0-9]{36}$"       # GitHub App token
    ]

    is_valid_format = any(re.match(pattern, token) for pattern in token_patterns)

    if not is_valid_format:
        return {
            "valid": False,
            "message": "Token format appears invalid. Expected format: ghp_* (classic) or github_pat_* (fine-grained)"
        }

    return {"valid": True, "message": "Token format appears valid"}


def format_file_size(bytes_size: int) -> str:
    """
    Format file size in human readable format.

    Args:
        bytes_size: File size in bytes

    Returns:
        Formatted file size string
    """
    sizes = ['Bytes', 'KB', 'MB', 'GB']
    if bytes_size == 0:
        return '0 Bytes'

    i = 0
    while bytes_size >= 1024 and i < len(sizes) - 1:
        bytes_size /= 1024
        i += 1

    return f"{round(bytes_size * 100) / 100} {sizes[i]}"


async def get_directory_size(dir_path: str) -> int:
    """
    Get directory size.

    Args:
        dir_path: Directory path

    Returns:
        Total size in bytes
    """
    try:
        total_size = 0
        path = Path(dir_path)

        if not path.exists():
            return 0

        for file_path in path.rglob('*'):
            if file_path.is_file():
                total_size += file_path.stat().st_size

        return total_size
    except Exception:
        return 0


def get_date_cutoff(days: int) -> Optional[datetime]:
    """
    Calculate date range for filtering.

    Args:
        days: Number of days back from now

    Returns:
        Cutoff date or None if invalid
    """
    if not days or days <= 0:
        return None

    return datetime.now() - timedelta(days=days)


def format_date(date: Optional[datetime]) -> str:
    """
    Format date for display.

    Args:
        date: Date to format

    Returns:
        Formatted date string
    """
    if not date:
        return 'N/A'
    return date.date().isoformat()


def get_time_ago(date_str: Optional[str]) -> str:
    """
    Get human-readable time difference.

    Args:
        date_str: ISO date string to compare with now

    Returns:
        Human-readable difference
    """
    if not date_str:
        return 'N/A'

    try:
        date = datetime.fromisoformat(date_str.replace('Z', '+00:00'))
        now = datetime.now(date.tzinfo)
        diff = now - date

        days = diff.days
        hours = diff.seconds // 3600
        minutes = (diff.seconds % 3600) // 60

        if days == 0:
            if hours == 0:
                return f"{minutes} minute{'s' if minutes != 1 else ''} ago"
            return f"{hours} hour{'s' if hours != 1 else ''} ago"
        elif days == 1:
            return "1 day ago"
        elif days < 30:
            return f"{days} days ago"
        elif days < 365:
            months = days // 30
            return f"{months} month{'s' if months != 1 else ''} ago"
        else:
            years = days // 365
            return f"{years} year{'s' if years != 1 else ''} ago"

    except Exception:
        return 'N/A'
