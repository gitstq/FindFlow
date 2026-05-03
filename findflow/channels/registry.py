"""
Channel Registry - Manages and dispatches search channels.

Each channel is a data source that provides items to search through.
Built-in channels: files, dirs, git, docker, proc, env, history,
ports, network, services, package, alias
"""

import os
import subprocess
import sys
from pathlib import Path
from typing import Dict, Callable, List, Optional, Any


class ChannelRegistry:
    """
    Registry for search channels.

    Channels are functions that return lists of strings to search through.
    New channels can be registered dynamically or loaded from YAML configs.
    """

    _channels: Dict[str, Callable] = {}

    @classmethod
    def register(cls, name: str, func: Callable) -> None:
        """Register a new channel."""
        cls._channels[name] = func

    @classmethod
    def get_items(
        cls,
        channel: str,
        recursive: bool = False,
        max_depth: int = 10,
        file_type: str = "all",
        **kwargs,
    ) -> List[str]:
        """
        Get items from a channel.

        Args:
            channel: Channel name
            recursive: Whether to search recursively
            max_depth: Maximum recursion depth
            file_type: File type filter
            **kwargs: Additional channel-specific arguments

        Returns:
            List of items (strings) from the channel
        """
        # Lazy initialization of built-in channels
        cls._init_builtin_channels()

        func = cls._channels.get(channel)
        if func is None:
            available = ", ".join(sorted(cls._channels.keys()))
            print(f"Unknown channel: {channel}. Available: {available}", file=sys.stderr)
            return []

        try:
            return func(
                recursive=recursive,
                max_depth=max_depth,
                file_type=file_type,
                **kwargs,
            )
        except Exception as e:
            print(f"Error in channel '{channel}': {e}", file=sys.stderr)
            return []

    @classmethod
    def get_custom_items(cls, config_path: str) -> List[str]:
        """
        Load and execute a custom channel from YAML config.

        Args:
            config_path: Path to YAML channel configuration file

        Returns:
            List of items from the custom channel
        """
        cls._init_builtin_channels()
        return cls._channels.get("custom_loader", lambda **kw: [])(config_path=config_path)

    @classmethod
    def available_channels(cls) -> List[str]:
        """Return list of available channel names."""
        cls._init_builtin_channels()
        return sorted(cls._channels.keys())

    @classmethod
    def _init_builtin_channels(cls) -> None:
        """Initialize all built-in channels (only once)."""
        if cls._channels:
            return

        cls._channels = {
            "files": _channel_files,
            "dirs": _channel_dirs,
            "git": _channel_git,
            "docker": _channel_docker,
            "proc": _channel_proc,
            "env": _channel_env,
            "history": _channel_history,
            "ports": _channel_ports,
            "network": _channel_network,
            "services": _channel_services,
            "package": _channel_package,
            "alias": _channel_alias,
            "custom_loader": _channel_custom_loader,
        }


# ─── Built-in Channel Implementations ───────────────────────────────────────


def _channel_files(
    recursive: bool = False,
    max_depth: int = 10,
    file_type: str = "all",
    **kwargs,
) -> List[str]:
    """Search files in current directory."""
    items = []
    cwd = os.getcwd()

    if recursive:
        for root, dirs, files in os.walk(cwd):
            # Check depth
            depth = root[len(cwd):].count(os.sep)
            if depth >= max_depth:
                dirs.clear()
                continue

            # Skip hidden directories
            dirs[:] = [d for d in dirs if not d.startswith(".")]

            for f in files:
                if not f.startswith("."):
                    items.append(os.path.join(root, f))
    else:
        for entry in os.listdir(cwd):
            path = os.path.join(cwd, entry)
            if os.path.isfile(path) and not entry.startswith("."):
                items.append(path)

    return items


def _channel_dirs(
    recursive: bool = False,
    max_depth: int = 10,
    **kwargs,
) -> List[str]:
    """Search directories in current directory."""
    items = []
    cwd = os.getcwd()

    if recursive:
        for root, dirs, _ in os.walk(cwd):
            depth = root[len(cwd):].count(os.sep)
            if depth >= max_depth:
                dirs.clear()
                continue
            dirs[:] = [d for d in dirs if not d.startswith(".")]
            for d in dirs:
                items.append(os.path.join(root, d))
    else:
        for entry in os.listdir(cwd):
            path = os.path.join(cwd, entry)
            if os.path.isdir(path) and not entry.startswith("."):
                items.append(path)

    return items


def _channel_git(
    recursive: bool = True,
    max_depth: int = 10,
    **kwargs,
) -> List[str]:
    """Find Git repositories."""
    items = []
    cwd = os.getcwd()

    # Check current directory
    if os.path.exists(os.path.join(cwd, ".git")):
        items.append(cwd)

    if recursive:
        for root, dirs, _ in os.walk(cwd):
            depth = root[len(cwd):].count(os.sep)
            if depth >= max_depth:
                dirs.clear()
                continue
            dirs[:] = [d for d in dirs if not d.startswith(".")]
            if os.path.exists(os.path.join(root, ".git")):
                items.append(root)

    return items


