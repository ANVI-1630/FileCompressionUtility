import os
import zlib
import time
from algorithm import huffman, lzw
from encryption import encrypt_data

def compress_file(input_path: str, output_path: str, algorithm: str, level: int = 5, password: str = None) -> dict:
    """
    Compress a file using Huffman, LZW, or Deflate, with optional encryption.
    """
    if not os.path.exists(input_path):
        raise FileNotFoundError(f"Input file not found: {input_path}")

    with open(input_path, "rb") as f:
        data = f.read()

    original_size = len(data)
    start_time = time.time()

    # Determine algorithm and compress
    if algorithm == "huffman":
        compressed_payload = huffman.compress(data)
        algo_code = 1
    elif algorithm == "lzw":
        compressed_payload = lzw.compress(data)
        algo_code = 2
    elif algorithm == "deflate":
        # Deflate using zlib
        compressed_payload = zlib.compress(data, level)
        algo_code = 3
    else:
        raise ValueError(f"Unknown compression algorithm: {algorithm}")

    # Apply encryption if password is provided
    encrypt_flag = 0
    if password:
        final_payload = encrypt_data(compressed_payload, password)
        encrypt_flag = 1
    else:
        final_payload = compressed_payload

    # Create the final file format:
    # 4 bytes magic: b'AICP'
    # 1 byte: algorithm code (1, 2, 3)
    # 1 byte: encryption flag (0, 1)
    # Remaining: payload
    header = b'AICP' + bytes([algo_code, encrypt_flag])
    
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    with open(output_path, "wb") as f:
        f.write(header + final_payload)

    compressed_size = len(header) + len(final_payload)
    elapsed_time = time.time() - start_time
    
    saved_ratio = 0
    if original_size > 0:
        saved_ratio = max(0.0, ((original_size - compressed_size) / original_size) * 100)

    return {
        "original_size": original_size,
        "compressed_size": compressed_size,
        "saved_ratio": round(saved_ratio, 2),
        "algorithm": algorithm,
        "encrypted": bool(password),
        "time_taken": round(elapsed_time, 4)
    }
