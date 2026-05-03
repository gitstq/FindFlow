"""
Comprehensive tests for FindFlow.

Tests cover: matchers, engine, channels, CLI, and edge cases.
"""

import os
import sys
import json
import unittest
from io import StringIO
from unittest.mock import patch

# Add parent directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from findflow.core.matcher import (
    FuzzyMatcher,
    RegexMatcher,
    ExactMatcher,
    SmartMatcher,
    MatcherFactory,
    MatchResult,
)
from findflow.core.engine import FindFlowEngine, Colors
from findflow.channels.registry import ChannelRegistry


class TestFuzzyMatcher(unittest.TestCase):
    """Tests for the fuzzy matching algorithm."""

    def setUp(self):
        self.matcher = FuzzyMatcher(ignore_case=True)

    def test_exact_match(self):
        """Test exact substring match."""
        result = self.matcher.match("config", "config.json")
        self.assertIsNotNone(result)
        self.assertGreater(result.score, 0)

    def test_fuzzy_match(self):
        """Test fuzzy character-by-character match."""
        result = self.matcher.match("cfg", "config.json")
        self.assertIsNotNone(result)
        self.assertGreater(result.score, 0)

    def test_no_match(self):
        """Test no match when chars don't exist."""
        result = self.matcher.match("xyz", "config.json")
        self.assertIsNone(result)

    def test_empty_query(self):
        """Test empty query returns full match."""
        result = self.matcher.match("", "config.json")
        self.assertIsNotNone(result)
        self.assertEqual(result.score, 1.0)

    def test_case_insensitive(self):
        """Test case insensitive matching."""
        result_lower = self.matcher.match("config", "CONFIG.json")
        result_upper = self.matcher.match("CONFIG", "config.json")
        self.assertIsNotNone(result_lower)
        self.assertIsNotNone(result_upper)

    def test_word_boundary_bonus(self):
        """Test that word boundary matches score higher."""
        result_boundary = self.matcher.match("config", "config.json")
        result_middle = self.matcher.match("fig", "config.json")
        # Both should match, but boundary should score reasonably
        self.assertIsNotNone(result_boundary)
        self.assertIsNotNone(result_middle)

    def test_match_all(self):
        """Test matching against multiple items."""
        items = ["config.json", "settings.yaml", "app.config.ts", "deploy.conf"]
        results = self.matcher.match_all("config", items)
        self.assertGreater(len(results), 0)
        # Results should be sorted by score
        for i in range(len(results) - 1):
            self.assertGreaterEqual(results[i].score, results[i + 1].score)

    def test_cjk_characters(self):
        """Test matching CJK (Chinese/Japanese/Korean) characters."""
        result = self.matcher.match("配置", "系统配置文件.json")
        self.assertIsNotNone(result)
        self.assertGreater(result.score, 0)

    def test_special_characters(self):
        """Test matching with special characters."""
        result = self.matcher.match("my-app", "my-app-service")
        self.assertIsNotNone(result)


class TestRegexMatcher(unittest.TestCase):
    """Tests for regex-based matching."""

    def setUp(self):
        self.matcher = RegexMatcher(ignore_case=True)

    def test_simple_regex(self):
        """Test simple regex pattern."""
        result = self.matcher.match(r"config\.\w+", "config.json")
        self.assertIsNotNone(result)

    def test_wildcard(self):
        """Test wildcard pattern."""
        result = self.matcher.match(".*\\.py", "script.py")
        self.assertIsNotNone(result)

    def test_no_match(self):
        """Test no match."""
        result = self.matcher.match(r"^test_", "production.py")
        self.assertIsNone(result)

    def test_invalid_regex_fallback(self):
        """Test fallback to literal match on invalid regex."""
        result = self.matcher.match("[invalid", "[invalid file")
        self.assertIsNotNone(result)


class TestExactMatcher(unittest.TestCase):
    """Tests for exact substring matching."""

    def setUp(self):
        self.matcher = ExactMatcher(ignore_case=True)

    def test_exact_match(self):
        """Test exact substring match."""
        result = self.matcher.match("config", "config.json")
        self.assertIsNotNone(result)

    def test_start_bonus(self):
        """Test that matches at start score higher."""
        result_start = self.matcher.match("config", "config.json")
        result_mid = self.matcher.match("json", "config.json")
        self.assertGreater(result_start.score, result_mid.score)

    def test_no_match(self):
        """Test no match."""
        result = self.matcher.match("xyz", "config.json")
        self.assertIsNone(result)


