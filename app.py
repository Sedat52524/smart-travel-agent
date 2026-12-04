from datetime import datetime
import os
import boto3
from dotenv import load_dotenv
from flask import Flask, render_template, request
from google import genai
from google.genai import types
import markdown
import requests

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

RESPONSE_CACHE = {}

UI_TEXTS = {
    "en": {
        "lang_name": "English",
        "dir": "ltr",
        "title": "Smart Weekend Travel Agent",
        "subtitle": "AI-Powered Itinerary & Minimalist Packing Planner hosted on AWS (EC2 + S3)",
        "quick_examples": "Quick Examples:",
        "dest_label": "Destination (City/Country)",
        "days_label": "Number of Days",
        "season_label": "Season / Month",
        "bag_label": "Luggage Type",
        "budget_label": "Budget Level",
        "companions_label": "Travel Companions",
        "children_label": "Number of Children",
        "interests_label": "Interests & Preferences",
        "submit_btn": "Generate AI Travel & Packing Plan",
    },
    "sv": {
        "lang_name": "Swedish",
        "dir": "ltr",
        "title": "Smart Weekend Travel Agent",
        "subtitle": "AI-driven rese- och minimalistisk packningsplanerare på AWS (EC2 + S3)",
        "quick_examples": "Snabbval:",
        "dest_label": "Resmål (Stad/Land)",
        "days_label": "Antal dagar",
        "season_label": "Säsong / Månad",
        "bag_label": "Packningstyp",
        "budget_label": "Budgetnivå",
        "companions_label": "Resesällskap",
        "children_label": "Antal barn",
        "interests_label": "Intressen & önskemål",
        "submit_btn": "Generera AI-rese- & packplan",
    },
    "tr": {
        "lang_name": "Turkish",
        "dir": "ltr",
        "title": "Smart Weekend Travel Agent",
        "subtitle": "AWS (EC2 + S3) üzerinde barındırılan Yapay Zeka Destekli Seyahat ve Bavul Planlayıcı",
        "quick_examples": "Hızlı Örnekler:",
        "dest_label": "Varış Noktası (Şehir/Ülke)",
        "days_label": "Gün Sayısı",
        "season_label": "Mevsim / Ay",
        "bag_label": "Bagaj Türü",
        "budget_label": "Bütçe Seviyesi",
        "companions_label": "Seyahat Arkadaşları",
        "children_label": "Çocuk Sayısı",
        "interests_label": "İlgi Alanları ve Tercihler",
        "submit_btn": "Yapay Zeka Seyahat & Bavul Planı Oluştur",
    },
    "es": {
        "lang_name": "Spanish",
        "dir": "ltr",
        "title": "Smart Weekend Travel Agent",
        "subtitle": "Planificador de itinerarios y equipaje minimalista con IA alojado en AWS (EC2 + S3)",
        "quick_examples": "Ejemplos rápidos:",
        "dest_label": "Destino (Ciudad/País)",
        "days_label": "Número de días",
        "season_label": "Temporada / Mes",
        "bag_label": "Tipo de equipaje",
        "budget_label": "Nivel de presupuesto",
        "companions_label": "Compañeros de viaje",
        "children_label": "Número de niños",
        "interests_label": "Intereses y preferencias",
        "submit_btn": "Generar plan de viaje y equipaje con IA",
    },
    "de": {
        "lang_name": "German",
        "dir": "ltr",
        "title": "Smart Weekend Travel Agent",
        "subtitle": "KI-gestützter Reise- und minimalistischer Packplaner auf AWS (EC2 + S3)",
        "quick_examples": "Schnellbeispiele:",
        "dest_label": "Reiseziel (Stadt/Land)",
        "days_label": "Anzahl der Tage",
        "season_label": "Saison / Monat",
        "bag_label": "Gepäckart",
        "budget_label": "Budgetniveau",
        "companions_label": "Reisebegleitung",
        "children_label": "Anzahl der Kinder",
        "interests_label": "Interessen & Vorlieben",
        "submit_btn": "KI-Reise- & Packplan erstellen",
    },
    "ar": {
        "lang_name": "Arabic",
        "dir": "rtl",
        "title": "Smart Weekend Travel Agent",
        "subtitle": "مخطط السفر والحقائب البسيط المدعوم بالذكاء الاصطناعي على AWS (EC2 + S3)",
        "quick_examples": "أمثلة سريعة:",
        "dest_label": "الوجهة (المدينة/البلد)",
        "days_label": "عدد الأيام",
        "season_label": "الموسم / الشهر",
        "bag_label": "نوع الأمتعة",
        "budget_label": "مستوى الميزانية",
        "companions_label": "مرافقو السفر",
        "children_label": "عدد الأطفال",
        "interests_label": "الاهتمامات والتفضيلات",
        "submit_btn": "إنشاء خطة السفر والحقائب بالذكاء الاصطناعي",
    },
}


def get_live_weather(destination):
    """Fetches a 7-day real-time weather summary from Open-Meteo (no API key required)."""
    try:
        city = destination.split(",")[0].strip()
        geo_res = requests.get(
            "https://geocoding-api.open-meteo.com/v1/search",
            params={"name": city, "count": 1, "language": "en", "format": "json"},
            timeout=5,
        ).json()

        if not geo_res.get("results"):
            return None

        lat = geo_res["results"][0]["latitude"]
        lon = geo_res["results"][0]["longitude"]
        resolved_name = geo_res["results"][0]["name"]

        weather_res = requests.get(
            "https://api.open-meteo.com/v1/forecast",
            params={
                "latitude": lat,
                "longitude": lon,
                "daily": "temperature_2m_max,temperature_2m_min,precipitation_sum",
                "timezone": "auto",
            },
            timeout=5,
        ).json()

        daily = weather_res.get("daily", {})
        max_temps = daily.get("temperature_2m_max", [])
        min_temps = daily.get("temperature_2m_min", [])
        rain = daily.get("precipitation_sum", [])

        if not max_temps or not min_temps:
            return None

        avg_min = round(min(min_temps))
        avg_max = round(max(max_temps))
        total_rain = round(sum(rain), 1)

        return (
            f"Live 7-day forecast for {resolved_name}: "
            f"Temperatures between {avg_min}°C and {avg_max}°C, "
            f"total expected precipitation {total_rain} mm."
        )
    except Exception:
        return None


