"""
Interactive finder UI for FindFlow.

Provides a simple interactive selection interface using stdin.
"""

import sys
import os
from typing import List, Optional, Callable

from findflow.core.matcher import MatchResult
from findflow.core.engine import Colors


class InteractiveFinder:
    """
    Interactive finder that lets users select from results.

    Provides keyboard navigation and selection from a list of
    fuzzy-matched items.

    Usage:
        finder = InteractiveFinder(items)
        selected = finder.run()
        if selected:
            print(f"You selected: {selected}")
    """

    def __init__(
        self,
        items: List[str],
        prompt: str = "> ",
        multi_select: bool = False,
        preview_func: Optional[Callable[[str], str]] = None,
    ):
        self.items = items
        self.prompt = prompt
        self.multi_select = multi_select
        self.preview_func = preview_func
        self.selected_indices: List[int] = []
        self.cursor_pos = 0
        self.query = ""
        self.filtered_items: List[MatchResult] = []

    def run(self) -> Optional[List[str]]:
        """
        Run the interactive finder.

        Returns:
            List of selected item texts, or None if cancelled.
        """
        # Check if we're in a TTY
        if not sys.stdin.isatty():
            return None

        # Simple interactive loop using input()
        print(f"\n{Colors.CYAN}🔍 FindFlow Interactive Mode{Colors.RESET}")
        print(f"{Colors.DIM}Type to filter, Enter to select, Ctrl+C to cancel{Colors.RESET}\n")

        try:
            while True:
                # Show current query
                query_input = input(f"{Colors.GREEN}{self.prompt}{Colors.RESET}")

                if not query_input.strip() and not self.query:
                    continue

                self.query = query_input.strip()

                if self.query.lower() in ("q", "quit", "exit"):
                    return None

                # Filter items
                from findflow.core.matcher import FuzzyMatcher
                matcher = FuzzyMatcher(ignore_case=True)
                self.filtered_items = matcher.match_all(self.query, self.items)

                if not self.filtered_items:
                    print(f"  {Colors.DIM}No matches found{Colors.RESET}")
                    continue

                # Display results
                self._display_results()

                # Get selection
                sel_input = input(
                    f"\n{Colors.YELLOW}Select number (1-{len(self.filtered_items)}, "
                    f"or 'q' to quit, 'a' for all): {Colors.RESET}"
                )

                if sel_input.lower() in ("q", "quit", "exit"):
                    return None

                if sel_input.lower() == "a":
                    return [r.text for r in self.filtered_items]

                try:
                    idx = int(sel_input) - 1
                    if 0 <= idx < len(self.filtered_items):
                        return [self.filtered_items[idx].text]
                except ValueError:
                    pass

        except (KeyboardInterrupt, EOFError):
            print(f"\n{Colors.DIM}Cancelled{Colors.RESET}")
            return None

    def _display_results(self) -> None:
        """Display filtered results with numbering."""
        max_display = min(len(self.filtered_items), 20)
        for i, result in enumerate(self.filtered_items[:max_display]):
            idx_str = f"{Colors.BOLD}{i + 1:>3}{Colors.RESET}"
            score_str = f"{Colors.DIM}{result.score:>5.1f}{Colors.RESET}"

            # Highlight matched characters
            highlighted = []
            matched_set = set(result.indices)
            for j, ch in enumerate(result.text):
                if j in matched_set:
                    highlighted.append(f"{Colors.BOLD}{Colors.CYAN}{ch}{Colors.RESET}")
                else:
                    highlighted.append(ch)

            text_str = "".join(highlighted)

            # Truncate long lines
            width = os.get_terminal_size().columns if sys.stdout.isatty() else 80
            max_len = width - 15
            if len(text_str) > max_len:
                text_str = text_str[:max_len - 3] + f"{Colors.DIM}...{Colors.RESET}"

            print(f"  {idx_str}  {score_str}  {text_str}")

        if len(self.filtered_items) > max_display:
            print(f"  {Colors.DIM}... and {len(self.filtered_items) - max_display} more{Colors.RESET}")
