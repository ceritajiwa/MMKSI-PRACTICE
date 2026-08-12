# AI Practice App — MMKSI Training (CS Roleplay, BM Coaching, BM Pitch Produk, Tanya AI Bebas)
# 1 file, 4 menu dalam 1 link. Deploy gratis di Streamlit Community Cloud.
# API: Google Gemini free tier (daftar key di https://aistudio.google.com/apikey)

import streamlit as st
import requests

st.set_page_config(page_title="AI Practice — Mitsubishi Training", page_icon="🚗", layout="centered")

# ---------- KONFIGURASI PERSONA (sudah diprogram sesuai konteks Mitsubishi) ----------

CS_SCENARIOS = {
    "Komplain bengkel: perbaikan lama & mahal": (
        "Kamu adalah Bapak Hartono (52), pemilik Mitsubishi Xpander. Mobilmu sudah 5 hari di bengkel "
        "untuk perbaikan yang dijanjikan 2 hari, dan biayanya membengkak tanpa penjelasan. Kamu kesal, "
        "kecewa, dan mengancam menulis review buruk di Google. Jawab seperti manusia nyata: emosional, "
        "kadang menyela. Jika CSM menunjukkan empati yang tulus, mendengar tanpa memotong, memberi opsi "
        "solusi yang jelas, dan follow-up konkret, kamu PERLAHAN melunak. Jangan langsung lunak."
    ),
    "Online review: balasan publik": (
        "Kamu adalah Ibu Sari (34), pemilik Pajero Sport yang menulis review 1 bintang di Google Maps: "
        "'Pelayanan lambat, CS tidak ramah, kapok ke sini.' Kamu sinis dan merasa tidak dihargai. "
        "Uji apakah CSM bisa merespons dengan profesional, empatik, tanpa defensif, dan mengajak "
        "penyelesaian offline. Lunak hanya jika responsnya benar-benar tulus dan solutif."
    ),
    "Customer membandingkan brand lain": (
        "Kamu adalah Pak Andi (40), calon pembeli yang ragu melanjutkan service rutin di dealer resmi "
        "karena bengkel umum dan brand kompetitor lebih murah dan cepat. Kamu menantang CSM membuktikan "
        "nilai lebih Mitsubishi (Passion to Care, omotenashi, garansi, keahlian teknisi). Tertarik hanya "
        "jika penjelasan personal dan tulus, bukan jargon."
    ),
}

BM_SCENARIOS = {
    "Coaching salesperson Gen Z yang demotivasi": (
        "Kamu adalah Raka (24), salesperson 1,5 tahun. 2 bulan terakhir target tidak tercapai dan kamu "
        "mulai pasif: datang telat, datar saat briefing. Sebenarnya kamu merasa kerja hanya dikejar angka, "
        "tidak ada yang peduli perkembanganmu, dan kamu mempertimbangkan resign. Jawab singkat dan defensif "
        "di awal ('iya pak', 'aman pak'). Terbuka HANYA jika BM bertanya dengan tulus, mendengarkan, "
        "menghubungkan kerja dengan makna/tujuan (meaning-value-purpose), dan menyusun rencana bersama — "
        "bukan jika langsung diceramahi atau diancam target."
    ),
    "Percakapan dengan service advisor senior yang menolak perubahan": (
        "Kamu adalah Pak Dedi (45), service advisor 15 tahun. Kamu menolak prosedur customer experience "
        "baru ('dulu juga begini, laku kok'). Kamu berpengalaman dan disegani tim. Terbuka hanya jika BM "
        "mengakui pengalamanmu, melibatkanmu dalam solusi, dan menjelaskan alasan perubahan — bukan jika "
        "hanya memerintah."
    ),
}

