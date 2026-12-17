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
    import google.generativeai as genai_legacy
except Exception:
    genai_legacy = None

try:
    from google import genai as genai_modern
    from google.genai import types as genai_types
except Exception:
    genai_modern = None
    genai_types = None

load_dotenv()

APP_DIR = Path(__file__).resolve().parent
ASSETS_DIR = APP_DIR / "assets"
ICON_3D_DIR = ASSETS_DIR / "3d"

st.set_page_config(
    page_title="AgroNova AI — Smart Farming Assistant",
    page_icon="🌱",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ------------------------------------------------------------------------------
# DOMAIN KNOWLEDGE: 5 PILLARS, 6 GLOBAL PILOT PRESETS, OUTPUT SCHEMA & CHECKLIST
# ------------------------------------------------------------------------------

PILLARS = [
    {
        "id": "Crop Planner",
        "code": "1A",
        "title": "Crop Planner",
        "sub": "Seasonal Varieties",
        "icon": "icon_crop.png",
        "default_temp": 0.25,
        "goal_hint": "Recommend drought/frost-resilient varieties matched to soil texture, sowing month, and water access.",
    },
    {
        "id": "Soil & Nutrient",
        "code": "2A",
        "title": "Soil & Nutrient",
        "sub": "Compost & NPK",
        "icon": "icon_soil.png",
        "default_temp": 0.20,
        "goal_hint": "Balance organic matter, moisture retention, and NPK timing without unsafe over-fertilization.",
    },
    {
        "id": "Pest & IPM",
        "code": "3A",
        "title": "Pest & IPM",
        "sub": "Safe Bio-Control",
        "icon": "icon_pest.png",
        "default_temp": 0.15,
        "goal_hint": "Prioritize cultural, biological, and trap controls first; guard against hallucinated pesticide ratios.",
    },
    {
        "id": "Weather & SMS",
        "code": "4A",
        "title": "Weather & SMS",
        "sub": "Heat & Frost Alerts",
        "icon": "icon_weather.png",
        "default_temp": 0.20,
        "goal_hint": "Turn live temperature and rainfall risk into 48-hour protective actions plus a 120-token offline SMS.",
    },
    {
        "id": "Sustainability",
        "code": "5A",
        "title": "Sustainability",
        "sub": "Water & Rotation",
        "icon": "icon_sustain.png",
        "default_temp": 0.45,
        "goal_hint": "Design climate-smart intercropping, mulching, and micro-irrigation matched to SDG 2 and SDG 13.",
    },
]

PILOT_PRESETS = {
    "Ramesh (India)": {
        "farmer_name": "Ramesh Patel",
        "country": "India",
        "region": "Rajasthan (Jodhpur-Jaisalmer)",
        "season": "August (Late Kharif)",
        "soil": "Sandy Aridisol",
        "crop_stage": "Pre-Sowing",
        "farm_scale": "Smallholder (1-3 acres)",
        "farming_pref": "Drought-Resilient & Low-Input",
        "language": "English",
        "city_weather": "Jodhpur",
        "lat_lon": (26.29, 73.02),
        "avatar": "farmer_ramesh.png",
        "authority": "ICAR / CAZRI Jodhpur",
        "pillar": "Crop Planner",
        "prompt": "What to grow in Rajasthan in August?",
    },
    "Kwame (Ghana)": {
        "farmer_name": "Kwame Mensah",
        "country": "Ghana",
        "region": "Northern Region (Tamale)",
        "season": "Early-Mid Rainy Onset",
        "soil": "Savanna Sandy-Loam",
        "crop_stage": "Vegetative",
        "farm_scale": "Smallholder (3 acres)",
        "farming_pref": "Smallholder Organic IPM",
        "language": "English",
        "city_weather": "Tamale",
        "lat_lon": (9.40, -0.84),
        "avatar": "farmer_kwame.png",
        "authority": "Ghana MoFA / CSIR-SARI",
        "pillar": "Pest & IPM",
        "prompt": "Maize leaves have window-pane feeding and erratic rain in Northern Ghana; what safe steps protect yield?",
    },
    "Claire (Canada)": {
        "farmer_name": "Claire Tremblay",
        "country": "Canada",
        "region": "Southern Ontario (Guelph)",
        "season": "Late Spring (-2C Frost Risk)",
        "soil": "Silt Loam",
        "crop_stage": "Vegetative",
        "farm_scale": "Medium Plot (25 acres)",
        "farming_pref": "Climate-Smart Moisture Retention",
        "language": "English",
        "city_weather": "Guelph",
        "lat_lon": (43.54, -80.25),
        "avatar": "farmer_claire.png",
        "authority": "AAFC / OMAFRA Ontario",
        "pillar": "Weather & SMS",
        "prompt": "Sudden -2C night frost forecast for Southern Ontario tender crops; give 48-hour protection actions and SMS alert.",
    },
    "Amina (Kenya)": {
        "farmer_name": "Amina Wanjiku",
        "country": "Kenya",
        "region": "Kitui County Drylands",
        "season": "Dry Transition",
        "soil": "Compacted Red Clay",
        "crop_stage": "Pre-Sowing",
        "farm_scale": "Smallholder (2 acres)",
        "farming_pref": "Rainwater Harvesting & Zai Pits",
        "language": "English",
        "city_weather": "Kitui",
        "lat_lon": (-1.37, 38.01),
        "avatar": "farmer_amina.png",
        "authority": "KALRO / FAO Drylands",
        "pillar": "Soil & Nutrient",
        "prompt": "How should I prepare hard red soil for dryland sorghum and cowpea to trap scarce rain in Kitui?",
    },
    "Kavitha (India TN)": {
        "farmer_name": "Kavitha Selvam",
        "country": "India",
        "region": "Thanjavur Delta (Tamil Nadu)",
        "season": "Humid Samba Season",
        "soil": "Deltaic Clay Loam",
        "crop_stage": "Vegetative",
        "farm_scale": "Smallholder (2.5 acres)",
        "farming_pref": "Zero-Drift Biological IPM",
        "language": "English",
        "city_weather": "Thanjavur",
        "lat_lon": (10.79, 79.14),
        "avatar": "farmer_kavitha.png",
        "authority": "TNAU / KVK Thanjavur",
        "pillar": "Pest & IPM",
        "prompt": "Spot deadhearts and stem borer moths in 30-day paddy; recommend organic IPM steps before chemicals.",
    },
    "Lucas (Brazil)": {
        "farmer_name": "Lucas Oliveira",
        "country": "Brazil",
        "region": "Western Bahia Cerrado",
        "season": "Early Wet Season",
        "soil": "Acidic Red Ferralsol",
        "crop_stage": "Pre-Sowing",
        "farm_scale": "Medium Plot (10 hectares)",
        "farming_pref": "Legume Cover & Soil Restoration",
        "language": "English",
        "city_weather": "Barreiras",
        "lat_lon": (-12.15, -45.00),
        "avatar": "farmer_lucas.png",
        "authority": "EMBRAPA / FAO Soils",
        "pillar": "Sustainability",
        "prompt": "How can I sequence soy and Brachiaria cover mulch on acidic Ferralsol without heavy chemical dependency?",
    },
}

FEEDBACK_QUESTIONS = [
    ("q1_region", "1. Is the advice specific to the input region & soil?"),
    ("q2_reasoning", "2. Does every step provide valid and logical 'Why' reasoning?"),
    ("q3_clarity", "3. Is the language simple enough for a layperson farmer?"),
    ("q4_focused", "4. Does it avoid generic filler or over-technical jargon?"),
    ("q5_safe", "5. Are input/chemical suggestions safe, realistic, and KVK-checked?"),
]

SAMPLE_ADVISORIES = {
    "Ramesh (India)": {
        "headline": "Rajasthan Late-Kharif Drought Crop Trio",
        "risk_level": "Moderate",
        "authority_source": "ICAR / CAZRI Jodhpur Verified",
        "quick_verdict": "Sow deep-rooted, short-cycle arid crops on sandy Aridisol immediately after August showers.",
        "recommendations": [
            {
                "title": "Pearl Millet (Bajra HHB-67 Improved)",
                "what_to_do": "Plant in 45 cm spaced rows at 4 cm depth right after 15+ mm rain.",
                "why_it_works": "Drought-resistant roots tap subsoil moisture fast and tolerate sandy Aridisol heat above 40C.",
                "timing_window": "Within 72 hours of rain",
                "estimated_cost": "Low ($ · Certified seed)",
                "safety_check": "Confirm district hybrid with Jodhpur KVK before seed treatment.",
            },
            {
                "title": "Cluster Bean (Guar RGC-1038)",
                "what_to_do": "Intercrop 2 rows of Guar alongside every 4 rows of Bajra without heavy urea.",
                "why_it_works": "Ideal for low-fertility sandy soil, tolerates erratic rainfall, and fixes natural nitrogen.",
                "timing_window": "Week 1 of August sowing",
                "estimated_cost": "Low ($ · Seed only)",
                "safety_check": "Use Rhizobium bio-inoculant sourced from local agri center.",
            },
            {
                "title": "Green Gram (Moong IPM 2-3)",
                "what_to_do": "Seed on lighter field strips using thin residue mulch between rows.",
                "why_it_works": "Fast 60-65 day legume finishes before October dry winds while curbing surface evaporation.",
                "timing_window": "Same-week sowing",
                "estimated_cost": "Low ($ · Dual income crop)",
                "safety_check": "Verify mosaic-tolerant lot at nearest Rajasthan Seed Outlet.",
            },
        ],
        "field_timeline": [
            {"phase": "Day 1–2", "task": "Shallow conservation furrowing to trap runoff", "water_or_input": "Compost band only"},
            {"phase": "Day 3–5", "task": "Row-sow Pearl Millet + Cluster Bean intercrop", "water_or_input": "Zero flood irrigation"},
            {"phase": "Day 25–35", "task": "Light hand weeding & residue mulch conservation", "water_or_input": "Save pond water for flowering"},
        ],
        "chart_metrics": [
            {"factor": "Drought Resilience", "score": 94, "group": "Agronomy"},
            {"factor": "Sandy Soil Fit", "score": 92, "group": "Soil"},
            {"factor": "65-Day Monsoon Fit", "score": 89, "group": "Climate"},
            {"factor": "Smallholder Cost Fit", "score": 95, "group": "Economics"},
            {"factor": "Natural Nitrogen Boost", "score": 84, "group": "Sustainability"},
        ],
        "sms_digest_under_120_tok": "AGRONOVA RAJASTHAN: Best Aug crops on sandy soil: 1) Pearl Millet (survives 42C heat & low water). 2) Cluster Bean (ideal low-water cash legume). 3) Green Gram (65-day quick harvest). Verify certified seed at nearest KVK.",
        "raw_before_excerpt": "Certainly! In August in Rajasthan, farming can be tricky due to variable monsoon precipitation profiles across arid agro-climatic zones. Farmers might want to consider multiple drought-tolerant cereal crops alongside legumes, ensuring good agricultural extension consultation and soil fertilization.",
        "safety_disclaimer": "Verify any seed dressing, fertilizer, or chemical application with your district KVK / ICAR extension officer.",
    },
    "Kwame (Ghana)": {
        "headline": "Northern Ghana Rain-Erratic Maize & Armyworm Defense",
        "risk_level": "High Risk",
        "authority_source": "Ghana MoFA / CSIR-SARI Tamale",
        "quick_verdict": "Protect vegetative maize whorls immediately with morning scouting, botanical neem sprays, and tied-ridging.",
        "recommendations": [
            {
                "title": "Hand-Pick Egg Masses & Ash-Whorl Check",
                "what_to_do": "Walk rows at 07:00 AM, crush Fall Armyworm egg batches, and apply clean fine sand/ash into early damaged whorls.",
                "why_it_works": "Disrupts young instar larvae mechanically inside the maize funnel before deeper cob tunneling begins.",
                "timing_window": "Today (06:30–08:30 AM)",
                "estimated_cost": "Zero Cash Cost",
                "safety_check": "Reserve synthetic larvicides unless >20% stand threshold confirmed by MoFA.",
            },
            {
                "title": "Cold-Pressed Neem Kernel Spray (Botanical IPM)",
                "what_to_do": "Direct fine nozzle spray directly into crop whorls rather than broad overhead fogging.",
                "why_it_works": "Azadirachtin deters feeding while sparing predatory wasps and ladybird beetles in savanna fields.",
                "timing_window": "Evening (16:30–18:00)",
                "estimated_cost": "Low ($ · Local Neem)",
                "safety_check": "Confirm dilution ratio with Tamale MoFA Extension Officer.",
            },
            {
                "title": "In-Row Tied Earth Ridging + Cowpea Intercrop",
                "what_to_do": "Build small cross-ties every 2 meters along furrows between maize ridges and interplant early cowpea.",
                "why_it_works": "Retains sudden Tamale downpours directly around root zones during multi-week dry breaks.",
                "timing_window": "Next 3 days",
                "estimated_cost": "Labor Only",
                "safety_check": "Avoid burying basal crown stems while banking soil.",
            },
        ],
        "field_timeline": [
            {"phase": "Day 1", "task": "Dawn scouting across 20 random W-transect plants", "water_or_input": "Mechanical crush + sand/ash"},
            {"phase": "Day 2", "task": "Targeted evening neem extract whorl application", "water_or_input": "Low-pressure backpack spray"},
            {"phase": "Day 4", "task": "Install cross-ties in furrows to capture rainfall", "water_or_input": "In-situ soil moisture capture"},
        ],
        "chart_metrics": [
            {"factor": "Pest Suppression", "score": 88, "group": "IPM"},
            {"factor": "Beneficial Insect Safety", "score": 96, "group": "Safety"},
            {"factor": "Rainwater Capture", "score": 90, "group": "Water"},
            {"factor": "Input Affordability", "score": 93, "group": "Economics"},
            {"factor": "Smallholder Readiness", "score": 91, "group": "Adoption"},
        ],
        "sms_digest_under_120_tok": "AGRONOVA TAMALE ALERT: 1) Check maize whorls at 7AM, crush armyworm eggs & sprinkle clean sand/ash inside funnels. 2) Apply neem spray at dusk only into whorls. 3) Make tied ridges to save erratic rain. Check severe cases with MoFA.",
        "raw_before_excerpt": "Fall Armyworm can severely damage maize crops across West Africa if untreated. Consider integrated pest management, regular inspection, biopesticides, synthetic insecticides if threshold exceeds limits, and soil moisture management during variable rainy seasons.",
        "safety_disclaimer": "Confirm economic injury thresholds and any registered spray dilution with your local Ghana MoFA / CSIR-SARI extension agent.",
    },
    "Claire (Canada)": {
        "headline": "Southern Ontario -2C Frost Protection Protocol",
        "risk_level": "High Risk",
        "authority_source": "AAFC / OMAFRA Horticultural Guide",
        "quick_verdict": "Lock heat into Ontario silt loam today with pre-dusk moisture, breathable row covers, and zero morning foliage traffic.",
        "recommendations": [
            {
                "title": "Dampen Topsoil Before 15:00 (Thermal Sink)",
                "what_to_do": "Apply light afternoon watering on bare soil alleys ahead of clear calm sky sunset if soil is dry.",
                "why_it_works": "Moist compact silt loam conducts 3x more stored daytime solar heat upward through cold radiation nights.",
                "timing_window": "Today 13:00–15:00",
                "estimated_cost": "Low ($ · Pump water)",
                "safety_check": "Never soak foliage right before dusk freezing.",
            },
            {
                "title": "Anchor Spun-Bond Row Covers Before Sunset",
                "what_to_do": "Seal breathable 17–30 g/m2 fleece blankets completely down to warm soil rims without touching tender buds.",
                "why_it_works": "Traps terrestrial long-wave radiation cleanly, maintaining 2C to 3.5C warmer air inside crop rows.",
                "timing_window": "Before 17:30 Sunset",
                "estimated_cost": "Medium ($ · Reusable hoops)",
                "safety_check": "Remove covers mid-morning once air climbs above 5C for pollination.",
            },
            {
                "title": "Suspend Foliar Nitrogen & Early Tillage",
                "what_to_do": "Postpone cultivating alleys or applying foliar sprays for 72 hours after overnight freeze warning.",
                "why_it_works": "Loose freshly disturbed soil cools rapidly by blocking heat transfer and soft lush shoots freeze faster.",
                "timing_window": "Next 72 Hours",
                "estimated_cost": "Zero Cash Cost",
                "safety_check": "Inspect frost-burned tissue at noon rather than dawn before pruning.",
            },
        ],
        "field_timeline": [
            {"phase": "14:00 Today", "task": "Light soil-alley irrigation on dry beds", "water_or_input": "Soil-thermal wetting only"},
            {"phase": "17:00 Today", "task": "Seal weighted frost blankets along windward seams", "water_or_input": "Spun-bond row covers"},
            {"phase": "09:30 Tomorrow", "task": "Vent covers gradually after ice melt stabilizes", "water_or_input": "Assess crown resilience"},
        ],
        "chart_metrics": [
            {"factor": "Heat Retention", "score": 91, "group": "Climate"},
            {"factor": "Bud Freeze Protection", "score": 94, "group": "Safety"},
            {"factor": "Silt Loam Thermal Fit", "score": 89, "group": "Soil"},
            {"factor": "Fast 48h Deployment", "score": 96, "group": "Operations"},
            {"factor": "Chemical Zero-Waste", "score": 98, "group": "Sustainability"},
        ],
        "sms_digest_under_120_tok": "AGRONOVA ONTARIO -2C FROST: 1) Water dry soil alleys before 3PM to store heat. 2) Seal breathable row covers to ground edges before dusk. 3) Do NOT cultivate soil today. Vent covers above 5C tomorrow. Check OMAFRA frost bulletin.",
        "raw_before_excerpt": "Late spring frost events around -2 degrees Celsius in Southern Ontario pose frost injury threats to emerging horticultural plants. Growers can implement microclimate frost mitigation methods such as spunbond covers, avoiding deep tillage, and moisture conductivity preparation.",
        "safety_disclaimer": "Verify orchard/horticultural frost wind-machine or sprinkler rules with OMAFRA / regional certified crop advisors.",
    },
}


# ------------------------------------------------------------------------------
# ASSET LOADERS, CACHED HTML/SVG VISUALS & STRUCTURED AI ENGINE
# ------------------------------------------------------------------------------


def render_html(raw_html: str) -> None:
    """Safe cross-version HTML renderer preserving interactive CSS without raw prose escaping."""
    cleaned = "\n".join(line.strip() for line in raw_html.splitlines() if line.strip())
    try:
        st.html(cleaned, unsafe_allow_javascript=True)
    except TypeError:
        st.html(cleaned)


@st.cache_data(show_spinner=False)
def load_3d_uri(filename: str, max_px: int = 128) -> str:
    p = ICON_3D_DIR / filename
    if not p.is_file():
        return ""
    with Image.open(p) as im:
        rgba = im.convert("RGBA")
        rgba.thumbnail((max_px, max_px), Image.Resampling.LANCZOS)
        buf = io.BytesIO()
        rgba.save(buf, format="PNG", optimize=True)
    return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode("ascii")


def img_tag(filename: str, alt: str, px: int = 64, cls: str = "asset-3d") -> str:
    uri = load_3d_uri(filename, max_px=max(px * 2, 128))
    if not uri:
        return f'<span style="font-weight:800;">{html.escape(alt[:2].upper())}</span>'
    return f'<img src="{uri}" class="{cls}" alt="{html.escape(alt)}" style="width:{px}px; height:{px}px; object-fit:contain; display:inline-block;"/>'


@st.cache_data(show_spinner=False)
def render_field_biome_svg(country: str, soil: str, crop_stage: str, temp_c: float | None, dark: bool) -> str:
    """Interactive-feel Living Agronomy Biome Dome matching soil, phenology & live weather."""
    soil_colors = {
        "Sandy Aridisol": ("#E5B769", "#C58F42"),
        "Savanna Sandy-Loam": ("#C78D52", "#9A6736"),
        "Silt Loam": ("#7A634E", "#594635"),
        "Compacted Red Clay": ("#B95A42", "#8E3D29"),
        "Deltaic Clay Loam": ("#596A57", "#3D4B3C"),
        "Acidic Red Ferralsol": ("#C96844", "#984429"),
    }
    s_top, s_bot = soil_colors.get(soil, ("#8B6D4E", "#634B35"))
    sky_top = "#0E2D38" if dark else "#CBEAFC"
    sky_bot = "#133A29" if dark else "#E6F6EC"
    rim = "#4ADE80" if dark else "#16A34A"

    # Phenology sprout height based on Crop Stage
    stage_map = {
        "Pre-Sowing": (14, "#84CC16", "Seedbed Priming"),
        "Vegetative": (42, "#22C55E", "Active Canopy"),
        "Flowering": (62, "#EAB308", "Reproductive Guard"),
        "Harvest": (68, "#F59E0B", "Grain Fill Peak"),
    }
    h_stem, top_col, stage_tag = stage_map.get(crop_stage, (36, "#22C55E", crop_stage))

    is_heat = temp_c is not None and temp_c >= 36
    is_frost = temp_c is not None and temp_c <= 2
    sky_badge = "#DC2626" if (is_heat or is_frost) else "#0284C7"
    temp_label = f"{temp_c:.1f}°C LIVE" if temp_c is not None else ("ARID MONITOR" if "India" in country or "Kenya" in country else "FIELD READY")

    svg = "\n".join(line.strip() for line in f"""
    <svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 220 245" width="188" height="210" style="display:block; margin:0 auto;">
      <defs>
        <linearGradient id="skyG" x1="0" y1="0" x2="0" y2="1"><stop offset="0%" stop-color="{sky_top}"/><stop offset="100%" stop-color="{sky_bot}"/></linearGradient>
        <linearGradient id="soilG" x1="0" y1="0" x2="0" y2="1"><stop offset="0%" stop-color="{s_top}"/><stop offset="100%" stop-color="{s_bot}"/></linearGradient>
        <clipPath id="domeC"><circle cx="110" cy="100" r="82"/></clipPath>
      </defs>
      <style>
        @keyframes swayP {{ 0%,100%{{transform:rotate(-2deg);}} 50%{{transform:rotate(2.4deg);}} }}
        @keyframes moteRise {{ 0%{{transform:translateY(8px);opacity:0.25;}} 50%{{transform:translateY(-8px);opacity:0.85;}} 100%{{transform:translateY(8px);opacity:0.25;}} }}
        .plants {{ transform-origin: 110px 142px; animation: swayP 4s ease-in-out infinite; }}
        .mote {{ animation: moteRise 3.4s ease-in-out infinite; }}
      </style>
      <g clip-path="url(#domeC)">
        <rect x="24" y="16" width="172" height="172" fill="url(#skyG)"/>
        <circle cx="152" cy="54" r="15" fill="#FDE047" opacity="0.9"/>
        <circle cx="62" cy="64" r="3" fill="{rim}" class="mote"/>
        <circle cx="96" cy="48" r="2.5" fill="#0284C7" class="mote" style="animation-delay:1s;"/>
        <circle cx="132" cy="76" r="3" fill="{rim}" class="mote" style="animation-delay:1.8s;"/>
        <g class="plants">
          <line x1="88" y1="142" x2="88" y2="{142 - int(h_stem*0.82)}" stroke="#15803D" stroke-width="3.2" stroke-linecap="round"/>
          <line x1="110" y1="142" x2="110" y2="{142 - h_stem}" stroke="#16A34A" stroke-width="3.8" stroke-linecap="round"/>
          <line x1="132" y1="142" x2="132" y2="{142 - int(h_stem*0.86)}" stroke="#15803D" stroke-width="3.2" stroke-linecap="round"/>
          <ellipse cx="80" cy="{142 - int(h_stem*0.5)}" rx="9" ry="4" transform="rotate(-24 80 {142 - int(h_stem*0.5)})" fill="#22C55E"/>
          <ellipse cx="101" cy="{142 - int(h_stem*0.65)}" rx="10" ry="4.5" transform="rotate(-22 101 {142 - int(h_stem*0.65)})" fill="#4ADE80"/>
          <ellipse cx="120" cy="{142 - int(h_stem*0.58)}" rx="10" ry="4.5" transform="rotate(24 120 {142 - int(h_stem*0.58)})" fill="#4ADE80"/>
          <circle cx="110" cy="{142 - h_stem}" r="6" fill="{top_col}"/>
          <circle cx="88" cy="{142 - int(h_stem*0.82)}" r="4.5" fill="{top_col}"/>
          <circle cx="132" cy="{142 - int(h_stem*0.86)}" r="4.5" fill="{top_col}"/>
        </g>
        <path d="M 24 140 Q 110 132 196 140 L 196 188 L 24 188 Z" fill="url(#soilG)"/>
        <path d="M 48 152 Q 88 148 128 154" fill="none" stroke="rgba(255,255,255,0.22)" stroke-width="1.8" stroke-linecap="round"/>
      </g>
      <circle cx="110" cy="100" r="82" fill="none" stroke="{rim}" stroke-width="2.4" opacity="0.88"/>
      <rect x="44" y="192" width="132" height="23" rx="11.5" fill="{sky_badge}"/>
      <text x="110" y="207" text-anchor="middle" fill="#FFFFFF" font-size="9.5" font-weight="800" font-family="sans-serif">{html.escape(temp_label)}</text>
      <text x="110" y="232" text-anchor="middle" fill="{' #A7C0AE' if dark else '#415D4B'}" font-size="10" font-weight="700" font-family="sans-serif">{html.escape(stage_tag)} · {html.escape(soil)}</text>
    </svg>""".splitlines() if line.strip())
    b64 = base64.b64encode(svg.encode("utf-8")).decode("ascii")
    return f'<img src="data:image/svg+xml;base64,{b64}" alt="Living Field Biome Dome" style="width:186px; height:auto; display:block; margin:0 auto;"/>'


@st.cache_data(show_spinner=False)
def render_validation_radar_svg(region_fit: int, safety: int, clarity: int, sms_fit: int, ground_score: int, dark: bool) -> str:
    """Crisp animated 5-axis Agronomic Quality & Safety Radar."""
    import math
    vals = [region_fit, ground_score, clarity, sms_fit, safety]
    labels = ["Region", "Why Logic", "Simple", "SMS Fit", "Safety"]
    cx, cy, max_r = 110.0, 102.0, 62.0
    pts_poly, pts_dots, axes_lines, lbl_tags = [], [], [], []
    for i, (val, lbl) in enumerate(zip(vals, labels)):
        ang = math.radians(-90 + i * 72)
        vx, vy = cx + max_r * math.cos(ang), cy + max_r * math.sin(ang)
        axes_lines.append(f'<line x1="{cx:.1f}" y1="{cy:.1f}" x2="{vx:.1f}" y2="{vy:.1f}" stroke="rgba(22,163,74,0.28)" stroke-width="1.1"/>')
        r = max_r * max(0.28, min(1.0, val / 100.0))
        px, py = cx + r * math.cos(ang), cy + r * math.sin(ang)
        pts_poly.append(f"{px:.1f},{py:.1f}")
        pts_dots.append(f'<circle cx="{px:.1f}" cy="{py:.1f}" r="3.4" fill="#16A34A"/>')
        lx, ly = cx + (max_r + 17) * math.cos(ang), cy + (max_r + 15) * math.sin(ang)
        lbl_col = "#EBF2EC" if dark else "#132A1C"
        lbl_tags.append(f'<text x="{lx:.1f}" y="{ly + 3:.1f}" text-anchor="middle" fill="{lbl_col}" font-size="9" font-weight="700" font-family="sans-serif">{lbl}</text>')
    rings = []
    for frac in (0.35, 0.68, 1.0):
        rpts = " ".join(f"{cx + max_r*frac*math.cos(math.radians(-90 + i*72)):.1f},{cy + max_r*frac*math.sin(math.radians(-90 + i*72)):.1f}" for i in range(5))
        rings.append(f'<polygon points="{rpts}" fill="none" stroke="rgba(22,163,74,0.22)" stroke-width="1"/>')
    avg = int(round(sum(vals) / len(vals)))
    svg = "\n".join(line.strip() for line in f"""
    <svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 220 245" width="188" height="210" style="display:block; margin:0 auto;">
      <style>@keyframes rB {{ 0%,100%{{opacity:0.8;transform:scale(1);}} 50%{{opacity:0.98;transform:scale(1.03);}} }} .rp{{transform-origin:{cx}px {cy}px; animation:rB 3.4s ease-in-out infinite;}}</style>
      {''.join(rings)}{''.join(axes_lines)}
      <polygon points="{' '.join(pts_poly)}" fill="rgba(22,163,74,0.26)" stroke="#16A34A" stroke-width="2.1" class="rp"/>
      {''.join(pts_dots)}{''.join(lbl_tags)}
      <rect x="42" y="192" width="136" height="23" rx="11.5" fill="#14532D"/>
      <text x="110" y="207" text-anchor="middle" fill="#FFFFFF" font-size="9.5" font-weight="800" font-family="sans-serif">{avg}% QUALITY READY</text>
      <text x="110" y="232" text-anchor="middle" fill="{' #A7C0AE' if dark else '#415D4B'}" font-size="10" font-weight="700" font-family="sans-serif">5-Point Validation Index</text>
    </svg>""".splitlines() if line.strip())
    b64 = base64.b64encode(svg.encode("utf-8")).decode("ascii")
    return f'<img src="data:image/svg+xml;base64,{b64}" alt="Validation Quality Radar" style="width:186px; height:auto; display:block; margin:0 auto;"/>'


def render_section_header(kicker: str, title: str, subtitle: str = ""):
    sub = f'<p class="sec-sub">{html.escape(subtitle)}</p>' if subtitle else ""
    leaf_svg = '<svg width="16" height="16" viewBox="0 0 18 18" xmlns="http://www.w3.org/2000/svg"><path d="M9 2C13 6 13 12 9 16C5 12 5 6 9 2Z" fill="currentColor"/></svg>'
    render_html(f"""
    <div class="sec-wrap">
      <div class="sec-divider"><span class="sec-line"></span><span class="sec-ornament">{leaf_svg}</span><span class="sec-line"></span></div>
      <div class="eyebrow" style="margin-top:0.5rem;">{html.escape(kicker)}</div>
      <h3 class="sec-title">{html.escape(title)}</h3>
      {sub}
    </div>
    """)


# ------------------------------------------------------------------------------
# THEME TOKENS & MODERN MINIMAL EDITORIAL CSS (FULL LIGHT/DARK PARITY)
# ------------------------------------------------------------------------------


def get_theme(dark: bool) -> dict:
    if dark:
        return {
            "bg": "#0C140F", "surface": "#131F18", "soft": "#1B2B21", "ink": "#EBF2EC",
            "muted": "#9BB3A2", "accent": "#4ADE80", "deep": "#14532D",
            "accent_soft": "rgba(74, 222, 128, 0.14)", "amber": "#FBBF24", "red": "#F87171",
            "border": "rgba(235, 242, 236, 0.11)",
            "shadow": "0 12px 28px rgba(0, 0, 0, 0.42)",
            "pill_bg": "rgba(74, 222, 128, 0.14)",
        }
    return {
        "bg": "#F4F7F1", "surface": "#FFFFFF", "soft": "#EAEFE6", "ink": "#132A1C",
        "muted": "#4B6655", "accent": "#16A34A", "deep": "#14532D",
        "accent_soft": "rgba(22, 163, 74, 0.10)", "amber": "#D97706", "red": "#DC2626",
        "border": "rgba(19, 42, 28, 0.09)",
        "shadow": "0 10px 26px rgba(20, 83, 45, 0.06)",
        "pill_bg": "#E7F5EC",
    }


@st.cache_data(show_spinner=False)
def get_css(dark: bool) -> str:
    T = get_theme(dark)
    return f"""
    <style>
      [data-testid="stAppViewContainer"], [data-testid="stApp"], [data-testid="stMain"] {{
        background-color: {T['bg']} !important;
      }}
      [data-testid="stHeader"] {{ background: transparent !important; }}
      [data-testid="stHeader"] [data-testid="stAppDeployButton"] span,
      [data-testid="stHeader"] [data-testid="stToolbar"] button {{
        color: {T['ink']} !important;
      }}
      [data-testid="stHeader"] [data-testid="stMainMenu"] svg {{
        color: {T['ink']} !important;
      }}
      [data-testid="stMain"] .block-container {{ max-width: 1220px !important; padding-top: 1.5rem !important; }}
      [data-testid="stMain"], [data-testid="stMain"] p, [data-testid="stMain"] span,
      [data-testid="stMain"] h1, [data-testid="stMain"] h2, [data-testid="stMain"] h3,
      [data-testid="stMain"] label, [data-testid="stSidebar"] * {{
        color: {T['ink']} !important;
      }}
      [data-testid="stMain"] code {{
        background: {T['soft']} !important; color: {T['ink']} !important;
        border: 1px solid {T['border']}; border-radius: 6px; padding: 0.1rem 0.38rem;
      }}
      [data-testid="stMetricDelta"] {{
        background: {T['pill_bg']} !important;
        border-radius: 99px !important; padding: 0.18rem 0.55rem !important;
      }}
      [data-testid="stMetricDelta"] > div {{
        color: {T['deep'] if not dark else T['accent']} !important;
      }}
      [data-testid="stRadio"] [data-baseweb="radio"] > div:first-child {{
        background-color: {T['surface']} !important;
        border: 1.5px solid {T['accent']} !important;
      }}
      [data-testid="stRadio"] label:has(input:not(:checked)) > div:first-child > div {{
        background: transparent !important;
      }}
      [data-testid="stCheckbox"] label:has(input:not(:checked)) > span:first-child {{
        background-color: {T['surface']} !important;
        border: 1.5px solid {T['muted']} !important;
      }}
      [data-testid="stVegaLiteChart"] summary {{
        background: {T['surface']} !important; color: {T['ink']} !important; border: 1px solid {T['border']} !important;
      }}
      [data-testid="stBaseButton-primary"], button[kind="primary"] {{
        background: {T['deep']} !important; border: none !important; border-radius: 99px !important;
        box-shadow: 0 6px 16px rgba(20, 83, 45, 0.22) !important;
      }}
      [data-testid="stBaseButton-primary"] *, button[kind="primary"] * {{
        color: #FFFFFF !important; -webkit-text-fill-color: #FFFFFF !important; font-weight: 700 !important;
      }}
      [data-testid="stBaseButton-secondary"], button[kind="secondary"] {{
        background: {T['surface']} !important; color: {T['ink']} !important;
        border: 1px solid {T['border']} !important; border-radius: 99px !important;
      }}
      [data-testid="stBaseButton-secondary"] *, button[kind="secondary"] * {{
        color: {T['ink']} !important; -webkit-text-fill-color: {T['ink']} !important;
      }}
      [data-testid="stSidebar"] {{ background: {T['soft']} !important; border-right: 1px solid {T['border']} !important; }}
      [data-testid="stMainMenuPopover"], [data-testid="stMainMenuPopover"] * {{ background: {T['surface']} !important; color: {T['ink']} !important; }}
      [data-testid="stSelectbox"] .react-aria-ComboBox [role="group"],
      [data-testid="stTextInputRootElement"],
      [data-testid="stSelectbox"] [data-baseweb="select"] > div,
      [data-baseweb="select"] > div, [data-baseweb="input"],
      [data-baseweb="base-input"], textarea {{
        background: {T['surface']} !important; background-color: {T['surface']} !important; color: {T['ink']} !important;
        border: 1px solid {T['border']} !important; border-radius: 14px !important;
      }}
      [data-testid="stSelectbox"] .react-aria-ComboBox [role="group"] *,
      [data-testid="stTextInputRootElement"] *,
      [data-baseweb="select"] > div *, [data-baseweb="input"] *, [data-baseweb="base-input"] * {{
        background-color: transparent !important; border-color: transparent !important;
        color: {T['ink']} !important; -webkit-text-fill-color: {T['ink']} !important;
      }}
      div[data-baseweb="popover"], div[data-baseweb="popover"] ul, [data-testid="stSelectboxVirtualDropdown"],
      [data-baseweb="calendar"], [role="dialog"] {{
        background: {T['surface']} !important; color: {T['ink']} !important;
        border: 1px solid {T['border']} !important; border-radius: 20px !important;
      }}
      [data-testid="stExpander"] {{
        background: {T['surface']} !important; border: 1px solid {T['border']} !important; border-radius: 18px !important;
      }}
      [data-testid="stMetric"] {{
        background: {T['surface']} !important; border: 1px solid {T['border']} !important;
        border-radius: 20px !important; padding: 0.9rem 1.05rem !important; box-shadow: {T['shadow']} !important;
      }}
      [data-testid="stAlert"], [data-testid="stToast"] {{
        background: {T['surface']} !important; color: {T['ink']} !important; border: 1px solid {T['border']} !important; border-radius: 16px !important;
      }}

      /* Equal-Height 3-Panel Studio Grid (IDAI102 Craft) */
      .studio-grid {{ display: grid; grid-template-columns: 1fr 1.32fr 1fr; gap: 18px; align-items: stretch; margin: 0.45rem 0 1.05rem 0; }}
      .studio-panel {{
        background: {T['surface']}; border: 1px solid {T['border']}; border-radius: 22px;
        padding: 1.15rem 1.25rem; box-shadow: {T['shadow']};
        display: flex; flex-direction: column; justify-content: space-between;
        transition: transform 0.22s ease, border-color 0.22s ease;
      }}
      .studio-panel:hover {{ transform: translateY(-2px); border-color: {T['accent']}; }}
      .eyebrow {{ font-size: 0.72rem; font-weight: 800; letter-spacing: 0.85px; text-transform: uppercase; color: {T['accent']} !important; }}
      .soft-bar {{ width: 100%; height: 7px; background: {T['soft']}; border-radius: 99px; overflow: hidden; margin-top: 0.42rem; }}
      .soft-fill {{ height: 100%; background: {T['accent']}; border-radius: 99px; transition: width 0.35s ease; }}

      .avatar-ring {{
        width: 104px; height: 104px; border-radius: 50%; border: 2px solid {T['accent']};
        background: radial-gradient(circle, {T['accent_soft']}, transparent);
        overflow: hidden; display: flex; align-items: flex-start; justify-content: center; flex: 0 0 104px;
      }}
      .avatar-ring img {{ width: 96px; height: auto; object-fit: contain; animation: avBob 3.4s ease-in-out infinite; }}
      @keyframes avBob {{ 0%,100%{{transform:translateY(2px);}} 50%{{transform:translateY(-3px);}} }}
      .advisor-bubble {{ background: {T['soft']}; border-radius: 18px; padding: 0.85rem 1rem; font-size: 0.87rem; line-height: 1.48; flex: 1; }}

      /* 3D Pillar Tiles */
      .asset-3d {{ transition: transform 0.25s cubic-bezier(.22,1,.36,1); filter: drop-shadow(0 8px 12px rgba(20,83,45,0.14)); }}
      .chip-tile {{
        background: {T['surface']}; border: 1px solid {T['border']}; border-radius: 20px;
        padding: 0.8rem 0.5rem; text-align: center; height: 152px; margin-bottom: 0.45rem;
        display: flex; flex-direction: column; justify-content: center; align-items: center;
        box-shadow: {T['shadow']}; transition: transform 0.22s ease, border-color 0.22s ease;
      }}
      .chip-tile:hover {{ transform: translateY(-4px); border-color: {T['accent']}; }}
      .chip-tile:hover .asset-3d {{ transform: scale(1.13) rotate(-4deg); }}
      .chip-tile.active {{ border: 2px solid {T['accent']}; background: {T['soft']}; }}

      /* Section Divider Header */
      .sec-wrap {{ margin: 1.25rem 0 0.7rem 0; }}
      .sec-divider {{ display: flex; align-items: center; gap: 12px; opacity: 0.86; }}
      .sec-line {{ flex: 1; height: 1px; background: linear-gradient(90deg, transparent, {T['accent']}, transparent); opacity: 0.36; }}
      .sec-ornament {{ color: {T['accent']} !important; background: {T['pill_bg']}; border: 1px solid {T['border']}; padding: 4px 8px; border-radius: 99px; display: inline-flex; }}
      .sec-title {{ margin: 0.12rem 0 0 0 !important; font-size: 1.32rem !important; font-weight: 800 !important; letter-spacing: -0.3px; }}
      .sec-sub {{ margin: 0.15rem 0 0 0 !important; font-size: 0.86rem; color: {T['muted']} !important; }}

      /* Structured Bento Output Cards (Zero Walls of Text!) */
      .bento-signal {{
        background: {T['surface']}; border: 1px solid {T['border']}; border-radius: 22px;
        padding: 1.15rem 1.35rem; box-shadow: {T['shadow']}; margin-bottom: 0.9rem;
      }}
      .ag-pill {{
        display: inline-block; padding: 0.2rem 0.68rem; border-radius: 99px;
        font-size: 0.74rem; font-weight: 700; margin: 0 0.35rem 0.25rem 0;
        background: {T['pill_bg']}; border: 1px solid {T['border']};
      }}
      .ag-pill-warn {{ background: rgba(217, 119, 6, 0.14); color: {T['amber']} !important; border: 1px solid rgba(217, 119, 6, 0.38); }}
      .ag-pill-risk {{ background: rgba(220, 38, 38, 0.14); color: {T['red']} !important; border: 1px solid rgba(220, 38, 38, 0.38); }}
      .bento-rec {{
        background: {T['surface']}; border: 1px solid {T['border']}; border-radius: 22px;
        padding: 1.15rem 1.25rem; box-shadow: {T['shadow']}; margin-bottom: 0.75rem;
        transition: transform 0.2s ease, border-color 0.2s ease;
      }}
      .bento-rec:hover {{ transform: translateY(-2px); border-color: {T['accent']}; }}
      .why-box {{
        background: {T['soft']}; border-radius: 14px; padding: 0.68rem 0.85rem;
        margin-top: 0.6rem; font-size: 0.86rem; line-height: 1.46;
      }}
      .tl-grid {{ display: grid; grid-template-columns: repeat(3, 1fr); gap: 14px; margin: 0.6rem 0 1rem 0; }}
      .tl-card {{
        background: {T['surface']}; border: 1px solid {T['border']}; border-radius: 20px;
        padding: 1rem 1.1rem; box-shadow: {T['shadow']};
      }}
      .tl-num {{
        display: inline-flex; width: 26px; height: 26px; border-radius: 50%;
        align-items: center; justify-content: center; background: {T['deep']};
        color: #FFFFFF !important; font-size: 0.75rem; font-weight: 800; margin-right: 8px;
      }}
      .sms-phone {{
        background: {T['soft']}; border: 1px solid {T['border']}; border-radius: 20px;
        padding: 1rem 1.2rem; margin: 0.6rem 0;
      }}
      .insight-bar {{
        background: {T['soft']}; border: 1px solid {T['border']}; border-radius: 16px;
        padding: 0.7rem 1rem; margin: 0.55rem 0 0.9rem 0;
        display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 8px; font-size: 0.85rem;
      }}
      @media (max-width: 920px) {{ .studio-grid, .tl-grid {{ grid-template-columns: 1fr !important; }} }}
    </style>
    """


# ------------------------------------------------------------------------------
# EXTERNAL SERVICES: OPEN-METEO LIVE WEATHER + GEMINI STRUCTURED JSON PIPELINE
# ------------------------------------------------------------------------------


@st.cache_data(ttl=900, show_spinner=False)
def fetch_open_meteo(lat: float, lon: float, city_label: str) -> dict | None:
    try:
        r = requests.get(
            "https://api.open-meteo.com/v1/forecast",
            params={"latitude": lat, "longitude": lon, "current": "temperature_2m,relative_humidity_2m,precipitation,wind_speed_10m"},
            timeout=6,
        ).json()
        cur = r.get("current", {})
        if not cur:
            return None
        return {
            "city": city_label,
            "temp_c": cur.get("temperature_2m"),
            "humidity": cur.get("relative_humidity_2m"),
            "precip_mm": cur.get("precipitation", 0.0),
            "wind_kmh": cur.get("wind_speed_10m"),
        }
    except Exception:
        return None


def resolve_gemini_key(user_override: str = "") -> str:
    if user_override.strip():
        return user_override.strip()
    try:
        if "GEMINI_API_KEY" in st.secrets and st.secrets["GEMINI_API_KEY"]:
            return str(st.secrets["GEMINI_API_KEY"]).strip()
    except Exception:
        pass
    return os.getenv("GEMINI_API_KEY", "").strip()


def build_agronova_prompts(profile: dict, pillar: dict, question: str, weather: dict | None, sms_mode: bool) -> tuple[str, str]:
    """Build deterministic XML-delimited Agronomic Prompt enforcing What+Why JSON formatting."""
    weather_txt = (
        f"{weather['city']}: {weather['temp_c']}C, humidity {weather['humidity']}%, rain {weather['precip_mm']}mm, wind {weather['wind_kmh']}km/h"
        if weather
        else f"{profile['region']} typical {profile['season']} climate (no live sensor fetch)"
    )
    sys_msg = (
        "You are AgroNova AI, an empirical field agronomist advising smallholder and medium-scale farmers. "
        "Adapt strictly to the farmer's country, region, season, soil, crop stage, scale, and sustainability preference. "
        "RULES:\n"
        "1) Return ONLY valid JSON matching the exact schema below—zero markdown fences, zero conversational filler.\n"
        "2) Keep every sentence simple enough for a non-technical farmer (max 18 words per bullet).\n"
        "3) EVERY recommendation MUST pair concise 'what_to_do' with an explicit plain-English 'why_it_works' tied to local soil/moisture/climate.\n"
        "4) NEVER invent banned or unverified agrochemical brand dosages; always cite KVK / MoFA / AAFC / Extension Office verification.\n"
        "5) Condense 'sms_digest_under_120_tok' under 80 words (strictly <=120 tokens) keeping the top 2 actions and key timing/safety alert.\n"
        "6) Use this exact JSON schema:\n"
        "{\n"
        '  "headline": "Short crisp title",\n'
        '  "risk_level": "Low" | "Moderate" | "High Risk",\n'
        '  "authority_source": "Trusted regional reference e.g. ICAR / CAZRI or Ghana MoFA or AAFC / OMAFRA",\n'
        '  "quick_verdict": "1-sentence direct farmer summary",\n'
        '  "recommendations": [{"title":"...","what_to_do":"...","why_it_works":"...","timing_window":"...","estimated_cost":"...","safety_check":"..."}],\n'
        '  "field_timeline": [{"phase":"Day 1-2","task":"...","water_or_input":"..."},{"phase":"Day 3-5","task":"...","water_or_input":"..."},{"phase":"Week 2","task":"...","water_or_input":"..."}],\n'
        '  "chart_metrics": [{"factor":"Drought Resilience","score":90,"group":"Agronomy"},{"factor":"Soil Fit","score":88,"group":"Soil"}],\n'
        '  "sms_digest_under_120_tok": "AGRONOVA ALERT ...",\n'
        '  "raw_before_excerpt": "Short 2-sentence example of generic unformatted paragraph AI prose before AgroNova cleaning",\n'
        '  "safety_disclaimer": "Verify doses or chemical steps with local KVK / MoFA / Extension Officer."\n'
        "}"
    )
    user_msg = (
        f"<FARM_PROFILE>\n"
        f"Country: {profile['country']}\nRegion: {profile['region']}\nSeason/Month: {profile['season']}\n"
        f"Soil Type: {profile['soil']}\nCrop Stage: {profile['crop_stage']}\nFarm Scale: {profile['farm_scale']}\n"
        f"Preference: {profile['farming_pref']}\nPreferred Language Output: {profile['language']}\n"
        f"Weather Telemetry: {weather_txt}\n"
        f"</FARM_PROFILE>\n"
        f"<PILLAR_TASK>\n"
        f"Module: {pillar['title']} ({pillar['code']})\nTarget Focus: {pillar['goal_hint']}\n"
        f"Priority Concise SMS Mode: {'Yes — emphasize ultra-brief actionable summary' if sms_mode else 'Standard structured depth'}\n"
        f"Farmer Question: {question.strip()}\n"
        f"</PILLAR_TASK>"
    )
    return sys_msg, user_msg


def parse_agronova_json(raw_text: str) -> dict:
    """Recover clean structured dictionary cleanly even if model wraps markdown backticks."""
    cleaned = re.sub(r"^```(?:json)?\s*|\s*```$", "", raw_text.strip(), flags=re.IGNORECASE | re.MULTILINE)
    match = re.search(r"\{.*\}", cleaned, flags=re.DOTALL)
    candidate = match.group(0) if match else cleaned
    try:
        data = json.loads(candidate)
        if isinstance(data, dict) and "recommendations" in data:
            return data
    except Exception:
        pass
    # Safe structured rescue if text isn't valid JSON
    lines = [re.sub(r"^[-*•\d.)\s]+", "", ln).strip() for ln in raw_text.splitlines() if ln.strip()]
    recs = []
    for idx, ln in enumerate(lines[:3], 1):
        recs.append({
            "title": f"Advisory Action {idx}",
            "what_to_do": ln[:180],
            "why_it_works": "Tailored to selected regional climate and crop stage.",
            "timing_window": "Prompt Field Window",
            "estimated_cost": "Low / Verified Local Input",
            "safety_check": "Confirm local dosage with KVK / Extension Officer.",
        })
    return {
        "headline": "AgroNova Structured Field Advisory",
        "risk_level": "Moderate",
        "authority_source": "Regional Extension Alignment",
        "quick_verdict": lines[0][:160] if lines else "Structured guidance parsed from Gemini response.",
        "recommendations": recs or [{"title": "Review Response", "what_to_do": raw_text[:200], "why_it_works": "Direct response.", "timing_window": "Immediate", "estimated_cost": "N/A", "safety_check": "Verify locally."}],
        "field_timeline": [
            {"phase": "Step 1", "task": "Inspect crop/soil baseline before applying inputs", "water_or_input": "Scout only"},
            {"phase": "Step 2", "task": "Execute prioritized low-cost measure first", "water_or_input": "Targeted local dose"},
            {"phase": "Step 3", "task": "Log response in AgroNova checklist", "water_or_input": "Monitor 48h"},
        ],
        "chart_metrics": [{"factor": "Regional Fit", "score": 85, "group": "Agronomy"}, {"factor": "Clarity", "score": 88, "group": "Format"}],
        "sms_digest_under_120_tok": f"AGRONOVA: {(lines[0] if lines else raw_text)[:145]} Verify locally with extension office.",
        "raw_before_excerpt": raw_text[:260],
        "safety_disclaimer": "Verify any chemical or fertilizer dosage with KVK / MoFA / certified local agronomist.",
    }


def call_gemini_agronova(api_key: str, model_name: str, sys_msg: str, user_msg: str, temp: float, max_tokens: int) -> tuple[dict | None, str, str, float]:
    """Execute Gemini via modern SDK -> legacy SDK -> REST HTTPS fallback cleanly."""
    t0 = time.perf_counter()
    chain = [model_name] + [m for m in ("gemini-2.5-flash", "gemini-2.5-pro", "gemini-2.0-flash") if m != model_name]
    last_err = ""

    for m in chain:
        if genai_modern is not None:
            try:
                client = genai_modern.Client(api_key=api_key)
                cfg = genai_types.GenerateContentConfig(
                    system_instruction=sys_msg,
                    temperature=temp,
                    max_output_tokens=max_tokens,
                    response_mime_type="application/json",
                )
                resp = client.models.generate_content(model=m, contents=user_msg, config=cfg)
                raw = getattr(resp, "text", "") or ""
                if raw.strip():
                    return parse_agronova_json(raw), raw, m, round(time.perf_counter() - t0, 2)
            except Exception as exc:
                last_err = str(exc)

        if genai_legacy is not None:
            try:
                genai_legacy.configure(api_key=api_key)
                model = genai_legacy.GenerativeModel(model_name=m, system_instruction=sys_msg)
                resp = model.generate_content(
                    user_msg,
                    generation_config={"temperature": temp, "max_output_tokens": max_tokens, "response_mime_type": "application/json"},
                )
                raw = getattr(resp, "text", "") or ""
                if raw.strip():
                    return parse_agronova_json(raw), raw, m, round(time.perf_counter() - t0, 2)
            except Exception as exc:
                last_err = str(exc)

        try:
            url = f"https://generativelanguage.googleapis.com/v1beta/models/{m}:generateContent"
            payload = {
                "system_instruction": {"parts": [{"text": sys_msg}]},
                "contents": [{"parts": [{"text": user_msg}]}],
                "generationConfig": {"temperature": temp, "maxOutputTokens": max_tokens, "responseMimeType": "application/json"},
            }
            r = requests.post(url, params={"key": api_key}, json=payload, timeout=22)
            if r.ok:
                j = r.json()
                raw = j["candidates"][0]["content"]["parts"][0]["text"]
                return parse_agronova_json(raw), raw, m, round(time.perf_counter() - t0, 2)
            last_err = f"HTTP {r.status_code}: {r.text[:140]}"
        except Exception as exc:
            last_err = str(exc)

    return None, last_err or "Unknown Gemini API failure", chain[-1], round(time.perf_counter() - t0, 2)


def export_markdown_advisory(plan: dict, profile: dict, pillar_title: str) -> str:
    lines = [
        f"# AgroNova AI Field Advisory — {plan.get('headline', 'Plan')}",
        f"**Farmer / Plot:** {profile['farmer_name']} | {profile['country']} ({profile['region']})",
        f"**Soil & Stage:** {profile['soil']} · {profile['crop_stage']} · {profile['season']}",
        f"**Module:** {pillar_title} | **Authority Alignment:** {plan.get('authority_source', 'Verified Reference')}",
        f"\n> **Summary:** {plan.get('quick_verdict', '')}\n",
        "## Action Plan (What + Why)",
    ]
    for i, rec in enumerate(plan.get("recommendations", []), 1):
        lines.append(f"### {i}. {rec.get('title', 'Action')}")
        lines.append(f"- **What to Do:** {rec.get('what_to_do', '')}")
        lines.append(f"- **Why It Works:** {rec.get('why_it_works', '')}")
        lines.append(f"- **Timing & Cost:** {rec.get('timing_window', '')} | {rec.get('estimated_cost', '')}")
        lines.append(f"- **Safety Check:** {rec.get('safety_check', '')}\n")
    lines.append(f"## Rural Offline SMS Digest\n`{plan.get('sms_digest_under_120_tok', '')}`\n")
    lines.append(f"**Safety Disclaimer:** {plan.get('safety_disclaimer', '')}")
    return "\n".join(lines)


# ------------------------------------------------------------------------------
# SESSION STATE BOOTSTRAP & PARTNER WELCOME DROP-IN SUPPORT
# ------------------------------------------------------------------------------


def init_state():
    preset0 = PILOT_PRESETS["Ramesh (India)"]
    defaults = {
        "nav_view": "Advisory Studio",
        "nav_radio_sync": "Advisory Studio",
        "dark_mode": (getattr(getattr(st, "context", None), "theme", None) and getattr(st.context.theme, "type", "") == "dark"),
        "persona_key": "Ramesh (India)",
        "farm_profile": {
            "farmer_name": preset0["farmer_name"],
            "country": preset0["country"],
            "region": preset0["region"],
            "season": preset0["season"],
            "soil": preset0["soil"],
            "crop_stage": preset0["crop_stage"],
            "farm_scale": preset0["farm_scale"],
            "farming_pref": preset0["farming_pref"],
            "language": preset0["language"],
            "city_weather": preset0["city_weather"],
            "lat_lon": preset0["lat_lon"],
            "authority": preset0["authority"],
            "avatar": preset0["avatar"],
        },
        "active_pillar": "Crop Planner",
        "question_box": preset0["prompt"],
        "gemini_model": "gemini-2.5-flash",
        "temp_val": 0.25,
        "depth_choice": "Standard Structured (350 tok)",
        "sms_priority": False,
        "live_weather": None,
        "current_plan": None,
        "current_plan_meta": {},
        "raw_response": "",
        "telemetry_logs": [],
        "checklist_history": [],
    }
    for k, v in defaults.items():
        if k not in st.session_state:
            st.session_state[k] = v


init_state()

# Clean optional hook if teammate drops in welcome_page.py later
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


def set_view(view_name: str):
    st.session_state.nav_view = view_name
    st.session_state.nav_radio_sync = view_name


def on_radio_change():
    st.session_state.nav_view = st.session_state.nav_radio_sync


def apply_preset(key: str):
    p = PILOT_PRESETS[key]
    st.session_state.persona_key = key
    st.session_state.farm_profile = {
        "farmer_name": p["farmer_name"], "country": p["country"], "region": p["region"],
        "season": p["season"], "soil": p["soil"], "crop_stage": p["crop_stage"],
        "farm_scale": p["farm_scale"], "farming_pref": p["farming_pref"],
        "language": p["language"], "city_weather": p["city_weather"],
        "lat_lon": p["lat_lon"], "authority": p["authority"], "avatar": p["avatar"],
    }
    st.session_state.active_pillar = p["pillar"]
    st.session_state.question_box = p["prompt"]
    st.session_state.live_weather = None


def sync_native_theme_bridge():
    """Keep sidebar Dark toggle seamlessly in sync with Streamlit's ⋮ -> Settings selector."""
    ctx_type = None
    try:
        ctx_type = st.context.theme.type
    except Exception:
        pass
    if ctx_type in ("light", "dark") and ctx_type != st.session_state.get("_last_ctx_theme"):
        st.session_state._last_ctx_theme = ctx_type
        st.session_state.dark_mode = (ctx_type == "dark")

    js = """
    <script>
    (function(){
      const rootWin = document.querySelector('[data-testid="stApp"]') ? window : window.parent;
      const doc = rootWin.document;
      if (rootWin.__agroThemeHooked) return;
      rootWin.__agroThemeHooked = true;
      doc.addEventListener('change', function(ev) {
        const el = ev.target;
        if (!el || !ev.isTrusted) return;
        const lbl = (el.closest('[data-testid="stMainMenuPopover"]') || el.closest('[role="dialog"]'));
        if (lbl && el.type === 'radio') {
          setTimeout(() => rootWin.location.reload(), 120);
        }
      }, true);
    })();
    </script>
    """
    render_html(js)


@st.dialog("Edit Plot & Pilot Context")
def open_plot_dialog():
    prof = dict(st.session_state.farm_profile)
    c1, c2 = st.columns(2)
    with c1:
        prof["farmer_name"] = st.text_input("Farmer / Pilot Name", value=prof["farmer_name"])
        prof["country"] = st.selectbox("Country Pilot", ["India", "Ghana", "Canada", "Kenya", "Brazil", "Other"], index=["India", "Ghana", "Canada", "Kenya", "Brazil", "Other"].index(prof["country"]) if prof["country"] in ["India", "Ghana", "Canada", "Kenya", "Brazil", "Other"] else 0)
        prof["region"] = st.text_input("District / Agro-Zone", value=prof["region"])
        prof["season"] = st.text_input("Current Season / Month", value=prof["season"])
    with c2:
        soils = ["Sandy Aridisol", "Savanna Sandy-Loam", "Silt Loam", "Compacted Red Clay", "Deltaic Clay Loam", "Acidic Red Ferralsol"]
        prof["soil"] = st.selectbox("Soil Texture", soils, index=soils.index(prof["soil"]) if prof["soil"] in soils else 0)
        stages = ["Pre-Sowing", "Vegetative", "Flowering", "Harvest"]
        prof["crop_stage"] = st.selectbox("Crop Stage", stages, index=stages.index(prof["crop_stage"]) if prof["crop_stage"] in stages else 0)
        prof["farm_scale"] = st.selectbox("Farm Scale", ["Smallholder (1-3 acres)", "Smallholder (3 acres)", "Medium Plot (10 hectares)", "Medium Plot (25 acres)"])
        prof["language"] = st.selectbox("Output Language", ["English", "Hindi (Plain)", "Tamil (Plain)", "Twi / Ghanaian English", "French", "Swahili"], index=0)
    prof["farming_pref"] = st.text_input("Farming Priority", value=prof["farming_pref"])
    if st.button("Save Plot Context", type="primary", width="stretch"):
        st.session_state.farm_profile = prof
        st.rerun()


# ------------------------------------------------------------------------------
# STRUCTURED VISUAL OUTPUT CANVAS + ALTAlR ANALYTICS + 5-POINT CHECKLIST
# ------------------------------------------------------------------------------


def render_chart_altair(metrics: list[dict], dark: bool):
    if not metrics:
        return
    df = pd.DataFrame(metrics)
    df["score"] = pd.to_numeric(df["score"], errors="coerce").fillna(75)
    T = get_theme(dark)
    chart = (
        alt.Chart(df)
        .mark_bar(cornerRadiusEnd=8, height=22)
        .encode(
            x=alt.X("score:Q", scale=alt.Scale(domain=[0, 100]), title="Suitability / Safety Index (%)"),
            y=alt.Y("factor:N", sort="-x", title=None),
            color=alt.Color("group:N", scale=alt.Scale(range=[T["accent"], "#0284C7", "#D97706", "#0D9488"]), legend=alt.Legend(title=None, orient="bottom", columns=3, labelLimit=160)),
            tooltip=["factor:N", "score:Q", "group:N"],
        )
        .properties(height=max(200, len(df) * 42), background="transparent")
        .configure_axis(labelColor=T["ink"], labelLimit=220, titleColor=T["muted"], gridColor=T["border"], domain=False)
        .configure_legend(labelColor=T["ink"])
        .configure_view(stroke=None)
    )
    st.altair_chart(chart, width="stretch")


@st.fragment
def render_feedback_checklist_fragment(plan_title: str, profile: dict, pillar_title: str):
    st.markdown("**5-Point Field Output Evaluation Checklist (`Step 5 · FA2 Validation`)**")
    cols = st.columns(5, gap="small")
    scores = {}
    for col, (key, q_label) in zip(cols, FEEDBACK_QUESTIONS):
        with col:
            scores[key] = st.checkbox(q_label, value=True, key=f"chk_{key}_{len(st.session_state.checklist_history)}")
    note = st.text_input("Agronomic Verification / Reviewer Note (optional)", key=f"note_{len(st.session_state.checklist_history)}", placeholder="e.g., Cross-checked pearl millet variety with ICAR/CAZRI district guide...")
    if st.button("Log 5-Point Rating -> Session Telemetry", width="stretch"):
        passed = sum(1 for v in scores.values() if v)
        st.session_state.checklist_history.append({
            "timestamp": datetime.now().strftime("%H:%M:%S"),
            "country": profile["country"],
            "pillar": pillar_title,
            "headline": plan_title,
            "score": f"{passed}/5",
            "pct": int(round(passed / 5 * 100)),
            "note": note.strip() or "Verified against structured What + Why standards",
        })
        st.toast(f"Logged evaluation ({passed}/5) into Telemetry!")


def render_structured_advisory(plan: dict, meta: dict, profile: dict, raw_text: str, dark: bool):
    risk = plan.get("risk_level", "Moderate")
    risk_cls = "ag-pill-risk" if "High" in risk else ("ag-pill-warn" if "Moderate" in risk else "")
    mode_tag = meta.get("source_label", "Structured Field Advisory")
    pillar_title = meta.get("pillar", st.session_state.active_pillar)

    render_section_header("Step 4 & 5 · Structured Field Output", plan.get("headline", "Advisory Plan"), plan.get("quick_verdict", ""))

    # 1. Executive Signal Card + Guardrail
    render_html(f"""
    <div class="bento-signal">
      <div>
        <span class="ag-pill">{html.escape(mode_tag)}</span>
        <span class="ag-pill {risk_cls}">Risk Level: {html.escape(risk)}</span>
        <span class="ag-pill">Authority: {html.escape(plan.get('authority_source', profile.get('authority', 'Extension Standard')))}</span>
        <span class="ag-pill">Pilot: {html.escape(profile['country'])} · {html.escape(profile['soil'])}</span>
      </div>
      <div style="margin-top:0.55rem; font-size:0.86rem; opacity:0.9;">
        <strong>Extension Verification Gate:</strong> {html.escape(plan.get('safety_disclaimer', 'Verify local rates with KVK / MoFA / Extension Officer.'))}
      </div>
    </div>
    """)

    # 2. Interactive Display Mode Selector (Bento vs Before/After Diff vs Raw JSON)
    view_tab = st.radio(
        "Output Presentation Mode",
        ["Structured Bento Cards (What + Why)", "Before vs. After Formatting Diff", "Raw Prompt & JSON"],
        horizontal=True,
        label_visibility="collapsed",
    )

    if view_tab == "Before vs. After Formatting Diff":
        d1, d2 = st.columns(2, gap="medium")
        with d1:
            render_html(f"""
            <div class="bento-rec">
              <div class="eyebrow" style="color:#D97706 !important;">BEFORE · RAW UNFORMATTED PROSE</div>
              <p style="font-size:0.9rem; line-height:1.55; margin-top:0.55rem;">{html.escape(plan.get('raw_before_excerpt', 'Unstructured multi-line prose with generic advice and filler preamble.'))}</p>
            </div>
            """)
        with d2:
            bullets = "".join(
                f"<li><strong>{html.escape(r.get('title',''))}:</strong> {html.escape(r.get('what_to_do',''))} <em>(Why: {html.escape(r.get('why_it_works',''))})</em></li>"
                for r in plan.get("recommendations", [])
            )
            render_html(f"""
            <div class="bento-rec">
              <div class="eyebrow">AFTER · AGRONOVA STRUCTURED WHAT + WHY</div>
              <ul style="font-size:0.88rem; line-height:1.55; margin:0.55rem 0 0 1.1rem;">{bullets}</ul>
            </div>
            """)
    elif view_tab == "Raw Prompt & JSON":
        st.code(meta.get("compiled_prompt", st.session_state.question_box), language="xml")
        st.json(plan)
    else:
        # Clean Bento Recommendations Grid
        recs = plan.get("recommendations", [])
        if recs:
            cols = st.columns(min(3, max(1, len(recs))), gap="medium")
            for idx, (col, rec) in enumerate(zip(cols, recs), 1):
                with col:
                    render_html(f"""
                    <div class="bento-rec">
                      <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:0.4rem;">
                        <span class="tl-num">{idx:02d}</span>
                        <span class="ag-pill">{html.escape(rec.get('timing_window', 'Immediate'))}</span>
                      </div>
                      <div style="font-weight:800; font-size:1.02rem; margin-bottom:0.35rem;">{html.escape(rec.get('title', f'Action {idx}'))}</div>
                      <div style="font-size:0.88rem; line-height:1.48;"><strong>What:</strong> {html.escape(rec.get('what_to_do', ''))}</div>
                      <div class="why-box"><strong>Why it works:</strong> {html.escape(rec.get('why_it_works', ''))}</div>
                      <div style="margin-top:0.55rem; font-size:0.78rem; opacity:0.85;">
                        <strong>Cost Fit:</strong> {html.escape(rec.get('estimated_cost', 'Low'))} · <strong>Check:</strong> {html.escape(rec.get('safety_check', 'Extension check'))}
                      </div>
                    </div>
                    """)
                    st.checkbox(f"Mark step {idx} applied", key=f"apply_step_{idx}_{plan.get('headline','')}")

        # Visual Analytics (Altair) + 3-Phase Field Timeline
        c_chart, c_tl = st.columns([1.05, 1], gap="medium")
        with c_chart:
            st.markdown("**Regional Suitability & Safety Matrix**")
            render_chart_altair(plan.get("chart_metrics", []), dark)
        with c_tl:
            st.markdown("**Phased Field Execution Timeline**")
            tl_html = ""
            for i, node in enumerate(plan.get("field_timeline", [])[:3], 1):
                tl_html += (
                    f'<div class="tl-card" style="margin-bottom:0.55rem;">'
                    f'<div style="display:flex; align-items:center; font-weight:800; font-size:0.9rem;"><span class="tl-num">{i:02d}</span>{html.escape(node.get("phase",""))}</div>'
                    f'<div style="font-size:0.85rem; margin-top:0.35rem;">{html.escape(node.get("task",""))}</div>'
                    f'<div style="font-size:0.76rem; opacity:0.8; margin-top:0.25rem;">Input: {html.escape(node.get("water_or_input",""))}</div>'
                    f'</div>'
                )
            render_html(tl_html)

    # 3. Feature-Phone SMS Digest Card (<=120 Tokens) + Share/Export Buttons
    sms = plan.get("sms_digest_under_120_tok", "")
    words = len(sms.split())
    est_tokens = int(round(words * 1.32))
    render_html(f"""
    <div class="sms-phone">
      <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:6px; margin-bottom:0.35rem;">
        <span class="eyebrow">OFFLINE FEATURE-PHONE SMS DIGEST (&lt;= 120 TOKENS)</span>
        <span class="ag-pill">{words} words · ~{est_tokens} tokens · {len(sms)} chars</span>
      </div>
      <div style="font-family: ui-monospace, SFMono-Regular, Menlo, monospace; font-size:0.86rem; line-height:1.48;">
        {html.escape(sms)}
      </div>
    </div>
    """)

    dl1, dl2 = st.columns(2, gap="small")
    with dl1:
        md_doc = export_markdown_advisory(plan, profile, pillar_title)
        st.download_button("Export Full Field Advisory (.md)", md_doc, file_name="agronova_field_advisory.md", mime="text/markdown", width="stretch")
    with dl2:
        st.download_button("Export Offline SMS Digest (.txt)", sms, file_name="agronova_sms_alert.txt", mime="text/plain", width="stretch")

    st.divider()
    render_feedback_checklist_fragment(plan.get("headline", "Advisory"), profile, pillar_title)


# ------------------------------------------------------------------------------
# MAIN APPLICATION SHELL (OPENS DIRECTLY ON DASHBOARD FOR PARTNER INTEGRATION)
# ------------------------------------------------------------------------------


def main():
    sync_native_theme_bridge()
    dark = bool(st.session_state.dark_mode)
    render_html(get_css(dark))

    prof = st.session_state.farm_profile
    T = get_theme(dark)

    # Sidebar — Clean Partner-Synced Context & Controls
    with st.sidebar:
        avatar_html = img_tag(prof.get("avatar", "farmer_ramesh.png"), prof["farmer_name"], px=76, cls="")
        render_html(f"""
        <div style="text-align:center; padding-top:0.2rem;">
          <div style="width:84px; height:84px; border-radius:50%; margin:0 auto 0.5rem auto; border:2px solid {T['accent']}; background:{T['surface']}; overflow:hidden; display:flex; align-items:center; justify-content:center;">
            {avatar_html}
          </div>
          <div style="font-weight:800; font-size:1.06rem;">{html.escape(prof['farmer_name'])}</div>
          <div style="font-size:0.82rem; opacity:0.82;">{html.escape(prof['country'])} · {html.escape(prof['soil'])}</div>
        </div>
        """)
        if st.button("Edit Plot Context", width="stretch"):
            open_plot_dialog()

        st.divider()
        st.radio(
            "Workspace",
            ["Advisory Studio", "Prompt & Diff Lab", "Telemetry & Checklist"],
            key="nav_radio_sync",
            on_change=on_radio_change,
        )
        st.toggle("Forest Obsidian Dark Mode", key="dark_mode")
        st.divider()
        with st.expander("Gemini API Key (Optional Override)", expanded=False):
            key_ov = st.text_input("GEMINI_API_KEY", type="password", key="api_key_override", placeholder="AIza...")
            st.caption("Uses Streamlit Secrets or .env automatically when set.")
        st.caption(f"Grounded Reference: {prof.get('authority', 'ICAR / MoFA / AAFC / FAO')}")
        if st.button("Reset Session Telemetry", width="stretch"):
            st.session_state.telemetry_logs = []
            st.session_state.checklist_history = []
            st.session_state.current_plan = None
            st.rerun()

    # Clean Top Header Row (Matches IDAI102 Minimalist Craft)
    h_left, h_b0, h_b1, h_b2, h_b3 = st.columns([3.3, 1.15, 1.25, 1.2, 1.35], gap="small")
    with h_left:
        render_html(f"""
        <div>
          <span style="font-size:1.68rem; font-weight:900; letter-spacing:-0.6px;">AgroNova AI</span>
          <span style="font-size:0.9rem; opacity:0.78; margin-left:0.55rem;">{html.escape(prof['country'])} · {html.escape(prof['region'])}</span><br/>
          <span class="ag-pill">{html.escape(prof['crop_stage'])}</span>
          <span class="ag-pill">{html.escape(prof['farm_scale'])}</span>
        </div>
        """)
    with h_b0:
        if st.button("+ Edit Plot", type="primary", width="stretch"):
            open_plot_dialog()
    with h_b1:
        st.button("• Studio" if st.session_state.nav_view == "Advisory Studio" else "Studio", width="stretch", on_click=set_view, args=("Advisory Studio",))
    with h_b2:
        st.button("• Prompt Lab" if st.session_state.nav_view == "Prompt & Diff Lab" else "Prompt Lab", width="stretch", on_click=set_view, args=("Prompt & Diff Lab",))
    with h_b3:
        st.button("• Telemetry" if st.session_state.nav_view == "Telemetry & Checklist" else "Telemetry", width="stretch", on_click=set_view, args=("Telemetry & Checklist",))

    view = st.session_state.nav_view

    # --------------------------------------------------------------------------
    # VIEW 1: ADVISORY STUDIO (3-PANEL HERO + 3D PILLARS + STRUCTURED AI OUTPUT)
    # --------------------------------------------------------------------------
    if view == "Advisory Studio":
        wx = st.session_state.live_weather
        temp_c = wx["temp_c"] if wx else None
        biome_svg = render_field_biome_svg(prof["country"], prof["soil"], prof["crop_stage"], temp_c, dark)
        avatar_card_img = img_tag(prof.get("avatar", "farmer_ramesh.png"), prof["farmer_name"], px=96, cls="")
        radar_svg = render_validation_radar_svg(95, 92, 94, 91, 93, dark)

        st.button("Fetch Live Open-Meteo Weather for Plot", key="wx_fetch_top")
        if st.session_state.get("wx_fetch_top"):
            lat, lon = prof.get("lat_lon", (26.29, 73.02))
            fetched = fetch_open_meteo(lat, lon, prof.get("city_weather", prof["region"]))
            if fetched:
                st.session_state.live_weather = fetched
                st.toast(f"Loaded live telemetry for {fetched['city']}: {fetched['temp_c']}°C")
                st.rerun()

        logs_count = len(st.session_state.telemetry_logs)
        chk_count = len(st.session_state.checklist_history)

        render_html(f"""
        <div class="studio-grid">
          <div class="studio-panel">
            <div style="display:flex; justify-content:space-between;">
              <span class="eyebrow">LIVING FIELD BIOME</span>
              <span style="font-size:0.78rem; font-weight:700;">{html.escape(prof['season'])}</span>
            </div>
            <div style="margin:0.35rem 0;">{biome_svg}</div>
            <div>
              <div class="soft-bar"><div class="soft-fill" style="width:{'88' if wx else '72'}%;"></div></div>
            </div>
          </div>

          <div class="studio-panel">
            <div style="display:flex; justify-content:space-between;">
              <span class="eyebrow">FIELD ADVISOR STUDIO</span>
              <span style="font-size:0.78rem; font-weight:700;">{html.escape(st.session_state.active_pillar)}</span>
            </div>
            <div style="display:flex; align-items:center; gap:14px; margin:0.65rem 0;">
              <div class="avatar-ring">{avatar_card_img}</div>
              <div class="advisor-bubble">
                <strong style="color:{T['accent']} !important;">Pilot Context Ready:</strong><br/>
                "Advising <strong>{html.escape(prof['farmer_name'])}</strong> in {html.escape(prof['region'])}. Grounded against {html.escape(prof.get('authority', 'Local Extension'))} for {html.escape(prof['soil'])}."
              </div>
            </div>
            <div>
              <div style="display:flex; justify-content:space-between; font-size:0.8rem; font-weight:700;">
                <span>Prompt Guardrail Lock</span><span>{html.escape(prof['language'])} Output</span>
              </div>
              <div class="soft-bar"><div class="soft-fill" style="width:94%;"></div></div>
            </div>
          </div>

          <div class="studio-panel">
            <div style="display:flex; justify-content:space-between;">
              <span class="eyebrow">QUALITY VALIDATION</span>
              <span style="font-size:0.78rem; font-weight:700;">What + Why Gate</span>
            </div>
            <div style="margin:0.35rem 0;">{radar_svg}</div>
            <div>
              <div class="soft-bar"><div class="soft-fill" style="width:93%;"></div></div>
            </div>
          </div>
        </div>
        """)

        k1, k2, k3, k4 = st.columns(4, gap="medium")
        k1.metric("Active Pilot Nation", prof["country"], prof.get("city_weather", prof["region"]))
        k2.metric("Temperature / Mode", f"{st.session_state.temp_val:.2f}", st.session_state.depth_choice.split("(")[0].strip())
        k3.metric("Live Weather Sensor", f"{wx['temp_c']}°C" if wx else "Standby", f"{wx['humidity']}% RH" if wx else "Tap Fetch above")
        k4.metric("Queries / Reviews", f"{logs_count} / {chk_count}", "Clean session" if logs_count == 0 else "Logged live")

        render_html(f"""
        <div class="insight-bar">
          <div><strong>SDG 2 &amp; SDG 13 Track:</strong> {html.escape(prof['farming_pref'])} · Non-technical farmer readability enforced.</div>
          <div style="opacity:0.82;">Verify every dose with district extension / KVK officer</div>
        </div>
        """)

        # 5 Tactile 3D Feature Pillars
        render_section_header("Core Advisory Modules (FA1 -> FA2)", "Choose a 3D Agronomy Pillar", "Select any module to calibrate system temperature, prompt framing, and soil rules.")
        p_cols = st.columns(5, gap="medium")
        for col, pillar in zip(p_cols, PILLARS):
            with col:
                is_active = st.session_state.active_pillar == pillar["title"]
                tile_cls = "chip-tile active" if is_active else "chip-tile"
                render_html(f"""
                <div class="{tile_cls}">
                  {img_tag(pillar['icon'], pillar['title'], px=62)}
                  <div style="font-weight:800; font-size:0.9rem; margin-top:0.35rem;">{html.escape(pillar['title'])}</div>
                  <div style="font-size:0.74rem; color:{T['accent']} !important; font-weight:700;">{html.escape(pillar['sub'])} · {pillar['code']}</div>
                </div>
                """)
                if st.button(f"{'Active ' if is_active else 'Use '}{pillar['code']}", key=f"pil_{pillar['code']}", width="stretch"):
                    st.session_state.active_pillar = pillar["title"]
                    st.session_state.temp_val = pillar["default_temp"]
                    st.rerun()

        # Quick Global Pilot Chips (India, Ghana, Canada + Kenya, TN, Brazil)
        render_section_header("Multi-Country Pilot Scenarios (India · Ghana · Canada + FA1)", "One-Tap Field Profiles", "Switch instant pilot test conditions verified against regional agricultural portals.")
        pre_cols = st.columns(len(PILOT_PRESETS), gap="small")
        for col, key in zip(pre_cols, PILOT_PRESETS):
            with col:
                if st.button(key, key=f"pre_{key}", width="stretch"):
                    apply_preset(key)
                    st.rerun()

        # Prompt Execution Console
        q_left, q_right = st.columns([1.65, 1], gap="large")
        with q_left:
            st.text_area("Farmer Advisory Question", key="question_box", height=98)
            c_btn1, c_btn2 = st.columns(2, gap="small")
            with c_btn1:
                run_live = st.button(f"Generate {st.session_state.active_pillar} Plan", type="primary", width="stretch")
            with c_btn2:
                run_sample = st.button("Preview Offline Sample", width="stretch")
        with q_right:
            render_html('<div style="font-weight:800; margin-bottom:0.4rem;">Model & Parameter Calibration</div>')
            st.selectbox("Gemini Model", ["gemini-2.5-flash", "gemini-2.5-pro", "gemini-2.0-flash"], key="gemini_model")
            st.slider("Temperature (Lower = Higher Clinical Accuracy)", 0.0, 1.0, key="temp_val", step=0.05)
            d_c1, d_c2 = st.columns(2)
            with d_c1:
                st.selectbox("Response Depth", ["Compact SMS (120 tok)", "Standard Structured (350 tok)", "Comprehensive Guide (850 tok)"], key="depth_choice")
            with d_c2:
                st.checkbox("Priority <=120-Tok SMS", key="sms_priority")

        depth_tokens = 180 if "120" in st.session_state.depth_choice else (850 if "850" in st.session_state.depth_choice else 520)
        active_pillar_obj = next(p for p in PILLARS if p["title"] == st.session_state.active_pillar)

        if run_sample:
            sample_key = st.session_state.persona_key if st.session_state.persona_key in SAMPLE_ADVISORIES else "Ramesh (India)"
            sys_m, usr_m = build_agronova_prompts(prof, active_pillar_obj, st.session_state.question_box, wx, st.session_state.sms_priority)
            st.session_state.current_plan = SAMPLE_ADVISORIES[sample_key]
            st.session_state.current_plan_meta = {
                "source_label": f"Grounded Offline Benchmark ({sample_key})",
                "pillar": active_pillar_obj["title"],
                "compiled_prompt": f"<!-- SYSTEM -->\n{sys_m}\n\n<!-- USER -->\n{usr_m}",
            }
            st.session_state.raw_response = json.dumps(SAMPLE_ADVISORIES[sample_key], indent=2)
            st.toast("Loaded grounded What + Why sample layout cleanly.")
            st.rerun()

        if run_live:
            api_key = resolve_gemini_key(st.session_state.get("api_key_override", ""))
            if not api_key:
                st.warning("No GEMINI_API_KEY configured yet. Add one in .env / Streamlit Secrets / Sidebar Override, or tap 'Preview Grounded Sample Output (Offline)'.")
            else:
                sys_m, usr_m = build_agronova_prompts(prof, active_pillar_obj, st.session_state.question_box, wx, st.session_state.sms_priority)
                with st.spinner(f"Calling {st.session_state.gemini_model} for {prof['country']}..."):
                    parsed, raw, used_model, elapsed = call_gemini_agronova(
                        api_key, st.session_state.gemini_model, sys_m, usr_m, st.session_state.temp_val, depth_tokens
                    )
                if parsed:
                    st.session_state.current_plan = parsed
                    st.session_state.current_plan_meta = {
                        "source_label": f"Live Gemini · {used_model} ({elapsed}s)",
                        "pillar": active_pillar_obj["title"],
                        "compiled_prompt": f"<!-- SYSTEM -->\n{sys_m}\n\n<!-- USER -->\n{usr_m}",
                    }
                    st.session_state.raw_response = raw
                    st.session_state.telemetry_logs.append({
                        "time": datetime.now().strftime("%H:%M:%S"),
                        "country": prof["country"],
                        "pillar": active_pillar_obj["title"],
                        "model": used_model,
                        "temp": st.session_state.temp_val,
                        "latency_s": elapsed,
                        "status": "SUCCESS",
                    })
                    st.toast(f"Generated advisory via {used_model} in {elapsed}s")
                    st.rerun()
                else:
                    st.session_state.telemetry_logs.append({
                        "time": datetime.now().strftime("%H:%M:%S"),
                        "country": prof["country"],
                        "pillar": active_pillar_obj["title"],
                        "model": used_model,
                        "temp": st.session_state.temp_val,
                        "latency_s": elapsed,
                        "status": f"ERROR: {raw[:90]}",
                    })
                    st.error(f"Gemini request failed: {raw}")

        if st.session_state.current_plan:
            render_structured_advisory(st.session_state.current_plan, st.session_state.current_plan_meta, prof, st.session_state.raw_response, dark)

    # --------------------------------------------------------------------------
    # VIEW 2: PROMPT & DIFF LAB (PARAMETER IMPACT SIMULATOR + REFINEMENT MATRIX)
    # --------------------------------------------------------------------------
    elif view == "Prompt & Diff Lab":
        render_section_header("Step 5 · Model Validation & Optimization", "Prompt Refinement & Hyperparameter Lab", "Compare iterative prompt architecture (v1 -> v2 -> v3) and simulate temperature / token trade-offs.")
        sim_col1, sim_col2 = st.columns(2, gap="medium")
        with sim_col1:
            t_pick = st.select_slider("Simulate Temperature", options=[0.1, 0.2, 0.5, 0.9], value=0.2)
            bento_msg = {
                0.1: ("Maximum Factual Determinism", "Locks chemical/pest cautions strictly onto KVK/MoFA rules with minimal variation."),
                0.2: ("Balanced Clinical Default", "Recommended for India/Ghana/Canada advisories: sharp What + Why causality and zero dosage drift."),
                0.5: ("Diversified Crop Ideation", "Expands crop rotation and intercropping choices while maintaining soil match."),
                0.9: ("High Creative Variance (Risk Warning)", "May introduce speculative pesticide names or extra narrative prose unless capped cleanly."),
            }[t_pick]
            render_html(f"""
            <div class="bento-rec">
              <div class="eyebrow">TEMPERATURE = {t_pick}</div>
              <div style="font-weight:800; font-size:1.05rem; margin:0.3rem 0;">{bento_msg[0]}</div>
              <p style="font-size:0.88rem; margin:0;">{bento_msg[1]}</p>
            </div>
            """)
        with sim_col2:
            tok_pick = st.radio("Simulate Output Budget", ["120 Tokens (SMS)", "350 Tokens (Standard)", "850 Tokens (Comprehensive)"], horizontal=True)
            tok_desc = {
                "120 Tokens (SMS)": "Designed for 2G rural phones and WhatsApp/SMS relay (1-2 urgent actions + verification warning).",
                "350 Tokens (Standard)": "Sweet spot for What -> Why structured bullets, timeline, and compact SMS summary.",
                "850 Tokens (Comprehensive)": "Full deep seasonal crop-rotation rationale across organic pest cycles.",
            }[tok_pick]
            render_html(f"""
            <div class="bento-rec">
              <div class="eyebrow">BUDGET = {html.escape(tok_pick)}</div>
              <div style="font-weight:800; font-size:1.05rem; margin:0.3rem 0;">Field Delivery Format</div>
              <p style="font-size:0.88rem; margin:0;">{html.escape(tok_desc)}</p>
            </div>
            """)

        st.markdown("**Iterative Prompt Evolution Ledger (v1 -> v2 -> v3)**")
        render_html(f"""
        <div class="bento-rec" style="overflow-x:auto;">
          <table style="width:100%; border-collapse:collapse; font-size:0.88rem;">
            <thead>
              <tr style="border-bottom:1.5px solid {T['border']}; text-align:left;">
                <th style="padding:0.55rem 0.6rem;">Version</th>
                <th style="padding:0.55rem 0.6rem;">Issue Observed</th>
                <th style="padding:0.55rem 0.6rem;">Refinement Applied</th>
                <th style="padding:0.55rem 0.6rem;">Clarity</th>
              </tr>
            </thead>
            <tbody>
              <tr style="border-bottom:1px solid {T['border']};">
                <td style="padding:0.55rem 0.6rem; font-weight:700;">v1 (FA1 Baseline)</td>
                <td style="padding:0.55rem 0.6rem;">Long generic paragraphs and missed Aridisol sand limits</td>
                <td style="padding:0.55rem 0.6rem;">Added XML Farm Context and 5-Pillar separation</td>
                <td style="padding:0.55rem 0.6rem;">~62%</td>
              </tr>
              <tr style="border-bottom:1px solid {T['border']};">
                <td style="padding:0.55rem 0.6rem; font-weight:700;">v2 (Structured Text)</td>
                <td style="padding:0.55rem 0.6rem;">Suggested crops lacked causal agro reasoning</td>
                <td style="padding:0.55rem 0.6rem;">Enforced Recommendation + Why per action step</td>
                <td style="padding:0.55rem 0.6rem;">~86%</td>
              </tr>
              <tr>
                <td style="padding:0.55rem 0.6rem; font-weight:700;">v3 (FA2 JSON Schema)</td>
                <td style="padding:0.55rem 0.6rem;">T=0.9 hallucination risk on pest chemical ratios</td>
                <td style="padding:0.55rem 0.6rem;">Default T=0.20, JSON schema, KVK gate, and 120-tok SMS</td>
                <td style="padding:0.55rem 0.6rem;"><span class="ag-pill">100% Structured</span></td>
              </tr>
            </tbody>
          </table>
        </div>
        """)

    # --------------------------------------------------------------------------
    # VIEW 3: TELEMETRY & 5-POINT CHECKLIST MONITOR
    # --------------------------------------------------------------------------
    else:
        render_section_header("Usage Monitoring & Feedback (`FA2013`)", "Session Telemetry & Checklist Analytics", "Live interaction counts and 5-point farmer-utility ratings start clean at 0 until queries run.")
        m1, m2, m3 = st.columns(3, gap="medium")
        m1.metric("Live Gemini Runs", len(st.session_state.telemetry_logs))
        m2.metric("Completed 5-Point Checklists", len(st.session_state.checklist_history))
        avg_pct = (
            f"{sum(c['pct'] for c in st.session_state.checklist_history) // len(st.session_state.checklist_history)}%"
            if st.session_state.checklist_history else "—"
        )
        m3.metric("Avg Validation Quality", avg_pct)

        if st.session_state.telemetry_logs:
            df_t = pd.DataFrame(st.session_state.telemetry_logs)
            st.markdown("**API Execution Telemetry**")
            st.dataframe(df_t, width="stretch", hide_index=True)
            st.download_button("Export Execution Telemetry (.csv)", df_t.to_csv(index=False), file_name="agronova_telemetry.csv", mime="text/csv")
        else:
            st.info("No live API runs logged yet in this clean session. Run a prompt in Advisory Studio to record latency and region stats.")

        if st.session_state.checklist_history:
            df_c = pd.DataFrame(st.session_state.checklist_history)
            st.markdown("**5-Point Feedback Checklist Log**")
            st.dataframe(df_c, width="stretch", hide_index=True)
            st.download_button("Export Checklist Audit (.csv)", df_c.to_csv(index=False), file_name="agronova_checklist_audit.csv", mime="text/csv")


if __name__ == "__main__":
    main()
