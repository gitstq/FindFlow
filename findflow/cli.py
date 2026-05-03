"""
FindFlow - Lightweight Terminal Intelligent Fuzzy Finder Engine

Usage:
    findflow [channel] [query] [options]

Channels:
    files       Search files in current directory (default)
    dirs        Search directories only
    git         Search git repositories
    docker      Search Docker containers/images
    proc        Search running processes
    env         Search environment variables
    history     Search shell command history
    ports       Search listening ports
    network     Search network connections
    services    Search system services
    package     Search installed packages
    alias       Search shell aliases
    custom      Search using custom YAML channel config

Options:
    -m, --mode MODE       Match mode: fuzzy (default), regex, exact, smart
    -n, --limit N         Max results to display (default: 20)
    -i, --ignore-case     Case-insensitive search (default: True)
    -c, --channel PATH    Path to custom channel YAML config
    -o, --output FORMAT   Output format: text (default), json, paths, count
    -r, --recursive       Recursive search for files/dirs
    -d, --depth N         Max recursion depth (default: 10)
    -t, --type TYPE       File type filter: all, py, js, ts, go, rs, md, json, yaml
    -s, --sort SORT       Sort by: score (default), name, date, size
    --no-color            Disable colored output
    --no-icon             Disable emoji icons
    --preview             Show preview of selected item
    --stdin               Read input from stdin
    --version             Show version
    -h, --help            Show this help message

Examples:
    findflow files "config"                    # Fuzzy find files matching "config"
    findflow git "" -r                          # List all git repos recursively
    findflow docker "nginx" -m regex            # Regex search docker containers
    findflow proc "python" -n 50                # Find python processes
    findflow env "PATH" -o json                 # Search env vars, output as JSON
    findflow custom -c my_channel.yaml "query"  # Use custom channel
    echo "items" | findflow --stdin "pattern"   # Search from stdin
"""

import sys
import argparse
from findflow.__init__ import __version__


def create_parser() -> argparse.ArgumentParser:
    """Create and configure the argument parser."""
    parser = argparse.ArgumentParser(
        prog="findflow",
        description="🔍 FindFlow - Lightweight Terminal Intelligent Fuzzy Finder Engine",
        epilog="Examples:\n"
               "  findflow files \"config\"           # Fuzzy find files\n"
               "  findflow git \"\" -r                # List all git repos\n"
               "  findflow docker \"nginx\" -m regex  # Regex search docker\n"
               "  findflow proc \"python\" -n 50      # Find processes\n"
               "  findflow --stdin < items.txt        # Search from stdin",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )

    parser.add_argument(
        "channel",
        nargs="?",
        default="files",
        help="Search channel: files, dirs, git, docker, proc, env, history, ports, network, services, package, alias, custom (default: files)",
    )
    parser.add_argument(
        "query",
        nargs="?",
        default="",
        help="Search query pattern",
    )

    # Match options
    match_group = parser.add_argument_group("Match Options")
    match_group.add_argument(
        "-m", "--mode",
        choices=["fuzzy", "regex", "exact", "smart"],
        default="fuzzy",
        help="Match mode: fuzzy (default), regex, exact, smart",
    )
    match_group.add_argument(
        "-i", "--ignore-case",
        action="store_true",
        default=True,
        help="Case-insensitive search (default: True)",
    )
    match_group.add_argument(
        "--case-sensitive",
        action="store_true",
        help="Enable case-sensitive search",
    )

    # Output options
    output_group = parser.add_argument_group("Output Options")
    output_group.add_argument(
        "-n", "--limit",
        type=int,
        default=20,
        help="Max results to display (default: 20)",
    )
    output_group.add_argument(
        "-o", "--output",
        choices=["text", "json", "paths", "count"],
        default="text",
        help="Output format: text (default), json, paths, count",
    )
    output_group.add_argument(
        "-s", "--sort",
        choices=["score", "name", "date", "size"],
        default="score",
        help="Sort by: score (default), name, date, size",
    )
    output_group.add_argument(
        "--no-color",
        action="store_true",
        help="Disable colored output",
    )
    output_group.add_argument(
        "--no-icon",
        action="store_true",
        help="Disable emoji icons",
    )

    # File search options
    file_group = parser.add_argument_group("File Search Options")
    file_group.add_argument(
        "-r", "--recursive",
        action="store_true",
        help="Recursive search for files/dirs",
    )
    file_group.add_argument(
        "-d", "--depth",
        type=int,
        default=10,
        help="Max recursion depth (default: 10)",
    )
    file_group.add_argument(
        "-t", "--type",
        choices=["all", "py", "js", "ts", "go", "rs", "md", "json", "yaml"],
        default="all",
        help="File type filter (default: all)",
    )

    # Channel options
    channel_group = parser.add_argument_group("Channel Options")
    channel_group.add_argument(
        "-c", "--channel-config",
        help="Path to custom channel YAML config",
    )

    # I/O options
    io_group = parser.add_argument_group("I/O Options")
    io_group.add_argument(
        "--stdin",
        action="store_true",
        help="Read input from stdin",
    )
    io_group.add_argument(
        "--preview",
        action="store_true",
        help="Show preview of selected item",
    )

    # Meta options (help is auto-added by argparse, version is explicit)
    parser.add_argument("--version", action="version", version=f"FindFlow v{__version__}")

    return parser


def main():
    """Main entry point for FindFlow CLI."""
    parser = create_parser()
    args = parser.parse_args()

    # Handle case sensitivity
    if args.case_sensitive:
        args.ignore_case = False

    # Import here to avoid slow startup for --help/--version
    from findflow.core.engine import FindFlowEngine
    from findflow.core.matcher import MatcherFactory

    # Initialize engine
    engine = FindFlowEngine(
        mode=args.mode,
        ignore_case=args.ignore_case,
        limit=args.limit,
        output_format=args.output,
        sort_by=args.sort,
        no_color=args.no_color,
        no_icon=args.no_icon,
        recursive=args.recursive,
        max_depth=args.depth,
        file_type=args.type,
    )

    # Handle stdin input
    if args.stdin:
        items = [line.strip() for line in sys.stdin if line.strip()]
        results = engine.search_items(items, args.query)
    else:
        results = engine.search(args.channel, args.query, args.channel_config)

    # Output results
    engine.output(results)

    return 0 if results else 1


if __name__ == "__main__":
    sys.exit(main())
