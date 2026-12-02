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

RESPONSE_CACHE = {}

UI_TEXTS = {
    "en": {
        "lang_name": "English",
        "dir": "ltr",
        "title": "Smart Weekend Travel Agent",
        "subtitle": (
            "AI-Powered Itinerary & Minimalist Packing Planner hosted on AWS"
            " (EC2 + S3)"
        ),
        "presets_label": "Quick Examples:",
        "default_dest": "Prague",
        "default_season": "Autumn / November",
        "default_interests": "History, local food, walking tours",
        "dest_label": "Destination (City/Country)",
        "days_label": "Number of Days",
        "days_2": "2 Days (Quick Weekend)",
        "days_3": "3 Days (Long Weekend)",
        "days_4": "4 Days (City Break)",
        "days_5": "5 Days",
        "season_label": "Season / Month",
        "luggage_label": "Luggage Type",
        "luggage_backpack": "Carry-on Backpack Only",
        "luggage_trolley": "Cabin Trolley Bag (10kg)",
        "luggage_checked": "Checked Suitcase (20kg)",
        "budget_label": "Budget Level",
        "budget_low": "Budget / Backpacker",
        "budget_mid": "Mid-range",
        "budget_lux": "Luxury",
        "comp_label": "Travel Companions",
        "comp_solo": "Solo Traveler",
        "comp_couple": "Couple",
        "comp_family": "Family",
        "comp_friends": "Group of Friends",
        "children_label": "Number of Children",
        "child_0": "No Children (0)",
        "child_1": "1 Child",
        "child_2": "2 Children",
        "child_3": "3+ Children",
        "interests_label": "Interests & Preferences",
        "submit_btn": "Generate AI Travel & Packing Plan",
        "generating_btn": "Generating Plan...",
        "loading_text": "Generating your personalized travel plan...",
        "download_btn": "⬇️ Download Plan (.md from AWS S3)",
        "copy_btn": "📋 Copy Plan",
        "print_btn": "🖨️ Print / Save PDF",
        "copied_alert": "Travel plan copied to clipboard!",
        "cache_badge": "⚡ Instant Cache Hit",
        "sec_1": "🗺️ 1. Day-by-Day Itinerary",
        "sec_2": "🎒 2. Weather & Smart Packing List",
        "sec_3": "💡 3. Local Tips & Transport",
    },
    "sv": {
        "lang_name": "Swedish",
        "dir": "ltr",
        "title": "Smart Weekend-reseplanerare",
        "subtitle": (
            "AI-driven resplan och minimalistisk packlista driftad på AWS (EC2 +"
            " S3)"
        ),
        "presets_label": "Snabbval:",
        "default_dest": "Prag",
        "default_season": "Höst / November",
        "default_interests": "Historia, lokal mat, stadsvandringar",
        "dest_label": "Destination (Stad/Land)",
        "days_label": "Antal dagar",
        "days_2": "2 dagar (Snabbweekend)",
        "days_3": "3 dagar (Långweekend)",
        "days_4": "4 dagar (Storstadssemester)",
        "days_5": "5 dagar",
        "season_label": "Säsong / Månad",
        "luggage_label": "Bagagetyp",
        "luggage_backpack": "Endast handbagageryggsäck",
        "luggage_trolley": "Kabinväska (max 10 kg)",
        "luggage_checked": "Incheckad resväska (20 kg)",
        "budget_label": "Budgetnivå",
        "budget_low": "Budget / Backpacker",
        "budget_mid": "Mellanklass",
        "budget_lux": "Lyx",
        "comp_label": "Resesällskap",
        "comp_solo": "Ensamresenär",
        "comp_couple": "Par",
        "comp_family": "Familj",
        "comp_friends": "Kompisgäng",
        "children_label": "Antal barn",
        "child_0": "Inga barn (0)",
        "child_1": "1 barn",
        "child_2": "2 barn",
        "child_3": "3+ barn",
        "interests_label": "Intressen & önskemål",
        "submit_btn": "Skapa AI-resplan & packlista",
        "generating_btn": "Skapar resplan...",
        "loading_text": "Genererar din personliga resplan...",
        "download_btn": "⬇️ Ladda ner resplan (.md från AWS S3)",
        "copy_btn": "📋 Kopiera resplan",
        "print_btn": "🖨️ Skriv ut / Spara PDF",
        "copied_alert": "Resplanen har kopierats till urklipp!",
        "cache_badge": "⚡ Hämtad direkt från cache",
        "sec_1": "🗺️ 1. Dag-för-dag-resplan",
        "sec_2": "🎒 2. Väder & smart packlista",
        "sec_3": "💡 3. Lokala tips & transport",
    },
    "tr": {
        "lang_name": "Turkish",
        "dir": "ltr",
        "title": "Akıllı Hafta Sonu Seyahat Asistanı",
        "subtitle": (
            "AWS (EC2 + S3) üzerinde çalışan Yapay Zeka Destekli Gezi ve Bavul"
            " Planlayıcı"
        ),
        "presets_label": "Hızlı Örnekler:",
        "default_dest": "Prag",
        "default_season": "Sonbahar / Kasım",
        "default_interests": "Tarih, yerel yemekler, yürüyüş turları",
        "dest_label": "Gidilecek Yer (Şehir/Ülke)",
        "days_label": "Gün Sayısı",
        "days_2": "2 Gün (Hızlı Hafta Sonu)",
        "days_3": "3 Gün (Uzun Hafta Sonu)",
        "days_4": "4 Gün (Şehir Turu)",
        "days_5": "5 Gün",
        "season_label": "Mevsim / Ay",
        "luggage_label": "Bagaj Türü",
        "luggage_backpack": "Sadece Sırt Çantası (Minimalist)",
        "luggage_trolley": "Kabin Boy Valiz (10 kg)",
        "luggage_checked": "Kayıtlı Büyük Valiz (20 kg)",
        "budget_label": "Bütçe Seviyesi",
        "budget_low": "Ekonomik / Sırt Çantalı",
        "budget_mid": "Orta Seviye",
        "budget_lux": "Lüks",
        "comp_label": "Yolculuk Arkadaşları",
        "comp_solo": "Tek Başına",
        "comp_couple": "Çift",
        "comp_family": "Aile",
        "comp_friends": "Arkadaş Grubu",
        "children_label": "Çocuk Sayısı",
        "child_0": "Çocuk Yok (0)",
        "child_1": "1 Çocuk",
        "child_2": "2 Çocuk",
        "child_3": "3+ Çocuk",
        "interests_label": "İlgi Alanları ve Tercihler",
        "submit_btn": "Yapay Zeka Gezi ve Bavul Planı Oluştur",
        "generating_btn": "Plan Oluşturuluyor...",
        "loading_text": "Kişisel seyahat planınız hazırlanıyor...",
        "download_btn": "⬇️ Planı İndir (AWS S3 .md)",
        "copy_btn": "📋 Planı Kopyala",
        "print_btn": "🖨️ Yazdır / PDF Kaydet",
        "copied_alert": "Seyahat planı panoya kopyalandı!",
        "cache_badge": "⚡ Önbellekten Hızlı Yüklendi",
        "sec_1": "🗺️ 1. Günlük Gezi Programı",
        "sec_2": "🎒 2. Hava Durumu ve Akıllı Bavul Listesi",
        "sec_3": "💡 3. Yerel İpuçları ve Ulaşım",
    },
    "es": {
        "lang_name": "Spanish",
        "dir": "ltr",
        "title": "Agente Inteligente de Viajes de Fin de Semana",
        "subtitle": (
            "Planificador de itinerarios y equipaje con IA alojado en AWS (EC2 +"
            " S3)"
        ),
        "presets_label": "Ejemplos rápidos:",
        "default_dest": "Praga",
        "default_season": "Otoño / Noviembre",
        "default_interests": "Historia, comida local, recorridos a pie",
        "dest_label": "Destino (Ciudad/País)",
        "days_label": "Número de días",
        "days_2": "2 Días (Fin de semana rápido)",
        "days_3": "3 Días (Fin de semana largo)",
        "days_4": "4 Días (Escapada urbana)",
        "days_5": "5 Días",
        "season_label": "Temporada / Mes",
        "luggage_label": "Tipo de equipaje",
        "luggage_backpack": "Solo mochila de mano",
        "luggage_trolley": "Maleta de cabina (10 kg)",
        "luggage_checked": "Maleta facturada (20 kg)",
        "budget_label": "Nivel de presupuesto",
        "budget_low": "Económico / Mochilero",
        "budget_mid": "Intermedio",
        "budget_lux": "Lujo",
        "comp_label": "Compañeros de viaje",
        "comp_solo": "Viajero solo",
        "comp_couple": "Pareja",
        "comp_family": "Familia",
        "comp_friends": "Grupo de amigos",
        "children_label": "Número de niños",
        "child_0": "Sin niños (0)",
        "child_1": "1 Niño",
        "child_2": "2 Niños",
        "child_3": "3+ Niños",
        "interests_label": "Intereses y preferencias",
        "submit_btn": "Generar plan de viaje y equipaje con IA",
        "generating_btn": "Generando plan...",
        "loading_text": "Generando tu itinerario personalizado...",
        "download_btn": "⬇️ Descargar plan (.md desde AWS S3)",
        "copy_btn": "📋 Copiar plan",
        "print_btn": "🖨️ Imprimir / Guardar PDF",
        "copied_alert": "¡Plan de viaje copiado al portapapeles!",
        "cache_badge": "⚡ Respuesta instantánea desde caché",
        "sec_1": "🗺️ 1. Itinerario día por día",
        "sec_2": "🎒 2. Clima y lista de equipaje inteligente",
        "sec_3": "💡 3. Consejos locales y transporte",
    },
    "de": {
        "lang_name": "German",
        "dir": "ltr",
        "title": "Smarter Wochenend-Reiseplaner",
        "subtitle": (
            "KI-gestützter Reise- und Packplaner gehostet auf AWS (EC2 + S3)"
        ),
        "presets_label": "Schnellbeispiele:",
        "default_dest": "Prag",
        "default_season": "Herbst / November",
        "default_interests": "Geschichte, lokales Essen, Stadtrundgänge",
        "dest_label": "Reiseziel (Stadt/Land)",
        "days_label": "Anzahl der Tage",
        "days_2": "2 Tage (Kurzwochenende)",
        "days_3": "3 Tage (Langes Wochenende)",
        "days_4": "4 Tage (Städtereise)",
        "days_5": "5 Tage",
        "season_label": "Jahreszeit / Monat",
        "luggage_label": "Gepäckart",
        "luggage_backpack": "Nur Handgepäck-Rucksack",
        "luggage_trolley": "Kabinentrolley (10 kg)",
        "luggage_checked": "Aufgabegepäck (20 kg)",
        "budget_label": "Budgetniveau",
        "budget_low": "Budget / Backpacker",
        "budget_mid": "Mittelklasse",
        "budget_lux": "Luxus",
        "comp_label": "Reisebegleitung",
        "comp_solo": "Alleinreisend",
        "comp_couple": "Paar",
        "comp_family": "Familie",
        "comp_friends": "Freundesgruppe",
        "children_label": "Anzahl der Kinder",
        "child_0": "Keine Kinder (0)",
        "child_1": "1 Kind",
        "child_2": "2 Kinder",
        "child_3": "3+ Kinder",
        "interests_label": "Interessen & Vorlieben",
        "submit_btn": "KI-Reise- & Packplan erstellen",
        "generating_btn": "Plan wird erstellt...",
        "loading_text": "Ihr persönlicher Reiseplan wird erstellt...",
        "download_btn": "⬇️ Plan herunterladen (.md von AWS S3)",
        "copy_btn": "📋 Plan kopieren",
        "print_btn": "🖨️ Drucken / Als PDF speichern",
        "copied_alert": "Reiseplan in die Zwischenablage kopiert!",
        "cache_badge": "⚡ Sofort aus dem Cache geladen",
        "sec_1": "🗺️ 1. Tag-für-Tag-Reiseplan",
        "sec_2": "🎒 2. Wetter & smarte Packliste",
        "sec_3": "💡 3. Lokale Tipps & Transport",
    },
    "ar": {
        "lang_name": "Arabic",
        "dir": "rtl",
        "title": "مساعد السفر الذكي لعطلة نهاية الأسبوع",
        "subtitle": (
            "مخطط رحلات وحقائب سفر مدعوم بالذكاء الاصطناعي على سحابة AWS (EC2 +"
            " S3)"
        ),
        "presets_label": "أمثلة سريعة:",
        "default_dest": "براغ",
        "default_season": "الخريف / نوفمبر",
        "default_interests": "التاريخ، الطعام المحلي، جولات المشي",
        "dest_label": "الوجهة (المدينة / الدولة)",
        "days_label": "عدد الأيام",
        "days_2": "يومان (عطلة نهاية أسبوع سريعة)",
        "days_3": "3 أيام (عطلة نهاية أسبوع طويلة)",
        "days_4": "4 أيام (رحلة مدينة)",
        "days_5": "5 أيام",
        "season_label": "الموسم / الشهر",
        "luggage_label": "نوع الأمتعة",
        "luggage_backpack": "حقيبة ظهر محمولة فقط",
        "luggage_trolley": "حقيبة مقصورة (10 كجم)",
        "luggage_checked": "حقيبة سفر كبيرة (20 كجم)",
        "budget_label": "مستوى الميزانية",
        "budget_low": "اقتصادي",
        "budget_mid": "متوسط",
        "budget_lux": "فاخر",
        "comp_label": "رفقاء السفر",
        "comp_solo": "مسافر منفرد",
        "comp_couple": "زوجان",
        "comp_family": "عائلة",
        "comp_friends": "مجموعة أصدقاء",
        "children_label": "عدد الأطفال",
        "child_0": "بدون أطفال (0)",
        "child_1": "طفل واحد",
        "child_2": "طفلان",
        "child_3": "3 أطفال أو أكثر",
        "interests_label": "الاهتمامات والتفضيلات",
        "submit_btn": "إنشاء خطة السفر وقائمة الأمتعة بالذكاء الاصطناعي",
        "generating_btn": "جاري إنشاء الخطة...",
        "loading_text": "جاري إعداد خطة سفرك المخصصة...",
        "download_btn": "⬇️ تحميل الخطة (.md من AWS S3)",
        "copy_btn": "📋 نسخ الخطة",
        "print_btn": "🖨️ طباعة / حفظ PDF",
        "copied_alert": "تم نسخ خطة السفر إلى الحافظة!",
        "cache_badge": "⚡ تحميل فوري من الذاكرة المؤقتة",
        "sec_1": "🗺️ 1. برنامج الرحلة اليومي",
        "sec_2": "🎒 2. الطقس وقائمة الأمتعة الذكية",
        "sec_3": "💡 3. نصائح محلية والمواصلات",
    },
}


