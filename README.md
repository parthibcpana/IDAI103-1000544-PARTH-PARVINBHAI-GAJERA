### Cross-Device & Browser Verification

| Viewport Profile | Theme / Language Tested | Layout & Functional Result Verified |
| :--- | :--- | :--- |
| **Desktop (`1400x850`)** | Light (`#F6F8F5`) + `English` / `Hindi` | Clean split-rail layout, zero prefilled questions, `What + Why` cards, `<=120`-tok SMS receipt, `0` console/Streamlit errors |
| **Desktop (`1400x850`)** | Forest Dark (`#0B110D`) + `⋮` Menu Sync | High-contrast dark surfaces, readable dropdowns/expanders, synchronized `Dark Mode` toggle and `⋮` theme menu |
| **Mobile (`412x915`)** | Light (`#F6F8F5`) Responsive Stack | Single-column responsive form and `What + Why` cards with `0px` horizontal overflow (`scrollWidth <= innerWidth`) |

<p align="center">
  <img src="assets/svg/agronova_hero.svg" alt="AgroNova AI Architecture from Regional Plot Context and Live Weather to Structured What + Why Agronomy Output" width="880"/>
</p>

# AgroNova AI

### Cross-Device & Browser Verification

| Viewport Profile | Theme / Language Tested | Layout & Functional Result Verified |
| :--- | :--- | :--- |
| **Desktop (`1400x850`)** | Light (`#F6F8F5`) + `English` / `Hindi` | Clean split-rail layout, zero prefilled questions, `What + Why` cards, `<=120`-tok SMS receipt, `0` console/Streamlit errors |
| **Desktop (`1400x850`)** | Forest Dark (`#0B110D`) + `⋮` Menu Sync | High-contrast dark surfaces, readable dropdowns/expanders, synchronized `Dark Mode` toggle and `⋮` theme menu |
| **Mobile (`412x915`)** | Light (`#F6F8F5`) Responsive Stack | Single-column responsive form and `What + Why` cards with `0px` horizontal overflow (`scrollWidth <= innerWidth`) |

<p align="center">
  <strong>Multilingual Smart Farming Assistant with Concise What + Why Reasoning and Offline SMS Delivery</strong><br/>
  <sub>SDG 2 Zero Hunger &amp; SDG 13 Climate Action &nbsp;|&nbsp; CRS: Artificial Intelligence &nbsp;|&nbsp; Course: Generative A.I (IDAI103)</sub>
</p>

### Cross-Device & Browser Verification

| Viewport Profile | Theme / Language Tested | Layout & Functional Result Verified |
| :--- | :--- | :--- |
| **Desktop (`1400x850`)** | Light (`#F6F8F5`) + `English` / `Hindi` | Clean split-rail layout, zero prefilled questions, `What + Why` cards, `<=120`-tok SMS receipt, `0` console/Streamlit errors |
| **Desktop (`1400x850`)** | Forest Dark (`#0B110D`) + `⋮` Menu Sync | High-contrast dark surfaces, readable dropdowns/expanders, synchronized `Dark Mode` toggle and `⋮` theme menu |
| **Mobile (`412x915`)** | Light (`#F6F8F5`) Responsive Stack | Single-column responsive form and `What + Why` cards with `0px` horizontal overflow (`scrollWidth <= innerWidth`) |

<p align="center">
  <img src="https://img.shields.io/badge/Python-3.11+-14532D?style=flat-square&logo=python&logoColor=white" alt="Python"/>
  <img src="https://img.shields.io/badge/Streamlit-Web_App-16A34A?style=flat-square&logo=streamlit&logoColor=white" alt="Streamlit"/>
  <img src="https://img.shields.io/badge/google--genai-3.5_&_3.8_Flash-0D9488?style=flat-square&logo=googlegemini&logoColor=white" alt="Google GenAI"/>
  <img src="https://img.shields.io/badge/i18n-7_Languages-0284C7?style=flat-square" alt="Multilingual UI"/>
