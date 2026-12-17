"""AgroNova AI — Streamlit recreation of the finalized HTML prototype.
Run with:  streamlit run app.py
Place the supplied agronova_assets folder beside this file (included in the ZIP).
"""
from pathlib import Path
import base64
import streamlit as st

st.set_page_config(page_title="AgroNova AI | Smart Farming Assistant", page_icon="🌱", layout="wide", initial_sidebar_state="collapsed")
ROOT = Path(__file__).parent
ASSETS = ROOT / "agronova_assets"
LOGO = ASSETS / "asset_2.png"
FARM = ASSETS / "asset_1.png"

# Text translations are carried over from the finalized HTML prototype.
TRANSLATIONS = {'English': ['Language selected', 'Let’s get started.', 'Please enter your name so we can personalise your experience.', 'Your name', 'Enter your name', 'Please enter your name to continue.', 'Continue', 'Demo application', 'Thank you for joining us!', 'AgroNova AI is currently a demo application. We are working on it and developing more features. The full experience will be available in the future.', 'This is a work in progress. Thank you for your patience.'], 'हिन्दी': ['भाषा चुनी गई', 'आइए शुरू करें।', 'आपका अनुभव व्यक्तिगत बनाने के लिए कृपया अपना नाम दर्ज करें।', 'आपका नाम', 'अपना नाम लिखें', 'आगे बढ़ने के लिए कृपया अपना नाम दर्ज करें।', 'आगे बढ़ें', 'डेमो ऐप', 'हमसे जुड़ने के लिए धन्यवाद!', 'AgroNova AI अभी एक डेमो ऐप है। हम इस पर काम कर रहे हैं और नई सुविधाएँ विकसित कर रहे हैं। पूरा अनुभव भविष्य में उपलब्ध होगा।', 'यह ऐप अभी विकास के चरण में है। आपके धैर्य के लिए धन्यवाद।'], 'ગુજરાતી': ['ભાષા પસંદ થઈ', 'ચાલો, શરૂઆત કરીએ.', 'તમારો અનુભવ વ્યક્તિગત બનાવવા માટે કૃપા કરીને તમારું નામ દાખલ કરો.', 'તમારું નામ', 'તમારું નામ લખો', 'આગળ વધવા માટે કૃપા કરીને તમારું નામ દાખલ કરો.', 'આગળ વધો', 'ડેમો એપ', 'અમારી સાથે જોડાવા બદલ આભાર!', 'AgroNova AI હાલમાં ડેમો એપ છે. અમે તેના પર કામ કરી રહ્યા છીએ અને નવી સુવિધાઓ વિકસાવી રહ્યા છીએ. સંપૂર્ણ અનુભવ ભવિષ્યમાં ઉપલબ્ધ થશે.', 'આ એપ હાલમાં વિકાસ હેઠળ છે. તમારી ધીરજ બદલ આભાર.'], 'मराठी': ['भाषा निवडली', 'चला, सुरुवात करूया.', 'तुमचा अनुभव वैयक्तिक करण्यासाठी कृपया तुमचे नाव लिहा.', 'तुमचे नाव', 'तुमचे नाव लिहा', 'पुढे जाण्यासाठी कृपया तुमचे नाव लिहा.', 'पुढे चला', 'डेमो ॲप', 'आमच्याशी जोडल्याबद्दल धन्यवाद!', 'AgroNova AI सध्या एक डेमो ॲप आहे. आम्ही यावर काम करत आहोत आणि नवीन सुविधा विकसित करत आहोत. संपूर्ण अनुभव भविष्यात उपलब्ध होईल.', 'हे ॲप सध्या विकसित केले जात आहे. तुमच्या संयमाबद्दल धन्यवाद.'], 'বাংলা': ['ভাষা নির্বাচিত হয়েছে', 'চলুন শুরু করি।', 'আপনার অভিজ্ঞতা ব্যক্তিগত করতে অনুগ্রহ করে আপনার নাম লিখুন।', 'আপনার নাম', 'আপনার নাম লিখুন', 'এগিয়ে যেতে অনুগ্রহ করে আপনার নাম লিখুন।', 'এগিয়ে যান', 'ডেমো অ্যাপ', 'আমাদের সঙ্গে যুক্ত হওয়ার জন্য ধন্যবাদ!', 'AgroNova AI বর্তমানে একটি ডেমো অ্যাপ। আমরা এটি নিয়ে কাজ করছি এবং নতুন বৈশিষ্ট্য তৈরি করছি। সম্পূর্ণ অভিজ্ঞতা ভবিষ্যতে উপলব্ধ হবে।', 'অ্যাপটি এখনও তৈরি হচ্ছে। আপনার ধৈর্যের জন্য ধন্যবাদ।'], 'ਪੰਜਾਬੀ': ['ਭਾਸ਼ਾ ਚੁਣੀ ਗਈ', 'ਆਓ ਸ਼ੁਰੂ ਕਰੀਏ।', 'ਤੁਹਾਡਾ ਅਨੁਭਵ ਨਿੱਜੀ ਬਣਾਉਣ ਲਈ ਕਿਰਪਾ ਕਰਕੇ ਆਪਣਾ ਨਾਮ ਦਰਜ ਕਰੋ।', 'ਤੁਹਾਡਾ ਨਾਮ', 'ਆਪਣਾ ਨਾਮ ਲਿਖੋ', 'ਅੱਗੇ ਵਧਣ ਲਈ ਕਿਰਪਾ ਕਰਕੇ ਆਪਣਾ ਨਾਮ ਦਰਜ ਕਰੋ।', 'ਅੱਗੇ ਵਧੋ', 'ਡੈਮੋ ਐਪ', 'ਸਾਡੇ ਨਾਲ ਜੁੜਨ ਲਈ ਧੰਨਵਾਦ!', "AgroNova AI ਇਸ ਵੇਲੇ ਇੱਕ ਡੈਮੋ ਐਪ ਹੈ। ਅਸੀਂ ਇਸ 'ਤੇ ਕੰਮ ਕਰ ਰਹੇ ਹਾਂ ਅਤੇ ਨਵੀਆਂ ਵਿਸ਼ੇਸ਼ਤਾਵਾਂ ਵਿਕਸਿਤ ਕਰ ਰਹੇ ਹਾਂ। ਪੂਰਾ ਅਨੁਭਵ ਭਵਿੱਖ ਵਿੱਚ ਉਪਲਬਧ ਹੋਵੇਗਾ।", 'ਇਹ ਐਪ ਹਾਲੇ ਵਿਕਾਸ ਅਧੀਨ ਹੈ। ਤੁਹਾਡੇ ਸਬਰ ਲਈ ਧੰਨਵਾਦ।'], 'தமிழ்': ['மொழி தேர்ந்தெடுக்கப்பட்டது', 'தொடங்குவோம்.', 'உங்கள் அனுபவத்தைத் தனிப்பயனாக்க உங்கள் பெயரை உள்ளிடவும்.', 'உங்கள் பெயர்', 'உங்கள் பெயரை உள்ளிடவும்', 'தொடர உங்கள் பெயரை உள்ளிடவும்.', 'தொடரவும்', 'செயல்விளக்க செயலி', 'எங்களுடன் இணைந்ததற்கு நன்றி!', 'AgroNova AI தற்போது ஒரு செயல்விளக்க செயலியாகும். நாங்கள் இதை மேம்படுத்தி புதிய அம்சங்களை உருவாக்கி வருகிறோம். முழுமையான அனுபவம் எதிர்காலத்தில் கிடைக்கும்.', 'இந்த செயலி இன்னும் உருவாக்கத்தில் உள்ளது. உங்கள் பொறுமைக்கு நன்றி.'], 'తెలుగు': ['భాష ఎంపికైంది', 'ప్రారంభిద్దాం.', 'మీ అనుభవాన్ని వ్యక్తిగతం చేయడానికి దయచేసి మీ పేరు నమోదు చేయండి.', 'మీ పేరు', 'మీ పేరు నమోదు చేయండి', 'కొనసాగించడానికి దయచేసి మీ పేరు నమోదు చేయండి.', 'కొనసాగించండి', 'డెమో యాప్', 'మాతో చేరినందుకు ధన్యవాదాలు!', 'AgroNova AI ప్రస్తుతం డెమో యాప్ మాత్రమే. మేము దీన్ని అభివృద్ధి చేస్తూ కొత్త ఫీచర్లను జోడిస్తున్నాము. పూర్తి అనుభవం భవిష్యత్తులో అందుబాటులో ఉంటుంది.', 'ఈ యాప్ ఇంకా అభివృద్ధి దశలో ఉంది. మీ సహనానికి ధన్యవాదాలు.'], 'ಕನ್ನಡ': ['ಭಾಷೆ ಆಯ್ಕೆಯಾಗಿದೆ', 'ಪ್ರಾರಂಭಿಸೋಣ.', 'ನಿಮ್ಮ ಅನುಭವವನ್ನು ವೈಯಕ್ತಿಕಗೊಳಿಸಲು ದಯವಿಟ್ಟು ನಿಮ್ಮ ಹೆಸರನ್ನು ನಮೂದಿಸಿ.', 'ನಿಮ್ಮ ಹೆಸರು', 'ನಿಮ್ಮ ಹೆಸರನ್ನು ನಮೂದಿಸಿ', 'ಮುಂದುವರಿಯಲು ದಯವಿಟ್ಟು ನಿಮ್ಮ ಹೆಸರನ್ನು ನಮೂದಿಸಿ.', 'ಮುಂದುವರಿಸಿ', 'ಡೆಮೋ ಆ್ಯಪ್', 'ನಮ್ಮೊಂದಿಗೆ ಸೇರಿದಕ್ಕಾಗಿ ಧನ್ಯವಾದಗಳು!', 'AgroNova AI ಪ್ರಸ್ತುತ ಡೆಮೋ ಆ್ಯಪ್ ಆಗಿದೆ. ನಾವು ಇದನ್ನು ಅಭಿವೃದ್ಧಿಪಡಿಸುತ್ತಿದ್ದು ಹೊಸ ವೈಶಿಷ್ಟ್ಯಗಳನ್ನು ಸೇರಿಸುತ್ತಿದ್ದೇವೆ. ಸಂಪೂರ್ಣ ಅನುಭವ ಮುಂದಿನ ದಿನಗಳಲ್ಲಿ ಲಭ್ಯವಾಗಲಿದೆ.', 'ಈ ಆ್ಯಪ್ ಇನ್ನೂ ಅಭಿವೃದ್ಧಿಯಲ್ಲಿದೆ. ನಿಮ್ಮ ತಾಳ್ಮೆಗೆ ಧನ್ಯವಾದಗಳು.'], 'മലയാളം': ['ഭാഷ തിരഞ്ഞെടുത്തു', 'നമുക്ക് തുടങ്ങാം.', 'നിങ്ങളുടെ അനുഭവം വ്യക്തിഗതമാക്കാൻ ദയവായി പേര് നൽകുക.', 'നിങ്ങളുടെ പേര്', 'പേര് നൽകുക', 'തുടരാൻ ദയവായി പേര് നൽകുക.', 'തുടരുക', 'ഡെമോ ആപ്പ്', 'ഞങ്ങളോടൊപ്പം ചേർന്നതിന് നന്ദി!', 'AgroNova AI ഇപ്പോൾ ഒരു ഡെമോ ആപ്പാണ്. ഞങ്ങൾ ഇത് വികസിപ്പിക്കുകയും പുതിയ സവിശേഷതകൾ ചേർക്കുകയും ചെയ്യുന്നു. പൂർണ്ണമായ അനുഭവം ഭാവിയിൽ ലഭ്യമാകും.', 'ഈ ആപ്പ് ഇപ്പോഴും വികസനത്തിലാണ്. നിങ്ങളുടെ ക്ഷമയ്ക്ക് നന്ദി.'], 'Español': ['Idioma seleccionado', 'Comencemos.', 'Escribe tu nombre para personalizar tu experiencia.', 'Tu nombre', 'Escribe tu nombre', 'Escribe tu nombre para continuar.', 'Continuar', 'Aplicación de demostración', '¡Gracias por acompañarnos!', 'AgroNova AI es actualmente una aplicación de demostración. Estamos trabajando en ella y desarrollando nuevas funciones. La experiencia completa estará disponible más adelante.', 'Esta aplicación sigue en desarrollo. Gracias por tu paciencia.'], 'Français': ['Langue sélectionnée', 'Commençons.', 'Veuillez saisir votre nom pour personnaliser votre expérience.', 'Votre nom', 'Saisissez votre nom', 'Veuillez saisir votre nom pour continuer.', 'Continuer', 'Application de démonstration', 'Merci de nous rejoindre !', 'AgroNova AI est actuellement une application de démonstration. Nous travaillons à son développement et ajoutons de nouvelles fonctionnalités. L’expérience complète sera disponible ultérieurement.', 'Cette application est en cours de développement. Merci de votre patience.'], 'العربية': ['تم اختيار اللغة', 'لنبدأ.', 'يرجى إدخال اسمك لتخصيص تجربتك.', 'اسمك', 'أدخل اسمك', 'يرجى إدخال اسمك للمتابعة.', 'متابعة', 'تطبيق تجريبي', 'شكرًا لانضمامك إلينا!', 'AgroNova AI هو حاليًا تطبيق تجريبي. نعمل على تطويره وإضافة ميزات جديدة. ستتوفر التجربة الكاملة مستقبلًا.', 'هذا التطبيق لا يزال قيد التطوير. شكرًا لصبرك.'], '中文': ['已选择语言', '让我们开始吧。', '请输入您的姓名，以便为您提供个性化体验。', '您的姓名', '请输入姓名', '请输入姓名以继续。', '继续', '演示应用', '感谢您的加入！', 'AgroNova AI 目前是一个演示应用。我们正在持续开发并添加新功能。完整体验将在未来推出。', '此应用仍在开发中。感谢您的耐心。'], '日本語': ['言語が選択されました', 'さあ、始めましょう。', '体験をパーソナライズするために、お名前を入力してください。', 'お名前', 'お名前を入力', '続行するにはお名前を入力してください。', '続行', 'デモアプリ', 'ご利用ありがとうございます！', 'AgroNova AI は現在デモアプリです。開発を進め、新しい機能を追加しています。完全版は今後公開予定です。', 'このアプリは現在開発中です。ご理解いただきありがとうございます。']}
LANGUAGES = [
    ("English", "🇬🇧", "English"), ("हिन्दी", "🇮🇳", "Hindi"),
    ("ગુજરાતી", "🇮🇳", "Gujarati"), ("मराठी", "🇮🇳", "Marathi"),
    ("বাংলা", "🇮🇳", "Bengali"), ("ਪੰਜਾਬੀ", "🇮🇳", "Punjabi"),
    ("தமிழ்", "🇮🇳", "Tamil"), ("తెలుగు", "🇮🇳", "Telugu"),
    ("ಕನ್ನಡ", "🇮🇳", "Kannada"), ("മലയാളം", "🇮🇳", "Malayalam"),
    ("Español", "🌎", "Spanish"), ("Français", "🇫🇷", "French"),
    ("العربية", "🌍", "Arabic"), ("中文", "🇨🇳", "Chinese"),
    ("日本語", "🇯🇵", "Japanese"),
]

