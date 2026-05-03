"""
Core matching algorithms for FindFlow.

Provides fuzzy, regex, exact, and smart matching modes
with scoring and ranking capabilities.
"""

import re
import unicodedata
from typing import List, Tuple, Optional


class MatchResult:
    """Represents a single match result with scoring metadata."""

    __slots__ = ("text", "score", "indices", "matched_parts")

    def __init__(
        self,
        text: str,
        score: float = 0.0,
        indices: Optional[List[int]] = None,
        matched_parts: Optional[List[str]] = None,
    ):
        self.text = text
        self.score = score
        self.indices = indices or []
        self.matched_parts = matched_parts or []

    def __repr__(self) -> str:
        return f"MatchResult(text={self.text!r}, score={self.score:.2f})"

    def __lt__(self, other: "MatchResult") -> bool:
        return self.score > other.score  # Higher score = better rank


class BaseMatcher:
    """Base class for all matchers."""

    def __init__(self, ignore_case: bool = True):
        self.ignore_case = ignore_case

    def _normalize(self, text: str) -> str:
        """Normalize text for matching (Unicode NFKC + case folding)."""
        text = unicodedata.normalize("NFKC", text)
        if self.ignore_case:
            text = text.lower()
        return text

    def match(self, query: str, text: str) -> Optional[MatchResult]:
        """Match query against text. Returns MatchResult or None."""
        raise NotImplementedError

    def match_all(self, query: str, items: List[str]) -> List[MatchResult]:
        """Match query against all items and return sorted results."""
        results = []
        for item in items:
            result = self.match(query, item)
            if result is not None:
                results.append(result)
        results.sort()
        return results


class FuzzyMatcher(BaseMatcher):
    """
    Fuzzy matcher using character-by-character scoring.

    Scoring algorithm:
    - Consecutive character matches: +10 per character
    - Bonus for consecutive sequences: +5 per continuation
    - Bonus for word boundary matches: +15
    - Bonus for matching at start of string: +20
    - Penalty for gaps between matched characters: -2 per gap
    """

    def match(self, query: str, text: str) -> Optional[MatchResult]:
        if not query:
            return MatchResult(text=text, score=1.0, indices=list(range(len(text))))

        norm_query = self._normalize(query)
        norm_text = self._normalize(text)

        # Quick check: all query chars must exist in text
        query_chars = list(norm_query)
        for ch in query_chars:
            if ch not in norm_text:
                return None

        # For very long texts, use greedy matching instead of DP
        if len(norm_text) > 5000:
            score, indices = self._fuzzy_score_greedy(norm_query, norm_text)
        else:
            score, indices = self._fuzzy_score(norm_query, norm_text)

        if score <= 0:
            return None

        # Extract matched parts from original text
        matched_parts = [text[i] for i in indices] if indices else []

        return MatchResult(
            text=text,
            score=score,
            indices=indices,
            matched_parts=matched_parts,
        )

    def _fuzzy_score_greedy(self, query: str, text: str) -> Tuple[float, List[int]]:
        """Greedy fuzzy matching for very long texts (O(n*m) but no DP table)."""
        indices = []
        pos = 0
        consecutive = 0

        for i, ch in enumerate(query):
            found_pos = text.find(ch, pos)
            if found_pos == -1:
                return 0.0, []
            indices.append(found_pos)
            if found_pos == pos:
                consecutive += 1
            else:
                consecutive = 0
            pos = found_pos + 1

        # Calculate score
        score = len(query) * 10.0 + consecutive * 5.0
        if indices[0] == 0:
            score += 20.0
        if text[indices[0] - 1] in " _-./\\:+@#" if indices[0] > 0 else True:
            score += 15.0

        max_possible = len(query) * 30.0
        normalized = min(100.0, (score / max_possible) * 100.0) if max_possible > 0 else 0.0
        return normalized, indices

    def _fuzzy_score(self, query: str, text: str) -> Tuple[float, List[int]]:
        """Calculate fuzzy match score using DP."""
        m, n = len(query), len(text)

        # DP table: dp[i][j] = best score matching query[:i] to text[:j]
        dp = [[-1.0] * (n + 1) for _ in range(m + 1)]
        dp[0][0] = 0.0

        # Initialize: matching empty query to any prefix
        for j in range(1, n + 1):
            dp[0][j] = 0.0

        # Track positions for backtracing
        parent = [[None] * (n + 1) for _ in range(m + 1)]

        for i in range(1, m + 1):
            for j in range(i, n + 1):
                if query[i - 1] == text[j - 1]:
                    # Character matches
                    base_score = 10.0

                    # Bonus for consecutive match
                    if i > 1 and j > 1 and parent[i - 1][j - 1] == "match":
                        base_score += 5.0

                    # Bonus for word boundary (start of text or after separator)
                    if j == 1 or text[j - 2] in " _-./\\:+@#":
                        base_score += 15.0

                    # Bonus for matching at start
                    if j == 1:
                        base_score += 20.0

                    # Penalty for gap (reduced to allow matches with gaps)
                    gap = j - (i - 1) - 1
                    gap_penalty = min(gap * 0.5, 15.0)

                    new_score = dp[i - 1][j - 1] + base_score - gap_penalty

                    if new_score > dp[i][j]:
                        dp[i][j] = new_score
                        parent[i][j] = "match"

                # Skip character in text
                skip_score = dp[i][j - 1] - 1.0 if dp[i][j - 1] >= 0 else -1.0
                if skip_score > dp[i][j]:
                    dp[i][j] = skip_score
                    parent[i][j] = "skip"

        if dp[m][n] <= 0:
            return 0.0, []

        # Backtrace to find matched indices
        indices = []
        i, j = m, n
        while i > 0 and j > 0:
            if parent[i][j] == "match":
                indices.append(j - 1)
                i -= 1
                j -= 1
            else:
                j -= 1

        indices.reverse()

        # Normalize score to 0-100 range
        max_possible = m * 30.0  # Theoretical max per character
        normalized = min(100.0, (dp[m][n] / max_possible) * 100.0) if max_possible > 0 else 0.0

        return normalized, indices


