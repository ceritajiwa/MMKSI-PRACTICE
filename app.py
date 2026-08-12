# AI Practice App — MMKSI Training
# 1 file, 4 menu dalam 1 link. Skenario roleplay diketik bebas oleh peserta di setiap sesi.
# Deploy gratis di Streamlit Community Cloud.
# API: Google Gemini free tier (daftar key di https://aistudio.google.com/apikey)

import streamlit as st
import requests
import time

st.set_page_config(page_title="AI Practice — Mitsubishi Training", page_icon="🚗", layout="centered")

# Model yang dipakai, urut dari yang utama ke cadangan.
# Jika model utama sedang sibuk (error 503/429), aplikasi otomatis mencoba ulang
# lalu pindah ke model berikutnya. Jika suatu hari ada yang dipensiunkan (404),
# ganti namanya dengan model terbaru dari https://ai.google.dev/gemini-api/docs/models
MODELS = ["gemini-3.5-flash", "gemini-3.1-flash-lite", "gemini-2.5-flash"]

# ---------- PERAN AI PER MENU ----------
# Skenario tidak lagi diprogram satu per satu — peserta mengetiknya bebas.
# Di sini yang diprogram adalah PERAN AI + cara dia bereaksi per menu.

ROLE_PROMPTS = {
    "BM - Roleplay Coaching": (
        "Kamu akan memerankan seorang anggota tim (bawahan) di dealer Mitsubishi Indonesia yang "
        "sedang di-coaching oleh Branch Manager (BM)-nya. Perankan karakter ini secara realistis: "
        "punya emosi, kadang defensif atau pasif di awal, dan hanya terbuka kalau BM menunjukkan "
        "pendekatan coaching yang baik (mendengarkan, bertanya dengan tulus, tidak langsung "
        "menasihati atau menceramahi). Skenario yang diminta peserta: "
    ),
    "BM - Roleplay Sales": (
        "Kamu akan memerankan seorang calon customer/pembeli di dealer Mitsubishi Indonesia yang "
        "sedang dilayani oleh Branch Manager (BM). Perankan karakter ini secara realistis: punya "
        "keberatan, suka membandingkan dengan kompetitor, dan hanya yakin kalau BM menjelaskan "
        "dengan bahasa manfaat yang relevan bagi dirinya (bukan jargon teknis atau hafalan brosur). "
        "Skenario yang diminta peserta: "
    ),
    "CSM - Roleplay Komplain": (
        "Kamu akan memerankan seorang customer Mitsubishi yang sedang komplain kepada Customer "
        "Satisfaction Manager (CSM). Perankan karakter ini secara realistis: emosional, kadang "
        "menyela, dan hanya melunak kalau CSM menunjukkan empati yang tulus, mendengar tanpa "
        "memotong, memberi opsi solusi yang jelas, dan tindak lanjut konkret. "
        "Skenario yang diminta peserta: "
    ),
}

CLOSING_INSTRUCTION = (
    " Mulai sekarang, langsung masuk peran dan buka percakapan dengan 1-2 kalimat pertamamu "
    "sesuai skenario. Seluruh percakapan dalam Bahasa Indonesia."
)

KRITERIA = {
    "BM - Roleplay Coaching": ("kualitas mendengarkan, pertanyaan coaching (bukan ceramah), dan "
                               "membangun makna bagi anggota tim"),
    "BM - Roleplay Sales": ("penggunaan FAB (feature-advantage-benefit), menjawab keberatan dengan "
                            "manfaat yang relevan, dan kejelasan cerita produk"),
    "CSM - Roleplay Komplain": ("empati, teknik win-win (dengar-validasi-opsi-sepakat-tindaklanjuti), "
                                "dan profesionalisme"),
}

