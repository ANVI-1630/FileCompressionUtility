from flask import Flask, render_template, request, jsonify, send_from_directory
import os
import uuid
from compressio import compress_file
from decompression import decompress_file
from llm_advisor import get_ai_recommendation

app = Flask(__name__)

# Directory setup
UPLOAD_FOLDER = os.path.join(os.getcwd(), "uploads")
COMPRESSED_FOLDER = os.path.join(os.getcwd(), "compressed")
DECOMPRESSED_FOLDER = os.path.join(os.getcwd(), "decompressed")

for folder in [UPLOAD_FOLDER, COMPRESSED_FOLDER, DECOMPRESSED_FOLDER]:
    os.makedirs(folder, exist_ok=True)

@app.route("/")
def home():
    return render_template("index.html")

@app.route("/analyze", methods=["POST"])
def analyze():
    if "file" not in request.files:
        return jsonify({"error": "No file uploaded"}), 400

    file = request.files["file"]
    if file.filename == "":
        return jsonify({"error": "No selected file"}), 400

    # Save to upload folder temporarily
    unique_id = str(uuid.uuid4())[:8]
    temp_filename = f"{unique_id}_{file.filename}"
    filepath = os.path.join(UPLOAD_FOLDER, temp_filename)
    file.save(filepath)

    file_size = os.path.getsize(filepath)

    # Read preview (up to 2KB)
    content_preview = ""
    try:
        with open(filepath, "r", encoding="utf-8", errors="ignore") as f:
            content_preview = f.read(2048)
    except Exception:
        content_preview = "[Binary file or unreadable encoding]"

    # If it is empty or can't read preview, show fallback preview text
    if not content_preview:
        content_preview = "[Empty or non-text content]"

    # Call AI Advisor
    recommendation = get_ai_recommendation(file.filename, file_size, content_preview)
    
    # Return recommendations and size details
    recommendation["filename"] = file.filename
    recommendation["size_bytes"] = file_size
    recommendation["temp_filename"] = temp_filename # send back so we don't have to re-upload for compression

    return jsonify(recommendation)

@app.route("/compress", methods=["POST"])
def compress():
    # Can compress using the temp file sent back, or a fresh upload
    algorithm = request.form.get("algorithm", "deflate")
    level = int(request.form.get("level", 5))
    password = request.form.get("password", "").strip()
    if password == "":
        password = None

    temp_filename = request.form.get("temp_filename", "")
    
    if temp_filename:
        # Check if the temp file exists
        filepath = os.path.join(UPLOAD_FOLDER, temp_filename)
        if not os.path.exists(filepath):
            return jsonify({"error": "File session expired. Please re-upload."}), 400
        original_filename = temp_filename.split("_", 1)[1]
    else:
        # Fresh upload
        if "file" not in request.files:
            return jsonify({"error": "No file uploaded"}), 400
        file = request.files["file"]
        if file.filename == "":
            return jsonify({"error": "No selected file"}), 400
        unique_id = str(uuid.uuid4())[:8]
        temp_filename = f"{unique_id}_{file.filename}"
        filepath = os.path.join(UPLOAD_FOLDER, temp_filename)
        file.save(filepath)
        original_filename = file.filename

    compressed_filename = f"{original_filename}.aicp"
    compressed_path = os.path.join(COMPRESSED_FOLDER, compressed_filename)

    try:
        stats = compress_file(filepath, compressed_path, algorithm, level, password)
        stats["download_url"] = f"/download/compressed/{compressed_filename}"
        stats["filename"] = compressed_filename
        return jsonify(stats)
    except Exception as e:
        return jsonify({"error": f"Compression failed: {str(e)}"}), 500

@app.route("/decompress", methods=["POST"])
def decompress():
    password = request.form.get("password", "").strip()
    if password == "":
        password = None

    if "file" not in request.files:
        return jsonify({"error": "No file uploaded"}), 400

    file = request.files["file"]
    if file.filename == "":
        return jsonify({"error": "No selected file"}), 400

    # Save the compressed file to uploads
    unique_id = str(uuid.uuid4())[:8]
    temp_filename = f"{unique_id}_{file.filename}"
    filepath = os.path.join(UPLOAD_FOLDER, temp_filename)
    file.save(filepath)

    # Decompressed name calculation (strip '.aicp' if present)
    original_name = file.filename
    if original_name.endswith(".aicp"):
        decompressed_name = original_name[:-5]
    else:
        decompressed_name = f"decompressed_{original_name}"

    decompressed_path = os.path.join(DECOMPRESSED_FOLDER, decompressed_name)

    try:
        stats = decompress_file(filepath, decompressed_path, password)
        stats["download_url"] = f"/download/decompressed/{decompressed_name}"
        stats["filename"] = decompressed_name
        return jsonify(stats)
    except Exception as e:
        return jsonify({"error": f"Decompression failed: {str(e)}"}), 500

@app.route("/download/<folder_type>/<filename>")
def download(folder_type, filename):
    if folder_type == "compressed":
        directory = COMPRESSED_FOLDER
    elif folder_type == "decompressed":
        directory = DECOMPRESSED_FOLDER
    else:
        return "Invalid download request", 400
        
    return send_from_directory(directory, filename, as_attachment=True)

if __name__ == "__main__":
    app.run(debug=True, port=5000)