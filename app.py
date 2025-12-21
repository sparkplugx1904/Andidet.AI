from flask import Flask, render_template, request, send_from_directory, jsonify
import os
from ultralytics import YOLO
from werkzeug.utils import secure_filename
from PIL import Image
import pillow_heif
import base64
import io
import uuid

app = Flask(__name__)

# ===============================
# Konfigurasi Upload
# ===============================
UPLOAD_FOLDER = "images_upload"
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'webp', 'heic'}  # tambahkan heic
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER

# ===============================
# API Authentication Key
# ===============================
API_AUTH_KEY = os.environ.get("API_AUTH_KEY", "")

# ===============================
# Load Dua Model
# ===============================
models = {
    "anedet": YOLO("Anedet AI/best2.pt"),
    "diadet": YOLO("Diadet AI/best.pt")
}

medical1 = {
    "anedet" : ["Pale or white color of the conjunctiva, instead of the usual pink or reddish hue","The conjungtiva appears lighter or colorless"],
    "diadet" : ["Tongue changes color to brown, black, or yellowish","White patches or coating on the tongue that can sometimes be scraped off","The tongue surface appears dry and cracked"]
}

# ===============================
# Fungsi bantu: cek ekstensi
# ===============================
def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

# ===============================
# Fungsi bantu: konversi HEIC ke JPEG
# ===============================
def convert_heic_to_jpeg(image_data):
    """Convert HEIC image data to JPEG format"""
    try:
        heif_file = pillow_heif.read_heif(image_data)
        img = Image.frombytes(
            heif_file.mode, heif_file.size, heif_file.data, "raw"
        ).convert("RGB")
        
        # Convert to JPEG in memory
        output = io.BytesIO()
        img.save(output, format='JPEG')
        output.seek(0)
        return output
    except Exception as e:
        raise ValueError(f"Failed to convert HEIC: {e}")

# ===============================
# Fungsi bantu: decode base64 image
# ===============================
# HEIC magic byte constants
HEIC_MAGIC_BYTES_1 = b'\x00\x00\x00\x18'
HEIC_MAGIC_BYTES_2 = b'ftypheic'
HEIC_MAGIC_BYTES_3 = b'ftypheix'

def decode_base64_image(base64_string):
    """Decode base64 image string to PIL Image"""
    try:
        # Remove data:image prefix if present
        if ',' in base64_string:
            base64_string = base64_string.split(',', 1)[1]
        
        image_data = base64.b64decode(base64_string)
        
        # Check if it's a HEIC file (by checking magic bytes)
        # HEIC files have specific byte signatures at the start
        is_heic = False
        if len(image_data) >= 16:
            if image_data[:4] == HEIC_MAGIC_BYTES_1 or \
               image_data[4:12] == HEIC_MAGIC_BYTES_2 or \
               image_data[4:12] == HEIC_MAGIC_BYTES_3:
                is_heic = True
        
        if is_heic:
            # Convert HEIC to JPEG
            image_data = convert_heic_to_jpeg(io.BytesIO(image_data)).read()
        
        image = Image.open(io.BytesIO(image_data))
        return image
    except Exception as e:
        raise ValueError(f"Failed to decode image: {e}")

# ===============================
# Fungsi bantu: authenticate API request
# ===============================
def authenticate_request(request_data):
    """Validate API authentication key"""
    authkey = request_data.get('authkey', '')
    if not API_AUTH_KEY:
        return False, "API authentication not configured"
    if authkey != API_AUTH_KEY:
        return False, "Invalid authentication key"
    return True, None

# ===============================
# Fungsi bantu: process prediction results
# ===============================
def process_prediction_results(results):
    """Process YOLO prediction results and return verdict and confidence"""
    if results and results[0].boxes is not None and len(results[0].boxes) > 0:
        pred_class = results[0].names[int(results[0].boxes.cls[0])]
        confidence = float(results[0].boxes.conf[0])
        return True, pred_class, confidence
    return False, None, None

# ===============================
# Halaman Utama
# ===============================
@app.route("/", methods=["GET"])
def home():
    return render_template("index.html")

# ===============================
# Tampilkan Gambar Upload
# ===============================
@app.route("/images_upload/<filename>")
def display_image(filename):
    return send_from_directory(app.config["UPLOAD_FOLDER"], filename)

