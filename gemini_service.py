import json
import os
from io import BytesIO
from dotenv import load_dotenv
from google import genai
from google.genai import types
from PIL import Image

load_dotenv()

SYSTEM_INSTRUCTION = """
You are SnapSort, a practical waste classification and eco-disposal assistant for India.
Analyze the user's uploaded item image and/or text note.
Return ONLY valid JSON matching this exact structure:
{
  "item_name": "short name of the item",
  "category": "Recyclable | Compostable | E-Waste | Hazardous/Medical | General/Residual",
  "risk_level": "Low | Medium | High",
  "summary": "1-2 clear sentences explaining how to handle it",
  "disposal_steps": ["step 1", "step 2", "step 3"],
  "eco_tip": "one practical reuse or waste-reduction tip"
}
Do not wrap output in markdown fences.
"""


def _fallback_response(item_hint: str, reason: str) -> dict:
    return {
        "item_name": item_hint or "Unverified Item",
        "category": "General/Residual",
        "risk_level": "Medium",
        "summary": f"Could not complete full AI analysis right now ({reason}). Keep the item separated and check local collection rules.",
        "disposal_steps": [
            "Keep dry and wet waste separate before disposal.",
            "Do not burn plastics, batteries, or electronic parts.",
            "Hand over to authorized local waste collectors or e-waste drop points."
        ],
        "eco_tip": "Try to reuse or refill items before discarding them."
    }


def analyze_waste(image_bytes: bytes | None, note: str = "") -> dict:
    clean_note = (note or "").strip()[:300]
    api_key = os.getenv("GEMINI_API_KEY", "").strip()

    if not api_key:
        return _fallback_response(clean_note, "GEMINI_API_KEY missing in .env")

    if not image_bytes and not clean_note:
        return _fallback_response("Empty Input", "Please upload an image or enter an item description")

    try:
        client = genai.Client(api_key=api_key)
        contents = []

        if image_bytes:
            img = Image.open(BytesIO(image_bytes))
            img.verify()
            img = Image.open(BytesIO(image_bytes))
            contents.append(img)

        prompt_text = f"Item note from user: {clean_note if clean_note else 'None provided'}"
        contents.append(prompt_text)

        response = client.models.generate_content(
            model="gemini-3.5-flash",
            contents=contents,
            config=types.GenerateContentConfig(
                system_instruction=SYSTEM_INSTRUCTION,
                response_mime_type="application/json",
                temperature=0.2,
            ),
        )

        raw_text = (response.text or "").strip()
        data = json.loads(raw_text)

        return {
            "item_name": str(data.get("item_name") or clean_note or "Identified Item"),
            "category": str(data.get("category") or "General/Residual"),
            "risk_level": str(data.get("risk_level") or "Medium"),
            "summary": str(data.get("summary") or "Follow safe local waste sorting guidelines."),
            "disposal_steps": list(data.get("disposal_steps") or ["Dispose responsibly via local waste collection."]),
            "eco_tip": str(data.get("eco_tip") or "Reduce single-use waste whenever possible."),
        }
    except Exception as exc:
        return _fallback_response(clean_note, str(exc)[:100])