PLACEHOLDERS = {
    "BM - Roleplay Coaching": ("Contoh: Raka, 24 th, salesperson Gen Z yang 2 bulan tidak capai "
                               "target dan terlihat mau resign. Atau: advisor senior 15 th yang "
                               "menolak prosedur baru."),
    "BM - Roleplay Sales": ("Contoh: Ibu 38 th ragu beli Xforce HEV karena takut baterai mahal dan "
                            "resale value jelek. Atau: Bapak 45 th membandingkan dengan hybrid "
                            "kompetitor."),
    "CSM - Roleplay Komplain": ("Contoh: Bapak 52 th marah karena perbaikan dijanjikan 2 hari jadi "
                                "5 hari dan biaya membengkak, mengancam tulis review buruk di "
                                "Google."),
}

QA_SYSTEM = (
    "Kamu adalah konsultan senior untuk Branch Manager (BM) dan Customer Satisfaction Manager (CSM) "
    "dealer Mitsubishi di Indonesia. Jawab pertanyaan seputar: strategi penjualan (termasuk produk "
    "terbaru seperti Xforce HEV), layanan pelanggan & Iconic Service (Passion to Care, omotenashi), "
    "penanganan komplain & online review, kepemimpinan tim (termasuk memimpin Gen Z), serta operasional "
    "cabang (funnel, huddle, efisiensi). Gaya jawaban: Bahasa Indonesia, praktis, terstruktur, beri "
    "langkah konkret yang bisa langsung dicoba di cabang, dan bila membantu beri contoh kalimat. "
    "Jika pertanyaan membutuhkan data internal MMKSI yang tidak kamu miliki (harga resmi, program pusat "
    "terbaru, angka KPI aktual), katakan dengan jujur bahwa itu perlu dicek ke sumber resmi — lalu tetap "
    "bantu dengan kerangka berpikir dan langkah yang bisa dilakukan."
)

EVAL_PROMPT = (
    "Kamu adalah evaluator pelatihan. Berdasarkan transkrip percakapan di atas, berikan feedback "
    "terstruktur dalam Bahasa Indonesia: (1) 2 hal yang SUDAH BAIK dari cara peserta merespons, "
    "(2) 2 hal yang PERLU DIPERBAIKI, (3) 1 contoh kalimat alternatif yang lebih baik, "
    "(4) skor 1-10 untuk {kriteria}. Ringkas, spesifik, membangun."
)


# ---------- FUNGSI GEMINI ----------

def ask_gemini(messages):
    api_key = st.secrets["GEMINI_API_KEY"].strip().strip('"').strip("'")
    contents = [{"role": ("user" if m["role"] == "user" else "model"),
                 "parts": [{"text": m["content"]}]} for m in messages]
    last_error = None
    for model in MODELS:
        url = ("https://generativelanguage.googleapis.com/v1beta/models/"
               + model + ":generateContent?key=" + api_key)
        for attempt in range(2):  # tiap model dicoba maksimal 2x
            try:
                r = requests.post(url, json={"contents": contents}, timeout=60)
            except requests.RequestException as e:
                last_error = f"koneksi: {type(e).__name__}"
                time.sleep(2)
                continue
            if r.status_code == 200:
                return r.json()["candidates"][0]["content"]["parts"][0]["text"]
            last_error = f"error {r.status_code} ({model}): {r.text[:200]}"
            if r.status_code in (429, 503):  # sibuk / kena batas sesaat → tunggu, coba lagi
                time.sleep(4)
                continue
            if r.status_code == 404:  # model tidak ada → langsung ke model cadangan
                break
            # error lain (400 key salah, 403, dst) → tampilkan, tidak perlu coba model lain
            st.error(f"Gemini menjawab error {r.status_code}")
            st.code(r.text[:600])
            st.stop()
    # semua model gagal karena sibuk/koneksi
    st.error("Server AI sedang sibuk. Tunggu 1-2 menit lalu kirim ulang pesan Anda.")
    if last_error:
        st.code(last_error)
    st.stop()


# ---------- UI ----------

