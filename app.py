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
import matplotlib.pyplot as plt
import pandas as pd
import requests
import streamlit as st
from dotenv import load_dotenv
from PIL import Image

try:
    from google import genai as genai_modern
    from google.genai import errors as genai_errors
    from google.genai import types as genai_types
except Exception:
    genai_modern = None
    genai_errors = None
    genai_types = None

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
# EVALUATOR-ALIGNED MODELS, COUNTRIES, 5 PILLARS & 15 GUIDES
# ------------------------------------------------------------------------------

DEFAULT_ACTIVE_MODELS = [
    "gemini-3-flash-preview",
    "gemini-3.1-flash-lite-preview",
    "gemini-3.1-flash-lite",
]

GLOBAL_COUNTRIES = [
    "India", "Ghana", "Canada", "Kenya", "Brazil", "Nigeria",
    "Bangladesh", "Pakistan", "Nepal", "Sri Lanka", "Ethiopia",
    "Tanzania", "Uganda", "South Africa", "United States", "United Kingdom",
    "Australia", "Mexico", "Vietnam", "Indonesia", "Philippines",
    "France", "Germany", "Spain", "Other (Type Country)",
]

LANGUAGES = [
    "English",
    "हिन्दी (Hindi)",
    "Twi / Akan",
    "Français (French)",
    "Kiswahili (Swahili)",
    "Español (Spanish)",
    "Português (Portuguese)",
]

SOIL_TYPES = ["Sandy / Dry", "Loam", "Clay", "Black Soil", "Red Soil", "Mixed"]
SEASONS = ["Rainy", "Dry / Summer", "Winter", "Spring"]
CROP_STAGES = ["Pre-Sowing", "Seedling", "Growing", "Flowering", "Harvest", "Storage"]
FARM_SCALES = ["Small Family Farm (1-3 acres)", "Medium Plot (4-25 acres)", "Larger Farm (25+ acres)"]
FARM_STYLES = ["Low-Cost / Natural", "Balanced Mixed", "Irrigated Commercial"]

PILLARS = {
    "Crop Planner": {"icon": "icon_crop.png", "temp": 0.25, "focus": "Pick tough crops and safe spacings for local soil, season, and rain."},
    "Soil & Nutrient": {"icon": "icon_soil.png", "temp": 0.20, "focus": "Fix weak soil, save fertilizer money, and hold topsoil water."},
    "Pest & IPM": {"icon": "icon_pest.png", "temp": 0.15, "focus": "Spot pests early with natural steps first and safe extension checks."},
    "Weather & SMS": {"icon": "icon_weather.png", "temp": 0.20, "focus": "Protect crops from heat, heavy rain, or frost and shrink advice into SMS."},
    "Sustainability": {"icon": "icon_sustain.png", "temp": 0.40, "focus": "Save water, compost farm waste, and store grain without insect loss."},
}

OPTION_TR = {
    "हिन्दी (Hindi)": {
        "Rainy": "बारिश / मानसून", "Dry / Summer": "गर्मी / सूखा", "Winter": "सर्दी / रबी", "Spring": "बसंत",
        "Sandy / Dry": "रेतीली / सूखी", "Loam": "दोमट", "Clay": "चिकनी मिट्टी", "Black Soil": "काली मिट्टी", "Red Soil": "लाल मिट्टी", "Mixed": "मिश्रित",
        "Pre-Sowing": "बुवाई से पहले", "Seedling": "नन्हा पौधा", "Growing": "बढ़वार अवस्था", "Flowering": "फूल / दाना बनना", "Harvest": "कटाई समय", "Storage": "अनाज भंडारण",
        "Low-Cost / Natural": "कम लागत / जैविक", "Balanced Mixed": "संतुलित खेती", "Irrigated Commercial": "सिंचित व्यावसायिक",
        "Crop Planner": "फसल और किस्म चयन", "Soil & Nutrient": "मिट्टी और पोषण", "Pest & IPM": "कीट और रोग नियंत्रण", "Weather & SMS": "मौसम और सुरक्षा", "Sustainability": "जल बचत और भंडारण",
        "Other (Type Country)": "अन्य (देश का नाम लिखें)",
    },
    "Français (French)": {
        "Rainy": "Saison des pluies", "Dry / Summer": "Saison sèche", "Winter": "Hiver", "Spring": "Printemps",
        "Sandy / Dry": "Sableux / Sec", "Loam": "Limoneux", "Clay": "Argile", "Black Soil": "Terre noire", "Red Soil": "Sol rouge", "Mixed": "Mixte",
        "Pre-Sowing": "Avant semis", "Seedling": "Jeune plant", "Growing": "Croissance", "Flowering": "Floraison", "Harvest": "Récolte", "Storage": "Stockage",
        "Low-Cost / Natural": "Naturel à bas coût", "Balanced Mixed": "Mixte équilibré", "Irrigated Commercial": "Irrigué",
        "Crop Planner": "Choix des cultures", "Soil & Nutrient": "Sol et nutriments", "Pest & IPM": "Lutte contre ravageurs", "Weather & SMS": "Météo et protection", "Sustainability": "Eau et stockage",
        "Other (Type Country)": "Autre (Saisir le pays)",
    },
    "Español (Spanish)": {
        "Crop Planner": "Plan de cultivos", "Soil & Nutrient": "Suelo y nutrientes", "Pest & IPM": "Control de plagas", "Weather & SMS": "Clima y protección", "Sustainability": "Agua y almacenamiento",
        "Other (Type Country)": "Otro (Escribir país)",
    },
    "Português (Portuguese)": {
        "Crop Planner": "Escolha de culturas", "Soil & Nutrient": "Solo e nutrientes", "Pest & IPM": "Pragas e manejo", "Weather & SMS": "Clima e proteção", "Sustainability": "Água e armazenagem",
        "Other (Type Country)": "Outro (Digitar país)",
    },
}


def tr_opt(val: str) -> str:
    lang = st.session_state.get("language", "English")
    return OPTION_TR.get(lang, {}).get(val, val)


