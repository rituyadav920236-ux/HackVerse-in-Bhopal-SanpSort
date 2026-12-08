from flask import Flask, jsonify, render_template, request
from services.gemini_service import analyze_waste

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 5 * 1024 * 1024  # 5 MB limit

ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "webp"}


def is_allowed_file(filename: str) -> bool:
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS


@app.route("/")
def home():
    return render_template("index.html")


@app.route("/api/analyze", methods=["POST"])
def analyze():
    note = request.form.get("note", "")
    uploaded_file = request.files.get("image")
    image_bytes = None

    if uploaded_file and uploaded_file.filename:
        if not is_allowed_file(uploaded_file.filename):
            return jsonify({"error": "Only PNG, JPG, JPEG, or WEBP images are allowed."}), 400
        image_bytes = uploaded_file.read()

    if not image_bytes and not note.strip():
        return jsonify({"error": "Please upload an image or type an item description."}), 400

    result = analyze_waste(image_bytes=image_bytes, note=note)
    return jsonify(result), 200


@app.errorhandler(413)
def file_too_large(_err):
    return jsonify({"error": "Image size must be under 5 MB."}), 413


if __name__ == "__main__":
    app.run(debug=True, port=5000)