st.markdown(r"""
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700;800&family=Playfair+Display:wght@500;600;700&display=swap');
:root{--forest:#123d2b;--deep:#08281d;--leaf:#a8e65c;--gold:#e9b84e;--cream:#fbf7eb;--muted:#dce9d5}
html,body,[data-testid="stAppViewContainer"]{background:#020302;color:#fff;font-family:'DM Sans','Segoe UI',sans-serif}
[data-testid="stHeader"], [data-testid="stToolbar"], #MainMenu, footer{visibility:hidden;height:0}
.block-container{max-width:1180px;padding-top:2rem;padding-bottom:2rem}
.stButton>button{border-radius:40px;border:0;padding:.78rem 1.45rem;font-weight:800;background:linear-gradient(110deg,#b9ed69,#8bd44d);color:#102e1d;min-height:48px;transition:.2s}
.stButton>button:hover{transform:translateY(-2px);border:0;color:#102e1d;box-shadow:0 10px 28px #9ddd4c33}
[data-testid="stTextInput"] input,[data-testid="stSelectbox"]>div>div{border-radius:12px!important}
.brand-screen{min-height:78vh;display:flex;align-items:center;justify-content:center;text-align:center;background:#020302;}
.brand-screen img{width:min(650px,90vw);max-height:340px;object-fit:contain;animation:reveal 3s cubic-bezier(.16,.72,.22,1) both}
@keyframes reveal{0%{transform:scale(1.5);opacity:.2;filter:blur(3px)}20%{opacity:1;filter:blur(0)}100%{transform:scale(1);opacity:1;filter:blur(0)}}
.loading{min-height:78vh;display:flex;flex-direction:column;justify-content:center;align-items:center;text-align:center;background:radial-gradient(ellipse at 50% 35%,#153d29 0%,#071f17 58%,#020302 100%);border-radius:24px}
.loading img{width:min(500px,85vw);max-height:250px;object-fit:contain}.tagline{letter-spacing:.16em;font-size:.82rem;color:#e3edda;margin-top:8px}
.loader{width:170px;height:3px;background:#ffffff2b;border-radius:9px;margin:34px auto 12px;overflow:hidden}.loader:after{content:'';display:block;width:40%;height:100%;background:var(--leaf);animation:load 1.5s infinite}
@keyframes load{from{transform:translateX(-120%)}to{transform:translateX(360%)}}
.loading-text{font-size:.72rem;letter-spacing:.17em;text-transform:uppercase;color:#c2d5bd}
.hero{min-height:76vh;border-radius:22px;display:flex;align-items:center;padding:clamp(25px,6vw,78px);background-size:cover;background-position:center;position:relative;overflow:hidden}
.hero:before{content:'';position:absolute;inset:0;background:linear-gradient(90deg,rgba(4,31,21,.90),rgba(4,31,21,.70) 48%,rgba(4,31,21,.14));}
.hero-content{position:relative;max-width:720px}.nav-brand{display:flex;align-items:center;margin-bottom:50px}.nav-brand img{width:min(310px,56vw);height:110px;object-fit:contain;object-position:left center;mix-blend-mode:screen}
.eyebrow{font-size:.75rem;text-transform:uppercase;letter-spacing:.17em;font-weight:800;color:#e9d9a9;margin-bottom:16px}
.hero h1{font-family:'Playfair Display',Georgia,serif;font-size:clamp(2.8rem,6.3vw,5.3rem);line-height:1.02;letter-spacing:-.04em;color:#fff2d8;margin:0}
.hero h1 span{color:#e8c66a}.hero p{font-family:'Playfair Display',Georgia,serif;font-size:1.1rem;line-height:1.7;color:#f3eadb;max-width:560px;margin:24px 0 32px}
.pills{display:flex;gap:22px;flex-wrap:wrap;margin-top:46px;color:#f0f3e9;font-size:.9rem}.pills b{color:var(--leaf)}
.lang-wrap{min-height:76vh;padding:clamp(20px,4vw,48px);border-radius:22px;background:linear-gradient(120deg,rgba(8,38,27,.88),rgba(8,38,27,.72));display:flex;align-items:center}
.lang-heading h2{font-family:'Playfair Display',Georgia,serif;font-size:clamp(2.4rem,5vw,4.2rem);line-height:1.06;margin:.2rem 0 1rem}.lang-heading p{color:#e2eadc;line-height:1.7;max-width:420px}
.lang-card{background:var(--cream);color:var(--forest);padding:clamp(22px,3vw,38px);border-radius:24px;box-shadow:0 25px 75px #00180f66}
.lang-card h3{font-family:'Playfair Display',Georgia,serif;font-size:1.8rem;margin:0 0 7px}.lang-card p{color:#647565;margin:0 0 22px}
.lang-card label{color:var(--forest);font-weight:700}.lang-card [data-testid="stSelectbox"]{margin-top:8px}
.hint{font-size:.8rem;color:#738273;margin-top:12px}
.details-bg{min-height:76vh;border-radius:22px;padding:24px;display:flex;align-items:center;justify-content:center;background-size:cover;background-position:center;position:relative;overflow:hidden}
.details-bg:before{content:'';position:absolute;inset:0;background:linear-gradient(90deg,rgba(8,29,18,.83),rgba(8,29,18,.52))}
.details-card{position:relative;z-index:1;width:min(650px,100%);background:#fffdf7;color:var(--forest);border-radius:25px;padding:clamp(24px,4vw,46px);box-shadow:0 22px 70px #00180f55}
.details-card h2,.demo-card h2{font-family:'Playfair Display',Georgia,serif;font-size:2.35rem;margin:0 0 10px;color:var(--forest)}
.details-card p,.demo-card p{color:#657866;line-height:1.65}.details-card label{color:var(--forest);font-weight:700}
.demo-card{max-width:650px;margin:auto;text-align:center;background:#fffdf7;color:var(--forest);border-radius:25px;padding:clamp(25px,5vw,48px);box-shadow:0 22px 70px #143d251c}
.demo-mark{font-size:2.5rem;margin:8px 0 12px}.demo-note{background:#edf4e8;border:1px solid #d6e5ce;color:#315a35;border-radius:14px;padding:13px 16px;margin:20px 0;font-size:.92rem}
@media(max-width:760px){.hero{min-height:80vh}.nav-brand{margin-bottom:28px}.lang-wrap{padding:18px}.details-bg{padding:14px}.pills{gap:12px}}
</style>
""", unsafe_allow_html=True)