</p>

**Student:** Parth Pravinbhai Gajera | **Candidate Registration No.:** `1000544` | **School:** Aspee Nutan Academy / WACP International

### Runnable Artifacts & Navigation

| Artifact | Purpose | Direct Link |
| :--- | :--- | :--- |
| **Main Web App** | Multilingual farmer workbench, `google-genai` retry pipeline, Open-Meteo 5-day weather, and telemetry | [app.py](app.py) |
| **Dependencies** | Lean deployment package list (`streamlit`, `google-genai`, `requests`, `pandas`, `matplotlib`, `altair`) | [requirements.txt](requirements.txt) |
| **Theme Configuration** | Dual Light (`#F6F8F5`) and Forest Dark (`#0B110D`) theme parity | [.streamlit/config.toml](.streamlit/config.toml) |
| **Visual Assets** | Downsampled 3D agronomy pillars, farmer personas, and SVG visuals | [assets/](assets/) |
| **Live App URL** | Hosted Streamlit Community Cloud deployment | *Pending final Streamlit Community Cloud deployment link* |

### Cross-Device & Browser Verification

| Viewport Profile | Theme / Language Tested | Layout & Functional Result Verified |
| :--- | :--- | :--- |
| **Desktop (`1400x850`)** | Light (`#F6F8F5`) + `English` / `Hindi` | Clean split-rail layout, zero prefilled questions, `What + Why` cards, `<=120`-tok SMS receipt, `0` console/Streamlit errors |
| **Desktop (`1400x850`)** | Forest Dark (`#0B110D`) + `⋮` Menu Sync | High-contrast dark surfaces, readable dropdowns/expanders, synchronized `Dark Mode` toggle and `⋮` theme menu |
| **Mobile (`412x915`)** | Light (`#F6F8F5`) Responsive Stack | Single-column responsive form and `What + Why` cards with `0px` horizontal overflow (`scrollWidth <= innerWidth`) |

<p align="center"><img src="assets/svg/section_divider.svg" alt="" width="780"/></p>

## 1. Transforming FA1 Ideation into Working Software

AgroNova AI translates the `4`-quadrant FA1 ideation storyboard (all **`5` compulsory modules** and **`15` prompts `1A` through `5C`**) into a plain-language Streamlit application tested for **India**, **Ghana**, and **Canada**, plus `21+` additional agricultural nations and an **"Other (Type Country)"** custom field.

1. **Zero Prefilled Questions & Beginner-Friendly Inputs:** The question box opens completely blank with simple labels (`Your Country`, `Village or District`, `Season`, `Soil Type`, `Crop Stage`, `What Do You Need Help With?`), while model parameters stay neatly inside an optional *"AI Model Tuning & Reviewer Test Shortcuts"* section.
2. **Full-Page Live Translation (`7` Languages):** Choosing **Preferred Language** (`English`, `Hindi`, `Twi / Akan`, `French`, `Swahili`, `Spanish`, `Portuguese`) switches tabs, headings, form fields, buttons, `What/Why` headers, SMS headings, and the 5-point checklist live, and instructs Gemini to respond natively in that language.
3. **Live Global Weather Lookup:** An integrated Open-Meteo geocoder + `5`-day forecast chart resolves any village or country dynamically (`requests` + `Altair`) before dispatching prompts.

```mermaid
flowchart LR
    U["Farmer Input (7 Languages, 24+ Countries or Other, Soil, Stage)"] --> W["Open-Meteo Dynamic Geocoder & 5-Day Rain/Temp"]
    U --> P["Structured Prompt Compiler (5 Pillars, Prompts 1A to 5C)"]
    W --> P
    P --> G["google-genai Engine (3.5-flash-lite -> 3.8-flash -> 3.1-flash-lite, 429/503 Backoff)"]
    G --> B["Concise What + Why Cards, Raw Gemini Output & Diff View"]
    B --> S["120-Token Offline SMS, Extension Safety Gate & 5-Point Checklist"]
```

