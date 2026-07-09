import unittest
import os
import tempfile
import random
from algorithm import huffman, lzw
import encryption
import compressio
import decompression

class TestCompressionAlgorithms(unittest.TestCase):
    def test_huffman_basic(self):
        cases = [
            b"",
            b"a",
            b"aaaaa",
            b"hello world",
            b"the quick brown fox jumps over the lazy dog",
            bytes(range(256)), # all byte values
            bytes(random.choices(range(256), k=1000)) # random bytes
        ]
        for case in cases:
            comp = huffman.compress(case)
            decomp = huffman.decompress(comp)
            self.assertEqual(decomp, case, f"Huffman failed for: {case[:50]}")

    def test_lzw_basic(self):
        cases = [
            b"",
            b"a",
            b"aaaaa",
            b"hello world",
            b"the quick brown fox jumps over the lazy dog",
            bytes(range(256)),
            bytes(random.choices(range(256), k=1000))
        ]
        for case in cases:
            comp = lzw.compress(case)
            decomp = lzw.decompress(comp)
            self.assertEqual(decomp, case, f"LZW failed for: {case[:50]}")

    def test_lzw_reset(self):
        # LZW resets when it reaches 65536 entries.
        # Let's create a large stream of repeating and non-repeating data to trigger dictionary reset
        # Since we initialized with 256 entries, we need 65536 - 256 = 65280 new codes.
        # Let's construct a data sequence that generates many new entries.
        # For simplicity, we can just use 150,000 bytes of repetitive patterns.
        large_data = bytearray()
        for i in range(80000):
            large_data.extend(struct_pack_hack := bytes([i % 256, (i + 1) % 256]))
        large_bytes = bytes(large_data)
        
        comp = lzw.compress(large_bytes)
        decomp = lzw.decompress(comp)
        self.assertEqual(decomp, large_bytes, "LZW failed on large data dict reset")

class TestEncryption(unittest.TestCase):
    def test_pure_python_ctr(self):
        # Force HAS_CRYPTOGRAPHY to False to test fallback stream cipher
        original_has_crypto = encryption.HAS_CRYPTOGRAPHY
        encryption.HAS_CRYPTOGRAPHY = False
        try:
            password = "supersecretpassword123"
            data = b"Hello secret agents, this is top secret text!"
            enc = encryption.encrypt_data(data, password)
            self.assertEqual(enc[0], 2) # Should be mode 2 (CTR fallback)
            
            dec = encryption.decrypt_data(enc, password)
            self.assertEqual(dec, data)
            
            # Test wrong password
            with self.assertRaises(Exception):
                encryption.decrypt_data(enc, "wrongpassword")
        finally:
            encryption.HAS_CRYPTOGRAPHY = original_has_crypto

    def test_aes_cryptography(self):
        if encryption.HAS_CRYPTOGRAPHY:
            password = "secure_password"
            data = b"Some private text to encrypt with AES-256-CBC"
            enc = encryption.encrypt_data(data, password)
            self.assertEqual(enc[0], 1) # Mode 1
            
            dec = encryption.decrypt_data(enc, password)
            self.assertEqual(dec, data)
            
            with self.assertRaises(Exception):
                encryption.decrypt_data(enc, "wrongpassword")

class TestOrchestrators(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.input_file = os.path.join(self.temp_dir.name, "input.txt")
        self.compressed_file = os.path.join(self.temp_dir.name, "output.aicp")
        self.decompressed_file = os.path.join(self.temp_dir.name, "decompressed.txt")
        
        self.test_data = b"Lorem ipsum dolor sit amet, consectetur adipiscing elit. " * 50
        with open(self.input_file, "wb") as f:
            f.write(self.test_data)

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_pipeline_huffman(self):
        # Huffman unencrypted
        res = compressio.compress_file(self.input_file, self.compressed_file, "huffman")
        self.assertEqual(res["algorithm"], "huffman")
        self.assertFalse(res["encrypted"])
        
        decompression.decompress_file(self.compressed_file, self.decompressed_file)
        with open(self.decompressed_file, "rb") as f:
            self.assertEqual(f.read(), self.test_data)

    def test_pipeline_lzw_encrypted(self):
        # LZW encrypted
        password = "lzwpassword"
        res = compressio.compress_file(self.input_file, self.compressed_file, "lzw", password=password)
        self.assertEqual(res["algorithm"], "lzw")
        self.assertTrue(res["encrypted"])
        
        # Try decompressing without password (should fail)
        with self.assertRaises(ValueError):
            decompression.decompress_file(self.compressed_file, self.decompressed_file)
            
        # Decompress with correct password
        decompression.decompress_file(self.compressed_file, self.decompressed_file, password=password)
        with open(self.decompressed_file, "rb") as f:
            self.assertEqual(f.read(), self.test_data)

    def test_pipeline_deflate_levels(self):
        # Deflate levels 1, 5, 9
        for lvl in [1, 5, 9]:
            res = compressio.compress_file(self.input_file, self.compressed_file, "deflate", level=lvl)
            self.assertEqual(res["algorithm"], "deflate")
            
            decompression.decompress_file(self.compressed_file, self.decompressed_file)
            with open(self.decompressed_file, "rb") as f:
                self.assertEqual(f.read(), self.test_data)

if __name__ == "__main__":
    unittest.main()