def img_b64(path):
    if not path.exists(): return ""
    return base64.b64encode(path.read_bytes()).decode("ascii")

def logo_html(css_class=""):
    if LOGO.exists():
        return f'<img class="{css_class}" src="data:image/png;base64,{img_b64(LOGO)}" alt="AgroNova AI">'
    return '<div style="font-size:2rem;font-weight:800;color:#a8e65c">AgroNova AI</div>'

def go(page):
    st.session_state.page = page
    st.rerun()

if "page" not in st.session_state:
    st.session_state.page = "reveal"
if "language" not in st.session_state:
    st.session_state.language = "English"
if "farmer_name" not in st.session_state:
    st.session_state.farmer_name = ""

page = st.session_state.page
farm_bg = img_b64(FARM)
farm_css = f"url(data:image/png;base64,{farm_bg})" if farm_bg else "linear-gradient(120deg,#123d2b,#08281d)"

if page == "reveal":
    st.markdown(f'<div class="brand-screen">{logo_html("reveal-logo")}</div>', unsafe_allow_html=True)
    _, center, _ = st.columns([1,1,1])
    with center:
        if st.button("Continue →", use_container_width=True): go("loading")
elif page == "loading":
    st.markdown(f'<div class="loading">{logo_html()}<div class="tagline">SMARTER FARMING. BETTER TOMORROW.</div><div class="loader"></div><div class="loading-text">Growing smarter possibilities</div></div>', unsafe_allow_html=True)
    _, center, _ = st.columns([1,1,1])
    with center:
        if st.button("Skip intro", use_container_width=True): go("welcome")
        if st.button("Continue to AgroNova AI →", use_container_width=True): go("welcome")