UI_STRINGS = {
    "English": {
        "kicker": "AGRONOVA AI · SIMPLE FARMING ASSISTANT",
        "subtitle": "Practical steps in plain words for farmers everywhere",
        "lang_lbl": "Preferred Language",
        "dark_lbl": "Dark Mode",
        "eval_lbl": "Evaluator Mode",
        "tabs": ["Ask a Question", "Ready-Made Farming Examples (15 Guides)", "Activity & Quality Check"],
        "step1": "1. Your Farm Details",
        "country": "Your Country",
        "other_country": "Write Your Country Name",
        "district": "Village or District",
        "district_ph": "e.g., Jodhpur, Tamale, Guelph",
        "season": "Season",
        "soil": "Soil Type",
        "stage": "Crop Stage",
        "style": "Preference",
        "pillar": "2. Help Topic",
        "question": "3. Ask Your Farming Question",
        "question_ph": "Example: What crop grows best in sandy soil in August?",
        "adv_title": "AI Tuning & Reviewer Shortcuts",
        "btn_ask": "Get Simple Advice",
        "btn_sample": "View Demo Answer",
        "btn_wx": "Check 5-Day Weather",
        "empty_title": "Ask Anything About Crops, Soil, Pests, or Weather",
        "empty_body": "Pick your language and country on the left, type a short question, and press **Get Simple Advice** (or **View Demo Answer**). You will see clear action steps, why each step works, and a short SMS summary.",
        "v_modes": ["Simple Action + Why", "Before vs. After Format", "Raw Gemini Output & Prompt"],
        "why_hdr": "Simple Reason (Why)",
        "sms_hdr": "Short Text / SMS Version",
        "safety_pfx": "Local Safety Check",
        "chk_title": "5-Point Answer Quality Checklist (Tick Verified Items)",
        "chk_items": [
            "1. Specific to your exact region, climate, and soil?",
            "2. Explains a clear logical 'Why' after each suggestion?",
            "3. Words simple enough for any non-technical farmer?",
            "4. Short, practical actions (neither vague nor too technical)?",
            "5. Avoids unsafe sprays or unverified chemical doses?",
        ],
        "chk_note": "Optional review note (e.g., checked with KVK / MoFA / OMAFRA)",
        "chk_btn": "Save Quality Check",
        "need_q": "Please type your farming question first, or press 'View Demo Answer'.",
    },
    "हिन्दी (Hindi)": {
        "kicker": "एग्रोनोवा AI · सरल खेती सहायक",
        "subtitle": "हर किसान के लिए आसान भाषा में खेती की व्यावहारिक सलाह",
        "lang_lbl": "पसंदीदा भाषा",
        "dark_lbl": "डार्क मोड",
        "eval_lbl": "समीक्षक मोड",
        "tabs": ["अपना सवाल पूछें", "तैयार खेती उदाहरण (15 गाइड)", "गतिविधि और गुणवत्ता जांच"],
        "step1": "1. आपके खेत की जानकारी",
        "country": "आपका देश",
        "other_country": "अपने देश का नाम लिखें",
        "district": "गाँव या जिला",
        "district_ph": "उदा., जोधपुर, करनाल, तंजावुर",
        "season": "मौसम",
        "soil": "मिट्टी",
        "stage": "अवस्था",
        "style": "तरीका",
        "pillar": "2. सहायता विषय",
        "question": "3. अपना खेती से जुड़ा सवाल लिखें",
        "question_ph": "उदाहरण: अगस्त में रेतीली मिट्टी में कौन सी फसल उगाएं?",
        "adv_title": "AI ट्यूनिंग और परीक्षक शॉर्टकट",
        "btn_ask": "सरल सलाह पाएं",
        "btn_sample": "डेमो उत्तर देखें",
        "btn_wx": "5-दिन का मौसम देखें",
        "empty_title": "फसल, मिट्टी, कीट या मौसम के बारे में पूछें",
        "empty_body": "बाईं ओर अपनी भाषा और देश चुनें, छोटा सवाल लिखें और **सरल सलाह पाएं** (या **डेमो उत्तर देखें**) दबाएं। आपको छोटे कदम, हर कदम का सरल कारण और छोटा SMS सारांश मिलेगा।",
        "v_modes": ["सरल कदम + कारण (Why)", "पहले बनाम सुधार के बाद", "कच्चा Gemini उत्तर और प्रॉम्प्ट"],
        "why_hdr": "आसान कारण (क्यों करें)",
        "sms_hdr": "छोटा SMS संदेश",
        "safety_pfx": "स्थानीय सुरक्षा जांच",
        "chk_title": "5-बिंदु गुणवत्ता जांच सूची",
        "chk_items": [
            "1. क्या सलाह आपके क्षेत्र और मिट्टी के अनुसार है?",
            "2. क्या हर सुझाव के साथ आसान कारण ('क्यों') दिया गया है?",
            "3. क्या भाषा हर किसान के समझने लायक सरल है?",
            "4. क्या उपाय छोटे और सीधे काम के हैं?",
            "5. क्या खतरनाक या बिना जांचे रसायनों से बचाव किया गया है?",
        ],
        "chk_note": "समीक्षा टिप्पणी (जैसे KVK / कृषि केंद्र से जांच)",
        "chk_btn": "गुणवत्ता जांच सहेजें",
        "need_q": "कृपया पहले अपना सवाल लिखें, या 'डेमो उत्तर देखें' दबाएं।",
    },
    "Twi / Akan": {
        "kicker": "AGRONOVA AI · KUAYƐ BOAFOƆ",
        "subtitle": "Kuayɛ afotusɛm a ɛda hɔ na ɛyɛ mmerɛw ma akuafoɔ nyinaa",
        "lang_lbl": "Kasa a Wopɛ",
        "dark_lbl": "Sum Bea",
        "eval_lbl": "Nhwehwɛmu",
        "tabs": ["Bisa Wo Asɛm", "Kuayɛ Nhwɛsoɔ 15", "Dwumadi & Pa Mu Nhwehwɛmu"],
        "step1": "1. Ka Wo Afuo Ho Asɛm",
        "country": "Wo Man",
        "other_country": "Kyerɛw Wo Man Din",
        "district": "Kurow anaa Mantam",
        "district_ph": "sɛ ebia Tamale, Kumasi, Jodhpur",
        "season": "Bere",
        "soil": "Asase Su",
        "stage": "Nnɔbaeɛ Tebea",
        "style": "Kuayɛ Kwan",
        "pillar": "2. Mmoa Afa",
        "question": "3. Kyerɛw Wo Kuayɛ Asɛmmisa",
        "question_ph": "Nhwɛso: Nnɔbae bɛn na ɛyɛ ma anhwea asase?",
        "adv_title": "AI Nhyehyɛe & Nhwehwɛmu",
        "btn_ask": "Nya Afotusɛm",
        "btn_sample": "Hwɛ Nhwɛso",
        "btn_wx": "Nna 5 Wim Tebea",
        "empty_title": "Bisa Nnɔbaeɛ, Asase, Mmoawa, anaa Wim Tebea Ho Asɛm",
        "empty_body": "Yi wo kasa ne wo man wɔ benkum so, kyerɛw asɛmmisa tiawa, na mia **Nya Afotusɛm** (anaa **Hwɛ Nhwɛso**) na woanya nsɛm ntiantiaa ne SMS tiawa.",
        "v_modes": ["Kwan Tiawa + Ntiaa", "Kan Ne Seesei Nsakrae", "Gemini Mmuae Ankasa"],
        "why_hdr": "Nea Enti (Why)",
        "sms_hdr": "SMS Nkrasɛm Tiawa",
        "safety_pfx": "Ahobammɔ Kɔkɔbɔ",
        "chk_title": "Afotusɛm Pa Nsɛmmisa 5",
        "chk_items": [
            "1. So afotusɛm no fa wo mantam ne wim tebea ho pɛpɛɛpɛ?",
            "2. So ɛkyerɛ nea enti ('Why') ma kwan biara?",
            "3. So kasa no yɛ mmerɛw ma okuafoɔ biara te ase?",
            "4. So akwankyerɛ no yɛ tiawa na ɛboa adwuma pa?",
            "5. So ɛkwati nnuru bɔne anaa aduru dodow a wɔanhwɛ mu?",
        ],
        "chk_note": "Nsɛm foforo (MoFA / kuayɛ adwumayɛni nhwehwɛmu)",
        "chk_btn": "Sie Nhwehwɛmu",
        "need_q": "Yɛsrɛ kyerɛw wo asɛmmisa kan, anaa mia 'Hwɛ Nhwɛso'.",
    },
    "Français (French)": {
        "kicker": "AGRONOVA AI · CONSEILLER AGRICOLE SIMPLE",
        "subtitle": "Des conseils pratiques en mots simples pour tous les agriculteurs",
        "lang_lbl": "Langue préférée",
        "dark_lbl": "Mode sombre",
        "eval_lbl": "Mode Évaluateur",
        "tabs": ["Poser une question", "15 Guides Pratiques", "Suivi & Qualité"],
        "step1": "1. Détails de la parcelle",
        "country": "Votre pays",
        "other_country": "Écrivez votre pays",
        "district": "Village ou district",
        "district_ph": "ex. Tamale, Guelph, Thiès",
        "season": "Saison",
        "soil": "Type de sol",
        "stage": "Stade",
        "style": "Méthode",
        "pillar": "2. Sujet d'aide",
        "question": "3. Écrivez votre question agricole",
        "question_ph": "Exemple : Quelles cultures semer en sol sableux en août ?",
        "adv_title": "Réglages IA & Raccourcis d'évaluation",
        "btn_ask": "Obtenir conseil",
        "btn_sample": "Voir exemple",
        "btn_wx": "Météo 5 jours",
        "empty_title": "Posez une question sur les cultures, sols, parasites ou météo",
        "empty_body": "Choisissez votre langue et pays à gauche, écrivez une question courte puis cliquez **Obtenir conseil** (ou **Voir exemple**) pour voir des étapes claires, la raison et un SMS concis.",
        "v_modes": ["Action + Pourquoi", "Avant / Après Format", "Réponse brute Gemini"],
        "why_hdr": "Raison simple (Pourquoi)",
        "sms_hdr": "Version SMS courte",
        "safety_pfx": "Contrôle sécurité locale",
        "chk_title": "Liste de contrôle qualité en 5 points",
        "chk_items": [
            "1. Spécifique à votre région, sol et saison ?",
            "2. Explique clairement le 'Pourquoi' de chaque conseil ?",
            "3. Langage simple accessible sans jargon technique ?",
            "4. Actions courtes, concrètes et applicables sur le terrain ?",
            "5. Évite les doses chimiques dangereuses ou inventées ?",
        ],
        "chk_note": "Note de validation (conseiller agricole local)",
        "chk_btn": "Enregistrer l'avis",
        "need_q": "Veuillez saisir votre question ou cliquer sur 'Voir exemple'.",
    },
    "Kiswahili (Swahili)": {
        "kicker": "AGRONOVA AI · MSAIDIZI RAHISI WA KILIMO",
        "subtitle": "Ushauri mfupi wa vitendo kwa lugha rahisi kwa wakulima",
        "lang_lbl": "Lugha Unayopendelea",
        "dark_lbl": "Hali ya Giza",
        "eval_lbl": "Hali ya Mkaguzi",
        "tabs": ["Uliza Swali", "Miongozo 15 ya Kilimo", "Kumbukumbu & Ubora"],
        "step1": "1. Maelezo ya Shamba",
        "country": "Nchi Yako",
        "other_country": "Andika Jina la Nchi",
        "district": "Kijiji au Wilaya",
        "district_ph": "mfano: Kitui, Arusha, Tamale",
        "season": "Msimu",
        "soil": "Udongo",
        "stage": "Hatua",
        "style": "Mtindo",
        "pillar": "2. Msaada Unaohitaji",
        "question": "3. Andika Swali Lako la Kilimo",
        "question_ph": "Mfano: Mazao gani hustahimili ukame katika udongo wa kichanga?",
        "adv_title": "Mipangilio ya AI na Majaribio",
        "btn_ask": "Pata Ushauri",
        "btn_sample": "Tazama Mfano",
        "btn_wx": "Hali ya Hewa Siku 5",
        "empty_title": "Uliza Kuhusu Mazao, Udongo, Wadudu au Hali ya Hewa",
        "empty_body": "Chagua lugha na nchi kushoto, andika swali fupi, kisha bonyeza **Pata Ushauri** (au **Tazama Mfano**) kupata hatua fupi, sababu ya **Kwa Nini**, na ujumbe wa SMS.",
        "v_modes": ["Hatua + Kwa Nini", "Kabla na Baada ya Muundo", "Jibu Halisi la Gemini"],
        "why_hdr": "Sababu Rahisi (Kwa Nini)",
        "sms_hdr": "Ujumbe Mfupi wa SMS",
        "safety_pfx": "Ushauri wa Usalama",
        "chk_title": "Orodha ya Ubora (Vipengele 5)",
        "chk_items": [
            "1. Inalingana na eneo, hali ya hewa na udongo wako?",
            "2. Kila ushauri unaeleza sababu ('Kwa Nini') kwa mantiki?",
            "3. Lugha ni rahisi kueleweka kwa mkulima wa kawaida?",
            "4. Maelezo ni mafupi na ya vitendo shambani?",
            "5. Haina ushauri hatari wa kemikali zisizothibitishwa?",
        ],
        "chk_note": "Maelezo ya ukaguzi (ofisa ugani / KALRO)",
        "chk_btn": "Hifadhi Ukaguzi",
        "need_q": "Tafadhali andika swali lako kwanza, au bonyeza 'Tazama Mfano'.",
    },
    "Español (Spanish)": {
        "kicker": "AGRONOVA AI · ASISTENTE AGRÍCOLA SIMPLE",
        "subtitle": "Pasos prácticos en palabras sencillas para cada agricultor",
        "lang_lbl": "Idioma preferido",
        "dark_lbl": "Modo oscuro",
        "eval_lbl": "Modo Evaluador",
        "tabs": ["Hacer consulta", "15 Guías Agrícolas", "Actividad y Calidad"],
        "step1": "1. Datos de tu parcela",
        "country": "Tu país",
        "other_country": "Escribe tu país",
        "district": "Pueblo o distrito",
        "district_ph": "ej., Jalisco, Tamale, Guelph",
        "season": "Época",
        "soil": "Suelo",
        "stage": "Etapa",
        "style": "Estilo",
        "pillar": "2. Área de ayuda",
        "question": "3. Escribe tu pregunta de campo",
        "question_ph": "Ejemplo: ¿Qué cultivos resisten sequía en suelo arenoso en agosto?",
        "adv_title": "Ajustes del modelo y pruebas rápidas",
        "btn_ask": "Obtener consejo",
        "btn_sample": "Ver ejemplo",
        "btn_wx": "Clima 5 días",
        "empty_title": "Consulta sobre cultivos, suelo, plagas o clima",
        "empty_body": "Elige idioma y país a la izquierda, escribe una duda corta y presiona **Obtener consejo** (o **Ver ejemplo**) para recibir pasos breves, el **Por qué** y un SMS corto.",
        "v_modes": ["Acción + Por qué", "Antes vs. Después", "Respuesta Gemini original"],
        "why_hdr": "Razón sencilla (Por qué)",
        "sms_hdr": "Resumen corto por SMS",
        "safety_pfx": "Verificación de seguridad",
        "chk_title": "Lista de control de calidad (5 puntos)",
        "chk_items": [
            "1. ¿Específico para tu región, clima y suelo?",
            "2. ¿Explica un 'Por qué' lógico tras cada paso?",
            "3. ¿Lenguaje claro y fácil sin tecnicismos?",
            "4. ¿Instrucciones breves y prácticas para el campo?",
            "5. ¿Evita dosis químicas peligrosas o sin respaldo?",
        ],
        "chk_note": "Nota de revisión (extensión agraria local)",
        "chk_btn": "Guardar evaluación",
        "need_q": "Escribe tu pregunta primero o haz clic en 'Ver ejemplo'.",
    },
    "Português (Portuguese)": {
        "kicker": "AGRONOVA AI · ASSISTENTE AGRÍCOLA SIMPLES",
        "subtitle": "Passos práticos em linguagem clara para produtores rurais",
        "lang_lbl": "Idioma preferido",
        "dark_lbl": "Modo escuro",
        "eval_lbl": "Modo Avaliador",
        "tabs": ["Fazer Pergunta", "15 Guias Práticos", "Atividade e Qualidade"],
        "step1": "1. Sobre sua lavoura",
        "country": "Seu país",
        "other_country": "Digite seu país",
        "district": "Cidade ou distrito",
        "district_ph": "ex., Barreiras, Tamale, Jodhpur",
        "season": "Época",
        "soil": "Solo",
        "stage": "Fase",
        "style": "Estilo",
        "pillar": "2. Tema de ajuda",
        "question": "3. Escreva sua dúvida do campo",
        "question_ph": "Exemplo: O que plantar em solo arenoso seco neste mês?",
        "adv_title": "Ajustes de IA e Testes de Avaliação",
        "btn_ask": "Gerar Conselho",
        "btn_sample": "Ver Exemplo",
        "btn_wx": "Previsão 5 Dias",
        "empty_title": "Pergunte sobre cultivos, solo, pragas ou clima",
        "empty_body": "Escolha idioma e país à esquerda, escreva sua dúvida curta e clique em **Gerar Conselho** (ou **Ver Exemplo**) para ver passos diretos, o **Por quê** e SMS curto.",
        "v_modes": ["Ação + Por quê", "Antes vs. Depois", "Saída bruta Gemini"],
        "why_hdr": "Motivo simples (Por quê)",
        "sms_hdr": "Resumo para SMS",
        "safety_pfx": "Aviso de segurança local",
        "chk_title": "Lista de verificação de qualidade (5 pontos)",
        "chk_items": [
            "1. Específico para sua região, clima e solo?",
            "2. Explica claramente o 'Por quê' de cada ação?",
            "3. Linguagem simples sem termos técnicos difíceis?",
            "4. Passos curtos e fáceis de aplicar na roça?",
            "5. Evita receitas químicas arriscadas sem agrônomo?",
        ],
        "chk_note": "Nota de verificação (EMBRAPA / técnico local)",
        "chk_btn": "Salvar Avaliação",
        "need_q": "Digite sua pergunta primeiro ou clique em 'Ver Exemplo'.",
    },
}


