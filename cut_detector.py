#!/usr/bin/env python3
"""
Video Cut Detector
Part of Video Sound Sync - Automatic sound synchronization for video editing

Analyzes video files and detects scene cuts using multiple methods:
- Pixel change detection
- Color histogram analysis
- Edge structure analysis

Copyright (C) 2025 Video Sound Sync Contributors
Licensed under GPL v3 - see LICENSE file
"""

import cv2
import numpy as np
import pandas as pd
from datetime import timedelta
import os
import argparse
from pathlib import Path


class CutDetector:
    """Intelligent video cut detection using multiple analysis methods"""
    
    def __init__(self, pixel_threshold=0.2, hist_threshold=0.5, 
                 edge_threshold=0.5, min_gap=0.5):
        """
        Initialize cut detector with analysis parameters
        
        Args:
            pixel_threshold: Fraction of pixels that must change (0.0-1.0)
            hist_threshold: Color histogram change threshold (0.0-1.0)
            edge_threshold: Edge structure change threshold (0.0-1.0)
            min_gap: Minimum seconds between detected cuts
        """
        self.pixel_threshold = pixel_threshold
        self.hist_threshold = hist_threshold
        self.edge_threshold = edge_threshold
        self.min_gap = min_gap
        
    def analyze_video(self, video_path, export_frames=True, output_dir="analysis"):
        """
        Analyze video and detect all scene cuts
        
        Args:
            video_path: Path to video file
            export_frames: Whether to export frame images at cut points
            output_dir: Directory for output files
            
        Returns:
            pandas.DataFrame with detected cuts and metadata
        """
        # Create output directories
        os.makedirs(output_dir, exist_ok=True)
        frame_export_dir = os.path.join(output_dir, "schnitt_frames")
        if export_frames:
            os.makedirs(frame_export_dir, exist_ok=True)
            
        # Open video
        cap = cv2.VideoCapture(video_path)
        fps = cap.get(cv2.CAP_PROP_FPS)
        frame_count = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        
        print(f"\n{'='*70}")
        print("Video Cut Detector")
        print(f"{'='*70}")
        print(f"Video: {video_path}")
        print(f"Resolution: {width}x{height}")
        print(f"FPS: {fps}")
        print(f"Total frames: {frame_count}")
        print(f"Duration: {timedelta(seconds=frame_count/fps)}")
        print(f"{'='*70}\n")
        
        cuts = []
        min_frame_gap = int(fps * self.min_gap)
        last_cut_frame = -min_frame_gap - 1
        
        # Export initial frame (frame 5)
        for i in range(5):
            ret, frame = cap.read()
            if not ret:
                raise ValueError(f"Could not read frame {i} from video")
            
            if i == 4 and export_frames:
                self._export_initial_frame(frame, frame_export_dir, fps, cuts)
        
        # Reset video to beginning
        cap.release()
        cap = cv2.VideoCapture(video_path)
        
        # Read first frame for comparison
        ret, prev_frame = cap.read()
        if not ret:
            raise ValueError("Could not read video")
            
        prev_gray = cv2.cvtColor(prev_frame, cv2.COLOR_BGR2GRAY)
        prev_edges = cv2.Canny(prev_gray, 100, 200)
        prev_hist = self._compute_histogram(prev_frame)
        
        # Skip first 4 frames (already processed)
        for i in range(4):
            cap.read()
        
        frame_idx = 5
        print("Analyzing video for cuts...")
        
        # Process all frames
        while True:
            ret, frame = cap.read()
            if not ret:
                break
            
            # Compute current frame features
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            edges = cv2.Canny(gray, 100, 200)
            hist = self._compute_histogram(frame)
            
            # Calculate changes
            pixel_change = self._compute_pixel_change(prev_gray, gray, width, height)
            hist_change = self._compute_hist_change(prev_hist, hist)
            edge_change = self._compute_edge_change(prev_edges, edges, width, height)
            
            # Weighted combined score
            combined_score = (
                pixel_change * 0.4 + 
                hist_change * 0.4 + 
                edge_change * 0.2
            )
            
            # Detect cut
            is_cut, cut_type = self._is_cut(pixel_change, hist_change, edge_change)
            
            # Check minimum gap requirement
            if is_cut and (frame_idx - last_cut_frame) > min_frame_gap:
                cut_data = self._create_cut_data(
                    frame_idx, fps, frame, prev_gray, gray, 
                    combined_score, pixel_change, hist_change, edge_change,
                    cut_type, frame_export_dir, export_frames
                )
                cuts.append(cut_data)
                last_cut_frame = frame_idx
            
            # Update previous frame data
            prev_gray = gray
            prev_edges = edges
            prev_hist = hist
            frame_idx += 1
            
            # Progress indicator
            if frame_idx % 500 == 0:
                progress = (frame_idx / frame_count) * 100
                print(f"  Progress: {progress:.1f}% ({frame_idx}/{frame_count} frames)")
        
        cap.release()
        
        # Create DataFrame
        df = pd.DataFrame(cuts)
        if not df.empty:
            df = df.sort_values('Frame').reset_index(drop=True)
        
        print(f"\n✓ Analysis complete!")
        print(f"  Found {len(cuts)} cuts")
        print(f"  Exported {len(cuts)} frame images" if export_frames else "")
        
        return df
    
    def _compute_histogram(self, frame):
        """Compute normalized color histogram"""
        hist = cv2.calcHist([frame], [0, 1, 2], None, [8, 8, 8], 
                           [0, 256, 0, 256, 0, 256])
        return cv2.normalize(hist, hist).flatten()
    
    def _compute_pixel_change(self, prev_gray, gray, width, height):
        """Compute fraction of changed pixels"""
        diff = cv2.absdiff(prev_gray, gray)
        changed_pixels = np.sum(diff > 30)
        return changed_pixels / (width * height)
    
    def _compute_hist_change(self, prev_hist, hist):
        """Compute histogram difference"""
        correlation = cv2.compareHist(prev_hist, hist, cv2.HISTCMP_CORREL)
        return 1.0 - correlation
    
    def _compute_edge_change(self, prev_edges, edges, width, height):
        """Compute edge structure difference"""
        diff = cv2.absdiff(prev_edges, edges)
        changed_edges = np.sum(diff > 0)
        return changed_edges / (width * height)
    
    def _is_cut(self, pixel_change, hist_change, edge_change):
        """Determine if frame represents a cut"""
        is_cut = False
        cut_type = []
        
        if pixel_change >= self.pixel_threshold:
            is_cut = True
            cut_type.append("Pixel")
        
        if hist_change >= self.hist_threshold:
            is_cut = True
            cut_type.append("Color")
        
        if edge_change >= self.edge_threshold:
            is_cut = True
            cut_type.append("Structure")
        
        return is_cut, " + ".join(cut_type)
    
    def _create_cut_data(self, frame_idx, fps, frame, prev_gray, gray,
                        combined_score, pixel_change, hist_change, edge_change,
                        cut_type, export_dir, export_frames):
        """Create cut data dictionary"""
        timestamp = frame_idx / fps
        
        # Brightness direction
        direction = "Brightening" if np.mean(gray) > np.mean(prev_gray) else "Darkening"
        
        # Scene brightness classification
        curr_brightness = np.mean(gray)
        scene_type = "Dark" if curr_brightness < 90 else "Normal"
        
        # Export frame
        frame_filename = ""
        if export_frames:
            frame_filename = f"schnitt_{frame_idx:06d}_{direction}_{scene_type}.jpg"
            frame_path = os.path.join(export_dir, frame_filename)
            cv2.imwrite(frame_path, frame)
        
        return {
            'Zeitpunkt': str(timedelta(seconds=timestamp)),
            'Sekunden': round(timestamp, 3),
            'Frame': frame_idx,
            'Typ': f"Cut ({direction})",
            'SzeneTyp': scene_type,
            'Score': round(combined_score, 3),
            'PixelChange': round(pixel_change * 100, 1),
            'FarbChange': round(hist_change * 100, 1),
            'StrukturChange': round(edge_change * 100, 1),
            'Helligkeit': round(curr_brightness, 1),
            'Bildpfad': frame_filename,
            'Beschreibung': f"Cut ({cut_type}) with score {round(combined_score, 2)}"
        }
    
    def _export_initial_frame(self, frame, export_dir, fps, cuts):
        """Export the initial frame (frame 5)"""
        filename = "schnitt_000005_startframe_initial.jpg"
        filepath = os.path.join(export_dir, filename)
        cv2.imwrite(filepath, frame)
        
        brightness = np.mean(cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY))
        
        cuts.append({
            'Zeitpunkt': str(timedelta(seconds=5/fps)),
            'Sekunden': round(5/fps, 3),
            'Frame': 5,
            'Typ': "Startframe",
            'SzeneTyp': "Normal" if brightness >= 90 else "Dark",
            'Score': 0.0,
            'PixelChange': 0.0,
            'FarbChange': 0.0,
            'StrukturChange': 0.0,
            'Helligkeit': round(brightness, 1),
            'Bildpfad': filename,
            'Beschreibung': "Initial start frame (frame 5)"
        })


