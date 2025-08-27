"""
AI Comment Analyzer - Extract meaningful rules from PR comments and their context using AI agents
"""

import asyncio
import json
import logging
import os
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

import aiofiles
import aiohttp

logger = logging.getLogger(__name__)


class AICommentAnalyzer:
    """Analyzes PR comments and their context to extract meaningful AI rules using AI agents."""

    def __init__(self, github_token: str, ai_provider: str = "openai", ai_api_key: Optional[str] = None):
        """
        Initialize the AI analyzer.

        Args:
            github_token: GitHub personal access token for API access
            ai_provider: AI provider to use ("openai", "anthropic", or "local")
            ai_api_key: API key for the AI provider (optional, will check env vars)
        """
        self.github_token = github_token
        self.ai_provider = ai_provider.lower()
        self.ai_api_key = ai_api_key or self._get_ai_api_key()

        self.base_url = "https://api.github.com"
        self.headers = {
            "Authorization": f"token {github_token}",
            "Accept": "application/vnd.github.v3+json",
            "User-Agent": "GitHub-Comments-AI-Analyzer/1.0"
        }

    def _get_ai_api_key(self) -> Optional[str]:
        """Get AI API key from environment variables."""
        if self.ai_provider == "openai":
            return os.getenv("OPENAI_API_KEY")
        elif self.ai_provider == "anthropic":
            return os.getenv("ANTHROPIC_API_KEY")
        return None

    async def analyze_repository_comments(
        self,
        owner: str,
        repo: str,
        comments_dir: Path,
        output_dir: Optional[Path] = None
    ) -> Dict[str, Any]:
        """
        Analyze all comments in a repository directory and extract AI rules using AI agents.

        Args:
            owner: Repository owner
            repo: Repository name
            comments_dir: Directory containing the fetched comments
            output_dir: Custom output directory for AI rules

        Returns:
            Analysis results dictionary
        """
        print(f"\n🤖 Starting AI analysis for {owner}/{repo}...")

        # Setup output directory
        if output_dir is None:
            output_dir = comments_dir.parent / "_ai-rules" / datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
        output_dir.mkdir(parents=True, exist_ok=True)

        # Find all comment files
        comment_files = list(comments_dir.glob("*.json"))
        print(f"📊 Found {len(comment_files)} comment files to analyze")

        if not comment_files:
            print("⚠️  No comment files found for analysis")
            return {"rules_count": 0, "output_dir": str(output_dir)}

        # Collect all comments with their full context
        print("🔍 Collecting comment context...")
        all_comments_with_context = await self._collect_all_comments_with_context(
            owner, repo, comment_files
        )

        if not all_comments_with_context:
            print("⚠️  No valid comments with context found")
            return {"rules_count": 0, "output_dir": str(output_dir)}

        print(f"📋 Collected {len(all_comments_with_context)} comments with full context")

        # Send all data to AI agent for analysis
        print("🧠 Sending data to AI agent for rule extraction...")
        ai_rules = await self._extract_rules_with_ai_agent(
            owner, repo, all_comments_with_context
        )

        # Save rules as instructions.md
        instructions_file = output_dir / "instructions.md"
        await self._save_instructions_markdown(ai_rules, instructions_file, owner, repo)

        # Also save as JSON for programmatic access
        json_file = output_dir / "rules.json"
        await self._save_rules_json(ai_rules, json_file, owner, repo)

        print(f"✅ AI analysis completed! Generated comprehensive instructions")
        print(f"📁 Instructions saved to: {instructions_file}")
        print(f"📁 JSON rules saved to: {json_file}")

        return {
            "rules_count": len(ai_rules.get("rules", [])),
            "categories": ai_rules.get("categories", []),
            "output_dir": str(output_dir),
            "instructions_file": str(instructions_file),
            "json_file": str(json_file)
        }

    async def _collect_all_comments_with_context(
        self,
        owner: str,
        repo: str,
        comment_files: List[Path]
    ) -> List[Dict[str, Any]]:
        """Collect all comments with their full PR context, code changes, and file content."""

        comments_with_context = []
        pr_contexts = {}  # Cache PR contexts to avoid duplicate API calls

        async with aiohttp.ClientSession() as session:
            for comment_file in comment_files:
                try:
                    # Load comment data
                    async with aiofiles.open(comment_file, 'r') as f:
                        comment_data = json.loads(await f.read())

                    pr_number = comment_data.get('metadata', {}).get('pr_number')
                    if not pr_number:
                        continue

                    # Get or fetch PR context
                    if pr_number not in pr_contexts:
                        pr_contexts[pr_number] = await self._get_comprehensive_pr_context(
                            session, owner, repo, pr_number
                        )

                    pr_context = pr_contexts[pr_number]
                    if not pr_context:
                        continue

                    # Extract comment-specific context
                    comment_context = await self._extract_detailed_comment_context(
                        session, owner, repo, comment_data, pr_context
                    )

                    # Combine everything
                    full_context = {
                        "comment": comment_data,
                        "comment_context": comment_context,
                        "pr_context": pr_context,
                        "repository": {"owner": owner, "name": repo}
                    }

                    comments_with_context.append(full_context)

                except Exception as e:
                    logger.warning(f"Error processing comment file {comment_file}: {e}")

        return comments_with_context

    async def _get_comprehensive_pr_context(
        self,
        session: aiohttp.ClientSession,
        owner: str,
        repo: str,
        pr_number: int
    ) -> Optional[Dict[str, Any]]:
        """Get comprehensive PR context including files, diffs, and metadata."""

        try:
            # Get PR details
            pr_url = f"{self.base_url}/repos/{owner}/{repo}/pulls/{pr_number}"
            async with session.get(pr_url, headers=self.headers) as response:
                if response.status != 200:
                    return None
                pr_data = await response.json()

            # Get files changed in the PR
            files_url = f"{self.base_url}/repos/{owner}/{repo}/pulls/{pr_number}/files"
            async with session.get(files_url, headers=self.headers) as response:
                if response.status != 200:
                    return None
                files_data = await response.json()

            # Get commits for more context
            commits_url = f"{self.base_url}/repos/{owner}/{repo}/pulls/{pr_number}/commits"
            async with session.get(commits_url, headers=self.headers) as response:
                commits_data = await response.json() if response.status == 200 else []

            return {
                "pr": pr_data,
                "files": files_data,
                "commits": commits_data,
                "metadata": {
                    "title": pr_data.get("title", ""),
                    "description": pr_data.get("body", ""),
                    "labels": [label["name"] for label in pr_data.get("labels", [])],
                    "state": pr_data.get("state"),
                    "created_at": pr_data.get("created_at"),
                    "merged_at": pr_data.get("merged_at"),
                    "author": pr_data.get("user", {}).get("login"),
                    "file_extensions": list(set(
                        Path(f["filename"]).suffix.lower()
                        for f in files_data
                        if "filename" in f and Path(f["filename"]).suffix
                    )),
                    "files_changed": len(files_data),
                    "additions": sum(f.get("additions", 0) for f in files_data),
                    "deletions": sum(f.get("deletions", 0) for f in files_data)
                }
            }

        except Exception as e:
            logger.error(f"Error getting comprehensive PR context for {pr_number}: {e}")
            return None

    async def _extract_detailed_comment_context(
        self,
        session: aiohttp.ClientSession,
        owner: str,
        repo: str,
        comment: Dict[str, Any],
        pr_context: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Extract detailed context for a specific comment including surrounding code."""

        context = {
            "comment_type": comment.get("comment_type"),
            "comment_body": comment.get("body", ""),
            "created_at": comment.get("created_at"),
            "file_path": None,
            "line_number": None,
            "diff_hunk": None,
            "surrounding_code": None,
            "file_content": None
        }

        # For review comments, get detailed file and line context
        if comment.get("comment_type") == "review":
            file_path = comment.get("path")
            line_number = comment.get("line") or comment.get("original_line")
            diff_hunk = comment.get("diff_hunk")

            context.update({
                "file_path": file_path,
                "line_number": line_number,
                "diff_hunk": diff_hunk,
                "position": comment.get("position"),
                "original_position": comment.get("original_position")
            })

            # Try to get surrounding code context
            if file_path and line_number:
                context["surrounding_code"] = await self._get_surrounding_code_context(
                    session, owner, repo, pr_context, file_path, line_number
                )

        return context

    async def _get_surrounding_code_context(
        self,
        session: aiohttp.ClientSession,
        owner: str,
        repo: str,
        pr_context: Dict[str, Any],
        file_path: str,
        line_number: int,
        context_lines: int = 10
    ) -> Optional[str]:
        """Get surrounding code context for a specific line in a file."""

        try:
            # Get the file content from the PR's head commit
            pr_data = pr_context.get("pr", {})
            sha = pr_data.get("head", {}).get("sha")

            if not sha:
                return None

            # Get file content at the specific commit
            file_url = f"{self.base_url}/repos/{owner}/{repo}/contents/{file_path}?ref={sha}"
            async with session.get(file_url, headers=self.headers) as response:
                if response.status != 200:
                    return None

                file_data = await response.json()
                if file_data.get("encoding") == "base64":
                    import base64
                    content = base64.b64decode(file_data["content"]).decode("utf-8", errors="ignore")
                    lines = content.splitlines()

                    # Extract surrounding lines
                    start_line = max(0, line_number - context_lines - 1)
                    end_line = min(len(lines), line_number + context_lines)

                    surrounding_lines = []
                    for i in range(start_line, end_line):
                        line_marker = ">>> " if i == line_number - 1 else "    "
                        surrounding_lines.append(f"{line_marker}{i+1:4d}: {lines[i]}")

                    return "\n".join(surrounding_lines)

        except Exception as e:
            logger.warning(f"Error getting surrounding code context: {e}")

        return None

    async def _extract_rules_with_ai_agent(
        self,
        owner: str,
        repo: str,
        comments_with_context: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """Send all comments and context to AI agent for comprehensive rule extraction."""

        if not self.ai_api_key:
            logger.warning("No AI API key found, falling back to simple rule extraction")
            return await self._fallback_rule_extraction(comments_with_context)

        # Prepare the prompt with all context
        prompt = self._create_comprehensive_prompt(owner, repo, comments_with_context)

        try:
            if self.ai_provider == "openai":
                return await self._call_openai_api(prompt)
            elif self.ai_provider == "anthropic":
                return await self._call_anthropic_api(prompt)
            else:
                # Fallback to simple extraction
                return await self._fallback_rule_extraction(comments_with_context)

        except Exception as e:
            logger.error(f"Error calling AI API: {e}")
            return await self._fallback_rule_extraction(comments_with_context)

    def _create_comprehensive_prompt(
        self,
        owner: str,
        repo: str,
        comments_with_context: List[Dict[str, Any]]
    ) -> str:
        """Create a comprehensive prompt for the AI agent with all context."""

        prompt = f"""# Code Review Analysis Task

You are analyzing PR comments from the repository {owner}/{repo} to extract meaningful, actionable coding rules and best practices.

## Your Task
Analyze all the provided PR comments along with their context (code changes, file information, surrounding code) and extract the most valuable and repeatedly mentioned coding rules, best practices, and guidelines.

## Guidelines for Rule Extraction
1. Focus on rules that appear multiple times or are clearly important
2. Prioritize actionable advice over general observations
3. Include specific technical details when available
4. Categorize rules by type (security, performance, style, etc.)
5. Consider the file type and programming language context
6. Extract both positive patterns (what to do) and negative patterns (what to avoid)

## Data Analysis
Total Comments to Analyze: {len(comments_with_context)}

"""

        # Add comment data with context
        for i, item in enumerate(comments_with_context):
            comment = item["comment"]
            pr_context = item["pr_context"]
            comment_context = item["comment_context"]

            prompt += f"""
### Comment {i+1}
**PR #{pr_context.get('pr', {}).get('number')}**: {pr_context.get('metadata', {}).get('title', 'N/A')}
**File**: {comment_context.get('file_path', 'N/A')}
**Line**: {comment_context.get('line_number', 'N/A')}
**Comment Type**: {comment_context.get('comment_type', 'N/A')}

**Comment Text**:
{comment.get('body', 'N/A')}

**Code Context**:
```
{comment_context.get('diff_hunk', 'N/A')}
```

**Surrounding Code**:
```
{comment_context.get('surrounding_code', 'N/A')}
```

**PR Context**:
- Labels: {', '.join(pr_context.get('metadata', {}).get('labels', []))}
- Files Changed: {pr_context.get('metadata', {}).get('files_changed', 0)}
- File Extensions: {', '.join(pr_context.get('metadata', {}).get('file_extensions', []))}

---
"""

        prompt += """

## Required Output Format
Please respond with a JSON object containing:

```json
{
  "summary": "Brief summary of the analysis",
  "total_patterns_found": number,
  "categories": ["category1", "category2", ...],
  "rules": [
    {
      "id": "unique_rule_id",
      "title": "Clear, actionable rule title",
      "description": "Detailed explanation of the rule",
      "category": "category_name",
      "priority": "high|medium|low",
      "applies_to": ["file_extensions", "or", "contexts"],
      "examples": {
        "good": "Example of following the rule",
        "bad": "Example of violating the rule"
      },
      "reasoning": "Why this rule is important",
      "frequency": number_of_occurrences,
      "confidence": 0.0_to_1.0
    }
  ]
}
```

Focus on extracting 10-20 high-quality, actionable rules that would be most valuable for developers working on this codebase.

## Important JSON Response Requirements:
- Your response MUST be valid JSON that can be parsed by json.loads()
- All string values must be properly escaped
- Numbers should be actual numbers, not strings
- Use exactly the field names shown above
- The "rules" field must be an array of rule objects
- Each rule must have all the specified fields
"""

        return prompt

    async def _call_openai_api(self, prompt: str) -> Dict[str, Any]:
        """Call OpenAI API for rule extraction."""

        try:
            import openai

            # Initialize OpenAI client
            client = openai.AsyncOpenAI(api_key=self.ai_api_key)

            # Determine the best model to use
            model = os.getenv("OPENAI_MODEL", "gpt-4o")

            # Call the API with retry logic
            max_retries = 3
            for attempt in range(max_retries):
                try:
                    response = await client.chat.completions.create(
                        model=model,
                        messages=[
                            {
                                "role": "system",
                                "content": "You are an expert code reviewer and software engineering consultant. "
                                           "Analyze PR comments and extract actionable coding rules and best practices. "
                                           "Always respond with valid JSON in the exact format requested."
                            },
                            {
                                "role": "user",
                                "content": prompt
                            }
                        ],
                        temperature=0.1,  # Low temperature for more consistent, factual responses
                        max_tokens=4000,  # Enough for comprehensive rule extraction
                        response_format={"type": "json_object"}  # Ensure JSON response
                    )
                    break  # Success, exit retry loop

                except openai.RateLimitError as e:
                    if attempt < max_retries - 1:
                        wait_time = 2 ** attempt  # Exponential backoff
                        logger.warning(f"Rate limit hit, waiting {wait_time}s before retry {attempt + 1}/{max_retries}")
                        await asyncio.sleep(wait_time)
                        continue
                    else:
                        raise e
                except openai.APIError as e:
                    logger.error(f"OpenAI API error on attempt {attempt + 1}: {e}")
                    if attempt < max_retries - 1:
                        await asyncio.sleep(1)
                        continue
                    else:
                        raise e

            # Parse the JSON response
            content = response.choices[0].message.content
            if not content:
                logger.warning("Empty response from OpenAI API")
                return await self._fallback_rule_extraction([])

            try:
                result = json.loads(content)

                # Validate the response structure
                if not isinstance(result, dict):
                    logger.warning("OpenAI response is not a dictionary")
                    return await self._fallback_rule_extraction([])

                # Ensure required fields exist
                if "rules" not in result:
                    result["rules"] = []
                if "summary" not in result:
                    result["summary"] = "AI analysis completed"
                if "categories" not in result:
                    result["categories"] = list(set(rule.get("category", "general") for rule in result["rules"]))
                if "total_patterns_found" not in result:
                    result["total_patterns_found"] = len(result["rules"])

                logger.info(f"Successfully extracted {len(result.get('rules', []))} rules from OpenAI")
                return result
            except json.JSONDecodeError as json_error:
                logger.error(f"Failed to parse OpenAI JSON response: {json_error}")
                logger.debug(f"Raw response: {content[:500]}...")
                return await self._fallback_rule_extraction([])

        except ImportError:
            logger.error("OpenAI package not installed. Install with: pip install openai")
            return await self._fallback_rule_extraction([])
        except Exception as e:
            logger.error(f"OpenAI API error: {e}")
            return await self._fallback_rule_extraction([])

    async def _call_anthropic_api(self, prompt: str) -> Dict[str, Any]:
        """Call Anthropic API for rule extraction."""

        try:
            # This would require the anthropic package
            # For now, return a fallback response
            logger.warning("Anthropic API not implemented yet, using fallback")
            return await self._fallback_rule_extraction([])
        except Exception as e:
            logger.error(f"Anthropic API error: {e}")
            return await self._fallback_rule_extraction([])

    async def _fallback_rule_extraction(self, comments_with_context: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Fallback rule extraction using simple pattern matching."""

        rules = []
        rule_patterns = {}

        for item in comments_with_context:
            comment = item.get("comment", {})
            comment_body = comment.get("body", "").lower()

            # Simple pattern detection
            if any(keyword in comment_body for keyword in ["should use", "consider", "prefer", "instead of"]):
                pattern_key = "code_improvement"
                if pattern_key not in rule_patterns:
                    rule_patterns[pattern_key] = []
                rule_patterns[pattern_key].append(item)

            if any(keyword in comment_body for keyword in ["security", "vulnerability", "unsafe"]):
                pattern_key = "security"
                if pattern_key not in rule_patterns:
                    rule_patterns[pattern_key] = []
                rule_patterns[pattern_key].append(item)

            if any(keyword in comment_body for keyword in ["performance", "slow", "optimize"]):
                pattern_key = "performance"
                if pattern_key not in rule_patterns:
                    rule_patterns[pattern_key] = []
                rule_patterns[pattern_key].append(item)

        # Generate rules from patterns
        rule_id = 1
        for pattern_type, items in rule_patterns.items():
            if len(items) >= 2:  # Only include patterns that appear multiple times
                rule = {
                    "id": f"rule_{rule_id}",
                    "title": f"{pattern_type.replace('_', ' ').title()} Guidelines",
                    "description": f"Multiple comments suggest following {pattern_type} best practices",
                    "category": pattern_type,
                    "priority": "medium",
                    "applies_to": ["general"],
                    "examples": {
                        "good": "Follow the suggested practices",
                        "bad": "Ignore the suggested practices"
                    },
                    "reasoning": f"Appears {len(items)} times in code reviews",
                    "frequency": len(items),
                    "confidence": 0.7
                }
                rules.append(rule)
                rule_id += 1

        return {
            "summary": f"Extracted {len(rules)} rules using pattern matching fallback",
            "total_patterns_found": len(rule_patterns),
            "categories": list(rule_patterns.keys()),
            "rules": rules
        }

    async def _save_instructions_markdown(
        self,
        ai_rules: Dict[str, Any],
        output_file: Path,
        owner: str,
        repo: str
    ) -> None:
        """Save AI rules as a markdown instructions file."""

        content = f"""# Code Review Instructions for {owner}/{repo}

## Overview
{ai_rules.get('summary', 'Generated automatically from PR comment analysis')}

**Total Patterns Found**: {ai_rules.get('total_patterns_found', 0)}
**Categories**: {', '.join(ai_rules.get('categories', []))}
**Generated**: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}

---

"""

        # Group rules by category
        rules_by_category = {}
        for rule in ai_rules.get('rules', []):
            category = rule.get('category', 'general')
            if category not in rules_by_category:
                rules_by_category[category] = []
            rules_by_category[category].append(rule)

        # Generate markdown for each category
        for category, rules in rules_by_category.items():
            content += f"## {category.replace('_', ' ').title()}\n\n"

            for rule in rules:
                priority_emoji = {"high": "🔴", "medium": "🟡", "low": "🟢"}.get(rule.get('priority', 'medium'), '🟡')

                content += f"### {priority_emoji} {rule.get('title', 'Untitled Rule')}\n\n"
                content += f"**Priority**: {rule.get('priority', 'medium').title()}  \n"
                content += f"**Applies to**: {', '.join(rule.get('applies_to', ['general']))}  \n"
                content += f"**Frequency**: {rule.get('frequency', 1)} occurrences  \n"
                content += f"**Confidence**: {rule.get('confidence', 0.5):.1%}  \n\n"

                content += f"**Description**:  \n{rule.get('description', 'No description available')}\n\n"

                if rule.get('reasoning'):
                    content += f"**Why this matters**:  \n{rule.get('reasoning')}\n\n"

                examples = rule.get('examples', {})
                if examples.get('good') or examples.get('bad'):
                    content += "**Examples**:\n\n"

                    if examples.get('good'):
                        content += f"✅ **Good**:  \n```\n{examples['good']}\n```\n\n"

                    if examples.get('bad'):
                        content += f"❌ **Avoid**:  \n```\n{examples['bad']}\n```\n\n"

                content += "---\n\n"

        # Add footer
        content += f"""
## Usage Notes

1. These instructions were automatically generated from analysis of PR comments
2. Focus on high-priority (🔴) and frequently occurring rules
3. Consider the confidence score when applying rules
4. Update and refine these instructions as the codebase evolves

**Last Updated**: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
**Repository**: {owner}/{repo}
"""

        async with aiofiles.open(output_file, 'w') as f:
            await f.write(content)

    async def _save_rules_json(
        self,
        ai_rules: Dict[str, Any],
        output_file: Path,
        owner: str,
        repo: str
    ) -> None:
        """Save AI rules as JSON for programmatic access."""

        json_data = {
            "metadata": {
                "repository": {"owner": owner, "name": repo},
                "generated_at": datetime.now().isoformat(),
                "generator": "ai_comment_analyzer",
                "version": "1.0"
            },
            **ai_rules
        }

        async with aiofiles.open(output_file, 'w') as f:
            await f.write(json.dumps(json_data, indent=2, ensure_ascii=False))