elif page == "welcome":
    st.markdown(f"""<div class="hero" style="background-image:linear-gradient(90deg,rgba(4,31,21,.88),rgba(4,31,21,.66) 42%,rgba(4,31,21,.06)),{farm_css}"><div class="hero-content"><div class="nav-brand">{logo_html()}</div><div class="eyebrow">Your fields. Your future. Smarter decisions.</div><h1>Grow better.<br><span>Grow smarter.</span></h1><p>A smarter farming companion designed to make useful agricultural guidance easier to access, understand and use.</p><div class="pills"><span><b>✦</b> Practical guidance</span><span><b>✦</b> Farmer-first design</span><span><b>✦</b> Smarter decisions</span></div></div></div>""", unsafe_allow_html=True)
    if st.button("Explore AgroNova AI  →"): go("languages")
elif page == "languages":
    left, right = st.columns([1,1.05], gap="large")
    with left:
        st.markdown(f"""<div class="lang-heading"><div class="nav-brand">{logo_html()}</div><div class="eyebrow">A voice that feels familiar</div><h2>Farming advice,<br><span style="color:#a8e65c">your language.</span></h2><p>Choose the language you are most comfortable with. AgroNova AI will use your selection as you continue.</p></div>""", unsafe_allow_html=True)
    with right:
        st.markdown('<div class="lang-card"><h3>Choose your language</h3><p>Select your preferred language to continue.</p>', unsafe_allow_html=True)
        opts = [f"{flag}  {native} — {english}" for native,flag,english in LANGUAGES]
        mapping = {label: native for label,(native,_,_) in zip(opts, LANGUAGES)}
        current = next((label for label,native in mapping.items() if native == st.session_state.language), opts[0])
        selected = st.selectbox("Choose your comfortable language", opts, index=opts.index(current), label_visibility="visible")
        st.session_state.language = mapping[selected]
        st.markdown('<div class="hint">You can change your language later.</div></div>', unsafe_allow_html=True)
        if st.button("Continue  →", use_container_width=True): go("details")
