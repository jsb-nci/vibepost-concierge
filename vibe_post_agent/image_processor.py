# Save inside vibe_post_agent/image_processor.py
import os
from PIL import Image, ImageEnhance

def process_and_sanitize_image(source_path: str, destination_dir: str) -> str:
    """
    Executes Choice A: Automated visual optimization and metadata scrubbing.
    1. flattens transparency layers onto white backgrounds safely.
    2. Boosts image contrast by 20% to make IDE strings pop.
    3. Multiplies pixel edge sharpness by 50% for OCR legibility.
    4. Destroys hidden hardware headers/EXIF strings to preserve privacy.
    """
    if not os.path.exists(destination_dir):
        os.makedirs(destination_dir)
        
    base_name = os.path.basename(source_path)
    # Extract filename components to force standard .jpg extension matching format target
    name_part, _ = os.path.splitext(base_name)
    target_path = os.path.join(destination_dir, f"sanitized_{name_part}.jpg")
    
    with Image.open(source_path) as img:
        # Handle RGBA/transparency layer channels (from PNG screenshots) safely
        if img.mode in ("RGBA", "LA") or (img.mode == "P" and "transparency" in img.info):
            # Create a solid white base canvas matching your image size
            white_bg = Image.new("RGBA", img.size, (255, 255, 255, 255))
            # Alpha composite paste the image over the canvas so it looks correct
            img = Image.alpha_composite(white_bg, img.convert("RGBA")).convert("RGB")
        elif img.mode != "RGB":
            img = img.convert("RGB")

        # 1. Tonal separation enhancement
        enhanced = ImageEnhance.Contrast(img).enhance(1.2)
        
        # 2. Character line sharpening adjustment
        enhanced = ImageEnhance.Sharpness(enhanced).enhance(1.5)
        
        # 3. Complete privacy purge: copy raw pixel array to a completely new file shell
        clean_canvas = Image.new("RGB", enhanced.size)
        clean_canvas.putdata(list(enhanced.getdata()))
        clean_canvas.save(target_path, "JPEG", quality=95)
        
    print(f"🎨 [Image Processor] Saved optimized, sanitized asset -> {target_path}")
    return target_path