def main():
    parser = argparse.ArgumentParser(
        description='Detect scene cuts in video files',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python cut_detector.py video.mp4
  python cut_detector.py video.mp4 --pixel-threshold 0.3 --output my_analysis
  python cut_detector.py video.mp4 --no-export-frames
        """
    )
    
    parser.add_argument('video', help='Path to video file')
    parser.add_argument('--output', '-o', default='analysis',
                       help='Output directory (default: analysis)')
    parser.add_argument('--pixel-threshold', type=float, default=0.2,
                       help='Pixel change threshold (default: 0.2)')
    parser.add_argument('--hist-threshold', type=float, default=0.5,
                       help='Histogram change threshold (default: 0.5)')
    parser.add_argument('--edge-threshold', type=float, default=0.5,
                       help='Edge change threshold (default: 0.5)')
    parser.add_argument('--min-gap', type=float, default=0.5,
                       help='Minimum seconds between cuts (default: 0.5)')
    parser.add_argument('--no-export-frames', action='store_true',
                       help='Do not export frame images')
    
    args = parser.parse_args()
    
    if not os.path.exists(args.video):
        print(f"Error: Video file not found: {args.video}")
        return 1
    
    # Create detector
    detector = CutDetector(
        pixel_threshold=args.pixel_threshold,
        hist_threshold=args.hist_threshold,
        edge_threshold=args.edge_threshold,
        min_gap=args.min_gap
    )
    
    # Analyze video
    try:
        df = detector.analyze_video(
            args.video,
            export_frames=not args.no_export_frames,
            output_dir=args.output
        )
        
        # Save results
        if not df.empty:
            csv_path = os.path.join(args.output, "schnitte_liste.csv")
            df.to_csv(csv_path, index=False, encoding='utf-8')
            print(f"\n✓ Results saved to: {csv_path}")
            
            # Print preview
            print(f"\nPreview of first 5 cuts:")
            preview_cols = ['Frame', 'Sekunden', 'Typ', 'Score']
            print(df[preview_cols].head().to_string(index=False))
        else:
            print("\nNo cuts detected in video.")
        
        print(f"\nNext step: Run vision_analyzer.py on {args.output}/schnitt_frames")
        
    except Exception as e:
        print(f"\nError: {str(e)}")
        import traceback
        traceback.print_exc()
        return 1
    
    return 0


if __name__ == "__main__":
    exit(main())
