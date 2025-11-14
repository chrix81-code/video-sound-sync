# 🎬🔊 Video Sound Sync

[![License: GPL v3](https://img.shields.io/badge/License-GPLv3-blue.svg)](https://www.gnu.org/licenses/gpl-3.0)
[![Python 3.8+](https://img.shields.io/badge/python-3.8+-blue.svg)](https://www.python.org/downloads/)

**Automatic sound effect synchronization for video editing using AI vision analysis and audio RAG (Retrieval-Augmented Generation)**

Video Sound Sync is an intelligent workflow that analyzes video cuts, identifies visual content using OpenAI Vision API, and automatically finds matching sound effects from your sample library using CLAP embeddings and semantic search.

## 🎯 Features

- **🎬 Intelligent Cut Detection**: Multi-method video analysis detecting scene changes with pixel, color, and structural analysis
- **👁️ AI Vision Analysis**: Automatic scene understanding using OpenAI's GPT-4 Vision API
- **🔊 Smart Audio Matching**: Semantic audio search using CLAP embeddings and FAISS vector database
- **📊 Professional Export**: Generate Final Cut Pro X / Logic Pro X compatible XML timelines
- **⚡ Batch Processing**: Process entire videos in one go
- **📈 Detailed Reports**: Comprehensive analysis reports and statistics

## 🚀 Quick Start

### Prerequisites

- Python 3.8 or higher
- OpenAI API key
- Audio sample library (WAV or AIFF format)

### Installation

```bash
# Clone the repository
git clone https://github.com/yourusername/video-sound-sync.git
cd video-sound-sync

# Install dependencies
pip install -r requirements.txt

# Set up your OpenAI API key
export OPENAI_API_KEY="your-api-key-here"
```

### Basic Usage

```bash
# 1. Analyze video and extract cut frames
python cut_detector.py path/to/your/video.mp4

# 2. Analyze frames with AI vision
python vision_analyzer.py analysis/schnitt_frames

# 3. Set up audio RAG database (first time only)
python audio_rag_setup.py path/to/sample_library_list.txt

# 4. Find matching sounds for each scene
python sample_finder.py openai_results/openai_analysis.csv

# 5. Generate timeline for your DAW
python xml_generator.py openai_results/openai_analysis.csv scene_samples_rag --output soundfx_timeline
```

## 📋 Detailed Workflow

### Step 1: Cut Detection

The `cut_detector.py` analyzes your video and detects scene changes using multiple methods:

```bash
python cut_detector.py video.mp4 \
  --pixel-threshold 0.2 \
  --hist-threshold 0.5 \
  --edge-threshold 0.5 \
  --min-gap 0.5
```

**Output:**
- `analysis/schnitte_liste.csv` - List of all detected cuts with timestamps
- `analysis/schnitt_frames/` - Extracted frame images at each cut point
- `analysis/visualization.mp4` - Video with marked cuts for verification

### Step 2: Vision Analysis

The `vision_analyzer.py` sends each frame to OpenAI Vision API for detailed scene understanding:

```bash
python vision_analyzer.py analysis/schnitt_frames
```

**Output:**
- `openai_results/openai_analysis.csv` - Comprehensive scene descriptions
- `openai_results/schnitt_XXXXXX_*.json` - Detailed JSON data per frame

The analysis focuses on sound-relevant information:
- Objects that produce sound (animals, vehicles, instruments)
- Activities that create sound (barking, typing, water flowing)
- Environmental acoustics (indoor/outdoor, quiet/noisy)
- Scene atmosphere and mood

### Step 3: Audio RAG Setup

The `audio_rag_setup.py` creates a searchable database of your audio samples:

```bash
# First, create a list of all your samples
find /path/to/samples -name "*.wav" > sample_library_list.txt

# Then build the RAG database
python audio_rag_setup.py sample_library_list.txt
```

This creates a FAISS vector database using CLAP (Contrastive Language-Audio Pretraining) embeddings, enabling semantic audio search.

**Note:** Initial indexing takes several hours for large libraries (~45,000 samples). Progress is saved automatically and can be resumed if interrupted.

### Step 4: Smart Sample Matching

The `sample_finder.py` uses intelligent term extraction and semantic search to find matching sounds:

```bash
python sample_finder.py openai_results/openai_analysis.csv \
  --output scene_samples_rag \
  --samples 5
```

**Features:**
- Prioritizes specific terms over generic ones (e.g., "Dog" over "Mammal")
- Recognizes context from labels and objects
- Maps visual elements to sound concepts
- Ensures sample diversity

**Output:**
- `scene_samples_rag/scene_XXXXXX_*/` - Folders with matched samples for each scene
- `scene_samples_rag/_REPORT.txt` - Detailed matching statistics

### Step 5: Timeline Generation

The `xml_generator.py` creates a professional timeline that can be imported into your DAW:

```bash
python xml_generator.py \
  openai_results/openai_analysis.csv \
  scene_samples_rag \
  --output soundfx_timeline \
  --fps 25 \
  --sample-rate 48000
```

**Output:**
- `soundfx_timeline.fcpxml` - Final Cut Pro X / Logic Pro X compatible XML

**Import in Logic Pro X:**
1. Enable all "Advanced Tools" in Preferences → Advanced
2. Restart Logic Pro X
3. File → Import → Final Cut Pro XML
4. Select the generated `.fcpxml` file

Each audio sample appears on its own track, precisely synchronized to the video cuts.

## 🔧 Configuration

### Cut Detection Parameters

```python
pixel_threshold = 0.2    # Percentage of pixels that must change (0.0-1.0)
hist_threshold = 0.5     # Color distribution change threshold (0.0-1.0)
edge_threshold = 0.5     # Structural change threshold (0.0-1.0)
min_gap = 0.5           # Minimum seconds between detected cuts
```

### Vision API Settings

```python
OPENAI_MODEL = "gpt-4o"           # or "gpt-4o-mini" for lower cost
MAX_TOKENS = 1000                 # Maximum response length
```

### Sample Matching

```python
SAMPLES_PER_SCENE = 5             # How many samples per cut
MIN_DIVERSITY_THRESHOLD = 0.3     # Minimum similarity difference between samples
```

## 📁 Project Structure

```
video-sound-sync/
├── cut_detector.py          # Step 1: Video analysis and cut detection
├── vision_analyzer.py       # Step 2: AI scene understanding
├── audio_rag_setup.py       # Step 3: Audio database creation
├── sample_finder.py         # Step 4: Smart sample matching
├── xml_generator.py         # Step 5: Timeline generation
├── requirements.txt         # Python dependencies
├── LICENSE                  # GPL v3 License
└── README.md               # This file
```

## 🎨 Example Output

### Cut Detection
```
Video loaded: movie.mp4
Resolution: 1920x1080, FPS: 25
Total frames: 15000
Duration: 0:10:00

Processing...
✓ Found 47 cuts
✓ Exported 47 frame images
✓ Created visualization video
```

### Vision Analysis
```
Processing 47 images...
✓ Frame 000125: Dog barking in backyard, outdoor scene
✓ Frame 000580: Car engine starting, urban environment
✓ Frame 001234: Baby crying, indoor nursery
...
Estimated cost: $0.47
```

### Sample Matching
```
Smart RAG Sample-Finder
Processing scenes...

Scene 000125: Dog
  ★ Primary: Dog, Canine
  ♪ Sound context: bark, woof, growl
  ✓ Found 5 samples (3 barks, 2 growls)

Scene 000580: Car
  ★ Primary: Car, Vehicle
  ♪ Sound context: engine, motor, traffic
  ✓ Found 5 samples (2 engines, 1 horn, 2 traffic)
```

## 🤝 Contributing

Contributions are welcome! Please feel free to submit a Pull Request.

1. Fork the repository
2. Create your feature branch (`git checkout -b feature/AmazingFeature`)
3. Commit your changes (`git commit -m 'Add some AmazingFeature'`)
4. Push to the branch (`git push origin feature/AmazingFeature`)
5. Open a Pull Request

## 📜 License

This project is licensed under the GNU General Public License v3.0 - see the [LICENSE](LICENSE) file for details.

## 🙏 Acknowledgments

- [OpenAI](https://openai.com/) for the GPT-4 Vision API
- [LAION](https://laion.ai/) for the CLAP audio embedding model
- [Facebook Research](https://github.com/facebookresearch/faiss) for FAISS vector search

## 📧 Contact

For questions, suggestions, or issues, please open an issue on GitHub.

## 🔮 Roadmap

- [ ] Support for multiple audio formats (MP3, OGG)
- [ ] Web interface for easier use
- [ ] Integration with more DAWs (Ableton, Reaper)
- [ ] Custom CLAP model training for specific sound libraries
- [ ] Real-time preview of matched sounds
- [ ] Advanced filtering and sample categorization
- [ ] Cloud-based processing option

---

**Made with ❤️ for video editors and sound designers**
