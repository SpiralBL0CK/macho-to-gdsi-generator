#!/usr/bin/env python3
"""
Extractor for GDSII-style ROM photographs
Detects ROM_DATA layer (bright red pixels)
"""
import numpy as np
from PIL import Image
import sys

Image.MAX_IMAGE_PIXELS = None

def extract_from_gdsii_style_png(image_file, output_file):
    """
    Extract binary from GDSII-style colored PNG
    """
    print(f"Loading GDSII-style ROM photograph: {image_file}")
    
    img = Image.open(image_file)
    
    # Read metadata
    rom_params = None
    if hasattr(img, 'text') and 'gdsii_params' in img.text:
        import ast
        rom_params = ast.literal_eval(img.text['gdsii_params'])
        print(f"  Found GDSII metadata")
        print(f"  ROM position: ({rom_params['rom_x']}, {rom_params['rom_y']})")
        print(f"  Cell size: {rom_params['cell_w']} × {rom_params['cell_h']}")
    
    # Convert to RGB array
    img_array = np.array(img.convert('RGB'))
    
    print(f"  Image size: {img.width} × {img.height} pixels")
    
    if rom_params:
        rom_x = rom_params['rom_x']
        rom_y = rom_params['rom_y']
        cell_w = rom_params['cell_w']
        cell_h = rom_params['cell_h']
        num_rows = rom_params['num_rows']
        
        # Extract target color from metadata
        target_color = tuple(map(int, rom_params['extraction_color'].split(',')))
    else:
        print("  ERROR: No metadata found!")
        return None
    
    print(f"\nDetecting ROM_DATA layer (color: {target_color})...")
    
    # Find all pixels matching ROM_DATA color (bright red)
    # Allow some tolerance for compression artifacts
    tolerance = 20
    mask = (
        (np.abs(img_array[:,:,0] - target_color[0]) < tolerance) &
        (np.abs(img_array[:,:,1] - target_color[1]) < tolerance) &
        (np.abs(img_array[:,:,2] - target_color[2]) < tolerance)
    )
    
    # Get coordinates of matching pixels
    ys, xs = np.where(mask)
    via_pixels = list(zip(xs, ys))
    
    print(f"  Found {len(via_pixels)} ROM_DATA pixels")
    
    # Group pixels into vias (connected components)
    from scipy import ndimage
    labeled, num_features = ndimage.label(mask)
    
    print(f"  Grouped into {num_features} via regions")
    
    # Get center of each via
    via_centers = []
    for i in range(1, num_features + 1):
        points = np.where(labeled == i)
        if len(points[0]) > 0:
            cy = np.mean(points[0])
            cx = np.mean(points[1])
            via_centers.append((cx, cy))
    
    print(f"  Detected {len(via_centers)} via centers")
    
    # Map vias to ROM grid
    rom_data = {}
    
    for cx, cy in via_centers:
        # Calculate grid position
        col_float = (cx - rom_x - cell_w / 2) / (cell_w + 2)
        row_float = (cy - rom_y - cell_h / 2) / (cell_h + 1)
        
        col = round(col_float)
        row = round(row_float)
        
        # Validate
        if 0 <= row < num_rows and 0 <= col < 8:
            if row not in rom_data:
                rom_data[row] = set()
            rom_data[row].add(col)
    
    print(f"  Mapped to {len(rom_data)} rows with data")
    
    # Reconstruct bytes
    output_data = bytearray()
    
    print("\nReconstructing binary data...")
    print("First 40 bytes:")
    print("Row  | Bits      | Hex | Char")
    print("-----+-----------+-----+-----")
    
    for row in range(num_rows):
        byte_val = 0
        
        if row in rom_data:
            for col in rom_data[row]:
                if 0 <= col < 8:
                    byte_val |= (1 << col)
        
        output_data.append(byte_val)
        
        if row < 40:
            bits = ''.join(['█' if byte_val & (1 << i) else '·' for i in range(8)])
            char = chr(byte_val) if 32 <= byte_val < 127 else '.'
            print(f"{row:4d} | {bits} | {byte_val:02x}  | {char}")
    
    if num_rows > 40:
        print(f"... ({num_rows - 40} more rows)")
    
    # Write
    with open(output_file, 'wb') as f:
        f.write(output_data)
    
    print(f"\n✓ Extracted {len(output_data)} bytes → {output_file}")
    
    # Identify file type
    if len(output_data) >= 4:
        magic = bytes(output_data[:4])
        print(f"First 16 bytes: {' '.join(f'{b:02x}' for b in output_data[:16])}")
        print(f"Magic bytes: {magic.hex()}")
        
        if magic == b'\xcf\xfa\xed\xfe':
            print("  → Mach-O 64-bit executable ✓✓✓")
        elif magic == b'\x7fELF':
            print("  → ELF executable")
        elif magic[:2] == b'MZ':
            print("  → PE executable")
    
    return bytes(output_data)


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("GDSII-Style PNG Extractor")
        print("=" * 60)
        print("\nExtracts binary from GDSII-style colored ROM photos")
        print("Detects ROM_DATA layer (bright red pixels)")
        print("\nUsage:")
        print("  python3 extract_gdsii_style_png.py <rom_photo.png> [output.bin]")
        sys.exit(1)
    
    image_file = sys.argv[1]
    output_file = sys.argv[2] if len(sys.argv) > 2 else 'extracted.bin'
    
    try:
        data = extract_from_gdsii_style_png(image_file, output_file)
        print("\n✓ SUCCESS!")
    except Exception as e:
        print(f"\n✗ ERROR: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)