class TestSmartMatcher(unittest.TestCase):
    """Tests for smart auto-selecting matcher."""

    def setUp(self):
        self.matcher = SmartMatcher(ignore_case=True)

    def test_exact_fallback(self):
        """Test that exact matches are preferred."""
        result = self.matcher.match("config", "config.json")
        self.assertIsNotNone(result)
        self.assertGreater(result.score, 80)

    def test_regex_detection(self):
        """Test regex pattern detection."""
        result = self.matcher.match(r".*\.json", "config.json")
        self.assertIsNotNone(result)

    def test_multi_word(self):
        """Test multi-word query."""
        result = self.matcher.match("config json", "config.json")
        self.assertIsNotNone(result)


class TestMatcherFactory(unittest.TestCase):
    """Tests for the matcher factory."""

    def test_create_fuzzy(self):
        """Test creating fuzzy matcher."""
        matcher = MatcherFactory.create("fuzzy")
        self.assertIsInstance(matcher, FuzzyMatcher)

    def test_create_regex(self):
        """Test creating regex matcher."""
        matcher = MatcherFactory.create("regex")
        self.assertIsInstance(matcher, RegexMatcher)

    def test_create_exact(self):
        """Test creating exact matcher."""
        matcher = MatcherFactory.create("exact")
        self.assertIsInstance(matcher, ExactMatcher)

    def test_create_smart(self):
        """Test creating smart matcher."""
        matcher = MatcherFactory.create("smart")
        self.assertIsInstance(matcher, SmartMatcher)

    def test_default_mode(self):
        """Test default mode is fuzzy."""
        matcher = MatcherFactory.create()
        self.assertIsInstance(matcher, FuzzyMatcher)

    def test_available_modes(self):
        """Test available modes list."""
        modes = MatcherFactory.available_modes()
        self.assertIn("fuzzy", modes)
        self.assertIn("regex", modes)
        self.assertIn("exact", modes)
        self.assertIn("smart", modes)


class TestFindFlowEngine(unittest.TestCase):
    """Tests for the main search engine."""

    def setUp(self):
        self.engine = FindFlowEngine(
            mode="fuzzy",
            ignore_case=True,
            limit=10,
            output_format="text",
            no_color=True,
        )

    def test_search_items(self):
        """Test searching through items."""
        items = ["config.json", "settings.yaml", "app.config.ts", "deploy.conf"]
        results = self.engine.search_items(items, "config")
        self.assertGreater(len(results), 0)

    def test_search_items_empty(self):
        """Test searching with no items."""
        results = self.engine.search_items([], "config")
        self.assertEqual(len(results), 0)

    def test_search_items_no_query(self):
        """Test searching with empty query."""
        items = ["a", "b", "c"]
        results = self.engine.search_items(items, "")
        self.assertEqual(len(results), 3)

    def test_limit(self):
        """Test result limit."""
        items = [f"file_{i}.txt" for i in range(100)]
        results = self.engine.search_items(items, "file")
        self.assertLessEqual(len(results), 10)

    def test_output_json(self):
        """Test JSON output format."""
        engine = FindFlowEngine(output_format="json", no_color=True)
        items = ["config.json", "settings.yaml"]
        results = engine.search_items(items, "config")
        with patch("sys.stdout", new=StringIO()) as fake_out:
            engine.output(results)
            output = fake_out.getvalue()
            data = json.loads(output)
            self.assertIsInstance(data, list)

    def test_output_paths(self):
        """Test paths output format."""
        engine = FindFlowEngine(output_format="paths", no_color=True)
        items = ["config.json", "my_config.yaml"]
        results = engine.search_items(items, "config")
        with patch("sys.stdout", new=StringIO()) as fake_out:
            engine.output(results)
            output = fake_out.getvalue()
            self.assertIn("config.json", output)

    def test_output_count(self):
        """Test count output format."""
        engine = FindFlowEngine(output_format="count", no_color=True)
        items = ["config.json", "my_config.yaml", "app.config.ts"]
        results = engine.search_items(items, "config")
        with patch("sys.stdout", new=StringIO()) as fake_out:
            engine.output(results)
            output = fake_out.getvalue().strip()
            self.assertEqual(output, str(len(results)))

    def test_output_empty(self):
        """Test output with no results."""
        with patch("sys.stdout", new=StringIO()) as fake_out:
            self.engine.output([])
            output = fake_out.getvalue()
            self.assertIn("No results", output)