elif page == "details":
    t = TRANSLATIONS.get(st.session_state.language, TRANSLATIONS["English"])
    rtl = st.session_state.language == "العربية"
    direction = "rtl" if rtl else "ltr"
    st.markdown(f"""<div class="details-bg" dir="{direction}" style="background-image:{farm_css}"><div class="details-card"><div class="nav-brand">{logo_html()}</div><div class="eyebrow" style="color:#568044">{t[0]}</div><h2>{t[1]}</h2><p>{t[2]}</p></div></div>""", unsafe_allow_html=True)
    with st.form("farmer_details"):
        st.markdown(f'<div style="color:#123d2b;font-weight:700;margin-bottom:6px" dir="{direction}">{t[3]}</div>', unsafe_allow_html=True)
        name = st.text_input(t[4], value=st.session_state.farmer_name, label_visibility="collapsed")
        submitted = st.form_submit_button(f"{t[6]}  →")
        if submitted:
            if not name.strip():
                st.error(t[5])
            else:
                st.session_state.farmer_name = name.strip()
                go("demo")
elif page == "demo":
    t = TRANSLATIONS.get(st.session_state.language, TRANSLATIONS["English"])
    rtl = st.session_state.language == "العربية"
    st.markdown(f"""<div class="demo-card" dir="{'rtl' if rtl else 'ltr'}"><div class="nav-brand" style="justify-content:center">{logo_html()}</div><div class="demo-mark">🌱</div><div class="eyebrow" style="color:#568044">{t[7]}</div><h2>{t[8]} {st.session_state.farmer_name}!</h2><p>{t[9]}</p><div class="demo-note">{t[10]}</div></div>""", unsafe_allow_html=True)
    if st.button("Back to welcome page"):
        st.session_state.farmer_name = ""
        go("welcome")
