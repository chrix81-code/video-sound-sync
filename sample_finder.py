#!/usr/bin/env python3
"""
Smart Sample Finder
Part of Video Sound Sync - Automatic sound synchronization for video editing

Intelligently matches audio samples to video scenes using:
- RAG-based semantic search with CLAP embeddings
- Smart term extraction from vision analysis
- Context-aware sound mapping

Copyright (C) 2025 Video Sound Sync Contributors
Licensed under GPL v3 - see LICENSE file
"""

import os
import sys
import json
import pandas as pd
import argparse
import shutil
from pathlib import Path
from tqdm import tqdm
from collections import defaultdict, Counter
import re

# Import the RAG System
try:
    from audio_rag_setup import AudioRAG
except ImportError:
    print("ERROR: audio_rag_setup.py not found!")
    print("Make sure the module is in the same directory.")
    sys.exit(1)


# Konfiguration
OUTPUT_BASE_DIR = "scene_samples_rag"
SAMPLES_PER_SCENE = 5
MIN_DIVERSITY_THRESHOLD = 0.3


class SmartTermExtractor:
    """Intelligente Extraktion der relevantesten Begriffe aus Objekten UND Labels"""
    
    def __init__(self):
        # Hierarchie der Spezifität (höher = spezifischer)
        self.specificity_scores = {
            # Sehr spezifisch (Score 10)
            'Dog': 10, 'Cat': 10, 'Bird': 10, 'Baby': 10, 'Child': 10,
            'Piano': 10, 'Guitar': 10, 'Drum': 10, 'Violin': 10,
            'Car': 10, 'Bicycle': 10, 'Motorcycle': 10, 'Train': 10,
            'Horse': 10, 'Cow': 10, 'Sheep': 10, 'Pig': 10,
            'Bee': 10, 'Butterfly': 10, 'Spider': 10,
            'Phone': 10, 'Computer': 10, 'Television': 10,
            'Tree': 10, 'Flower': 10, 'Rose': 10,
            'Ocean': 10, 'Mountain': 10, 'Forest': 10,
            'Rain': 10, 'Thunder': 10, 'Fire': 10,
            'Kitchen': 10, 'Bedroom': 10, 'Bathroom': 10,
            'Puppy': 10, 'Kitten': 10, 'Chicken': 10,
            
            # Mittel spezifisch (Score 5)
            'Person': 5, 'People': 5, 'Human': 5,
            'Vehicle': 5, 'Instrument': 5, 'Furniture': 5,
            'Building': 5, 'House': 5, 'Room': 5,
            'Plant': 5, 'Food': 5, 'Drink': 5,
            'Clothing': 5, 'Shoe': 5, 'Hat': 5,
            'Tool': 5, 'Machine': 5, 'Device': 5,
            'Pet': 5, 'Toy': 5, 'Book': 5,
            'Insect': 5, 'Fish': 5, 'Reptile': 5,
            'Pollinator': 5, 'Predator': 5,
            
            # Generisch (Score 1)
            'Animal': 1, 'Mammal': 1, 'Vertebrate': 1,
            'Object': 1, 'Thing': 1, 'Item': 1,
            'Organism': 1, 'Creature': 1, 'Being': 1,
            'Carnivore': 1, 'Herbivore': 1, 'Omnivore': 1,
            'Arthropod': 1, 'Invertebrate': 1,
            'Material': 1, 'Substance': 1,
            'Entity': 1, 'Element': 1,
        }
        
        # Begriffe die auf spezifische Kontexte hinweisen
        self.context_indicators = {
            'Baby': ['infant', 'toddler', 'child', 'crawling', 'nursery', 'crib'],
            'Child': ['kid', 'young', 'play', 'toy', 'school'],
            'Dog': ['puppy', 'canine', 'bark', 'pet'],
            'Cat': ['kitten', 'feline', 'meow', 'pet'],
            'Bee': ['honey', 'hive', 'buzz', 'pollinator', 'flower'],
            'Music': ['instrument', 'melody', 'rhythm', 'song'],
            'Water': ['ocean', 'river', 'rain', 'sea', 'lake'],
            'Nature': ['forest', 'tree', 'outdoor', 'wildlife'],
            'Urban': ['city', 'street', 'building', 'traffic'],
        }
        
        # Sound-Mappings für erkannte Hauptbegriffe
        self.sound_mappings = {
            'Baby': ['cry', 'laugh', 'giggle', 'babble'],
            'Child': ['play', 'laugh', 'shout', 'kids'],
            'Dog': ['bark', 'woof', 'growl', 'pant'],
            'Cat': ['meow', 'purr', 'hiss'],
            'Bee': ['buzz', 'hum', 'swarm'],
            'Bird': ['chirp', 'tweet', 'sing', 'wings'],
            'Car': ['engine', 'motor', 'traffic', 'horn'],
            'Rain': ['drops', 'patter', 'storm', 'drizzle'],
            'Ocean': ['waves', 'surf', 'sea', 'splash'],
            'Fire': ['crackle', 'burn', 'flame'],
            'Piano': ['keys', 'melody', 'notes'],
            'Guitar': ['strings', 'strum', 'chord'],
            'Phone': ['ring', 'notification', 'call'],
            'Clock': ['tick', 'tock', 'chime'],
            'Door': ['knock', 'slam', 'creak', 'close'],
            'Crowd': ['chatter', 'murmur', 'applause'],
            'Kitchen': ['cooking', 'sizzle', 'dishes'],
            'Person': ['voice', 'talk', 'speak', 'human'],
        }
    
    def get_specificity_score(self, term):
        """Berechnet Spezifitäts-Score für einen Begriff"""
        term_clean = term.strip()
        
        # Exakter Match
        if term_clean in self.specificity_scores:
            return self.specificity_scores[term_clean]
        
        # Partial Match für zusammengesetzte Begriffe
        for key, score in self.specificity_scores.items():
            if key.lower() in term_clean.lower():
                return score * 0.8  # Etwas niedriger für partial matches
        
        # Default Score basierend auf Wortlänge und Spezifität
        if 'clothing' in term_clean.lower() or 'wear' in term_clean.lower():
            return 3
        if 'floor' in term_clean.lower() or 'wall' in term_clean.lower():
            return 2
            
        # Unbekannte Begriffe bekommen mittleren Score
        return 4
    
    def extract_smart_terms(self, objects_str, labels_str):
        """Extrahiert die relevantesten Begriffe aus Objekten UND Labels"""
        all_terms = []
        
        # Sammle alle Begriffe mit ihrer Herkunft
        if objects_str and pd.notna(objects_str):
            objects = [obj.strip() for obj in str(objects_str).split(',')]
            for obj in objects:
                all_terms.append({
                    'term': obj,
                    'source': 'object',
                    'score': self.get_specificity_score(obj)
                })
        
        if labels_str and pd.notna(labels_str):
            labels = [label.strip() for label in str(labels_str).split(',')]
            for label in labels:
                all_terms.append({
                    'term': label,
                    'source': 'label',
                    'score': self.get_specificity_score(label)
                })
        
        # Deduplizierung und Scoring
        unique_terms = {}
        for term_info in all_terms:
            term_lower = term_info['term'].lower()
            
            # Wenn Begriff schon existiert, behalte den mit höherem Score
            if term_lower not in unique_terms or term_info['score'] > unique_terms[term_lower]['score']:
                unique_terms[term_lower] = term_info
        
        # Sortiere nach Score (höchster zuerst)
        sorted_terms = sorted(unique_terms.values(), key=lambda x: x['score'], reverse=True)
        
        # Identifiziere Hauptbegriff und Kontext
        result = {
            'primary': [],      # Die spezifischsten Begriffe
            'secondary': [],    # Unterstützende Begriffe
            'context': [],      # Kontext und Sound-Mappings
            'filtered': []      # Gefilterte generische Begriffe
        }
        
        # Nimm die Top-Begriffe als Primary
        for i, term_info in enumerate(sorted_terms):
            if term_info['score'] >= 8:  # Sehr spezifisch
                if len(result['primary']) < 3:
                    result['primary'].append(term_info['term'])
                    
                    # Füge Sound-Mappings hinzu
                    if term_info['term'] in self.sound_mappings:
                        result['context'].extend(self.sound_mappings[term_info['term']])
            
            elif term_info['score'] >= 4:  # Mittel spezifisch
                if len(result['secondary']) < 4:
                    result['secondary'].append(term_info['term'])
            
            else:  # Generisch
                result['filtered'].append(term_info['term'])
        
        # Spezialbehandlung für bestimmte Kombinationen
        result = self.apply_special_rules(result, sorted_terms)
        
        return result
    
    def apply_special_rules(self, result, all_terms):
        """Wendet spezielle Regeln für bekannte Muster an"""
        all_terms_str = ' '.join([t['term'].lower() for t in all_terms])
        
        # Baby/Child Erkennung
        baby_indicators = ['baby', 'toddler', 'infant', 'crawling', 'nursery']
        child_indicators = ['child', 'kid', 'young', 'play']
        
        for indicator in baby_indicators:
            if indicator in all_terms_str and 'Baby' not in result['primary']:
                # Füge Baby als primär hinzu wenn Indikatoren vorhanden
                result['primary'].insert(0, 'Baby')
                if 'Baby' in self.sound_mappings:
                    result['context'].extend(self.sound_mappings['Baby'])
                break
        
        for indicator in child_indicators:
            if indicator in all_terms_str and 'Child' not in result['primary'] and 'Baby' not in result['primary']:
                result['primary'].insert(0, 'Child')
                if 'Child' in self.sound_mappings:
                    result['context'].extend(self.sound_mappings['Child'])
                break
        
        # Person -> spezifischere Erkennung
        if 'Person' in result['primary'] and len(result['primary']) == 1:
            # Versuche Person zu spezifizieren
            if any(term in all_terms_str for term in ['woman', 'female', 'lady']):
                result['primary'][0] = 'Woman'
                result['context'].extend(['female', 'voice', 'woman'])
            elif any(term in all_terms_str for term in ['man', 'male', 'gentleman']):
                result['primary'][0] = 'Man'
                result['context'].extend(['male', 'voice', 'man'])
            elif 'elderly' in all_terms_str or 'old' in all_terms_str:
                result['primary'][0] = 'Elderly'
                result['context'].extend(['old', 'senior', 'voice'])
        
        # Entferne Duplikate in Context
        result['context'] = list(dict.fromkeys(result['context']))
        
        return result


