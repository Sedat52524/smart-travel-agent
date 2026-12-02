from datetime import datetime
import os
import boto3
from dotenv import load_dotenv
from flask import Flask, render_template, request
from google import genai
from google.genai import types
import markdown

load_dotenv()

app = Flask(__name__)

api_key = os.getenv("GEMINI_API_KEY")
s3_bucket = os.getenv("S3_BUCKET_NAME")

client = (
    genai.Client(
        api_key=api_key, http_options=types.HttpOptions(api_version="v1beta")
    )
    if api_key
    else None
)

# Snabb in-memory cache för identiska sökningar
RESPONSE_CACHE = {}


def save_plan_to_s3(destination, days, content_text):
  """Sparar reseplanen i AWS S3 och returnerar en tillfällig nedladdningslänk."""
  if not s3_bucket:
    return None
  try:
    s3_client = boto3.client("s3")
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    safe_dest = "".join(c if c.isalnum() else "_" for c in destination).lower()
    filename = f"itineraries/{safe_dest}_{days}days_{timestamp}.md"

    s3_client.put_object(
        Bucket=s3_bucket,
        Key=filename,
        Body=content_text.encode("utf-8"),
        ContentType="text/markdown; charset=utf-8",
        ContentDisposition=f'attachment; filename="{safe_dest}_travel_plan.md"',
    )

    download_url = s3_client.generate_presigned_url(
        "get_object",
        Params={"Bucket": s3_bucket, "Key": filename},
        ExpiresIn=3600,
    )
    return download_url
  except Exception as e:
    print(f"S3 upload skipped/failed: {e}")
    return None


def parse_sections_to_html(raw_markdown):
  """Delar upp AI-svaret i tre separata HTML-kort för snyggare visning."""
  sections = []
  parts = raw_markdown.split("### ")
  for part in parts:
    part = part.strip()
    if not part:
      continue
    lines = part.split("\n", 1)
    title = lines[0].strip()
    body_md = lines[1].strip() if len(lines) > 1 else ""
    body_html = markdown.markdown(body_md)
    sections.append({"title": title, "html": body_html})
  return sections


@app.route("/", methods=["GET", "POST"])
def index():
  sections = None
  raw_text = None
  error_message = None
  download_url = None
  from_cache = False

  form_data = {
      "destination": "Prague",
      "days": "3",
      "season": "Autumn / November",
      "luggage": "Carry-on backpack only (minimalist)",
      "budget": "Mid-range (balanced value & comfort)",
      "companions": "Solo Traveler",
      "children": "No children",
      "interests": "History, local food, walking tours",
  }

  if request.method == "POST":
    form_data["destination"] = request.form.get("destination", "").strip()
    form_data["days"] = request.form.get("days", "3").strip()
    form_data["season"] = request.form.get("season", "").strip()
    form_data["luggage"] = request.form.get("luggage", "").strip()
    form_data["budget"] = request.form.get("budget", "").strip()
    form_data["companions"] = request.form.get("companions", "").strip()
    form_data["children"] = request.form.get("children", "").strip()
    form_data["interests"] = request.form.get("interests", "").strip()

    if not form_data["destination"]:
      error_message = "Please enter a destination."
    elif not client:
      error_message = (
          "API key is missing. Check your .env file on the server."
      )
    else:
      cache_key = (
          form_data["destination"].lower(),
          form_data["days"],
          form_data["season"].lower(),
          form_data["luggage"],
          form_data["budget"],
          form_data["companions"],
          form_data["children"],
          form_data["interests"].lower(),
      )

      if cache_key in RESPONSE_CACHE:
        raw_text = RESPONSE_CACHE[cache_key]
        from_cache = True
        sections = parse_sections_to_html(raw_text)
        download_url = save_plan_to_s3(
            form_data["destination"], form_data["days"], raw_text
        )
      else:
        try:
          prompt = f"""
                    You are an expert travel planner and minimalist packing specialist.
                    Create a concise, practical travel plan in English based on these details:
                    - Destination: {form_data['destination']}
                    - Duration: {form_data['days']} days
                    - Season/Month: {form_data['season']}
                    - Luggage constraint: {form_data['luggage']}
                    - Budget level: {form_data['budget']}
                    - Travel companions: {form_data['companions']}
                    - Children traveling: {form_data['children']}
                    - Interests: {form_data['interests']}

                    Keep bullet points crisp and actionable (max 15-20 words per bullet).
                    Structure the response strictly with these exact three Markdown headers:

                    ### 🗺️ 1. Day-by-Day Itinerary
                    Provide a realistic morning, afternoon, and evening plan tailored to {form_data['companions']} ({form_data['children']}) and a {form_data['budget']} budget. If children are included, prioritize engaging, kid-friendly activities and realistic walking distances.

                    ### 🎒 2. Weather & Smart Packing List
                    Include a 1-sentence weather note, then a bulleted packing list tailored strictly to the season, companions ({form_data['children']}), and luggage ({form_data['luggage']}).

                    ### 💡 3. Local Tips & Transport
                    Give 4 practical bullet points on public transport, family/child discounts if applicable, local etiquette, and saving money on a {form_data['budget']} budget.
                    """

          fast_config = types.GenerateContentConfig(
              temperature=0.7,
              thinking_config=types.ThinkingConfig(thinking_budget=0),
          )

          try:
            response = client.models.generate_content(
                model="gemini-3.0-flash",
                contents=prompt,
                config=fast_config,
            )
          except Exception:
            response = client.models.generate_content(
                model="gemini-3-flash-preview",
                contents=prompt,
                config=fast_config,
            )

          raw_text = response.text
          RESPONSE_CACHE[cache_key] = raw_text
          sections = parse_sections_to_html(raw_text)
          download_url = save_plan_to_s3(
              form_data["destination"], form_data["days"], raw_text
          )

        except Exception as e:
          error_message = (
              f"An error occurred while contacting Gemini AI: {str(e)}"
          )

  return render_template(
      "index.html",
      sections=sections,
      raw_text=raw_text,
      error=error_message,
      form_data=form_data,
      download_url=download_url,
      from_cache=from_cache,
  )


if __name__ == "__main__":
  app.run(host="0.0.0.0", port=5000, debug=True)