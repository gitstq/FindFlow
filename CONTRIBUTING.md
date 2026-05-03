# 🤝 Contributing to FindFlow

Thank you for your interest in contributing to FindFlow! This document provides guidelines for contributing to this project.

## 📋 How to Contribute

### Reporting Bugs 🐛
1. Check if the bug has already been reported in [Issues](https://github.com/gitstq/FindFlow/issues)
2. If not, create a new issue with:
   - Clear description of the bug
   - Steps to reproduce
   - Expected vs actual behavior
   - Your environment (OS, Python version)
   - Relevant logs or screenshots

### Suggesting Features 💡
1. Open an issue with the `[Feature Request]` label
2. Describe the feature and its use case
3. Explain why it would be useful for other users

### Submitting Pull Requests 🔀
1. Fork the repository
2. Create a feature branch: `git checkout -b feat/your-feature-name`
3. Write your code changes
4. Add tests for new functionality
5. Ensure all tests pass: `python -m pytest tests/ -v`
6. Commit with conventional commit messages:
   - `feat: add new feature`
   - `fix: fix a bug`
   - `docs: update documentation`
   - `refactor: code refactoring`
   - `test: add/update tests`
   - `chore: maintenance tasks`
7. Push to your fork: `git push origin feat/your-feature-name`
8. Create a Pull Request

### Code Style 📝
- Follow PEP 8 guidelines
- Use type hints where possible
- Add docstrings to public functions and classes
- Keep functions focused and small
- Write meaningful variable names

### Adding Custom Channels 🔌
You can contribute custom channel configurations by:
1. Create a YAML config file in the `channels/` directory
2. Follow the existing channel config format
3. Add a brief description in the PR

## 📄 License

By contributing to FindFlow, you agree that your contributions will be licensed under the MIT License.
