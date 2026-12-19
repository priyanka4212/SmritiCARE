# SmritiCare NER (SIH26003) 🌿
### AI-Based Cognitive Gaming, Reminiscence Therapy & Dementia Memory Assistance Platform for North Eastern Region (NER)

[![License: MIT](https://img.shields.io/badge/License-MIT-teal.svg)](LICENSE)
[![Edge AI](https://img.shields.io/badge/Edge%20AI-100%25%20Offline-green.svg)](#offline-architecture)
[![SIH Problem](https://img.shields.io/badge/SIH%202026-SIH26003%20(MedTech)-gold.svg)](#overview)
[![Python](https://img.shields.io/badge/Python-3.10%2B-blue.svg)](#getting-started)
[![Ollama](https://img.shields.io/badge/Ollama-Qwen%202.5%20%7C%20TranslateGemma%20%7C%20BGE--M3-black.svg)](#edge-ai-models)

---

## 📌 Overview

**SmritiCare NER** is an Edge-AI powered assistive healthcare and cognitive rehabilitation platform designed for elderly dementia and early-stage Alzheimer's patients, specifically tailored to the cultural, linguistic, and sensory context of India's North Eastern Region (Assam, Meghalaya, etc.).

Unlike conventional memory tools that depend on continuous cloud access or generic prompts, SmritiCare operates **100% offline at the edge**—ensuring total patient data privacy and uninterrupted functioning even in remote rural tea gardens, island villages (Majuli), and hill tracts.

---

## ✨ Key Capabilities

### 1. 🧩 MMSE-Calibrated Adaptive Cognitive Gaming
* **Majuli Artifact Recall:** Visual paired-associates task matching cultural symbols (Samaguri Satra bamboo masks, Pepa, Japi, Dhol).
* **Bihu Rhythm Match:** Auditory sequence memory tracking rhythmic patterns of Assamese folk percussion.
* **Tea Garden Gentle Tap:** Motor coordination and attention sustainment game simulating gentle plucking in tea gardens.
* **My Day (Living Quiz):** Generates questions dynamically derived from today's real events, recent conversations, family members, and medication routines.
* **Clinical Scoring:** Evaluates accuracy, mean response latency (ms), and hesitation metrics to estimate real-time Mini-Mental State Examination (MMSE) subscores.

![App Screenshot](Screenshot2.png)



### 2. 🌸 Reminiscence Vault & Smriti Sathi (স্মৃতি সাথী)
* **Culturally Grounded AI Companion:** Sathi converses like an affectionate, respectful family companion sitting over warm *Lal Saah* (red tea), recalling stories from Tezpur, Majuli, and Brahmaputra riverbanks.
* **BGE-M3 Dense Vector Memory Vault:** Vectorized episodic memories matched via semantic similarity to anchor elderly patients during distress or memory fog.
* **Dynamic Fact Extraction:** Sathi listens lovingly, automatically extracting and remembering new family members, preferences, and personal details into a persistent memory graph.

![App Screenshot](Screenshot3.png)

### 3. 🎙️ 100% Offline Speech-to-Text & Regional Voice
* **Offline Whisper Engine:** Powered by local `whisper.cpp` (`ggml-small.bin`) for high-accuracy regional speech transcription without sending audio to the cloud.
* **Bilingual Localization:** Seamless toggle between English and Assamese (*অসমীয়া*), with multi-dialect support.
* **Natural Voice Response:** Web Speech synthesis and audible memory narration.

![App Screenshot](Screenshot1.png)

### 4. ⏰ Daily Routine & Medication Guidance
* **Proactive Routine Alarms:** Multi-slot daily schedules (morning tea, midday heart medicines, evening walk).
* **Zero-Hallucination Guarantee:** Clinical schedule overrides ensure the AI never invents or misstates medication dosages.
* **Adherence Logging:** Tracks compliance rates visible immediately on the Caregiver Dashboard.

### 5. 🌿 Calming Sensory Sanctuary (Sundowning Relief)
* **Web Audio Synthesis Engine:** Zero-dependency procedural audio synthesis reproducing authentic regional acoustic soundscapes:
  - *Brahmaputra River Gentle Flow* (low-frequency pink noise + harmonic water ripples)
  - *Cherrapunji Soft Rain* (binaural droplet precipitation)
  - *Assam Bamboo Flute Melody* (pentatonic calming frequencies)
* **Guided Breathing Pacer:** Visual breath pacing circle alleviating evening restlessness and sundowning anxiety.

### 6. 🩺 Caregiver Clinical Dashboard
* **7-Day MMSE Cognitive Trajectory:** Dynamic visual chart tracking cognitive stability over time.
* **Domain Breakdown:** Granular radar/bar breakdown across episodic memory, attention, executive function, and motor coordination.
* **Proactive Care Alerts:** Rule-based early warning system detecting missed medications, elevated hesitation, or sundowning distress.
* **Medical Report Export:** One-click print-ready clinical report formatted for neurologists and geriatric specialists.

---

## 🏗️ Offline Architecture & Tech Stack

```
┌─────────────────────────────────────────────────────────────┐
│                      SmritiCare Client                      │
│        (Vanilla HTML5 / CSS3 / JavaScript - WCAG AAA)       │
└──────────────┬───────────────────────────────┬──────────────┘
               │ HTTP / JSON                   │ Audio WAV
               ▼                               ▼
┌──────────────────────────────┐ ┌────────────────────────────┐
│      Python Edge Server      │ │  Offline Whisper STT Engine│
│         (server.py)          │ │      (whisper-cli.exe)     │
│   • Multithreaded HTTP/REST  │ └─────────────┬──────────────┘
│   • SQLite Database          │               │ Transcripts
│   • Socket Hardening         │◄──────────────┘
└──────────────┬───────────────┘
               │
               ▼
┌─────────────────────────────────────────────────────────────┐
│                   Local Ollama Edge Engine                  │
│  • qwen2.5:3b         — Empathic Conversational AI          │
│  • translategemma:4b  — Regional Multi-Dialect Translation  │
│  • bge-m3:latest      — Dense Vector Embeddings             │
└─────────────────────────────────────────────────────────────┘
```

| Layer | Technology | Purpose |
| :--- | :--- | :--- |
| **Frontend** | Vanilla JS, Semantic HTML5, CSS3 | WCAG AAA elderly accessible UI, zero npm build step, ultra-fast loading |
| **Backend** | Python 3.10+ (`server.py`) | Lightweight multithreaded REST server, zero heavy web frameworks |
| **Database** | SQLite3 (`smriticare.db`) | Local encrypted-at-rest database with 5 clinical tables |
| **Audio STT** | `whisper.cpp` x64 + `ggml-small.bin` | Offline private Speech-to-Text with multi-language support |
| **Local LLM** | Ollama (`qwen2.5:3b`) | Culturally tailored empathetic dementia companion |
| **Translation** | Ollama (`translategemma:4b`) | Regional Assamese / Bodo translation |
| **Embeddings** | Ollama (`bge-m3:latest`) | 1024-dim dense semantic embeddings for memory vault |

---

## 📥 Whisper Model Setup (Offline STT)

Due to GitHub repository file size limits, the pre-compiled offline Whisper binary and the `ggml-small.bin` model weights are hosted externally on Google Drive.

> [!IMPORTANT]
> ### Step 1: Download Whisper Assets
> Download the pre-packaged `Whisper Model` archive:
> **👉 [Download Whisper Model from Google Drive](https://drive.google.com/drive/folders/1eBN0nhkbS0LRvRxCJRugKIbznTtkWueh?usp=sharing)**

### Step 2: Extract to Project Directory
Extract the downloaded folder into the project root directory so that the structure matches:

```
SmritiCARE/
├── Whisper Model/
│   └── whisper-bin-x64/
│       └── Release/
│           ├── whisper-cli.exe
│           ├── ggml-small.bin
│           ├── ggml.dll
│           ├── whisper.dll
│           └── ... (CPU backend DLLs)
├── public/
│   ├── index.html
│   ├── app.js
│   └── style.css
├── seed_data.py
├── server.py
└── README.md
```

*(If the Whisper model is not present, SmritiCare automatically falls back to browser-based Web Speech recognition).*

---

## 🚀 Getting Started

### 1. Prerequisites
- **Operating System:** Windows 10/11 (x64), Linux, or macOS
- **Python:** Python 3.10, 3.11, 3.12, 3.13, or 3.14
- **Ollama:** Download and install [Ollama](https://ollama.com/)

### 2. Pull Required Edge AI Models
Open your terminal and pull the local Edge AI models:

```bash
ollama pull qwen2.5:3b
ollama pull translategemma:4b
ollama pull bge-m3:latest
```

### 3. Clone the Repository
```bash
git clone https://github.com/KalpitRathod/SmritiCARE.git
cd SmritiCARE
```

### 4. Setup Whisper Model
Download and extract the `Whisper Model` folder as described in the [Whisper Model Setup](#-whisper-model-setup-offline-stt) section above.

### 5. Seed the Clinical Database
Populate sample patient profiles, cultural memories, reminder schedules, and game history:

```bash
python seed_data.py
```

### 6. Run the Application
Start the local server:

```bash
python server.py
```

Once running, open your web browser and navigate to:
```
http://localhost:8080
```

---

## 📡 REST API Reference

The backend provides a comprehensive REST API over HTTP on port `8080`:

| Endpoint | Method | Description |
| :--- | :--- | :--- |
| `/api/health` | `GET` | Health check, Ollama connectivity status, and model discovery |
| `/api/patient` | `GET` | Retrieve patient clinical profile |
| `/api/memories` | `GET` | Retrieve list of all memories from the episodic vault |
| `/api/reminders` | `GET` | Fetch daily routine, medicine schedule, and completion status |
| `/api/metrics` | `GET` | Clinical metrics (estimated MMSE, adherence rate, response speed, trends) |
| `/api/alerts` | `GET` | Real-time proactive care alerts and risk indicators |
| `/api/conversations/history` | `GET` | Retrieve past companion conversation turns |
| `/api/patient/facts` | `GET` | Memory graph of learned patient facts |
| `/api/transcribe` | `POST` | Offline Whisper audio transcription (`audio/wav`) |
| `/api/ai/companion` | `POST` | Reminiscence companion chat with Qwen 2.5 and memory grounding |
| `/api/companion/proactive`| `POST` | Context-aware proactive conversational prompts |
| `/api/companion/topics` | `POST` | Dynamic list of suggested reminiscence discussion anchors |
| `/api/ai/translate` | `POST` | Multi-language translation via TranslateGemma |
| `/api/ai/reminisce` | `POST` | Semantic memory recall and story synthesis via BGE-M3 |
| `/api/games/ai-generate` | `POST` | Generate adaptive MMSE-calibrated game rounds |
| `/api/games/evaluate` | `POST` | Evaluate round accuracy, latency, and update difficulty |
| `/api/reminders/complete` | `POST` | Mark routine/medication reminder as completed |
| `/api/memories/add` | `POST` | Insert new family memory and compute vector embedding |
| `/api/sync` | `POST` | Caregiver delta synchronization for offline queue |

---

## 📂 Project Structure

```
SmritiCARE/
├── public/                     # Frontend Application
│   ├── index.html              # Accessible single-page application
│   ├── app.js                  # MMSE engine, speech, audio synth & UI logic
│   └── style.css               # WCAG AAA styling, dark & high-contrast themes
├── Whisper Model/              # Offline Whisper STT (External Drive Download)
│   └── whisper-bin-x64/
│       └── Release/
│           ├── whisper-cli.exe
│           └── ggml-small.bin
├── .gitignore                  # Git ignore rules (excludes large binary models)
├── seed_data.py                # Database population script with NER clinical data
├── server.py                   # Hardened Python HTTP server & Ollama pipeline
├── smriticare.db               # SQLite database (auto-created if absent)
└── README.md                   # Project documentation
```

---

## 🔒 Privacy & Clinical Ethics

* **Zero Cloud Dependency:** Patient speech recordings and conversational transcripts never leave the device.
* **Non-Pharmacological Intervention:** Designed following Reminiscence Therapy (RT) and Cognitive Stimulation Therapy (CST) clinical guidelines.
* **Caregiver Empowerment:** Provides objective longitudinal data to help healthcare providers track disease progression and adjust care plans early.

---

## 📜 License

This project is licensed under the [MIT License](LICENSE).