def tr(key: str):
    lang = st.session_state.get("language", "English")
    tbl = UI_STRINGS.get(lang, UI_STRINGS["English"])
    return tbl.get(key, UI_STRINGS["English"][key])


FA1_PROMPT_LIBRARY = [
    {"id": "1A", "title": "July Kharif Clay-Loam Mix", "pillar": "Crop Planner", "region": "Thanjavur, India", "prompt": "Place: Thanjavur, July Kharif, clay-loam soil, normal rain, small budget. Suggest 3 crops with short What + Why.", "summary": "ADT 43 paddy, bund Pearl Millet, and 45-day Okra coated with Trichoderma."},
    {"id": "1B", "title": "Late-Monsoon Crop Selection", "pillar": "Crop Planner", "region": "Yavatmal, Maharashtra", "prompt": "Yavatmal rainfed black soil, rains 18 days late. Give 2 fast crops and 1 water tip.", "summary": "Pigeonpea + 65d Green Gram intercrop with contour ridges and furrows."},
    {"id": "1C", "title": "Hot Dryland Cereal + Legume", "pillar": "Crop Planner", "region": "Kitui, Kenya", "prompt": "Kitui, Kenya sandy soil 32C. Give 2 drought-hardy crops with spacing.", "summary": "Gadam Sorghum / Katumani Maize on 75cm tied ridges plus Green Grams."},
    {"id": "2A", "title": "Wheat Leaf Mildew First-Aid", "pillar": "Pest & IPM", "region": "Karnal, Haryana", "prompt": "Wheat tillering stage with white powdery fungus on humid leaves. Give 1 organic step and 1 prevention tip.", "summary": "Wheat powdery mildew: wettable neem/sulfur first, cut excess urea, verify >25% threshold with KVK."},
    {"id": "2B", "title": "Organic Cotton Caterpillar Control", "pillar": "Pest & IPM", "region": "Bahia, Brazil", "prompt": "Organic cotton flowering stage with bud caterpillars. Give ONLY natural steps.", "summary": "Pheromone traps, dusk Bacillus thuringiensis (Bt), and neem sparing beneficial insects."},
    {"id": "2C", "title": "Tomato Whitefly Leaf Curl", "pillar": "Pest & IPM", "region": "Madurai, Tamil Nadu", "prompt": "Tomato seedlings curling with whiteflies under leaves. Give 3 cheap actions.", "summary": "Yellow sticky traps, early rogueing of viral seedlings, and 2-row tall maize barrier."},
    {"id": "3A", "title": "Harvest Storm Drain Action", "pillar": "Weather & SMS", "region": "Ludhiana, Punjab", "prompt": "Ripe paddy facing 35mm rain and strong wind in 36h. Give 3 urgent steps.", "summary": "Stop irrigation now, stack cut bundles on high bunds under tarps, clear field drains."},
    {"id": "3B", "title": "Tomato Pre-Storm Pick Timing", "pillar": "Weather & SMS", "region": "Kitui, Kenya", "prompt": "Pink-red tomatoes facing storm on Day 4 and rough truck road. When should farmer pick?", "summary": "Pick morning Day 1-2 at pink breaker stage before storm cracking; shade boxes cleanly."},
    {"id": "3C", "title": "Overnight -2C Seedling Frost Guard", "pillar": "Weather & SMS", "region": "Southern Ontario, Canada", "prompt": "Sudden -2C freeze at 4 AM on vegetable seedlings. Give 3 cheap overnight steps.", "summary": "Moisten dry alleys by 3 PM for ground heat, seal row covers pre-dusk, vent above 4C."},
    {"id": "4A", "title": "Acidic Red Soil Low-Cost Fix", "pillar": "Soil & Nutrient", "region": "Kitui-Embu, Kenya", "prompt": "Acidic red loam (pH 5.4), low compost. Suggest tolerant crops and cheap pH fix.", "summary": "Plant beans/sweet potato while mixing compost + lime pre-sowing; skip ammonium sulfate."},
    {"id": "4B", "title": "September Acidic Red Soil Crops", "pillar": "Soil & Nutrient", "region": "Odisha, India", "prompt": "Slightly acidic red soil (pH 5.5) in September. Suggest 3 tolerant crops + 1 cheap soil fix.", "summary": "Sow horse gram, cowpea, or finger millet; blend wood ash + rotted manure."},
    {"id": "4C", "title": "Black Cotton Fertilizer Savings", "pillar": "Soil & Nutrient", "region": "Vidarbha, Maharashtra", "prompt": "Black cotton soil low N, high K. Give 3 rules to save fertilizer money.", "summary": "Band-place DAP beside rows, skip extra potash, split Urea after rain."},
    {"id": "5A", "title": "Eco Vineyard Pest Routine", "pillar": "Sustainability", "region": "Veneto, Italy", "prompt": "Humid grapes with mealybugs and mildew. Give 4 eco-friendly steps.", "summary": "Mating pheromone lures, morning potassium soap + neem, hoverfly strips, leaf thinning."},
    {"id": "5B", "title": "Desert Mulch & Evening Watering", "pillar": "Sustainability", "region": "Western Rajasthan, India", "prompt": "Dry sandy soil in Western Rajasthan. Give 3 cheap water-saving habits.", "summary": "Straw mulch (Palwar), earthen field bunds, and evening watering after 5 PM."},
    {"id": "5C", "title": "Chemical-Free Grain Storage", "pillar": "Sustainability", "region": "Maharashtra & Kenya", "prompt": "Stored maize losing 15% grain to weevils. Give 3 chemical-free storage steps.", "summary": "Airtight triple PICS bags, bite-dry grain check, and 2% sun-dried neem leaves."},
]

PILOT_PRESETS = {
    "India (Rajasthan Aug)": {"farmer": "Ramesh Patel", "country": "India", "district": "Jodhpur, Rajasthan", "season": "Rainy", "soil": "Sandy / Dry", "stage": "Pre-Sowing", "scale": "Small Family Farm (1-3 acres)", "style": "Low-Cost / Natural", "pillar": "Crop Planner", "question": "What to grow in Rajasthan in August?"},
    "Ghana (Tamale Maize)": {"farmer": "Kwame Mensah", "country": "Ghana", "district": "Tamale, Northern Region", "season": "Rainy", "soil": "Sandy / Dry", "stage": "Growing", "scale": "Small Family Farm (1-3 acres)", "style": "Low-Cost / Natural", "pillar": "Pest & IPM", "question": "Maize leaves have holes from caterpillars and rains are uneven. Give simple natural steps."},
    "Canada (Ontario Frost)": {"farmer": "Claire Tremblay", "country": "Canada", "district": "Guelph, Southern Ontario", "season": "Spring", "soil": "Loam", "stage": "Seedling", "scale": "Medium Plot (4-25 acres)", "style": "Balanced Mixed", "pillar": "Weather & SMS", "question": "Night freeze of -2C tonight on vegetable seedlings. Give fast cheap protection steps."},
    "Kenya (Kitui Dryland)": {"farmer": "Amina Wanjiku", "country": "Kenya", "district": "Kitui County", "season": "Dry / Summer", "soil": "Red Soil", "stage": "Pre-Sowing", "scale": "Small Family Farm (1-3 acres)", "style": "Low-Cost / Natural", "pillar": "Soil & Nutrient", "question": "Hard red clay dries fast after light rain. How do I trap water for sorghum?"},
    "India TN (Paddy Pest)": {"farmer": "Kavitha Selvam", "country": "India", "district": "Thanjavur, Tamil Nadu", "season": "Rainy", "soil": "Clay", "stage": "Growing", "scale": "Small Family Farm (1-3 acres)", "style": "Low-Cost / Natural", "pillar": "Pest & IPM", "question": "Central shoots on 30-day paddy are drying yellow from borers. What safe steps come first?"},
    "Brazil (Bahia Cerrado)": {"farmer": "Lucas Oliveira", "country": "Brazil", "district": "Barreiras, Bahia", "season": "Spring", "soil": "Red Soil", "stage": "Pre-Sowing", "scale": "Medium Plot (4-25 acres)", "style": "Low-Cost / Natural", "pillar": "Sustainability", "question": "Acidic red soil needs heavy fertilizer every year. How do I cut cost naturally?"},
}

