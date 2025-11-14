#!/usr/bin/env python3
"""
Timeline XML Generator
Part of Video Sound Sync - Automatic sound synchronization for video editing

Generates Final Cut Pro X / Logic Pro X compatible FCPXML timelines
with audio samples precisely synchronized to video cuts

Copyright (C) 2025 Video Sound Sync Contributors
Licensed under GPL v3 - see LICENSE file
"""

import os
import pandas as pd
import argparse
import glob
from fractions import Fraction
import html

def escape_xml(text):
    """Escaped XML-Sonderzeichen für sichere Verwendung in Attributen"""
    # Verwende html.escape für die wichtigsten Zeichen
    # und ersetze zusätzlich & separat für mehr Sicherheit
    text = text.replace('&', '&amp;')
    text = text.replace('<', '&lt;')
    text = text.replace('>', '&gt;')
    text = text.replace('"', '&quot;')
    text = text.replace("'", '&apos;')
    return text

def find_scene_directory(scene_samples_dir, frame_number):
    """Findet den Szenen-Ordner für eine Frame-Nummer"""
    scene_base = f"scene_{frame_number:06d}"
    pattern = os.path.join(scene_samples_dir, f"{scene_base}*")
    matching_dirs = glob.glob(pattern)
    
    if matching_dirs:
        return matching_dirs[0]
    return None


def get_audio_duration_samples(audio_path, sample_rate=48000):
    """Versucht die Audio-Dauer in Samples zu ermitteln"""
    try:
        import mutagen
        audio = mutagen.File(audio_path)
        if audio and hasattr(audio.info, 'length'):
            return int(audio.info.length * sample_rate)
    except:
        pass
    return int(2.0 * sample_rate)  # Fallback: 2 Sekunden


def extract_scene_info(row, idx):
    """Extrahiert Szenen-Information aus CSV-Zeile - MIT SEKUNDEN!"""
    info = {}
    
    # Frame-Nummer (wird für das Finden des Ordners verwendet)
    if 'Frame' in row.index:
        info['frame'] = int(row['Frame'])
    else:
        info['frame'] = idx
    
    # ⭐ SEKUNDEN aus der CSV (das ist die wichtige Änderung!)
    if 'Sekunden' in row.index and pd.notna(row['Sekunden']):
        info['seconds'] = float(row['Sekunden'])
    else:
        # Fallback: wenn keine Sekunden vorhanden, berechne aus Frame
        # (sollte aber nicht nötig sein, wenn CSV korrekt ist)
        info['seconds'] = info['frame'] / 25.0  # Annahme: 25 fps
    
    if 'Typ' in row.index and pd.notna(row['Typ']):
        info['typ'] = str(row['Typ'])
    else:
        info['typ'] = "Unknown"
    
    return info


def format_time_as_fraction(seconds, fps=None, sample_rate=None):
    """
    Konvertiert Sekunden in das Bruch-Format für FCPXML.

    Standardmäßig rundet die Originalimplementierung auf Frames bei der
    angegebenen Bildwiederholrate (fps) und liefert so Brüche wie
    "5/25s". Dies kann jedoch zu einer groben Quantisierung der
    Positionen führen (z. B. bei 25 fps entspricht jeder Frame 40 ms).

    Um eine höhere zeitliche Auflösung zu erreichen (wichtig für
    Audiospuren), kann alternativ ein Sample‑Rate‑bezogener Nenner
    übergeben werden. In diesem Fall wird der Offset exakt bis zur
    Auflösung des Audios (z. B. 48000 Samples pro Sekunde) berechnet.

    Wenn weder fps noch sample_rate angegeben sind, wird einfach die
    Sekundenzahl in Ganzzahlen umgewandelt (z. B. 2.5 -> "5/2s").
    """
    # Bevorzugt die Sample‑Rate für höchste Präzision
    if sample_rate:
        # Multipliziere Sekunden mit Sample‑Rate und runde, um die
        # Zeit als Anzahl Samples darzustellen. Dadurch wird der
        # Offset in derselben Zeiteinheit wie die Audiodauer angegeben.
        samples = int(round(seconds * sample_rate))
        # Ein Offset von 0 Samples sollte als "0s" geschrieben werden
        if samples == 0:
            return "0s"
        return f"{samples}/{sample_rate}s"

    # Falls keine Sample‑Rate, aber fps angegeben ist, wie bisher
    if fps:
        frames = round(seconds * fps)
        if frames == 0:
            return "0s"
        frac = Fraction(frames, fps)
        return f"{frac.numerator}/{frac.denominator}s"

    # Fallback: nutze die Länge der Sekunden als Bruch im Bereich der
    # Nachkommastellen (bis zur 1000er‑Auflösung), um Floating‑Point
    # Artefakte zu vermeiden.
    frac = Fraction.from_float(seconds).limit_denominator(1000)
    if frac.numerator == 0:
        return "0s"
    return f"{frac.numerator}/{frac.denominator}s"


