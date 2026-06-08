"""
MediVision — Flask Application
Brain Tumor Detection API + Web UI
"""

import logging
import os
import time
from flask import Flask, jsonify, render_template, request, send_file
from flask_cors import CORS
from werkzeug.utils import secure_filename

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s — %(message)s",
    datefmt="%H:%M:%S",
)
logger = logging.getLogger(__name__)

app = Flask(__name__)
CORS(app)

UPLOAD_FOLDER     = "uploads"
ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg"}
MAX_CONTENT_LENGTH = 10 * 1024 * 1024  # 10MB

app.config["UPLOAD_FOLDER"]      = UPLOAD_FOLDER
app.config["MAX_CONTENT_LENGTH"] = MAX_CONTENT_LENGTH

os.makedirs(UPLOAD_FOLDER, exist_ok=True)


def allowed_file(filename: str) -> bool:
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/status")
def status():
    model_exists = os.path.exists("model/brain_tumor.h5")
    return jsonify({
        "success": True,
        "model_ready": model_exists,
        "message": "Model loaded" if model_exists else "Model file not found — upload brain_tumor.h5 to model/ folder",
    })


@app.route("/api/predict", methods=["POST"])
def predict():
    if "image" not in request.files:
        return jsonify({"success": False, "error": "No image uploaded."}), 400

    file = request.files["image"]

    if not file.filename:
        return jsonify({"success": False, "error": "Empty filename."}), 400

    if not allowed_file(file.filename):
        return jsonify({"success": False, "error": "Only PNG, JPG, JPEG allowed."}), 400

    filename  = secure_filename(file.filename)
    save_path = os.path.join(UPLOAD_FOLDER, filename)
    file.save(save_path)

    try:
        t0 = time.time()

        from src.predict import predict as run_predict
        result = run_predict(save_path)

        elapsed = round(time.time() - t0, 2)
        result["elapsed_s"]   = elapsed
        result["image_path"]  = f"/uploads/{filename}"
        result["gradcam_url"] = "/uploads/gradcam_output.jpg"
        result["success"]     = True

        return jsonify(result)

    except Exception as e:
        logger.exception("Prediction failed: %s", e)
        return jsonify({"success": False, "error": str(e)}), 500


@app.route("/api/report", methods=["POST"])
def download_report():
    data = request.get_json(silent=True)
    if not data:
        return jsonify({"success": False, "error": "No result data provided."}), 400

    try:
        from src.report import generate_report
        image_path = data.get("image_path", "").lstrip("/")
        report_path = generate_report(data, image_path)
        return send_file(report_path, as_attachment=True, download_name="MediVision_Report.pdf")

    except Exception as e:
        logger.exception("Report generation failed: %s", e)
        return jsonify({"success": False, "error": str(e)}), 500


@app.route("/uploads/<filename>")
def uploaded_file(filename):
    return send_file(os.path.join(UPLOAD_FOLDER, filename))


if __name__ == "__main__":
    port = int(os.getenv("FLASK_PORT", 7860))
    host = os.getenv("FLASK_HOST", "0.0.0.0")
    logger.info("MediVision starting on http://localhost:%d", port)
    app.run(host=host, port=port, debug=False)