def save_plan_to_s3(destination, days, lang, content_text):
  """Sparar reseplanen i AWS S3 och returnerar en tillfällig nedladdningslänk."""
  if not s3_bucket:
    return None
  try:
    s3_client = boto3.client("s3")
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    safe_dest = "".join(c if c.isalnum() else "_" for c in destination).lower()
    filename = f"itineraries/{safe_dest}_{days}days_{lang}_{timestamp}.md"

    s3_client.put_object(
        Bucket=s3_bucket,
        Key=filename,
        Body=content_text.encode("utf-8"),
        ContentType="text/markdown; charset=utf-8",
        ContentDisposition=f'attachment; filename="{safe_dest}_travel_plan_{lang}.md"',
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
  """Delar upp AI-svaret i separata HTML-kort för snyggare visning."""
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

  lang = request.values.get("lang", "en")
  if lang not in UI_TEXTS:
    lang = "en"
  ui = UI_TEXTS[lang]

  form_data = {
      "destination": ui["default_dest"],
      "days": "3",
      "season": ui["default_season"],
      "luggage": "Carry-on backpack only (minimalist)",
      "budget": "Mid-range (balanced value & comfort)",
      "companions": "Solo Traveler",
      "children": "No children",
      "interests": ui["default_interests"],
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
          lang,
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
            form_data["destination"], form_data["days"], lang, raw_text
        )
      else:
        try:
          target_language = ui["lang_name"]
          num_days = form_data["days"]
          prompt = f"""
                    You are an expert travel planner and minimalist packing specialist.
                    Write the ENTIRE response strictly in {target_language}.
                    Create a concise, practical travel plan based on these details:
                    - Destination: {form_data['destination']}
                    - Exact Duration: {num_days} days (You MUST provide a plan for EVERY single day from Day 1 to Day {num_days})
                    - Season/Month: {form_data['season']}
                    - Luggage constraint: {form_data['luggage']}
                    - Budget level: {form_data['budget']}
                    - Travel companions: {form_data['companions']}
                    - Children traveling: {form_data['children']}
                    - Interests: {form_data['interests']}

                    Keep bullet points crisp and actionable (max 15-20 words per bullet).
                    Structure the response strictly with these exact three Markdown headers:

                    ### {ui['sec_1']}
                    Provide a realistic morning, afternoon, and evening plan for ALL {num_days} days (Day 1 through Day {num_days}) tailored to {form_data['companions']} ({form_data['children']}) and a {form_data['budget']} budget. If children are included, prioritize engaging, kid-friendly activities and realistic walking distances.

                    ### {ui['sec_2']}
                    Include a 1-sentence weather note, then a bulleted packing list tailored strictly to {num_days} days, the season, companions ({form_data['children']}), and luggage ({form_data['luggage']}).

                    ### {ui['sec_3']}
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
              form_data["destination"], form_data["days"], lang, raw_text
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
      lang=lang,
      ui=ui,
  )


if __name__ == "__main__":
  app.run(host="0.0.0.0", port=5000, debug=True)