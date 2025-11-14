#!/usr/bin/env python3
"""
Vision Analyzer
Part of Video Sound Sync - Automatic sound synchronization for video editing

Analyzes video frame images using OpenAI's GPT-4 Vision API
Focuses on sound-relevant visual information for intelligent audio matching

Copyright (C) 2025 Video Sound Sync Contributors
Licensed under GPL v3 - see LICENSE file
"""

import os
import base64
import json
import pandas as pd
import re
import time
from tqdm import tqdm

try:
    import requests
except ImportError:
    print("Fehler: 'requests' Modul nicht gefunden.")
    print("Installiere es mit: pip install requests")
    exit(1)

# Pfade konfigurieren
INPUT_FOLDER = "analysis/schnitt_frames"
OUTPUT_FOLDER = "openai_results"
SUMMARY_FILE = "openai_analysis.csv"
CUTS_CSV_FILE = "analysis/schnitte_liste.csv"

# OpenAI Konfiguration
OPENAI_MODEL = "gpt-4o"  # oder "gpt-4o-mini" für günstigere Variante
MAX_TOKENS = 1000

def setup_environment():
    """Check and create necessary directories and configurations"""
    
    # Check if input folder exists
    if not os.path.exists(INPUT_FOLDER):
        raise FileNotFoundError(f"Folder '{INPUT_FOLDER}' not found!")
    
    # Check if cuts list exists
    if not os.path.exists(CUTS_CSV_FILE):
        print(f"WARNING: Cuts list '{CUTS_CSV_FILE}' not found! Cut information will not be linked.")
    
    # Create output folder if it doesn't exist
    if not os.path.exists(OUTPUT_FOLDER):
        os.makedirs(OUTPUT_FOLDER)
        print(f"Output folder '{OUTPUT_FOLDER}' created.")
    
    # Check if OPENAI_API_KEY is set
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        print("WARNING: OPENAI_API_KEY environment variable not found!")
        print("Please set the environment variable:")
        print('export OPENAI_API_KEY="your-api-key"')
        raise ValueError("OPENAI_API_KEY not set!")
    
    return api_key

def encode_image_to_base64(image_path):
    """Konvertiert Bild zu Base64"""
    with open(image_path, "rb") as image_file:
        return base64.b64encode(image_file.read()).decode('utf-8')

def analyze_image_with_openai(image_path, api_key):
    """Sendet ein Bild an die OpenAI Vision API und gibt die Ergebnisse zurück"""
    
    # Bild zu Base64 konvertieren
    base64_image = encode_image_to_base64(image_path)
    
    # Bestimme den MIME-Type basierend auf der Dateiendung
    ext = os.path.splitext(image_path)[1].lower()
    mime_types = {
        '.jpg': 'image/jpeg',
        '.jpeg': 'image/jpeg',
        '.png': 'image/png',
        '.gif': 'image/gif',
        '.webp': 'image/webp'
    }
    media_type = mime_types.get(ext, 'image/jpeg')
    
    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {api_key}"
    }
    
    payload = {
        "model": OPENAI_MODEL,
        "messages": [
            {
                "role": "user",
                "content": [
                    {
                        "type": "text",
                        "text": """Analyze this image in detail with a focus on what sounds could realistically occur in this scene. 
Think sound-first: infer possible audible events, acoustic properties, sound sources, and environmental sound characteristics based on what is visible.

When describing sound-relevant information, always list the most prominent and visually obvious potential sound sources FIRST. 
Place explicit sound events (e.g., "cat meowing", "dog barking", "car engine", "water splashing") before ambient or environmental descriptions.

Do NOT embed key sounds inside long scene descriptions.  
Always output key sounds as short, direct, standalone phrases placed at the beginning of their respective fields.  
Avoid softening words such as "possibly", "perhaps", "might", or "could" unless no obvious sound source exists.

All lists must be sorted strictly by sound relevance and prominence (most likely sound first).

Return the information in the following JSON format (only JSON, no additional explanations). 
Each field should reflect sound-relevant interpretations of the visual content:

{
  "labels": ["General scene or sound-relevant labels, e.g. indoor, outdoor, quiet, noisy, muffled, echoey, traffic, nature, animals, machinery"],
  "objects": ["Only list objects that could produce sound or influence acoustics, e.g. dog, person, car, appliance, water surface, speakers, crowd"],
  "faces": {
    "count": "Number of people whose presence may imply speech or vocal sounds",
    "emotions": ["Emotions relevant for possible vocal tone (e.g. calm, angry, excited)"]
  },
  "colors": ["Use this only if it helps infer sound context (e.g. dark room implying quiet, bright outdoor implying open-acoustic space)"],
  "text": "Detected text in the image that may imply sound (e.g. a sign saying 'construction', 'quiet area', 'live music')",
  "scene_description": "Begin with the single most obvious potential sound (short and direct), followed by a concise sound-oriented scene description.",
  "activities": ["List actions that could produce sound, e.g. barking, typing, walking, cooking, talking, engine running, water flowing"]
}

Return ONLY the JSON object, no additional explanations."""
                    },
                    {
                        "type": "image_url",
                        "image_url": {
                            "url": f"data:{media_type};base64,{base64_image}"
                        }
                    }
                ]
            }
        ],
        "max_tokens": MAX_TOKENS
    }
    
    response = requests.post(
        "https://api.openai.com/v1/chat/completions",
        headers=headers,
        json=payload,
        timeout=60
    )
    
    if response.status_code != 200:
        raise Exception(f"API Error {response.status_code}: {response.text}")
    
    return response.json()

