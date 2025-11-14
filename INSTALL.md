# Installation Guide

This guide will help you install Video Sound Sync and all its dependencies.

## System Requirements

- **Operating System**: macOS, Linux, or Windows 10/11
- **Python**: 3.8 or higher
- **RAM**: Minimum 8GB (16GB recommended for large sample libraries)
- **Storage**: At least 10GB free space for database and temporary files
- **GPU**: Optional, but recommended for faster CLAP embedding generation

## Prerequisites

### 1. Python Installation

**macOS/Linux:**
```bash
python3 --version  # Should be 3.8 or higher
```

If Python is not installed:
- macOS: Install via [Homebrew](https://brew.sh/): `brew install python3`
- Linux: `sudo apt-get install python3 python3-pip` (Ubuntu/Debian)

**Windows:**
Download from [python.org](https://www.python.org/downloads/) and ensure "Add Python to PATH" is checked during installation.

### 2. OpenAI API Key

1. Create an account at [OpenAI](https://platform.openai.com/)
2. Generate an API key from [API Keys page](https://platform.openai.com/api-keys)
3. Set the environment variable:

**macOS/Linux:**
```bash
export OPENAI_API_KEY="your-api-key-here"
# Add to ~/.bashrc or ~/.zshrc for persistence
```

**Windows:**
```cmd
set OPENAI_API_KEY=your-api-key-here
# Or set permanently via System Environment Variables
```

## Installation Steps

### Step 1: Clone the Repository

```bash
git clone https://github.com/yourusername/video-sound-sync.git
cd video-sound-sync
```

### Step 2: Create Virtual Environment (Recommended)

```bash
# Create virtual environment
python3 -m venv venv

# Activate it
# macOS/Linux:
source venv/bin/activate
# Windows:
venv\Scripts\activate
```

### Step 3: Install Dependencies

```bash
pip install -r requirements.txt
```

This will install:
- OpenCV for video processing
- PyTorch for CLAP embeddings
- FAISS for vector search
- Pandas for data processing
- And other required libraries

**Note for Apple Silicon (M1/M2/M3) users:**
PyTorch will automatically use MPS (Metal Performance Shaders) for GPU acceleration.

**Note for NVIDIA GPU users:**
For CUDA support, install PyTorch with CUDA:
```bash
pip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu118
pip install faiss-gpu
```

## Verification

Test your installation:

```bash
# Test Python imports
python -c "import cv2, pandas, torch; print('✓ All imports successful')"

# Check OpenAI API key
python -c "import os; print('✓ API key set' if os.getenv('OPENAI_API_KEY') else '✗ API key missing')"

# Check GPU availability (optional)
python -c "import torch; print(f'GPU: {torch.backends.mps.is_available() or torch.cuda.is_available()}')"
```

## Troubleshooting

### SSL Certificate Errors (macOS)

If you get SSL errors when downloading CLAP models:
```bash
pip install --upgrade certifi
```

### Memory Errors During Installation

If pip runs out of memory:
```bash
pip install --no-cache-dir -r requirements.txt
```

### OpenCV Import Errors

On some Linux systems:
```bash
sudo apt-get install libgl1-mesa-glx libglib2.0-0
```

### Permission Errors (macOS/Linux)

If you get permission errors:
```bash
pip install --user -r requirements.txt
```

### FAISS Installation Issues

If FAISS fails to install:
```bash
# Try conda instead
conda install -c conda-forge faiss-cpu
# Or for GPU:
conda install -c conda-forge faiss-gpu
```

## Platform-Specific Notes

### macOS
- Metal Performance Shaders (MPS) will be used automatically for M1/M2/M3 chips
- Some users report better performance with Rosetta 2 on M1 chips for FAISS

### Linux
- Ensure you have the required system libraries for OpenCV
- Consider using conda for easier dependency management

### Windows
- Use PowerShell or Command Prompt as Administrator if you encounter permission issues
- Windows Defender may slow down file operations; add project folder to exclusions

## Next Steps

After successful installation:

1. **Prepare your sample library** - Create a list of all audio files
2. **Test with a short video** - Start with a 30-second clip to verify everything works
3. **Read the README** - Familiarize yourself with the workflow
4. **Check out examples** - See example commands in README.md

## Getting Help

If you encounter issues:

1. Check the [FAQ](README.md#faq) in the README
2. Search [existing issues](https://github.com/yourusername/video-sound-sync/issues)
3. Create a new issue with:
   - Your OS and Python version
   - Complete error message
   - Steps you've already tried

---

**Installation successful?** 🎉 Head over to [README.md](README.md) to start using Video Sound Sync!