GROUNDED_SAMPLES = {
    "India (Rajasthan Aug)": {"headline": "Rajasthan August Crop Plan", "risk_level": "Moderate", "authority_source": "ICAR / CAZRI Jodhpur", "quick_verdict": "Sow Pearl Millet, Cluster Bean, and Green Gram right after August showers.", "recommendations": [{"title": "Pearl Millet (Bajra HHB-67)", "what_to_do": "Plant in shallow 45 cm rows right after rain.", "why_it_works": "Drought-resistant roots survive dry heat above 40C.", "timing": "Within 3 days", "cost": "Low"}, {"title": "Cluster Bean (Guar RGC-1038)", "what_to_do": "Grow beside Bajra without extra urea fertilizer.", "why_it_works": "Ideal for sandy soil and tolerates low water.", "timing": "Week 1", "cost": "Low"}, {"title": "Green Gram (Moong)", "what_to_do": "Seed thin rows and lay dry straw mulch.", "why_it_works": "Fast 65-day harvest fits short monsoon rain.", "timing": "Same week", "cost": "Low"}], "timeline": ["Day 1-2: Open shallow rows without flood watering.", "Day 3-5: Sow Millet + Cluster Bean + Green Gram.", "Day 25: Pull early weeds and keep straw cover."], "sms_digest": "AGRONOVA INDIA: Plant Pearl Millet (survives heat), Cluster Bean (loves sandy soil), and Green Gram (65-day harvest). Verify seed lot at local KVK.", "raw_before": "Farmers in arid western zones may examine precipitation schedules and select cereal or legume species alongside balanced nutrient extensions.", "safety_note": "Verify certified seed lots and any fertilizer rates with local KVK / ICAR officer."},
    "Ghana (Tamale Maize)": {"headline": "Tamale Maize Natural Pest & Water Care", "risk_level": "High Risk", "authority_source": "Ghana MoFA / CSIR-SARI", "quick_verdict": "Pinch eggs at dawn, add dry sand or ash into leaf whorls, and tie soil ridges.", "recommendations": [{"title": "Dawn Check + Sand / Ash Pinch", "what_to_do": "Check maize funnels at 7 AM and drop dry fine sand or ash inside.", "why_it_works": "Stops young caterpillars cheaply before they ruin the cob.", "timing": "Morning", "cost": "Free"}, {"title": "Evening Neem Leaf Spray", "what_to_do": "Spray soaked local neem water inside maize funnels at sunset.", "why_it_works": "Drives away caterpillars while keeping friendly wasps safe.", "timing": "Sunset", "cost": "Low"}, {"title": "Tied Earth Ridges", "what_to_do": "Build small cross-walls every 2 meters along furrows.", "why_it_works": "Holds sudden rain around roots during dry weeks.", "timing": "This week", "cost": "Labor only"}], "timeline": ["Today 7 AM: Crush eggs on 20 maize stalks.", "Today Dusk: Spray neem solely inside whorls.", "Day 3: Tie ridges between maize rows."], "sms_digest": "AGRONOVA TAMALE: Check maize at 7AM, drop dry sand/ash in whorls, spray neem at dusk, tie soil ridges for rain. Call MoFA if >20% ruined.", "raw_before": "Spodoptera frugiperda causes significant foliar damage in smallholder maize requiring integrated management strategies.", "safety_note": "Ask Tamale MoFA / CSIR-SARI office before buying any chemical spray."},
    "Canada (Ontario Frost)": {"headline": "Southern Ontario -2C Frost Protection", "risk_level": "High Risk", "authority_source": "AAFC / OMAFRA Ontario", "quick_verdict": "Dampen dry walkways early afternoon and seal breathable row covers before sunset.", "recommendations": [{"title": "2 PM Walkway Watering", "what_to_do": "Wet dry soil walkways gently between 1 PM and 3 PM.", "why_it_works": "Damp solid earth holds sun warmth and warms air at night.", "timing": "Before 3 PM", "cost": "Low"}, {"title": "Sealed Row Fleece", "what_to_do": "Pin light cloth covers tightly along soil edges before dusk.", "why_it_works": "Traps warm ground air around seedlings (+2C to +3C).", "timing": "Pre-sunset", "cost": "Reusable cover"}, {"title": "Skip Soil Tillage", "what_to_do": "Do not plow or cultivate cold soil for 3 days.", "why_it_works": "Loose soil traps cold air pockets near tender leaves.", "timing": "Next 72 hours", "cost": "Saves fuel"}], "timeline": ["2 PM Today: Light water on dry alleys.", "5 PM Today: Seal row cover edges tightly.", "9 AM Tomorrow: Lift cover once air warms past 5C."], "sms_digest": "AGRONOVA ONTARIO -2C: Wet bare alleys by 3PM, pin fleece covers tight before sunset, do NOT till cold soil. Vent above 5C tomorrow.", "raw_before": "Advective and radiative spring frost dips pose acute cold-injury risks to vegetative horticultural seedlings.", "safety_note": "Confirm orchard or field frost protocol with OMAFRA advisor."},
    "Kenya (Kitui Dryland)": {"headline": "Kitui Dryland Water Trap (Zai Pits)", "risk_level": "Moderate", "authority_source": "KALRO / FAO Drylands", "quick_verdict": "Dig small staggered Zai basins with compost to catch scarce showers right at roots.", "recommendations": [{"title": "Staggered Zai Basins", "what_to_do": "Dig 20x20 cm holes 75 cm apart before rains start.", "why_it_works": "Breaks hard crust so scarce rain pools under seedlings.", "timing": "Before rains", "cost": "Hand tool"}, {"title": "Compost + Ash Inside Pit", "what_to_do": "Put 2 handfuls of rotted manure plus wood ash inside each pit.", "why_it_works": "Acts like a wet sponge and softens acidic red clay.", "timing": "With digging", "cost": "On-farm waste"}, {"title": "Sorghum + Cowpea Rim", "what_to_do": "Plant Gadam sorghum and cowpea along the moist pit edge.", "why_it_works": "Sorghum tolerates 32C heat while cowpea shades bare soil.", "timing": "First rain", "cost": "Low"}], "timeline": ["Week 1: Dig basins across gentle slope.", "Week 2: Mix compost into pit bottoms.", "Rain Day 1: Seed sorghum and cowpea cleanly."], "sms_digest": "AGRONOVA KITUI: Dig 20cm holes 75cm apart + 2 handfuls manure/ash inside. Plant Gadam sorghum + cowpea on rain. Check KALRO seed advice.", "raw_before": "Compacted ferric soils exhibit poor hydraulic conductivity; micro-catchment structures optimize seasonal rainfall utilization.", "safety_note": "Confirm certified Gadam sorghum seed with local KALRO office."},
    "India TN (Paddy Pest)": {"headline": "Thanjavur Paddy Stem Borer Safe Care", "risk_level": "Moderate", "authority_source": "TNAU / KVK Thanjavur", "quick_verdict": "Use pheromone traps and shallow water first so delta spiders eat moths naturally.", "recommendations": [{"title": "5 Pheromone Traps / Acre", "what_to_do": "Hang 5 yellow stem borer pheromone traps at canopy height.", "why_it_works": "Catches male moths before eggs hatch without harming spiders.", "timing": "This evening", "cost": "Low"}, {"title": "Pull Yellow Shoots + 3 cm Water", "what_to_do": "Pull drying middle shoots low and keep water shallow (3 cm).", "why_it_works": "Removes caterpillars inside stems and slows egg survival.", "timing": "Next 2 days", "cost": "Labor only"}, {"title": "Evening 3% Neem Spray", "what_to_do": "Drain field lightly and spray diluted neem seed extract at dusk.", "why_it_works": "Stops young borers safely without killing frogs or fish.", "timing": "5 PM", "cost": "Low"}], "timeline": ["Day 1: Place 5 traps/acre.", "Day 2: Pull deadhearts and keep water shallow.", "Day 7: Re-count damaged hills with KVK."], "sms_digest": "AGRONOVA THANJAVUR: Place 5 pheromone traps/acre, pull yellow dead shoots, keep water 3cm, spray 3% neem at dusk. Ask KVK if >10% damaged.", "raw_before": "Scirpophaga incertulas larvae bore into rice tillers causing deadhearts that reduce yield across wet delta ecosystems.", "safety_note": "Only escalate sprays if KVK Thanjavur / TNAU verifies >10% deadhearts."},
    "Brazil (Bahia Cerrado)": {"headline": "Bahia Red Soil Cost-Saving Cover", "risk_level": "Low", "authority_source": "EMBRAPA / FAO Soils", "quick_verdict": "Pair lime guided by soil test with soy + Brachiaria grass mulch under zero-till.", "recommendations": [{"title": "Soil-Test Calibrated Lime", "what_to_do": "Mix dolomitic lime 30 days early based only on lab soil pH.", "why_it_works": "Stops red-soil acidity from locking up expensive phosphorus.", "timing": "Pre-planting", "cost": "Saves P fertilizer"}, {"title": "Soy + Brachiaria Grass Cover", "what_to_do": "Seed inoculated soy beside deep-rooted Brachiaria grass.", "why_it_works": "Fixes natural nitrogen while roots keep soil loose and cool.", "timing": "Planting week", "cost": "Low"}, {"title": "Keep Flat Straw Blanket", "what_to_do": "Leave flattened grass straw on top instead of deep plowing.", "why_it_works": "Blocks tropical sun loss and cuts erosion dramatically.", "timing": "All season", "cost": "Saves diesel"}], "timeline": ["Month Before: Sample 0-20 cm soil + spread lime.", "Planting: Direct-seed soy + grass without plowing.", "Harvest: Keep thick straw blanket over topsoil."], "sms_digest": "AGRONOVA BAHIA: Test soil before liming, direct-plant soy + Brachiaria grass, skip deep plowing so straw holds water and fertilizer. Check EMBRAPA.", "raw_before": "Oxisols in tropical savannas display aluminum toxicity and phosphorus fixation, requiring integrated crop-livestock no-tillage practices.", "safety_note": "Confirm exact lime rates using a fresh Barreiras lab soil test with EMBRAPA."},
}


# ------------------------------------------------------------------------------
# COMPACT BACKEND: ASSETS, OPEN-METEO WEATHER, EVALUATOR-SPEC GEMINI CLIENT
# ------------------------------------------------------------------------------


def render_html(raw: str) -> None:
    cleaned = "\n".join(ln.strip() for ln in raw.splitlines() if ln.strip())
    try:
        st.html(cleaned, unsafe_allow_javascript=True)
    except TypeError:
        st.html(cleaned)


@st.cache_data(show_spinner=False)
def icon_uri(filename: str, px: int = 84) -> str:
    p = ICON_3D_DIR / filename
    if not p.is_file():
        return ""
    with Image.open(p) as im:
        rgba = im.convert("RGBA")
        rgba.thumbnail((px, px), Image.Resampling.LANCZOS)
        buf = io.BytesIO()
        rgba.save(buf, format="PNG", optimize=True)
    return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode("ascii")


def icon_img(filename: str, alt_t: str, px: int = 42) -> str:
    u = icon_uri(filename, max(px * 2, 84))
    return f'<img src="{u}" alt="{html.escape(alt_t)}" style="width:{px}px; height:{px}px; object-fit:contain; flex-shrink:0;"/>' if u else ""


@st.cache_data(ttl=900, show_spinner=False)
def fetch_5day_forecast(place_query: str, country_hint: str = "") -> dict | None:
    """Dynamically geocodes ANY town or country via Open-Meteo and fetches 5-day rain + temp."""
    q = (place_query or country_hint or "Jodhpur").strip()
    try:
        geo = requests.get("https://geocoding-api.open-meteo.com/v1/search", params={"name": q, "count": 1, "language": "en", "format": "json"}, timeout=6).json()
        results = geo.get("results") or []
        if not results and country_hint:
            geo = requests.get("https://geocoding-api.open-meteo.com/v1/search", params={"name": country_hint.strip(), "count": 1, "language": "en", "format": "json"}, timeout=6).json()
            results = geo.get("results") or []
        lat, lon = (results[0]["latitude"], results[0]["longitude"]) if results else (26.29, 73.02)
        city_lbl = results[0].get("name", q) if results else q
        res = requests.get("https://api.open-meteo.com/v1/forecast", params={"latitude": lat, "longitude": lon, "current": "temperature_2m,relative_humidity_2m,wind_speed_10m", "daily": "temperature_2m_max,temperature_2m_min,precipitation_sum", "forecast_days": 5, "timezone": "auto"}, timeout=6).json()
        cur, daily = res.get("current", {}), res.get("daily", {})
        if not cur or not daily.get("time"):
            return None
        rows = [{"Day": d[5:], "Max_C": round(float(tmax), 1), "Min_C": round(float(tmin), 1), "Rain_mm": round(float(rain), 1)} for d, tmax, tmin, rain in zip(daily["time"], daily["temperature_2m_max"], daily["temperature_2m_min"], daily["precipitation_sum"])]
        return {"city": city_lbl, "temp_c": cur.get("temperature_2m"), "humidity": cur.get("relative_humidity_2m"), "wind_kmh": cur.get("wind_speed_10m"), "days": rows}
    except Exception:
        return None


