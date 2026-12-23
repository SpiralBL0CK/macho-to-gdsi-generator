#python3 generate_rom_photo.py rev2_150 rom_FIXED.png 20   
#python3 extract_advanced.py rom_FIXED.png extracted_advanced.bin

#!/usr/bin/env python3
"""
Generate ultra-realistic ROM photograph (like SEM/optical microscopy)
Looks like actual chip photos from Travis Goodspeed's work
"""
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
import random
import sys

def create_realistic_rom_photo(binary_file, output_png):
    """
    Create ROM mask that looks like real silicon photography
    """
    with open(binary_file, 'rb') as f:
        data = f.read()
    
    # ROM parameters
    cell_size = 20          # pixels per bit cell
    wordline_width = 8      # horizontal metal
    bitline_width = 6       # vertical metal
    via_size = 18           # contact size
    
    num_cols = 8
    num_rows = len(data)
    
    # Image size
    margin = 120
    img_width = num_cols * cell_size + 2 * margin
    img_height = num_rows * cell_size + 2 * margin
    
    print(f"Creating realistic ROM photograph...")
    print(f"  Dimensions: {num_rows} bytes × 8 bits = {num_rows * 8} total bits")
    print(f"  Image size: {img_width} × {img_height} pixels")
    
    # Silicon substrate with grain texture
    base_color = np.array([75, 80, 85])  # Dark grayish
    pixels = np.random.randint(-15, 15, (img_height, img_width, 3))
    pixels = np.clip(base_color + pixels, 0, 255).astype(np.uint8)
    
    img = Image.fromarray(pixels)
    draw = ImageDraw.Draw(img, 'RGBA')
    
    # Metal layer colors (like real metal under microscope)
    wordline_color = (140, 150, 160, 220)  # Aluminum-like
    bitline_color = (120, 135, 145, 210)   # Slightly different
    via_color = (200, 210, 220, 255)       # Bright tungsten via
    via_shadow = (50, 55, 60, 180)
    
    print("  Drawing wordlines (horizontal)...")
    for row in range(num_rows):
        y = margin + row * cell_size + cell_size // 2
        # Add slight variation (fabrication imperfection)
        width_var = random.randint(-1, 1)
        y_var = random.uniform(-0.5, 0.5)
        draw.rectangle(
            [0, y - wordline_width//2 + width_var + y_var, 
             img_width, y + wordline_width//2 + width_var + y_var],
            fill=wordline_color
        )
    
    print("  Drawing bitlines (vertical)...")
    for col in range(num_cols):
        x = margin + col * cell_size + cell_size // 2
        width_var = random.randint(-1, 1)
        x_var = random.uniform(-0.5, 0.5)
        draw.rectangle(
            [x - bitline_width//2 + width_var + x_var, 0, 
             x + bitline_width//2 + width_var + x_var, img_height],
            fill=bitline_color
        )
    
    print("  Drawing vias (data encoding)...")
    via_count = 0
    for row, byte_val in enumerate(data):
        for bit_pos in range(8):
            if (byte_val >> bit_pos) & 1:
                x = margin + bit_pos * cell_size + cell_size // 2
                y = margin + row * cell_size + cell_size // 2
                
                # Fabrication imperfections
                x += random.uniform(-1.5, 1.5)
                y += random.uniform(-1.5, 1.5)
                
                via_radius = via_size // 2 + random.randint(-1, 1)
                
                # Shadow (depth effect)
                draw.ellipse(
                    [x - via_radius + 2, y - via_radius + 2,
                     x + via_radius + 2, y + via_radius + 2],
                    fill=via_shadow
                )
                
                # Via contact (main)
                draw.ellipse(
                    [x - via_radius, y - via_radius,
                     x + via_radius, y + via_radius],
                    fill=via_color
                )
                
                # Highlight (makes it look 3D)
                highlight_r = via_radius // 2
                highlight_offset = random.uniform(-2, -1)
                draw.ellipse(
                    [x - highlight_r + highlight_offset, 
                     y - highlight_r + highlight_offset,
                     x + highlight_r + highlight_offset, 
                     y + highlight_r + highlight_offset],
                    fill=(230, 235, 245, 200)
                )
                
                via_count += 1
    
    print(f"  Total vias drawn: {via_count:,}")
    
    # Apply realistic blur (microscope depth of field)
    print("  Applying optical effects...")
    img = img.filter(ImageFilter.GaussianBlur(0.3))
    
    # Add slight vignetting (darker at edges)
    vignette = Image.new('RGBA', (img_width, img_height), (0, 0, 0, 0))
    vignette_draw = ImageDraw.Draw(vignette)
    for i in range(50):
        alpha = int(i * 0.5)
        vignette_draw.rectangle(
            [i, i, img_width - i, img_height - i],
            outline=(0, 0, 0, alpha)
        )
    img = Image.alpha_composite(img.convert('RGBA'), vignette).convert('RGB')
    
    # Add annotations (scale bar, labels)
    draw = ImageDraw.Draw(img)
    
    # Scale bar (100 µm)
    scale_y = img_height - 60
    scale_length = 100  # pixels = ~100 µm
    draw.rectangle(
        [50, scale_y, 50 + scale_length, scale_y + 6], 
        fill=(255, 255, 255)
    )
    draw.text((50, scale_y + 12), "100 µm", fill=(255, 255, 255))
    
    # Title
    draw.text((15, 15), "ROM Array", fill=(255, 255, 255))
    draw.text((15, img_height - 35), 
              f"{num_rows} × {num_cols} bit array ({num_rows} bytes)", 
              fill=(255, 255, 255))
    
    # Watermark
    draw.text((img_width - 200, img_height - 20), 
              "Silicon ROM Mask", 
              fill=(180, 180, 180))
    
    # Save
    img.save(output_png, 'PNG', quality=95)
    print(f"\n✓ Realistic ROM photograph created: {output_png}")
    print(f"  File size: {img_width} × {img_height} pixels")
    print(f"  This looks like real chip photography!")


if __name__ == "__main__":
    if len(sys.argv) < 3:
        print("Realistic ROM Photograph Generator")
        print("=" * 60)
        print("\nGenerates photorealistic ROM images that look like")
        print("actual silicon chip photography (SEM/optical microscopy)")
        print("\nUsage:")
        print("  python3 generate_rom_photo.py <binary.bin> <output.png>")
        print("\nExamples:")
        print("  python3 generate_rom_photo.py firmware.bin rom_photo.png")
        print("  python3 generate_rom_photo.py flag.txt chip_mask.png")
        sys.exit(1)
    
    binary_file = sys.argv[1]
    output_png = sys.argv[2]
    
    create_realistic_rom_photo(binary_file, output_png)