def extract_frame_number(filename):
    """Extrahiert die Framenummer aus dem Dateinamen"""
    # Pattern für schnitt_XXXXXX_... oder ähnliche Formate
    match = re.search(r'schnitt_0*(\d+)', filename)
    if match:
        return int(match.group(1))
    
    # Fallback: Versuche andere Muster
    match = re.search(r'_0*(\d+)_', filename)
    if match:
        return int(match.group(1))
    
    # Wenn keine Nummer gefunden wurde, verwende -1
    return -1

def load_cuts_info():
    """Lädt die Schnittinformationen aus der CSV-Datei"""
    if not os.path.exists(CUTS_CSV_FILE):
        return pd.DataFrame()
    
    try:
        df = pd.read_csv(CUTS_CSV_FILE)
        if 'Bildpfad' in df.columns:
            return df
        else:
            print(f"Warnung: Die Spalte 'Bildpfad' fehlt in {CUTS_CSV_FILE}")
            return pd.DataFrame()
    except Exception as e:
        print(f"Fehler beim Laden der Schnittdaten: {str(e)}")
        return pd.DataFrame()

def parse_openai_response(response_data):
    """Extrahiert die relevanten Informationen aus der OpenAI-Antwort"""
    try:
        content = response_data['choices'][0]['message']['content']
        
        # Entferne markdown code blocks falls vorhanden
        content = content.replace('```json', '').replace('```', '').strip()
        
        # Parse JSON
        parsed = json.loads(content)
        return parsed
    except (json.JSONDecodeError, KeyError, IndexError) as e:
        print(f"Fehler beim Parsen der OpenAI-Antwort: {str(e)}")
        print(f"Rohantwort: {content if 'content' in locals() else 'N/A'}")
        return None