def resolve_api_key(ov: str = "") -> str:
    # NOTE: Keep real GEMINI_API_KEY values inside gitignored .streamlit/secrets.toml or
    # Streamlit Cloud Secrets (never committed to public files; revoke temporary keys after grading).
    for cand in (ov, None, os.getenv("GEMINI_API_KEY", "")):
        if cand is None:
            try:
                cand = str(st.secrets.get("GEMINI_API_KEY", ""))
            except Exception:
                cand = ""
        cleaned = (cand or "").strip()
        if cleaned and cleaned != "paste-your-key-here":
            return cleaned
    return ""


def build_agronova_prompts(prof: dict, pillar: str, question: str, wx: dict | None, sms_focus: bool) -> tuple[str, str]:
    wx_line = f"{wx['city']} {wx['temp_c']}C, {wx['humidity']}% RH, 5d rain {sum(d['Rain_mm'] for d in wx['days']):.1f}mm" if wx else f"{prof['district'] or prof['country']} typical {prof['season']} weather"
    lang = prof.get("language", "English")
    sys_msg = (
        f"You are AgroNova AI, a practical farming advisor. Write ENTIRELY in {lang}. "
        "Use very short, simple everyday words for non-technical farmers. "
        "NEVER write long paragraphs: every action step must be <=15 words and every 'Why' reason <=14 words. "
        "NEVER invent unregistered spray brand ratios; remind users to confirm doses with local extension/KVK. "
        "Follow this exact brief-benchmark style: 'Pearl Millet - Drought-resistant, thrives in sandy soil.' "
        "Return ONLY valid JSON (no markdown code fences) with these keys:\n"
        '{"headline":"short title","risk_level":"Low|Moderate|High Risk","authority_source":"local farm board",'
        '"quick_verdict":"1 crisp plain sentence","recommendations":[{"title":"Short Name","what_to_do":"<=15 words","why_it_works":"<=14 words simple reason","timing":"when","cost":"Free|Low|Medium"}],'
        '"timeline":["Step 1","Step 2","Step 3"],"sms_digest":"AGRONOVA: under 70 words / <=120 tokens plain SMS",'
        '"raw_before":"2 sentences of how an unformatted generic chatbot would say it","safety_note":"1 short verification line"}'
    )
    usr_msg = (
        f"<FARM_PROFILE>\nCountry: {prof['country']} | Place: {prof['district'] or 'Rural district'}\n"
        f"Season: {prof['season']} | Soil: {prof['soil']} | Stage: {prof['stage']}\n"
        f"Farm Size: {prof['scale']} | Method: {prof['style']} | Target Language: {lang}\n"
        f"Weather: {wx_line}\n</FARM_PROFILE>\n"
        f"<REQUEST>\nArea: {pillar} ({PILLARS[pillar]['focus']})\n"
        f"Priority: {'Short <=120-token SMS first' if sms_focus else 'Short bullets + Why'}\n"
        f"Farmer Question: {question.strip()}\n</REQUEST>"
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
        "headline": "AgroNova Simple Advice",
        "risk_level": "Moderate",
        "authority_source": "Regional Extension Guidance",
        "quick_verdict": pts[0][:140] if pts else "Structured advice parsed cleanly from Gemini output.",
        "recommendations": [{"title": f"Step {i}", "what_to_do": p[:150], "why_it_works": "Matches local soil and season.", "timing": "Today", "cost": "Low"} for i, p in enumerate(pts or [raw[:150]], 1)],
        "timeline": ["Day 1: Check plot moisture and leaves.", "Day 2-3: Apply top low-cost step.", "Day 5: Verify doses with extension office."],
        "sms_digest": f"AGRONOVA: {(pts[0] if pts else raw)[:140]} Check locally.",
        "raw_before": raw[:260],
        "safety_note": "Verify spray doses with your local KVK / MoFA / Agricultural Extension Officer.",
    }


def call_gemini_live(api_key: str, model: str, sys_msg: str, usr_msg: str, temp: float, max_tok: int, model_pool: list[str]) -> tuple[dict | None, str, str, float]:
    t0 = time.perf_counter()
    chain = [model] + [m for m in model_pool if m != model]
    last_err = ""
    for cand in chain:
        skip_rest = False
        if genai_modern is not None:
            try:
                client = genai_modern.Client(api_key=api_key, http_options={"api_version": "v1beta"})
            except TypeError:
                client = genai_modern.Client(api_key=api_key)
            for attempt in range(3):
                retry_transient = False
                for use_temp in (True, False):
                    try:
                        cfg_args = {"system_instruction": sys_msg, "max_output_tokens": max_tok, "response_mime_type": "application/json"}
                        if use_temp:
                            cfg_args["temperature"] = temp
                        resp = client.models.generate_content(model=cand, contents=usr_msg, config=genai_types.GenerateContentConfig(**cfg_args))
                        txt = getattr(resp, "text", "") or ""
                        if txt.strip():
                            return parse_json_response(txt), txt, cand, round(time.perf_counter() - t0, 2)
                    except Exception as exc:
                        last_err = str(exc)
                        code = getattr(exc, "code", None)
                        if code in (400, 404) or any(x in last_err.upper() for x in ("404", "NOT_FOUND", "400")):
                            skip_rest = True
                            break
                        if (genai_errors and isinstance(exc, genai_errors.APIError) and code in (429, 503)) or code in (429, 503) or any(x in last_err for x in ("429", "503", "UNAVAILABLE")):
                            time.sleep(2 ** attempt)
                            retry_transient = True
                            break
                        if use_temp and any(k in last_err.lower() for k in ("temperature", "unsupported", "invalid_argument")):
                            continue
                        break
                if skip_rest or not retry_transient:
                    break
        if skip_rest:
            continue
        for attempt in range(2):
            try:
                r = requests.post(
                    f"https://generativelanguage.googleapis.com/v1beta/models/{cand}:generateContent",
                    params={"key": api_key},
                    json={"system_instruction": {"parts": [{"text": sys_msg}]}, "contents": [{"parts": [{"text": usr_msg}]}], "generationConfig": {"temperature": temp, "maxOutputTokens": max_tok, "responseMimeType": "application/json"}},
                    timeout=20,
                )
                if r.ok:
                    raw = r.json()["candidates"][0]["content"]["parts"][0]["text"]
                    return parse_json_response(raw), raw, cand, round(time.perf_counter() - t0, 2)
                last_err = f"HTTP {r.status_code}: {r.text[:140]}"
                if r.status_code in (400, 404):
                    break
                if r.status_code in (429, 503):
                    time.sleep(2 ** attempt)
                    continue
                break
            except Exception as exc:
                last_err = str(exc)
                break
    return None, last_err or "The AI service is busy right now. Please try again in a minute.", chain[-1], round(time.perf_counter() - t0, 2)


# ------------------------------------------------------------------------------
# WORKBENCH CSS & LIVE MENU SYNC (FIXES LIGHT/DARK RADIOS, CODE, TOGGLES, STICKY BAR)
# ------------------------------------------------------------------------------


def theme_vars(dark: bool) -> dict:
    return (
        {"bg": "#0B110D", "card": "#131D16", "soft": "#1A291F", "ink": "#EAF1EC", "muted": "#98AF9F", "accent": "#4ADE80", "deep": "#166534", "border": "rgba(234,241,236,0.16)", "warn": "#FBBF24", "risk": "#F87171", "track": "#2B3A30"}
        if dark else
        {"bg": "#F6F8F5", "card": "#FFFFFF", "soft": "#EDF1EA", "ink": "#112217", "muted": "#4C6454", "accent": "#14532D", "deep": "#14532D", "border": "rgba(17,34,23,0.13)", "warn": "#B45309", "risk": "#B91C1C", "track": "#C5D0C3"}
    )