def _channel_docker(**kwargs) -> List[str]:
    """List Docker containers and images."""
    items = []

    # List running containers
    try:
        result = subprocess.run(
            ["docker", "ps", "--format", "{{.Names}}\t{{.Image}}\t{{.Status}}"],
            capture_output=True,
            text=True,
            timeout=5,
        )
        if result.returncode == 0:
            for line in result.stdout.strip().split("\n"):
                if line:
                    parts = line.split("\t")
                    if len(parts) >= 3:
                        items.append(f"Container: {parts[0]} | Image: {parts[1]} | {parts[2]}")
    except (FileNotFoundError, subprocess.TimeoutExpired):
        pass

    # List images
    try:
        result = subprocess.run(
            ["docker", "images", "--format", "{{.Repository}}:{{.Tag}}\t{{.Size}}"],
            capture_output=True,
            text=True,
            timeout=5,
        )
        if result.returncode == 0:
            for line in result.stdout.strip().split("\n"):
                if line:
                    parts = line.split("\t")
                    if len(parts) >= 2:
                        items.append(f"Image: {parts[0]} | Size: {parts[1]}")
    except (FileNotFoundError, subprocess.TimeoutExpired):
        pass

    return items


def _channel_proc(**kwargs) -> List[str]:
    """List running processes."""
    items = []

    if sys.platform == "win32":
        try:
            result = subprocess.run(
                ["tasklist", "/FO", "CSV", "/NH"],
                capture_output=True,
                text=True,
                timeout=5,
            )
            if result.returncode == 0:
                for line in result.stdout.strip().split("\n"):
                    if line.strip():
                        items.append(line.strip('"').replace('","', " | "))
        except (FileNotFoundError, subprocess.TimeoutExpired):
            pass
    else:
        try:
            result = subprocess.run(
                ["ps", "aux", "--sort=-%mem"],
                capture_output=True,
                text=True,
                timeout=5,
            )
            if result.returncode == 0:
                lines = result.stdout.strip().split("\n")
                for line in lines[1:51]:  # Skip header, limit to 50
                    if line.strip():
                        items.append(line.strip())
        except (FileNotFoundError, subprocess.TimeoutExpired):
            pass

    return items


def _channel_env(**kwargs) -> List[str]:
    """List environment variables."""
    items = []
    for key, value in os.environ.items():
        # Truncate long values for display
        display_val = value if len(value) <= 100 else value[:97] + "..."
        items.append(f"{key}={display_val}")
    return sorted(items)


def _channel_history(**kwargs) -> List[str]:
    """Read shell command history."""
    items = []

    # Try common shell history files
    history_files = [
        os.path.expanduser("~/.bash_history"),
        os.path.expanduser("~/.zsh_history"),
        os.path.expanduser("~/.zhistory"),
        os.path.expanduser("~/.config/fish/fish_history"),
        os.path.expanduser("~/.local/share/fish/fish_history"),
    ]

    for hist_file in history_files:
        if os.path.exists(hist_file):
            try:
                with open(hist_file, "r", encoding="utf-8", errors="ignore") as f:
                    for line in f:
                        line = line.strip()
                        # Skip zsh metadata lines
                        if line and not line.startswith(":") and not line.startswith("#"):
                            items.append(line)
            except (IOError, OSError):
                continue

    # Deduplicate while preserving order
    seen = set()
    unique_items = []
    for item in reversed(items):
        if item not in seen:
            seen.add(item)
            unique_items.append(item)

    return list(reversed(unique_items))


def _channel_ports(**kwargs) -> List[str]:
    """List listening ports."""
    items = []

    if sys.platform == "win32":
        try:
            result = subprocess.run(
                ["netstat", "-ano"],
                capture_output=True,
                text=True,
                timeout=5,
            )
            if result.returncode == 0:
                for line in result.stdout.strip().split("\n"):
                    if "LISTENING" in line:
                        items.append(line.strip())
        except (FileNotFoundError, subprocess.TimeoutExpired):
            pass
    else:
        try:
            result = subprocess.run(
                ["ss", "-tlnp"],
                capture_output=True,
                text=True,
                timeout=5,
            )
            if result.returncode == 0:
                lines = result.stdout.strip().split("\n")
                for line in lines[1:]:
                    if line.strip():
                        items.append(line.strip())
        except (FileNotFoundError, subprocess.TimeoutExpired):
            # Fallback to netstat
            try:
                result = subprocess.run(
                    ["netstat", "-tlnp"],
                    capture_output=True,
                    text=True,
                    timeout=5,
                )
                if result.returncode == 0:
                    lines = result.stdout.strip().split("\n")
                    for line in lines[2:]:
                        if line.strip():
                            items.append(line.strip())
            except (FileNotFoundError, subprocess.TimeoutExpired):
                pass

    return items