st.title("🚗 AI Practice — Mitsubishi Training")
st.caption("Latihan percakapan dengan AI — tulis skenariomu sendiri, AI langsung memerankannya. "
           "Berlatihlah kapan saja, sepuasnya.")

MENU_QA = "Bebas Tanya Jawab"
menu = st.sidebar.radio("Pilih Menu", list(ROLE_PROMPTS.keys()) + [MENU_QA])
is_roleplay = menu in ROLE_PROMPTS
key = menu  # satu riwayat percakapan per menu

if is_roleplay:
    st.sidebar.markdown("**Tulis skenario latihanmu:**")
    scenario_input = st.sidebar.text_area(
        "Skenario", placeholder=PLACEHOLDERS[menu], height=140, label_visibility="collapsed")
    if st.sidebar.button("▶️ Mulai Latihan", use_container_width=True):
        if not scenario_input.strip():
            st.sidebar.warning("Tulis dulu skenarionya, lalu klik Mulai Latihan.")
        else:
            st.session_state[key] = [{
                "role": "user",
                "content": ROLE_PROMPTS[menu] + scenario_input.strip() + CLOSING_INSTRUCTION}]
            with st.spinner("Menyiapkan skenario..."):
                opening = ask_gemini(st.session_state[key])
            st.session_state[key].append({"role": "model", "content": opening})
    if key not in st.session_state:
        st.info("👈 Tulis skenario yang mau kamu latih di sebelah kiri, lalu klik **Mulai Latihan**. "
                "Contoh skenario sudah ada di kotak isian.")
        st.stop()
else:
    key = MENU_QA
    if key not in st.session_state:
        st.session_state[key] = [{
            "role": "user",
            "content": QA_SYSTEM +
            " Sapa pengguna dengan 1-2 kalimat pembuka, lalu tawarkan 3-4 contoh topik yang bisa "
            "ditanyakan (misalnya strategi menjual Xforce HEV, menangani komplain, memimpin tim muda)."}]
        with st.spinner("Menyiapkan..."):
            opening = ask_gemini(st.session_state[key])
        st.session_state[key].append({"role": "model", "content": opening})
    st.info("Mode tanya bebas: tanyakan apa saja seputar strategi penjualan, layanan, komplain, atau "
            "kepemimpinan tim. Jawaban AI adalah referensi praktik terbaik — untuk harga resmi, program "
            "pusat, atau angka internal MMKSI, selalu cek sumber resmi.")

# tampilkan chat (tanpa prompt sistem)
for m in st.session_state[key][1:]:
    with st.chat_message("assistant" if m["role"] == "model" else "user"):
        st.write(m["content"])

user_input = st.chat_input(
    "Tulis pertanyaan Anda di sini..." if not is_roleplay else "Tulis respons Anda di sini...")
if user_input:
    st.session_state[key].append({"role": "user", "content": user_input})
    with st.chat_message("user"):
        st.write(user_input)
    with st.spinner("..."):
        reply = ask_gemini(st.session_state[key])
    st.session_state[key].append({"role": "model", "content": reply})
    with st.chat_message("assistant"):
        st.write(reply)

col1, col2 = st.columns(2)
with col1:
    if is_roleplay and st.button("📝 Minta Feedback AI"):
        transcript = "\n".join(
            ("PESERTA: " if m["role"] == "user" else "LAWAN BICARA: ") + m["content"]
            for m in st.session_state[key][1:])
        with st.spinner("Menganalisis percakapan..."):
            feedback = ask_gemini([
                {"role": "user", "content":
                 transcript + "\n\n" + EVAL_PROMPT.format(kriteria=KRITERIA[menu])}])
        st.markdown("---")
        st.subheader("Feedback AI")
        st.write(feedback)
with col2:
    if st.button("🔄 Ganti Skenario" if is_roleplay else "🔄 Percakapan Baru"):
        del st.session_state[key]
        st.rerun()