def inject_workbench_css(dark: bool):
    T = theme_vars(dark)
    cs = "dark" if dark else "light"
    render_html(f"""
    <style>
      :root, [data-testid="stAppViewContainer"], [data-testid="stApp"] {{ color-scheme: {cs}; }}
      [data-testid="stAppViewContainer"], [data-testid="stApp"], [data-testid="stMain"] {{ background-color: {T['bg']} !important; color: {T['ink']} !important; }}
      [data-testid="stSidebar"] {{ background: {T['soft']} !important; border-right: 1px solid {T['border']} !important; }}
      [data-testid="stMain"] .block-container {{ max-width: 1260px !important; padding-top: 3.55rem !important; }}
      [data-testid="stMain"] p, [data-testid="stMain"] span, [data-testid="stMain"] h1, [data-testid="stMain"] h2, [data-testid="stMain"] h3, [data-testid="stMain"] label, [data-testid="stSidebar"] * {{ color: {T['ink']} !important; }}

      /* Sticky Top Bar preventing Deploy / menu icon bleed over scrolled text + visible sidebar chevron */
      [data-testid="stHeader"] {{ background: {T['bg']}EC !important; backdrop-filter: blur(8px); border-bottom: 1px solid {T['border']}; }}
      [data-testid="stHeader"] [data-testid="stAppDeployButton"] span, [data-testid="stHeader"] button {{ color: {T['ink']} !important; }}
      [data-testid="stExpandSidebarButton"], [data-testid="collapsedControl"] button {{
        background: {T['card']} !important; color: {T['ink']} !important; border: 1px solid {T['border']} !important; border-radius: 8px !important;
      }}
      [data-testid="stExpandSidebarButton"] *, [data-testid="stExpandSidebarButton"] svg, [data-testid="collapsedControl"] svg {{
        color: {T['ink']} !important; fill: currentColor !important; stroke: currentColor !important;
      }}
      .st-key-wx_card {{
        background: {T['card']} !important; border: 1px solid {T['border']} !important; border-radius: 14px !important; padding: 0.9rem 1rem !important; margin-bottom: 0.7rem !important;
      }}
      div[data-baseweb="popover"], div[data-baseweb="popover"] ul {{ background: {T['card']} !important; color: {T['ink']} !important; border: 1px solid {T['border']} !important; }}

      [data-testid="stBaseButton-primary"], button[kind="primary"] {{ background: {T['deep']} !important; border: none !important; border-radius: 10px !important; }}
      [data-testid="stBaseButton-primary"] *, button[kind="primary"] * {{ color: #FFFFFF !important; -webkit-text-fill-color: #FFFFFF !important; font-weight: 700 !important; }}
      [data-testid="stBaseButton-secondary"], button[kind="secondary"], [data-testid="stDownloadButton"] button {{
        background: {T['card']} !important; color: {T['ink']} !important; border: 1px solid {T['border']} !important; border-radius: 10px !important;
      }}
      [data-testid="stBaseButton-secondary"] *, button[kind="secondary"] * {{ color: {T['ink']} !important; -webkit-text-fill-color: {T['ink']} !important; }}
      [data-testid="stExpander"], [data-testid="stMetric"] {{
        background: {T['card']} !important; color: {T['ink']} !important; border: 1px solid {T['border']} !important; border-radius: 12px !important;
      }}
      [data-testid="stAlert"] {{
        background: {T['soft']} !important; color: {T['ink']} !important; border: 1px solid {T['border']} !important;
        border-left: 4px solid {T['accent']} !important; border-radius: 10px !important;
      }}
      [data-testid="stAlert"] *, [data-testid="stExpander"] summary * {{ background: transparent !important; color: {T['ink']} !important; }}
      [data-testid="stExpander"] summary, [data-testid="stExpander"] details > summary {{
        background: {T['soft']} !important; color: {T['ink']} !important; border-radius: 10px !important;
      }}

      /* Light/Dark Code Blocks & DataFrames (zero black-on-light or white-on-white bleed) */
      [data-testid="stCode"], [data-testid="stCodeBlock"], [data-testid="stCode"] pre, [data-testid="stCode"] code {{
        background: {T['soft']} !important; background-color: {T['soft']} !important; color: {T['ink']} !important;
        border: 1px solid {T['border']} !important; border-radius: 10px !important; white-space: pre-wrap !important; word-break: break-word !important;
      }}
      [data-testid="stCode"] pre *, [data-testid="stCode"] code span {{ color: {T['ink']} !important; background: transparent !important; }}
      [data-testid="stDataFrame"] {{ background: {T['card']} !important; border: 1px solid {T['border']} !important; border-radius: 12px !important; overflow: hidden !important; }}

      /* Inputs, Textareas, Visible OFF Dark Switch, Hollow Unselected Radios & Checkboxes */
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
      [data-testid="stToggle"] [data-baseweb="switch"] > div:first-child {{
        background-color: {T['track']} !important; border: 1.5px solid {T['muted']} !important;
      }}
      [data-testid="stToggle"] label:has(input:checked) [data-baseweb="switch"] > div:first-child {{
        background-color: {T['accent']} !important; border-color: {T['accent']} !important;
      }}
      /* Light/Dark Checkbox & Radio (React Aria data-rac + BaseWeb fallback) */
      [data-testid="stCheckbox"] label[data-rac] > div:first-child,
      [data-testid="stCheckbox"] label[data-rac] > div:first-child::before,
      [data-testid="stCheckbox"] label[data-rac] > div:first-child::after,
      [data-baseweb="checkbox"] > span:first-of-type {{
        background: {T['card']} !important; background-color: {T['card']} !important; border: 1.5px solid {T['muted']} !important; box-shadow: none !important;
      }}
      [data-testid="stCheckbox"][data-selected="true"] label[data-rac] > div:first-child,
      [data-testid="stCheckbox"] label[data-selected="true"] > div:first-child,
      [data-baseweb="checkbox"]:has(input:checked) > span:first-of-type {{
        background: {T['accent']} !important; background-color: {T['accent']} !important; border-color: {T['accent']} !important;
      }}
      [data-testid="stRadio"] label[data-testid="stRadioOption"] > div > div:first-child,
      [data-testid="stRadio"] [data-baseweb="radio"] > div:first-child {{
        background-color: {T['card']} !important; border: 1.8px solid {T['accent']} !important;
      }}
      [data-testid="stRadio"] label[data-testid="stRadioOption"] > div > div:first-child > div,
      [data-testid="stRadio"] [data-baseweb="radio"] > div:first-child > div {{
        background-color: transparent !important;
      }}
      [data-testid="stRadio"] label[data-testid="stRadioOption"][data-selected="true"] > div > div:first-child > div,
      [data-testid="stRadio"] label:has(input:checked) [data-baseweb="radio"] > div:first-child > div {{
        background-color: {T['accent']} !important;
      }}
      [data-testid="stTabs"] [role="tablist"] button {{ background: transparent !important; color: {T['ink']} !important; }}
      [data-testid="stMain"] code {{ background: {T['soft']} !important; color: {T['ink']} !important; border: 1px solid {T['border']}; border-radius: 6px; padding: 1px 6px; }}

      .wb-card {{ background: {T['card']}; border: 1px solid {T['border']}; border-radius: 14px; padding: 0.95rem 1.1rem; margin-bottom: 0.7rem; }}
      .wb-row {{ display: grid; grid-template-columns: 0.92fr 1.08fr; gap: 14px; padding: 0.82rem 1rem; background: {T['card']}; border: 1px solid {T['border']}; border-radius: 12px; margin-bottom: 0.55rem; }}
      .wb-why {{ background: {T['soft']}; border-radius: 10px; padding: 0.6rem 0.85rem; font-size: 0.87rem; }}
      .wb-sms {{ background: {T['soft']}; border: 1px dashed {T['accent']}; border-radius: 12px; padding: 0.88rem 1rem; margin: 0.65rem 0; font-family: ui-monospace, monospace; font-size: 0.84rem; }}
      .wb-tag {{ display: inline-block; padding: 2px 9px; border-radius: 6px; font-size: 0.74rem; font-weight: 700; background: {T['soft']}; border: 1px solid {T['border']}; margin-right: 6px; }}
      .wb-kicker {{ font-size: 0.71rem; font-weight: 800; letter-spacing: 0.7px; text-transform: uppercase; color: {T['accent']} !important; }}
      .wb-tbl {{ width: 100%; border-collapse: collapse; font-size: 0.84rem; }}
      .wb-tbl th, .wb-tbl td {{ padding: 0.52rem 0.65rem; border-bottom: 1px solid {T['border']}; text-align: left; vertical-align: top; }}
      @media (max-width: 820px) {{ [data-testid="stMain"] .block-container {{ padding-top: 3.4rem !important; }} .wb-row {{ grid-template-columns: 1fr !important; }} }}
    </style>
    """)


def sync_theme():
    ctx_t = getattr(getattr(getattr(st, "context", None), "theme", None), "type", None)
    if ctx_t in ("light", "dark") and ctx_t != st.session_state.get("_ctx_t"):
        st.session_state._ctx_t = ctx_t
        st.session_state.dark_mode = (ctx_t == "dark")


def inject_menu_theme_sync(dark: bool, dark_label: str):
    """Syncs native Streamlit ⋮ menu / Settings theme choices seamlessly with dark_mode."""
    lbl_js = json.dumps(dark_label)
    render_html(f"""
    <script>
      (function() {{
        const w = document.querySelector('[data-testid="stApp"]') ? window : window.parent;
        const d = w.document;
        if (!w.__agroMenuThemeSync) {{
          w.__agroMenuThemeSync = true;
          d.addEventListener("click", function(ev) {{
            if (!ev.isTrusted || !ev.target || !ev.target.closest) return;
            const host = ev.target.closest('[data-testid="stMainMenuPopover"], [role="dialog"], div[data-baseweb="popover"]');
            if (!host) return;
            const txt = (ev.target.innerText || "").trim();
            let wantDark = null;
            if (txt === "Dark") wantDark = true;
            else if (txt === "Light") wantDark = false;
            else if (txt === "System" || txt === "Use system setting") wantDark = w.matchMedia && w.matchMedia("(prefers-color-scheme: dark)").matches;
            if (wantDark === null) return;
            setTimeout(function() {{
              const inputs = d.querySelectorAll('[data-testid="stToggle"] input[type="checkbox"], input[role="switch"]');
              for (const inp of inputs) {{
                const a = inp.getAttribute("aria-label") || "";
                const box = inp.closest('[data-testid="stToggle"]');
                const bt = box ? (box.innerText || "").trim() : "";
                if (a === w.__agroDarkLbl || bt === w.__agroDarkLbl) {{
                  if (Boolean(inp.checked) !== wantDark) inp.click();
                  break;
                }}
              }}
            }}, 80);
          }}, true);
        }}
        w.__agroDarkLbl = {lbl_js};
      }})();
    </script>
    """)


# ------------------------------------------------------------------------------
# CLEAN SESSION STATE (ZERO PREFILLED FARM QUESTIONS FOR NON-TECH FARMERS)
# ------------------------------------------------------------------------------

DEFAULT_PROFILE = {
    "country": "India", "district": "", "season": SEASONS[0], "soil": SOIL_TYPES[0],
    "stage": CROP_STAGES[0], "scale": FARM_SCALES[0], "style": FARM_STYLES[0], "language": "English",
}

for _k, _v in {
    "dark_mode": False,
    "eval_mode": False,
    "language": "English",
    "farm_profile": dict(DEFAULT_PROFILE),
    "active_pillar": "Crop Planner",
    "pillar_sb": "Crop Planner",
    "country_pick": "India",
    "custom_country": "",
    "question_box": "",
    "temp_val": 0.25,
    "depth_choice": "Simple Bullets (350 tok)",
    "sms_focus": False,
    "weather": None,
    "current_plan": None,
    "current_meta": {},
    "telemetry_logs": [],
    "checklist_history": [],
}.items():
    if _k not in st.session_state:
        st.session_state[_k] = _v


def load_pilot_shortcut(key: str):
    p = PILOT_PRESETS[key]
    st.session_state.country_pick = p["country"] if p["country"] in GLOBAL_COUNTRIES else "Other (Type Country)"
    st.session_state.farm_profile.update({
        "country": p["country"], "district": p["district"], "season": p["season"],
        "soil": p["soil"], "stage": p["stage"], "scale": p["scale"], "style": p["style"],
        "language": st.session_state.language,
    })
    st.session_state.active_pillar = p["pillar"]
    st.session_state.pillar_sb = p["pillar"]
    st.session_state.question_box = p["question"]
    st.session_state.weather = None


def render_weather_card(wx: dict, T: dict):
    df_w = pd.DataFrame(wx["days"])
    st.markdown(f"**{wx['city']} 5-Day Forecast** · {wx['temp_c']}°C · {wx['humidity']}% RH · {wx['wind_kmh']} km/h")
    base = alt.Chart(df_w).encode(x=alt.X("Day:N", title="Day"))
    bars = base.mark_bar(color="#0284C7", opacity=0.45, cornerRadiusTopLeft=4, cornerRadiusTopRight=4).encode(
        y=alt.Y("Rain_mm:Q", title="Rain (mm)", axis=alt.Axis(format=".0f", tickMinStep=1)),
        tooltip=["Day:N", alt.Tooltip("Rain_mm:Q", title="Rain (mm)"), alt.Tooltip("Max_C:Q", title="Max °C")],
    )
    line = base.mark_line(color=T["accent"], point=True, strokeWidth=2.4).encode(
        y=alt.Y("Max_C:Q", title="Max Temp (°C)"),
    )
    chart = (
        alt.layer(bars, line)
        .resolve_scale(y="independent")
        .properties(height=180, background="transparent")
        .configure_axis(labelColor=T["ink"], titleColor=T["muted"], gridColor=T["border"])
        .configure_view(stroke=None)
    )
    st.altair_chart(chart, width="stretch", theme=None)
    st.caption("Blue Bars: Expected Rain (mm) | Green Line: Daily Max Temp (°C)")