class RegexMatcher(BaseMatcher):
    """Regex-based matcher with full regex syntax support."""

    def match(self, query: str, text: str) -> Optional[MatchResult]:
        if not query:
            return MatchResult(text=text, score=1.0, indices=list(range(len(text))))

        try:
            flags = re.IGNORECASE if self.ignore_case else 0
            pattern = re.compile(query, flags)
        except re.error:
            # If regex is invalid, fall back to literal match
            norm_query = self._normalize(query)
            norm_text = self._normalize(text)
            idx = norm_text.find(norm_query)
            if idx == -1:
                return None
            return MatchResult(
                text=text,
                score=80.0,
                indices=list(range(idx, idx + len(query))),
                matched_parts=[text[idx:idx + len(query)]],
            )

        match = pattern.search(text)
        if not match:
            return None

        start, end = match.start(), match.end()
        matched_text = match.group()

        # Score based on match length relative to text length
        ratio = len(matched_text) / len(text) if text else 0
        score = 50.0 + (ratio * 50.0)

        # Bonus for shorter matches (more precise)
        if len(matched_text) <= len(query) * 2:
            score += 10.0

        return MatchResult(
            text=text,
            score=min(100.0, score),
            indices=list(range(start, end)),
            matched_parts=[matched_text],
        )


class ExactMatcher(BaseMatcher):
    """Exact substring matcher."""

    def match(self, query: str, text: str) -> Optional[MatchResult]:
        if not query:
            return MatchResult(text=text, score=1.0, indices=list(range(len(text))))

        norm_query = self._normalize(query)
        norm_text = self._normalize(text)

        idx = norm_text.find(norm_query)
        if idx == -1:
            return None

        # Score: higher for exact matches at start, and for shorter texts
        score = 70.0
        if idx == 0:
            score += 20.0
        if len(norm_query) == len(norm_text):
            score += 10.0

        return MatchResult(
            text=text,
            score=min(100.0, score),
            indices=list(range(idx, idx + len(query))),
            matched_parts=[text[idx:idx + len(query)]],
        )


class SmartMatcher(BaseMatcher):
    """
    Smart matcher that automatically selects the best strategy.

    - If query contains regex special chars and looks like regex → use RegexMatcher
    - If query is a single word → use ExactMatcher first, fall back to FuzzyMatcher
    - If query has spaces → split and match each word, combine scores
    - Otherwise → use FuzzyMatcher
    """

    def __init__(self, ignore_case: bool = True):
        super().__init__(ignore_case)
        self.fuzzy = FuzzyMatcher(ignore_case)
        self.regex = RegexMatcher(ignore_case)
        self.exact = ExactMatcher(ignore_case)

    def _is_regex_like(self, query: str) -> bool:
        """Check if query looks like a regex pattern."""
        regex_chars = set(".*+?^${}()|[]\\")
        count = sum(1 for c in query if c in regex_chars)
        return count >= 2

    def match(self, query: str, text: str) -> Optional[MatchResult]:
        if not query:
            return MatchResult(text=text, score=1.0, indices=list(range(len(text))))

        # Try exact match first (fastest)
        exact_result = self.exact.match(query, text)
        if exact_result and exact_result.score >= 90.0:
            return exact_result

        # If query looks like regex, use regex matcher
        if self._is_regex_like(query):
            regex_result = self.regex.match(query, text)
            if regex_result:
                return regex_result

        # Multi-word query: match each word and combine scores
        if " " in query.strip():
            words = query.strip().split()
            total_score = 0.0
            all_indices = []
            all_matched = []

            for word in words:
                result = self.fuzzy.match(word, text)
                if result is None:
                    return None
                total_score += result.score
                all_indices.extend(result.indices)
                all_matched.extend(result.matched_parts)

            avg_score = total_score / len(words)
            return MatchResult(
                text=text,
                score=min(100.0, avg_score),
                indices=sorted(set(all_indices)),
                matched_parts=all_matched,
            )

        # Default: fuzzy match
        return self.fuzzy.match(query, text)


class MatcherFactory:
    """Factory for creating matchers based on mode string."""

    _matchers = {
        "fuzzy": FuzzyMatcher,
        "regex": RegexMatcher,
        "exact": ExactMatcher,
        "smart": SmartMatcher,
    }

    @classmethod
    def create(cls, mode: str = "fuzzy", ignore_case: bool = True) -> BaseMatcher:
        """Create a matcher instance for the given mode."""
        matcher_cls = cls._matchers.get(mode, FuzzyMatcher)
        return matcher_cls(ignore_case=ignore_case)

    @classmethod
    def available_modes(cls) -> List[str]:
        """Return list of available matching modes."""
        return list(cls._matchers.keys())
