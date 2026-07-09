import os
import zlib
import time
from algorithm import huffman, lzw
from encryption import decrypt_data

def decompress_file(input_path: str, output_path: str, password: str = None) -> dict:
    """
    Decompress a file created by this utility, decrypting it first if necessary.
    """
    if not os.path.exists(input_path):
        raise FileNotFoundError(f"Compressed file not found: {input_path}")

    with open(input_path, "rb") as f:
        file_data = f.read()

    if len(file_data) < 6 or file_data[:4] != b'AICP':
        raise ValueError("Invalid compressed file format. Magic bytes mismatch.")

    start_time = time.time()
    
    algo_code = file_data[4]
    encrypt_flag = file_data[5]
    payload = file_data[6:]

    # Decrypt if encrypted
    if encrypt_flag == 1:
        if not password:
            raise ValueError("This file is encrypted. Password is required for decompression.")
        try:
            decrypted_payload = decrypt_data(payload, password)
        except Exception as e:
            raise ValueError(f"Decryption failed. Please check your password. Details: {str(e)}")
    else:
        if password:
            # Password was provided but the file wasn't encrypted. We can proceed anyway.
            pass
        decrypted_payload = payload

    # Map algo_code back to name and decompress
    if algo_code == 1:
        algorithm_name = "huffman"
        decompressed_data = huffman.decompress(decrypted_payload)
    elif algo_code == 2:
        algorithm_name = "lzw"
        decompressed_data = lzw.decompress(decrypted_payload)
    elif algo_code == 3:
        algorithm_name = "deflate"
        decompressed_data = zlib.decompress(decrypted_payload)
    else:
        raise ValueError(f"Unknown algorithm code in file header: {algo_code}")

    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    with open(output_path, "wb") as f:
        f.write(decompressed_data)

    decompressed_size = len(decompressed_data)
    elapsed_time = time.time() - start_time

    return {
        "compressed_size": len(file_data),
        "decompressed_size": decompressed_size,
        "algorithm": algorithm_name,
        "decrypted": bool(encrypt_flag),
        "time_taken": round(elapsed_time, 4)
    }
