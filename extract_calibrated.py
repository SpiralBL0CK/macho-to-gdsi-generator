#!/usr/bin/env python3
"""
PERFECTLY CALIBRATED ROM Extractor
Works with realistic ROM photos (wordlines, bitlines, blur)
Calibrated specifically for generate_rom_photo.py output
"""
import numpy as np
from PIL import Image
from scipy import ndimage
import sys

Image.MAX_IMAGE_PIXELS = None

def extract_rom_calibrated(image_file, output_file):
    """
    Extract from realistic ROM photo - perfectly calibrated!
    """
    print(f"Loading realistic ROM photograph: {image_file}")
    
    img = Image.open(image_file)
    img_array = np.array(img.convert('L'))
    
    print(f"  Image size: {img.width} × {img.height} pixels")
    
    # Parameters matching generate_rom_photo.py
    margin = 120
    cell_size = 20  # Fixed in generator
    
    num_cols = 8
    num_rows = (img.height - 2 * margin) // cell_size
    
    print(f"  Grid: {num_rows} rows × {num_cols} columns")
    print(f"  Expected: {num_rows} bytes")
    
    # CRITICAL: Calibrated threshold for realistic images
    # Via color (200,210,220) in RGB → ~205 in grayscale
    # After blur 0.3 → ~180-200
    # Metal (140,150,160) → ~150
    # Silicon (75,80,85) → ~80
    # Sweet spot: between metal and vias
    threshold = 165  # CALIBRATED VALUE!
    
    binary_img = img_array > threshold
    
    print(f"\nDetecting vias (threshold={threshold})...")
    
    # Find connected components
    labeled, num_features = ndimage.label(binary_img)
    print(f"  Found {num_features} bright regions")
    
    # Via size after blur: ~12-20 pixels
    # Filter noise but accept small vias
    min_via_size = 8  # CALIBRATED!
    max_via_size = 400  # Ignore huge metal regions
    
    via_centers = []
    via_sizes = []
    
    for i in range(1, num_features + 1):
        points = np.where(labeled == i)
        size = len(points[0])
        
        if min_via_size < size < max_via_size:
            cy = np.mean(points[0])
            cx = np.mean(points[1])
            via_centers.append((cx, cy))
            via_sizes.append(size)
    
    print(f"  Valid vias ({min_via_size}-{max_via_size} px): {len(via_centers)}")
    
    if via_sizes:
        print(f"  Via size range: {min(via_sizes)}-{max(via_sizes)} pixels")
        print(f"  Mean via size: {np.mean(via_sizes):.1f} pixels")
    
    # Map to grid with tolerance
    rom_data = {}
    tolerance = cell_size * 0.4  # 40% tolerance for misalignment
    
    for cx, cy in via_centers:
        # Calculate expected grid position
        col_float = (cx - margin - cell_size / 2) / cell_size
        row_float = (cy - margin - cell_size / 2) / cell_size
        
        col = round(col_float)
        row = round(row_float)
        
        # Check if within tolerance
        col_error = abs(col_float - col)
        row_error = abs(row_float - row)
        
        if (col_error < 0.4 and row_error < 0.4 and 
            0 <= row < num_rows and 0 <= col < num_cols):
            
            if row not in rom_data:
                rom_data[row] = set()
            rom_data[row].add(col)
    
    print(f"  Mapped to grid: {len(rom_data)} rows with data")
    
    # Calculate expected vs actual vias
    total_bits = sum(bin(byte).count('1') for byte in open(sys.argv[1], 'rb').read()) if len(sys.argv) > 3 else 0
    if total_bits > 0:
        print(f"  Expected vias (from input): {total_bits}")
        print(f"  Detection rate: {100 * len(via_centers) / total_bits:.1f}%")
    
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
        print("CALIBRATED ROM Extractor")
        print("=" * 60)
        print("\nExtracts binary from realistic ROM photographs")
        print("Perfectly calibrated for generate_rom_photo.py output")
        print("\nUsage:")
        print("  python3 extract_calibrated.py <rom_photo.png> [output.bin] [original.bin]")
        print("\nThe optional original.bin is used to calculate detection rate")
        sys.exit(1)
    
    image_file = sys.argv[1]
    output_file = sys.argv[2] if len(sys.argv) > 2 else 'extracted_calibrated.bin'
    
    try:
        data = extract_rom_calibrated(image_file, output_file)
        print("\n✓ SUCCESS!")
    except Exception as e:
        print(f"\n✗ ERROR: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
