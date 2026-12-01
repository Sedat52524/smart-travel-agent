import os
from dotenv import load_dotenv
from flask import Flask, render_template, request
from google import genai
from google.genai import types
import markdown

load_dotenv()

app = Flask(__name__)

api_key = os.getenv("GEMINI_API_KEY")
# Tvinga klienten att använda v1beta där de nya Gemini 3-modellerna ligger
client = (
    genai.Client(
        api_key=api_key, http_options=types.HttpOptions(api_version="v1beta")
    )
    if api_key
    else None
)


@app.route("/", methods=["GET", "POST"])
def index():
  result_html = None
  error_message = None

  form_data = {
      "destination": "Prague",
      "days": "3",
      "season": "Autumn / November",
      "luggage": "Carry-on backpack only (minimalist)",
      "interests": "History, local food, walking tours",
  }

  if request.method == "POST":
    form_data["destination"] = request.form.get("destination", "").strip()
    form_data["days"] = request.form.get("days", "3").strip()
    form_data["season"] = request.form.get("season", "").strip()
    form_data["luggage"] = request.form.get("luggage", "").strip()
    form_data["interests"] = request.form.get("interests", "").strip()

    if not form_data["destination"]:
      error_message = "Please enter a destination."
    elif not client:
      error_message = (
          "API key is missing. Check your .env file on the server."
      )
    else:
      try:
        prompt = f"""
                You are an expert travel planner and minimalist packing specialist.
                Create a personalized travel plan in English based on these details:
                - Destination: {form_data['destination']}
                - Duration: {form_data['days']} days
                - Season/Month: {form_data['season']}
                - Luggage constraint: {form_data['luggage']}
                - Interests: {form_data['interests']}

                Structure the response clearly using Markdown with these exact sections:
                ### 1. Day-by-Day Itinerary
                Provide a realistic morning, afternoon, and evening plan for each day.
                
                ### 2. Weather & Smart Packing List
                Tailor the packing list strictly to the season and the luggage constraint ({form_data['luggage']}). Use bullet points.
                
                ### 3. Local Tips & Transport
                Give 3-4 practical tips on public transport, local etiquette, and saving money.
                """

        # Försök först med gemini-3.0-flash, annars fallback till gemini-3-flash-preview
        try:
          response = client.models.generate_content(
              model="gemini-3.0-flash",
              contents=prompt,
          )
        except Exception:
          response = client.models.generate_content(
              model="gemini-3-flash-preview",
              contents=prompt,
          )

        result_html = markdown.markdown(response.text)

      except Exception as e:
        error_message = f"An error occurred while contacting Gemini AI: {str(e)}"

  return render_template(
      "index.html",
      result=result_html,
      error=error_message,
      form_data=form_data,
  )


if __name__ == "__main__":
  app.run(host="0.0.0.0", port=5000, debug=True)