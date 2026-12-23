#!/usr/bin/env python3
"""
Extract binary data from photorealistic ROM photograph
Solution script for CTF - extracts data from silicon ROM mask photo
"""
import numpy as np
from PIL import Image
from scipy import ndimage
import sys

Image.MAX_IMAGE_PIXELS = None  # ← Adaugă această linie!


def extract_rom_from_photo(image_file, output_file):
    """
    Extract binary data from ROM photograph using image processing
    """
    print(f"Loading ROM photograph: {image_file}")
    
    # Load image
    img = Image.open(image_file)
    img_array = np.array(img.convert('L'))  # Convert to grayscale
    
    print(f"  Image size: {img.width} × {img.height} pixels")
    
    # ROM parameters (must match generator)
    cell_size = 20
    margin = 120
    
    # Calculate grid dimensions
    num_cols = 8  # Always 8 bits per byte
    num_rows = (img.height - 2 * margin) // cell_size
    
    print(f"  Detected: {num_rows} rows × {num_cols} columns")
    print(f"  Expected data: {num_rows} bytes")
    
    # Threshold to find bright spots (vias)
    # Vias are bright (200-220), metal is medium (120-160), silicon is dark (75-85)
    threshold = 190  # Detect vias
    binary_img = img_array > threshold
    
    print("\nDetecting vias (bright spots)...")
    
    # Find connected components (each via is one component)
    labeled, num_features = ndimage.label(binary_img)
    
    print(f"  Found {num_features} bright regions")
    
    # Get center of each via
    via_centers = []
    for i in range(1, num_features + 1):
        points = np.where(labeled == i)
        if len(points[0]) > 8:  # Filter noise (via must be > 10 pixels)
            cy = np.mean(points[0])
            cx = np.mean(points[1])
            via_centers.append((cx, cy))
    
    print(f"  Valid vias (>4 pixels): {len(via_centers)}")
    
    # Map vias to grid cells
    rom_data = {}  # {row: set of columns with bit=1}
    
    for cx, cy in via_centers:
        # Calculate grid position
        col = round((cx - margin - cell_size // 2) / cell_size)
        row = round((cy - margin - cell_size // 2) / cell_size)
        
        # Validate position
        if 0 <= row < num_rows and 0 <= col < num_cols:
            if row not in rom_data:
                rom_data[row] = set()
            rom_data[row].add(col)
    
    print(f"  Mapped to grid: {len(rom_data)} rows with data")
    
    # Reconstruct bytes
    output_data = bytearray()
    
    print("\nReconstructing binary data...")
    print("First 40 bytes:")
    print("Row  | Bits      | Hex | ASCII")
    print("-----+-----------+-----+------")
    
    for row in range(num_rows):
        byte_val = 0
        
        if row in rom_data:
            for col in rom_data[row]:
                if 0 <= col < 8:
                    byte_val |= (1 << col)
        
        output_data.append(byte_val)
        
        # Show first 40 bytes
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
            print("  → ELF executable (Linux)")
        elif magic in [b'\xcf\xfa\xed\xfe', b'\xce\xfa\xed\xfe']:
            print("  → Mach-O executable (macOS)")
        elif magic == b'\xfe\xed\xfa\xce' or magic == b'\xfe\xed\xfa\xcf':
            print("  → Mach-O executable (big-endian)")
        elif magic[:2] == b'MZ':
            print("  → PE executable (Windows)")
        elif magic[:2] == b'#!':
            print("  → Shell script")
            first_line = output_data.split(b'\n')[0]
            if len(first_line) < 100:
                print(f"  Shebang: {first_line.decode('utf-8', errors='ignore')}")
        elif magic == b'\x89PNG':
            print("  → PNG image")
        else:
            print("  → Unknown file type")
    
    return bytes(output_data)


def analyze_rom_photo(image_file):
    """
    Analyze ROM photo and show statistics (for debugging)
    """
    print(f"Analyzing ROM photograph: {image_file}")
    
    img = Image.open(image_file)
    img_array = np.array(img.convert('L'))
    
    print(f"\nImage statistics:")
    print(f"  Size: {img.width} × {img.height} pixels")
    print(f"  Min brightness: {img_array.min()}")
    print(f"  Max brightness: {img_array.max()}")
    print(f"  Mean brightness: {img_array.mean():.1f}")
    
    # Show brightness histogram
    print(f"\nBrightness distribution:")
    for threshold in [50, 100, 150, 180, 200, 220]:
        count = np.sum(img_array > threshold)
        percentage = 100 * count / img_array.size
        print(f"  > {threshold}: {count:8d} pixels ({percentage:5.2f}%)")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("ROM Photograph Extractor")
        print("=" * 60)
        print("\nExtracts binary data from photorealistic ROM mask images")
        print("Uses image processing to detect vias and reconstruct data")
        print("\nUsage:")
        print("  python3 extract_from_photo.py <rom_image.png> [output.bin]")
        print("\nExamples:")
        print("  python3 extract_from_photo.py rom_chip.png firmware.bin")
        print("  python3 extract_from_photo.py silicon_mask.png extracted.bin")
        print("\nAnalyze mode:")
        print("  python3 extract_from_photo.py --analyze rom_chip.png")
        sys.exit(1)
    
    if sys.argv[1] == '--analyze':
        if len(sys.argv) < 3:
            print("ERROR: Specify image file to analyze")
            sys.exit(1)
        analyze_rom_photo(sys.argv[2])
    else:
        image_file = sys.argv[1]
        output_file = sys.argv[2] if len(sys.argv) > 2 else 'extracted_from_photo.bin'
        
        try:
            data = extract_rom_from_photo(image_file, output_file)
            print("\n✓ SUCCESS!")
        except Exception as e:
            print(f"\n✗ ERROR: {e}")
            import traceback
            traceback.print_exc()
            sys.exit(1)