def create_working_xml(vision_csv, scene_samples_dir, output_xml, fps=25, sample_rate=48000):
    """
    Erstellt FCPXML mit der Struktur die Logic tatsächlich importiert
    VERWENDET SEKUNDEN AUS DER CSV statt Frame-Nummern!
    """
    
    print(f"Erstelle Logic-Working FCPXML: {output_xml}")
    print(f"Frame-Rate: {fps} fps")
    print(f"Sample-Rate: {sample_rate} Hz")
    print(f"⭐ VERWENDET SEKUNDEN AUS CSV!\n")
    
    vision_data = pd.read_csv(vision_csv)
    
    # Überprüfe ob Sekunden-Spalte existiert
    if 'Sekunden' not in vision_data.columns:
        print("❌ FEHLER: CSV hat keine 'Sekunden' Spalte!")
        print(f"   Vorhandene Spalten: {list(vision_data.columns)}")
        return False
    
    # Sammle alle Audio-Daten
    scenes_data = []
    
    print("🔍 Scanne Szenen nach Audio-Dateien...")
    
    for idx, row in vision_data.iterrows():
        scene_info = extract_scene_info(row, idx)
        frame_number = scene_info['frame']
        seconds = scene_info['seconds']
        
        scene_dir = find_scene_directory(scene_samples_dir, frame_number)
        
        if not scene_dir:
            continue
        
        scene_name = os.path.basename(scene_dir)
        
        audio_files = [f for f in os.listdir(scene_dir) 
                      if f.lower().endswith(('.wav', '.aif', '.aiff'))  # NUR WAV/AIF für Logic!
                      and not f.startswith('_')]
        
        if not audio_files:
            continue
        
        print(f"  ✓ Frame {frame_number:6d} @ {seconds:7.3f}s ({scene_name}): {len(audio_files)} Audio")
        
        scene_data = {
            'frame': frame_number,
            'seconds': seconds,  # ⭐ VERWENDE SEKUNDEN!
            'scene_name': scene_name,
            'scene_info': scene_info,
            'audio_files': []
        }
        
        for audio_file in audio_files:
            audio_path = os.path.join(scene_dir, audio_file)
            duration_samples = get_audio_duration_samples(audio_path, sample_rate)
            duration_sec = duration_samples / sample_rate
            
            scene_data['audio_files'].append({
                'filename': audio_file,
                'path': audio_path,
                'duration_samples': duration_samples,
                'duration_sec': duration_sec
            })
        
        scenes_data.append(scene_data)
    
    if not scenes_data:
        print("\n❌ Keine Audio-Dateien gefunden!")
        return False
    
    # Berechne Gesamtlänge basierend auf SEKUNDEN
    max_seconds = max(scene['seconds'] for scene in scenes_data)
    # Füge Puffer hinzu (z.B. längstes Audio + 5 Sekunden)
    max_audio_duration = max(
        audio['duration_sec'] 
        for scene in scenes_data 
        for audio in scene['audio_files']
    )
    total_duration_sec = max_seconds + max_audio_duration + 5.0
    
    # Zähle Gesamtzahl Clips
    total_clips = sum(len(scene['audio_files']) for scene in scenes_data)
    
    print(f"\n📊 Erstelle Timeline mit {total_clips} Audio-Clips...")
    print(f"   Zeitbereich: 0.0s - {max_seconds:.3f}s")
    print(f"   Gesamtlänge (mit Puffer): {total_duration_sec:.3f}s")
    
    # XML erstellen - EXAKTE STRUKTUR WIE IM BEISPIEL
    xml_lines = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        '<fcpxml version="1.8">',
        '    <resources>',
        f'        <format id="r1" name="FFVideoFormat1080p{fps}" frameDuration="100/{fps*100}s" width="1920" height="1080"></format>',
        '        <format id="r2" name="FFVideoFormatRateUndefined"></format>',
        f'        <media id="r3" name="SoundFX_Session">',
        f'            <sequence format="r1" duration="{format_time_as_fraction(total_duration_sec, fps)}" tcStart="0s" tcFormat="NDF" audioRate="{sample_rate/1000}k">',
        '                <spine>',
        f'                    <gap name="Gap" duration="{format_time_as_fraction(total_duration_sec, fps)}">',
    ]
    
    # Assets und Clips
    resource_id = 4
    # Initial lane number. Each new audio sample will get its own lane by
    # decrementing this counter. Negative values place the clip below the
    # primary storyline. Logic interprets separate lanes as separate tracks.
    lane_num = -1
    
    # Sammle alle Clips mit ihren Positionen (VERWENDE SEKUNDEN!)
    all_clips = []
    
    for scene in scenes_data:
        offset_sec = scene['seconds']  # ⭐ VERWENDE SEKUNDEN STATT FRAMES!
        
        for audio in scene['audio_files']:
            all_clips.append({
                'resource_id': resource_id,
                'lane': lane_num,
                'filename': audio['filename'],
                'path': audio['path'],
                'offset': offset_sec,  # ⭐ SEKUNDEN!
                'frame': scene['frame'],
                'duration_samples': audio['duration_samples'],
                'duration_sec': audio['duration_sec'],
            })
            
            resource_id += 1
            lane_num -= 1
    
    # ✨ Sortiere die Clips nach ihrem Offset (Sekunden), so dass sie im XML
    # chronologisch auftreten. Die zuvor vergebenen Lane-Nummern bleiben
    # erhalten, sodass jeder Clip seine eigene Spur behält.
    all_clips.sort(key=lambda x: x['offset'])

    # Wichtig: Wir weisen die Lane-Nummern NICHT neu zu, da diese bereits
    # eindeutig beim Sammeln der Clips vergeben wurden. Eine erneute
    # Zuweisung würde dazu führen, dass sich die Spuren danach an der
    # zeitlichen Reihenfolge orientieren und nicht an der Reihenfolge der
    # Samples.
    
    # Clips im gap (mit offset im Bruch-Format!)
    for clip in all_clips:
        # Verwende die Sample‑Rate, um die Offsets präzise in rationalen
        # Sekunden darzustellen. Dadurch werden Millisekunden‑genaue
        # Positionierungen erreicht, ohne auf die Frame‑Rate zu runden.
        offset_formatted = format_time_as_fraction(clip['offset'], fps=fps, sample_rate=sample_rate)
        # ⭐ ESCAPE XML-SONDERZEICHEN!
        escaped_filename = escape_xml(clip['filename'])
        
        xml_lines.append(
            f'                        <clip name="{escaped_filename}" '
            f'lane="{clip["lane"]}" '
            f'offset="{offset_formatted}" '
            f'duration="{clip["duration_samples"]}/{sample_rate}s" '
            f'format="r2">'
        )
        xml_lines.append(
            f'                            <audio ref="r{clip["resource_id"]}" '
            f'duration="{clip["duration_samples"]}/{sample_rate}s"></audio>'
        )
        xml_lines.append('                        </clip>')
    
    xml_lines.append('                    </gap>')
    xml_lines.append('                </spine>')
    xml_lines.append('            </sequence>')
    xml_lines.append('        </media>')
    
    # Assets (NACH dem media block)
    for clip in all_clips:
        file_url = f"file://{os.path.abspath(clip['path'])}"
        # ⭐ ESCAPE XML-SONDERZEICHEN in Dateinamen und URLs!
        escaped_filename = escape_xml(clip['filename'])
        escaped_url = escape_xml(file_url)
        
        xml_lines.append(
            f'        <asset id="r{clip["resource_id"]}" '
            f'name="{escaped_filename}" '
            f'src="{escaped_url}" '
            f'start="0s" '
            f'duration="{clip["duration_samples"]}/{sample_rate}s" '
            f'hasAudio="1" '
            f'audioChannels="2" '
            f'audioRate="{sample_rate}"></asset>'
        )
    
    xml_lines.append('    </resources>')
    xml_lines.append('    <library>')
    xml_lines.append('        <event name="SoundFX">')
    xml_lines.append(f'            <ref-clip name="SoundFX_Session" ref="r3" duration="{format_time_as_fraction(total_duration_sec, fps)}"></ref-clip>')
    xml_lines.append('        </event>')
    xml_lines.append('    </library>')
    xml_lines.append('</fcpxml>')
    
    # Schreibe XML
    with open(output_xml, 'w', encoding='utf-8') as f:
        f.write('\n'.join(xml_lines))
    
    print(f"\n✅ Logic-Working FCPXML erstellt!")
    print(f"   📄 Datei: {output_xml}")
    print(f"   🎬 Szenen: {len(scenes_data)}")
    print(f"   🎵 Audio-Clips: {total_clips}")
    print(f"   🕹️  Lanes: {len(all_clips)}")
    print(f"   ⏱️  Länge: {total_duration_sec:.1f} Sekunden")
    print(f"   ⭐ Zeitbereich: {min(c['offset'] for c in all_clips):.3f}s - {max(c['offset'] for c in all_clips):.3f}s")
    
    return True


