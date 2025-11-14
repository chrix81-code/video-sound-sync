# Example Workflow

This directory contains example scripts and documentation for using Video Sound Sync.

## Quick Example

Here's a complete workflow from start to finish:

### 1. Prepare Your Files

```bash
# Your video file
VIDEO="example_video.mp4"

# Your sample library (create a list)
find /path/to/your/samples -name "*.wav" > sample_library_list.txt
```

### 2. Detect Cuts

```bash
python cut_detector.py $VIDEO \
  --output analysis \
  --pixel-threshold 0.2 \
  --hist-threshold 0.5 \
  --min-gap 0.5
```

**Expected output:**
- `analysis/schnitte_liste.csv` - List of detected cuts
- `analysis/schnitt_frames/` - Frame images
- Console output showing number of cuts found

### 3. Analyze Frames with AI

```bash
# Make sure OPENAI_API_KEY is set
export OPENAI_API_KEY="your-key-here"

python vision_analyzer.py analysis/schnitt_frames
```

**Expected output:**
- `openai_results/openai_analysis.csv` - Scene descriptions
- `openai_results/*.json` - Detailed analysis per frame
- Cost estimation

**Tip:** Start with a short video clip (30 seconds) to minimize API costs while testing.

### 4. Set Up Audio Database (One-time)

```bash
python audio_rag_setup.py sample_library_list.txt
```

**This takes several hours for large libraries!**
- Progress is saved every 1000 samples
- Can be interrupted with Ctrl+C and resumed
- Creates `audio_rag_db/` directory

**Tip:** Start with a subset of samples for testing:
```bash
head -1000 sample_library_list.txt > test_samples.txt
python audio_rag_setup.py test_samples.txt
```

### 5. Find Matching Sounds

```bash
python sample_finder.py openai_results/openai_analysis.csv \
  --output scene_samples_rag \
  --samples 5
```

**Expected output:**
- `scene_samples_rag/scene_XXXXXX_*/` - Folders with matched samples
- `scene_samples_rag/_REPORT.txt` - Statistics

### 6. Generate Timeline

```bash
python xml_generator.py \
  openai_results/openai_analysis.csv \
  scene_samples_rag \
  --output my_project_timeline \
  --fps 25 \
  --sample-rate 48000
```

**Expected output:**
- `my_project_timeline.fcpxml` - Ready to import!

### 7. Import into Logic Pro X

1. Open Logic Pro X
2. Go to Preferences → Advanced
3. Enable ALL "Advanced Tools"
4. Restart Logic Pro X
5. File → Import → Final Cut Pro XML
6. Select `my_project_timeline.fcpxml`

**Result:** All audio samples on separate tracks, synchronized to video cuts!

## Advanced Examples

### Example 1: High-Sensitivity Cut Detection

For fast-paced editing with many cuts:

```bash
python cut_detector.py fast_edit.mp4 \
  --pixel-threshold 0.15 \
  --hist-threshold 0.4 \
  --edge-threshold 0.4 \
  --min-gap 0.3
```

### Example 2: Low-Sensitivity for Gradual Transitions

For videos with slow fades and dissolves:

```bash
python cut_detector.py slow_fade.mp4 \
  --pixel-threshold 0.4 \
  --hist-threshold 0.6 \
  --edge-threshold 0.7 \
  --min-gap 1.0
```

### Example 3: More Samples Per Scene

For richer sound design:

```bash
python sample_finder.py openai_results/openai_analysis.csv \
  --samples 10
```

### Example 4: Batch Processing Multiple Videos

```bash
#!/bin/bash
for video in videos/*.mp4; do
    echo "Processing $video..."
    python cut_detector.py "$video" --output "analysis_$(basename $video .mp4)"
done
```

## Cost Estimation

### OpenAI Vision API Costs (approximate)

- GPT-4o: ~$2.50 per 1M tokens
- Typical frame analysis: ~1000 tokens
- **Example:** 50 cuts = ~50,000 tokens = ~$0.13

**Tips to minimize costs:**
- Use shorter test videos first
- Adjust cut detection thresholds to reduce false positives
- Consider `gpt-4o-mini` for testing (change in `vision_analyzer.py`)

### Processing Time Estimates

- **Cut Detection:** 1-2 minutes per hour of video
- **Vision Analysis:** 1-2 seconds per frame (API dependent)
- **Audio RAG Setup:** 2-5 hours for 45,000 samples (one-time)
- **Sample Finding:** 5-10 seconds per scene
- **XML Generation:** Nearly instant

## Troubleshooting Examples

### Problem: Too Many Cuts Detected

```bash
# Increase thresholds and minimum gap
python cut_detector.py video.mp4 \
  --pixel-threshold 0.3 \
  --hist-threshold 0.6 \
  --min-gap 1.0
```

### Problem: Missing Obvious Cuts

```bash
# Decrease thresholds
python cut_detector.py video.mp4 \
  --pixel-threshold 0.15 \
  --hist-threshold 0.4 \
  --min-gap 0.3
```

### Problem: Poor Sample Matches

Check the vision analysis quality:
```bash
# Review the CSV
cat openai_results/openai_analysis.csv | head -20

# Check specific JSON files
cat openai_results/schnitt_000125_openai.json | python -m json.tool
```

### Problem: Out of Memory

Process in smaller batches:
```bash
# Split video into segments first
ffmpeg -i long_video.mp4 -t 600 -c copy segment1.mp4
```

## Tips and Best Practices

1. **Start Small:** Test with a 30-second clip before processing long videos
2. **Review Cuts:** Check `analysis/visualization.mp4` to verify cut detection
3. **Iterate:** Adjust parameters based on results
4. **Backup:** Keep original video files safe
5. **Monitor Costs:** Track OpenAI API usage in your dashboard
6. **Sample Library:** Organize samples by category for better results
7. **Test Database:** Create a small test database first

## Need Help?

- Check the main [README.md](../README.md)
- Review [INSTALL.md](../INSTALL.md)
- Open an issue on GitHub
- Read the inline code documentation

---

**Ready to create your first project?** Start with the Quick Example above!
