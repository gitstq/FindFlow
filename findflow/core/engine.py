"""
FindFlow Engine - Core search orchestration engine.

Coordinates channels, matchers, sorting, and output formatting.
"""

import json
import os
import sys
import time
from pathlib import Path
from typing import List, Optional, Dict, Any

from findflow.core.matcher import MatcherFactory, MatchResult


# ANSI color codes
class Colors:
    """Terminal color codes for output formatting."""

    RESET = "\033[0m"
    BOLD = "\033[1m"
    DIM = "\033[2m"
    RED = "\033[91m"
    GREEN = "\033[92m"
    YELLOW = "\033[93m"
    BLUE = "\033[94m"
    MAGENTA = "\033[95m"
    CYAN = "\033[96m"
    WHITE = "\033[97m"
    BG_BLUE = "\033[44m"

    @classmethod
    def disable(cls):
        """Disable all colors (for --no-color or non-TTY output)."""
        cls.RESET = ""
        cls.BOLD = ""
        cls.DIM = ""
        cls.RED = ""
        cls.GREEN = ""
        cls.YELLOW = ""
        cls.BLUE = ""
        cls.MAGENTA = ""
        cls.CYAN = ""
        cls.WHITE = ""
        cls.BG_BLUE = ""


# File type extension mappings
FILE_TYPE_MAP = {
    "py": {".py", ".pyw", ".pyx", ".pyi"},
    "js": {".js", ".jsx", ".mjs", ".cjs"},
    "ts": {".ts", ".tsx", ".mts", ".cts"},
    "go": {".go"},
    "rs": {".rs"},
    "md": {".md", ".mdx", ".rst", ".txt"},
    "json": {".json", ".jsonl", ".json5"},
    "yaml": {".yaml", ".yml", ".toml"},
}

# Channel icon mappings
CHANNEL_ICONS = {
    "files": "📄",
    "dirs": "📁",
    "git": "📦",
    "docker": "🐳",
    "proc": "⚙️",
    "env": "🔧",
    "history": "📜",
    "ports": "🔌",
    "network": "🌐",
    "services": "🛡️",
    "package": "📦",
    "alias": "🔗",
    "custom": "⚙️",
    "stdin": "📥",
}