def process_images(api_key):
    """Verarbeitet alle Bilder und speichert die Ergebnisse"""
    
    # Alle Bilddateien im Ordner finden
    image_files = [f for f in os.listdir(INPUT_FOLDER) if f.lower().endswith(('.jpg', '.jpeg', '.png'))]
    print(f"{len(image_files)} Bilder gefunden in '{INPUT_FOLDER}'")
    
    if not image_files:
        print("Keine Bilder zum Analysieren gefunden!")
        return
    
    # Schnittinformationen laden
    cuts_info = load_cuts_info()
    has_cuts_info = not cuts_info.empty
    
    if has_cuts_info:
        print(f"Schnittinformationen aus {CUTS_CSV_FILE} geladen: {len(cuts_info)} Einträge")
    
    # Bilder nach Framenummer sortieren
    image_files.sort(key=extract_frame_number)
    
    # Zeige die Sortierreihenfolge
    print("\nVerarbeitungsreihenfolge der Bilder:")
    for i, img in enumerate(image_files[:5]):
        print(f"{i+1}. {img} (Frame {extract_frame_number(img)})")
    if len(image_files) > 5:
        print(f"... und {len(image_files)-5} weitere")
    
    # Ergebnisse für die Zusammenfassung
    results_for_csv = []
    
    # Token-Zähler
    total_tokens = 0
    
    # Jedes Bild verarbeiten
    for image_file in tqdm(image_files, desc="Verarbeite Bilder"):
        image_path = os.path.join(INPUT_FOLDER, image_file)
        try:
            # Bild analysieren
            response = analyze_image_with_openai(image_path, api_key)
            
            # Token-Verbrauch tracken
            usage = response.get('usage', {})
            total_tokens += usage.get('total_tokens', 0)
            
            # Response parsen
            parsed_data = parse_openai_response(response)
            
            if not parsed_data:
                print(f"⚠ Konnte Antwort für {image_file} nicht parsen, überspringe...")
                continue
            
            # Ergebnisse als JSON speichern
            json_output_path = os.path.join(OUTPUT_FOLDER, f"{os.path.splitext(image_file)[0]}_openai.json")
            
            # Vollständige Response speichern
            full_response = {
                'raw_response': response,
                'parsed_data': parsed_data,
                'usage': usage
            }
            
            with open(json_output_path, 'w', encoding='utf-8') as f:
                json.dump(full_response, f, ensure_ascii=False, indent=2)
            
            # Daten für CSV extrahieren
            labels = parsed_data.get('labels', [])
            top_labels = ", ".join(labels[:5]) if labels else ""
            
            objects = parsed_data.get('objects', [])
            top_objects = ", ".join(objects[:5]) if objects else ""
            
            faces_data = parsed_data.get('faces', {})
            face_count = faces_data.get('count', 0) if isinstance(faces_data, dict) else len(faces_data) if isinstance(faces_data, list) else 0
            emotions = faces_data.get('emotions', []) if isinstance(faces_data, dict) else []
            emotions_str = ", ".join(emotions) if emotions else ""
            
            colors = parsed_data.get('colors', [])
            colors_str = ", ".join(colors[:3]) if colors else ""
            
            text_content = parsed_data.get('text', "")
            scene_desc = parsed_data.get('scene_description', "")
            activities = parsed_data.get('activities', [])
            activities_str = ", ".join(activities) if activities else ""
            
            # Schnittinformationen hinzufügen, falls vorhanden
            cut_info_row = {}
            if has_cuts_info:
                matching_cuts = cuts_info[cuts_info['Bildpfad'] == image_file]
                if not matching_cuts.empty:
                    cut_info = matching_cuts.iloc[0].to_dict()
                    cut_info_row = cut_info
            
            # Kombiniere OpenAI-Ergebnisse mit Schnittinformationen
            result_row = {
                'Dateiname': image_file,
                'Frame': extract_frame_number(image_file),
                'Szenenbeschreibung': scene_desc,
                'Labels': top_labels,
                'Objekte': top_objects,
                'Gesichter': face_count,
                'Emotionen': emotions_str,
                'Aktivitäten': activities_str,
                'Text': text_content[:100] + "..." if len(text_content) > 100 else text_content,
                'Dominante_Farben': colors_str,
                'Tokens': usage.get('total_tokens', 0),
                'JSON_Pfad': json_output_path
            }
            
            # Schnittinformationen hinzufügen
            if cut_info_row:
                for key, value in cut_info_row.items():
                    if key not in result_row:
                        result_row[key] = value
            
            results_for_csv.append(result_row)
            
            print(f"✓ Bild analysiert: {image_file} (Tokens: {usage.get('total_tokens', 0)})")
            
            # Rate Limiting: Kleine Pause zwischen Anfragen
            time.sleep(0.5)
            
        except Exception as e:
            print(f"✗ Fehler bei Bild {image_file}: {str(e)}")
            import traceback
            traceback.print_exc()
    
    # Zusammenfassung als CSV speichern
    if results_for_csv:
        df = pd.DataFrame(results_for_csv)
        
        # Sortieren nach Framenummer
        if 'Frame' in df.columns:
            df.sort_values('Frame', inplace=True)
        
        csv_path = os.path.join(OUTPUT_FOLDER, SUMMARY_FILE)
        df.to_csv(csv_path, index=False, encoding='utf-8')
        print(f"\n✅ Zusammenfassung gespeichert als: {csv_path}")
        
        # Zeige eine kleine Vorschau der Ergebnisse
        print("\n📊 Vorschau der Analyseergebnisse:")
        preview_columns = ['Dateiname', 'Frame', 'Szenenbeschreibung', 'Objekte']
        additional_cols = []
        
        if has_cuts_info:
            for col in ['Typ', 'Zeitpunkt', 'SzeneTyp']:
                if col in df.columns:
                    additional_cols.append(col)
        
        preview_df = df[preview_columns + additional_cols].head(5)
        print(preview_df.to_string())
        
        # Kosten-Schätzung
        print(f"\n💰 Gesamt-Token-Verbrauch: {total_tokens}")
        estimated_cost = (total_tokens / 1_000_000) * 2.5  # Ungefähre Kosten für GPT-4o
        print(f"💵 Geschätzte Kosten: ${estimated_cost:.4f}")
    
    print(f"\n🎉 Alles erledigt! {len(results_for_csv)} von {len(image_files)} Bildern erfolgreich analysiert.")

def main():
    """Hauptfunktion"""
    print("=" * 70)
    print("🤖 OpenAI Vision API Bildanalyse mit Schnittinformationen")
    print("=" * 70)
    
    try:
        # Umgebung vorbereiten und API-Key holen
        api_key = setup_environment()
        
        # Bilder verarbeiten
        process_images(api_key)
        
    except Exception as e:
        print(f"\n❌ Fehler: {str(e)}")
        import traceback
        traceback.print_exc()
        return 1
    
    return 0

if __name__ == "__main__":
    exit(main())