# ===============================
# Prediksi
# ===============================
@app.route("/", methods=["POST"])
def predict():
    if 'imagefile' not in request.files:
        return render_template("index.html", error="❌ No file uploaded!")

    imagefile = request.files["imagefile"]
    if imagefile.filename == "":
        return render_template("index.html", error="❌ Empty filename!")

    if not allowed_file(imagefile.filename):
        return render_template("index.html", error="❌ Unsupported file format! Use .png, .jpg, .jpeg, .webp, or .heic")

    # Pilih model dari dropdown (default anedet)
    model_choice = request.form.get("model", 0)
    if model_choice not in models:
        return render_template("index.html", error="❌ Invalid model choice!")

    # Simpan file asli
    filename = secure_filename(imagefile.filename)
    image_path = os.path.join(app.config["UPLOAD_FOLDER"], filename)
    imagefile.save(image_path)

    # Jika HEIC → convert ke JPG
    if filename.lower().endswith(".heic"):
        try:
            heif_file = pillow_heif.read_heif(image_path)
            img = Image.frombytes(
                heif_file.mode, heif_file.size, heif_file.data, "raw"
            ).convert("RGB")

            new_filename = filename.rsplit(".", 1)[0] + ".jpg"
            new_image_path = os.path.join(app.config["UPLOAD_FOLDER"], new_filename)
            img.save(new_image_path, "JPEG")

            os.remove(image_path)  # hapus HEIC asli
            filename = new_filename
            image_path = new_image_path
        except Exception as e:
            return render_template("index.html", error=f"❌ Failed to convert HEIC: {e}")

    try:
        # Prediksi
        results = models[model_choice](image_path)

        if results and results[0].boxes is not None and len(results[0].boxes) > 0:
            pred_class = results[0].names[int(results[0].boxes.cls[0])]
            percent = f"{float(results[0].boxes.conf[0]) * 100:.2f}"

            return render_template(
                "index.html",
                prediction=pred_class,
                percent=percent,
                image_file=filename,
                model_used=model_choice,
                medical=medical1[model_choice]
            )
        else:
            return render_template("index.html", error=" No object detected.", image_file=filename)

    except Exception as e:
        return render_template("index.html", error=f"❌ Error during prediction: {e}")

# ===============================
# API Endpoint: Conjunctiva Detection (Eye/Anemia)
# ===============================
@app.route("/api/conjunctiva", methods=["POST"])
def api_conjunctiva():
    """API endpoint for eye conjunctiva detection using anedet model"""
    try:
        # Parse JSON request
        if not request.is_json:
            return jsonify({"error": "Request must be JSON"}), 400
        
        data = request.get_json()
        
        # Authenticate
        is_valid, error_msg = authenticate_request(data)
        if not is_valid:
            return jsonify({"error": error_msg}), 401
        
        # Check for image
        if 'image' not in data:
            return jsonify({"error": "Missing 'image' field in request"}), 400
        
        # Decode base64 image
        try:
            image = decode_base64_image(data['image'])
        except ValueError as e:
            return jsonify({"error": str(e)}), 400
        
        # Save image temporarily for prediction with unique filename
        temp_filename = f"temp_conjunctiva_{uuid.uuid4().hex}.jpg"
        temp_path = os.path.join(app.config["UPLOAD_FOLDER"], temp_filename)
        image.save(temp_path, "JPEG")
        
        try:
            # Run prediction with anedet model
            results = models["anedet"](temp_path)
            
            # Process results
            has_detection, pred_class, confidence = process_prediction_results(results)
            if has_detection:
                return jsonify({
                    "verdict": pred_class,
                    "confidence": confidence
                }), 200
            else:
                return jsonify({"error": "No object detected"}), 400
        finally:
            # Clean up temporary file
            if os.path.exists(temp_path):
                os.remove(temp_path)
            
    except Exception as e:
        return jsonify({"error": f"Prediction error: {str(e)}"}), 500

# ===============================
# API Endpoint: Tongue Detection (Diabetes)
# ===============================
@app.route("/api/tongue", methods=["POST"])
def api_tongue():
    """API endpoint for tongue detection using diadet model"""
    try:
        # Parse JSON request
        if not request.is_json:
            return jsonify({"error": "Request must be JSON"}), 400
        
        data = request.get_json()
        
        # Authenticate
        is_valid, error_msg = authenticate_request(data)
        if not is_valid:
            return jsonify({"error": error_msg}), 401
        
        # Check for image
        if 'image' not in data:
            return jsonify({"error": "Missing 'image' field in request"}), 400
        
        # Decode base64 image
        try:
            image = decode_base64_image(data['image'])
        except ValueError as e:
            return jsonify({"error": str(e)}), 400
        
        # Save image temporarily for prediction with unique filename
        temp_filename = f"temp_tongue_{uuid.uuid4().hex}.jpg"
        temp_path = os.path.join(app.config["UPLOAD_FOLDER"], temp_filename)
        image.save(temp_path, "JPEG")
        
        try:
            # Run prediction with diadet model
            results = models["diadet"](temp_path)
            
            # Process results
            has_detection, pred_class, confidence = process_prediction_results(results)
            if has_detection:
                return jsonify({
                    "verdict": pred_class,
                    "confidence": confidence
                }), 200
            else:
                return jsonify({"error": "No object detected"}), 400
        finally:
            # Clean up temporary file
            if os.path.exists(temp_path):
                os.remove(temp_path)
            
    except Exception as e:
        return jsonify({"error": f"Prediction error: {str(e)}"}), 500

# ===============================
# Run App
# ===============================
if __name__ == "__main__":
    app.run(port=5005, debug=False)