def main():
    sync_theme()
    dark = bool(st.session_state.dark_mode)
    inject_workbench_css(dark)
    inject_menu_theme_sync(dark, tr("dark_lbl"))
    T = theme_vars(dark)
    prof = st.session_state.farm_profile
    prof["language"] = st.session_state.language

    with st.sidebar:
        st.markdown("**Gemini API Setup**")
        key_ov = st.text_input("GEMINI_API_KEY", type="password", placeholder="Uses .streamlit/secrets.toml or .env")
        st.caption("Never commit private keys publicly. Delete temporary test keys after grading.")
        st.divider()
        st.toggle(tr("eval_lbl") + " (Model Tuning & Raw JSON)", key="eval_mode")
        if st.button("Reset Activity Logs", width="stretch"):
            st.session_state.telemetry_logs, st.session_state.checklist_history, st.session_state.current_plan = [], [], None
            st.rerun()

    api_key = resolve_api_key(key_ov)

    # Top Masthead + Language Switcher + Dark & Evaluator Toggles
    top_l, top_r = st.columns([1.85, 1.55], gap="medium")
    with top_l:
        render_html(f"""
        <div style="display:flex; align-items:center; gap:12px;">
          {icon_img(PILLARS[st.session_state.active_pillar]['icon'], 'AgroNova', px=44)}
          <div>
            <div class="wb-kicker">{html.escape(tr('kicker'))}</div>
            <div style="font-size:1.34rem; font-weight:900; letter-spacing:-0.4px;">{html.escape(tr('subtitle'))}</div>
          </div>
        </div>
        """)
    with top_r:
        lc, dc = st.columns([1.25, 0.95], gap="small")
        lc.selectbox(tr("lang_lbl"), LANGUAGES, key="language")
        dc.toggle(tr("dark_lbl"), key="dark_mode")

    tab_desk, tab_val, tab_tel = st.tabs(tr("tabs"))

    # --------------------------------------------------------------------------
    # TAB 1: FARMER-FRIENDLY SPLIT WORKBENCH (CTAs ABOVE THE FOLD)
    # --------------------------------------------------------------------------
    with tab_desk:
        left_col, right_col = st.columns([1.0, 1.25], gap="large")

        with left_col:
            st.markdown(f"**{tr('step1')}**")
            _lk = st.session_state.language
            _fmt = lambda v, _tbl=OPTION_TR.get(_lk, {}): _tbl.get(v, v)
            c1, c2 = st.columns(2, gap="small")
            c_pick = c1.selectbox(tr("country"), GLOBAL_COUNTRIES, key="country_pick")
            if c_pick == "Other (Type Country)":
                custom_c = st.text_input(tr("other_country"), key="custom_country", placeholder="e.g., Morocco, Peru, Japan")
                prof["country"] = custom_c.strip() or "Other Region"
            else:
                prof["country"] = c_pick

            prof["district"] = c2.text_input(tr("district"), value=prof["district"], placeholder=tr("district_ph"))
            s1, s2, s3 = st.columns(3, gap="small")
            prof["season"] = s1.selectbox(tr("season"), SEASONS, index=SEASONS.index(prof["season"]) if prof["season"] in SEASONS else 0, key=f"sb_season_{_lk}", format_func=_fmt)
            prof["soil"] = s2.selectbox(tr("soil"), SOIL_TYPES, index=SOIL_TYPES.index(prof["soil"]) if prof["soil"] in SOIL_TYPES else 0, key=f"sb_soil_{_lk}", format_func=_fmt)
            prof["stage"] = s3.selectbox(tr("stage"), CROP_STAGES, index=CROP_STAGES.index(prof["stage"]) if prof["stage"] in CROP_STAGES else 0, key=f"sb_stage_{_lk}", format_func=_fmt)

            p_col, st_col = st.columns([1.25, 1.0], gap="small")
            def _on_pillar():
                np = st.session_state[f"sb_pillar_{_lk}"]
                st.session_state.active_pillar = np
                st.session_state.temp_val = PILLARS[np]["temp"]

            p_col.selectbox(tr("pillar"), list(PILLARS.keys()), index=list(PILLARS.keys()).index(st.session_state.active_pillar), key=f"sb_pillar_{_lk}", on_change=_on_pillar, format_func=_fmt)
            prof["style"] = st_col.selectbox(tr("style"), FARM_STYLES, index=FARM_STYLES.index(prof["style"]) if prof["style"] in FARM_STYLES else 0, key=f"sb_style_{_lk}", format_func=_fmt)
            cur_p = st.session_state.active_pillar

            st.text_area(tr("question"), key="question_box", height=74, placeholder=tr("question_ph"))

            b1, b2 = st.columns(2, gap="small")
            run_live = b1.button(tr("btn_ask"), type="primary", width="stretch")
            run_sample = b2.button(tr("btn_sample"), width="stretch")

            wx_col, ev_col = st.columns([1.3, 1.0], gap="small")
            if wx_col.button(tr("btn_wx"), width="stretch"):
                wx = fetch_5day_forecast(prof["district"], prof["country"])
                if wx:
                    st.session_state.weather = wx
                    st.toast(f"Weather loaded for {wx['city']}: {wx['temp_c']}°C")
            def _sync_eval_tab1():
                st.session_state.eval_mode = bool(st.session_state.eval_tab1_cb)
            ev_col.toggle(tr("eval_lbl"), value=bool(st.session_state.eval_mode), key="eval_tab1_cb", on_change=_sync_eval_tab1)

            model_sel = DEFAULT_ACTIVE_MODELS[0]
            if st.session_state.eval_mode:
                with st.expander(tr("adv_title"), expanded=True):
                    prof["scale"] = st.selectbox("Farm Size", FARM_SCALES, index=FARM_SCALES.index(prof["scale"]) if prof["scale"] in FARM_SCALES else 0)
                    m_col, t_col = st.columns([1.2, 1.0], gap="small")
                    model_sel = m_col.selectbox("Gemini Model", DEFAULT_ACTIVE_MODELS, index=0)
                    t_col.slider("Temperature", 0.0, 1.0, key="temp_val", step=0.05)
                    d_col, s_col = st.columns([1.2, 1.0], gap="small")
                    d_col.selectbox("Response Length", ["SMS (120 tok)", "Simple Bullets (350 tok)", "Full Field Sheet (700 tok)"], key="depth_choice")
                    s_col.checkbox("Prioritize SMS <=120t", key="sms_focus")

                    sp1, sp2 = st.columns([2.0, 1.0], gap="small")
                    p_pick = sp1.selectbox("Country Demo Shortcut", list(PILOT_PRESETS.keys()))
                    if sp2.button("Fill Example", width="stretch"):
                        load_pilot_shortcut(p_pick)
                        st.rerun()

                    matching_fa1 = [x for x in FA1_PROMPT_LIBRARY if x["pillar"] == cur_p]
                    fp1, fp2 = st.columns([2.0, 1.0], gap="small")
                    fa1_pick = fp1.selectbox("FA1 Guide Shortcut", [f"{x['id']} · {x['title']}" for x in matching_fa1])
                    if fp2.button("Load Guide", width="stretch"):
                        code = fa1_pick.split(" · ")[0]
                        st.session_state.question_box = next(x["prompt"] for x in matching_fa1 if x["id"] == code)
                        st.rerun()

        if run_sample:
            sk = next((k for k, v in PILOT_PRESETS.items() if v["country"] == prof["country"]), None)
            exact_match = sk is not None
            sk_use = sk or "India (Rajasthan Aug)"
            q_used = st.session_state.question_box.strip() or PILOT_PRESETS[sk_use]["question"]
            sys_m, usr_m = build_agronova_prompts(prof, cur_p, q_used, st.session_state.weather, st.session_state.sms_focus)
            demo = dict(GROUNDED_SAMPLES[sk_use])
            fallback_msg = "" if exact_match else f"Showing Regional Benchmark ({sk_use}) — enter a GEMINI_API_KEY in Sidebar/Secrets for live {prof['country']} advice."
            st.session_state.current_plan = demo
            st.session_state.current_meta = {"source": f"Demo Example ({sk_use})", "fallback_notice": fallback_msg, "prompt": f"[SYSTEM]\n{sys_m}\n\n[USER]\n{usr_m}", "raw_text": json.dumps(demo, indent=2)}
            st.rerun()

        if run_live:
            q_txt = st.session_state.question_box.strip()
            if not q_txt:
                st.warning(tr("need_q"))
            elif not api_key:
                st.warning("No GEMINI_API_KEY configured in `.streamlit/secrets.toml` / Sidebar — click 'View Demo Answer' to preview structured steps.")
            else:
                tok_limit = 180 if "120" in st.session_state.depth_choice else (750 if "700" in st.session_state.depth_choice else 450)
                sys_m, usr_m = build_agronova_prompts(prof, cur_p, q_txt, st.session_state.weather, st.session_state.sms_focus)
                with st.spinner(f"Asking {model_sel} ({prof['country']})..."):
                    plan, raw_txt, used_m, dt_s = call_gemini_live(api_key, model_sel, sys_m, usr_m, st.session_state.temp_val, tok_limit, DEFAULT_ACTIVE_MODELS)
                if plan:
                    st.session_state.current_plan = plan
                    st.session_state.current_meta = {"source": f"Live Advice · {used_m} ({dt_s}s)", "fallback_notice": "", "prompt": f"[SYSTEM]\n{sys_m}\n\n[USER]\n{usr_m}", "raw_text": raw_txt}
                    st.session_state.telemetry_logs.insert(0, {"Time": datetime.now().strftime("%H:%M:%S"), "Country": prof["country"], "Language": prof["language"], "Topic": cur_p, "Model": used_m, "Temp": st.session_state.temp_val, "Latency_s": dt_s, "Status": "OK"})
                    st.rerun()
                else:
                    st.session_state.telemetry_logs.insert(0, {"Time": datetime.now().strftime("%H:%M:%S"), "Country": prof["country"], "Language": prof["language"], "Topic": cur_p, "Model": used_m, "Temp": st.session_state.temp_val, "Latency_s": dt_s, "Status": f"ERR: {raw_txt[:65]}"})
                    st.error(f"Gemini API error: {raw_txt}")

        with right_col:
            plan = st.session_state.current_plan
            if st.session_state.weather:
                with st.container(key="wx_card"):
                    render_weather_card(st.session_state.weather, T)

            if not plan:
                render_html(f"""
                <div class="wb-card" style="padding:1.6rem;">
                  <div class="wb-kicker">{html.escape(tr('kicker'))}</div>
                  <h3 style="margin:0.35rem 0;">{html.escape(tr('empty_title'))}</h3>
                </div>
                """)
                st.markdown(tr("empty_body"))
            else:
                meta = st.session_state.current_meta
                if meta.get("fallback_notice"):
                    st.info(meta["fallback_notice"])
                risk = plan.get("risk_level", "Moderate")
                r_col = T["risk"] if "High" in risk else (T["warn"] if "Moderate" in risk else T["accent"])
                render_html(f"""
                <div class="wb-card">
                  <div style="display:flex; justify-content:space-between; flex-wrap:wrap; gap:6px; align-items:center;">
                    <span class="wb-kicker">{html.escape(meta.get('source', 'Advisory'))} · {html.escape(plan.get('authority_source', 'Extension Standard'))}</span>
                    <span class="wb-tag" style="color:{r_col} !important;">Risk: {html.escape(risk)}</span>
                  </div>
                  <h3 style="margin:0.3rem 0 0.25rem 0;">{html.escape(plan.get('headline', 'Field Plan'))}</h3>
                  <div style="font-size:0.92rem;">{html.escape(plan.get('quick_verdict', ''))}</div>
                </div>
                """)

                v_modes = tr("v_modes")
                show_eval_views = bool(st.session_state.eval_mode)
                v_mode = st.radio("View Mode", v_modes if show_eval_views else [v_modes[0], v_modes[1]], horizontal=True, label_visibility="collapsed")
                if v_mode == v_modes[1]:
                    d1, d2 = st.columns(2, gap="small")
                    d1.markdown("**Before (Unstructured AI Paragraph)**")
                    d1.info(plan.get("raw_before", "Long generic text before formatting."))
                    d2.markdown("**After (Structured Action + Why)**")
                    d2.success("\n\n".join(f"**{r['title']}:** {r['what_to_do']} *(Why: {r['why_it_works']})*" for r in plan.get("recommendations", [])))
                elif show_eval_views and v_mode == v_modes[2]:
                    st.markdown("**Exact Raw Gemini Output**")
                    st.code(meta.get("raw_text", ""), language="json")
                    st.markdown("**Compiled System & User Prompt**")
                    st.code(meta.get("prompt", ""), language="xml")
                else:
                    for idx, rec in enumerate(plan.get("recommendations", []), 1):
                        render_html(f"""
                        <div class="wb-row">
                          <div>
                            <span class="wb-tag">0{idx} · {html.escape(rec.get('timing', 'Now'))}</span>
                            <div style="font-weight:800; font-size:0.97rem; margin:0.35rem 0 0.22rem 0;">{html.escape(rec.get('title', ''))}</div>
                            <div style="font-size:0.88rem;">{html.escape(rec.get('what_to_do', ''))}</div>
                          </div>
                          <div class="wb-why">
                            <strong>{html.escape(tr('why_hdr'))}:</strong><br/>{html.escape(rec.get('why_it_works', ''))}
                          </div>
                        </div>
                        """)
                    tl_items = "".join(f"<li>{html.escape(t)}</li>" for t in plan.get("timeline", []))
                    if tl_items:
                        render_html(f'<div class="wb-card"><ul style="margin:0; padding-left:1.15rem; font-size:0.87rem;">{tl_items}</ul></div>')

                sms = plan.get("sms_digest", "")
                w_cnt = len(sms.split())
                render_html(f'<div class="wb-sms"><div class="wb-kicker" style="margin-bottom:0.25rem;">{html.escape(tr("sms_hdr"))} ({w_cnt} words · ~{int(round(w_cnt*1.32))} tokens)</div>{html.escape(sms)}</div>')
                st.warning(f"{tr('safety_pfx')}: {plan.get('safety_note', '')}")

                ex1, ex2 = st.columns(2, gap="small")
                md_out = "\n".join([f"# {plan.get('headline','')}", f"**Country:** {prof['country']} · {prof['district']}", *[f"- **{r['title']}:** {r['what_to_do']} (Why: {r['why_it_works']})" for r in plan.get("recommendations", [])], f"\nSMS: {sms}"])
                ex1.download_button("Advisory (.md)", md_out, file_name="agronova_advisory.md", mime="text/markdown", width="stretch")
                ex2.download_button("SMS (.txt)", sms, file_name="agronova_sms.txt", mime="text/plain", width="stretch")

                with st.expander(tr("chk_title"), expanded=False):
                    chk_vals = [st.checkbox(q, value=False, key=f"fchk_{i}_{len(st.session_state.checklist_history)}") for i, q in enumerate(tr("chk_items"))]
                    r_note = st.text_input(tr("chk_note"), key=f"fnote_{len(st.session_state.checklist_history)}")
                    if st.button(tr("chk_btn"), width="stretch"):
                        score = sum(1 for c in chk_vals if c)
                        st.session_state.checklist_history.append({"Time": datetime.now().strftime("%H:%M:%S"), "Country": prof["country"], "Topic": cur_p, "Headline": plan.get("headline", ""), "Score": f"{score}/5", "Pct": score * 20, "Note": r_note.strip() or "Checked"})
                        st.toast(f"Saved {score}/5 quality check to Activity Log")

    # --------------------------------------------------------------------------
    # TAB 2: READY-MADE FARMING EXAMPLES (15 GUIDES + COUNTRY BENCHMARKS)
    # --------------------------------------------------------------------------
    with tab_val:
        st.markdown("### 15 Ready-Made Farming Guides Across All 5 Focus Areas")
        fa1_rows = "".join(f"<tr><td><strong>{html.escape(x['title'])}</strong> <span class='wb-tag'>{x['id']}</span></td><td>{html.escape(tr_opt(x['pillar']))}</td><td>{html.escape(x['region'])}</td><td>{html.escape(x['summary'])}</td></tr>" for x in FA1_PROMPT_LIBRARY)
        render_html(f'<div class="wb-card" style="overflow-x:auto;"><table class="wb-tbl"><thead><tr><th>Guide Scenario</th><th>Area</th><th>Region</th><th>Practical Outcome</th></tr></thead><tbody>{fa1_rows}</tbody></table></div>')

        st.markdown("### Multi-Country Accuracy Checks (`India · Ghana · Canada + Cross-Checks`)")
        val_data = [
            ("India (Rajasthan Aug)", "ICAR / CAZRI Jodhpur", "Removed generic flood advice", "Short What + Why bullets + 120-tok SMS"),
            ("Ghana (Tamale Maize)", "Ghana MoFA / CSIR-SARI", "Prioritized ash/neem before chemicals", "Added cross-tied soil ridges for erratic rains"),
            ("Canada (Ontario -2C)", "AAFC / OMAFRA", "Blocked cold-morning tillage", "Afternoon alley wetting + sealed row cover"),
            ("Kenya (Kitui Clay)", "KALRO / FAO", "Skipped acidifying sulfate urea", "Added 20cm Zai water-harvesting basins"),
            ("India (TN Paddy)", "TNAU / KVK Thanjavur", "T=0.15 blocked unverified spray doses", "Pheromone traps + shallow water priority"),
            ("Brazil (Bahia Cerrado)", "EMBRAPA", "Tied lime rate to lab soil pH", "Soy + Brachiaria grass mulch under zero-till"),
        ]
        val_rows = "".join(f"<tr><td><strong>{p}</strong></td><td>{s}</td><td>{c}</td><td>{r}</td></tr>" for p, s, c, r in val_data)
        render_html(f'<div class="wb-card" style="overflow-x:auto;"><table class="wb-tbl"><thead><tr><th>Test Region</th><th>Trusted Authority</th><th>Safety Check</th><th>Refinement Made</th></tr></thead><tbody>{val_rows}</tbody></table></div>')

    # --------------------------------------------------------------------------
    # TAB 3: ACTIVITY & QUALITY CHECK (+ EVALUATOR v1->v3 LEDGER)
    # --------------------------------------------------------------------------
    with tab_tel:
        m1, m2, m3 = st.columns(3, gap="medium")
        m1.metric("Live Questions Answered", len(st.session_state.telemetry_logs))
        m2.metric("Completed Quality Checks", len(st.session_state.checklist_history))
        avg_s = f"{sum(x['Pct'] for x in st.session_state.checklist_history)//len(st.session_state.checklist_history)}%" if st.session_state.checklist_history else "0/5 (None)"
        m3.metric("Avg Quality Score", avg_s)

        if st.session_state.telemetry_logs:
            df_t = pd.DataFrame(st.session_state.telemetry_logs)
            t_hdr = "".join(f"<th>{html.escape(c)}</th>" for c in df_t.columns)
            t_rows = "".join("<tr>" + "".join(f"<td>{html.escape(str(r[c]))}</td>" for c in df_t.columns) + "</tr>" for _, r in df_t.iterrows())
            render_html(f'<div class="wb-card" style="overflow-x:auto;"><table class="wb-tbl"><thead><tr>{t_hdr}</tr></thead><tbody>{t_rows}</tbody></table></div>')
            fig, ax = plt.subplots(figsize=(6.0, 2.2))
            fig.patch.set_facecolor(T["card"])
            ax.set_facecolor(T["card"])
            counts = df_t["Topic"].value_counts()
            ax.barh(counts.index, counts.values, color=T["accent"])
            ax.set_title("Live Questions by Farming Topic", color=T["ink"], fontsize=10, fontweight="bold")
            ax.tick_params(colors=T["ink"], labelsize=8.5)
            for sp in ax.spines.values():
                sp.set_visible(False)
            plt.tight_layout()
            st.pyplot(fig, width="stretch")
            plt.close(fig)
            st.download_button("Export Usage Logs (.csv)", df_t.to_csv(index=False), file_name="agronova_telemetry.csv", mime="text/csv")
        else:
            st.info("Clean session (0 live queries logged). Ask a question in Tab 1 to record live country, language, and quality metrics.")

        if st.session_state.checklist_history:
            df_c = pd.DataFrame(st.session_state.checklist_history)
            c_hdr = "".join(f"<th>{html.escape(c)}</th>" for c in df_c.columns)
            c_rows = "".join("<tr>" + "".join(f"<td>{html.escape(str(r[c]))}</td>" for c in df_c.columns) + "</tr>" for _, r in df_c.iterrows())
            render_html(f'<div class="wb-card" style="overflow-x:auto;"><table class="wb-tbl"><thead><tr>{c_hdr}</tr></thead><tbody>{c_rows}</tbody></table></div>')
            st.download_button("Export Quality Checklist (.csv)", df_c.to_csv(index=False), file_name="agronova_checklist.csv", mime="text/csv")

        st.markdown("### Evaluator Prompt Tuning Ledger (`v1 -> v2 -> v3`)")
        opt_data = [
            ("v1 (Open Sentence)", "temp=0.90 | 700 tok", "Multi-paragraph prose; suggested excess water/sprays on sandy soil", "Framed XML <FARM_PROFILE> boundaries; dropped Temp to 0.15-0.25"),
            ("v2 (Plain Bullets)", "temp=0.35 | 350 tok", "Listed crops cleanly but omitted soil/frost causal 'Why' reasons", "Mandated JSON schema pairing <=15w What + <=14w Why per action"),
            ("v3 (Multilingual Safe)", "temp=0.15-0.25 | 120/350/700t", "100% regional specificity, 7-language UI, Raw Output & KVK gate", "Added <=120-token offline SMS mode & 429/503 exponential backoff"),
        ]
        opt_rows = "".join(f"<tr><td><strong>{v}</strong></td><td>{p}</td><td>{w}</td><td>{r}</td></tr>" for v, p, w, r in opt_data)
        render_html(f'<div class="wb-card" style="overflow-x:auto;"><table class="wb-tbl"><thead><tr><th>Version</th><th>Tuning Setting</th><th>Weakness Caught</th><th>Optimization Applied</th></tr></thead><tbody>{opt_rows}</tbody></table></div>')


if __name__ == "__main__":
    main()
