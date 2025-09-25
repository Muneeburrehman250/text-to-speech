# save as streamlit_text_to_speech.py
import streamlit as st
from gtts import gTTS
import tempfile
import os
import platform
import uuid

# Optional: pyttsx3 (offline, system voices)
try:
    import pyttsx3
    has_pyttsx3 = True
except Exception:
    has_pyttsx3 = False

# Optional: pydub for converting wav->mp3 (if pyttsx3 gives wav)
try:
    from pydub import AudioSegment
    has_pydub = True
except Exception:
    has_pydub = False

st.set_page_config(page_title="Text → Audio (Multi-language + Voice choose)", page_icon="🔊", layout="wide")
st.title("🔊 Text → Audio Converter")
st.write("Type text, choose engine/language/voice (boys/girls if available), then generate audio and download it.")

# --- Sidebar options ---
st.sidebar.header("Settings")

engine_choice = st.sidebar.selectbox(
    "Choose TTS engine",
    options=["gTTS (online, many languages)", "pyttsx3 (offline, system voices)" if has_pyttsx3 else "gTTS (online, many languages)"]
)

# gTTS language choices (common ones)
GTTS_LANGS = {
    "English (en)": "en",
    "Urdu (ur)": "ur",
    "Hindi (hi)": "hi",
    "Arabic (ar)": "ar",
    "French (fr)": "fr",
    "Spanish (es)": "es",
    "Russian (ru)": "ru",
    "Portuguese (pt)": "pt",
    "Bengali (bn)": "bn",
    "Turkish (tr)": "tr",
    "Indonesian (id)": "id"
}

if "gTTS" in engine_choice:
    lang_label = st.sidebar.selectbox("Language (gTTS)", list(GTTS_LANGS.keys()), index=0)
    gtts_lang_code = GTTS_LANGS[lang_label]
    st.sidebar.caption("Note: gTTS voice gender cannot be explicitly selected; engine default will be used.")
else:
    # pyttsx3 - list available voices
    if not has_pyttsx3:
        st.sidebar.error("pyttsx3 is not installed in this environment.")
        st.stop()
    engine = pyttsx3.init()
    voices = engine.getProperty("voices")
    # Build simple male/female filtered lists if possible
    male_voices = []
    female_voices = []
    other_voices = []
    for v in voices:
        name = getattr(v, "name", str(v))
        # Some voice objects include gender info in 'id' or 'name' on some systems
        lname = name.lower()
        if "female" in lname or "frau" in lname or "zira" in lname or "zira" in lname:
            female_voices.append((name, v.id))
        elif "male" in lname or "man" in lname or "david" in lname or "ryan" in lname:
            male_voices.append((name, v.id))
        else:
            other_voices.append((name, v.id))
    st.sidebar.write(f"Detected {len(voices)} system voices.")
    gender_choice = st.sidebar.selectbox("Preferred voice gender (system dependent)", options=["Male", "Female", "List all voices"])
    chosen_voice_id = None
    if gender_choice in ["Male", "Female"]:
        candidates = male_voices if gender_choice == "Male" else female_voices
        if candidates:
            # show human-friendly names
            names = [c[0] for c in candidates]
            sel = st.sidebar.selectbox(f"Choose {gender_choice} voice", options=names)
            # find id
            for n, vid in candidates:
                if n == sel:
                    chosen_voice_id = vid
        else:
            st.sidebar.warning(f"No {gender_choice} voices auto-detected on this system. Choose from all voices below.")
            all_names = [c[0] for c in other_voices + male_voices + female_voices]
            sel = st.sidebar.selectbox("Choose voice (all)", options=all_names)
            for n, vid in (other_voices + male_voices + female_voices):
                if n == sel:
                    chosen_voice_id = vid
    else:
        all_names = [c[0] for c in (female_voices + male_voices + other_voices)]
        sel = st.sidebar.selectbox("Choose voice", options=all_names)
        for n, vid in (female_voices + male_voices + other_voices):
            if n == sel:
                chosen_voice_id = vid

# --- Main UI ---
st.subheader("1) Choose language / voice above")
st.subheader("2) Enter the text you want converted to audio")

text_input = st.text_area("Enter text here (max ~2000 chars)", height=200, max_chars=5000)

col1, col2 = st.columns(2)
with col1:
    filename = st.text_input("Output file name (without extension)", value=f"speech_{uuid.uuid4().hex[:6]}")
with col2:
    bitrate_opt = st.selectbox("Audio format", options=["mp3", "wav"], index=0)

# Generate button
if st.button("🔊 Generate Audio"):

    if not text_input.strip():
        st.warning("Please enter some text first.")
        st.stop()

    # Temporary file paths
    tmp_dir = tempfile.mkdtemp()
    out_basename = filename
    out_path = os.path.join(tmp_dir, out_basename + "." + bitrate_opt)

    try:
        if "gTTS" in engine_choice:
            # gTTS path (simple)
            tts = gTTS(text=text_input, lang=gtts_lang_code, slow=False)
            # gTTS outputs mp3 by default
            if bitrate_opt == "mp3":
                tts.save(out_path)
            else:
                # save mp3 temp then convert to wav if pydub available
                mp3_tmp = out_path + ".mp3"
                tts.save(mp3_tmp)
                if has_pydub:
                    sound = AudioSegment.from_mp3(mp3_tmp)
                    sound.export(out_path, format="wav")
                    os.remove(mp3_tmp)
                else:
                    st.error("Conversion to WAV requires pydub + ffmpeg. Install them or choose mp3 format.")
                    st.stop()

        else:
            # pyttsx3 path (offline)
            # Save as WAV (most stable). Then, if user wants mp3, convert with pydub if available.
            wav_tmp = out_path if out_path.lower().endswith(".wav") else out_path + ".wav"
            engine = pyttsx3.init()
            if chosen_voice_id:
                try:
                    engine.setProperty("voice", chosen_voice_id)
                except Exception:
                    pass
            # Optionally adjust rate/volume
            rate = engine.getProperty("rate")
            engine.setProperty("rate", int(rate * 0.95))
            engine.save_to_file(text_input, wav_tmp)
            engine.runAndWait()

            if bitrate_opt == "wav":
                out_path = wav_tmp
            else:
                # convert to mp3
                if has_pydub:
                    sound = AudioSegment.from_wav(wav_tmp)
                    sound.export(out_path, format="mp3")
                else:
                    st.error("Conversion to MP3 requires pydub + ffmpeg. Install them or choose WAV format.")
                    st.stop()

        # Show audio player and download
        st.success("Audio generated successfully ✅")
        with open(out_path, "rb") as f:
            audio_bytes = f.read()
        st.audio(audio_bytes)

        st.download_button(label="⬇️ Download audio", data=audio_bytes, file_name=os.path.basename(out_path), mime=f"audio/{bitrate_opt}")

        # Cleanup optional: keep tmp for debugging
    except Exception as e:
        st.error(f"Error generating audio: {e}")
        st.stop()

st.markdown("---")
st.info("Notes: For pyttsx3 mp3 conversion you need pydub and ffmpeg installed. gTTS requires internet access.")