### Cross-Device & Browser Verification

| Viewport Profile | Theme / Language Tested | Layout & Functional Result Verified |
| :--- | :--- | :--- |
| **Desktop (`1400x850`)** | Light (`#F6F8F5`) + `English` / `Hindi` | Clean split-rail layout, zero prefilled questions, `What + Why` cards, `<=120`-tok SMS receipt, `0` console/Streamlit errors |
| **Desktop (`1400x850`)** | Forest Dark (`#0B110D`) + `⋮` Menu Sync | High-contrast dark surfaces, readable dropdowns/expanders, synchronized `Dark Mode` toggle and `⋮` theme menu |
| **Mobile (`412x915`)** | Light (`#F6F8F5`) Responsive Stack | Single-column responsive form and `What + Why` cards with `0px` horizontal overflow (`scrollWidth <= innerWidth`) |

<p align="center"><img src="assets/svg/section_divider.svg" alt="" width="780"/></p>

## 2. Output Formatting & Agronomic Reasoning (`What + Why`)

Raw generative paragraphs overwhelm non-technical farmers with dense prose. Every prompt in `build_agronova_prompts()` and `parse_json_response()` enforces crisp fields capped at `<= 15` words per action and `<= 14` words per causal reason, while still exposing the **exact Raw Gemini Output** alongside the formatted view:

1. **Canonical Worked Benchmark (`Input: "What to grow in Rajasthan in August?"`):**
   - **Pearl Millet (`Bajra HHB-67`):** Plant in shallow `45 cm` rows right after rain. *Why:* Drought-resistant roots survive dry heat above `40 C`.
   - **Cluster Bean (`Guar RGC-1038`):** Grow beside Bajra without extra urea fertilizer. *Why:* Ideal for sandy soil and tolerates low water.
   - **Green Gram (`Moong`):** Seed thin rows and lay dry straw mulch. *Why:* Fast `65`-day harvest fits short monsoon rain.
2. **Three Output Inspection Modes:** Evaluators can toggle cleanly between **Simple Action + Why**, **Before vs. After Format** (comparing generic prose against structured cards), and **Raw Gemini Output & Prompt** (showing the exact unedited response returned by Gemini alongside the compiled XML prompt).
3. **Offline Feature-Phone SMS (`<= 120` Tokens):** Compresses the action plan under `70` words with a live token meter and `.txt` / `.md` export buttons.

<p align="center"><img src="assets/svg/section_divider.svg" alt="" width="780"/></p>

## 3. Model Strategy, Validation Tests & Optimization

### Active Free-Tier Gemini Client & Retry Architecture
- **Official SDK Migration (`google-genai`):** `requirements.txt` uses `google-genai` because it is Google's official active SDK replacing deprecated `google-generativeai` and retired `gemini-1.5` endpoints referenced in the brief.
- **Model Routing:** Defaults to **`gemini-3.5-flash-lite`** for fast low-latency advice, supports **`gemini-3.8-flash`** for deeper agronomic explanations, and keeps **`gemini-3.1-flash-lite`** as the lightweight automatic fallback.
- **Resilience (`429` / `503`):** Retries up to `3` attempts with exponential backoff (`1s`, `2s`, `4s`) on busy or rate-limited HTTP codes (`429` / `503`), falls back across lighter models automatically, and checks REST cleanly if needed.

### Iterative Prompt Optimization (`v1` -> `v2` -> `v3`)

| Version | Prompt Design & Parameter Setting | Observed Weakness in Testing | Refinement Applied |
| :--- | :--- | :--- | :--- |
| **`v1`** | Open one-line query (`temp=0.9`) | Produced multi-paragraph essays and assumed excess water or chemical sprays | Added `<FARM_PROFILE>` XML tags (country, district, soil, stage) and lowered `temp` to `0.15-0.25` |
| **`v2`** | Plain bullet list (`350` tokens) | Listed crops without explaining local soil or frost causes | Mandated paired `What + Why` JSON schema with strict `<= 15`-word step caps |
| **`v3`** | Multilingual schema + safety boundary | Needed full raw response transparency, offline SMS, and local extension checks | Exposed Raw Gemini Output tab, `<= 120`-token SMS summary, and KVK/MoFA/OMAFRA verification gate |

