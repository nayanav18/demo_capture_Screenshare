from flask import Flask, request, jsonify, send_file
from flask_cors import CORS
import base64

# ✅ GEMINI
from google import genai
from google.genai import types

app = Flask(__name__)
CORS(app)

# ✅ CONFIG
PROJECT_ID = "vf-grp-gbissdbx-dev-1"
LOCATION = "europe-west1"
MODEL = "gemini-2.5-pro"

# ✅ CLIENT
client = genai.Client(
    vertexai=True,
    project=PROJECT_ID,
    location=LOCATION,
)

# -----------------------------
# MAIN PROMPT (SMART AGENT)
# -----------------------------
PROMPT = """
You are a Senior Business Consultant and Qlik Expert.

Analyze the provided input.

The input can be:
1. Qlik Dashboard Screenshot
2. Qlik Script
3. Set Analysis Expression
4. KPI / Master Measure

First identify the input type.

--------------------------------

IF INPUT IS SCREENSHOT:
- DO NOT describe visuals

EXECUTIVE SUMMARY:
- Business performance

KPI & MASTER MEASURES:
- KPIs and meaning

KEY FINDINGS:
- What is happening

TREND ANALYSIS:
- Patterns

BUSINESS INSIGHTS:
- Meaning

RISKS:
- Problems

OPPORTUNITIES:
- Growth

RECOMMENDATIONS:
- Actions

--------------------------------

IF INPUT IS SCRIPT / SET ANALYSIS:

PURPOSE:
- What it does

LOGIC BREAKDOWN:
- Step-by-step explanation

BUSINESS MEANING:
- Why it matters

FILTER LOGIC:
- Filters used

OUTPUT:
- Final meaning

ISSUES:
- Risks or errors

IMPROVEMENTS:
- Better version

--------------------------------

RULES:
- Simple English
- Bullet points only
- No paragraphs
"""

# -----------------------------
# HOME
# -----------------------------
@app.route('/')
def index():
    return send_file('frontend.html')


# -----------------------------
# ANALYZE IMAGE
# -----------------------------
def analyze_image(image_bytes):

    response = client.models.generate_content(
        model=MODEL,
        contents=[
            PROMPT,
            types.Part.from_bytes(data=image_bytes, mime_type="image/png")
        ],
    )

    return response.text


# -----------------------------
# ANALYZE TEXT (SCRIPT / KPI)
# -----------------------------
def analyze_text(text):

    response = client.models.generate_content(
        model=MODEL,
        contents=PROMPT + "\n\nINPUT:\n" + text,
        config=types.GenerateContentConfig(
            temperature=0.2,
            max_output_tokens=4000,
        ),
    )

    return response.text


# -----------------------------
# MAIN API
# -----------------------------
@app.route('/upload', methods=['POST'])
def upload():

    data = request.json

    all_results = []

    # ✅ CASE 1: MULTIPLE IMAGES
    if "images" in data:

        for i, img in enumerate(data["images"]):

            image_data = base64.b64decode(img.split(",")[1])

            # save optional
            with open(f"screenshot_{i}.png", "wb") as f:
                f.write(image_data)

            result = analyze_image(image_data)

            all_results.append(f"--- Screenshot {i+1} ---\n{result}")

    # ✅ CASE 2: SINGLE IMAGE
    elif "image" in data:

        image_data = base64.b64decode(data["image"].split(",")[1])

        with open("screenshot.png", "wb") as f:
            f.write(image_data)

        result = analyze_image(image_data)
        all_results.append(result)

    # ✅ CASE 3: TEXT INPUT (SCRIPT / SET ANALYSIS)
    elif "text" in data:

        result = analyze_text(data["text"])
        all_results.append(result)

    else:
        return jsonify({"error": "No valid input provided"}), 400

    # ✅ FINAL COMBINED OUTPUT
    final_output = "\n\n".join(all_results)

    return jsonify({
        "insights": final_output
    })


# -----------------------------
# RUN
# -----------------------------
if __name__ == '__main__':
    app.run(host='0.0.0.0', port=8800, debug=True)