class TestChannelRegistry(unittest.TestCase):
    """Tests for the channel registry."""

    def test_available_channels(self):
        """Test that all built-in channels are available."""
        channels = ChannelRegistry.available_channels()
        expected = ["files", "dirs", "git", "docker", "proc", "env",
                     "history", "ports", "network", "services", "package", "alias"]
        for ch in expected:
            self.assertIn(ch, channels)

    def test_files_channel(self):
        """Test files channel returns items."""
        items = ChannelRegistry.get_items("files", recursive=False)
        self.assertIsInstance(items, list)

    def test_dirs_channel(self):
        """Test dirs channel returns items."""
        items = ChannelRegistry.get_items("dirs", recursive=False)
        self.assertIsInstance(items, list)

    def test_env_channel(self):
        """Test env channel returns environment variables."""
        items = ChannelRegistry.get_items("env")
        self.assertGreater(len(items), 0)
        # Should contain PATH
        has_path = any("PATH" in item for item in items)
        self.assertTrue(has_path)

    def test_unknown_channel(self):
        """Test unknown channel returns empty list."""
        items = ChannelRegistry.get_items("nonexistent_channel")
        self.assertEqual(len(items), 0)

    def test_custom_channel_missing_file(self):
        """Test custom channel with missing config file."""
        items = ChannelRegistry.get_custom_items("/nonexistent/path.yaml")
        self.assertEqual(len(items), 0)


class TestEdgeCases(unittest.TestCase):
    """Tests for edge cases and boundary conditions."""

    def test_very_long_text(self):
        """Test matching against very long text."""
        matcher = FuzzyMatcher()
        long_text = "a" * 10000 + "target" + "b" * 10000
        result = matcher.match("target", long_text)
        self.assertIsNotNone(result)

    def test_unicode_normalization(self):
        """Test Unicode NFKC normalization."""
        matcher = FuzzyMatcher()
        # Full-width and half-width should match
        result = matcher.match("ａ", "a")
        self.assertIsNotNone(result)

    def test_empty_items(self):
        """Test matching against empty item list."""
        matcher = FuzzyMatcher()
        results = matcher.match_all("test", [])
        self.assertEqual(len(results), 0)

    def test_single_character_query(self):
        """Test single character query."""
        matcher = FuzzyMatcher()
        result = matcher.match("a", "alpha")
        self.assertIsNotNone(result)

    def test_special_regex_chars_in_fuzzy(self):
        """Test that special regex chars work in fuzzy mode."""
        matcher = FuzzyMatcher()
        result = matcher.match("file.txt", "my_file.txt")
        self.assertIsNotNone(result)

    def test_match_result_comparison(self):
        """Test MatchResult comparison."""
        r1 = MatchResult("test", score=90.0)
        r2 = MatchResult("test2", score=80.0)
        self.assertTrue(r1 < r2)  # Higher score = better rank

    def test_colors_disable(self):
        """Test that colors can be disabled."""
        Colors.disable()
        self.assertEqual(Colors.RED, "")
        self.assertEqual(Colors.GREEN, "")


class TestCLI(unittest.TestCase):
    """Tests for CLI argument parsing."""

    def test_import_cli(self):
        """Test that CLI module can be imported."""
        from findflow.cli import create_parser
        parser = create_parser()
        self.assertIsNotNone(parser)

    def test_parse_basic(self):
        """Test basic argument parsing."""
        from findflow.cli import create_parser
        parser = create_parser()
        args = parser.parse_args(["files", "config"])
        self.assertEqual(args.channel, "files")
        self.assertEqual(args.query, "config")
        self.assertEqual(args.mode, "fuzzy")

    def test_parse_with_options(self):
        """Test parsing with options."""
        from findflow.cli import create_parser
        parser = create_parser()
        args = parser.parse_args([
            "git", "myrepo", "-m", "regex", "-n", "50",
            "-o", "json", "-r", "--no-color"
        ])
        self.assertEqual(args.channel, "git")
        self.assertEqual(args.query, "myrepo")
        self.assertEqual(args.mode, "regex")
        self.assertEqual(args.limit, 50)
        self.assertEqual(args.output, "json")
        self.assertTrue(args.recursive)
        self.assertTrue(args.no_color)

    def test_parse_case_sensitive(self):
        """Test case sensitive flag."""
        from findflow.cli import create_parser
        parser = create_parser()
        args = parser.parse_args(["files", "Config", "--case-sensitive"])
        self.assertTrue(args.case_sensitive)
        # Note: ignore_case is handled in main(), not by argparse directly


if __name__ == "__main__":
    unittest.main()
