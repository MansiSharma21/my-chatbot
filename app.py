import io
import streamlit as st
from openai import OpenAI
from gtts import gTTS

client = OpenAI(api_key=st.secrets["GROQ_API_KEY"],
                base_url="https://api.groq.com/openai/v1")

SYSTEM = """You are a helpful, friendly assistant. You understand English, Hindi and Punjabi,
including Hinglish and Punjabi typed in English letters. Reply in the user's language
(Hindi in Devanagari, Punjabi in Gurmukhi). Keep answers clear and short unless asked
for detail. If unsure or possibly outdated, say so."""


def voice_language(text):
    if any("\u0a00" <= ch <= "\u0a7f" for ch in text):
        return "pa"
    if any("\u0900" <= ch <= "\u097f" for ch in text):
        return "hi"
    return "en"


st.title("My AI Assistant")
st.caption("Ask in English, हिन्दी or ਪੰਜਾਬੀ. Type or speak.")
read_aloud = st.sidebar.checkbox("Read replies aloud", value=True)
slow = st.sidebar.checkbox("Speak slowly", value=False)

if "chat" not in st.session_state:
    st.session_state.chat = []
for m in st.session_state.chat:
    st.chat_message(m["role"]).write(m["content"])

prompt = st.chat_input("Type or record your question", accept_audio=True)

if prompt:
    try:
        text = prompt.text
        if prompt.audio:
            text = client.audio.transcriptions.create(
                model="whisper-large-v3-turbo",
                file=("speech.wav", prompt.audio.getvalue())).text
        if not text:
            st.stop()

        st.chat_message("user").write(text)
        st.session_state.chat.append({"role": "user", "content": text})

        with st.chat_message("assistant"):
            stream = client.chat.completions.create(
                model="openai/gpt-oss-120b",
                messages=[{"role": "system", "content": SYSTEM}] + st.session_state.chat[-10:],
                reasoning_effort="low",
                stream=True)
            reply = st.write_stream(
                c.choices[0].delta.content or "" for c in stream if c.choices)
        st.session_state.chat.append({"role": "assistant", "content": reply})

        if read_aloud:
            clean = reply.replace("*", "").replace("#", "").replace("|", " ")
            audio = io.BytesIO()
            gTTS(clean[:1000], lang=voice_language(clean), slow=slow).write_to_fp(audio)
            st.audio(audio.getvalue(), format="audio/mp3", autoplay=True)
    except Exception as e:
        st.error(f"Something went wrong: {e}")