class FindFlowEngine:
    """
    Main search engine that orchestrates channels, matching, and output.

    Usage:
        engine = FindFlowEngine()
        results = engine.search("files", "config")
        engine.output(results)
    """

    def __init__(
        self,
        mode: str = "fuzzy",
        ignore_case: bool = True,
        limit: int = 20,
        output_format: str = "text",
        sort_by: str = "score",
        no_color: bool = False,
        no_icon: bool = False,
        recursive: bool = False,
        max_depth: int = 10,
        file_type: str = "all",
    ):
        self.mode = mode
        self.ignore_case = ignore_case
        self.limit = limit
        self.output_format = output_format
        self.sort_by = sort_by
        self.no_icon = no_icon
        self.recursive = recursive
        self.max_depth = max_depth
        self.file_type = file_type

        self.matcher = MatcherFactory.create(mode, ignore_case)

        if no_color or not sys.stdout.isatty():
            Colors.disable()

    def search(
        self,
        channel: str,
        query: str,
        channel_config: Optional[str] = None,
    ) -> List[MatchResult]:
        """
        Search using the specified channel.

        Args:
            channel: Channel name (files, dirs, git, docker, etc.)
            query: Search query pattern
            channel_config: Path to custom channel YAML config

        Returns:
            List of MatchResult sorted by score
        """
        # Import channel modules lazily
        from findflow.channels.registry import ChannelRegistry

        # Get items from channel
        if channel == "custom" and channel_config:
            items = ChannelRegistry.get_custom_items(channel_config)
        else:
            items = ChannelRegistry.get_items(
                channel,
                recursive=self.recursive,
                max_depth=self.max_depth,
                file_type=self.file_type,
            )

        if not items:
            return []

        # Filter by file type if applicable
        if channel in ("files",) and self.file_type != "all":
            extensions = FILE_TYPE_MAP.get(self.file_type, set())
            items = [item for item in items if any(item.endswith(ext) for ext in extensions)]

        return self.search_items(items, query)

    def search_items(self, items: List[str], query: str) -> List[MatchResult]:
        """
        Search a list of items with the current matcher.

        Args:
            items: List of strings to search through
            query: Search query pattern

        Returns:
            List of MatchResult sorted by score
        """
        if not items:
            return []

        results = self.matcher.match_all(query, items)

        # Apply sorting
        if self.sort_by == "name":
            results.sort(key=lambda r: r.text.lower())
        elif self.sort_by == "date":
            # For file-based results, sort by modification time
            results.sort(key=lambda r: self._get_mtime(r.text), reverse=True)
        elif self.sort_by == "size":
            results.sort(key=lambda r: self._get_size(r.text), reverse=True)
        # else: already sorted by score

        return results[:self.limit]

    def output(self, results: List[MatchResult]) -> None:
        """
        Format and output results.

        Args:
            results: List of MatchResult to output
        """
        if self.output_format == "json":
            self._output_json(results)
        elif self.output_format == "paths":
            self._output_paths(results)
        elif self.output_format == "count":
            self._output_count(results)
        else:
            self._output_text(results)

    def _output_text(self, results: List[MatchResult]) -> None:
        """Output results as formatted text with colors."""
        if not results:
            print(f"{Colors.DIM}No results found{Colors.RESET}")
            return

        width = os.get_terminal_size().columns if sys.stdout.isatty() else 80

        for i, result in enumerate(results):
            # Index number
            idx_str = f"{Colors.DIM}{i + 1:>3}{Colors.RESET}"

            # Score bar
            bar_len = int(result.score / 100 * 10)
            bar = f"{Colors.GREEN}{'█' * bar_len}{Colors.DIM}{'░' * (10 - bar_len)}{Colors.RESET}"
            score_str = f"{Colors.DIM}{result.score:>5.1f}{Colors.RESET}"

            # Highlighted text
            highlighted = self._highlight_match(result)

            # Truncate if needed
            max_text_len = width - 25 if sys.stdout.isatty() else 55
            if len(highlighted) > max_text_len:
                highlighted = highlighted[:max_text_len - 3] + f"{Colors.DIM}...{Colors.RESET}"

            print(f"  {idx_str}  {bar} {score_str}  {highlighted}")

        # Summary line
        print(
            f"\n  {Colors.DIM}─── {len(results)} result(s) "
            f"[{self.mode} mode] ───{Colors.RESET}"
        )

    def _highlight_match(self, result: MatchResult) -> str:
        """Highlight matched characters in the result text."""
        if not result.indices:
            return result.text

        highlighted = []
        matched_set = set(result.indices)

        for i, ch in enumerate(result.text):
            if i in matched_set:
                highlighted.append(f"{Colors.BOLD}{Colors.CYAN}{ch}{Colors.RESET}")
            else:
                highlighted.append(ch)

        return "".join(highlighted)

    def _output_json(self, results: List[MatchResult]) -> None:
        """Output results as JSON."""
        data = [
            {
                "text": r.text,
                "score": round(r.score, 2),
                "indices": r.indices,
                "matched": "".join(r.matched_parts),
            }
            for r in results
        ]
        print(json.dumps(data, indent=2, ensure_ascii=False))

    def _output_paths(self, results: List[MatchResult]) -> None:
        """Output only the matched text (paths mode)."""
        for result in results:
            print(result.text)

    def _output_count(self, results: List[MatchResult]) -> None:
        """Output only the count of results."""
        print(len(results))

    @staticmethod
    def _get_mtime(text: str) -> float:
        """Get modification time for a file path."""
        try:
            return os.path.getmtime(text)
        except (OSError, ValueError):
            return 0.0

    @staticmethod
    def _get_size(text: str) -> int:
        """Get file size."""
        try:
            return os.path.getsize(text)
        except (OSError, ValueError):
            return 0
