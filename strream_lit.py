import streamlit as st
from google import genai
from google.genai import types
from ddgs import DDGS

import os
GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY")
client = genai.Client(api_key=GEMINI_API_KEY)
DAFTAR_MODEL = ["gemini-3.5-flash-lite", "gemini-3.8-flash", "gemini-2.5-flash"]

# Pengaturan Tampilan Halaman Web
st.set_page_config(page_title="CekFakta AI", page_icon="🔍", layout="centered")
st.title("🔍 CekFakta AI - Verifikasi Berita & Hoaks")
st.write("Masukkan klaim berita atau informasi yang meragukan untuk diperiksa kebenarannya.")

def cari_referensi_web(query: str, max_results: int = 3) -> str:
    try:
        hasil_teks = []
        with DDGS() as ddgs:
            results = ddgs.text(query, region="id-id", max_results=max_results)
            for idx, r in enumerate(results, 1):
                hasil_teks.append(
                    f"{idx}. Judul: {r.get('title')}\n"
                    f"   Ringkasan: {r.get('body')}\n"
                    f"   Sumber: {r.get('href')}"
                )
        return "\n\n".join(hasil_teks) if hasil_teks else "Tidak ditemukan hasil pencarian."
    except Exception as e:
        return f"Gagal mengambil data pencarian: {e}"

def analisis_fakta(klaim: str) -> str:
    referensi = cari_referensi_web(klaim)
    instruksi_sistem = (
        "Anda adalah asisten pemeriksa fakta (fact-checker) yang objektif. "
        "Verifikasi klaim pengguna HANYA berdasarkan referensi pencarian yang diberikan. "
        "Format:\n1. **Status**: [BENAR / SALAH / MENYESATKAN / BELUM TERVERIFIKASI]\n"
        "2. **Penjelasan Singkat**: Maksimal 3 kalimat saja.\n"
        "3. **Sumber Referensi**: Cantumkan tautan yang relevan."
    )
    prompt = f"Klaim:\n\"{klaim}\"\n\nReferensi web:\n{referensi}"

    for idx, model_aktif in enumerate(DAFTAR_MODEL):
        try:
            response = client.models.generate_content(
                model=model_aktif,
                contents=prompt,
                config=types.GenerateContentConfig(
                    system_instruction=instruksi_sistem,
                    temperature=0.2,
                    max_output_tokens=500,
                ),
            )
            return response.text
        except Exception as e:
            if ("503" in str(e) or "429" in str(e)) and idx < len(DAFTAR_MODEL) - 1:
                continue
            return f"Terjadi kesalahan pada Gemini API: {e}"

# === ANTARMUKA PENGGUNA WEB ===
klaim_user = st.text_area("Tulis atau tempel berita yang ingin dicek:", height=120, placeholder="Contoh: Minum air es setelah makan menyebabkan kanker...")

if st.button("Periksa Fakta Sekarang", type="primary"):
    if not klaim_user.strip():
        st.warning("Silakan masukkan teks berita atau klaim terlebih dahulu!")
    else:
        with st.spinner("Sedang mencari sumber berita & menganalisis..."):
            hasil = analisis_fakta(klaim_user)
            st.success("Selesai dianalisis!")
            st.markdown(hasil)