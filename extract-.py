#!/usr/bin/env python3
"""
ADVANCED ROM Extractor with Morphological Operations
Separates connected vias using erosion/dilation
"""
import numpy as np
from PIL import Image
from scipy import ndimage
from scipy.ndimage import binary_erosion, binary_dilation
import sys

Image.MAX_IMAGE_PIXELS = None

def extract_rom_advanced(image_file, output_file):
    """
    Extract from realistic ROM photo using morphological operations
    """
    print(f"Loading realistic ROM photograph: {image_file}")
    
    img = Image.open(image_file)
    img_array = np.array(img.convert('L'))
    
    print(f"  Image size: {img.width} × {img.height} pixels")
    
    # Parameters
    margin = 120
    cell_size = 20
    
    num_cols = 8
    num_rows = (img.height - 2 * margin) // cell_size
    
    print(f"  Grid: {num_rows} rows × {num_cols} columns")
    print(f"  Expected: {num_rows} bytes")
    
    # Aggressive threshold to catch all vias
    threshold = 170  # Higher to avoid metal
    binary_img = img_array > threshold
    
    print(f"\nDetecting vias (threshold={threshold})...")
    
    # CRITICAL: Morphological erosion to separate connected vias!
    # This breaks apart vias that are touching
    print("  Applying morphological erosion...")
    eroded = binary_erosion(binary_img, iterations=2)
    
    # Find components in eroded image
    labeled, num_features = ndimage.label(eroded)
    print(f"  Found {num_features} separated regions")
    
    # Collect via centers
    via_centers = []
    
    for i in range(1, num_features + 1):
        points = np.where(labeled == i)
        size = len(points[0])
        
        # After erosion, vias should be smaller
        # Accept anything >3 pixels
        if size > 3:
            cy = np.mean(points[0])
            cx = np.mean(points[1])
            via_centers.append((cx, cy))
    
    print(f"  Valid vias: {len(via_centers)}")
    
    # Map to grid
    rom_data = {}
    
    for cx, cy in via_centers:
        col_float = (cx - margin) / cell_size
        row_float = (cy - margin) / cell_size
        
        col = round(col_float)
        row = round(row_float)
        
        # Relaxed tolerance
        col_error = abs(col_float - col)
        row_error = abs(row_float - row)
        
        if (col_error < 0.45 and row_error < 0.45 and 
            0 <= row < num_rows and 0 <= col < num_cols):
            
            if row not in rom_data:
                rom_data[row] = set()
            rom_data[row].add(col)
    
    print(f"  Mapped to grid: {len(rom_data)} rows with data")
    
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
    
    # Write output
    with open(output_file, 'wb') as f:
        f.write(output_data)
    
    print(f"\n✓ Extracted {len(output_data)} bytes → {output_file}")
    
    # Identify file type
    if len(output_data) >= 4:
        magic = bytes(output_data[:4])
        hex_preview = ' '.join(f'{b:02x}' for b in output_data[:16])
        print(f"\nFirst 16 bytes: {hex_preview}")
        print(f"Magic bytes: {magic.hex()}")
        
        if magic == b'\x7fELF':
            print("  → ELF executable")
        elif magic in [b'\xcf\xfa\xed\xfe', b'\xce\xfa\xed\xfe']:
            print("  → Mach-O executable (macOS) ✓")
        elif magic == b'\xfe\xed\xfa\xce' or magic == b'\xfe\xed\xfa\xcf':
            print("  → Mach-O executable (big-endian)")
        elif magic[:2] == b'MZ':
            print("  → PE executable (Windows)")
    
    return bytes(output_data)


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("ADVANCED ROM Extractor (Morphological Operations)")
        print("=" * 60)
        print("\nExtracts binary from realistic ROM photographs")
        print("Uses erosion to separate connected vias")
        print("\nUsage:")
        print("  python3 extract_advanced.py <rom_photo.png> [output.bin]")
        sys.exit(1)
    
    image_file = sys.argv[1]
    output_file = sys.argv[2] if len(sys.argv) > 2 else 'extracted_advanced.bin'
    
    try:
        data = extract_rom_advanced(image_file, output_file)
        print("\n✓ SUCCESS!")
    except Exception as e:
        print(f"\n✗ ERROR: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)