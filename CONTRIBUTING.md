# Contributing to Video Sound Sync

Thank you for your interest in contributing to Video Sound Sync! This document provides guidelines and instructions for contributing to the project.

## Code of Conduct

This project follows a simple code of conduct:
- Be respectful and constructive
- Help make the project better for everyone
- Focus on the technical aspects

## How to Contribute

### Reporting Bugs

If you find a bug, please create an issue on GitHub with:
- A clear, descriptive title
- Steps to reproduce the bug
- Expected behavior vs actual behavior
- Your environment (OS, Python version, etc.)
- Any relevant log output or error messages

### Suggesting Features

Feature requests are welcome! Please create an issue with:
- A clear description of the feature
- Use case: why would this be useful?
- Possible implementation approach (if you have ideas)

### Pull Requests

1. **Fork the repository** and create your branch from `main`
2. **Make your changes**:
   - Follow the existing code style
   - Add comments for complex logic
   - Update documentation if needed
3. **Test your changes**:
   - Ensure all existing functionality still works
   - Test your new feature/fix thoroughly
4. **Commit your changes**:
   - Use clear, descriptive commit messages
   - Reference related issues (e.g., "Fixes #123")
5. **Submit a pull request**:
   - Describe what your PR does
   - Link related issues
   - List any breaking changes

## Development Setup

```bash
# Clone your fork
git clone https://github.com/your-username/video-sound-sync.git
cd video-sound-sync

# Create a virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install in development mode
pip install -r requirements.txt
pip install -e .
```

## Code Style

- Follow PEP 8 guidelines for Python code
- Use meaningful variable and function names
- Add docstrings to functions and classes
- Keep functions focused and small when possible
- Comment complex algorithms or non-obvious code

### Example Function Documentation

```python
def analyze_video(video_path, threshold=0.5):
    """
    Analyze video and detect scene cuts
    
    Args:
        video_path (str): Path to the video file
        threshold (float): Detection sensitivity (0.0-1.0)
        
    Returns:
        pandas.DataFrame: Detected cuts with timestamps
        
    Raises:
        ValueError: If video file cannot be read
    """
    # Implementation
```

## Testing

Before submitting a PR:
- Test with different video formats and resolutions
- Verify the output files are correct
- Check for any error messages or warnings
- Test edge cases (empty videos, very long videos, etc.)

## Project Structure

```
video-sound-sync/
├── cut_detector.py       # Video cut detection
├── vision_analyzer.py    # OpenAI Vision API integration
├── audio_rag_setup.py    # Audio database setup
├── sample_finder.py      # Smart sample matching
├── xml_generator.py      # Timeline generation
└── docs/                 # Documentation
```

## Areas Where We Need Help

- **Testing**: Different video formats, edge cases
- **Documentation**: More examples, tutorials, FAQ
- **Features**: See open issues tagged "enhancement"
- **Performance**: Optimization opportunities
- **Platform support**: Testing on different OS

## Questions?

If you have questions about contributing:
- Check existing issues and pull requests
- Create a new issue with the "question" label
- Be patient - maintainers may take a few days to respond

## License

By contributing, you agree that your contributions will be licensed under the GPL v3 License.

Thank you for helping make Video Sound Sync better! 🎬🔊
