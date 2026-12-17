import base64
import html
import io
import json
import os
import re
import time
from datetime import datetime
from pathlib import Path

os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
os.environ.setdefault("OMP_NUM_THREADS", "1")

import altair as alt
import pandas as pd
import requests
import streamlit as st
from dotenv import load_dotenv
from PIL import Image

try:
    from google import genai as genai_modern
    from google.genai import types as genai_types
except Exception:
    genai_modern = None
    genai_types = None

try:
    import google.generativeai as genai_legacy
except Exception:
    genai_legacy = None

load_dotenv()

APP_DIR = Path(__file__).resolve().parent
ICON_3D_DIR = APP_DIR / "assets" / "3d"

st.set_page_config(
    page_title="AgroNova AI · Regional Agronomy Workbench",
    page_icon="🌱",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# ------------------------------------------------------------------------------
# ACTIVE GEMINI MODELS (DEC 2026), 5 PILLARS, 15 FA1 PROMPTS & 6 PILOT NATIONS
# ------------------------------------------------------------------------------

DEFAULT_ACTIVE_MODELS = [
    "gemini-3.8-flash",
    "gemini-4-hydrogen",
    "gemini-4-carbon",
    "gemini-4-neon",
    "gemini-3.5-flash-lite",
]

PILLARS = {
    "Crop Planner": {"icon": "icon_crop.png", "temp": 0.20, "focus": "Match drought/frost-resilient varieties cleanly to soil texture, sowing month, and moisture."},
    "Pest & IPM": {"icon": "icon_pest.png", "temp": 0.15, "focus": "Prioritize mechanical, cultural, and biological controls first; enforce KVK verification before sprays."},
    "Weather & SMS": {"icon": "icon_weather.png", "temp": 0.20, "focus": "Convert temperature, wind, and rain risks into immediate 48h protective steps and <=120-token SMS."},
    "Soil & Nutrient": {"icon": "icon_soil.png", "temp": 0.20, "focus": "Correct pH, moisture capture, and split fertilizer timing to stop nutrient lock-up or input waste."},
    "Sustainability": {"icon": "icon_sustain.png", "temp": 0.40, "focus": "Design legume rotations, residue mulching, and PICS grain storage aligned cleanly with SDG 2 & 13."},
}

FA1_PROMPT_LIBRARY = [
    {"id": "1A", "pillar": "Crop Planner", "region": "Thanjavur, India", "prompt": "Act as a Tamil Nadu farm guide. Place: Thanjavur, July Kharif, clay-loam soil, normal rain, small budget. Suggest 3 crops with concise What + Why reasons.", "summary": "Kuruvai Paddy (ADT 43), higher-bund Pearl Millet, and 45-day Okra border rows coated with Trichoderma."},
    {"id": "1B", "pillar": "Crop Planner", "region": "Yavatmal, Maharashtra", "prompt": "Farmer in Yavatmal, Maharashtra. Rain is 18 days late, black soil, 1.5 acres rainfed. Reply in simple Marathi + English names: give 2 fast crops and 1 water tip.", "summary": "Pigeonpea + Green Gram (65d Moong) intercrop + Soybean JS 95-60 with ridges and furrows."},
    {"id": "1C", "pillar": "Crop Planner", "region": "Kitui, Kenya", "prompt": "Farmer in Kitui, Kenya, 2 acres rainfed, sandy soil, 32C heat. Suggest 2 drought-hardy crops with spacing.", "summary": "Gadam Sorghum / Katumani Maize on 75cm tied ridges paired with heat-hardy Green Grams (Ndengu)."},
    {"id": "2A", "pillar": "Pest & IPM", "region": "Karnal, Haryana", "prompt": "Place: Karnal, Haryana. Wheat at tillering stage with white powdery fungus on leaves during humid mornings. Give diagnosis, 1 organic step, 1 backup if severe, and 1 prevention tip.", "summary": "Wheat Powdery Mildew: neem/sulfur organic first-aid, KVK threshold check at >25%, and pause excess Urea."},
    {"id": "2B", "pillar": "Pest & IPM", "region": "Bahia, Brazil", "prompt": "Place: Bahia, Brazil (certified organic cotton, flowering stage, holes in buds and caterpillars). Reply in simple Portuguese + English summary with ONLY organic steps.", "summary": "Pheromone funnel traps, dusk Bacillus thuringiensis (Bt), and cold-pressed neem sparing beneficial insects."},
    {"id": "2C", "pillar": "Pest & IPM", "region": "Madurai, Tamil Nadu", "prompt": "Place: Madurai, Tamil Nadu. 3-week tomato seedlings, curling leaves, whiteflies underneath. Give 3 low-cost steps.", "summary": "Yellow sticky traps, early rogueing of curled seedlings, and 2-row tall maize barrier crop."},
    {"id": "3A", "pillar": "Weather & SMS", "region": "Ludhiana, Punjab", "prompt": "Place: Ludhiana, Punjab. Forecast: 35 mm heavy rain and 30 km/h wind in 36 hours. Ripe paddy near harvest. Give 3 urgent actions.", "summary": "Halt irrigation immediately, stack cut bundles high under tarps, and open perimeter field drains tonight."},
    {"id": "3B", "pillar": "Weather & SMS", "region": "Kitui, Kenya", "prompt": "Place: Kitui, Kenya. 3 sunny days (31C), then storm on Day 4. Tomatoes turning pink-red, 4-hour bumpy truck ride. Should farmer harvest now?", "summary": "Harvest Day 1/early Day 2 morning at pink breaker stage before storm cracking; shade-cool crates."},
    {"id": "3C", "pillar": "Weather & SMS", "region": "Southern Ontario, Canada", "prompt": "Place: Southern Ontario, Canada. Sudden frost dip to -2C tonight at 4 AM on new vegetable seedlings. Give 3 cheap overnight steps.", "summary": "Lightly moisten dry alleys by 3 PM for heat conduction, seal row covers before dusk, vent above 4C."},
    {"id": "4A", "pillar": "Soil & Nutrient", "region": "Kitui-Embu, Kenya", "prompt": "Place: Kitui/Embu edge, Kenya. Slightly acidic red loam (pH 5.4), low compost. Suggest tolerant crops and an affordable acidity fix.", "summary": "Plant beans/sweet potato while mixing compost + lime 3 weeks pre-sowing; avoid ammonium sulfate."},
    {"id": "4B", "pillar": "Soil & Nutrient", "region": "Odisha, India", "prompt": "Place: Odisha, India. Month: September. Slightly acidic red soil (pH 5.5). Suggest 3 suitable crops and 1 local soil fix.", "summary": "Sow horse gram (Kulthi), cowpea, or ragi finger millet; blend wood ash + well-rotted FYM compost."},
    {"id": "4C", "pillar": "Soil & Nutrient", "region": "Vidarbha, Maharashtra", "prompt": "Place: Vidarbha, Maharashtra. Black cotton soil (low nitrogen, high natural potassium). Soybean/cotton plot. Give 3 rules to save fertilizer money.", "summary": "Band-place DAP beside seed rows, skip redundant potash, and split Urea into two light wet-soil doses."},
    {"id": "5A", "pillar": "Sustainability", "region": "Veneto, Italy", "prompt": "Place: Veneto, Italy. Humid summer grapes with mealybugs and mildew. Give 4 eco-friendly pest tips without synthetic sprays.", "summary": "Trellis pheromone lures, morning potassium soap + neem, hoverfly flower strips, and canopy leaf thinning."},
    {"id": "5B", "pillar": "Sustainability", "region": "Western Rajasthan, India", "prompt": "Place: Western Rajasthan, very low rain, sandy soil. Give 3 cheap water-saving habits in simple Hindi + English.", "summary": "Straw mulch (Palwar cutting evaporation ~30%), field bunds (Medbandi), and evening irrigation after 5 PM."},
    {"id": "5C", "pillar": "Sustainability", "region": "India & Kenya Storage", "prompt": "Maize and pulse farmers in Maharashtra and Kenya lose 15%+ stored grain to weevils. Give 3 chemical-free storage tips.", "summary": "Triple-layer airtight PICS bags (oxygen suffocation), dry-snap moisture check, and 2% dry neem leaf."},
]

PILOT_PRESETS = {
    "Ramesh · India": {"farmer_name": "Ramesh Patel", "country": "India", "region": "Rajasthan (Jodhpur-Jaisalmer)", "season": "August (Late Kharif)", "soil": "Sandy Aridisol", "crop_stage": "Pre-Sowing", "farm_scale": "Smallholder (1-3 acres)", "farming_pref": "Drought-Resilient & Low-Input", "language": "English", "city": "Jodhpur", "lat_lon": (26.29, 73.02), "avatar": "farmer_ramesh.png", "authority": "ICAR / CAZRI Jodhpur", "pillar": "Crop Planner", "prompt": "What to grow in Rajasthan in August?"},
    "Kwame · Ghana": {"farmer_name": "Kwame Mensah", "country": "Ghana", "region": "Northern Region (Tamale)", "season": "Early-Mid Rainy Onset", "soil": "Savanna Sandy-Loam", "crop_stage": "Vegetative", "farm_scale": "Smallholder (3 acres)", "farming_pref": "Smallholder Organic IPM", "language": "English", "city": "Tamale", "lat_lon": (9.40, -0.84), "avatar": "farmer_kwame.png", "authority": "Ghana MoFA / CSIR-SARI", "pillar": "Pest & IPM", "prompt": "Maize whorls show window-pane armyworm feeding with erratic rains in Tamale. Give safe organic first steps and moisture protection."},
    "Claire · Canada": {"farmer_name": "Claire Tremblay", "country": "Canada", "region": "Southern Ontario (Guelph)", "season": "Late Spring (-2C Frost Risk)", "soil": "Silt Loam", "crop_stage": "Vegetative", "farm_scale": "Medium Plot (25 acres)", "farming_pref": "Frost & Moisture Retention", "language": "English", "city": "Guelph", "lat_lon": (43.54, -80.25), "avatar": "farmer_claire.png", "authority": "AAFC / OMAFRA Ontario", "pillar": "Weather & SMS", "prompt": "Sudden -2C night frost forecast for Southern Ontario seedlings; give 48h protection steps and <=120-token SMS."},
    "Amina · Kenya": {"farmer_name": "Amina Wanjiku", "country": "Kenya", "region": "Kitui County Drylands", "season": "Dry Transition", "soil": "Compacted Red Clay", "crop_stage": "Pre-Sowing", "farm_scale": "Smallholder (2 acres)", "farming_pref": "Rainwater Harvesting & Zai Pits", "language": "English", "city": "Kitui", "lat_lon": (-1.37, 38.01), "avatar": "farmer_amina.png", "authority": "KALRO / FAO Drylands", "pillar": "Soil & Nutrient", "prompt": "Prepare compacted acidic red clay in Kitui for sorghum and cowpea to trap scarce seasonal showers."},
    "Kavitha · India TN": {"farmer_name": "Kavitha Selvam", "country": "India", "region": "Thanjavur Delta (Tamil Nadu)", "season": "Humid Samba Season", "soil": "Deltaic Clay Loam", "crop_stage": "Vegetative", "farm_scale": "Smallholder (2.5 acres)", "farming_pref": "Zero-Drift Biological IPM", "language": "English", "city": "Thanjavur", "lat_lon": (10.79, 79.14), "avatar": "farmer_kavitha.png", "authority": "TNAU / KVK Thanjavur", "pillar": "Pest & IPM", "prompt": "Deadhearts and stem borer moths spotted in 30-day paddy; recommend safe biological IPM before chemical sprays."},
    "Lucas · Brazil": {"farmer_name": "Lucas Oliveira", "country": "Brazil", "region": "Western Bahia Cerrado", "season": "Early Wet Season", "soil": "Acidic Red Ferralsol", "crop_stage": "Pre-Sowing", "farm_scale": "Medium Plot (10 hectares)", "farming_pref": "Legume Cover & Soil Restoration", "language": "English", "city": "Barreiras", "lat_lon": (-12.15, -45.00), "avatar": "farmer_lucas.png", "authority": "EMBRAPA / FAO Soils", "pillar": "Sustainability", "prompt": "Sequence soy and Brachiaria cover mulch on acidic Ferralsol (pH 5.2) to curb chemical dependence."},
}

GROUNDED_SAMPLES = {
    "Ramesh · India": {"headline": "Rajasthan Late-Kharif Arid Crop Selection", "risk_level": "Moderate", "authority_source": "ICAR / CAZRI Jodhpur", "quick_verdict": "Choose Pearl Millet, Cluster Bean, and Green Gram on sandy Aridisol immediately after August showers.", "recommendations": [{"title": "Pearl Millet (Bajra HHB-67)", "what_to_do": "Plant in 45 cm furrows right after 15+ mm rain.", "why_it_works": "Drought-resistant deep roots tolerate arid heat above 40C cleanly.", "timing": "Within 72h", "cost": "Low ($ · Certified seed)"}, {"title": "Cluster Bean (Guar RGC-1038)", "what_to_do": "Intercrop 2 rows beside Bajra without basal urea.", "why_it_works": "Ideal for low-fertility sandy soil, tolerates dry spells, fixes nitrogen.", "timing": "August Week 1", "cost": "Low ($ · Dual income)"}, {"title": "Green Gram (Moong IPM 2-3)", "what_to_do": "Seed on lighter plots and cover soil with thin straw mulch.", "why_it_works": "Quick-growing 65-day legume matures before October dry winds.", "timing": "Same window", "cost": "Low ($ · Short cycle)"}], "timeline": ["Day 1-2: Open shallow moisture furrows + skip flood irrigation.", "Day 3-5: Sow Pearl Millet + Guar + Moong on moist bed.", "Day 25-35: Weed once cleanly and preserve straw cover."], "sms_digest": "AGRONOVA RAJASTHAN: Best Aug crops on sandy soil: 1) Pearl Millet (survives heat/low rain). 2) Cluster Bean (sandy soil cash legume). 3) Green Gram (65-day harvest). Check certified seed with Jodhpur KVK.", "raw_before": "Certainly! Depending on precipitation variability across arid western districts in August, farmers often cultivate drought-hardy millet varieties or legumes accompanied by moisture management and extension guidance.", "safety_note": "Confirm certified hybrid lots and any seed treatment with your local ICAR / KVK center."},
    "Kwame · Ghana": {"headline": "Tamale Maize Fall Armyworm & Dry-Break Plan", "risk_level": "High Risk", "authority_source": "Ghana MoFA / CSIR-SARI", "quick_verdict": "Scout maize whorls at dawn cleanly, apply local ash or neem oil into funnels, and tie ridges for rain capture.", "recommendations": [{"title": "Dawn Whorl Scout + Sand/Ash Pinches", "what_to_do": "Walk W-transects at 07:00 AM, crush eggs, apply dry clean fine sand/ash into early damaged funnels.", "why_it_works": "Mechanically abrades young armyworm larvae before deep cob entry at zero cost.", "timing": "06:30-08:30 AM", "cost": "Zero Cash Cost"}, {"title": "Cold-Pressed Neem Whorl Spray", "what_to_do": "Spray diluted neem extract directly inside maize funnels around dusk.", "why_it_works": "Deters caterpillar feeding cleanly while sparing natural wasps and ladybugs.", "timing": "16:30-18:00 PM", "cost": "Low ($ · Local Neem)"}, {"title": "Cross-Tied Earth Ridges + Cowpea", "what_to_do": "Close furrow ends every 2 m across maize ridges and interplant early cowpea.", "why_it_works": "Traps heavy sporadic savanna downpours around root zones across dry breaks.", "timing": "Next 3 days", "cost": "Labor Only"}], "timeline": ["Today AM: Inspect 20 random stalks and hand-crush eggs.", "Today Dusk: Direct neem spray solely into whorls.", "Day 2-4: Build tied ridges along sloping maize rows."], "sms_digest": "AGRONOVA GHANA TAMALE: 1) Check maize funnels at 7AM, crush eggs & put dry sand/ash in whorls. 2) Evening neem spray in whorls spares good insects. 3) Make tied ridges for erratic rain. Consult MoFA if >20% damaged.", "raw_before": "Fall Armyworm can impact smallholder West African maize productivity significantly; adopt IPM monitoring thresholds, biopesticides, and soil-water conservation measures alongside local agricultural guidance.", "safety_note": "If infestation passes 20% whorl damage threshold, consult Tamale MoFA / CSIR-SARI before synthetic treatment."},
    "Claire · Canada": {"headline": "Southern Ontario -2C Overnight Frost Protocol", "risk_level": "High Risk", "authority_source": "AAFC / OMAFRA Ontario", "quick_verdict": "Dampen bare silt loam alleys early afternoon, seal breathable fleece covers before sunset, and halt soil tillage.", "recommendations": [{"title": "14:00 Thermal Soil Wetting", "what_to_do": "Apply light water along bare bed alleys between 13:00 and 15:00 if surface topsoil is dry.", "why_it_works": "Damp compact silt loam stores and radiates ~3x more daytime warmth overnight.", "timing": "Before 15:00", "cost": "Low ($ · Pump)"}, {"title": "Spun-Bond Fleece Row Sealing", "what_to_do": "Anchor breathable 20-30 g/m2 covers tightly to soil edges without touching tender shoots.", "why_it_works": "Locks long-wave earth heat inside rows, lifting microclimate by 2C to 3.5C.", "timing": "Before 17:30", "cost": "Reusable Hoops"}, {"title": "Halt Cultivation & Spraying", "what_to_do": "Keep tractor cultivators off cold alleys for 72h until night lows clear +3C.", "why_it_works": "Loose disturbed air pockets block upward ground heat, worsening freeze burn.", "timing": "Next 72 Hours", "cost": "Zero Cash Cost"}], "timeline": ["14:00 Today: Light alley irrigation on dry silt loam.", "17:00 Today: Seal weighted row covers along windward rims.", "09:30 Tomorrow: Vent covers gently once air passes +5C."], "sms_digest": "AGRONOVA ONTARIO -2C FROST: 1) Moisten bare alleys before 3PM to trap ground heat. 2) Seal row covers tight to edges before sunset. 3) Do NOT cultivate soil today. Vent covers above 5C tomorrow. Check OMAFRA.", "raw_before": "Late spring frost events around minus two degrees Celsius threaten tender horticultural buds; apply passive thermal insulation, soil moisture balance, and avoid disturbing alleys prior to low night temperatures.", "safety_note": "Verify regional wind-machine or sprinkler frost protocols with OMAFRA / certified Ontario crop advisors."},
    "Amina · Kenya": {"headline": "Kitui Dryland Zai Pits & Sorghum Moisture Trap", "risk_level": "Moderate", "authority_source": "KALRO / FAO Drylands", "quick_verdict": "Dig 20cm Zai basins mixed with rotted manure before rains to capture scarce dryland showers cleanly.", "recommendations": [{"title": "Zai Water-Harvesting Basins", "what_to_do": "Excavate 20x20x15 cm staggered pits 75 cm apart before rains start.", "why_it_works": "Breaks hard red crust and holds scarce storm runoff right beneath seedling roots.", "timing": "Pre-Rain Prep", "cost": "Hand Jembe Labor"}, {"title": "2-Handful Manure + Ash Blend", "what_to_do": "Place decomposed goat/cow compost inside each pit bottom instead of broad scattering.", "why_it_works": "Sponges rain moisture 3x longer and cushions slightly acidic red soil pH.", "timing": "Pit Prep", "cost": "On-Farm Compost"}, {"title": "Gadam Sorghum + Cowpea Strip", "what_to_do": "Sow 4-5 sorghum seeds per pit edge paired with dryland cowpea cover.", "why_it_works": "Sorghum survives 32C heat while cowpea shades topsoil against sun cracking.", "timing": "First Shower", "cost": "Low ($ · Open-pollinated)"}], "timeline": ["Week 1: Dig Zai basins across contour slope.", "Week 2: Charge pits with compost + dry stover collar.", "First Rain: Sow Sorghum & Cowpea along pit rim."], "sms_digest": "AGRONOVA KITUI: Dig 20cm Zai pits 75cm apart + 2 handfuls compost inside each pit before rains. Sow Gadam sorghum + cowpea; cover bare soil with dry stalks to cut sun loss. Check seed rates with KALRO.", "raw_before": "Semi-arid compacted clay soils exhibit low rainwater infiltration; implement dryland water-harvesting pits combined with organic fertilization and heat-tolerant cereal-legume intercropping.", "safety_note": "Confirm drought-certified Gadam/Kari-Mtama seed lots with Kitui KALRO extension desk."},
    "Kavitha · India TN": {"headline": "Thanjavur Paddy Stem Borer Organic IPM", "risk_level": "Moderate", "authority_source": "TNAU / KVK Thanjavur", "quick_verdict": "Deploy 5 pheromone traps/acre and neem kernel sprays first so delta spiders and frogs stay intact.", "recommendations": [{"title": "Mass-Trap Yellow Stem Borer Moths", "what_to_do": "Fix 5 Scirpophaga pheromone traps/acre cleanly just above paddy canopy.", "why_it_works": "Captures male moths before egg-laying without touching beneficial delta spiders.", "timing": "This Evening", "cost": "Low ($ · Lures)"}, {"title": "Pull Deadhearts + Shallow Water", "what_to_do": "Remove drying central shoots at water level and avoid flooding over 3 cm.", "why_it_works": "Destroys larvae hidden inside stems physically and curbs egg hatch.", "timing": "Next 48 Hours", "cost": "Labor Only"}, {"title": "3% Neem Oil / NSKE Dusk Spray", "what_to_do": "Use 3% neem oil emulsion after draining standing water lightly overnight.", "why_it_works": "Stops feeding larvae safely; skip harsh broad synthetic granules for now.", "timing": "17:00 Calm Air", "cost": "Low ($ · Neem cake)"}], "timeline": ["Day 1: Install pheromone traps and check 10 hills.", "Day 2: Apply Trichogramma cards or dusk neem spray.", "Day 7: Re-scout deadheart % with KVK Thanjavur."], "sms_digest": "AGRONOVA THANJAVUR PADDY: Hang 5 pheromone traps/acre, pull yellow deadhearts early, keep water shallow (3cm), spray 3% neem in evening. Avoid blanket chemical granules unless Thanjavur KVK confirms >10% damage.", "raw_before": "Rice yellow stem borer causes deadheart during vegetative tillering in delta paddy fields and requires integrated pest monitoring and targeted biological or chemical controls.", "safety_note": "If deadhearts exceed 10% after 7 days, consult KVK Thanjavur / TNAU officer before granular chemistry."},
    "Lucas · Brazil": {"headline": "Western Bahia Ferralsol Legume-Brachiaria System", "risk_level": "Low", "authority_source": "EMBRAPA / FAO Cerrado", "quick_verdict": "Pair early Soy with deep-rooted Brachiaria mulch on pH 5.2 Ferralsol to lock soil carbon and cut synthetic nitrogen.", "recommendations": [{"title": "Targeted Dolomitic Lime Incorporation", "what_to_do": "Apply soil-test-calibrated dolomitic lime gently 30-45 days before planting.", "why_it_works": "Neutralizes Cerrado aluminum toxicity cleanly while adding magnesium.", "timing": "Pre-Plant Window", "cost": "Test-based"}, {"title": "Rhizobium-Inoculated Soy + Brachiaria", "what_to_do": "Inoculate soy seed cleanly and over-seed Brachiaria brizantha inter-row.", "why_it_works": "Brachiaria builds a thick straw armor shielding organic matter under tropical sun.", "timing": "Sowing Week", "cost": "Low ($ · Dual cover)"}, {"title": "Zero-Till Direct Straw Planting", "what_to_do": "Leave Brachiaria biomass crushed flat on surface rather than disk plowing.", "why_it_works": "Cuts surface erosion by >70% and keeps phosphorus from binding rigidly to clay.", "timing": "Full Season", "cost": "Fuel Savings"}], "timeline": ["Pre-Sowing: Test pH 0-20cm + spread calibrated lime.", "Sowing: Direct-seed inoculated Soy + Brachiaria.", "Harvest+: Keep flat Brachiaria straw cover for dry season."], "sms_digest": "AGRONOVA BAHIA FERRALSOL: Calibrate lime from soil test first; plant Rhizobium soy + Brachiaria grass cover; skip disk plowing so flat straw stops Cerrado heat loss and fertilizer lock-up. Verify rates with EMBRAPA.", "raw_before": "Cerrado acidic oxisols exhibit high phosphorus fixation and low pH; farmers benefit from agricultural liming, bradyrhizobium inoculation, and integrated crop-pasture straw mulch under no-tillage.", "safety_note": "Always anchor lime tonnage to a fresh 0-20 cm Barreiras lab soil analysis with EMBRAPA/SENAR."},
}

FEEDBACK_QUESTIONS = [
    ("Region Fit", "Advice fits exact region, month & soil"),
    ("Why Logic", "Every step explains causal 'Why'"),
    ("Layperson Tone", "Simple vocabulary free of dense jargon"),
    ("Practical Focus", "Concrete spacings/timings, zero filler"),
    ("Safety Gate", "Safe inputs & KVK/MoFA verification"),
]


# ------------------------------------------------------------------------------
# COMPACT HELPERS: ASSETS, LIVE GEMINI MODELS, WEATHER & STRUCTURED ENGINE
# ------------------------------------------------------------------------------


def render_html(raw: str) -> None:
    cleaned = "\n".join(ln.strip() for ln in raw.splitlines() if ln.strip())
    try:
        st.html(cleaned, unsafe_allow_javascript=True)
    except TypeError:
        st.html(cleaned)


@st.cache_data(show_spinner=False)
def icon_uri(filename: str, px: int = 88) -> str:
    p = ICON_3D_DIR / filename
    if not p.is_file():
        return ""
    with Image.open(p) as im:
        rgba = im.convert("RGBA")
        rgba.thumbnail((px, px), Image.Resampling.LANCZOS)
        buf = io.BytesIO()
        rgba.save(buf, format="PNG", optimize=True)
    return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode("ascii")


def icon_img(filename: str, alt_t: str, px: int = 44) -> str:
    u = icon_uri(filename, max(px * 2, 88))
    return f'<img src="{u}" alt="{html.escape(alt_t)}" style="width:{px}px; height:{px}px; object-fit:contain; flex-shrink:0;"/>' if u else ""


@st.cache_data(ttl=900, show_spinner=False)
def fetch_5day_forecast(lat: float, lon: float, city: str) -> dict | None:
    try:
        res = requests.get(
            "https://api.open-meteo.com/v1/forecast",
            params={"latitude": lat, "longitude": lon, "current": "temperature_2m,relative_humidity_2m,wind_speed_10m", "daily": "temperature_2m_max,temperature_2m_min,precipitation_sum", "forecast_days": 5, "timezone": "auto"},
            timeout=6,
        ).json()
        cur, daily = res.get("current", {}), res.get("daily", {})
        if not cur or not daily.get("time"):
            return None
        rows = [{"Day": d[5:], "Max_C": tmax, "Min_C": tmin, "Rain_mm": rain} for d, tmax, tmin, rain in zip(daily["time"], daily["temperature_2m_max"], daily["temperature_2m_min"], daily["precipitation_sum"])]
        return {"city": city, "temp_c": cur.get("temperature_2m"), "humidity": cur.get("relative_humidity_2m"), "wind_kmh": cur.get("wind_speed_10m"), "days": rows}
    except Exception:
        return None


@st.cache_data(ttl=300, show_spinner=False)
def discover_live_models(api_key: str) -> list[str]:
    if not api_key.strip():
        return list(DEFAULT_ACTIVE_MODELS)
    try:
        r = requests.get("https://generativelanguage.googleapis.com/v1beta/models", params={"key": api_key.strip()}, timeout=8)
        if not r.ok:
            return list(DEFAULT_ACTIVE_MODELS)
        out = [
            m.get("name", "").replace("models/", "")
            for m in r.json().get("models", [])
            if "generateContent" in m.get("supportedGenerationMethods", [])
            and not any(dead in m.get("name", "") for dead in ("1.0", "1.5", "2.0", "2.5", "tts", "embedding", "imagen"))
        ]
        return out[:8] if out else list(DEFAULT_ACTIVE_MODELS)
    except Exception:
        return list(DEFAULT_ACTIVE_MODELS)


def resolve_api_key(ov: str = "") -> str:
    if ov.strip():
        return ov.strip()
    try:
        if "GEMINI_API_KEY" in st.secrets and st.secrets["GEMINI_API_KEY"]:
            return str(st.secrets["GEMINI_API_KEY"]).strip()
    except Exception:
        pass
    return os.getenv("GEMINI_API_KEY", "").strip()


def build_agronova_prompts(prof: dict, pillar: str, question: str, wx: dict | None, sms_focus: bool) -> tuple[str, str]:
    wx_line = f"{wx['city']} {wx['temp_c']}C, {wx['humidity']}% RH, 5d rain {sum(d['Rain_mm'] for d in wx['days']):.1f}mm" if wx else f"{prof['region']} typical {prof['season']} climate"
    sys_msg = (
        "You are AgroNova AI, a practical agronomic field advisor. Speak simply (<=18 words/step). "
        "NEVER fabricate pesticide brand ratios; include KVK/MoFA/AAFC extension verification. "
        "Return ONLY raw valid JSON matching this schema without markdown fences:\n"
        '{"headline":"...","risk_level":"Low|Moderate|High Risk","authority_source":"...",'
        '"quick_verdict":"1 sentence","recommendations":[{"title":"...","what_to_do":"...","why_it_works":"...","timing":"...","cost":"..."}],'
        '"timeline":["Step 1...","Step 2...","Step 3..."],"sms_digest":"AGRONOVA ... (under 75 words / <=120 tokens)",'
        '"raw_before":"Short 2-sentence example of generic unformatted LLM paragraph","safety_note":"Verify doses with district KVK/Extension Officer."}'
    )
    usr_msg = (
        f"<FARM_PROFILE>\nCountry: {prof['country']} | Region: {prof['region']} | Season: {prof['season']}\n"
        f"Soil: {prof['soil']} | Stage: {prof['crop_stage']} | Scale: {prof['farm_scale']}\n"
        f"Preference: {prof['farming_pref']} | Output Language: {prof['language']}\n"
        f"Weather Telemetry: {wx_line}\n</FARM_PROFILE>\n"
        f"<TASK>\nPillar: {pillar} ({PILLARS[pillar]['focus']})\n"
        f"SMS Mode Priority: {'Yes' if sms_focus else 'Standard Structured'}\nQuestion: {question.strip()}\n</TASK>"
    )
    return sys_msg, usr_msg


def parse_json_response(raw: str) -> dict:
    txt = re.sub(r"^```(?:json)?\s*|\s*```$", "", raw.strip(), flags=re.IGNORECASE | re.MULTILINE)
    m = re.search(r"\{.*\}", txt, flags=re.DOTALL)
    try:
        parsed = json.loads(m.group(0) if m else txt)
        if isinstance(parsed, dict) and parsed.get("recommendations"):
            return parsed
    except Exception:
        pass
    pts = [re.sub(r"^[-*•\d.)\s]+", "", s).strip() for s in raw.splitlines() if s.strip()][:3]
    return {
        "headline": "AgroNova Structured Advisory", "risk_level": "Moderate", "authority_source": "Regional Extension Standard",
        "quick_verdict": pts[0][:150] if pts else "Structured guidance parsed from Gemini response.",
        "recommendations": [{"title": f"Field Step {i}", "what_to_do": p[:170], "why_it_works": "Adapted to local soil and seasonal moisture.", "timing": "Immediate", "cost": "Low"} for i, p in enumerate(pts or [raw[:160]], 1)],
        "timeline": ["Day 1: Scout plot baseline cleanly.", "Day 2-3: Apply top low-cost measure.", "Day 5: Verify outcome with extension check."],
        "sms_digest": f"AGRONOVA: {(pts[0] if pts else raw)[:145]} Verify locally with extension office.",
        "raw_before": raw[:240], "safety_note": "Verify sprays or dosages with local KVK / MoFA / Extension Officer.",
    }


def call_gemini_live(api_key: str, model: str, sys_msg: str, usr_msg: str, temp: float, max_tok: int, model_pool: list[str]) -> tuple[dict | None, str, str, float]:
    t0 = time.perf_counter()
    chain = [model] + [m for m in model_pool if m != model][:3]
    err = ""
    for cand in chain:
        if genai_modern is not None:
            for use_temp in (True, False):
                try:
                    client = genai_modern.Client(api_key=api_key)
                    kwargs = {"system_instruction": sys_msg, "max_output_tokens": max_tok, "response_mime_type": "application/json"}
                    if use_temp:
                        kwargs["temperature"] = temp
                    resp = client.models.generate_content(model=cand, contents=usr_msg, config=genai_types.GenerateContentConfig(**kwargs))
                    if getattr(resp, "text", "").strip():
                        return parse_json_response(resp.text), resp.text, cand, round(time.perf_counter() - t0, 2)
                except Exception as exc:
                    err = str(exc)
                    if use_temp and any(k in err.lower() for k in ("temperature", "unsupported", "invalid_argument")):
                        continue
                    break
        for use_temp in (True, False):
            try:
                gen_cfg = {"maxOutputTokens": max_tok, "responseMimeType": "application/json"}
                if use_temp:
                    gen_cfg["temperature"] = temp
                r = requests.post(
                    f"https://generativelanguage.googleapis.com/v1beta/models/{cand}:generateContent",
                    params={"key": api_key},
                    json={"system_instruction": {"parts": [{"text": sys_msg}]}, "contents": [{"parts": [{"text": usr_msg}]}], "generationConfig": gen_cfg},
                    timeout=20,
                )
                if r.ok:
                    raw = r.json()["candidates"][0]["content"]["parts"][0]["text"]
                    return parse_json_response(raw), raw, cand, round(time.perf_counter() - t0, 2)
                err = f"HTTP {r.status_code}: {r.text[:140]}"
                if not (use_temp and r.status_code == 400):
                    break
            except Exception as exc:
                err = str(exc)
                break
        if genai_legacy is not None:
            try:
                genai_legacy.configure(api_key=api_key)
                resp = genai_legacy.GenerativeModel(model_name=cand, system_instruction=sys_msg).generate_content(usr_msg, generation_config={"temperature": temp, "max_output_tokens": max_tok})
                if getattr(resp, "text", "").strip():
                    return parse_json_response(resp.text), resp.text, cand, round(time.perf_counter() - t0, 2)
            except Exception as exc:
                err = str(exc)
    return None, err or "Gemini request failed", chain[-1], round(time.perf_counter() - t0, 2)


# ------------------------------------------------------------------------------
# WORKBENCH CSS: FORCES CLEAN LIGHT & DARK CONTRAST REGARDLESS OF OS DARK PREF
# ------------------------------------------------------------------------------


def theme_vars(dark: bool) -> dict:
    return (
        {"bg": "#0B110D", "card": "#131D16", "soft": "#1A291F", "ink": "#EAF1EC", "muted": "#98AF9F", "accent": "#4ADE80", "deep": "#166534", "border": "rgba(234,241,236,0.14)", "warn": "#FBBF24", "risk": "#F87171"}
        if dark else
        {"bg": "#F6F8F5", "card": "#FFFFFF", "soft": "#EDF1EA", "ink": "#112217", "muted": "#4C6454", "accent": "#14532D", "deep": "#14532D", "border": "rgba(17,34,23,0.12)", "warn": "#B45309", "risk": "#B91C1C"}
    )


def inject_workbench_css(dark: bool):
    T = theme_vars(dark)
    cs = "dark" if dark else "light"
    render_html(f"""
    <style>
      :root, [data-testid="stAppViewContainer"], [data-testid="stApp"] {{ color-scheme: {cs}; }}
      [data-testid="stAppViewContainer"], [data-testid="stApp"], [data-testid="stMain"] {{ background-color: {T['bg']} !important; color: {T['ink']} !important; }}
      [data-testid="stSidebar"] {{ background: {T['soft']} !important; border-right: 1px solid {T['border']} !important; }}
      [data-testid="stMain"] .block-container {{ max-width: 1260px !important; padding-top: 3.15rem !important; }}
      [data-testid="stMain"] p, [data-testid="stMain"] span, [data-testid="stMain"] h1, [data-testid="stMain"] h2, [data-testid="stMain"] h3, [data-testid="stMain"] label, [data-testid="stSidebar"] * {{ color: {T['ink']} !important; }}
      [data-testid="stHeader"] {{ background: transparent !important; }}
      [data-testid="stHeader"] [data-testid="stAppDeployButton"] span, [data-testid="stHeader"] button {{ color: {T['ink']} !important; }}
      [data-testid="stMainMenuPopover"], [data-testid="stMainMenuPopover"] *, div[data-baseweb="popover"], div[data-baseweb="popover"] ul {{ background: {T['card']} !important; color: {T['ink']} !important; border: 1px solid {T['border']} !important; }}

      /* Native Buttons, Expanders, Alerts & Tabs (Light & Dark OS-Safe) */
      [data-testid="stBaseButton-primary"], button[kind="primary"] {{ background: {T['deep']} !important; border: none !important; border-radius: 10px !important; }}
      [data-testid="stBaseButton-primary"] *, button[kind="primary"] * {{ color: #FFFFFF !important; -webkit-text-fill-color: #FFFFFF !important; font-weight: 700 !important; }}
      [data-testid="stBaseButton-secondary"], button[kind="secondary"],
      [data-testid="stDownloadButton"] button, [data-testid="stButtonGroup"] button {{
        background: {T['card']} !important; background-color: {T['card']} !important;
        color: {T['ink']} !important; border: 1px solid {T['border']} !important; border-radius: 10px !important;
      }}
      [data-testid="stBaseButton-secondary"] *, button[kind="secondary"] *, [data-testid="stButtonGroup"] button * {{
        color: {T['ink']} !important; -webkit-text-fill-color: {T['ink']} !important;
      }}
      [data-testid="stExpander"], [data-testid="stAlert"], [data-testid="stMetric"] {{
        background: {T['card']} !important; color: {T['ink']} !important; border: 1px solid {T['border']} !important; border-radius: 12px !important;
      }}
      [data-testid="stAlert"] *, [data-testid="stExpander"] summary, [data-testid="stExpander"] summary * {{ background: transparent !important; color: {T['ink']} !important; }}

      /* React Aria + BaseWeb Inputs, Textareas & Checkboxes */
      [data-testid="stSelectbox"] .react-aria-ComboBox [role="group"],
      [data-testid="stSelectbox"] [data-baseweb="select"] > div,
      [data-testid="stTextInputRootElement"],
      [data-testid="stTextArea"] [data-baseweb="textarea"],
      [data-testid="stTextArea"] [data-baseweb="base-input"],
      [data-testid="stTextArea"] textarea,
      [data-baseweb="select"] > div, [data-baseweb="input"], [data-baseweb="base-input"] {{
        background: {T['card']} !important; background-color: {T['card']} !important;
        color: {T['ink']} !important; border: 1px solid {T['border']} !important; border-radius: 10px !important;
      }}
      [data-testid="stSelectbox"] *, [data-testid="stTextInputRootElement"] input, [data-testid="stTextArea"] textarea {{
        color: {T['ink']} !important; -webkit-text-fill-color: {T['ink']} !important; opacity: 1 !important;
      }}
      [data-baseweb="checkbox"] > span:first-of-type,
      [data-testid="stCheckbox"] label > span:first-child {{
        background: {T['card']} !important; background-color: {T['card']} !important; border: 1.5px solid {T['muted']} !important;
      }}
      [data-baseweb="checkbox"]:has(input:checked) > span:first-of-type,
      [data-testid="stCheckbox"] label:has(input:checked) > span:first-child {{
        background: {T['accent']} !important; background-color: {T['accent']} !important; border-color: {T['accent']} !important;
      }}
      [data-testid="stTabs"] [role="tablist"] button {{ background: transparent !important; color: {T['ink']} !important; }}
      [data-testid="stRadio"] [data-baseweb="radio"] > div:first-child {{
        background-color: {T['card']} !important; border: 1.5px solid {T['accent']} !important;
      }}
      [data-testid="stRadio"] label:has(input:not(:checked)) > div:first-child > div {{ background: transparent !important; }}
      [data-testid="stMain"] code {{ background: {T['soft']} !important; color: {T['ink']} !important; border: 1px solid {T['border']}; border-radius: 6px; padding: 1px 6px; }}

      .wb-card {{ background: {T['card']}; border: 1px solid {T['border']}; border-radius: 14px; padding: 1rem 1.15rem; margin-bottom: 0.75rem; }}
      .wb-row {{ display: grid; grid-template-columns: 0.92fr 1.08fr; gap: 14px; padding: 0.85rem 1rem; background: {T['card']}; border: 1px solid {T['border']}; border-radius: 12px; margin-bottom: 0.55rem; }}
      .wb-why {{ background: {T['soft']}; border-radius: 10px; padding: 0.6rem 0.85rem; font-size: 0.87rem; }}
      .wb-sms {{ background: {T['soft']}; border: 1px dashed {T['accent']}; border-radius: 12px; padding: 0.9rem 1.05rem; margin: 0.65rem 0; font-family: ui-monospace, monospace; font-size: 0.84rem; }}
      .wb-tag {{ display: inline-block; padding: 2px 9px; border-radius: 6px; font-size: 0.74rem; font-weight: 700; background: {T['soft']}; border: 1px solid {T['border']}; margin-right: 6px; }}
      .wb-kicker {{ font-size: 0.71rem; font-weight: 800; letter-spacing: 0.7px; text-transform: uppercase; color: {T['accent']} !important; }}
      .wb-tbl {{ width: 100%; border-collapse: collapse; font-size: 0.84rem; }}
      .wb-tbl th, .wb-tbl td {{ padding: 0.52rem 0.65rem; border-bottom: 1px solid {T['border']}; text-align: left; vertical-align: top; }}
      @media (max-width: 820px) {{
        [data-testid="stMain"] .block-container {{ padding-top: 3.1rem !important; }}
        .wb-row {{ grid-template-columns: 1fr !important; }}
      }}
    </style>
    """)


def sync_theme():
    ctx_t = getattr(getattr(getattr(st, "context", None), "theme", None), "type", None)
    if ctx_t in ("light", "dark") and ctx_t != st.session_state.get("_ctx_t"):
        st.session_state._ctx_t = ctx_t
        st.session_state.dark_mode = (ctx_t == "dark")


# ------------------------------------------------------------------------------
# SESSION INIT & PARTNER WELCOME HOOK (?view=welcome + welcome_page.py)
# ------------------------------------------------------------------------------

_p0 = PILOT_PRESETS["Ramesh · India"]
for _k, _v in {
    "dark_mode": False, "persona_key": "Ramesh · India", "farm_profile": dict(_p0),
    "active_pillar": _p0["pillar"], "pillar_sb": _p0["pillar"], "question_box": _p0["prompt"], "temp_val": 0.20,
    "depth_choice": "Standard (350 tok)", "sms_focus": False, "weather": None,
    "current_plan": None, "current_meta": {}, "telemetry_logs": [], "checklist_history": [],
}.items():
    if _k not in st.session_state:
        st.session_state[_k] = _v

if st.query_params.get("view") == "welcome" and (APP_DIR / "welcome_page.py").is_file():
    try:
        import welcome_page  # type: ignore
        if hasattr(welcome_page, "render_welcome_screen") and not st.session_state.get("_welcome_done"):
            if welcome_page.render_welcome_screen():
                st.session_state["_welcome_done"] = True
                st.rerun()
            st.stop()
    except Exception:
        pass


def load_persona(key: str):
    p = PILOT_PRESETS[key]
    st.session_state.persona_key = key
    st.session_state.farm_profile = dict(p)
    st.session_state.active_pillar = p["pillar"]
    st.session_state.pillar_sb = p["pillar"]
    st.session_state.question_box = p["prompt"]
    st.session_state.weather = None


def main():
    sync_theme()
    dark = bool(st.session_state.dark_mode)
    inject_workbench_css(dark)
    T = theme_vars(dark)
    prof = st.session_state.farm_profile

    with st.sidebar:
        st.markdown("**Farm Context & Plot Details**")
        prof["country"] = st.selectbox("Country Pilot", ["India", "Ghana", "Canada", "Kenya", "Brazil", "Other"], index=["India", "Ghana", "Canada", "Kenya", "Brazil", "Other"].index(prof["country"]) if prof["country"] in ["India", "Ghana", "Canada", "Kenya", "Brazil", "Other"] else 0)
        prof["region"] = st.text_input("District / Agro-Zone", value=prof["region"])
        prof["season"] = st.text_input("Sowing Month / Season", value=prof["season"])
        soils = ["Sandy Aridisol", "Savanna Sandy-Loam", "Silt Loam", "Compacted Red Clay", "Deltaic Clay Loam", "Acidic Red Ferralsol"]
        prof["soil"] = st.selectbox("Soil Texture", soils, index=soils.index(prof["soil"]) if prof["soil"] in soils else 0)
        stages = ["Pre-Sowing", "Vegetative", "Flowering", "Harvest"]
        prof["crop_stage"] = st.selectbox("Crop Stage", stages, index=stages.index(prof["crop_stage"]) if prof["crop_stage"] in stages else 0)
        prof["farm_scale"] = st.selectbox("Scale", ["Smallholder (1-3 acres)", "Smallholder (3 acres)", "Medium Plot (10 hectares)", "Medium Plot (25 acres)"], index=0)
        prof["language"] = st.selectbox("Preferred Language", ["English", "Hindi (Plain)", "Marathi (Plain)", "Tamil (Plain)", "Twi / Ghanaian English", "French", "Swahili", "Portuguese"], index=0)
        st.divider()
        key_ov = st.text_input("GEMINI_API_KEY Override", type="password", placeholder="Uses Secrets / .env if set")
        if st.button("Reset Telemetry", width="stretch"):
            st.session_state.telemetry_logs, st.session_state.checklist_history, st.session_state.current_plan = [], [], None
            st.rerun()

    api_key = resolve_api_key(key_ov)
    model_pool = discover_live_models(api_key)

    # Top Compact Masthead + Built-In Pilot Switcher (No cramped sidebar needed on load)
    top_l, top_r = st.columns([2.2, 1.3], gap="medium")
    with top_l:
        av = icon_img(prof.get("avatar", "farmer_ramesh.png"), prof["farmer_name"], px=46)
        render_html(f"""
        <div style="display:flex; align-items:center; gap:12px;">
          {av}
          <div>
            <div class="wb-kicker">AGRONOVA AI · REGIONAL FIELD AGRONOMY WORKBENCH</div>
            <div style="font-size:1.38rem; font-weight:900; letter-spacing:-0.4px;">{html.escape(prof['farmer_name'])} · {html.escape(prof['country'])} ({html.escape(prof['soil'])})</div>
          </div>
        </div>
        """)
    with top_r:
        tc1, tc2 = st.columns([1.5, 1.0], gap="small")
        def _on_pilot_bar():
            load_persona(st.session_state.pilot_top_sb)
        tc1.selectbox("Active Pilot Profile", list(PILOT_PRESETS.keys()), index=list(PILOT_PRESETS.keys()).index(st.session_state.persona_key), key="pilot_top_sb", on_change=_on_pilot_bar, label_visibility="collapsed")
        tc2.toggle("Dark Mode", key="dark_mode")

    tab_desk, tab_val, tab_tel = st.tabs(["Field Advisory Desk", "15 FA1 Prompts & 6-Country Validation", "Usage Telemetry & Checklist Audit"])

    # --------------------------------------------------------------------------
    # TAB 1: WIDE SPLIT-RAIL WORKBENCH
    # --------------------------------------------------------------------------
    with tab_desk:
        left_col, right_col = st.columns([0.95, 1.25], gap="large")

        with left_col:
            st.markdown("**1. Agronomy Pillar & FA1 Prompt Presets**")
            def _on_pillar():
                np = st.session_state.pillar_sb
                st.session_state.active_pillar = np
                st.session_state.temp_val = PILLARS[np]["temp"]

            st.selectbox("Select Agronomy Module", list(PILLARS.keys()), key="pillar_sb", on_change=_on_pillar, label_visibility="collapsed")
            cur_p = st.session_state.active_pillar
            render_html(f'<div class="wb-card" style="display:flex; align-items:center; gap:10px;">{icon_img(PILLARS[cur_p]["icon"], cur_p, px=36)}<div><strong>{html.escape(cur_p)}</strong><div style="font-size:0.82rem; opacity:0.85;">{html.escape(PILLARS[cur_p]["focus"])}</div></div></div>')

            matching_fa1 = [x for x in FA1_PROMPT_LIBRARY if x["pillar"] == cur_p]
            fp1, fp2 = st.columns([2.1, 1.0], gap="small")
            fa1_pick = fp1.selectbox("FA1 Scenario Presets", ["Custom / Pilot Query"] + [f"{x['id']} · {x['region']}" for x in matching_fa1], label_visibility="collapsed")
            if fp2.button("Load Preset", width="stretch") and fa1_pick != "Custom / Pilot Query":
                code = fa1_pick.split(" · ")[0]
                st.session_state.question_box = next(x["prompt"] for x in matching_fa1 if x["id"] == code)
                st.rerun()

            st.text_area("2. Farmer Question (Location, Stage, Soil Symptoms)", key="question_box", height=94)

            c_m, c_t = st.columns([1.25, 1.0], gap="small")
            model_sel = c_m.selectbox("Gemini Model (Live)", model_pool, index=0)
            c_t.slider("Temperature", 0.0, 1.0, key="temp_val", step=0.05)

            c_d, c_s = st.columns([1.25, 1.0], gap="small")
            c_d.selectbox("Response Budget", ["SMS Digest (120 tok)", "Standard (350 tok)", "Deep Guide (850 tok)"], key="depth_choice")
            c_s.checkbox("Prioritize SMS <=120t", key="sms_focus")

            b1, b2 = st.columns(2, gap="small")
            run_live = b1.button("Generate Plan", type="primary", width="stretch")
            run_sample = b2.button("Load Region Sample", width="stretch")

            if st.button("Fetch 5-Day Live Weather", width="stretch"):
                lat, lon = prof.get("lat_lon", (26.29, 73.02))
                wx = fetch_5day_forecast(lat, lon, prof.get("city", prof["region"]))
                if wx:
                    st.session_state.weather = wx
                    st.toast(f"Loaded 5-day weather for {wx['city']}: {wx['temp_c']}C")

            if st.session_state.weather:
                wx = st.session_state.weather
                st.caption(f"**{wx['city']} Now:** {wx['temp_c']}°C · {wx['humidity']}% RH · {wx['wind_kmh']} km/h")
                df_w = pd.DataFrame(wx["days"])
                base = alt.Chart(df_w).encode(x=alt.X("Day:N", title=None))
                bars = base.mark_bar(color="#0284C7", opacity=0.45, cornerRadiusTopLeft=4, cornerRadiusTopRight=4).encode(y=alt.Y("Rain_mm:Q", title="Rain (mm)"))
                line = base.mark_line(color=T["accent"], point=True, strokeWidth=2.4).encode(y=alt.Y("Max_C:Q", title="Max Temp (°C)"))
                chart = alt.layer(bars, line).resolve_scale(y="independent").properties(height=155, background="transparent").configure_axis(labelColor=T["ink"], titleColor=T["muted"], gridColor=T["border"]).configure_view(stroke=None)
                st.altair_chart(chart, width="stretch")

        tok_limit = 180 if "120" in st.session_state.depth_choice else (850 if "850" in st.session_state.depth_choice else 500)
        if run_sample:
            sk = st.session_state.persona_key if st.session_state.persona_key in GROUNDED_SAMPLES else "Ramesh · India"
            sys_m, usr_m = build_agronova_prompts(prof, cur_p, st.session_state.question_box, st.session_state.weather, st.session_state.sms_focus)
            st.session_state.current_plan = GROUNDED_SAMPLES[sk]
            st.session_state.current_meta = {"source": f"Grounded Reference ({sk})", "prompt": f"[SYSTEM]\n{sys_m}\n\n[USER]\n{usr_m}"}
            st.rerun()

        if run_live:
            if not api_key:
                st.warning("No GEMINI_API_KEY found. Add one in the sidebar/.env/Secrets, or click 'Load Region Sample' to inspect structured outputs.")
            else:
                sys_m, usr_m = build_agronova_prompts(prof, cur_p, st.session_state.question_box, st.session_state.weather, st.session_state.sms_focus)
                with st.spinner(f"Running {model_sel} for {prof['country']}..."):
                    plan, raw, used_m, dt_s = call_gemini_live(api_key, model_sel, sys_m, usr_m, st.session_state.temp_val, tok_limit, model_pool)
                if plan:
                    st.session_state.current_plan = plan
                    st.session_state.current_meta = {"source": f"Live · {used_m} ({dt_s}s)", "prompt": f"[SYSTEM]\n{sys_m}\n\n[USER]\n{usr_m}"}
                    st.session_state.telemetry_logs.insert(0, {"Time": datetime.now().strftime("%H:%M:%S"), "Country": prof["country"], "Pillar": cur_p, "Model": used_m, "Temp": st.session_state.temp_val, "Latency_s": dt_s, "Status": "OK"})
                    st.rerun()
                else:
                    st.session_state.telemetry_logs.insert(0, {"Time": datetime.now().strftime("%H:%M:%S"), "Country": prof["country"], "Pillar": cur_p, "Model": used_m, "Temp": st.session_state.temp_val, "Latency_s": dt_s, "Status": f"ERR: {raw[:65]}"})
                    st.error(f"Gemini API error: {raw}")

        with right_col:
            plan = st.session_state.current_plan
            if not plan:
                render_html(f"""
                <div class="wb-card" style="padding:1.8rem;">
                  <div class="wb-kicker">READY FOR FIELD EXECUTION</div>
                  <h3 style="margin:0.35rem 0;">Structured What + Why Advisory Canvas</h3>
                  <p style="font-size:0.92rem; opacity:0.86;">Switch pilot countries above (<strong>India</strong>, <strong>Ghana</strong>, <strong>Canada</strong>) or load any of the 15 FA1 prompts on the left, then click <strong>Generate Gemini Plan</strong> or <strong>Load Region Sample</strong> to inspect plain-language actions, causal reasoning, formatting diff, and the 120-token offline SMS receipt.</p>
                </div>
                """)
            else:
                meta = st.session_state.current_meta
                risk = plan.get("risk_level", "Moderate")
                r_col = T["risk"] if "High" in risk else (T["warn"] if "Moderate" in risk else T["accent"])
                render_html(f"""
                <div class="wb-card">
                  <div style="display:flex; justify-content:space-between; flex-wrap:wrap; gap:6px; align-items:center;">
                    <span class="wb-kicker">{html.escape(meta.get('source', 'Advisory'))} · {html.escape(plan.get('authority_source', prof['authority']))}</span>
                    <span class="wb-tag" style="color:{r_col} !important;">Risk: {html.escape(risk)}</span>
                  </div>
                  <h3 style="margin:0.3rem 0 0.25rem 0;">{html.escape(plan.get('headline', 'Field Plan'))}</h3>
                  <div style="font-size:0.92rem;">{html.escape(plan.get('quick_verdict', ''))}</div>
                </div>
                """)

                v_mode = st.radio("View Mode", ["Action + Why", "Before vs. After Diff", "Prompt & JSON"], horizontal=True, label_visibility="collapsed")
                if v_mode == "Before vs. After Diff":
                    d1, d2 = st.columns(2, gap="small")
                    d1.markdown("**Before (Raw Unformatted Prose)**")
                    d1.info(plan.get("raw_before", "Generic multi-sentence prose without regional focus or clear reasons."))
                    d2.markdown("**After (Cleaned What -> Why)**")
                    d2.success("\n\n".join(f"**{r['title']}:** {r['what_to_do']} *(Why: {r['why_it_works']})*" for r in plan.get("recommendations", [])))
                elif v_mode == "Prompt & JSON":
                    st.code(meta.get("prompt", ""), language="xml")
                    st.json(plan)
                else:
                    for idx, rec in enumerate(plan.get("recommendations", []), 1):
                        render_html(f"""
                        <div class="wb-row">
                          <div>
                            <span class="wb-tag">0{idx} · {html.escape(rec.get('timing', 'Immediate'))}</span>
                            <div style="font-weight:800; font-size:0.98rem; margin:0.35rem 0 0.25rem 0;">{html.escape(rec.get('title', ''))}</div>
                            <div style="font-size:0.87rem;">{html.escape(rec.get('what_to_do', ''))}</div>
                            <div style="font-size:0.77rem; opacity:0.78; margin-top:0.3rem;">Cost Fit: {html.escape(rec.get('cost', 'Low'))}</div>
                          </div>
                          <div class="wb-why">
                            <strong>Agronomic Why:</strong><br/>{html.escape(rec.get('why_it_works', ''))}
                          </div>
                        </div>
                        """)

                    tl_items = "".join(f"<li>{html.escape(t)}</li>" for t in plan.get("timeline", []))
                    if tl_items:
                        render_html(f'<div class="wb-card"><div class="wb-kicker" style="margin-bottom:0.3rem;">EXECUTION WINDOW</div><ul style="margin:0; padding-left:1.15rem; font-size:0.86rem;">{tl_items}</ul></div>')

                sms = plan.get("sms_digest", "")
                w_cnt = len(sms.split())
                render_html(f'<div class="wb-sms"><div class="wb-kicker" style="margin-bottom:0.25rem;">OFFLINE FEATURE-PHONE SMS ({w_cnt} words · ~{int(round(w_cnt*1.32))} tokens)</div>{html.escape(sms)}</div>')
                st.warning(f"Safety & KVK Verification: {plan.get('safety_note', 'Verify spray ratios with local extension officer.')}")

                ex1, ex2 = st.columns(2, gap="small")
                md_out = "\n".join([f"# {plan.get('headline','')}", f"**Region:** {prof['country']} · {prof['region']}", *[f"- **{r['title']}:** {r['what_to_do']} (Why: {r['why_it_works']})" for r in plan.get("recommendations", [])], f"\nSMS: {sms}"])
                ex1.download_button("Download Advisory (.md)", md_out, file_name="agronova_advisory.md", mime="text/markdown", width="stretch")
                ex2.download_button("Download SMS (.txt)", sms, file_name="agronova_sms.txt", mime="text/plain", width="stretch")

                with st.expander("5-Point Quality Evaluation Checklist (Step 5 · FA2)", expanded=False):
                    chk_vals = [st.checkbox(f"{lbl}: {desc}", value=True, key=f"fchk_{i}_{len(st.session_state.checklist_history)}") for i, (lbl, desc) in enumerate(FEEDBACK_QUESTIONS)]
                    r_note = st.text_input("Extension Cross-Check Note", key=f"fnote_{len(st.session_state.checklist_history)}", placeholder="Confirmed drought crops against ICAR / MoFA / OMAFRA...")
                    if st.button("Save Checklist Rating -> Telemetry", width="stretch"):
                        score = sum(1 for c in chk_vals if c)
                        st.session_state.checklist_history.append({"Time": datetime.now().strftime("%H:%M:%S"), "Country": prof["country"], "Pillar": cur_p, "Headline": plan.get("headline", ""), "Score": f"{score}/5", "Pct": score * 20, "Note": r_note.strip() or "Verified"})
                        st.toast(f"Saved {score}/5 checklist rating.")

    # --------------------------------------------------------------------------
    # TAB 2: ALL 15 FA1 PROMPTS + 6-COUNTRY GROUNDED VALIDATION MATRIX (THEME-SAFE TABLES)
    # --------------------------------------------------------------------------
    with tab_val:
        st.markdown("### All 15 FA1 Engineered Prompts (`1A` to `5C`)")
        fa1_rows = "".join(f"<tr><td><strong>{x['id']}</strong></td><td>{html.escape(x['pillar'])}</td><td>{html.escape(x['region'])}</td><td>{html.escape(x['summary'])}</td></tr>" for x in FA1_PROMPT_LIBRARY)
        render_html(f'<div class="wb-card" style="overflow-x:auto;"><table class="wb-tbl"><thead><tr><th>ID</th><th>Pillar</th><th>Region</th><th>Expected Grounded Behavior</th></tr></thead><tbody>{fa1_rows}</tbody></table></div>')

        st.markdown("### Multi-Region Grounded Validation & Refinement Ledger (`India · Ghana · Canada + FA1`)")
        val_data = [
            ("India (Rajasthan Aug)", "ICAR / CAZRI Jodhpur", "Zero urea pushed in dry sand", "Added Bajra/Guar/Moong What+Why format"),
            ("Ghana (Tamale Maize)", "Ghana MoFA / CSIR-SARI", "Botanical neem + ash before larvicide", "Added tied-ridging for erratic rain breaks"),
            ("Canada (Ontario -2C)", "AAFC / OMAFRA", "Zero freeze foliar sprays advised", "Pre-dusk bare alley wetting + row cover"),
            ("Kenya (Kitui Clay)", "KALRO / FAO", "Avoided acidifying ammonium sulfate", "Added 20cm Zai water-harvesting pits"),
            ("India (TN Paddy)", "TNAU / KVK", "T=0.15 stopped fabricated ml/L sprays", "Pheromone traps + dusk 3% neem priority"),
            ("Brazil (Bahia Cerrado)", "EMBRAPA", "Test-calibrated dolomitic lime", "Soy + Brachiaria zero-till straw armor"),
        ]
        val_rows = "".join(f"<tr><td><strong>{p}</strong></td><td>{s}</td><td>{c}</td><td>{r}</td></tr>" for p, s, c, r in val_data)
        render_html(f'<div class="wb-card" style="overflow-x:auto;"><table class="wb-tbl"><thead><tr><th>Pilot</th><th>Trusted Source</th><th>Safety Stress Check</th><th>Refinement</th></tr></thead><tbody>{val_rows}</tbody></table></div>')

    # --------------------------------------------------------------------------
    # TAB 3: USAGE MONITORING & 5-POINT TELEMETRY LOGS
    # --------------------------------------------------------------------------
    with tab_tel:
        m1, m2, m3 = st.columns(3, gap="medium")
        m1.metric("Live Gemini Calls", len(st.session_state.telemetry_logs))
        m2.metric("Completed Checklists", len(st.session_state.checklist_history))
        avg_s = f"{sum(x['Pct'] for x in st.session_state.checklist_history)//len(st.session_state.checklist_history)}%" if st.session_state.checklist_history else "—"
        m3.metric("Avg Validation Quality", avg_s)

        if st.session_state.telemetry_logs:
            df_t = pd.DataFrame(st.session_state.telemetry_logs)
            st.dataframe(df_t, width="stretch", hide_index=True)
            st.download_button("Export Telemetry (.csv)", df_t.to_csv(index=False), file_name="agronova_telemetry.csv", mime="text/csv")
        else:
            st.info("Clean session (0 live calls logged). Generate a Gemini advisory in Tab 1 to inspect real latency and region counts.")

        if st.session_state.checklist_history:
            df_c = pd.DataFrame(st.session_state.checklist_history)
            st.dataframe(df_c, width="stretch", hide_index=True)
            st.download_button("Export Checklist Audit (.csv)", df_c.to_csv(index=False), file_name="agronova_checklist.csv", mime="text/csv")


if __name__ == "__main__":
    main()
