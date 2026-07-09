import os
import hashlib
import struct

# Try to import cryptography. If it's not present, we use our pure-Python SHA256-CTR stream cipher fallback.
HAS_CRYPTOGRAPHY = False
try:
    from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
    from cryptography.hazmat.backends import default_backend
    HAS_CRYPTOGRAPHY = True
except ImportError:
    pass

def derive_key(password: str, salt: bytes, key_len: int = 32) -> bytes:
    # PBKDF2 with SHA-256 is in python standard hashlib!
    return hashlib.pbkdf2_hmac('sha256', password.encode('utf-8'), salt, 100000, key_len)

# --- Pure Python Cryptographically Secure SHA256-CTR Stream Cipher Fallback ---
# Generates a keystream by hashing the key, nonce, and a counter block:
# Keystream block = SHA256(key + nonce + counter)
# This is a highly secure stream cipher design.
def _crypt_sha256_ctr(data: bytes, key: bytes, nonce: bytes) -> bytes:
    output = bytearray()
    num_blocks = (len(data) + 31) // 32
    
    for block_num in range(num_blocks):
        # Pack block counter as a 4-byte big-endian integer
        counter_bytes = struct.pack(">I", block_num)
        
        # Calculate keystream block
        hasher = hashlib.sha256()
        hasher.update(key)
        hasher.update(nonce)
        hasher.update(counter_bytes)
        keystream_block = hasher.digest()
        
        # XOR data with keystream
        offset = block_num * 32
        data_chunk = data[offset : offset + 32]
        
        for i in range(len(data_chunk)):
            output.append(data_chunk[i] ^ keystream_block[i])
            
    return bytes(output)

# --- Main Public API ---

def encrypt_data(data: bytes, password: str) -> bytes:
    """
    Encrypt data with password.
    Output format:
    [1 byte mode] [16 bytes salt] [16 bytes IV/nonce] [ciphertext]
    mode = 1 (AES-256-CBC via cryptography library)
    mode = 2 (Pure Python SHA256-CTR stream cipher)
    """
    if not password:
        return data

    salt = os.urandom(16)
    
    # We prefix data with a 4-byte signature 'VERI' to verify correct password on decryption.
    tagged_data = b'VERI' + data
    
    if HAS_CRYPTOGRAPHY:
        try:
            # Mode 1: AES-256-CBC
            key = derive_key(password, salt, 32)
            iv = os.urandom(16)
            
            # PKCS7 Padding
            pad_len = 16 - (len(tagged_data) % 16)
            padding = bytes([pad_len] * pad_len)
            padded_data = tagged_data + padding
            
            cipher = Cipher(algorithms.AES(key), modes.CBC(iv), backend=default_backend())
            encryptor = cipher.encryptor()
            ciphertext = encryptor.update(padded_data) + encryptor.finalize()
            
            # Pack: mode (1), salt, iv, ciphertext
            return bytes([1]) + salt + iv + ciphertext
        except Exception:
            # Fall back to SHA256-CTR if cryptography fails for some reason
            pass

    # Mode 2: SHA256-CTR Pure Python Fallback
    key = derive_key(password, salt, 32)
    nonce = os.urandom(16)
    ciphertext = _crypt_sha256_ctr(tagged_data, key, nonce)
    
    # Pack: mode (2), salt, nonce, ciphertext
    return bytes([2]) + salt + nonce + ciphertext

def decrypt_data(data: bytes, password: str) -> bytes:
    """
    Decrypt data with password.
    """
    if not password:
        return data

    if len(data) < 1 + 16 + 16:
        raise ValueError("Encrypted data is too short or corrupted.")

    mode = data[0]
    salt = data[1:17]
    iv_or_nonce = data[17:33]
    ciphertext = data[33:]

    key = derive_key(password, salt, 32)

    if mode == 1:
        # Mode 1: AES-256-CBC (requires cryptography library)
        if not HAS_CRYPTOGRAPHY:
            raise ImportError(
                "This file was encrypted with AES-256-CBC, but the 'cryptography' library is not available "
                "on this server. Please install it or use the fallback cipher."
            )
            
        cipher = Cipher(algorithms.AES(key), modes.CBC(iv_or_nonce), backend=default_backend())
        decryptor = cipher.decryptor()
        padded_plaintext = decryptor.update(ciphertext) + decryptor.finalize()
        
        # PKCS7 Unpadding
        pad_len = padded_plaintext[-1]
        if pad_len < 1 or pad_len > 16:
            raise ValueError("Decryption failed: invalid padding (check your password).")
        for i in range(len(padded_plaintext) - pad_len, len(padded_plaintext)):
            if padded_plaintext[i] != pad_len:
                raise ValueError("Decryption failed: invalid padding (check your password).")
                
        plaintext = padded_plaintext[:-pad_len]
        
    elif mode == 2:
        # Mode 2: SHA256-CTR (Pure Python)
        plaintext = _crypt_sha256_ctr(ciphertext, key, iv_or_nonce)
        
    else:
        raise ValueError("Invalid encryption mode in file header.")

    # Check for our verification signature
    if not plaintext.startswith(b'VERI'):
        raise ValueError("Decryption failed. Incorrect password.")

    return plaintext[4:]
