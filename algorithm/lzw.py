import struct

def compress(data: bytes) -> bytes:
    if not data:
        return b""

    # Initialize dictionary
    dictionary = {bytes([i]): i for i in range(256)}
    next_code = 256
    
    w = b""
    result_codes = []
    
    for byte in data:
        c = bytes([byte])
        wc = w + c
        if wc in dictionary:
            w = wc
        else:
            result_codes.append(dictionary[w])
            
            # Add to dictionary if not full
            if next_code < 65536:
                dictionary[wc] = next_code
                next_code += 1
            else:
                # Reset dictionary when full (65536 codes max for 16-bit)
                dictionary = {bytes([i]): i for i in range(256)}
                next_code = 256
                
            w = c
            
    if w:
        result_codes.append(dictionary[w])

    # Pack 16-bit codes (2 bytes each)
    output = bytearray()
    for code in result_codes:
        output.extend(struct.pack(">H", code))
        
    return bytes(output)

def decompress(data: bytes) -> bytes:
    if not data:
        return b""

    if len(data) % 2 != 0:
        raise ValueError("Invalid LZW compressed data size.")

    # Read 16-bit codes
    codes = []
    for i in range(0, len(data), 2):
        code = struct.unpack(">H", data[i:i+2])[0]
        codes.append(code)

    if not codes:
        return b""

    # Initialize dictionary
    dictionary = {i: bytes([i]) for i in range(256)}
    next_code = 256
    
    first_code = codes[0]
    if first_code not in dictionary:
        raise ValueError("Corrupted LZW data: invalid initial code.")
        
    w = dictionary[first_code]
    result = bytearray(w)
    
    for code in codes[1:]:
        if code in dictionary:
            entry = dictionary[code]
        elif code == next_code:
            entry = w + w[0:1]
        else:
            raise ValueError(f"Corrupted LZW data: invalid code {code}.")
            
        result.extend(entry)
        
        # Add to dictionary if not full
        if next_code < 65536:
            dictionary[next_code] = w + entry[0:1]
            next_code += 1
        else:
            # Reset dictionary when full to sync with compressor
            dictionary = {i: bytes([i]) for i in range(256)}
            next_code = 256
            
        w = entry
        
    return bytes(result)