class SceneSampleFinder:
    """Hauptklasse für die intelligente Sample-Zuordnung"""
    
    def __init__(self, output_dir=OUTPUT_BASE_DIR, samples_per_scene=SAMPLES_PER_SCENE):
        self.output_dir = output_dir
        self.samples_per_scene = samples_per_scene
        self.rag = None
        self.term_extractor = SmartTermExtractor()
    
    def initialize_rag(self):
        """Initialisiert das RAG-System"""
        print("\nInitialisiere Audio-RAG-System...")
        self.rag = AudioRAG()
        
        stats = self.rag.get_stats()
        print(f"✓ RAG-System geladen: {stats['total_samples']} Samples indexiert")
        print(f"  Device: {stats['device']}")
        print(f"  Index-Größe: {stats['index_size_mb']:.2f} MB")
    
    def extract_search_terms(self, row):
        """Nutzt den SmartTermExtractor für intelligente Begriff-Extraktion"""
        objects_str = row.get('Objekte', '') if 'Objekte' in row else ''
        labels_str = row.get('Labels', '') if 'Labels' in row else ''
        
        # Intelligente Extraktion
        terms = self.term_extractor.extract_smart_terms(objects_str, labels_str)
        
        # Füge Stimmung hinzu wenn vorhanden
        terms['mood'] = []
        if 'Helligkeit' in row and pd.notna(row['Helligkeit']):
            helligkeit = str(row['Helligkeit']).lower()
            if 'hell' in helligkeit or 'bright' in helligkeit:
                terms['mood'].extend(['bright', 'light', 'clear'])
            elif 'dunkel' in helligkeit or 'dark' in helligkeit:
                terms['mood'].extend(['dark', 'deep', 'shadow'])
        
        if 'SzeneTyp' in row and pd.notna(row['SzeneTyp']):
            szene_typ = str(row['SzeneTyp']).lower()
            if 'action' in szene_typ or 'schnell' in szene_typ:
                terms['mood'].extend(['fast', 'energetic', 'dynamic'])
            elif 'ruhig' in szene_typ or 'calm' in szene_typ:
                terms['mood'].extend(['calm', 'peaceful', 'slow'])
        
        return terms
    
    def build_search_queries(self, terms):
        """Erstellt Suchanfragen basierend auf den extrahierten Begriffen"""
        queries = []
        
        # Query 1: Primäre Begriffe (höchste Priorität)
        if terms['primary']:
            # Fokussierte Suche mit 1-2 Hauptbegriffen
            primary_text = ' '.join(terms['primary'][:2])
            queries.append({
                'text': primary_text,
                'weight': 2.0,
                'type': 'primary_focused'
            })
            
            # Wenn nur ein Hauptbegriff, erweitere mit erstem Sekundärbegriff
            if len(terms['primary']) == 1 and terms['secondary']:
                extended_text = f"{terms['primary'][0]} {terms['secondary'][0]}"
                queries.append({
                    'text': extended_text,
                    'weight': 1.8,
                    'type': 'primary_extended'
                })
        
        # Query 2: Primär mit Sound-Kontext
        if terms['primary'] and terms['context']:
            # Hauptbegriff + relevante Sounds
            context_text = f"{terms['primary'][0]} {' '.join(terms['context'][:2])}"
            queries.append({
                'text': context_text,
                'weight': 1.5,
                'type': 'primary_sound'
            })
        
        # Query 3: Primär mit Stimmung
        if terms['primary'] and terms['mood']:
            mood_text = f"{terms['primary'][0]} {terms['mood'][0]}"
            queries.append({
                'text': mood_text,
                'weight': 1.2,
                'type': 'primary_mood'
            })
        
        # Query 4: Sekundäre Begriffe (wenn keine Primären)
        if not terms['primary'] and terms['secondary']:
            secondary_text = ' '.join(terms['secondary'][:3])
            queries.append({
                'text': secondary_text,
                'weight': 1.0,
                'type': 'secondary_only'
            })
        
        # Query 5: Kombiniert (Fallback)
        if terms['secondary'] and terms['context']:
            combined = terms['secondary'][:1] + terms['context'][:2]
            combined_text = ' '.join(combined)
            queries.append({
                'text': combined_text,
                'weight': 0.8,
                'type': 'combined_fallback'
            })
        
        # Deduplizierung
        seen_texts = set()
        unique_queries = []
        for query in queries:
            if query['text'] not in seen_texts:
                seen_texts.add(query['text'])
                unique_queries.append(query)
        
        return unique_queries
    
    def search_samples_for_scene(self, row):
        """Findet die besten Samples für eine Szene"""
        # Extrahiere Suchbegriffe intelligent
        terms = self.extract_search_terms(row)
        
        # Debug-Info für wichtige Begriffe
        if terms['primary']:
            print(f"  🎯 Hauptbegriffe: {', '.join(terms['primary'])}")
            if terms['filtered']:
                print(f"     Gefiltert: {', '.join(terms['filtered'][:3])}")
        
        # Erstelle Suchanfragen
        queries = self.build_search_queries(terms)
        
        if not queries:
            print(f"  ⚠ Keine Suchbegriffe gefunden")
            return []
        
        # Sammle Ergebnisse
        all_results = []
        seen_paths = set()
        
        for query in queries:
            try:
                results = self.rag.search_by_text(
                    query['text'], 
                    n_results=self.samples_per_scene * 2
                )
                
                for result in results:
                    filepath = result['metadata']['filepath']
                    
                    if filepath in seen_paths:
                        continue
                    
                    seen_paths.add(filepath)
                    
                    weighted_distance = result['distance'] / query['weight']
                    
                    all_results.append({
                        'filepath': filepath,
                        'filename': result['metadata']['filename'],
                        'distance': result['distance'],
                        'weighted_distance': weighted_distance,
                        'query_type': query['type'],
                        'query_text': query['text'],
                        'metadata': result['metadata']
                    })
                    
            except Exception as e:
                print(f"  ⚠ Fehler bei Query '{query['text']}': {str(e)}")
                continue
        
        # Sortiere und wähle diverse Samples
        all_results.sort(key=lambda x: x['weighted_distance'])
        final_samples = self.select_diverse_samples(all_results, max_samples=self.samples_per_scene)
        
        return final_samples
    
    def select_diverse_samples(self, results, max_samples):
        """Wählt diverse Samples aus"""
        if not results:
            return []
        
        selected = [results[0]]
        
        for result in results[1:]:
            if len(selected) >= max_samples:
                break
            
            is_diverse = True
            
            for sel in selected:
                # Prüfe Kategorie-Ähnlichkeit
                if result['metadata'].get('category') == sel['metadata'].get('category'):
                    if result['metadata'].get('subcategory') == sel['metadata'].get('subcategory'):
                        distance_diff = abs(result['distance'] - sel['distance'])
                        if distance_diff < MIN_DIVERSITY_THRESHOLD:
                            is_diverse = False
                            break
                
                # Prüfe Dateinamen-Ähnlichkeit
                base1 = os.path.splitext(result['filename'])[0].lower()
                base2 = os.path.splitext(sel['filename'])[0].lower()
                
                # Entferne Zahlen und Sonderzeichen für Vergleich
                clean1 = re.sub(r'[^a-z]', '', base1)
                clean2 = re.sub(r'[^a-z]', '', base2)
                
                if clean1 == clean2:
                    is_diverse = False
                    break
            
            if is_diverse:
                selected.append(result)
        
        return selected
    
    def create_scene_folder(self, row, scene_id, samples):
        """Erstellt einen Ordner für die Szene und kopiert Samples"""
        # Extrahiere Begriffe für Ordnernamen
        terms = self.extract_search_terms(row)
        
        # Verwende Hauptbegriff im Ordnernamen
        scene_suffix = ""
        if terms['primary']:
            main_term = re.sub(r'[^a-zA-Z0-9]', '_', terms['primary'][0])
            scene_suffix = f"_{main_term}"
        elif 'Typ' in row and pd.notna(row['Typ']):
            scene_type = re.sub(r'[^a-zA-Z0-9]', '_', str(row['Typ']))
            scene_suffix = f"_{scene_type}"
        
        # Erstelle Ordner
        scene_dir = os.path.join(self.output_dir, f"{scene_id}{scene_suffix}")
        os.makedirs(scene_dir, exist_ok=True)
        
        # Generiere Info
        scene_info = self.generate_scene_info(row, scene_id, samples, terms)
        
        # Kopiere Samples
        copied_samples = []
        for i, sample in enumerate(samples, 1):
            source_path = sample['filepath']
            target_filename = f"{i:02d}_{sample['filename']}"
            target_path = os.path.join(scene_dir, target_filename)
            
            try:
                if os.path.exists(source_path):
                    shutil.copy2(source_path, target_path)
                    copied_samples.append({
                        'index': i,
                        'filename': target_filename,
                        'source': source_path,
                        'distance': sample['distance'],
                        'query': sample['query_text'],
                        'query_type': sample['query_type']
                    })
                else:
                    print(f"  ⚠ Sample nicht gefunden: {source_path}")
            except Exception as e:
                print(f"  ⚠ Fehler beim Kopieren: {str(e)}")
        
        # Schreibe Info-Datei
        info_path = os.path.join(scene_dir, "_scene_info.txt")
        with open(info_path, 'w', encoding='utf-8') as f:
            f.write(scene_info)
            
            if copied_samples:
                f.write("\n\n## Kopierte Samples\n")
                for sample in copied_samples:
                    f.write(f"\n{sample['index']:02d}. {sample['filename']}\n")
                    f.write(f"    Score: {sample['distance']:.4f}\n")
                    f.write(f"    Typ: {sample['query_type']}\n")
                    f.write(f"    Query: '{sample['query']}'\n")
        
        return len(copied_samples), scene_dir
    
    def generate_scene_info(self, row, scene_id, samples, terms):
        """Generiert detaillierte Szeneninformationen"""
        lines = [
            f"# Szeneninformationen: {scene_id}",
            "=" * 60,
            f"\n## Metadaten",
            f"Frame: {row.get('Frame', 'N/A')}",
            f"Zeit: {row.get('Zeitpunkt', 'N/A')} ({row.get('Sekunden', 'N/A')}s)",
            f"Typ: {row.get('Typ', 'N/A')}",
            f"Helligkeit: {row.get('Helligkeit', 'N/A')}",
        ]
        
        # Intelligente Begriff-Analyse
        lines.append(f"\n## 🎯 Begriff-Analyse (Smart Extraction)")
        
        if terms['primary']:
            lines.append(f"\n### Hauptbegriffe (Priorität)")
            for term in terms['primary']:
                lines.append(f"  ★ {term}")
        
        if terms['secondary']:
            lines.append(f"\n### Sekundäre Begriffe")
            for term in terms['secondary']:
                lines.append(f"  • {term}")
        
        if terms['context']:
            lines.append(f"\n### Sound-Kontext")
            for term in terms['context'][:5]:
                lines.append(f"  ♪ {term}")
        
        if terms['filtered']:
            lines.append(f"\n### Gefilterte Begriffe (zu generisch)")
            for term in terms['filtered'][:5]:
                lines.append(f"  ○ {term}")
        
        # Original-Daten
        lines.append(f"\n## Original Google Vision Daten")
        
        if 'Objekte' in row and pd.notna(row['Objekte']):
            lines.append(f"### Objekte:")
            lines.append(f"  {row['Objekte']}")
        
        if 'Labels' in row and pd.notna(row['Labels']):
            lines.append(f"### Labels:")
            lines.append(f"  {row['Labels']}")
        
        # Sample-Info
        lines.append(f"\n## Audio-Samples")
        lines.append(f"Gefunden: {len(samples)} Samples")
        
        query_types = Counter(s['query_type'] for s in samples)
        if query_types:
            lines.append(f"Verwendete Strategien:")
            for qt, count in query_types.most_common():
                lines.append(f"  - {qt}: {count}x")
        
        return "\n".join(lines)
    
    def process_vision_data(self, vision_csv_path):
        """Hauptverarbeitungsschleife"""
        print(f"\n{'='*60}")
        print("Smart RAG Sample-Finder")
        print("Intelligente Begriff-Extraktion aus Objekten UND Labels")
        print(f"{'='*60}\n")
        
        # Initialisiere RAG
        self.initialize_rag()
        
        # Erstelle Ausgabeverzeichnis
        os.makedirs(self.output_dir, exist_ok=True)
        
        # Lade Daten
        print(f"\nLade Vision-Daten: {vision_csv_path}")
        vision_data = pd.read_csv(vision_csv_path)
        print(f"✓ {len(vision_data)} Szenen geladen")
        
        # Statistiken
        stats = {
            'total_scenes': len(vision_data),
            'scenes_with_samples': 0,
            'total_samples_copied': 0,
            'query_type_counts': defaultdict(int),
            'primary_terms': Counter(),
            'filtered_terms': Counter()
        }
        
        # Verarbeite Szenen
        print(f"\nVerarbeite Szenen...\n")
        
        for idx, row in tqdm(list(vision_data.iterrows()), desc="Szenen"):
            scene_id = f"scene_{row['Frame']:06d}" if 'Frame' in row else f"scene_{idx:03d}"
            
            # Extrahiere Begriffe für Statistik
            terms = self.extract_search_terms(row)
            for term in terms['primary']:
                stats['primary_terms'][term] += 1
            for term in terms['filtered']:
                stats['filtered_terms'][term] += 1
            
            # Suche Samples
            samples = self.search_samples_for_scene(row)
            
            if samples:
                # Zähle Query-Typen
                for sample in samples:
                    stats['query_type_counts'][sample['query_type']] += 1
                
                # Erstelle Ordner
                num_copied, scene_dir = self.create_scene_folder(row, scene_id, samples)
                
                if num_copied > 0:
                    stats['scenes_with_samples'] += 1
                    stats['total_samples_copied'] += num_copied
        
        # Berechne Durchschnitt
        if stats['scenes_with_samples'] > 0:
            stats['avg_samples_per_scene'] = (
                stats['total_samples_copied'] / stats['scenes_with_samples']
            )
        else:
            stats['avg_samples_per_scene'] = 0
        
        # Erstelle Report
        self.create_report(stats)
        
        # Ausgabe
        print(f"\n{'='*60}")
        print("Verarbeitung abgeschlossen!")
        print(f"{'='*60}")
        print(f"\n✓ Szenen verarbeitet: {stats['total_scenes']}")
        print(f"✓ Mit Samples: {stats['scenes_with_samples']} "
              f"({stats['scenes_with_samples']/max(1, stats['total_scenes'])*100:.1f}%)")
        print(f"✓ Samples kopiert: {stats['total_samples_copied']}")
        print(f"✓ Ø pro Szene: {stats['avg_samples_per_scene']:.1f}")
        
        print(f"\n📊 Top 10 erkannte Hauptbegriffe:")
        for term, count in stats['primary_terms'].most_common(10):
            print(f"  {term}: {count}x")
        
        print(f"\n📁 Ausgabe: {os.path.abspath(self.output_dir)}")
    
    def create_report(self, stats):
        """Erstellt detaillierten Report"""
        report_path = os.path.join(self.output_dir, "_REPORT.txt")
        
        with open(report_path, 'w', encoding='utf-8') as f:
            f.write("# Smart RAG Sample-Finder - Report\n")
            f.write("=" * 60 + "\n\n")
            
            f.write("## Übersicht\n")
            f.write(f"Verarbeitete Szenen: {stats['total_scenes']}\n")
            f.write(f"Szenen mit Samples: {stats['scenes_with_samples']}\n")
            f.write(f"Kopierte Samples: {stats['total_samples_copied']}\n")
            f.write(f"Durchschnitt: {stats.get('avg_samples_per_scene', 0):.1f}\n\n")
            
            f.write("## Query-Strategien\n")
            for qt, count in sorted(stats['query_type_counts'].items(), 
                                   key=lambda x: x[1], reverse=True):
                percentage = count / max(1, stats['total_samples_copied']) * 100
                f.write(f"  {qt}: {count} ({percentage:.1f}%)\n")
            
            f.write("\n## Top 20 Hauptbegriffe\n")
            for term, count in stats['primary_terms'].most_common(20):
                f.write(f"  {term}: {count}x\n")
            
            f.write("\n## Top 10 gefilterte Begriffe\n")
            for term, count in stats['filtered_terms'].most_common(10):
                f.write(f"  {term}: {count}x (gefiltert)\n")
            
            f.write("\n## Konfiguration\n")
            f.write(f"Samples pro Szene: {SAMPLES_PER_SCENE}\n")
            f.write(f"Diversitäts-Schwelle: {MIN_DIVERSITY_THRESHOLD}\n")
            f.write(f"Ausgabe: {os.path.abspath(self.output_dir)}\n")


def main():
    parser = argparse.ArgumentParser(
        description='Smart RAG Sample-Finder - Intelligente Begriff-Extraktion',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Features:
  - Analysiert Objekte UND Labels intelligent
  - Priorisiert spezifische über generische Begriffe
  - Erkennt Baby/Child auch aus Label-Kontext
  - Filtert biologische Klassifikationen automatisch
  - Nutzt Sound-Mappings für bessere Audiosuche
        """
    )
    
    parser.add_argument('vision_csv', help='CSV mit Vision-Daten')
    parser.add_argument('--output', '-o', default=OUTPUT_BASE_DIR)
    parser.add_argument('--samples', '-s', type=int, default=SAMPLES_PER_SCENE)
    
    args = parser.parse_args()
    
    if not os.path.exists(args.vision_csv):
        print(f"❌ FEHLER: {args.vision_csv} nicht gefunden!")
        return 1
    
    finder = SceneSampleFinder(
        output_dir=args.output,
        samples_per_scene=args.samples
    )
    
    try:
        finder.process_vision_data(args.vision_csv)
        return 0
    except Exception as e:
        print(f"\n❌ FEHLER: {str(e)}")
        import traceback
        traceback.print_exc()
        return 1


if __name__ == "__main__":
    exit(main())