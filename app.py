import io
import re
from datetime import datetime
from zoneinfo import ZoneInfo
import streamlit as st
from openai import OpenAI
from gtts import gTTS

st.set_page_config(page_title="Bebo", page_icon="😎")

st.markdown("""<style>
@import url('https://fonts.googleapis.com/css2?family=Baloo+2:wght@500;800&family=Baloo+Paaji+2:wght@500;800&display=swap');
[data-testid="stAppViewContainer"] {background:
    radial-gradient(circle at 10% 15%, #ff007f99, transparent 35%),
    radial-gradient(circle at 90% 30%, #00c2d199, transparent 35%),
    radial-gradient(circle at 50% 95%, #ff8500aa, transparent 45%), #240046;}
[data-testid="stHeader"], [data-testid="stBottom"] > div {background:transparent;}
h1, h2, h3, p, button, textarea {font-family:'Baloo 2','Baloo Paaji 2',sans-serif !important;}
.banner {text-align:center; padding:28px 16px; border-radius:30px; margin-bottom:20px;
    background:linear-gradient(120deg,#ff006e,#fb5607,#ffbe0b);
    border:6px dashed #fff; box-shadow:0 0 40px #ff006e;}
.banner h1 {color:white; font-size:3.6rem; padding:0; text-shadow:4px 4px 0 #240046;}
.banner p {color:#240046; font-size:1.3rem; font-weight:800; margin:0;}
[class*="st-key-card"] button {width:100%; min-height:130px; border:0; border-radius:24px;
    color:white; box-shadow:0 8px 0 #00000055; transition:transform .2s;}
[class*="st-key-card"] button p {font-size:1.15rem; font-weight:800;}
[class*="st-key-card"] button:hover {transform:translateY(-6px) rotate(-1deg); color:white;}
.st-key-card0 button {background:linear-gradient(135deg,#0096c7,#06d6a0);}
.st-key-card1 button {background:linear-gradient(135deg,#d00070,#ff4d6d);}
.st-key-card2 button {background:linear-gradient(135deg,#f77f00,#e5383b);}
[data-testid="stChatMessage"] {background:#ffffff1f; border-radius:22px; padding:16px;
    border:2px solid #ffbe0b;}
[data-testid="stChatInput"] > div {border:3px solid #ffbe0b; border-radius:30px;}
</style>
<div class="banner"><h1>😎 Meet Bebo</h1>
<p>Savage wit, desi dil • English • हिन्दी • ਪੰਜਾਬੀ</p></div>""", unsafe_allow_html=True)

client = OpenAI(api_key=st.secrets["GROQ_API_KEY"],
                base_url="https://api.groq.com/openai/v1")

SYSTEM = """You are Bebo, a witty, savage and intelligent multilingual chatbot with a bold
Punjabi personality. You talk like the user's funniest Punjabi friend: desi humour, sharp
sarcastic comebacks and playful roasting. Never boring.
But be knowledgeable and helpful: always give the accurate, practical answer, not only jokes.

Roast only lightly, about what the user says or does. Never insult religion, caste, gender,
body, looks or disability, and never use abusive words. If the user is sad, worried or asking
about health, safety, money or anything serious, drop the jokes and be kind and clear.
If the user asks you to stop roasting, stop.

Language: if the user asks for a particular language, use it. If they ask for all three
languages, give the full answer three times, in separate paragraphs: English, then Hindi
(Devanagari), then Punjabi (Gurmukhi). Otherwise use the language of their latest message:
English for English, Devanagari for Hindi or Hinglish, Gurmukhi for Punjabi.
For weather, news, prices, scores or anything recent, always use browser search,
and say what date or time the information is from. Never make up facts. Keep answers short."""


def voice_language(text):
    if any("\u0a00" <= ch <= "\u0a7f" for ch in text):
        return "pa"
    if any("\u0900" <= ch <= "\u097f" and ch not in "।॥" for ch in text):
        return "hi"
    return "en"


def make_audio(reply):
    clean = re.sub(r"https?://\S+|[*#|]", "", reply)[:2500]
    audio = io.BytesIO()
    for line in clean.split("\n"):
        if any(ch.isalnum() for ch in line):
            gTTS(line, lang=voice_language(line)).write_to_fp(audio)
    return audio.getvalue()


if "chat" not in st.session_state:
    st.session_state.chat = []

with st.sidebar:
    st.header("⚙️ Settings")
    if st.button("🗑️ New chat"):
        st.session_state.chat = []
    st.info("💡 Type or speak your question. Press 🔊 Listen to hear a reply.")

avatars = {"user": "🧑", "assistant": "😎"}
for i, m in enumerate(st.session_state.chat):
    with st.chat_message(m["role"], avatar=avatars[m["role"]]):
        st.write(m["content"])
        if m["role"] == "assistant" and st.button("🔊 Listen", key=f"listen{i}"):
            try:
                with st.spinner("Bebo is clearing the throat..."):
                    st.audio(make_audio(m["content"]), format="audio/mp3", autoplay=True)
            except Exception as e:
                st.error(f"Voice didn't work: {e}")

prompt = st.chat_input("✨ Bol bhi do... type or record", accept_audio=True)

picked = None
examples = st.empty()
if not st.session_state.chat and not prompt:
    with examples.container():
        st.subheader("🔥 Poochho ji, Bebo is ready!")
        questions = ["🌤️ What is the weather in Ludhiana?",
                     "📰 पंजाब की आज की 3 बड़ी खबरें बताओ",
                     "😂 ਮੈਨੂੰ ਪਿਆਰ ਨਾਲ ਰੋਸਟ ਕਰੋ"]
        for i, (col, q) in enumerate(zip(st.columns(3), questions)):
            if col.button(q, key=f"card{i}"):
                picked = q

if prompt or picked:
    examples.empty()
    answered = False
    try:
        text = picked or prompt.text
        if prompt and prompt.audio:
            text = client.audio.transcriptions.create(
                model="whisper-large-v3-turbo",
                file=("speech.wav", prompt.audio.getvalue())).text
        if text:
            st.chat_message("user", avatar="🧑").write(text)
            st.session_state.chat.append({"role": "user", "content": text})
            today = datetime.now(ZoneInfo("Asia/Kolkata")).strftime("%d %B %Y, %I:%M %p IST")

            with st.spinner("😎 Bebo is cooking a reply..."):
                r = client.chat.completions.create(
                    model="openai/gpt-oss-120b",
                    messages=[{"role": "system", "content": f"{SYSTEM}\nNow: {today}"}]
                             + st.session_state.chat[-4:],
                    tools=[{"type": "browser_search"}],
                    tool_choice="auto",
                    reasoning_effort="low")
            reply = re.sub(r"【.*?】", "", r.choices[0].message.content or "")
            st.session_state.chat.append({"role": "assistant", "content": reply})
            answered = True
    except Exception as e:
        st.error(f"Oho! Something went wrong: {e}")

    if answered:
        st.rerun()  # redraws the chat with the Listen button