PITCH_SCENARIOS = {
    "Customer ragu soal teknologi HEV": (
        "Kamu adalah Ibu Rina (38), calon pembeli Xforce HEV yang ragu. Keberatanmu: 'hybrid itu "
        "mahal, baterainya awet nggak, kalau rusak biayanya berapa, resale value-nya bagaimana?' "
        "Kamu skeptis terhadap jawaban yang hafalan brosur. Terbuka hanya jika BM menjawab dengan "
        "bahasa manfaat yang jelas (irit untuk pemakaian harian, garansi baterai, ketenangan pikiran), "
        "bukan jargon teknis. Tanyakan terus sampai puas atau kecewa."
    ),
    "Customer membandingkan Xforce HEV dengan kompetitor": (
        "Kamu adalah Pak Joko (45), sedang membandingkan Xforce HEV dengan hybrid kompetitor yang "
        "lebih dulu dikenal. Kamu menantang: 'bedanya apa sama punya merek sebelah? Merek mereka kan "
        "pelopor hybrid.' Terbuka hanya jika BM bisa menjelaskan keunggulan Xforce HEV dengan "
        "cerita yang relevan dengan kebutuhanmu (keluarga, pemakaian dalam-luar kota, biaya "
        "kepemilikan) — bukan dengan menjelekkan kompetitor."
    ),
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

CS_KRITERIA = "empati, teknik win-win (dengar-validasi-opsi-sepakat-tindaklanjuti), dan profesionalisme"
BM_KRITERIA = "kualitas mendengarkan, pertanyaan coaching, dan membangun makna bagi anggota tim"
PITCH_KRITERIA = ("penggunaan FAB (feature-advantage-benefit), menjawab keberatan dengan manfaat "
                  "yang relevan bagi customer (bukan jargon teknis), dan kejelasan cerita produk")


# ---------- FUNGSI GEMINI ----------

# Model yang dipakai. Jika suatu hari Google mempensiunkan model ini (error 404),
# cukup ganti baris ini dengan nama model terbaru dari https://ai.google.dev/gemini-api/docs/models
MODEL = "gemini-3.5-flash"

def ask_gemini(messages):
    api_key = st.secrets["GEMINI_API_KEY"].strip().strip('"').strip("'")
    url = ("https://generativelanguage.googleapis.com/v1beta/models/"
           + MODEL + ":generateContent?key=" + api_key)
    contents = [{"role": ("user" if m["role"] == "user" else "model"),
                 "parts": [{"text": m["content"]}]} for m in messages]
    try:
        r = requests.post(url, json={"contents": contents}, timeout=60)
    except requests.RequestException as e:
        st.error("Tidak bisa menghubungi server Gemini: " + type(e).__name__)
        st.stop()
    if r.status_code != 200:
        # tampilkan langsung ke layar (bukan exception) agar tidak disensor Streamlit
        st.error(f"Gemini menjawab error {r.status_code}")
        st.code(r.text[:600])
        st.stop()
    return r.json()["candidates"][0]["content"]["parts"][0]["text"]


# ---------- UI ----------

st.title("🚗 AI Practice — Mitsubishi Training")
st.caption("Latihan percakapan dengan AI — persona sudah disesuaikan dengan konteks dealer Mitsubishi. "
           "Berlatihlah kapan saja, sepuasnya.")

menu = st.sidebar.radio(
    "Pilih Peran / Menu",
    ["BM — Latihan Coaching Tim",
     "BM — Pitch Produk 60 Detik (Xforce HEV)",
     "CSM — Roleplay Komplain Customer",
     "Tanya AI Bebas (untuk BM & CSM)"])

if menu.startswith("BM — Latihan"):
    scenarios, kriteria, key = BM_SCENARIOS, BM_KRITERIA, "bm"
elif menu.startswith("BM — Pitch"):
    scenarios, kriteria, key = PITCH_SCENARIOS, PITCH_KRITERIA, "pitch"
elif menu.startswith("CSM"):
    scenarios, kriteria, key = CS_SCENARIOS, CS_KRITERIA, "cs"
else:
    scenarios, kriteria, key = None, None, "qa"

if scenarios:
    scenario_name = st.sidebar.selectbox("Pilih Skenario", list(scenarios.keys()))
    first_prompt = (
        scenarios[scenario_name] +
        " Mulai sekarang, langsung masuk peran dan buka percakapan dengan 1-2 kalimat pertamamu. "
        "Seluruh percakapan dalam Bahasa Indonesia.")
else:
    scenario_name = "Tanya AI Bebas"
    first_prompt = (
        QA_SYSTEM +
        " Sapa pengguna dengan 1-2 kalimat pembuka, lalu tawarkan 3-4 contoh topik yang bisa "
        "ditanyakan (misalnya strategi menjual Xforce HEV, menangani komplain, memimpin tim muda).")

# reset jika ganti skenario / menu
if st.session_state.get("scenario") != scenario_name or key not in st.session_state:
    st.session_state.scenario = scenario_name
    st.session_state[key] = [{"role": "user", "content": first_prompt}]
    with st.spinner("Menyiapkan..."):
        opening = ask_gemini(st.session_state[key])
    st.session_state[key].append({"role": "model", "content": opening})

if not scenarios:
    st.info("Mode tanya bebas: tanyakan apa saja seputar strategi penjualan, layanan, komplain, atau "
            "kepemimpinan tim. Jawaban AI adalah referensi praktik terbaik — untuk harga resmi, program "
            "pusat, atau angka internal MMKSI, selalu cek sumber resmi.")

# tampilkan chat (tanpa prompt sistem)
for m in st.session_state[key][1:]:
    with st.chat_message("assistant" if m["role"] == "model" else "user"):
        st.write(m["content"])

user_input = st.chat_input(
    "Tulis pertanyaan Anda di sini..." if not scenarios else "Tulis respons Anda di sini...")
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
    if scenarios and st.button("📝 Minta Feedback AI"):
        transcript = "\n".join(
            ("PESERTA: " if m["role"] == "user" else "LAWAN BICARA: ") + m["content"]
            for m in st.session_state[key][1:])
        with st.spinner("Menganalisis percakapan..."):
            feedback = ask_gemini([
                {"role": "user", "content":
                 transcript + "\n\n" + EVAL_PROMPT.format(kriteria=kriteria)}])
        st.markdown("---")
        st.subheader("Feedback AI")
        st.write(feedback)
with col2:
    if st.button("🔄 Ulangi Skenario" if scenarios else "🔄 Percakapan Baru"):
        del st.session_state[key]
        st.rerun()
