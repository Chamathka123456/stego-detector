from PIL import Image
import numpy as np
import os


def extract_lsb_plane(image_path: str, output_path: str = None) -> Image.Image:
    img = Image.open(image_path).convert('RGB')
    pixels = np.array(img)
    lsb_plane = (pixels & 1) * 255
    result = Image.fromarray(lsb_plane.astype(np.uint8))

    if output_path:
        result.save(output_path)
        print(f"[+] LSB plane saved → {output_path}")

    return result


def extract_bit_planes(image_path: str, output_dir: str) -> None:
    os.makedirs(output_dir, exist_ok=True)
    img = Image.open(image_path).convert('L')
    pixels = np.array(img)

    for bit in range(8):
        plane = ((pixels >> bit) & 1) * 255
        out = os.path.join(output_dir, f"bit_plane_{bit}.png")
        Image.fromarray(plane.astype(np.uint8)).save(out)
        print(f"[+] Bit plane {bit} saved → {out}")


def pixel_diff_map(image_path1: str, image_path2: str, output_path: str, amplify: int = 50) -> None:
    img1 = np.array(Image.open(image_path1).convert('RGB')).astype(int)
    img2 = np.array(Image.open(image_path2).convert('RGB')).astype(int)

    diff = np.abs(img1 - img2) * amplify
    diff = np.clip(diff, 0, 255).astype(np.uint8)
    Image.fromarray(diff).save(output_path)
    print(f"[+] Diff map saved → {output_path}")


if __name__ == '__main__':
    import sys
    if len(sys.argv) < 3:
        print("Usage:")
        print("  LSB plane:   python lsb_analysis.py lsb <image> [output]")
        print("  Bit planes:  python lsb_analysis.py bits <image> <output_dir>")
        print("  Diff map:    python lsb_analysis.py diff <image1> <image2> <output>")
        sys.exit(1)

    mode = sys.argv[1]
    if mode == 'lsb':
        out = sys.argv[3] if len(sys.argv) > 3 else 'lsb_plane.png'
        extract_lsb_plane(sys.argv[2], out)
    elif mode == 'bits':
        extract_bit_planes(sys.argv[2], sys.argv[3])
    elif mode == 'diff':
        pixel_diff_map(sys.argv[2], sys.argv[3], sys.argv[4])
