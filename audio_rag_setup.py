#!/usr/bin/env python3
"""
Audio RAG Setup
Part of Video Sound Sync - Automatic sound synchronization for video editing

Creates a searchable vector database of audio samples using CLAP embeddings
and FAISS for fast semantic audio search

Copyright (C) 2025 Video Sound Sync Contributors
Licensed under GPL v3 - see LICENSE file
"""

import os
import json
import numpy as np
from pathlib import Path
from tqdm import tqdm
import torch
from typing import List, Dict, Tuple
import pickle

# SSL Fix für macOS
import ssl
try:
    import certifi
    ssl._create_default_https_context = ssl.create_default_context
except ImportError:
    ssl._create_default_https_context = ssl._create_unverified_context
    print("Warning: SSL certificate verification disabled for downloads")

# CLAP Model importieren
try:
    import laion_clap
except ImportError:
    print("Installing laion-clap...")
    os.system("pip install laion-clap")
    import laion_clap

# Vector Store - FAISS (zuverlässiger als ChromaDB)
try:
    import faiss
except ImportError:
    print("Installing faiss-cpu...")
    os.system("pip install faiss-cpu")
    import faiss


class AudioRAG:
    """RAG System für Audio-Samples mit CLAP Embeddings und FAISS"""
    
    def __init__(self, db_path: str = "./audio_rag_db", model_path: str = None):
        """
        Initialize Audio RAG System
        
        Args:
            db_path: Pfad zur Vector Database
            model_path: Optional - Pfad zum vorherigen CLAP Checkpoint
        """
        self.db_path = db_path
        os.makedirs(db_path, exist_ok=True)
        
        # Pfade für FAISS Index und Metadaten
        self.index_path = os.path.join(db_path, "faiss_index.bin")
        self.metadata_path = os.path.join(db_path, "metadata.pkl")
        
        # CLAP Model laden (optimiert für M2)
        print("Loading CLAP model...")
        self.model = laion_clap.CLAP_Module(enable_fusion=False)
        
        try:
            if model_path and os.path.exists(model_path):
                self.model.load_ckpt(ckpt=model_path)
                print(f"Loaded CLAP model from: {model_path}")
            else:
                self.model.load_ckpt()
                print("CLAP model loaded successfully")
        except Exception as e:
            print(f"Error loading CLAP model: {e}")
            print("\nTrying alternative download method...")
            self._download_clap_model_alternative()
            self.model.load_ckpt()
        
        # Auf MPS (Metal Performance Shaders) für M2 Mac
        self.device = "mps" if torch.backends.mps.is_available() else "cpu"
        print(f"Using device: {self.device}")
        
        # FAISS Index initialisieren
        print("Initializing FAISS index...")
        self.dimension = 512  # CLAP embedding dimension
        
        # Index und Metadaten laden oder neu erstellen
        if os.path.exists(self.index_path) and os.path.exists(self.metadata_path):
            print("Loading existing FAISS index...")
            self.index = faiss.read_index(self.index_path)
            with open(self.metadata_path, 'rb') as f:
                self.metadata = pickle.load(f)
            print(f"Loaded {len(self.metadata)} samples from database")
        else:
            print("Creating new FAISS index...")
            # IndexFlatL2 = L2 distance, genau und einfach
            self.index = faiss.IndexFlatL2(self.dimension)
            self.metadata = []
            print("Created new empty index")
    
    def _download_clap_model_alternative(self):
        """Alternative download method using huggingface_hub"""
        try:
            from huggingface_hub import hf_hub_download
            print("Downloading CLAP model from HuggingFace...")
            
            cache_dir = os.path.expanduser("~/.cache/laion_clap")
            os.makedirs(cache_dir, exist_ok=True)
            
            model_file = hf_hub_download(
                repo_id="lukewys/laion_clap",
                filename="music_audioset_epoch_15_esc_90.14.pt",
                cache_dir=cache_dir
            )
            print(f"Model downloaded to: {model_file}")
            
        except ImportError:
            print("Installing huggingface_hub...")
            os.system("pip install huggingface_hub")
            self._download_clap_model_alternative()
        except Exception as e:
            print(f"Alternative download failed: {e}")
            print("\nPlease download manually:")
            print("1. Go to: https://huggingface.co/lukewys/laion_clap")
            print("2. Download: music_audioset_epoch_15_esc_90.14.pt")
            print("3. Place in: ~/.cache/laion_clap/")
    
    def save_index(self):
        """Speichert FAISS Index und Metadaten"""
        print("Saving FAISS index...")
        faiss.write_index(self.index, self.index_path)
        with open(self.metadata_path, 'wb') as f:
            pickle.dump(self.metadata, f)
        print(f"✓ Saved {len(self.metadata)} samples")
    
    def extract_metadata_from_filename(self, filepath: str) -> Dict:
        """Extrahiert Metadaten aus dem Dateinamen"""
        filename = os.path.basename(filepath)
        category = filename[:4] if len(filename) >= 4 else "UNKN"
        
        return {
            "filename": filename,
            "filepath": filepath,
            "category": category,
            "description": filename.replace('.wav', '').replace('_', ' '),
            "library": filepath.split('/')[5] if '/' in filepath and len(filepath.split('/')) > 5 else "unknown"
        }
    
    def process_audio_file(self, audio_path: str) -> np.ndarray:
        """Verarbeitet eine Audio-Datei und gibt CLAP Embedding zurück"""
        try:
            audio_embed = self.model.get_audio_embedding_from_filelist(
                x=[audio_path],
                use_tensor=False
            )
            return audio_embed[0]
        except Exception as e:
            print(f"Error processing {audio_path}: {e}")
            return None
    
    def index_samples(self, sample_list_file: str, batch_size: int = 100, 
                     start_from: int = 0, save_every: int = 1000):
        """
        Indexiert alle Samples aus der Liste
        
        Args:
            sample_list_file: Pfad zur Textdatei mit Sample-Pfaden
            batch_size: Anzahl Samples pro Batch
            start_from: Index zum Fortsetzen (bei Unterbrechung)
            save_every: Speichere Index alle N Samples
        """
        print(f"Reading sample list from {sample_list_file}...")
        
        with open(sample_list_file, 'r', encoding='utf-8', errors='ignore') as f:
            sample_paths = [line.strip() for line in f 
                          if line.strip() 
                          and not line.strip().endswith('.DS_Store')
                          and line.lower().strip().endswith('.wav')]
        
        print(f"Found {len(sample_paths)} samples to index")
        
        if start_from > 0:
            sample_paths = sample_paths[start_from:]
            print(f"Starting from index {start_from}")
        
        processed = 0
        errors = 0
        
        try:
            for i in tqdm(range(0, len(sample_paths), batch_size), desc="Indexing batches"):
                batch_paths = sample_paths[i:i+batch_size]
                
                batch_embeddings = []
                batch_metadatas = []
                
                for audio_path in batch_paths:
                    if not os.path.exists(audio_path):
                        errors += 1
                        continue
                    
                    embedding = self.process_audio_file(audio_path)
                    if embedding is None:
                        errors += 1
                        continue
                    
                    metadata = self.extract_metadata_from_filename(audio_path)
                    
                    batch_embeddings.append(embedding)
                    batch_metadatas.append(metadata)
                    processed += 1
                
                # Batch zu FAISS hinzufügen
                if batch_embeddings:
                    embeddings_array = np.array(batch_embeddings).astype('float32')
                    self.index.add(embeddings_array)
                    self.metadata.extend(batch_metadatas)
                
                # Regelmäßig speichern
                if processed % save_every == 0:
                    self.save_index()
            
            # Final save
            self.save_index()
            
        except KeyboardInterrupt:
            print("\n\nIndexing interrupted by user!")
            print("Saving progress...")
            self.save_index()
            print(f"✓ Progress saved at {processed} samples")
            raise
        
        print(f"\n✓ Indexing complete!")
        print(f"  Successfully processed: {processed}")
        print(f"  Errors: {errors}")
        print(f"  Total in database: {len(self.metadata)}")
    
    def search_by_text(self, query: str, n_results: int = 10) -> List[Dict]:
        """Suche nach Samples mit Text-Query"""
        if len(self.metadata) == 0:
            print("Database is empty!")
            return []
        
        print(f"Searching for: '{query}'...")
        
        # Text-Embedding mit CLAP erstellen
        text_embed = self.model.get_text_embedding([query], use_tensor=False)
        text_embed_array = np.array([text_embed[0]]).astype('float32')
        
        # In FAISS suchen
        k = min(n_results, len(self.metadata))
        distances, indices = self.index.search(text_embed_array, k)
        
        # Ergebnisse formatieren
        matches = []
        for i, idx in enumerate(indices[0]):
            if idx < len(self.metadata):  # Safety check
                matches.append({
                    'index': int(idx),
                    'distance': float(distances[0][i]),
                    'metadata': self.metadata[idx]
                })
        
        return matches
    
    def search_by_audio(self, audio_path: str, n_results: int = 10) -> List[Dict]:
        """Suche nach ähnlichen Samples mit Audio-Query"""
        if len(self.metadata) == 0:
            print("Database is empty!")
            return []
        
        print(f"Searching for similar sounds to: {audio_path}...")
        
        # Audio-Embedding erstellen
        audio_embed = self.process_audio_file(audio_path)
        if audio_embed is None:
            return []
        
        audio_embed_array = np.array([audio_embed]).astype('float32')
        
        # In FAISS suchen
        k = min(n_results, len(self.metadata))
        distances, indices = self.index.search(audio_embed_array, k)
        
        # Ergebnisse formatieren
        matches = []
        for i, idx in enumerate(indices[0]):
            if idx < len(self.metadata):
                matches.append({
                    'index': int(idx),
                    'distance': float(distances[0][i]),
                    'metadata': self.metadata[idx]
                })
        
        return matches
    
    def get_stats(self) -> Dict:
        """Statistiken über die Datenbank"""
        return {
            "total_samples": len(self.metadata),
            "database_path": self.db_path,
            "device": self.device,
            "index_size_mb": os.path.getsize(self.index_path) / 1024 / 1024 if os.path.exists(self.index_path) else 0
        }