def _channel_network(**kwargs) -> List[str]:
    """List network connections."""
    items = []

    if sys.platform == "win32":
        try:
            result = subprocess.run(
                ["netstat", "-an"],
                capture_output=True,
                text=True,
                timeout=5,
            )
            if result.returncode == 0:
                for line in result.stdout.strip().split("\n"):
                    line = line.strip()
                    if line and "Proto" not in line and "Active" not in line:
                        items.append(line)
        except (FileNotFoundError, subprocess.TimeoutExpired):
            pass
    else:
        try:
            result = subprocess.run(
                ["ss", "-tanp"],
                capture_output=True,
                text=True,
                timeout=5,
            )
            if result.returncode == 0:
                lines = result.stdout.strip().split("\n")
                for line in lines[1:]:
                    if line.strip():
                        items.append(line.strip())
        except (FileNotFoundError, subprocess.TimeoutExpired):
            pass

    return items


def _channel_services(**kwargs) -> List[str]:
    """List system services."""
    items = []

    if sys.platform == "win32":
        try:
            result = subprocess.run(
                ["sc", "query", "state=", "all"],
                capture_output=True,
                text=True,
                timeout=10,
            )
            if result.returncode == 0:
                for line in result.stdout.strip().split("\n"):
                    if "SERVICE_NAME" in line or "DISPLAY_NAME" in line or "STATE" in line:
                        items.append(line.strip())
        except (FileNotFoundError, subprocess.TimeoutExpired):
            pass
    else:
        # Try systemctl
        try:
            result = subprocess.run(
                ["systemctl", "list-units", "--type=service", "--no-pager", "--no-legend"],
                capture_output=True,
                text=True,
                timeout=5,
            )
            if result.returncode == 0:
                for line in result.stdout.strip().split("\n"):
                    if line.strip():
                        items.append(line.strip())
        except (FileNotFoundError, subprocess.TimeoutExpired):
            # Fallback: service command
            try:
                result = subprocess.run(
                    ["service", "--status-all"],
                    capture_output=True,
                    text=True,
                    timeout=5,
                )
                if result.returncode == 0:
                    for line in result.stdout.strip().split("\n"):
                        if line.strip():
                            items.append(line.strip())
            except (FileNotFoundError, subprocess.TimeoutExpired):
                pass

    return items


def _channel_package(**kwargs) -> List[str]:
    """List installed packages."""
    items = []

    if sys.platform == "win32":
        try:
            result = subprocess.run(
                ["pip", "list", "--format=freeze"],
                capture_output=True,
                text=True,
                timeout=10,
            )
            if result.returncode == 0:
                items.extend(result.stdout.strip().split("\n"))
        except (FileNotFoundError, subprocess.TimeoutExpired):
            pass
    else:
        # Try pip
        try:
            result = subprocess.run(
                ["pip3", "list", "--format=freeze"],
                capture_output=True,
                text=True,
                timeout=10,
            )
            if result.returncode == 0:
                items.extend(result.stdout.strip().split("\n"))
        except (FileNotFoundError, subprocess.TimeoutExpired):
            pass

        # Try npm
        try:
            result = subprocess.run(
                ["npm", "list", "-g", "--depth=0"],
                capture_output=True,
                text=True,
                timeout=10,
            )
            if result.returncode == 0:
                items.extend(result.stdout.strip().split("\n"))
        except (FileNotFoundError, subprocess.TimeoutExpired):
            pass

    return [item for item in items if item.strip()]


def _channel_alias(**kwargs) -> List[str]:
    """List shell aliases."""
    items = []

    # Check common shell config files
    config_files = [
        os.path.expanduser("~/.bashrc"),
        os.path.expanduser("~/.bash_aliases"),
        os.path.expanduser("~/.zshrc"),
        os.path.expanduser("~/.zsh_aliases"),
        os.path.expanduser("~/.config/fish/config.fish"),
    ]

    for config_file in config_files:
        if os.path.exists(config_file):
            try:
                with open(config_file, "r", encoding="utf-8", errors="ignore") as f:
                    for line in f:
                        stripped = line.strip()
                        if stripped.startswith("alias "):
                            items.append(stripped)
            except (IOError, OSError):
                continue

    return items


