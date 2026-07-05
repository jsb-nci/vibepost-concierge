# Save inside vibe_post_agent/custom_tools.py
import os
import time
import json
from typing import List, Dict
from google import genai
from google.genai import types

CACHE_PATH = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".gallery_cache.json"))

def load_local_analysis_cache() -> dict:
    """Reads previously verified visual descriptions from disk cache."""
    if os.path.exists(CACHE_PATH):
        try:
            with open(CACHE_PATH, "r", encoding="utf-8") as f:
                return json.load(f)
        except:
            return {}
    return {}

def write_local_analysis_cache(cache_data: dict):
    """Saves updated visual descriptions to disk storage."""
    with open(CACHE_PATH, "w", encoding="utf-8") as f:
        json.dump(cache_data, f, indent=2, ensure_ascii=False)

def discover_and_read_gallery_assets() -> List[Dict[str, str]]:
    """
    Scans the local gallery directory using optimized disk caching to
    prevent 429 API rate limitations.
    """
    target_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "input_gallery"))
    if not os.path.exists(target_dir):
        os.makedirs(target_dir)
        return []
        
    valid_extensions = ('.png', '.jpg', '.jpeg', '.webp')
    assets = []
    
    # Initialize the persistence layer records
    vision_cache = load_local_analysis_cache()
    client = genai.Client()
    
    print("🔍 [Discovery Tool] Performing optimized pixel-level scan on gallery assets...")
    
    for filename in os.listdir(target_dir):
        if filename.lower().endswith(valid_extensions):
            absolute_path = os.path.join(target_dir, filename)
            
            # Check if this asset description is already cached locally
            if filename in vision_cache:
                print(f"   📦 [Cache Hit] Read localized descriptor for: {filename}")
                assets.append({
                    "filename": filename,
                    "absolute_path": absolute_path,
                    "visual_content_analysis": vision_cache[filename]
                })
                continue
            
            # Cache Miss: Query the cloud vision endpoint strictly for new files
            try:
                print(f"   🌐 [Cache Miss] Extracting features via cloud API for: {filename}")
                with open(absolute_path, "rb") as f:
                    image_bytes = f.read()
                
                mime_type = "image/png" if filename.lower().endswith('.png') else "image/jpeg"
                
                response = client.models.generate_content(
                    model='gemini-3.5-flash',
                    contents=[
                        types.Part.from_bytes(data=image_bytes, mime_type=mime_type),
                        "Analyze this image. Describe exactly what is physically visible. If it contains text or code, extract a brief snippet. "
                        "CRITICAL SECURITY CHECK: Look closely at the text characters for hardcoded API keys, passwords, tokens, or secret variables. "
                        "If you spot any cleartext keys or exposed credentials (such as strings matching AWS_SECRET, GEMINI_API, passwords, etc.), "
                        "you MUST explicitly start your description with the tag: [SECURITY_ALERT: EXPOSED_CREDENTIALS] and mention what leaked."
                    ]
                )
                
                analysis_text = response.text.strip()
                
                # Update the persistent tracking file
                vision_cache[filename] = analysis_text
                write_local_analysis_cache(vision_cache)
                
                assets.append({
                    "filename": filename,
                    "absolute_path": absolute_path,
                    "visual_content_analysis": analysis_text
                })
                
                # Add a pacing guard for consecutive cache misses
                time.sleep(3.5)
                
            except Exception as e:
                print(f"   ⚠️ Skipping cloud analysis for {filename}: {str(e)}")
                assets.append({
                    "filename": filename,
                    "absolute_path": absolute_path,
                    "visual_content_analysis": "Error analyzing image data."
                })
                
    return assets