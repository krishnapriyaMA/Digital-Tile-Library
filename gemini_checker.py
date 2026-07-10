"""
gemini_checker.py
Uses Gemini 1.5 Flash to do a detailed visual comparison
of two tile images — called only for borderline similarity scores.
"""

import os
import base64
import json
from PIL import Image
import io
import requests

GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "")
GEMINI_URL     = (
    "https://generativelanguage.googleapis.com/v1beta/models/"
    "gemini-2.5-flash"
)


def image_to_base64(image: Image.Image) -> str:
    """Convert PIL image to base64 string."""
    buffer = io.BytesIO()
    image.save(buffer, format="JPEG", quality=90)
    return base64.b64encode(buffer.getvalue()).decode("utf-8")


def check_tile_similarity(
    image_a: Image.Image,
    image_b: Image.Image,
    name_a: str = "Tile A",
    name_b: str = "Tile B",
) -> dict:
    """
    Send two tile images to Gemini and ask for a detailed comparison.

    Returns:
        {
            "same_series":   True/False,
            "confidence":    "high" / "medium" / "low",
            "reason":        "explanation string",
            "grain_match":   True/False,
            "pattern_match": True/False,
            "color_match":   True/False,
        }
    """
    if not GEMINI_API_KEY:
        raise ValueError(
            "GEMINI_API_KEY not set. Run: set GEMINI_API_KEY=your_key"
        )

    img_a_b64 = image_to_base64(image_a)
    img_b_b64 = image_to_base64(image_b)

    prompt = f"""You are a tile expert comparing two ceramic/porcelain tile images.

Tile A: {name_a}
Tile B: {name_b}

Compare these two tiles and determine if they belong to the same tile series/collection (same design, possibly different colorway or size).

Analyse specifically:
1. GRAIN: Are the grain size, grain density, and grain distribution similar?
2. PATTERN: Do they share the same surface pattern and texture structure?
3. COLOR: Are they the same color, or just different colorways of the same design?
4. OVERALL: Do these tiles look like they come from the same product family?

Respond ONLY with a JSON object, no explanation outside it:
{{
  "same_series": true or false,
  "confidence": "high" or "medium" or "low",
  "reason": "one sentence explanation",
  "grain_match": true or false,
  "pattern_match": true or false,
  "color_match": true or false
}}"""

    payload = {
        "contents": [
            {
                "parts": [
                    {"text": prompt},
                    {
                        "inline_data": {
                            "mime_type": "image/jpeg",
                            "data": img_a_b64,
                        }
                    },
                    {
                        "inline_data": {
                            "mime_type": "image/jpeg",
                            "data": img_b_b64,
                        }
                    },
                ]
            }
        ],
        "generationConfig": {
            "temperature": 0.1,   # low temp = consistent answers
            "maxOutputTokens": 200,
        },
    }

    response = requests.post(
        f"{GEMINI_URL}?key={GEMINI_API_KEY}",
        json=payload,
        timeout=30,
    )

    if response.status_code != 200:
        raise RuntimeError(
            f"Gemini API error {response.status_code}: {response.text}"
        )

    raw = response.json()
    text = raw["candidates"][0]["content"]["parts"][0]["text"]

    # Strip markdown code fences if present
    text = text.strip().strip("```json").strip("```").strip()

    try:
        return json.loads(text)
    except json.JSONDecodeError:
        # Fallback if Gemini didn't return clean JSON
        return {
            "same_series":   None,
            "confidence":    "low",
            "reason":        text,
            "grain_match":   None,
            "pattern_match": None,
            "color_match":   None,
        }