def main():
    """Beispiel-Verwendung"""
    
    print("="*60)
    print("Audio RAG System - CLAP + FAISS")
    print("="*60)
    print()
    
    # RAG System initialisieren
    print("Initializing Audio RAG System...")
    rag = AudioRAG(db_path="./audio_rag_db")
    
    # Statistiken anzeigen
    stats = rag.get_stats()
    print("\n" + "="*60)
    print("Current Database Statistics")
    print("="*60)
    for key, value in stats.items():
        print(f"  {key}: {value}")
    print("="*60 + "\n")
    
    # Samples indexieren
    sample_list = "sample_library_list.txt"
    
    if not os.path.exists(sample_list):
        print(f"Error: {sample_list} not found!")
        print("Please make sure sample_library_list.txt is in the current directory.")
        return
    
    if len(rag.metadata) == 0:
        print("Database is empty. Starting initial indexing...")
        print("This will take several hours for ~45,000 samples.")
        print("Progress is saved every 1000 samples.")
        print("You can interrupt with Ctrl+C and resume later.\n")
        
        try:
            rag.index_samples(sample_list, batch_size=50, save_every=1000)
        except KeyboardInterrupt:
            print("\n\nIndexing interrupted.")
            print("Run the script again to continue.")
            return
    else:
        print("Database already contains samples. Skipping indexing.")
        print("To reindex, delete the './audio_rag_db' folder and run again.\n")
    
    # Beispiel-Suchen
    if len(rag.metadata) > 0:
        print("\n" + "="*60)
        print("Example Text-Based Searches")
        print("="*60 + "\n")
        
        queries = [
            "dragon roar",
            "footsteps on wood",
            "magic spell",
            "water splash",
            "ghost scream"
        ]
        
        for query in queries:
            results = rag.search_by_text(query, n_results=3)
            print(f"Query: '{query}'")
            if results:
                for i, match in enumerate(results, 1):
                    print(f"  {i}. {match['metadata']['filename']}")
                    print(f"     Distance: {match['distance']:.3f}")
            else:
                print("  No results found")
            print()
    
    print("="*60)
    print("✓ Setup complete! Your Audio RAG system is ready.")
    print("="*60)
    print("\nNext steps:")
    print("  1. Run: python3 audio_search_v4.py")
    print("     For interactive search interface")
    print()
    print("  2. Use in your code:")
    print("     from audio_rag_setup_v4 import AudioRAG")
    print("     rag = AudioRAG()")
    print("     results = rag.search_by_text('your query here')")
    print()


if __name__ == "__main__":
    main()
