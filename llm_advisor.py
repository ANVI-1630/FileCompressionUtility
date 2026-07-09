import os
import json
import urllib.request
import urllib.error

def get_api_key():
    # 1. Check environment variable
    key = os.environ.get("GEMINI_API_KEY")
    if key:
        return key
    # 2. Check local .env file
    if os.path.exists(".env"):
        try:
            with open(".env", "r", encoding="utf-8") as f:
                for line in f:
                    if line.strip().startswith("GEMINI_API_KEY="):
                        return line.strip().split("=", 1)[1].strip().strip('"').strip("'")
        except Exception:
            pass
    return None

def analyze_file_heuristics(filename: str, size: int, content_preview: str) -> dict:
    ext = os.path.splitext(filename)[1].lower().strip(".")
    
    # Heuristics based on extensions
    text_exts = {'txt', 'csv', 'json', 'xml', 'html', 'css', 'js', 'py', 'md', 'log', 'ini', 'yaml', 'yml'}
    compressed_exts = {'zip', 'tar', 'gz', 'rar', '7z', 'png', 'jpg', 'jpeg', 'mp3', 'mp4', 'pdf', 'gif'}
    binary_exts = {'exe', 'dll', 'bin', 'o', 'class', 'db', 'sqlite', 'dat'}
    
    is_sensitive = any(kw in filename.lower() for kw in ['pass', 'secret', 'key', 'auth', 'user', 'db', 'private', 'personal', 'cv', 'resume'])

    if ext in text_exts:
        recommended = "deflate"
        ratio = 65
        security = "Enable Encryption (contains readable text payload)" if is_sensitive else "Encryption Optional"
        suggestion = (
            "This file is a text-based format. Text files contain high character redundancy "
            "and repeating word sequences. Deflate is recommended as it combines LZW-style matching (LZ77) "
            "with Huffman prefix coding, yielding the highest compression ratio."
        )
        file_type = ext.upper()
    elif ext in compressed_exts:
        recommended = "deflate"
        ratio = 2
        security = "Enable Encryption (secure pre-compressed data)" if is_sensitive else "Encryption Optional"
        suggestion = (
            f"This file is a {ext.upper()} format which is already compressed. Re-compressing pre-compressed "
            "data yields minimal to no savings (often < 5%) and may increase file size slightly. "
            "Deflate is recommended with Low compression level to minimize CPU cycles."
        )
        file_type = ext.upper()
    elif ext in binary_exts:
        recommended = "lzw" if size < 100000 else "deflate"
        ratio = 35
        security = "Enable Encryption (protect executable/database contents)"
        suggestion = (
            "This is a binary file. Binary file formats contain structured headers and repeated byte sequences. "
            "Deflate provides the best general compression, while LZW is highly efficient for smaller binary structures."
        )
        file_type = "Binary (" + ext.upper() + ")"
    else:
        # Default heuristics
        recommended = "deflate"
        ratio = 30
        security = "Enable Encryption" if is_sensitive else "Encryption Optional"
        suggestion = (
            "Standard compression settings applied. Deflate offers the best speed-to-ratio tradeoff "
            "for general unstructured files."
        )
        file_type = ext.upper() if ext else "Unknown"

    return {
        "recommended_algorithm": recommended,
        "expected_compression_ratio": ratio,
        "file_type": file_type,
        "security_recommendation": security,
        "ai_suggestion": suggestion + " (Fallback Heuristics Engine)"
    }

def get_ai_recommendation(filename: str, size: int, content_preview: str) -> dict:
    """
    Get file compression advice from Gemini LLM.
    If API key is missing or request fails, falls back to a rules-based heuristic engine.
    """
    api_key = get_api_key()
    if not api_key:
        return analyze_file_heuristics(filename, size, content_preview)

    # Prompt design to get strict JSON
    prompt = f"""
Analyze the following file to recommend the best compression settings:
- File Name: {filename}
- File Size: {size} bytes
- First 1KB Preview: {content_preview}

Choose from these three algorithms:
1. Huffman Coding (excellent for general statistics but slow on large files)
2. LZW Compression (great for highly repetitive data and binary structures)
3. Deflate (fast, industry-standard, best general-purpose compression)

Provide your response in raw JSON format matching this schema (do not wrap in markdown blocks, just return the JSON object):
{{
  "recommended_algorithm": "huffman" | "lzw" | "deflate",
  "expected_compression_ratio": <integer representing estimated percentage of space saved, e.g. 60>,
  "file_type": "<inferred file type, e.g. CSV, Text, Binary, Image>",
  "security_recommendation": "<suggest whether to encrypt and why>",
  "ai_suggestion": "<1-2 sentence explanation of why the recommended algorithm fits the file's properties>"
}}
"""

    url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent?key={api_key}"
    payload = {
        "contents": [{
            "parts": [{"text": prompt}]
        }],
        "generationConfig": {
            "responseMimeType": "application/json"
        }
    }

    try:
        req = urllib.request.Request(
            url,
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST"
        )
        with urllib.request.urlopen(req, timeout=10) as response:
            res_data = response.read().decode("utf-8")
            res_json = json.loads(res_data)
            
            # Extract text response from Gemini API structure
            text_response = res_json['candidates'][0]['content']['parts'][0]['text']
            
            # Parse the inner JSON response
            return json.loads(text_response.strip())
    except Exception as e:
        # Fall back to heuristics if API call fails
        heuristics = analyze_file_heuristics(filename, size, content_preview)
        heuristics["ai_suggestion"] += f" (LLM query failed: {str(e)})"
        return heuristics
