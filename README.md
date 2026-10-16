# 🌡️ HealthGuide — AI-Powered Fever Triage Chatbot with Emergency Detection

> Describe your fever symptoms → get instant AI-powered triage, red-flag emergency detection, and nearby healthcare provider recommendations — in English, Hindi, or Spanish.

![Python](https://img.shields.io/badge/Python-3.10+-3776AB?style=flat-square&logo=python&logoColor=white)
![OpenAI](https://img.shields.io/badge/OpenAI-GPT-412991?style=flat-square&logo=openai&logoColor=white)
![Gemini](https://img.shields.io/badge/Google-Gemini-4285F4?style=flat-square&logo=google&logoColor=white)
![Flask](https://img.shields.io/badge/Flask-Backend-000000?style=flat-square&logo=flask&logoColor=white)
![Multilingual](https://img.shields.io/badge/Multilingual-EN_HI_ES-green?style=flat-square)

---

## 🎯 Overview

HealthGuide is an AI-powered digital health assistant focused on fever management and triage. It uses LLMs (OpenAI or Gemini) to conduct intelligent symptom assessments, detect dangerous warning signs that require immediate care, and guide users toward appropriate medical resources — all in real time, in their language.

---

## ✨ Features

- 🤖 **AI-Powered Triage** — structured symptom assessment via OpenAI GPT or Google Gemini
- 🚨 **Red Flag Detection** — immediately flags emergency symptoms (seizures, difficulty breathing, high fever in infants)
- 🌍 **3-Language Support** — English, Hindi, Spanish
- 🏥 **Healthcare Locator** — find nearby clinics, hospitals, and pharmacies
- 💬 **Session Management** — full conversation history per session
- 📱 **Responsive UI** — works on mobile and desktop browsers

---

## 🛠️ Tech Stack

| Component | Technology |
|---|---|
| LLM Backend | OpenAI GPT / Google Gemini |
| Backend | Python + Flask |
| Frontend | HTML/CSS/JS (Responsive) |
| Session Management | Flask Sessions |
| i18n | Custom multilingual prompt templates |

---

## 🚀 Quick Start

```bash
git clone https://github.com/devcode-X/feverassistant11
cd feverassistant11
pip install -r requirements.txt

# Set API key (use one)
export OPENAI_API_KEY=your_openai_key
# or
export GEMINI_API_KEY=your_gemini_key

python app.py
# Open http://localhost:5000
```

---

## ⚠️ Disclaimer

HealthGuide is an informational tool only. It does **not** replace professional medical advice. Always consult a licensed healthcare provider for medical decisions.
