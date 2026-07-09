import heapq
import struct

class HuffmanNode:
    def __init__(self, char, freq):
        self.char = char
        self.freq = freq
        self.left = None
        self.right = None

    # Implement comparisons for priority queue
    def __lt__(self, other):
        return self.freq < other.freq

def build_tree(frequencies):
    heap = []
    for char, freq in frequencies.items():
        node = HuffmanNode(char, freq)
        heapq.heappush(heap, node)

    if not heap:
        return None

    while len(heap) > 1:
        node1 = heapq.heappop(heap)
        node2 = heapq.heappop(heap)
        merged = HuffmanNode(None, node1.freq + node2.freq)
        merged.left = node1
        merged.right = node2
        heapq.heappush(heap, merged)

    return heap[0]

def generate_codes(root, current_code, codes):
    if root is None:
        return

    if root.char is not None:
        codes[root.char] = current_code
        return

    generate_codes(root.left, current_code + "0", codes)
    generate_codes(root.right, current_code + "1", codes)

def compress(data: bytes) -> bytes:
    if not data:
        return b""

    # Calculate frequencies
    frequencies = {}
    for byte in data:
        frequencies[byte] = frequencies.get(byte, 0) + 1

    # Special case: only one unique byte
    if len(frequencies) == 1:
        byte = list(frequencies.keys())[0]
        count = frequencies[byte]
        # Header: original_len (4 bytes), table_size (2 bytes) = 1, byte (1 byte), freq (4 bytes)
        # Payload: empty (since it's just the same byte repeated)
        header = struct.pack(">IHBI", count, 1, byte, count)
        return header

    # Build Huffman Tree
    root = build_tree(frequencies)
    
    # Generate codes
    codes = {}
    generate_codes(root, "", codes)

    # Encode data to bitstring
    bit_list = []
    for byte in data:
        bit_list.append(codes[byte])
    bitstring = "".join(bit_list)

    # Pack bits into bytes
    packed_bytes = bytearray()
    for i in range(0, len(bitstring), 8):
        byte_str = bitstring[i:i+8]
        if len(byte_str) < 8:
            byte_str = byte_str.ljust(8, '0')  # Pad with zeros
        packed_bytes.append(int(byte_str, 2))

    # Construct file structure:
    # 4 bytes: original data length (big-endian)
    # 2 bytes: number of frequency table entries (big-endian)
    # For each entry:
    #   1 byte: character symbol
    #   4 bytes: frequency (big-endian)
    # Followed by the packed bitstream
    header = struct.pack(">IH", len(data), len(frequencies))
    for char, freq in frequencies.items():
        header += struct.pack(">BI", char, freq)

    return bytes(header) + bytes(packed_bytes)

def decompress(data: bytes) -> bytes:
    if not data:
        return b""

    if len(data) < 6:
        raise ValueError("Invalid compressed data header.")

    # Read original length and frequency table size
    original_len, table_size = struct.unpack(">IH", data[:6])
    
    offset = 6
    frequencies = {}
    for _ in range(table_size):
        if offset + 5 > len(data):
            raise ValueError("Corrupt Huffman file header.")
        char, freq = struct.unpack(">BI", data[offset:offset+5])
        frequencies[char] = freq
        offset += 5

    # Special case: only one unique byte
    if len(frequencies) == 1:
        byte = list(frequencies.keys())[0]
        return bytes([byte]) * original_len

    # Rebuild tree
    root = build_tree(frequencies)
    if root is None:
        return b""

    # Read the bits from the remaining data
    bit_list = []
    for byte in data[offset:]:
        bits = bin(byte)[2:].zfill(8)
        bit_list.append(bits)
    bitstring = "".join(bit_list)

    # Traverse tree to reconstruct original data
    output = bytearray()
    curr = root
    bytes_decoded = 0
    
    for bit in bitstring:
        if bytes_decoded >= original_len:
            break
            
        if bit == '0':
            curr = curr.left
        else:
            curr = curr.right

        if curr.char is not None:
            output.append(curr.char)
            bytes_decoded += 1
            curr = root

    return bytes(output)
