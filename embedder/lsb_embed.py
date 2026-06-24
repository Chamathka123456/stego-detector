from PIL import Image
import numpy as np
import sys
import os


def embed_lsb(image_path: str, payload: bytes, output_path: str) -> None:
    img = Image.open(image_path).convert('RGB')
    pixels = np.array(img)
    flat = pixels.flatten()

    bits = ''.join(f'{byte:08b}' for byte in payload)
    bits += '00000000' * 4

    if len(bits) > len(flat):
        raise ValueError(f"Payload too large: need {len(bits)} bits, image has {len(flat)} pixels")

    for i, bit in enumerate(bits):
        flat[i] = (int(flat[i]) & 0xFE) | int(bit)

    stego = Image.fromarray(flat.reshape(pixels.shape).astype(np.uint8))
    stego.save(output_path)
    print(f"[+] Embedded {len(payload)} bytes into '{output_path}'")


def extract_lsb(image_path: str) -> bytes:
    img = Image.open(image_path).convert('RGB')
    flat = np.array(img).flatten()

    bits = [str(p & 1) for p in flat]
    chars = []
    for i in range(0, len(bits) - 7, 8):
        byte = int(''.join(bits[i:i+8]), 2)
        if byte == 0:
            break
        chars.append(chr(byte))

    return ''.join(chars).encode()


if __name__ == '__main__':
    if len(sys.argv) < 4:
        print("Usage:")
        print("  Embed:   python lsb_embed.py embed <image> <payload_file> <output>")
        print("  Extract: python lsb_embed.py extract <stego_image>")
        sys.exit(1)

    mode = sys.argv[1]

    if mode == 'embed':
        image_path = sys.argv[2]
        payload_path = sys.argv[3]
        output_path = sys.argv[4]
        with open(payload_path, 'rb') as f:
            payload = f.read()
        embed_lsb(image_path, payload, output_path)

    elif mode == 'extract':
        image_path = sys.argv[2]
        data = extract_lsb(image_path)
        print(f"[+] Extracted data:\n{data.decode(errors='replace')}")