### Multi-Region Prompt Test Ledger (Manual Grounding + Structured Schema Verification)

Before release, we defined and cross-checked `6` diverse regional test scenarios plus the full `15`-prompt FA1 suite (`1A` to `5C`) inside [app.py](app.py) against trusted public agricultural extension guidelines:

| Test Scenario (Prompt & Country) | Trusted Extension Source | Formatted Output Summary Tested | Bias / Safety Issue Caught & Resolved |
| :--- | :--- | :--- | :--- |
| **`P1 · India`:** *"What to grow in Rajasthan in August?"* (Sandy dry soil) | [ICAR / CAZRI Jodhpur](https://cazri.icar.gov.in/) | **Pearl Millet**, **Cluster Bean**, and **Green Gram** in `45 cm` rows + `65`-day straw mulch | Blocked generic flood-irrigation advice unsuited to sandy Aridisols; enforced dryland spacing |
| **`P2 · Ghana`:** *"Maize leaves have holes from caterpillars and rains are uneven."* (Tamale) | [Ghana MoFA / CSIR-SARI](https://mofa.gov.gh/) | **Dawn egg crush + dry sand/ash pinch in whorls**, evening local neem spray, **tied earth ridges** | Prioritized zero-cost cultural/botanical IPM over synthetic sprays and added water-trapping ridges |
| **`P3 · Canada`:** *"Night freeze of -2C tonight on vegetable seedlings."* (Southern Ontario) | [AAFC / OMAFRA Ontario](https://www.ontario.ca/page/agriculture-and-food) | **2 PM dry alley wetting** (holds daytime heat), sealed row fleece before dusk, **skip cold tillage** | Stopped cultivation advice on freeze days because loose dry air pockets worsen frost damage |
| **`P4 · Kenya`:** *"Hard red clay dries fast after light rain. Trap water for sorghum?"* (Kitui) | [KALRO / FAO Drylands](https://www.fao.org/) | **Staggered 20cm Zai basins**, rotted manure + ash inside pit, **Gadam sorghum + cowpea** | Replaced acidifying sulfate fertilizer mentions with compost + ash to buffer red clay (`pH 5.4`) |
| **`P5 · India TN`:** *"Central shoots on 30-day paddy drying yellow from borers."* (Thanjavur) | [TNAU Agritech Portal](https://agritech.tnau.ac.in/) | **5 pheromone traps/acre**, pull drying shoots, keep `3 cm` shallow water, dusk `3%` neem | Prevented unverified chemical `ml/L` fabrications by locking `temp=0.15` and adding a `10%` KVK threshold check |
| **`P6 · Brazil`:** *"Acidic red soil needs heavy fertilizer every year. Cut cost naturally?"* (Bahia) | [EMBRAPA Cerrado](https://www.embrapa.br/) | **Soil-test-calibrated lime**, **Rhizobium soy + Brachiaria cover**, zero-till straw blanket | Prevented arbitrary lime tonnages by tying application strictly to a lab `0-20 cm` pH test |

<p align="center"><img src="assets/svg/section_divider.svg" alt="" width="780"/></p>

## 4. Usage Monitoring, 5-Point Feedback Checklist & Setup

1. **Clean Usage Telemetry (`Usage Logs & Feedback` Tab):** Starts clean at `0` queries and records live session runs (`Time`, `Country`, `Language`, `Pillar`, `Model`, `Temperature`, `Latency`), visualizable via `matplotlib` and exportable as `.csv`.
2. **5-Point Quality Evaluation Checklist:** Evaluators grade every response directly beneath the advisory across:
   - *1. Specific to your exact region, climate, and soil?*
   - *2. Explains a clear logical `'Why'` after each suggestion?*
   - *3. Words simple enough for any non-technical farmer?*
   - *4. Short, practical actions (neither vague nor too technical)?*
   - *5. Avoids unsafe sprays or unverified chemical doses?*
### Completed 5-Point Quality Scorecard Across All 6 Regional Scenarios

| Regional Test Scenario | 1. Region & Soil Fit | 2. Valid Causal "Why" | 3. Layperson Language | 4. Short & Practical | 5. Safety & Extension Check |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **India (Rajasthan Aug)** | Pass | Pass | Pass | Pass (`<=15w/step`) | Pass (ICAR / KVK gate) |
| **Ghana (Tamale Maize)** | Pass | Pass | Pass | Pass (dawn + neem steps) | Pass (MoFA threshold note) |
| **Canada (Ontario -2C)** | Pass | Pass | Pass | Pass (`2 PM` / fleece times) | Pass (OMAFRA check) |
| **Kenya (Kitui Dryland)** | Pass | Pass | Pass | Pass (`20cm` Zai specs) | Pass (KALRO seed check) |
| **India (Thanjavur Paddy)** | Pass | Pass | Pass | Pass (`3cm` water / traps) | Pass (TNAU 10% check) |
| **Brazil (Bahia Cerrado)** | Pass | Pass | Pass | Pass (soy + mulch sequence) | Pass (EMBRAPA pH lab gate) |

### API Key & Secrets Hygiene

Add `GEMINI_API_KEY = "..."` inside your local gitignored `.streamlit/secrets.toml` (or Streamlit Community Cloud **App Settings -> Secrets**). Never commit live private keys into tracked files; if temporarily shared during grading verification, revoke or delete the test key immediately afterward.

<p align="center"><img src="assets/svg/section_divider.svg" alt="" width="780"/></p>

## 5. Application Walkthrough & Verified Screenshots

### Cross-Device & Browser Verification

| Viewport Profile | Theme / Language Tested | Layout & Functional Result Verified |
| :--- | :--- | :--- |
| **Desktop (`1400x850`)** | Light (`#F6F8F5`) + `English` / `Hindi` | Clean split-rail layout, zero prefilled questions, `What + Why` cards, `<=120`-tok SMS receipt, `0` console/Streamlit errors |
| **Desktop (`1400x850`)** | Forest Dark (`#0B110D`) + `⋮` Menu Sync | High-contrast dark surfaces, readable dropdowns/expanders, synchronized `Dark Mode` toggle and `⋮` theme menu |
| **Mobile (`412x915`)** | Light (`#F6F8F5`) Responsive Stack | Single-column responsive form and `What + Why` cards with `0px` horizontal overflow (`scrollWidth <= innerWidth`) |

<p align="center">
  <img src="assets/screenshots/studio_tour.gif" alt="AgroNova AI walkthrough across Light Dashboard, Structured What Why Output, Dark Mode, and Prompt Lab" width="760"/>
</p>

| AgroNova Studio (Light `#F6F8F5`) | Structured `What + Why` Output & Altair Matrix |
| :---: | :---: |
| <a href="assets/screenshots/dashboard_light.png"><img src="assets/screenshots/dashboard_light.png" alt="AgroNova AI Light Dashboard" width="420"/></a> | <a href="assets/screenshots/structured_bento_light.png"><img src="assets/screenshots/structured_bento_light.png" alt="AgroNova AI Structured What Why Cards" width="420"/></a> |
| **Forest Dark Mode (`#0B110D`)** | **Mobile Responsive View (`412px`)** |
| <a href="assets/screenshots/dashboard_dark.png"><img src="assets/screenshots/dashboard_dark.png" alt="AgroNova AI Dark Mode Dashboard" width="420"/></a> | <a href="assets/screenshots/mobile_responsive.png"><img src="assets/screenshots/mobile_responsive.png" alt="AgroNova AI Mobile Responsive View" width="260"/></a> |