def main():
    parser = argparse.ArgumentParser(
        description="Logic Pro X Working FCPXML Generator (VERWENDET SEKUNDEN AUS CSV)"
    )
    parser.add_argument("vision_csv", help="CSV mit Szenen-Analyse (MUSS 'Sekunden' Spalte haben!)")
    parser.add_argument("scene_samples_dir", help="Verzeichnis mit scene_samples/")
    
    parser.add_argument("--output", "-o", default="soundfx_working",
                       help="Ausgabedatei (ohne Erweiterung)")
    parser.add_argument("--fps", type=int, default=25, 
                       help="Frame-Rate (Standard: 25)")
    parser.add_argument("--sample-rate", type=int, default=48000,
                       help="Audio Sample-Rate (Standard: 48000)")
    
    args = parser.parse_args()
    
    print("=" * 70)
    print("🎬 LOGIC PRO X WORKING FCPXML GENERATOR")
    print("   ⭐ VERWENDET SEKUNDEN AUS CSV (nicht Frame-Nummern!)")
    print("=" * 70)
    print()
    print(f"📄 CSV: {os.path.basename(args.vision_csv)}")
    print(f"📂 Samples: {os.path.basename(args.scene_samples_dir)}")
    print(f"🎬 FPS: {args.fps}")
    print(f"📊 Sample-Rate: {args.sample_rate} Hz")
    print()
    
    if not os.path.exists(args.vision_csv):
        print(f"❌ CSV nicht gefunden: {args.vision_csv}")
        return
    
    if not os.path.exists(args.scene_samples_dir):
        print(f"❌ Verzeichnis nicht gefunden: {args.scene_samples_dir}")
        return
    
    success = create_working_xml(
        args.vision_csv,
        args.scene_samples_dir,
        f"{args.output}.fcpxml",
        args.fps,
        args.sample_rate
    )
    
    if success:
        print()
        print("=" * 70)
        print("📖 IMPORT IN LOGIC PRO X:")
        print("=" * 70)
        print()
        print("1. Logic Pro X > Einstellungen > Erweitert")
        print("   → Aktiviere ALLE 'Erweiterte Werkzeuge'")
        print()
        print("2. Logic neu starten (wichtig!)")
        print()
        print("3. File > Import > Final Cut Pro XML")
        print(f"   → Wähle: {args.output}.fcpxml")
        print()
        print("4. Warte kurz - Die Clips sollten jetzt erscheinen!")
        print()
        print("✨ DIESE VERSION VERWENDET DIE SEKUNDEN AUS DER CSV")
        print("   Die Audio-Clips werden jetzt korrekt zum Film synchron sein!")


if __name__ == "__main__":
    main()