def save_plan_to_s3(destination, markdown_content):
    """Saves the generated Markdown travel plan to Amazon S3 using boto3."""
    if not s3_bucket:
        return None
    try:
        s3 = boto3.client("s3")
        safe_dest = "".join(c if c.isalnum() else "_" for c in destination.lower()).strip("_")
        timestamp = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
        filename = f"plans/{safe_dest}_{timestamp}.md"
        s3.put_object(
            Bucket=s3_bucket,
            Key=filename,
            Body=markdown_content.encode("utf-8"),
            ContentType="text/markdown; charset=utf-8",
        )
        return filename
    except Exception:
        return None


def parse_sections_to_html(md_text):
    """Splits Markdown by '## ' headers and converts each section into HTML cards."""
    sections = []
    current_title = "Overview"
    current_lines = []

    for line in md_text.splitlines():
        if line.startswith("## "):
            if current_lines:
                body_md = "\n".join(current_lines).strip()
                if body_md:
                    sections.append(
                        {
                            "title": current_title,
                            "html": markdown.markdown(body_md, extensions=["extra"]),
                        }
                    )
            current_title = line.replace("## ", "").strip()
            current_lines = []
        else:
            current_lines.append(line)

    if current_lines:
        body_md = "\n".join(current_lines).strip()
        if body_md:
            sections.append(
                {
                    "title": current_title,
                    "html": markdown.markdown(body_md, extensions=["extra"]),
                }
            )

    return sections


@app.route("/", methods=["GET", "POST"])
def index():
    current_lang = request.args.get("lang") or request.form.get("lang") or "en"
    if current_lang not in UI_TEXTS:
        current_lang = "en"
    ui = UI_TEXTS[current_lang]

    form_data = {}
    sections = []
    raw_markdown = ""
    s3_filename = None
    error = None

    if request.method == "POST":
        destination = request.form.get("destination", "Prague").strip()
        days = request.form.get("days", "3 Days (Long Weekend)").strip()
        season = request.form.get("season", "Autumn / November").strip()
        bag = request.form.get("bag", "Carry-on Backpack Only").strip()
        budget = request.form.get("budget", "Mid-range").strip()
        companions = request.form.get("companions", "Solo Traveler").strip()
        children = request.form.get("children", "No Children (0)").strip()
        interests = request.form.get("interests", "History, local food, walking tours").strip()

        form_data = {
            "destination": destination,
            "days": days,
            "season": season,
            "bag": bag,
            "budget": budget,
            "companions": companions,
            "children": children,
            "interests": interests,
        }

        if not client:
            error = "GEMINI_API_KEY is missing in your .env file."
        else:
            live_weather = get_live_weather(destination)
            weather_context = (
                live_weather if live_weather else f"Typical seasonal weather for {season}"
            )

            cache_key = (
                current_lang,
                destination.lower(),
                days,
                season.lower(),
                bag,
                budget,
                companions,
                children,
                interests.lower(),
                weather_context,
            )

            if cache_key in RESPONSE_CACHE:
                raw_markdown = RESPONSE_CACHE[cache_key]
            else:
                prompt = (
                    f"You are an expert minimalist travel planner. Write the ENTIRE response in {ui['lang_name']}.\n"
                    f"Create a detailed weekend travel itinerary and smart capsule packing list for:\n"
                    f"- Destination: {destination}\n"
                    f"- Duration: {days}\n"
                    f"- Season / Month: {season}\n"
                    f"- Real-time weather context: {weather_context}\n"
                    f"- Luggage constraint: {bag}\n"
                    f"- Budget level: {budget}\n"
                    f"- Travel companions: {companions}\n"
                    f"- Children: {children}\n"
                    f"- Interests: {interests}\n\n"
                    f"Use ONLY these 4 Markdown H2 sections (translated into {ui['lang_name']}):\n"
                    f"## 1. Day-by-Day Itinerary\n"
                    f"## 2. Weather & Smart Packing List\n"
                    f"## 3. Local Food & Budget Tips\n"
                    f"## 4. Practical Travel Hacks\n\n"
                    f"Tailor the clothing and packing list specifically to the real-time weather temperatures, "
                    f"rain levels, and luggage constraint."
                )

                try:
                    response = client.models.generate_content(
                        model="gemini-2.5-flash",
                        contents=prompt,
                    )
                    raw_markdown = response.text or ""
                    if raw_markdown:
                        RESPONSE_CACHE[cache_key] = raw_markdown
                except Exception as exc:
                    error = f"AI generation error: {exc}"

            if raw_markdown and not error:
                sections = parse_sections_to_html(raw_markdown)
                s3_filename = save_plan_to_s3(destination, raw_markdown)

    return render_template(
        "index.html",
        current_lang=current_lang,
        ui=ui,
        form_data=form_data,
        sections=sections,
        raw_markdown=raw_markdown,
        s3_filename=s3_filename,
        error=error,
    )


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)