def _channel_custom_loader(config_path: str = "", **kwargs) -> List[str]:
    """
    Load items from a custom YAML channel configuration.

    YAML format:
        name: my_channel
        description: My custom search channel
        source:
          type: command | file | url | glob
          value: "ls -la" | "/path/to/file" | "https://example.com" | "**/*.py"
        transform:
          - type: regex
            pattern: "(\\S+)"
            group: 1
          - type: split
            delimiter: "\\n"
        filter:
          type: regex | contains | exact
          value: "pattern"
    """
    if not config_path or not os.path.exists(config_path):
        print(f"Custom channel config not found: {config_path}", file=sys.stderr)
        return []

    try:
        with open(config_path, "r", encoding="utf-8") as f:
            content = f.read()
    except (IOError, OSError) as e:
        print(f"Error reading config: {e}", file=sys.stderr)
        return []

    # Simple YAML-like parser (no external dependency)
    config = _parse_simple_yaml(content)

    source_type = config.get("source", {}).get("type", "command")
    source_value = config.get("source", {}).get("value", "")

    items = []

    if source_type == "command":
        try:
            result = subprocess.run(
                source_value,
                shell=True,
                capture_output=True,
                text=True,
                timeout=30,
            )
            if result.returncode == 0:
                items = result.stdout.strip().split("\n")
        except (subprocess.TimeoutExpired, OSError) as e:
            print(f"Error executing command: {e}", file=sys.stderr)

    elif source_type == "file":
        try:
            with open(source_value, "r", encoding="utf-8", errors="ignore") as f:
                items = f.read().strip().split("\n")
        except (IOError, OSError) as e:
            print(f"Error reading file: {e}", file=sys.stderr)

    elif source_type == "glob":
        import glob as glob_module
        pattern = source_value
        items = glob_module.glob(pattern, recursive=True)

    elif source_type == "stdin":
        items = [line.strip() for line in sys.stdin if line.strip()]

    # Apply transforms
    transforms = config.get("transform", [])
    for transform in transforms:
        t_type = transform.get("type", "")
        if t_type == "regex":
            import re
            pattern = transform.get("pattern", "(.*)")
            group = transform.get("group", 1)
            new_items = []
            for item in items:
                match = re.search(pattern, item)
                if match:
                    try:
                        new_items.append(match.group(group))
                    except (IndexError, re.error):
                        pass
            items = new_items
        elif t_type == "split":
            delimiter = transform.get("delimiter", "\n")
            new_items = []
            for item in items:
                new_items.extend(item.split(delimiter))
            items = new_items
        elif t_type == "strip":
            items = [item.strip() for item in items]
        elif t_type == "unique":
            seen = set()
            unique = []
            for item in items:
                if item not in seen:
                    seen.add(item)
                    unique.append(item)
            items = unique

    # Apply filter
    filter_config = config.get("filter", {})
    if filter_config:
        filter_type = filter_config.get("type", "contains")
        filter_value = filter_config.get("value", "")
        if filter_type == "contains":
            items = [item for item in items if filter_value in item]
        elif filter_type == "exact":
            items = [item for item in items if item == filter_value]
        elif filter_type == "regex":
            import re
            try:
                pattern = re.compile(filter_value)
                items = [item for item in items if pattern.search(item)]
            except re.error:
                pass

    return [item for item in items if item.strip()]


def _parse_simple_yaml(content: str) -> Dict[str, Any]:
    """
    Simple YAML parser for channel config files.

    Supports basic YAML structure: key-value pairs, nested dicts, and lists.
    Not a full YAML parser, but sufficient for channel configs.
    """
    result: Dict[str, Any] = {}
    current_key = None
    current_dict: Dict[str, Any] = {}
    current_list: List[Dict[str, str]] = []
    in_list = False
    list_item: Dict[str, str] = {}

    for line in content.split("\n"):
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue

        # Count indentation
        indent = len(line) - len(line.lstrip())

        if indent == 0 and ":" in stripped:
            # Top-level key
            if in_list and list_item:
                current_list.append(list_item)
                list_item = {}
            if current_key and current_dict:
                result[current_key] = current_dict
                current_dict = {}
            if current_key and current_list:
                result[current_key] = current_list
                current_list = []
                in_list = False

            key, _, value = stripped.partition(":")
            key = key.strip()
            value = value.strip().strip('"').strip("'")

            if value:
                result[key] = value
                current_key = None
            else:
                current_key = key

        elif indent > 0 and current_key and ":" in stripped:
            key, _, value = stripped.partition(":")
            key = key.strip()
            value = value.strip().strip('"').strip("'")

            if indent == 2:
                # Nested dict
                if in_list and list_item:
                    current_list.append(list_item)
                    list_item = {}
                    in_list = False
                current_dict[key] = value
            elif indent >= 4:
                # List item
                in_list = True
                list_item[key] = value

    # Flush remaining
    if in_list and list_item:
        current_list.append(list_item)
    if current_key and current_dict:
        result[current_key] = current_dict
    if current_key and current_list:
        result[current_key] = current_list

    return result
