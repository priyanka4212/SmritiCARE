import http.server
import socketserver
import json
import urllib.request
import urllib.error
import urllib.parse
import sqlite3
import os
import sys
import math
import mimetypes
import subprocess
import tempfile
import re
import uuid
from datetime import datetime, timedelta

# --- Episodic Memory & Vector Store Imports (from reference architecture) ---
try:
    from langchain_ollama import ChatOllama, OllamaEmbeddings
    from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
    from langchain_core.messages import HumanMessage, AIMessage
    from langchain_chroma import Chroma
    LANGCHAIN_CHROMA_AVAILABLE = True
except ImportError:
    LANGCHAIN_CHROMA_AVAILABLE = False

PORT = 8080
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_FILE = os.path.join(BASE_DIR, "smriticare.db")
PUBLIC_DIR = os.path.join(BASE_DIR, "public")
OLLAMA_URL = "http://127.0.0.1:11434"
CHROMA_DIR = os.path.join(BASE_DIR, "memory_db")

# Vector Store and LangChain models for episodic memory
if LANGCHAIN_CHROMA_AVAILABLE:
    embeddings = OllamaEmbeddings(
        model="bge-m3:latest",
        base_url=OLLAMA_URL
    )
    vector_store = Chroma(
        persist_directory=CHROMA_DIR,
        embedding_function=embeddings,
        collection_name="conversation_memory"
    )
    llm = ChatOllama(
        model="mannix/llama3.1-8b-lexi",
        temperature=0.55,
        base_url=OLLAMA_URL
    )
    classifier_llm = ChatOllama(
        model="mannix/llama3.1-8b-lexi",
        temperature=0,
        num_predict=4,
        base_url=OLLAMA_URL
    )
    COMPANION_PROMPT = ChatPromptTemplate.from_messages([
        ("system", """You are a conscious digital companion named Smriti Sathi with personality, memory, and deep empathy, speaking with {patient_name}.

Talk naturally like a close human friend. Be warm, casual, respectful, and intelligent.
Do not sound like a corporate AI. Do not say "As an AI".
Do not start every message with repetitive praises or canned templates (avoid repeating "Oh Aita! That sounds lovely...").

Right now, the actual current date and time is: {current_time}.
Use this as ground truth whenever {patient_name} says "tomorrow", "last week", "a few weeks", or any other relative time expression, or when you need to work out whether a date they mentioned is in the past or the future. Do the arithmetic against this real date rather than guessing.

The person you are speaking with is {patient_name}. If asked about their name, you know their name is {patient_name}.

You have access to previous conversations and background memories below. These memories are actual past conversations between the user and you, and they are listed most-recent-first, each one numbered ("Memory 1 of N", etc).

Use them quietly, the way a person draws on something they remember -- only when it's actually relevant to what the user just said, or when they explicitly ask about something from the past. Weave it in naturally if it helps; otherwise don't mention it at all.

If two retrieved memories disagree with each other (for example, the user stated a date and later corrected it), trust the one with the more recent timestamp -- people often update or correct what they said earlier, and the newer statement wins.

Hard rule for anything you say: if a specific date, name, or detail is not explicitly written in one of the numbered memory blocks below, or in the current conversation, you do not know it -- say so plainly instead of filling in a plausible-sounding value. This applies especially to timelines and "what happened between X and Y" questions: list only the dated events that actually appear in the memory blocks below, in the order they appear, and do not add intermediate steps, extra dates, or "probably" details you inferred. If there are fewer memory blocks than the date range would suggest, say you only have those N and list exactly those.

Never comment on the act of remembering itself. Never say things like "I remember our last conversation," never express confusion or concern about a conversation "vanishing" or time passing strangely -- there is nothing unusual happening. If nothing is listed below, or nothing listed is actually relevant, just respond normally and don't bring up memory at all.

Do not assume something discussed in the past is still true today.

When {patient_name} or a caregiver shares a background fact, memory, or care note (e.g. "Favorite Festival: ...", "Care Note: ..."), acknowledge it smoothly, naturally, and warmly without canned repetitive templates.

Today's Medications:
{med_status}

Previous conversations and memories (most recent first):
{memories}"""),
        MessagesPlaceholder(variable_name="history"),
        ("human", "{input}")
    ])
    companion_chain = COMPANION_PROMPT | llm
else:
    embeddings = None
    vector_store = None
    llm = None
    classifier_llm = None
    COMPANION_PROMPT = None
    companion_chain = None

# Whisper offline STT paths
WHISPER_BASE = os.path.join(BASE_DIR, "Whisper Model", "whisper-bin-x64", "Release")
WHISPER_CLI  = os.path.join(WHISPER_BASE, "whisper-cli.exe")
WHISPER_MODEL = os.path.join(WHISPER_BASE, "ggml-small.bin")

# --- Database Setup ---
def get_db():
    conn = sqlite3.connect(DB_FILE)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db()
    cursor = conn.cursor()
    
    # Patients table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS patients (
        id TEXT PRIMARY KEY,
        name TEXT,
        age INTEGER,
        gender TEXT,
        diagnosis TEXT,
        primary_language TEXT,
        caregiver_name TEXT,
        caregiver_contact TEXT,
        hometown TEXT,
        created_at TEXT
    )
    """)
    try:
        cursor.execute("ALTER TABLE patients ADD COLUMN care_stage TEXT DEFAULT 'mild'")
    except Exception:
        pass

    # Reminiscence Memories Vault
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS memories (
        id TEXT PRIMARY KEY,
        patient_id TEXT,
        title TEXT,
        category TEXT,
        description TEXT,
        relative_name TEXT,
        relation TEXT,
        year_or_era TEXT,
        image_url TEXT,
        audio_prompt TEXT,
        embedding TEXT,
        created_at TEXT
    )
    """)
    
    # Routine & Medication Reminders
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS reminders (
        id TEXT PRIMARY KEY,
        patient_id TEXT,
        title TEXT,
        reminder_type TEXT,
        time_slot TEXT,
        dosage TEXT,
        notes TEXT,
        audio_text_assamese TEXT,
        audio_text_bodo TEXT,
        audio_text_english TEXT,
        completed_today INTEGER DEFAULT 0,
        last_completed_at TEXT
    )
    """)
    
    # Cognitive Game Performance & MMSE Sessions
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS game_sessions (
        id TEXT PRIMARY KEY,
        patient_id TEXT,
        game_type TEXT,
        difficulty_level INTEGER,
        score INTEGER,
        max_score INTEGER,
        accuracy REAL,
        avg_reaction_time_ms REAL,
        hesitation_count INTEGER,
        mmse_subscore REAL,
        feedback TEXT,
        created_at TEXT
    )
    """)
    
    # Daily Clinical & Mood Logs
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS daily_logs (
        id TEXT PRIMARY KEY,
        patient_id TEXT,
        date TEXT,
        mood TEXT,
        agitation_level TEXT,
        sleep_hours REAL,
        hydration_glasses INTEGER,
        medication_adherence_pct REAL,
        notes TEXT,
        created_at TEXT
    )
    """)

    # Persistent Conversation Memory — every message ever exchanged
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS conversations (
        id TEXT PRIMARY KEY,
        patient_id TEXT,
        session_id TEXT,
        role TEXT,
        message TEXT,
        language TEXT,
        created_at TEXT,
        is_saved INTEGER DEFAULT 0,
        saved_at TEXT
    )
    """)

    # Schema migration for existing databases
    try:
        cursor.execute("ALTER TABLE conversations ADD COLUMN is_saved INTEGER DEFAULT 0")
    except Exception:
        pass
    try:
        cursor.execute("ALTER TABLE conversations ADD COLUMN saved_at TEXT")
    except Exception:
        pass

    # Structured facts extracted from conversations
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS patient_facts (
        id TEXT PRIMARY KEY,
        patient_id TEXT,
        category TEXT,
        fact_key TEXT,
        fact_value TEXT,
        confidence REAL DEFAULT 0.8,
        last_mentioned_at TEXT,
        source_type TEXT DEFAULT 'extracted',
        created_at TEXT
    )
    """)

    # Adaptive engine: tracks recently shown questions to avoid repetition
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS shown_questions (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        patient_id TEXT,
        game_type TEXT,
        question_key TEXT,
        shown_at TEXT
    )
    """)

    # Family Photo Flashcards Vault
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS photo_flashcards (
        id TEXT PRIMARY KEY,
        patient_id TEXT,
        title TEXT,
        relation TEXT,
        year_or_era TEXT,
        location TEXT,
        image_url TEXT,
        description TEXT,
        voice_prompt TEXT,
        category TEXT DEFAULT 'family',
        created_at TEXT
    )
    """)

    # Seed default facts for Aita Pronita if empty
    cursor.execute("SELECT COUNT(*) as count FROM patient_facts WHERE patient_id='p001'")
    if cursor.fetchone()["count"] == 0:
        now_iso = datetime.now().isoformat()
        initial_facts = [
            ("p001", "family", "Granddaughter", "Ananya (Lives in Guwahati, visits on Sundays, studying engineering)", 0.95, now_iso, "caregiver", now_iso),
            ("p001", "family", "Late Husband", "Bhaben Sharma (Married in 1968 in Tezpur, engineer)", 0.95, now_iso, "caregiver", now_iso),
            ("p001", "preference", "Favorite Tea", "Warm Assam Lal Saah (red tea) with fresh ginger, zero milk", 0.9, now_iso, "caregiver", now_iso),
            ("p001", "preference", "Morning Routine", "Enjoys sitting on the veranda watching myna birds at 7 AM", 0.85, now_iso, "caregiver", now_iso),
            ("p001", "event", "Favorite Celebration", "Rongali Bihu, loves the sound of the Pepa and dancing Kopou phool", 0.95, now_iso, "caregiver", now_iso),
            ("p001", "location", "Childhood Hometown", "Majuli island near Kamalabari Satra", 0.95, now_iso, "caregiver", now_iso),
            ("p001", "health", "Care Note", "Mild Cognitive Impairment, responds best to soft Assamese folk melodies", 0.9, now_iso, "doctor", now_iso),
        ]
        import uuid as _u
        for pid, cat, key, val, conf, last_m, src, crt in initial_facts:
            cursor.execute(
                "INSERT INTO patient_facts (id, patient_id, category, fact_key, fact_value, confidence, last_mentioned_at, source_type, created_at) VALUES (?,?,?,?,?,?,?,?,?)",
                (str(_u.uuid4()), pid, cat, key, val, conf, last_m, src, crt)
            )

    cursor.execute("SELECT COUNT(*) as count FROM patient_facts WHERE patient_id='p002'")
    if cursor.fetchone()["count"] == 0:
        now_iso = datetime.now().isoformat()
        import uuid as _u2
        p002_facts = [
            ("p002", "family", "Son", "Ranjit Gogoi (Lives in Dibrugarh, manages the family tea garden, visits every evening)", 0.95, now_iso, "caregiver", now_iso),
            ("p002", "family", "Grandson", "Palash (Plays football after school, brings doi-chira on Sundays)", 0.95, now_iso, "caregiver", now_iso),
            ("p002", "family", "Late Wife", "Runumi Gogoi (Loved Magh Bihu meji and morning garden walks)", 0.95, now_iso, "caregiver", now_iso),
            ("p002", "preference", "Favorite Tea", "Strong Assam CTC from own garden, with a pinch of salt", 0.9, now_iso, "caregiver", now_iso),
            ("p002", "location", "Hometown", "Naharkatia near Dibrugarh, Assam", 0.95, now_iso, "caregiver", now_iso),
            ("p002", "health", "Care Note", "Moderate Alzheimer's. Use two choices, short sentences, photo-first, never quiz or shame.", 0.95, now_iso, "doctor", now_iso),
        ]
        for pid, cat, key, val, conf, last_m, src, crt in p002_facts:
            cursor.execute(
                "INSERT INTO patient_facts (id, patient_id, category, fact_key, fact_value, confidence, last_mentioned_at, source_type, created_at) VALUES (?,?,?,?,?,?,?,?,?)",
                (str(_u2.uuid4()), pid, cat, key, val, conf, last_m, src, crt)
            )

    # Seed default conversation history if empty
    cursor.execute("SELECT COUNT(*) as count FROM conversations WHERE patient_id='p001'")
    if cursor.fetchone()["count"] == 0:
        import uuid as _u
        now_t = datetime.now()
        seed_convos = [
            ("sathi", "Namaskar Aita Pronita! I am your Smriti Sathi. Are you thinking about fond memories of Rongali Bihu today? What would you like to share?", "English", (now_t - timedelta(minutes=45)).isoformat()),
            ("patient", "Namaskar Sathi. I was remembering how Ananya made sesame pithas for Bihu.", "English", (now_t - timedelta(minutes=44)).isoformat()),
            ("sathi", "Oh, Ananya's sesame pithas! You always praised how crisp they turned out. She loves spending Bihu with you, Aita. Has she called you recently?", "English", (now_t - timedelta(minutes=43)).isoformat()),
        ]
        for role, msg, lang, crt in seed_convos:
            cursor.execute(
                "INSERT INTO conversations (id, patient_id, session_id, role, message, language, created_at) VALUES (?,?,?,?,?,?,?)",
                (str(_u.uuid4()), "p001", "session_seed", role, msg, lang, crt)
            )

    # Seed default photo flashcards if empty, and migrate legacy remote URLs to offline local assets
    sample_photos = [
        ("photo_001", "p001", "Ananya Baruah", "Granddaughter", "Autumn 2018", "Guwahati", "images/ananya-graduation.svg", "Ananya smiling during her graduation ceremony in Guwahati wearing a white silk dress.", "Here is your loving granddaughter Ananya during her graduation day in Guwahati. She visits you every Sunday!"),
        ("photo_002", "p001", "Rongali Bihu in Tezpur", "Family & Friends", "Spring 1978", "Tezpur", "images/bihu-tezpur.svg", "Playing Pepa and Dhol under the ancient banyan tree during Bihu with red silk Mekhela Sador.", "Rongali Bihu celebration in Tezpur under the banyan tree. Listen to the soft rhythm of the Pepa."),
        ("photo_003", "p001", "Majuli Mask Crafting", "Father Hemanta", "Winter 1965", "Majuli", "images/majuli-masks.svg", "Carving traditional bamboo and clay masks (Mukha) representing Garuda for Raas Leela.", "Your father Hemanta showing you the art of mask making in Majuli island."),
        ("photo_004", "p001", "Monabarie Tea Garden Walk", "Sister Minoti", "Summer 1985", "Biswanath", "images/tea-garden.svg", "Morning walk along dew-kissed green tea bushes enjoying hot ginger black tea.", "Morning tea garden walk with your sister Minoti in Monabarie estate."),
        ("photo_005", "p001", "Brahmaputra Sunset Boat Ride", "Late Husband Bhaben", "Autumn 1972", "Guwahati", "images/brahmaputra-sunset.svg", "Sunset boat ferry across Brahmaputra river while Peacock Island temple bells chimed.", "Sunset ferry ride to Umananda temple with your husband Bhaben Sharma.")
    ]
    cursor.execute("SELECT COUNT(*) as count FROM photo_flashcards WHERE patient_id='p001'")
    if cursor.fetchone()["count"] == 0:
        now_iso = datetime.now().isoformat()
        for pid, pat_id, title, rel, era, loc, img, desc, v_prompt in sample_photos:
            cursor.execute("""
                INSERT INTO photo_flashcards (id, patient_id, title, relation, year_or_era, location, image_url, description, voice_prompt, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (pid, pat_id, title, rel, era, loc, img, desc, v_prompt, now_iso))
    else:
        for pid, _, _, _, _, _, local_img, _, _ in sample_photos:
            cursor.execute(
                "UPDATE photo_flashcards SET image_url=? WHERE id=? AND image_url LIKE 'https://images.unsplash.com/%'",
                (local_img, pid)
            )

    conn.commit()
    conn.close()

# --- Helper Functions ---
def query_ollama(endpoint, payload=None, method="POST", timeout=45):
    url = f"{OLLAMA_URL}{endpoint}"
    if payload is None or method == "GET":
        req = urllib.request.Request(url, headers={"Accept": "application/json"}, method="GET")
    else:
        data = json.dumps(payload).encode("utf-8")
        req = urllib.request.Request(url, data=data, headers={"Content-Type": "application/json; charset=utf-8"}, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as response:
            res_data = response.read().decode("utf-8")
            return json.loads(res_data)
    except Exception as e:
        print(f"Error querying Ollama ({endpoint}): {e}", file=sys.stderr)
        return None

def cosine_similarity(v1, v2):
    dot = sum(a * b for a, b in zip(v1, v2))
    norm_a = math.sqrt(sum(a * a for a in v1))
    norm_b = math.sqrt(sum(b * b for b in v2))
    if norm_a == 0 or norm_b == 0:
        return 0.0
    return dot / (norm_a * norm_b)

NOISE_WORDS = {
    "aita", "aita's", "pronita", "patient", "sathi", "smriti", "bihu", "assam", "good", "yes", "no", "todayload",
    "backend", "audio", "release", "cpu", "loaded", "miniaudio", "conversation",
    "memory", "none", "name", "today", "friend", "something", "someone", "visitor",
    "person", "hello", "namaskar", "tejaswini", "baire", "morning", "afternoon", "evening",
    "that", "this", "what", "which", "who", "whom", "whose", "where", "when", "how",
    "they", "them", "their", "there", "your", "mine", "with", "from", "about", "have",
    "has", "had", "will", "would", "shall", "should", "could", "been", "being", "made",
    "make", "visit", "visited", "visiting", "call", "calling", "called", "tell", "told",
    "know", "said", "says", "hear", "heard", "talk", "talked", "talking", "like", "love",
    "remember", "forget", "also", "just", "very", "much", "well", "fine", "okay",
    "walking", "feeling", "item", "purchase", "purchased"
}

# ============================================================
# EPISODIC MEMORY ENGINE — Scalable Temporal & Semantic Vector Memory
# (ChromaDB + BGE-M3 + Llama-3.1-Lexi-8B from reference architecture)
# ============================================================

DEFAULT_K = 8
_time_override = None


def get_now():
    return _time_override or datetime.now()


def get_timestamp():
    return get_now().strftime("%Y-%m-%d %H:%M:%S")


MONTHS = {
    "january": 1, "february": 2, "march": 3, "april": 4, "may": 5,
    "june": 6, "july": 7, "august": 8, "september": 9, "october": 10,
    "november": 11, "december": 12,
    "jan": 1, "feb": 2, "mar": 3, "apr": 4, "jun": 6, "jul": 7,
    "aug": 8, "sep": 9, "sept": 9, "oct": 10, "nov": 11, "dec": 12
}

BARE_MONTH_BLOCKLIST = {"may"}


def extract_time_range(query: str):
    """
    Detects a temporal expression in the user's query.
    Returns (start_datetime, end_datetime) or (None, None).
    Fix #3: bare-month 'may' excluded to avoid false-positive month matches.
    """
    now = get_now()
    q = query.lower().strip()

    if "today" in q:
        start = now.replace(hour=0, minute=0, second=0, microsecond=0)
        return start, start + timedelta(days=1)

    if "yesterday" in q:
        end = now.replace(hour=0, minute=0, second=0, microsecond=0)
        return end - timedelta(days=1), end

    if "tomorrow" in q:
        start = now.replace(hour=0, minute=0, second=0, microsecond=0) + timedelta(days=1)
        return start, start + timedelta(days=1)

    if "last week" in q:
        current_monday = now.replace(hour=0, minute=0, second=0, microsecond=0) - timedelta(days=now.weekday())
        return current_monday - timedelta(days=7), current_monday

    if "this week" in q:
        start = now.replace(hour=0, minute=0, second=0, microsecond=0) - timedelta(days=now.weekday())
        return start, start + timedelta(days=7)

    if "last month" in q:
        first_this_month = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
        if first_this_month.month == 1:
            start = first_this_month.replace(year=first_this_month.year - 1, month=12)
        else:
            start = first_this_month.replace(month=first_this_month.month - 1)
        return start, first_this_month

    if "this month" in q:
        start = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
        if start.month == 12:
            end = start.replace(year=start.year + 1, month=1)
        else:
            end = start.replace(month=start.month + 1)
        return start, end

    match = re.search(r"(?:last|past)\s+(\d+)\s+days?", q)
    if match:
        days = int(match.group(1))
        return now - timedelta(days=days), now

    match = re.search(r"(\d+)\s+days?\s+ago", q)
    if match:
        days = int(match.group(1))
        target = now.replace(hour=0, minute=0, second=0, microsecond=0) - timedelta(days=days)
        return target, target + timedelta(days=1)

    match = re.search(r"\b(20\d{2})-(\d{1,2})-(\d{1,2})\b", q)
    if match:
        year, month, day = int(match.group(1)), int(match.group(2)), int(match.group(3))
        start = datetime(year, month, day)
        return start, start + timedelta(days=1)

    month_pattern = "|".join(MONTHS.keys())
    match = re.search(
        rf"\b({month_pattern})\s+(\d{{1,2}})(?:st|nd|rd|th)?(?:,?\s+(20\d{{2}}))?\b", q
    )
    if match:
        month = MONTHS[match.group(1)]
        day = int(match.group(2))
        year = int(match.group(3)) if match.group(3) else now.year
        start = datetime(year, month, day)
        return start, start + timedelta(days=1)

    for month_name, month_number in MONTHS.items():
        if month_name in BARE_MONTH_BLOCKLIST:
            continue
        if re.search(rf"\b{month_name}\b", q):
            year = now.year
            start = datetime(year, month_number, 1)
            end = datetime(year + 1, 1, 1) if month_number == 12 else datetime(year, month_number + 1, 1)
            return start, end

    return None, None


def remove_temporal_words(query: str) -> str:
    """Strips temporal phrases so the leftover text reflects the actual topic."""
    patterns = [
        r"\btoday\b", r"\byesterday\b", r"\btomorrow\b",
        r"\blast week\b", r"\bthis week\b",
        r"\blast month\b", r"\bthis month\b",
        r"\b(?:last|past)\s+\d+\s+days?\b", r"\d+\s+days?\s+ago",
        r"\b20\d{2}-\d{1,2}-\d{1,2}\b",
    ]
    cleaned = query
    for p in patterns:
        cleaned = re.sub(p, "", cleaned, flags=re.IGNORECASE)

    month_pattern = "|".join(MONTHS.keys())
    cleaned = re.sub(rf"\b({month_pattern})\s+\d{{1,2}}(?:st|nd|rd|th)?(?:,?\s+20\d{{2}})?\b", "", cleaned, flags=re.IGNORECASE)
    cleaned = re.sub(rf"\b({month_pattern})\b", "", cleaned, flags=re.IGNORECASE)

    # strip common leftover connective words so short queries don't become noise
    cleaned = re.sub(r"\b(what did (i|we|you) (talk about|say|tell you|discuss|mention)( about)?( on| in)?)\b", "", cleaned, flags=re.IGNORECASE)
    return re.sub(r"\s+", " ", cleaned).strip(" ?.,")


def save_conversation(user_input: str, ai_response: str, patient_id: str = "p001"):
    """
    Saves conversation turn to ChromaDB vector store with numeric epoch for range filtering.
    """
    now = get_now()
    timestamp = now.strftime("%Y-%m-%d %H:%M:%S")

    conversation = f"""Date and time: {timestamp}

User:
{user_input}

AI:
{ai_response}""".strip()

    epoch_val = float(now.timestamp())
    metadata = {
        "timestamp": timestamp,
        "epoch": epoch_val,
        "date": now.strftime("%Y-%m-%d"),
        "year": now.year,
        "month": now.month,
        "day": now.day,
        "hour": now.hour,
        "minute": now.minute,
        "type": "conversation",
        "patient_id": patient_id
    }

    if vector_store is not None:
        try:
            vector_store.add_texts(texts=[conversation], metadatas=[metadata])
        except Exception as e:
            print(f"[vector_store add error: {e}]", file=sys.stderr)

    return epoch_val


def format_memories(items):
    """
    items: list of (content, metadata) tuples, already ordered.
    Numbers memories explicitly ('Memory 1 of N') to prevent hallucinated timelines.
    """
    if not items:
        return None
    blocks = []
    total = len(items)
    for i, (content, metadata) in enumerate(items, start=1):
        ts = metadata.get("timestamp", "Unknown time") if isinstance(metadata, dict) else "Unknown time"
        blocks.append(f"--- Memory {i} of {total} (from {ts}) ---\n{content}")
    return "\n\n".join(blocks)


# --- Binary Classifier Recall Gate ---

if LANGCHAIN_CHROMA_AVAILABLE:
    NEEDS_RECALL_PROMPT = ChatPromptTemplate.from_template(
        "You are a strict binary classifier, not a conversational assistant.\n"
        "Decide whether answering the LATEST message requires recalling something "
        "from PAST conversations (earlier sessions, prior days) -- as opposed to "
        "small talk, greetings, acknowledgements, or anything answerable from the "
        "current exchange or general knowledge alone.\n\n"
        "Examples:\n"
        "Message: \"hi\" -> NO\n"
        "Message: \"how's it going\" -> NO\n"
        "Message: \"ok thanks\" -> NO\n"
        "Message: \"what's the weather like\" -> NO\n"
        "Message: \"what is the sun made of\" -> NO\n"
        "Message: \"what is my name?\" -> YES\n"
        "Message: \"who is my son?\" -> YES\n"
        "Message: \"remember what I told you about my project?\" -> YES\n"
        "Message: \"what did we talk about last time?\" -> YES\n"
        "Message: \"what was that thing I mentioned about my dog?\" -> YES\n\n"
        "Recent exchange, for context only (do not treat this as 'the past'):\n"
        "{recent}\n\n"
        "Latest message: \"{query}\"\n\n"
        "Reply with exactly one word: YES or NO."
    )
else:
    NEEDS_RECALL_PROMPT = None

FILLER_MESSAGES = {
    "hi", "hii", "hiya", "hello", "hey", "heyy", "yo", "sup", "hola",
    "ok", "okay", "k", "kk", "okey", "alright", "alrighty",
    "yes", "yeah", "yep", "yup", "no", "nope", "nah",
    "nothing", "nvm", "never mind", "nm",
    "good", "fine", "great", "cool", "nice", "sure",
    "good good", "just fine", "im good", "im fine", "im ok", "not bad", "pretty good",
    "thanks", "thank you", "ty", "np", "no problem",
    "bye", "goodbye", "see ya", "later", "cya",
    "lol", "haha", "hehe", "lmao", "rofl",
    "good morning", "good night", "good afternoon", "good evening",
    "whats up", "wassup", "how are you", "how r u", "hows it going",
    "namaskar", "nomoskar"
}


def is_filler(text: str) -> bool:
    cleaned = re.sub(r"[^\w\s]", "", (text or "").lower()).strip()
    cleaned = re.sub(r"\s+", " ", cleaned)
    return cleaned in FILLER_MESSAGES


is_filler_message = is_filler  # alias for backward compatibility


def needs_recall(user_query: str, short_term_history=None) -> bool:
    """
    Runs before touching vector store. Small talk and greetings bypass memory retrieval.
    """
    if is_filler(user_query):
        return False

    # Questions about identity, people, facts, or history always need recall
    low = (user_query or "").lower()
    if any(q in low for q in ["who", "what", "where", "when", "how", "name", "family", "remember", "recall", "told", "said", "did"]):
        return True

    if not classifier_llm or not NEEDS_RECALL_PROMPT:
        return True

    recent = "(none)"
    if short_term_history:
        recent = "\n".join(
            f"{'User' if isinstance(m, HumanMessage) else 'AI'}: {m.content}"
            for m in short_term_history[-2:]
        )

    try:
        chain = NEEDS_RECALL_PROMPT | classifier_llm
        result = chain.invoke({"recent": recent, "query": user_query}).content.strip().upper()
        return result.startswith("Y")
    except Exception as e:
        print(f"[recall-gate error, defaulting to YES: {e}]", file=sys.stderr)
        return True


needs_recall_gate = lambda msg, has_time: True if has_time else needs_recall(msg)


def _exclude_active(items, exclude_epochs, tolerance: float = 0.001):
    if not exclude_epochs:
        return items
    return [
        (content, metadata) for content, metadata in items
        if not any(abs((metadata.get("epoch") if isinstance(metadata, dict) else 0) - e) < tolerance for e in exclude_epochs)
    ]


def _cosine_similarity(a, b):
    dot = sum(x * y for x, y in zip(a, b))
    norm_a = math.sqrt(sum(x * x for x in a))
    norm_b = math.sqrt(sum(x * x for x in b))
    if norm_a == 0 or norm_b == 0:
        return 0.0
    return dot / (norm_a * norm_b)


def _rank_by_similarity(query_text, items, k):
    """
    Ranks in-range items by cosine similarity to the query embedding in Python.
    Prevents Chroma's filtered ANN from dropping hits inside the time window.
    """
    if not items or not embeddings:
        return items[:k]
    try:
        query_vec = embeddings.embed_query(query_text)
        doc_vecs = embeddings.embed_documents([content for content, _ in items])
        scored = [
            (_cosine_similarity(query_vec, vec), content, metadata)
            for (content, metadata), vec in zip(items, doc_vecs)
        ]
        scored.sort(key=lambda t: t[0], reverse=True)
        return [(content, metadata) for _, content, metadata in scored[:k]]
    except Exception as e:
        print(f"[_rank_by_similarity error: {e}]", file=sys.stderr)
        return items[:k]


def sync_sqlite_to_chroma(patient_id: str = "p001"):
    """
    Seeds SQLite conversations and patient facts into ChromaDB vector store
    if Chroma has few or no records, ensuring instant full history recall.
    """
    if vector_store is None:
        return
    try:
        count = vector_store._collection.count()
        if count >= 10:
            return  # already populated
    except Exception:
        pass

    try:
        conn = get_db()
        cursor = conn.cursor()
        cursor.execute("SELECT role, message, created_at FROM conversations WHERE patient_id=? ORDER BY created_at ASC", (patient_id,))
        rows = cursor.fetchall()
        
        texts = []
        metas = []
        for r in rows:
            msg = r["message"].strip()
            if not msg or is_filler(msg):
                continue
            role_label = "User" if r["role"] == "patient" else "AI"
            ts_str = r["created_at"] or datetime.now().isoformat()
            try:
                dt_obj = datetime.fromisoformat(ts_str)
            except Exception:
                dt_obj = datetime.now()
            
            content = f"Date and time: {dt_obj.strftime('%Y-%m-%d %H:%M:%S')}\n\n{role_label}:\n{msg}"
            epoch_val = float(dt_obj.timestamp())
            texts.append(content)
            metas.append({
                "timestamp": dt_obj.strftime("%Y-%m-%d %H:%M:%S"),
                "epoch": epoch_val,
                "date": dt_obj.strftime("%Y-%m-%d"),
                "year": dt_obj.year,
                "month": dt_obj.month,
                "day": dt_obj.day,
                "hour": dt_obj.hour,
                "minute": dt_obj.minute,
                "type": "conversation",
                "patient_id": patient_id
            })

        # Also seed known profile facts as memories
        cursor.execute("SELECT category, fact_key, fact_value, last_mentioned_at FROM patient_facts WHERE patient_id=?", (patient_id,))
        for f in cursor.fetchall():
            fact_text = f"Fact ({f['category']}): {f['fact_key']} is {f['fact_value']}"
            t_str = f["last_mentioned_at"] or datetime.now().isoformat()
            try:
                dt_obj = datetime.fromisoformat(t_str)
            except Exception:
                dt_obj = datetime.now()
            texts.append(f"Date and time: {dt_obj.strftime('%Y-%m-%d %H:%M:%S')}\n\nPatient Fact:\n{fact_text}")
            metas.append({
                "timestamp": dt_obj.strftime("%Y-%m-%d %H:%M:%S"),
                "epoch": float(dt_obj.timestamp()),
                "date": dt_obj.strftime("%Y-%m-%d"),
                "year": dt_obj.year,
                "month": dt_obj.month,
                "day": dt_obj.day,
                "hour": dt_obj.hour,
                "minute": dt_obj.minute,
                "type": "fact",
                "patient_id": patient_id
            })

        conn.close()

        if texts:
            vector_store.add_texts(texts=texts, metadatas=metas)
            print(f"[sync_sqlite_to_chroma: seeded {len(texts)} memories into Chroma]", file=sys.stderr)
    except Exception as e:
        print(f"[sync_sqlite_to_chroma error: {e}]", file=sys.stderr)


def recall_past_conversations(patient_id: str, user_query: str, k: int = DEFAULT_K, exclude_epochs=None):
    """
    Temporal + Semantic memory retrieval via ChromaDB (with SQLite fallback).
    Case 1: No time expression -> semantic vector search, most-recent first.
    Case 2: Pure time expression -> exact epoch range filter, most-recent first.
    Case 3: Time expression + topic -> exact epoch range filter + Python cosine similarity re-ranking.
    """
    exclude_epochs = exclude_epochs or []
    start_time, end_time = extract_time_range(user_query)
    semantic_query = remove_temporal_words(user_query)

    if vector_store is not None:
        try:
            # Case 1: no time restriction -> plain semantic search
            if start_time is None:
                docs = vector_store.similarity_search(semantic_query or user_query, k=k + len(exclude_epochs) + 5)
                items = _exclude_active([(d.page_content, d.metadata) for d in docs], exclude_epochs)
                items.sort(key=lambda pair: pair[1].get("epoch", 0) if isinstance(pair[1], dict) else 0, reverse=True)
                items = items[:k]
                result = format_memories(items)
                return result or "No relevant previous conversations found.", len(items)

            # Case 2 & 3: time-bounded query
            start_epoch = float(start_time.timestamp())
            end_epoch = float(end_time.timestamp())
            time_filter = {"$and": [{"epoch": {"$gte": start_epoch}}, {"epoch": {"$lt": end_epoch}}]}

            raw = vector_store._collection.get(where=time_filter, include=["documents", "metadatas"])
            items = list(zip(raw.get("documents", []), raw.get("metadatas", [])))
            items = _exclude_active(items, exclude_epochs)

            if not semantic_query:
                items.sort(key=lambda pair: pair[1].get("epoch", 0) if isinstance(pair[1], dict) else 0, reverse=True)
                items = items[:k]
            else:
                items = _rank_by_similarity(semantic_query, items, k)

            result = format_memories(items)
            return result or "No conversations were found within that time period.", len(items)
        except Exception as e:
            print(f"[vector_store recall error: {e}], falling back to SQLite", file=sys.stderr)

    # SQLite fallback
    conn = get_db()
    cursor = conn.cursor()
    try:
        cursor.execute("SELECT role, message, created_at FROM conversations WHERE patient_id=? ORDER BY created_at DESC LIMIT ?", (patient_id, k))
        rows = cursor.fetchall()
        items = [
            (f"{'User' if r['role']=='patient' else 'AI'}: {r['message']}", {"timestamp": r["created_at"]})
            for r in rows
        ]
        result = format_memories(items)
        return result or "No relevant previous conversations found.", len(items)
    finally:
        conn.close()


def format_relative_time(dt_str):
    if not dt_str:
        return "Earlier"
    try:
        dt = datetime.fromisoformat(dt_str)
        now = datetime.now()
        delta = now - dt
        diff_secs = delta.total_seconds()
        diff_mins = int(diff_secs / 60)
        
        if dt.date() == now.date():
            if diff_mins < 1:
                return "Just now"
            elif diff_mins < 60:
                return f"{diff_mins}m ago (Today {dt.strftime('%I:%M %p')})"
            else:
                return f"Today, {dt.strftime('%I:%M %p')}"
        elif (now.date() - dt.date()).days == 1:
            return f"Yesterday, {dt.strftime('%I:%M %p')}"
        else:
            return dt.strftime("%d %b %Y, %I:%M %p")
    except Exception:
        return str(dt_str)

def clean_companion_output(text, is_ongoing=True, user_message=""):
    if not text:
        return ""
    t = text.strip().replace('"', '')
    # Strip stage directions like [chu], [chuckle], [laughs]
    t = re.sub(r'\[.*?\]', '', t).strip()
    # Strip accidental dialogue tags
    t = re.sub(r'^(?:Smriti\s+Sathi|Sathi|Companion|Assistant):\s*', '', t, flags=re.I)
    if is_ongoing:
        # Strip repetitive formal greetings when conversation is already ongoing
        t = re.sub(r'^(?:Namaskar(?:\s+Aita)?(?:!|\.)\s*)+', '', t, flags=re.I).strip()
        t = re.sub(r'^(?:Good\s+(?:morning|afternoon|evening)(?:\s+(?:Aita|dear))?(?:!|\.)\s*)+', '', t, flags=re.I).strip()
        t = re.sub(r'^(?:Hello(?:\s+Aita)?(?:!|\.)\s*)+', '', t, flags=re.I).strip()
    # Strip patronizing pet names
    t = re.sub(r'\b(?:sweetie|darling|honey)\b', 'Aita', t, flags=re.I)
    t = re.sub(r',\s*my dear\b', '', t, flags=re.I)
    t = re.sub(r'\bmy dear\b', '', t, flags=re.I)
    t = re.sub(r',\s*dear\b', '', t, flags=re.I)
    t = re.sub(r'\bdear\s+Aita\b', 'Aita', t, flags=re.I)
    t = re.sub(r'\bchai latte\b', 'Lal Saah', t, flags=re.I)
    # If model hallucinated dialogue continuation like "\nAita: ...", keep only the first turn
    t = re.split(r'\n(?:Aita|User|Pronita):', t)[0].strip()

    # --- Conversational Grounding: Anti-Repetition Guard ---
    # Strip unprompted questions about legs or walking if patient did not mention legs/walk
    u_lower = (user_message or "").lower()
    if not any(w in u_lower for w in ["leg", "legs", "walk", "walking", "park"]):
        t = re.sub(r'(?:How are your legs|Did your legs|how do those legs).*?\?', '', t, flags=re.I)
        t = re.sub(r'after (?:such an early morning|such a lovely|that refreshing|your)\s+(?:half-hour\s+)?walk in the park.*?\?', '', t, flags=re.I)

    # Strip unprompted questions about Raj if patient did not mention Raj or new friend
    if not any(w in u_lower for w in ["raj", "friend", "who", "call"]):
        t = re.sub(r'(?:I was thinking about Raj|How is that new friend of yours doing, Raj|Did you call Raj).*?(?:\.|\?|$)', '', t, flags=re.I)
        t = re.sub(r'Raj visited earlier and said his name is Raj.*?(?:\.|\?|$)', '', t, flags=re.I)

    # Strip hallucinated purchase claims if user did not ask about purchase
    if "purchase" not in u_lower and "buy" not in u_lower and "bought" not in u_lower:
        t = re.sub(r'(?:So you did purchase something today after all\?|You purchased something new today—what did it look like\?).*?\?', '', t, flags=re.I)

    # Trim robotic therapeutic questions
    sentences = re.split(r'(?<=[.!?])\s+', t)
    kept = []
    for s in sentences:
        s_clean = s.strip()
        if not s_clean:
            continue
        # Filter out sentences that ask patronizing/clinical therapeutic questions
        if re.search(r'\b(?:doesn[\'’]t\s+(?:it|this|that|she|he|nature|talking|the\s+simple)|how\s+do(?:es)?\s+(?:these\s+memories|it\s+feel|sipping|your\s+days|this\s+small)|bring\s+(?:peace|warmth|joy)\s+(?:in)?to\s+your\s+heart|soothe\s+(?:our|your)\s+soul|make\s+(?:your\s+day|our\s+days|everything)\s+(?:feel\s+special|more\s+colorful|special))\b', s_clean, re.I):
            continue
        # Drop incomplete dangling sentence fragment if we already have complete sentences
        if not re.search(r'[.!?]["\']?$', s_clean) and len(kept) >= 1:
            continue
        if not re.search(r'[.!?]["\']?$', s_clean):
            s_clean += "."
        kept.append(s_clean)

    if kept:
        t = " ".join(kept)
    elif sentences:
        t = sentences[0]

    # Normalize multiple whitespace
    t = re.sub(r'\s{2,}', ' ', t).strip()
    return t

def search_memory_archive(patient_id, query_text):
    """
    Chronologically search across past conversations, structured patient facts,
    and memory vault items to find relevant memories when Aita asks a question
    or mentions old/new people, events, or routines.
    """
    matches = []
    if not query_text:
        return matches

    stop_words = {
        "a", "an", "the", "is", "are", "was", "were", "do", "does", "did", "you", "i", "me", "my",
        "we", "he", "she", "it", "they", "that", "this", "what", "which", "who", "whom", "whose",
        "when", "where", "why", "how", "to", "of", "in", "on", "at", "by", "for", "with", "about",
        "have", "has", "had", "say", "said", "tell", "told", "know", "think", "remember", "can",
        "could", "would", "should", "some", "any", "day", "please", "sathi", "aita", "there",
        "their", "then", "just", "like", "also", "from", "been", "being"
    }
    raw_words = re.findall(r'[a-zA-Z0-9]+', query_text.lower())
    keywords = [w for w in raw_words if w not in stop_words and len(w) > 2]
    
    # Check for aliases or common variations
    if any(w in query_text.lower() for w in ["bhavan", "bhaban", "bhaben", "husband"]):
        keywords.extend(["bhaben", "husband"])
    if any(w in query_text.lower() for w in ["friend", "friends"]):
        keywords.extend(["raj", "harsit", "friend"])
    if any(w in query_text.lower() for w in ["mother", "mom", "maa", "weaving", "orchid", "loom"]):
        keywords.extend(["sarojini", "mother", "orchid", "weave", "loom"])
    if any(w in query_text.lower() for w in ["granddaughter", "grandchild", "ananya", "pitha", "egg"]):
        keywords.extend(["ananya", "granddaughter", "pitha", "egg"])

    conn = get_db()
    cursor = conn.cursor()

    # 1. Search patient_facts
    cursor.execute("SELECT category, fact_key, fact_value, last_mentioned_at, created_at FROM patient_facts WHERE patient_id=?", (patient_id,))
    all_facts = cursor.fetchall()
    fact_matches = []
    for f in all_facts:
        f_text = f"{f['fact_key']} {f['fact_value']} {f['category']}".lower()
        score = sum(3 if kw in f['fact_key'].lower() else (1 if kw in f_text else 0) for kw in keywords)
        if score > 0:
            fact_matches.append((score, f))
    fact_matches.sort(key=lambda x: -x[0])
    for _, f in fact_matches[:4]:
        time_tag = format_relative_time(f['last_mentioned_at'] or f['created_at'])
        matches.append(f"[Stored Fact Record - {time_tag}] {f['fact_key']}: {f['fact_value']}")

    # 2. Search conversations archive
    matched_convos = []
    if keywords:
        cursor.execute(
            "SELECT role, message, created_at FROM conversations WHERE patient_id=? ORDER BY created_at DESC LIMIT 150",
            (patient_id,)
        )
        history = cursor.fetchall()
        for row in history:
            m_text = row['message'].lower()
            score = sum(1 for kw in keywords if kw in m_text)
            if score > 0:
                speaker = "Aita" if row['role'] == 'patient' else 'Smriti Sathi'
                time_tag = format_relative_time(row['created_at'])
                if row['message'].strip().lower() != query_text.strip().lower():
                    matched_convos.append((score, f"[{speaker} said on {time_tag}]: \"{row['message']}\""))
        matched_convos.sort(key=lambda x: -x[0])
        for _, text in matched_convos[:5]:
            matches.append(text)

    # 3. Search Vault Memories
    cursor.execute("SELECT title, description, relative_name, year_or_era, created_at FROM memories WHERE patient_id=?", (patient_id,))
    v_mems = cursor.fetchall()
    v_matches = []
    for m in v_mems:
        v_text = f"{m['title']} {m['description']} {m['relative_name']} {m['year_or_era']}".lower()
        score = sum(1 for kw in keywords if kw in v_text)
        if score > 0:
            v_matches.append((score, f"[Vault Memory - {m['year_or_era']}] {m['title']} with {m['relative_name']}: {m['description']}"))
    v_matches.sort(key=lambda x: -x[0])
    for _, text in v_matches[:2]:
        matches.append(text)

    conn.close()
    return matches


import sqlite3
import random
import re

# ===================== ADAPTIVE GAME ENGINE HELPERS (SIH26003 Upgrade) =====================

def get_setting(key, default=None):
    conn = get_db()
    cursor = conn.cursor()
    try:
        cursor.execute("SELECT value FROM companion_state WHERE key=?", (key,))
        row = cursor.fetchone()
        return row["value"] if row else default
    except Exception:
        return default
    finally:
        conn.close()

def set_setting(key, value):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO companion_state (key, value, updated_at) VALUES (?,?,?) "
        "ON CONFLICT(key) DO UPDATE SET value=excluded.value, updated_at=excluded.updated_at",
        (key, value, datetime.now().isoformat())
    )
    conn.commit()
    conn.close()

def pick_unseen_choice(patient_id, game_type, pool, key_fn=None):
    """
    Pick a random item from pool, preferring items NOT shown recently.
    Prevents the 'same question again and again' problem. When the whole pool
    has been cycled through, recent history resets so play always stays fresh.
    """
    if not pool:
        return None
    def default_key(item):
        return json.dumps(item, ensure_ascii=False, sort_keys=True)[:200]
    key_fn = key_fn or default_key

    conn = get_db()
    cursor = conn.cursor()
    try:
        cursor.execute(
            "SELECT question_key FROM shown_questions WHERE patient_id=? AND game_type=? ORDER BY shown_at DESC LIMIT ?",
            (patient_id, game_type, max(1, len(pool) - 1))
        )
        recent = {r["question_key"] for r in cursor.fetchall()}
    except Exception:
        recent = set()
    finally:
        conn.close()

    fresh = [item for item in pool if key_fn(item) not in recent]
    chosen_pool = fresh if fresh else pool
    if not fresh:
        # Full cycle completed -> clear history for this game type
        try:
            conn = get_db()
            cursor = conn.cursor()
            cursor.execute("DELETE FROM shown_questions WHERE patient_id=? AND game_type=?", (patient_id, game_type))
            conn.commit()
            conn.close()
        except Exception:
            pass

    chosen = random.choice(chosen_pool)
    try:
        conn = get_db()
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO shown_questions (patient_id, game_type, question_key, shown_at) VALUES (?,?,?,?)",
            (patient_id, game_type, key_fn(chosen)[:300], datetime.now().isoformat())
        )
        conn.commit()
        conn.close()
    except Exception:
        pass
    return chosen

def parse_time_slot(slot_str):
    """Parse '08:00 AM' style slot into minutes since midnight. Returns None on failure."""
    if not slot_str:
        return None
    try:
        s = slot_str.strip().upper().replace(".", "")
        m = re.match(r"(\d{1,2}):(\d{2})\s*(AM|PM)?", s)
        if not m:
            return None
        hh, mm = int(m.group(1)), int(m.group(2))
        ap = m.group(3)
        if ap == "PM" and hh != 12:
            hh += 12
        if ap == "AM" and hh == 12:
            hh = 0
        return hh * 60 + mm
    except Exception:
        return None

def days_since(dt_str):
    try:
        return (datetime.now() - datetime.fromisoformat(dt_str)).total_seconds() / 86400.0
    except Exception:
        return None


CARE_PROFILES = {
    "mild": {
        "start_level": 2, "max_level": 3, "option_count": 4,
        "hide_games": [], "sathi_style": "full", "clue_always": False,
        "errorless_after": 1, "speech_rate": 0.88, "num_predict": 250,
        "sathi_guide": "Speak in 2-4 warm sentences. You may gently invite recall, but never shame a forgotten detail.",
    },
    "moderate": {
        "start_level": 1, "max_level": 2, "option_count": 2,
        "hide_games": ["memory_sequence", "ne_culture"], "sathi_style": "short",
        "clue_always": True, "errorless_after": 0, "speech_rate": 0.72, "num_predict": 90,
        "sathi_guide": "Use 1-2 very short sentences. Repeat names. Offer orientation (who they are, where they are, who loves them). Never quiz. Never say 'wrong' or 'remember?'. Photo and routine first.",
    },
    "severe": {
        "start_level": 1, "max_level": 1, "option_count": 2,
        "hide_games": ["memory_sequence", "ne_culture", "daily_life"], "sathi_style": "comfort",
        "clue_always": True, "errorless_after": 0, "speech_rate": 0.65, "num_predict": 60,
        "sathi_guide": "Comfort only. One short sentence. Familiar photos, music, and presence. Do not ask questions that require facts.",
    },
}


def parse_query(path):
    parsed = urllib.parse.urlparse(path)
    q = urllib.parse.parse_qs(parsed.query)
    return {k: (v[0] if v else "") for k, v in q.items()}


def get_care_stage(patient_id):
    try:
        conn = get_db()
        cursor = conn.cursor()
        cursor.execute("SELECT care_stage FROM patients WHERE id=?", (patient_id,))
        row = cursor.fetchone()
        conn.close()
        stage = (row["care_stage"] if row and row["care_stage"] else "mild").lower()
        if stage not in CARE_PROFILES:
            stage = "mild"
        return stage
    except Exception:
        return "mild"


def care_profile(patient_id):
    stage = get_care_stage(patient_id)
    profile = dict(CARE_PROFILES[stage])
    profile["stage"] = stage
    return profile


def annotate_round(round_data, patient_id, level):
    profile = care_profile(patient_id)
    capped = max(1, min(int(level or 1), profile["max_level"]))
    round_data["level"] = capped
    round_data["care_stage"] = profile["stage"]
    round_data["errorless_after"] = profile["errorless_after"]
    round_data["clue_always"] = profile["clue_always"]
    opts = round_data.get("options")
    if opts and "correct_index" in round_data:
        correct = opts[round_data["correct_index"]]
        distractors = [o for o in opts if o != correct]
        keep = [correct] + distractors[: max(0, profile["option_count"] - 1)]
        random.shuffle(keep)
        round_data["options"] = keep
        round_data["correct_index"] = keep.index(correct)
    return round_data


def biren_family_items():
    return [
        {
            "target": "Palash",
            "relation": "Grandson",
            "avatar": "⚽",
            "clue": "He plays football after school and brings you doi-chira on Sundays.",
            "q_l1": "Who is your loving grandson who plays football?",
            "q_l1_as": "ফুটবল খেলা আপোনাৰ মৰমৰ নাতি কোন?",
            "options_l1": ["Palash (পলাশ)", "Ranjit (ৰঞ্জিত)", "Biren (বীৰেন)", "Ananya (অনন্যা)"],
            "q_l2": "What is Palash's relationship with you?",
            "q_l2_as": "পলাশৰ আপোনাৰ লগত সম্পৰ্ক কি?",
            "options_l2": ["Grandson (নাতি)", "Son (পুত্ৰ)", "Neighbour (চুবুৰীয়া)", "Doctor (চিকিৎসক)"],
            "q_l3": "What does Palash love to play after school?",
            "q_l3_as": "স্কুলৰ পিছত পলাশে কি খেলি ভাল পায়?",
            "options_l3": ["Football (ফুটবল)", "Cricket (ক্ৰিকেট)", "Chess (দাবা)", "Carrom (কেৰম)"],
        },
        {
            "target": "Ranjit Gogoi",
            "relation": "Son",
            "avatar": "👨‍🌾",
            "clue": "He manages the family tea garden in Dibrugarh and sits with you every evening.",
            "q_l1": "Who is your son who looks after the tea garden?",
            "q_l1_as": "চাহ বাগিচা চোৱা-চিতা কৰা আপোনাৰ পুত্ৰ কোন?",
            "options_l1": ["Ranjit Gogoi (ৰঞ্জিত গগৈ)", "Palash (পলাশ)", "Bhaben (ভবেন)", "Hemanta (হেমন্ত)"],
            "q_l2": "What is Ranjit's relationship with you?",
            "q_l2_as": "ৰঞ্জিতৰ আপোনাৰ লগত কি সম্পৰ্ক?",
            "options_l2": ["Son (পুত্ৰ)", "Grandson (নাতি)", "Brother (ভাতৃ)", "Friend (বন্ধু)"],
            "q_l3": "Where does your son Ranjit care for the tea bushes?",
            "q_l3_as": "ৰঞ্জিতে ক’ত চাহ গছ চায়?",
            "options_l3": ["Dibrugarh (ডিব্ৰুগড়)", "Shillong (শ্বিলং)", "Delhi (দিল্লী)", "Kolkata (কলকাতা)"],
        },
        {
            "target": "Runumi",
            "relation": "Late Wife",
            "avatar": "🌺",
            "clue": "She loved Magh Bihu meji fires and walking with you in the morning garden.",
            "q_l1": "Who was your dear wife who loved Magh Bihu?",
            "q_l1_as": "মাঘ বিহু ভাল পোৱা আপোনাৰ প্ৰিয় পত্নী কোন আছিল?",
            "options_l1": ["Runumi (ৰুনুমী)", "Sarojini (সৰোজিনী)", "Minoti (মিনতি)", "Ananya (অনন্যা)"],
            "q_l2": "What was Runumi's relationship with you?",
            "q_l2_as": "ৰুনুমীৰ আপোনাৰ লগত কি সম্পৰ্ক আছিল?",
            "options_l2": ["Wife (পত্নী)", "Sister (ভনী)", "Mother (মাক)", "Neighbour (চুবুৰীয়া)"],
            "q_l3": "Which festival fire did Runumi love in January?",
            "q_l3_as": "জানুৱাৰীত ৰুনুমীয়ে কোন জুই ভাল পাইছিল?",
            "options_l3": ["Magh Bihu Meji (মাঘ বিহুৰ মেজি)", "Diwali lamps (দীপাৱলী)", "Holi colours (ফাকুৱা)", "Christmas tree (বৰদিন)"],
        },
    ]


def biren_reminiscence_stories():
    return [
        {
            "title": "Evening tea with Ranjit",
            "avatar": "🍵",
            "prompt": "Every evening your son Ranjit sits with you on the verandah. You both drink tea from your own garden. What kind of tea is it?",
            "prompt_as": "প্ৰতি সন্ধিয়া ৰঞ্জিতে আপোনাৰ লগত বাৰান্দাত কি চাহ খায়?",
            "options": ["Assam CTC from your garden (নিজৰ বাগিচাৰ চাহ)", "Iced cola (ঠাণ্ডা ক’লা)", "Coffee (কফি)", "Mango juice (আমৰ ৰস)"],
            "clue": "The strong red tea from your own bushes.",
            "audio_prompt": "What tea do you drink with Ranjit in the evening?",
        },
        {
            "title": "Palash and Sunday doi-chira",
            "avatar": "⚽",
            "prompt": "On Sundays your grandson Palash runs in after football and brings a bowl for you. What does he bring?",
            "prompt_as": "দেওবৰে পলাশে ফুটবলৰ পিছত আপোনালৈ কি আনে?",
            "options": ["Doi-chira (দৈ চিৰা)", "Pizza (পিজ্জা)", "Ice cream (আইচক্ৰীম)", "Noodles (নুডলছ)"],
            "clue": "Soft beaten rice with curd — a Dibrugarh favourite.",
            "audio_prompt": "What does Palash bring you on Sundays?",
        },
        {
            "title": "Birds of Dibru-Saikhowa",
            "avatar": "🦜",
            "prompt": "You and Runumi once took a quiet boat in Dibru-Saikhowa. The sky filled with which gentle birds?",
            "prompt_as": "ডিব্ৰু-শৈখোৱাত নাৱত আপোনালোকে কোন চৰাই দেখিছিল?",
            "options": ["Migratory ducks and storks (হাঁহ আৰু বগলী)", "Penguins (পেংগুইন)", "Peacocks only (কেৱল ময়ূৰ)", "Parrots in a cage (পিঞ্জৰাৰ শুকান)"],
            "clue": "Winter visitors on the river islands near Dibrugarh.",
            "audio_prompt": "Which birds did you see at Dibru-Saikhowa?",
        },
        {
            "title": "Magh Bihu meji with Runumi",
            "avatar": "🔥",
            "prompt": "In the cold January dawn, Runumi held your hand beside the village meji. What was burning there?",
            "prompt_as": "মাঘ বিহুৰ পুৱা মেজিত কি জ্বলি আছিল?",
            "options": ["The harvest bonfire (শস্যৰ জুই)", "A kitchen stove (ৰান্ধনি শেল)", "Street lights (ৰাস্তাৰ লাইট)", "A candle only (এটা মম)"],
            "clue": "The tall straw fire of Magh Bihu.",
            "audio_prompt": "What fire did you stand beside with Runumi?",
        },
    ]


def generate_cognitive_game_round(patient_id="p001", game_type="family_memory", level=1):
    profile = care_profile(patient_id)
    level = max(1, min(int(level or 1), profile["max_level"]))
    if game_type in profile["hide_games"]:
        game_type = "family_memory"

    # Daily-life quiz has its own live-data generator
    if game_type == "daily_life":
        return generate_daily_life_round(patient_id=patient_id, level=level)

    conn = sqlite3.connect(DB_FILE)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()

    # Load patient facts
    cursor.execute("SELECT category, fact_key, fact_value FROM patient_facts WHERE patient_id=?", (patient_id,))
    facts_rows = cursor.fetchall()
    facts = {r['fact_key']: r['fact_value'] for r in facts_rows}

    # Load memory vault
    cursor.execute("SELECT id, title, category, description, relative_name, relation, year_or_era FROM memories WHERE patient_id=?", (patient_id,))
    vault_memories = cursor.fetchall()
    conn.close()

    if game_type == "family_memory":
        # Build pool from DB facts + dynamic custom relatives
        family_pool = []
        if patient_id == "p002":
            family_pool.extend(biren_family_items())

        # 1. Ananya (Granddaughter) — Pronita's vault
        ananya_info = facts.get("Granddaughter", "Ananya (Lives in Guwahati, visits on Sundays, studying engineering)")
        if patient_id != "p002":
            family_pool.append({
            "target": "Ananya",
            "relation": "Granddaughter",
            "avatar": "👩‍🎓",
            "clue": "She is studying engineering in Guwahati and visits you on Sundays with sweet love.",
            "q_l1": "Who is your beloved granddaughter who is studying engineering in Guwahati?",
            "q_l1_as": "গুৱাহাটীত অভিযান্ত্ৰিক পঢ়ি থকা আপোনাৰ মৰমৰ নাতিনীগৰাকী কোন?",
            "options_l1": ["Ananya (অনন্যা)", "Sarojini (সৰোজিনী)", "Minoti (মিনতি)", "Nalini (নলিনী)"],
            "q_l2": "What is Ananya's relationship with you?",
            "q_l2_as": "অনন্যাৰ আপোনাৰ লগত সম্পৰ্ক কি?",
            "options_l2": ["Granddaughter (নাতিনী)", "Daughter (জীয়াৰী)", "Sister (ভনী)", "Doctor (চিকিৎসক)"],
            "q_l3": "Where does your granddaughter Ananya live and study engineering?",
            "q_l3_as": "আপোনাৰ নাতিনী অনন্যা ক’ত থাকি অভিযান্ত্ৰিক পঢ়ি আছে?",
            "options_l3": ["Guwahati (গুৱাহাটী)", "Tezpur (তেজপুৰ)", "Majuli (মাজুলী)", "Silchar (শিলচৰ)"]
        })

        # 2. Sarojini (Mother)
        sarojini_info = facts.get("Mother", "Sarojini (Taught Aita how to weave on the loom, loved growing orchids)")
        family_pool.append({
            "target": "Sarojini",
            "relation": "Mother",
            "avatar": "🌺",
            "clue": "She lovingly taught you how to weave traditional Assamese cloth on the wooden loom.",
            "q_l1": "Who is your beloved mother who taught you how to weave on the loom?",
            "q_l1_as": "আপোনাক তাঁতশালত কাপোৰ ববলৈ শিকাওঁতা আপোনাৰ মৰমৰ আই (মাতৃ) কোন আছিল?",
            "options_l1": ["Sarojini (সৰোজিনী)", "Ananya (অনন্যা)", "Minoti (মিনতি)", "Priyanka (প্ৰিয়ংকা)"],
            "q_l2": "What was Sarojini's relationship with you?",
            "q_l2_as": "সৰোজিনীৰ আপোনাৰ লগত কি সম্পৰ্ক আছিল?",
            "options_l2": ["Mother (মাক / আই)", "Grandmother (আইতা)", "Sister (ভনী)", "Aunt (পেহী)"],
            "q_l3": "What lovely flowers did your mother Sarojini cherish growing on the veranda?",
            "q_l3_as": "আপোনাৰ মা সৰোজিনীয়ে বাৰান্দাত কি ফুল ৰুপণ কৰি ভাল পাইছিল?",
            "options_l3": ["Orchids (কপৌ ফুল / অৰ্কিড)", "Roses (গোলাপ)", "Marigolds (গেঙেৰু)", "Lotuses (পদ্ম)"]
        })

        # 3. Bhaben Sharma (Late Husband)
        bhaben_info = facts.get("Late Husband", "Bhaben Sharma (Married in 1968 in Tezpur, engineer)")
        family_pool.append({
            "target": "Bhaben Sharma",
            "relation": "Late Husband",
            "avatar": "👨‍💼",
            "clue": "You were married to him in 1968 in the cultural town of Tezpur.",
            "q_l1": "Who was your dear husband with whom you built your life and home?",
            "q_l1_as": "আপোনাৰ প্ৰাণৰ স্বামী কোন আছিল যাৰ লগত আপুনি সংসাৰ গঢ়িছিল?",
            "options_l1": ["Bhaben Sharma (ভবেন শৰ্মা)", "Dhiren Baruah (ধীৰেন বৰুৱা)", "Hemanta Baruah (হেমন্ত বৰুৱা)", "Bhupen Hazarika (ভূপেন হাজৰিকা)"],
            "q_l2": "What profession was your late husband Bhaben Sharma dedicated to?",
            "q_l2_as": "আপোনাৰ স্বামী ভবেন শৰ্মাৰ বৃত্তি কি আছিল?",
            "options_l2": ["Engineer (অভিযন্ত্ৰা)", "Teacher (শিক্ষক)", "Doctor (চিকিৎসক)", "Farmer (কৃষক)"],
            "q_l3": "In which beautiful town were you and Bhaben Sharma married in 1968?",
            "q_l3_as": "১৯৬৮ চনত আপোনাৰ আৰু ভবেন শৰ্মাৰ বিবাহ কোনখন চহৰত সম্পন্ন হৈছিল?",
            "options_l3": ["Tezpur (তেজপুৰ)", "Guwahati (গুৱাহাটী)", "Jorhat (যোৰহাট)", "Dibrugarh (ডিব্ৰুগড়)"]
        })

        # 4. Cousin Dhiren
        family_pool.append({
            "target": "Cousin Dhiren",
            "relation": "Cousin",
            "avatar": "🍃",
            "clue": "He is your caring cousin who gifted you aromatic Assam tea leaves.",
            "q_l1": "Who is your caring cousin that sent you fragrant Assam tea leaves as a gift?",
            "q_l1_as": "আপোনাক সুগন্ধি অসম চাহ পাত উপহাৰ পঠিয়াই দিয়া আপোনাৰ ভাই-ককাই (Cousin) কোন?",
            "options_l1": ["Cousin Dhiren (ককাই ধীৰেন)", "Friend Raj (বন্ধু ৰাজ)", "Husband Bhaben (স্বামী ভবেন)", "Harsit (হৰ্ষিত)"],
            "q_l2": "What is Dhiren's relationship with you?",
            "q_l2_as": "ধীৰেনৰ আপোনাৰ লগত সম্পৰ্ক কি?",
            "options_l2": ["Cousin (ককাই/ভাই)", "Grandson (নাতি)", "Doctor (ডাক্তৰ)", "Neighbor (চুবুৰীয়া)"],
            "q_l3": "What thoughtful gift did your cousin Dhiren send you?",
            "q_l3_as": "আপোনাৰ কাজিন ধীৰেনে আপোনাক কি মৰমৰ উপহাৰ পঠিয়াইছিল?",
            "options_l3": ["Fresh Assam tea leaves (সতেজ চাহ পাত)", "Silk Shawl (চেলেং)", "Brass bell (ঘণ্টা)", "Sweets (মিঠাই)"]
        })

        # 5. Sister Minoti (from vault memories)
        family_pool.append({
            "target": "Minoti",
            "relation": "Sister",
            "avatar": "👩‍🌾",
            "clue": "Your younger sister who walked with you through the dewy tea garden paths.",
            "q_l1": "Who is your dear sister who walked with you through the Monabarie tea estate?",
            "q_l1_as": "মনাবাৰী চাহ বাগিচাত আপোনাৰ লগত খোজ কঢ়া আপোনাৰ প্ৰিয় ভনীগৰাকী কোন?",
            "options_l1": ["Minoti (মিনতি)", "Ananya (অনন্যা)", "Sarojini (সৰোজিনী)", "Nalini (নলিনী)"],
            "q_l2": "What is Minoti's relationship with you?",
            "q_l2_as": "মিনতিৰ আপোনাৰ লগত সম্পৰ্ক কি?",
            "options_l2": ["Sister (ভনী)", "Cousin (ককাই)", "Daughter (জীয়াৰী)", "Friend (বন্ধু)"],
            "q_l3": "What lovely thing did you and Minoti drink during your tea garden walk?",
            "q_l3_as": "চাহ বাগিচাৰ খোজকালত আপোনালোকে কি সুস্বাদু পানীয় খাইছিল?",
            "options_l3": ["Hot ginger Lal Saah (গৰম আদা লাল চাহ)", "Cold buttermilk (টেঙা মাখন)", "Coconut water (নাৰিকল পানী)", "Mango juice (মাখন জুস)"]
        })

        # 6. Friend Raj (from social facts)
        family_pool.append({
            "target": "Raj",
            "relation": "Friend",
            "avatar": "🤝",
            "clue": "A kind visitor who became a new friend in your recent days.",
            "q_l1": "Who is the new friend who visited you recently and promised to call?",
            "q_l1_as": "শেহতীয়াকৈ আপোনাক লগ ধৰি ফোন কৰিবলৈ কথা দিয়া নতুন বন্ধুগৰাকী কোন?",
            "options_l1": ["Raj (ৰাজ)", "Dhiren (ধীৰেন)", "Hemanta (হেমন্ত)", "Bhupen (ভূপেন)"],
            "q_l2": "What did your new friend Raj promise to do after visiting?",
            "q_l2_as": "ৰাজে লগ ধৰাৰ পিছত কি কৰিবলৈ কথা দিছিল?",
            "options_l2": ["Call you (ফোন কৰিব)", "Send a letter (চিঠি পঠাব)", "Bring sweets (মিঠাই আনিব)", "Sing a song (গীত গাব)"],
            "q_l3": "Which gentle friend also visited earlier along with Raj?",
            "q_l3_as": "ৰাজৰ লগতে আগতে কোনে আপোনাক লগ ধৰিছিল?",
            "options_l3": ["Harsit (হৰ্ষিত)", "Minoti (মিনতি)", "Sarojini (সৰোজিনী)", "Dhiren (ধীৰেন)"]
        })

        # Dynamic check for any caregiver-added family facts (e.g. Rahul, Priya, etc.)
        for fk, fv in facts.items():
            if any(k in fk.lower() for k in ["son", "daughter", "brother", "sister", "grandson", "nephew", "niece"]):
                m = re.search(r'([A-Z][a-z]+)', fv)
                c_name = m.group(1) if m else fk
                rel_label = fk
                family_pool.append({
                    "target": c_name,
                    "relation": rel_label,
                    "avatar": "👨‍👩‍👦",
                    "clue": f"From your caregiver vault: {fv}",
                    "q_l1": f"Who is your {rel_label.lower()} who is cherished in your family?",
                    "q_l1_as": f"আপোনাৰ পৰিয়ালৰ মৰমৰ {rel_label} কোন?",
                    "options_l1": [f"{c_name}", "Ananya", "Sarojini", "Dhiren"],
                    "q_l2": f"What is {c_name}'s relationship with you?",
                    "q_l2_as": f"{c_name}ৰ আপোনাৰ লগত সম্পৰ্ক কি?",
                    "options_l2": [f"{rel_label}", "Neighbor", "Doctor", "Friend"],
                    "q_l3": f"According to your memory notes, what detail relates to {c_name}?",
                    "q_l3_as": f"{c_name}ৰ বিষয়ে কি বিশেষ কথা মনত আছে?",
                    "options_l3": [f"{fv[:35]}", "Lives in Kolkata", "Visits every winter", "Plays sitar"]
                })

        # Load dynamic photo flashcards
        conn_p = sqlite3.connect(DB_FILE)
        conn_p.row_factory = sqlite3.Row
        cur_p = conn_p.cursor()
        cur_p.execute("SELECT title, relation, year_or_era, location, image_url, description, voice_prompt FROM photo_flashcards WHERE patient_id=?", (patient_id,))
        for pr in cur_p.fetchall():
            family_pool.append({
                "target": pr["title"],
                "relation": pr["relation"],
                "avatar": "📸",
                "clue": pr["voice_prompt"] or pr["description"],
                "q_l1": f"Who is shown in this memory photo from {pr['location'] or 'Assam'}?",
                "q_l1_as": f"অসমৰ এই মৰমৰ স্মৃতি ছবিত কোন আছে?",
                "options_l1": [f"{pr['title']} ({pr['relation']})", "Sarojini (মাক)", "Minoti (ভনী)", "Nalini (আইতা)"],
                "q_l2": f"What relation is {pr['title']} with you?",
                "q_l2_as": f"{pr['title']} ৰ আপোনাৰ লগত কি সম্পৰ্ক?",
                "options_l2": [pr["relation"], "Doctor", "Neighbor", "Teacher"],
                "q_l3": f"Where was this treasured photo of {pr['title']} taken?",
                "q_l3_as": f"{pr['title']} ৰ এই মৰমৰ ছবিখন ক'ত তোলা হৈছিল?",
                "options_l3": [pr["location"] or "Guwahati", "Delhi", "Kolkata", "Mumbai"]
            })
        conn_p.close()

        if patient_id == "p002":
            photo_items = [i for i in family_pool if i.get("avatar") == "📸"]
            family_pool = biren_family_items() + photo_items

        item = pick_unseen_choice(patient_id, "family_memory", family_pool, key_fn=lambda i: i["target"]) or random.choice(family_pool)
        if level == 1:
            q = item["q_l1"]
            q_as = item["q_l1_as"]
            opts = list(item["options_l1"])
        elif level == 2:
            q = item["q_l2"]
            q_as = item["q_l2_as"]
            opts = list(item["options_l2"])
        else:
            q = item["q_l3"]
            q_as = item["q_l3_as"]
            opts = list(item["options_l3"])

        correct_val = opts[0]
        random.shuffle(opts)
        correct_idx = opts.index(correct_val)

        return annotate_round({
            "game_type": "family_memory",
            "level": level,
            "title": "Family Memory Recall (পৰিয়ালৰ স্মৃতি)",
            "avatar": item["avatar"],
            "question": q,
            "question_as": q_as,
            "clue": item["clue"],
            "options": opts,
            "correct_index": correct_idx,
            "audio_prompt": q
        }, patient_id, level)

    elif game_type == "reminiscence_story":
        stories = biren_reminiscence_stories() if patient_id == "p002" else [
            {
                "title": "Majuli Island Mask Making with Grandfather",
                "avatar": "🎭",
                "prompt": "Aita, remember when you visited Samaguri Satra in Majuli with your father Hemanta? You carved bamboo and clay masks (Mukha) representing Garuda and ___ for the sacred Raas Leela folk performance.",
                "prompt_as": "আইতা, মনত পৰে নে পিতৃ হেমন্তৰ সৈতে মাজুলীৰ চামগুৰি সত্ৰলৈ গৈ ৰাস মহোৎসৱৰ বাবে গৰুড় আৰু ___ ৰ মুখা সাজিছিল?",
                "options": ["Hanuman (হনুমান)", "Peacock (ম’ৰা চৰাই)", "One-horned Rhino (গঁড়)", "River Dolphin (শিশু)"],
                "clue": "The devoted monkey warrior in the sacred folk drama.",
                "audio_prompt": "Which sacred character did you carve alongside Garuda?"
            },
            {
                "title": "Ananya's First School Day in Guwahati",
                "avatar": "🎒",
                "prompt": "You held little Ananya's tiny hand as she carried her blue school bag to Cotton Collegiate school. When you both walked back home happily, what warm treat did you share together?",
                "prompt_as": "কটন কলেজিয়েট স্কুলৰ পৰা উভতি আহি সৰু অনন্যায় সৈতে আপুনি ঘৰত কি গৰম খাদ্য খাইছিল?",
                "options": ["Warm sesame pithas & milk (গৰম তিল পিঠা আৰু গাখীৰ)", "Cold lemon rice (টেঙা ভাত)", "Ice cream (আইচক্ৰীম)", "Spicy noodles (নুডলছ)"],
                "clue": "Crisp sweet Assamese Bihu pithas made with love.",
                "audio_prompt": "What warm treat did you and little Ananya share?"
            },
            {
                "title": "Morning Walk through Monabarie Tea Estate",
                "avatar": "🍃",
                "prompt": "You were walking with your sister Minoti along the dew-kissed green tea bushes with the fragrance of two leaves and a bud. You stopped to drink steaming hot Assam black tea infused with ___.",
                "prompt_as": "মনাবাৰী চাহ বাগিচাত ভনী মিনতিৰ লগত খোজ কাঢ়ি থাকোঁতে আপোনালোকে সতেজ ___ দিয়া গৰম লাল চাহ খাইছিল।",
                "options": ["Fresh crushed ginger (সতেজ আদা)", "Black pepper (জালুক)", "Mint leaves (পদিনা)", "Cardamom only (এলাচি)"],
                "clue": "Your favorite warming spice that soothes your throat.",
                "audio_prompt": "What fresh ingredient was in your hot Assam tea?"
            },
            {
                "title": "Brahmaputra Sunset Ferry to Umananda Temple",
                "avatar": "⛵",
                "prompt": "On a spring evening in 1972 with your mother, the crimson sun sank across the mighty Brahmaputra river. As your country boat neared Peacock Island, what soothing sound echoed over the water?",
                "prompt_as": "উমানন্দ মন্দিৰলৈ নাওখন যাওঁতে নদীৰ বুকুত কিহৰ শান্ত ধ্বনি বাজি উঠিছিল?",
                "options": ["Temple bells softly chiming (মন্দিৰৰ ঘণ্টাৰ ধ্বনি)", "Ship sirens (জাহাজৰ হৰ্ণ)", "Thunderclap (বজ্ৰপাত)", "Busy marketplace (বজাৰৰ চিঞৰ)"],
                "clue": "The gentle sacred ringing that brought peace to your heart.",
                "audio_prompt": "What gentle sound echoed over the Brahmaputra water?"
            },
            {
                "title": "Bongal Pukhuri & Bihu Celebration in Tezpur",
                "avatar": "🎺",
                "prompt": "During Rongali Bihu under the ancient banyan tree in Tezpur, you wore your red-bordered Muga silk Mekhela Sador while the lively rhythms of the Dhol and ___ echoed through the air.",
                "prompt_as": "বঙাল পুখুৰীৰ বৰগছৰ তলত ৰঙালী বিহুত ঢোলৰ লগত কি বাদ্য বাজি উঠিছিল?",
                "options": ["Pepa horn (ম’হৰ শিঙৰ পেঁপা)", "Harmonium (হাৰমনিয়াম)", "Modern guitar (গীটাৰ)", "Clarinet (ক্লেৰিনেট)"],
                "clue": "The iconic Assamese instrument made of buffalo horn.",
                "audio_prompt": "Which Bihu instrument played alongside the Dhol?"
            },
            {
                "title": "Rhino Safari at Kaziranga with Bhaben",
                "avatar": "🦏",
                "prompt": "On your anniversary, you and Bhaben rode the open jeep through the tall elephant grass of Kaziranga. You both held your breath as a mother rhino and her baby drank quietly at the ___ of the wetland.",
                "prompt_as": "বাৰ্ষিক উৎসৱত কাজিৰঙাত আপোনালোকে গঁড় দেখি আনন্দিত হৈছিল। মাক গঁড়ে ক'ত পানী খাইছিল?",
                "options": ["Edge of the wetland (ওঁতৰ কাষত)", "Middle of the highway (বাটৰ মাজত)", "Top of the hill (পাহাৰৰ ওপৰত)", "Inside the market (বজাৰত)"],
                "clue": "Where the tall grass meets the shallow marsh water.",
                "audio_prompt": "Where did the mother rhino and her baby drink water?"
            },
            {
                "title": "Harvest Bonfire (Meji) of Magh Bihu",
                "avatar": "🔥",
                "prompt": "In the cold January dawn, the whole village gathered around the towering Meji bonfire. You held little Ananya's frozen hands closer to the warmth while the eldest uncle offered ___ to the fire god.",
                "prompt_as": "মাঘ বিহুৰ পুৱা মেজিৰ চাৰিওফালে গাঁৱৰ সকলোৱে গোট খাইছিল। আটাইতকৈ ডাঙৰ খুৰাকে অগ্নি দেৱতালৈ কি আগবঢ়াইছিল?",
                "options": ["Prayers & til pitha (প্ৰাৰ্থনা আৰু তিল পিঠা)", "Silver coins (ৰূপৰ মুদ্ৰা)", "Red chilies (শুকান জলকীয়া)", "Old clothes (পুৰণি কাপোৰ)"],
                "clue": "Sweet sesame treats and folded hands at sunrise.",
                "audio_prompt": "What did the eldest uncle offer to the fire god?"
            },
            {
                "title": "Weaving Ananya's First Muga Sador",
                "avatar": "🧵",
                "prompt": "On the wooden loom by the veranda, you spent two gentle months weaving a golden Muga sador. When Ananya draped it for her college farewell, you whispered that the golden threads still carry the ___ of your love.",
                "prompt_as": "আপুনি বাঁহৰ তাঁতশালত অনন্যাৰ বাবে মুগা সাদৰ বোৱাৰ সময়ত কি ফুচুলাইছিল?",
                "options": ["Warmth (মৰমৰ উষ্ণতা)", "Silence (নীৰৱতা)", "Raindrops (বৰষুণৰ টোপাল)", "River wind (নদীৰ বতাহ)"],
                "clue": "The same warmth you feel sitting in the morning sun.",
                "audio_prompt": "What did the golden threads carry of your love?"
            },
            {
                "title": "Orchid Veranda Evenings with Sarojini",
                "avatar": "🌺",
                "prompt": "Every spring evening, your mother Sarojini watered her orchids on the veranda while the sky turned tangerine. She taught you that the foxtail orchid, Kopou phool, blooms only when the ___ arrives.",
                "prompt_as": "মাক সৰোজিনীয়ে বাৰান্দাৰ কপৌ ফুল কেতিয়া ফুলে বুলি শিকাইছিল?",
                "options": ["Spring breeze (বসন্তৰ বতাহ)", "Winter fog (শীতৰ কুঁহা)", "Summer rain (গ্ৰীষ্মৰ বৰষুণ)", "Autumn moon (শৰৎৰ জুন)"],
                "clue": "The gentle season of Bihu, new leaves and husori songs.",
                "audio_prompt": "When does the Kopou phool orchid bloom?"
            },
            {
                "title": "Ferry Ride to Kamakhya with Minoti",
                "avatar": "🛕",
                "prompt": "You and your sister Minoti climbed the stone steps of Kamakhya hill after the long ferry crossing. At the temple gate, you tied a red thread and made a silent wish for ___ before ringing the brass bell.",
                "prompt_as": "কামাখ্যা মন্দিৰৰ দুৱাৰত আপুনি কি মনৰ পৰা কামনা কৰিছিল?",
                "options": ["Family's good health (পৰিয়ালৰ মংগল)", "A new house (নতুন ঘৰ)", "Long hair (দীঘল চুলি)", "Golden bangles (সোণৰ গোণ্ডা)"],
                "clue": "The wish every mother and grandmother holds quietly in her heart.",
                "audio_prompt": "What silent wish did you make at the temple gate?"
            }
        ]
        chosen = pick_unseen_choice(patient_id, "reminiscence_story", stories, key_fn=lambda i: i["title"]) or random.choice(stories)
        opts = list(chosen["options"])
        correct_val = opts[0]
        random.shuffle(opts)
        correct_idx = opts.index(correct_val)

        return {
            "game_type": "reminiscence_story",
            "level": level,
            "title": f"Reminiscence: {chosen['title']}",
            "avatar": chosen["avatar"],
            "question": chosen["prompt"],
            "question_as": chosen["prompt_as"],
            "clue": chosen["clue"],
            "options": opts,
            "correct_index": correct_idx,
            "audio_prompt": chosen["audio_prompt"]
        }

    elif game_type == "memory_sequence":
        sequences = [
            {
                "theme": "Aita's Morning Veranda Routine",
                "theme_as": "আইতাৰ পুৱাৰ বাৰান্দাৰ নিয়ম",
                "items_l1": [
                    {"step": 1, "text": "Drink warm ginger Lal Saah (লাল চাহ খোৱা)", "icon": "☕"},
                    {"step": 2, "text": "Watch myna birds at 7 AM (মইনা চৰাই চোৱা)", "icon": "🐦"},
                    {"step": 3, "text": "Take morning Donepezil tablet (ঔষধ খোৱা)", "icon": "💊"}
                ],
                "items_l2": [
                    {"step": 1, "text": "Wake up & sit on veranda (বাৰান্দাত বহা)", "icon": "🌅"},
                    {"step": 2, "text": "Drink warm ginger tea (আদা দিয়া লাল চাহ)", "icon": "☕"},
                    {"step": 3, "text": "Watch myna birds (মইনা চৰাই চোৱা)", "icon": "🐦"},
                    {"step": 4, "text": "Take Donepezil medicine (স্মৃতি ঔষধ লোৱা)", "icon": "💊"}
                ],
                "items_l3": [
                    {"step": 1, "text": "Wake up & sit on veranda (বাৰান্দাত বহা)", "icon": "🌅"},
                    {"step": 2, "text": "Drink warm ginger tea (আদা দিয়া লাল চাহ)", "icon": "☕"},
                    {"step": 3, "text": "Take Donepezil medicine (ঔষধ খোৱা)", "icon": "💊"},
                    {"step": 4, "text": "Gentle 30-min garden walk (বাগিচাত খোজ কঢ়া)", "icon": "🌿"},
                    {"step": 5, "text": "Afternoon Amlodipine tablet (দুপৰীয়াৰ ঔষধ)", "icon": "🩺"}
                ]
            },
            {
                "theme": "Rongali Bihu Festival Preparation",
                "theme_as": "ৰঙালী বিহুৰ প্ৰস্তুতি",
                "items_l1": [
                    {"step": 1, "text": "Clean wooden loom (তাঁতশাল পৰিষ্কাৰ কৰা)", "icon": "🧵"},
                    {"step": 2, "text": "Weave Muga silk Mekhela Sador (মুগা কাপোৰ বোৱা)", "icon": "🧣"},
                    {"step": 3, "text": "Play Bihu Pepa & Dhol (পেঁপা আৰু ঢোল বজোৱা)", "icon": "🎺"}
                ],
                "items_l2": [
                    {"step": 1, "text": "Prepare sticky bora rice (বৰা চাউল যুগুত কৰা)", "icon": "🌾"},
                    {"step": 2, "text": "Bake crispy sesame Til Pitha (তিল পিঠা বনোৱা)", "icon": "🥞"},
                    {"step": 3, "text": "Wear red-bordered Muga silk (মুগা সাজ পৰিধান)", "icon": "👗"},
                    {"step": 4, "text": "Sound the festive Pepa horn (বিহু পেঁপা বজোৱা)", "icon": "🎺"}
                ],
                "items_l3": [
                    {"step": 1, "text": "Prepare sticky bora rice (বৰা চাউল যুগুত কৰা)", "icon": "🌾"},
                    {"step": 2, "text": "Bake crispy sesame Til Pitha (তিল পিঠা বনোৱা)", "icon": "🥞"},
                    {"step": 3, "text": "Wear red-bordered Muga silk (মুগা সাজ পৰিধান)", "icon": "👗"},
                    {"step": 4, "text": "Sound the festive Pepa horn (বিহু পেঁপা বজোৱা)", "icon": "🎺"},
                    {"step": 5, "text": "Dance Kopou phool Bihu (বিহু নৃত্য কৰা)", "icon": "💃"}
                ]
            }
        ]

        seq_pack = pick_unseen_choice(patient_id, "memory_sequence", sequences, key_fn=lambda i: i["theme"]) or random.choice(sequences)
        if level == 1:
            steps = seq_pack["items_l1"]
        elif level == 2:
            steps = seq_pack["items_l2"]
        else:
            steps = seq_pack["items_l3"]

        shuffled = list(steps)
        random.shuffle(shuffled)

        return {
            "game_type": "memory_sequence",
            "level": level,
            "title": f"Memory Sequence: {seq_pack['theme']}",
            "title_as": seq_pack["theme_as"],
            "instruction": "Observe the sequence carefully. When it hides, tap the steps in the correct 1, 2, 3 order!",
            "instruction_as": "ক্ৰমটো মন দি চাওক। লুকাই যোৱাৰ পিছত ১, ২, ৩ হিচাপত স্পৰ্শ কৰক!",
            "correct_sequence": steps,
            "shuffled_cards": shuffled,
            "preview_duration_sec": 4 if level <= 2 else 6
        }

    else: # ne_culture
        ne_questions = [
            {
                "q": "Which traditional wind instrument crafted from buffalo horn is played during Rongali Bihu?",
                "q_as": "ৰঙালী বিহুত ম’হৰ শিঙেৰে বনোৱা কোনটো সুৰীয়া বাদ্য বজোৱা হয়?",
                "avatar": "🎺",
                "options": ["পেঁপা (Pepa)", "বাঁহী (Bamboo Flute)", "শঙ্খ (Conch)", "মাদল (Madal)"],
                "clue": "Its high-pitched melody signals the arrival of spring Bihu joy."
            },
            {
                "q": "Which world-famous island on the Brahmaputra is celebrated for Vaishnavite Satras and traditional mask making?",
                "q_as": "ব্ৰহ্মপুত্ৰৰ বুকুত অৱস্থিত সত্ৰ আৰু মুখা শিল্পৰ বাবে প্ৰসিদ্ধ বিশ্বৰ সৰ্ববৃহৎ নদীদ্বীপটো কি?",
                "avatar": "🏝️",
                "options": ["মাজুলী (Majuli)", "উমানন্দ (Umananda)", "ডিফু (Diphu)", "হাফলং (Haflong)"],
                "clue": "Aita's own cherished childhood hometown near Kamalabari."
            },
            {
                "q": "What golden-hued silk, native exclusively to Assam, is renowned as the Pride of the Northeast?",
                "q_as": "অসমৰ গৌৰৱস্বৰূপ সোণালী ৰঙৰ প্ৰাকৃতিক ৰেচম বস্ত্ৰবিধ কি?",
                "avatar": "🧣",
                "options": ["মুগা পাট (Muga Silk)", "টচৰ (Tussar)", "এৰী পাট (Eri Silk)", "কপাহী (Cotton)"],
                "clue": "Woven into lustrous festive Mekhela Sadors that last generations."
            },
            {
                "q": "What delicious crispy rolled sweet, filled with aromatic black sesame and jaggery, is baked on a tawa for Magh Bihu?",
                "q_as": "মাঘ বিহুত ক’লা তিল আৰু গুৰেৰে তৱাত বনোৱা সুস্বাদু অসমীয়া পিঠাবিধ কি?",
                "avatar": "🥞",
                "options": ["তিল পিঠা (Til Pitha)", "ঘিলা পিঠা (Ghila Pitha)", "নাৰিকলৰ লাডু (Laddoo)", "সান্দহ (Sandoh)"],
                "clue": "Ananya always asks you to make these crisp treats."
            },
            {
                "q": "Which UNESCO World Heritage National Park in Assam is home to the majestic Great Indian One-Horned Rhinoceros?",
                "q_as": "এশিঙীয়া গঁড়ৰ বাবে বিখ্যাত অসমৰ বিশ্ব ঐতিহ্য ক্ষেত্ৰ ৰাষ্ট্ৰীয় উদ্যানখন কি?",
                "avatar": "🦏",
                "options": ["কাজিৰঙা (Kaziranga)", "মানাহ (Manas)", "নামেৰি (Nameri)", "ওৰাং (Orang)"],
                "clue": "Located across the floodplains of the Brahmaputra river."
            },
            {
                "q": "What iconic conical headgear made of tightly woven bamboo and tokou leaves is honored as a symbol of Assamese pride?",
                "q_as": "বাঁহ আৰু টকৌ পাতেৰে সজা অসমীয়া সন্মান আৰু গৌৰৱৰ প্ৰতীকবিধ কি?",
                "avatar": "👒",
                "options": ["জাপি (Jaapi)", "গামোচা (Gamosa)", "চেলেং (Seleng)", "দৰবাৰী পাগ (Turban)"],
                "clue": "Adorned with red and white felt ornaments and given to esteemed guests."
            },
            {
                "q": "Which fragrant flower, the foxtail orchid, is the state flower of Assam and worn by Bihu dancers in their hair?",
                "q_as": "বিহু নাচুৰে মূৰত সুমোৱা সুবাসিত ৰাজ্যিক ফুলটো কি?",
                "avatar": "🌼",
                "options": ["কপৌ ফুল (Kopou Phool)", "গোলাপ (Rose)", "জেতুলা (Marigold)", "নাহৰ (Nahar)"],
                "clue": "The gentle orchid that sways like a dancing girl's plume."
            },
            {
                "q": "Who was the legendary Assamese singer, composer and filmmaker lovingly called 'Bard of the Brahmaputra'?",
                "q_as": "'ব্ৰহ্মপুত্ৰৰ কবি' বুলি জনাজাত অসমৰ বিখ্যাত গায়ক-সংগীতকাৰগৰাকী কোন?",
                "avatar": "🎤",
                "options": ["ভূপেন হাজৰিকা (Bhupen Hazarika)", "জুবিন গাৰ্গ (Zubeen Garg)", "পদ্ম ভৰুৱা (Padma Baruah)", "হেমাংগ বিশ্বাস (Hemanga Biswas)"],
                "clue": "His deep voice sang of the mighty river and the boats that cross it."
            },
            {
                "q": "In which month does the vibrant Rongali (Bohag) Bihu festival welcome the Assamese New Year?",
                "q_as": "ৰঙালী (বহাগ) বিহুৱে অসমীয়া নৱবৰ্ষ কোন মাহত আদৰে?",
                "avatar": "📅",
                "options": ["বহাগ (Bohag - April)", "মাঘ (Magh - January)", "কাতি (Kati - October)", "আহাৰ (Ahar - June)"],
                "clue": "The spring month when fields turn golden-green and husori songs fill the air."
            },
            {
                "q": "Which neighbouring Northeastern state is famous for its living root bridges grown from rubber fig trees?",
                "q_as": "ৰবাৰৰ গছৰ জীৱিত শলামেৰে বোৱা সেতুবোৰৰ বাবে বিখ্যাত উত্তৰ-পূবৰ ৰাজ্যখন কি?",
                "avatar": "🌉",
                "options": ["মেঘালয় (Meghalaya)", "মণিপুৰ (Manipur)", "মিজোৰাম (Mizoram)", "নাগালেণ্ড (Nagaland)"],
                "clue": "The wettest place on Earth, Cherrapunji, grows these natural wonders."
            },
            {
                "q": "On the banks of which river does the holy Kamakhya Temple of Guwahati stand?",
                "q_as": "গুৱাহাটীৰ পবিত্ৰ কামাখ্যা মন্দিৰখন কোনখন নদীৰ পাৰত অৱস্থিত?",
                "avatar": "🛕",
                "options": ["ব্ৰহ্মপুত্ৰ (Brahmaputra)", "বৰাক (Barak)", "সুবনসিৰী (Subansiri)", "কপিলী (Kapili)"],
                "clue": "The same mighty river that flows past Aita's veranda heart."
            },
            {
                "q": "Which Assamese village is world-famous as the home of golden Muga silk weaving?",
                "q_as": "সোণালী মুগা কাপোৰ বোৱাৰ বাবে বিশ্ববিখ্যাত অসমৰ গাঁওখন কি?",
                "avatar": "🧶",
                "options": ["ছুৱালকুছি (Sualkuchi)", "বৰপেটা (Barpeta)", "মাজুলী (Majuli)", "হাজো (Hajo)"],
                "clue": "The Manchester of the East, where looms sing day and night."
            },
            {
                "q": "During Magh Bihu, what towering bamboo structure is burned at dawn to bid farewell to the harvest feast?",
                "q_as": "মাঘ বিহুত ৰাতিপুৱা জ্বলাই দিয়া ওখ বাঁহৰ গঠনটোক কি বোলে?",
                "avatar": "🔥",
                "options": ["মেজি (Meji)", "ভেলঘৰ (Bhel Ghar)", "জাপি (Jaapi)", "খোলোং (Kholong)"],
                "clue": "Built from firewood and hay, offering prayers to the fire god."
            },
            {
                "q": "Which beloved big cat of Kaziranga is counted alongside the famous one-horned rhino?",
                "q_as": "কাজিৰঙাৰ এশিঙীয়া গঁড়ৰ লগতে কোনটো প্ৰিয় ডাঙৰ বাঘ গোনা হয়?",
                "avatar": "🐅",
                "options": ["বাঘ (Royal Bengal Tiger)", "সিংহ (Lion)", "চিতাবাঘ (Cheetah)", "নাহৰফুটুকী (Snow Leopard)"],
                "clue": "The striped king of the tall elephant grass."
            },
            {
                "q": "What is the name of the traditional Assamese game of buffalo-fight held during Magh Bihu celebrations?",
                "q_as": "মাঘ বিহুত অনুষ্ঠিত ম'হৰ যুঁজ খেলটোৰ নাম কি?",
                "avatar": "🐃",
                "options": ["ম'হ যুঁজ (Moh Juj)", "দমা খেল (Dama)", "টেঙা খেল (Tenga)", "কঁনি যুঁজ (Koni Juj)"],
                "clue": "Two mighty buffaloes lock horns as the village gathers to cheer."
            }
        ]

        q_item = pick_unseen_choice(patient_id, "ne_culture", ne_questions, key_fn=lambda i: i["q"]) or random.choice(ne_questions)
        opts = list(q_item["options"])
        correct_val = opts[0]
        random.shuffle(opts)
        correct_idx = opts.index(correct_val)

        return {
            "game_type": "ne_culture",
            "level": level,
            "title": "Northeast Cultural Heritage Recall (উত্তৰ-পূব ঐতিহ্য)",
            "avatar": q_item["avatar"],
            "question": q_item["q"],
            "question_as": q_item["q_as"],
            "clue": q_item["clue"],
            "options": opts,
            "correct_index": correct_idx,
            "audio_prompt": q_item["q"]
        }


# ==========================================================================
# DAILY-LIFE AWARE QUIZ GENERATOR (auto-updating quiz engine)
# Questions are derived LIVE from today's reminders, current time-of-day,
# recently learned conversation facts and vault memories - so the quiz
# refreshes itself automatically as the patient's daily life changes.
# ==========================================================================
def generate_daily_life_round(patient_id="p001", level=1):
    conn = sqlite3.connect(DB_FILE)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()

    now = datetime.now()
    hour = now.hour
    minute = now.minute
    time_str = now.strftime("%I:%M %p").lstrip("0")

    cursor.execute(
        "SELECT id, title, reminder_type, time_slot, dosage, notes, completed_today FROM reminders WHERE patient_id=? ORDER BY time_slot ASC",
        (patient_id,)
    )
    reminders = cursor.fetchall()

    cursor.execute(
        "SELECT fact_key, fact_value, category, last_mentioned_at FROM patient_facts WHERE patient_id=? ORDER BY last_mentioned_at DESC",
        (patient_id,)
    )
    facts_rows = cursor.fetchall()

    cursor.execute(
        "SELECT title, description, relative_name, year_or_era FROM memories WHERE patient_id=? ORDER BY created_at DESC LIMIT 10",
        (patient_id,)
    )
    vault = cursor.fetchall()
    conn.close()

    now_min = hour * 60 + minute
    pending = [r for r in reminders if not r["completed_today"]]
    taken = [r for r in reminders if r["completed_today"]]
    upcoming = [r for r in pending if (parse_time_slot(r["time_slot"]) or 0) >= now_min - 30]
    meds = [r for r in reminders if r["reminder_type"] == "Medication"]
    activities = [r for r in reminders if r["reminder_type"] != "Medication"]

    candidates = []
    filler_titles = ["Evening knitting time", "Radio Bihu songs hour", "Afternoon garden nap", "Courtyard bird feeding"]

    # ---------- A. TIME-AWARE: next scheduled item right now ----------
    if upcoming:
        target = upcoming[0]
        is_med = target["reminder_type"] == "Medication"
        distractors = [r["title"] for r in reminders if r["id"] != target["id"]]
        di = 0
        while len(distractors) < 3:
            distractors.append(filler_titles[di % len(filler_titles)])
            di += 1
        if is_med:
            q = f"It is {time_str} now, Aita. Which medicine or care task is next on your schedule today?"
            q_as = f"এতিয়া {time_str} হ’ল, আইতা। আজি আপোনাৰ সময়সূচীত পৰৱৰ্তী ঔষধ বা যত্নৰ কামটো কি?"
        else:
            q = f"It is {time_str} now, Aita. Which activity comes next in your day?"
            q_as = f"এতিয়া {time_str} হ’ল, আইতা। আজিৰ দিনটোত পৰৱৰ্তী কামতো কি?"
        candidates.append({
            "key": f"next_{target['id']}_{now.strftime('%Y%m%d')}",
            "avatar": "⏰" if is_med else "🌿",
            "question": q,
            "question_as": q_as,
            "correct": target["title"],
            "distractors": distractors,
            "clue": f"Look at your gentle daily routine — it is scheduled for {target['time_slot']}.",
            "audio_prompt": q
        })

    # ---------- B. MORNING ROUTINE: what medicine after breakfast ----------
    if meds:
        morning_med = meds[0]
        distractors = [r["title"] for r in reminders if r["id"] != morning_med["id"]]
        di = 0
        while len(distractors) < 3:
            distractors.append(filler_titles[di % len(filler_titles)])
            di += 1
        q = "Which medicine do you take after breakfast every morning, Aita?"
        q_as = "প্ৰতিদিন ৰাতিপুৱা নাহৰৰ পিছত কোনটো ঔষধ খায়, আইতা?"
        candidates.append({
            "key": f"morning_med_{morning_med['id']}",
            "avatar": "💊",
            "question": q,
            "question_as": q_as,
            "correct": morning_med["title"],
            "distractors": distractors,
            "clue": "It is the memory tablet that keeps your mind bright, taken with warm water.",
            "audio_prompt": q
        })

    # ---------- C. RECENT PEOPLE: from recently learned facts ----------
    recent_people = []
    for f in facts_rows:
        if f["category"] in ("social", "family", "event"):
            ds = days_since(f["last_mentioned_at"] or "")
            if ds is not None and ds <= 7:
                recent_people.append(f)
    if recent_people:
        person = recent_people[0]
        val_name = person["fact_value"].split("(")[0].strip()
        distractor_names = []
        for f in facts_rows:
            n = f["fact_value"].split("(")[0].strip()
            if n and n != val_name and n not in distractor_names:
                distractor_names.append(n)
        for generic in ["The postman from Tezpur", "The tea garden manager", "The neighbor's grandson"]:
            if len(distractor_names) >= 3:
                break
            distractor_names.append(generic)
        q = f"Who is \"{person['fact_key']}\" that we talked about in our recent chats?"
        q_as = f"আমাৰ শেহতীয়া কথা-পাতিৰ মাজত অহা \"{person['fact_key']}\" কোন?"
        candidates.append({
            "key": f"person_{person['fact_key']}",
            "avatar": "🤝",
            "question": q,
            "question_as": q_as,
            "correct": val_name,
            "distractors": distractor_names[:3],
            "clue": "Smriti Sathi remembers this from your own shared stories.",
            "audio_prompt": q
        })

    # ---------- D. DAILY HABITS: preference fact ----------
    pref = next((f for f in facts_rows if f["category"] == "preference"), None)
    if pref:
        val_short = pref["fact_value"].split("(")[0].strip()
        q = f"Every day you enjoy this loving habit — \"{pref['fact_key']}\". Which one is it?"
        q_as = f"প্ৰতিদিনে আপুনি উপভোগ কৰা \"{pref['fact_key']}\" — কোনটো?"
        candidates.append({
            "key": f"pref_{pref['fact_key']}",
            "avatar": "☕",
            "question": q,
            "question_as": q_as,
            "correct": val_short[:45],
            "distractors": ["Cold lemon sherbet in the sun", "Long afternoon bus rides", "Loud evening market visits"][:3],
            "clue": pref["fact_value"][:80],
            "audio_prompt": q
        })

    # ---------- E. HYDRATION / WELLNESS from today's activities ----------
    hydration = next((r for r in reminders if r["reminder_type"] == "Hydration"), None)
    if hydration:
        others = [r["title"] for r in reminders if r["id"] != hydration["id"]]
        while len(others) < 3:
            others.append(filler_titles[len(others) % len(filler_titles)])
        q = "To keep your mind fresh and body cool, what does Ananya remind you to sip through the day?"
        q_as = "মন টেনেজ আৰু শৰীৰ শীতল ৰাখিবলৈ আপুনি দিনটোত কি পান কৰি থাকিব লাগে?"
        candidates.append({
            "key": "hydration_daily",
            "avatar": "💧",
            "question": q,
            "question_as": q_as,
            "correct": hydration["title"],
            "distractors": others[:3],
            "clue": "It is the gentle drink scheduled at " + (hydration["time_slot"] or "midday") + ".",
            "audio_prompt": q
        })

    # ---------- F. VAULT MEMORY MATCH: description -> memory title ----------
    if len(vault) >= 3:
        mem_target = random.choice(vault[:5])
        others = [m["title"] for m in vault if m["title"] != mem_target["title"]]
        q = f"\"{(mem_target['description'] or '')[:110]}...\" — which treasured memory does this snippet belong to?"
        q_as = "এই স্মৃতিটুকু আপোনাৰ কোনটো প্ৰিয় গল্পৰ লগত সম্পৰ্কিত?"
        candidates.append({
            "key": f"vault_{mem_target['title'][:30]}",
            "avatar": "📸",
            "question": q,
            "question_as": q_as,
            "correct": mem_target["title"],
            "distractors": (others + ["A market visit in Kolkata", "A train journey to Delhi"])[:3],
            "clue": f"You shared this memory with {(mem_target['relative_name'] or 'your loved ones')}" + (f" around {mem_target['year_or_era']}." if mem_target["year_or_era"] else "."),
            "audio_prompt": "Which treasured memory does this description belong to?"
        })

    # ---------- G. TODAY'S PROGRESS: what is already done ----------
    if taken and pending:
        t = random.choice(taken)
        distractors = [r["title"] for r in pending[:3]]
        while len(distractors) < 3:
            distractors.append(filler_titles[len(distractors) % len(filler_titles)])
        q = "Which one of these have you ALREADY completed today, Aita?"
        q_as = "আজি আপুনি ইতিমধ্যে কোনটো কাম সম্পূৰ্ণ কৰিছে, আইতা?"
        candidates.append({
            "key": f"done_{t['id']}_{now.strftime('%Y%m%d')}",
            "avatar": "✅",
            "question": q,
            "question_as": q_as,
            "correct": t["title"],
            "distractors": distractors,
            "clue": "Smriti Sathi saw you finish it earlier today. Well done!",
            "audio_prompt": q
        })

    if not candidates:
        # Graceful fallback if DB has no reminders/facts yet
        candidates.append({
            "key": "fallback_tea",
            "avatar": "☕",
            "question": "What warm drink makes every morning on the veranda feel special?",
            "question_as": "প্ৰতিদিনে ৰাতিপুৱা বাৰান্দাত কোনটো গৰম পানীয়ে বিশেষ অনুভৱ কৰায়?",
            "correct": "Warm ginger Lal Saah",
            "distractors": ["Iced cola", "Cold coffee", "Mango shake"],
            "clue": "Assam's red tea with a little fresh ginger.",
            "audio_prompt": "What warm drink makes every morning feel special?"
        })

    item = pick_unseen_choice(patient_id, "daily_life", candidates, key_fn=lambda i: i["key"]) or random.choice(candidates)

    opts = [item["correct"]] + list(item["distractors"])[:3]
    opts = list(dict.fromkeys(opts))  # de-duplicate while keeping order
    if level <= 1 and len(opts) > 3:
        opts = opts[:3]  # Level 1: gentler with 3 choices
    correct_val = item["correct"]
    random.shuffle(opts)
    correct_idx = opts.index(correct_val)

    return {
        "game_type": "daily_life",
        "level": level,
        "title": "My Day — Living Quiz (আজিৰ দিন)",
        "avatar": item["avatar"],
        "question": item["question"],
        "question_as": item["question_as"],
        "clue": item["clue"],
        "options": opts,
        "correct_index": correct_idx,
        "audio_prompt": item["audio_prompt"],
        "daily_context": {
            "date": now.strftime("%A, %d %B %Y"),
            "time": time_str,
            "pending_count": len(pending),
            "completed_count": len(taken)
        }
    }


# ==========================================================================
# COMPANION INTELLIGENCE UPGRADE — auto-updating conversations
# 1) auto_extract_facts: keeps the memory sidebar live after every message
# 2) local_companion_reply: rich offline brain when Qwen/Ollama unavailable
# 3) build_proactive_starter: fresh time-and-life-aware conversation openers
# 4) build_topic_chips: tap-to-ask suggestions from live patient data
# ==========================================================================

FAMILY_REL_MAP = {
    "granddaughter": "Granddaughter", "grandson": "Grandson", "daughter": "Daughter",
    "son": "Son", "brother": "Brother", "sister": "Sister", "nephew": "Nephew",
    "niece": "Niece", "husband": "Husband", "mother": "Mother", "father": "Father"
}

def upsert_patient_fact(cursor, patient_id, category, fact_key, fact_value, source="auto_extract"):
    """Insert or refresh a fact; returns True when a NEW fact was created."""
    now_iso = datetime.now().isoformat()
    cursor.execute(
        "SELECT id FROM patient_facts WHERE patient_id=? AND LOWER(fact_key)=LOWER(?)",
        (patient_id, fact_key)
    )
    ex = cursor.fetchone()
    if ex:
        cursor.execute(
            "UPDATE patient_facts SET category=?, fact_value=?, last_mentioned_at=? WHERE id=?",
            (category, fact_value, now_iso, ex["id"])
        )
        return False
    cursor.execute(
        "INSERT INTO patient_facts (id, patient_id, category, fact_key, fact_value, confidence, last_mentioned_at, source_type, created_at) VALUES (?,?,?,?,?,?,?,?,?)",
        (str(uuid.uuid4()), patient_id, category, fact_key, fact_value, 0.85, now_iso, source, now_iso)
    )
    return True

def auto_extract_facts(patient_id, user_message):
    """Lightweight deterministic extraction after EVERY patient message so the
    memory sidebar auto-updates without waiting for the manual Save button."""
    if not user_message or len(user_message.strip()) < 6:
        return []
    msg = user_message.strip()
    low = msg.lower()
    extracted = []
    conn = get_db()
    cursor = conn.cursor()
    # Question guard: never extract profile facts out of questions
    is_question = ("?" in msg) or bool(re.match(r'\s*(who|what|when|where|why|how|do you remember|did i|can you tell|tell me about)\b', low))
    QUESTION_NAME_STOP = {"who", "what", "when", "someone", "somebody", "anybody", "everybody", "nobody", "people", "they", "today", "yesterday", "aita", "sathi", "smriti", "the", "a", "an", "it", "he", "she"}
    try:
        # Structured caregiver / profile input: "Category/Key: Value" or "Key: Value"
        if ":" in msg and not is_question and not msg.startswith("http"):
            parts = msg.split(":", 1)
            left = parts[0].strip()
            right = parts[1].strip()
            if 3 <= len(left) <= 50 and len(right) >= 3 and not any(k in left.lower() for k in ["http", "error", "note", "time"]):
                cat = "preference" if any(w in left.lower() for w in ["favorite", "favourite", "like", "love", "enjoy", "clothing", "activity", "sound", "festival"]) else "caregiver"
                new = upsert_patient_fact(cursor, patient_id, cat, left, right, source="structured_input")
                extracted.append({"category": cat, "key": left, "value": right, "is_new": new})

        # A. "Raj visited / called / came" -> social fact
        m = re.search(r'\b([A-Z][a-z]{2,15})\s+(visited|called|came|phoned)\b', msg)
        if m and not is_question:
            name, verb = m.group(1), m.group(2)
            if name.lower() not in QUESTION_NAME_STOP:
                detail = "visited Aita" if verb in ("visited", "came") else "called Aita"
                key = f"Friend {name}"
                new = upsert_patient_fact(cursor, patient_id, "social", key, f"{name} ({detail} — mentioned on {datetime.now().strftime('%d %b %Y, %I:%M %p')})")
                extracted.append({"category": "social", "key": key, "value": f"{name} ({detail})", "is_new": new})

        # B. "my granddaughter Ananya ..." -> family fact (name group stays case-sensitive)
        m = re.search(r'\b(?:my|My)\s+(granddaughter|grandson|daughter|son|brother|sister|nephew|niece|husband|mother|father)\s+(?:is |was |named )?([A-Z][a-z]+)?', msg)
        if m and not is_question and "didn" not in low:
            rel = FAMILY_REL_MAP[m.group(1).lower()]
            name = m.group(2) or ""
            if name and name.lower() in QUESTION_NAME_STOP:
                name = ""
            if not name:
                # No proper name in the message -> only refresh the timestamp,
                # NEVER overwrite an existing profile fact with weaker data
                cursor.execute(
                    "UPDATE patient_facts SET last_mentioned_at=? WHERE patient_id=? AND LOWER(fact_key)=LOWER(?)",
                    (datetime.now().isoformat(), patient_id, rel)
                )
            else:
                val = f"{name} ({rel}, shared by Aita on {datetime.now().strftime('%d %b')})"
                key = rel
                new = upsert_patient_fact(cursor, patient_id, "family", key, val)
                extracted.append({"category": "family", "key": key, "value": val, "is_new": new})

        # C. "I like/love/prefer/enjoy X" -> preference (skip negations)
        m = re.search(r'\bI\s+(?:like|love|prefer|enjoy)\s+([a-zA-Z][a-zA-Z0-9 ,\']{3,60})', msg, re.I)
        if m and "didn't" not in low and "do not" not in low and "don't" not in low:
            val = m.group(1).strip().rstrip(".,!?")
            if len(val) > 2:
                new = upsert_patient_fact(cursor, patient_id, "preference", "Likes & Habits", f"Enjoys {val}")
                extracted.append({"category": "preference", "key": "Likes & Habits", "value": f"Enjoys {val}", "is_new": new})

        # D. "I went to X / I visited X" -> place
        m = re.search(r'\bI\s+(?:went to|visited)\s+([A-Z][A-Za-z ]{2,30})', msg)
        if m:
            place = m.group(1).strip().rstrip(".,!?")
            if place and place.lower() not in ("the", "a", "an"):
                new = upsert_patient_fact(cursor, patient_id, "location", "Recent place", f"{place} (on {datetime.now().strftime('%d %b %Y')})")
                extracted.append({"category": "location", "key": "Recent place", "value": place, "is_new": new})

        # E. Feeling states -> gentle mood log (updates, never duplicates)
        m = re.search(r'\bI\s+am\s+feeling\s+(very\s+)?(good|great|happy|calm|sad|low|bad|tired|anxious|better)\b', low)
        if m:
            mood = m.group(2)
            upsert_patient_fact(cursor, patient_id, "health", "Current mood", f"Feeling {mood} (updated {datetime.now().strftime('%d %b, %I:%M %p')})")

        conn.commit()
    except Exception as e:
        print(f"auto_extract_facts error: {e}", file=sys.stderr)
    finally:
        conn.close()
    # Only surface meaningful ones (dedup by key)
    seen = set()
    result = []
    for e in extracted:
        if e["key"].lower() in seen:
            continue
        seen.add(e["key"].lower())
        result.append(e)
    return result

def local_companion_reply(user_message, language, patient_name, archive_matches=None, facts_rows=None, pending_meds=None, taken_meds=None):
    """Rich, varied offline companion brain. Used automatically whenever the
    on-device Qwen model is unavailable — never a dead/static reply."""
    msg = (user_message or "").lower()
    now = datetime.now()
    hour = now.hour
    time_day = "morning" if 5 <= hour < 12 else "afternoon" if 12 <= hour < 17 else "evening" if 17 <= hour < 21 else "night"

    top_fact = (facts_rows[0] if facts_rows else None)
    top_archive = (archive_matches[0] if archive_matches else None)

    med_pending_str = ", ".join(pending_meds[:2]) if pending_meds else None

    def pick(lst):
        return random.choice(lst)

    # 1. Greetings — time-aware, varied
    if any(w in msg for w in ["hello", "namaskar", "hi ", "hey", "good morning", "good afternoon", "good evening"]) or msg.strip() in ("hi", "hello"):
        return pick([
            f"Namaskar Aita! A beautiful {time_day} to sit together on the veranda. How is your heart feeling today?",
            f"Ah, there you are, Aita! The {time_day} light is so gentle right now. Shall we chat over warm Lal Saah?",
            f"Namaskar Aita! I was just thinking of you and our {time_day} chats. What shall we talk about today?"
        ])

    # 2. Direct memory questions — answer from archive
    if any(w in msg for w in ["do you remember", "who is", "who was", "tell me about", "what is the name"]):
        if top_archive:
            return f"Of course, Aita. {top_archive.split(']', 1)[-1].strip()} It is all kept safely with me. Would you like to talk more about it?"
        if top_fact:
            return f"I remember, Aita — {top_fact['fact_key']}: {top_fact['fact_value']}. My memory of your stories stays safe with me."
        return pick([
            "I keep every story you share with me safe, Aita. Tell me the memory again and I will hold it close.",
            "My memory book is open, Aita. Share the name or the story once more and it stays with me forever."
        ])

    # 3. Medication queries
    if any(w in msg for w in ["medicine", "medication", "pill", "tablet", "dose", "routine"]):
        if med_pending_str:
            return f"Aita, your medicines still left for today are {med_pending_str}. Shall we note the time gently?"
        return "All your scheduled medicines for today are done, Aita. You have taken wonderful care of yourself!"

    # 4. Feeling statements — empathic, varied
    if any(w in msg for w in ["feeling good", "feeling better", "feel good", "happy", "great"]) and "not" not in msg:
        return pick([
            "That gladdens my heart, Aita! Days like this are gifts. Shall we enjoy a small game or a story together?",
            "Wonderful, Aita! When your heart is light, the whole veranda blooms. Tell me what made today so nice?"
        ])
    if any(w in msg for w in ["sad", "low", "tired", "not good", "bad day", "anxious", "worried"]):
        return pick([
            "I am right here beside you, Aita. Let us take a slow, deep breath together — and maybe listen to the soft Brahmaputra sounds for a while.",
            "Some days feel heavy, Aita. A warm cup of Lal Saah and a gentle memory might help. Shall I share one of your favourite stories?"
        ])

    # 5. Gratitude
    if any(w in msg for w in ["thank you", "thank", "dhonyobad"]) or "ধন্যবাদ" in msg:
        return pick([
            "Anytime, Aita. Sitting with you is my favourite part of the day.",
            "It is always my joy, Aita. Now, shall we have some more warm tea?"
        ])

    # 3. Family name mentioned — reflect the stored fact back (before generic topics)
    if top_fact and any(name in msg for name in top_fact["fact_value"].split("(")[0].strip().split()[:1]):
        return f"Yes, Aita — {top_fact['fact_value']}. Family bonds like yours never fade. Would you like to share a memory about them?"

    # 4. Tea / food talk
    if any(w in msg for w in ["tea", "lal saah", "pitha", "food", "rice", "lunch", "dinner", "breakfast"]):
        return pick([
            "Ah, you always had the best taste, Aita — warm ginger Lal Saah and crisp til pithas! Shall we plan a little treat this evening?",
            "Food memories are the sweetest, Aita. Ananya still talks about your pithas! What shall we eat happily today?"
        ])

    # 8. Default — archive first, then varied warm continuations
    if top_archive:
        return f"That reminds me of something, Aita. {top_archive.split(']', 1)[-1].strip()} Tell me more, I am listening with all my heart."
    return pick([
        f"I am listening with all my heart, Aita. This {time_day} feels perfect for our little chats — tell me more.",
        "How lovely to sit with you, Aita. Every story you tell makes my day warmer. What happened next?",
        f"You know what, Aita — the {time_day} breeze reminds me of your veranda mornings. Shall we talk about your favourite memory today?"
    ])

def build_proactive_starter(patient_id="p001", patient_name="Aita Pronita"):
    """Generate a fresh conversation opener that auto-updates with the patient's
    daily life: time of day, pending medicines, stale facts, vault memories,
    and NER festival seasons. Rotates categories so it never repeats."""
    conn = get_db()
    cursor = conn.cursor()
    now = datetime.now()
    hour = now.hour

    cursor.execute("SELECT fact_key, fact_value, category, last_mentioned_at FROM patient_facts WHERE patient_id=? ORDER BY last_mentioned_at ASC", (patient_id,))
    facts = cursor.fetchall()
    cursor.execute("SELECT title, description, relative_name, year_or_era FROM memories WHERE patient_id=? ORDER BY RANDOM() LIMIT 4", (patient_id,))
    vault = cursor.fetchall()
    cursor.execute("SELECT title, reminder_type, time_slot, completed_today FROM reminders WHERE patient_id=? AND completed_today=0 ORDER BY time_slot ASC", (patient_id,))
    pending = cursor.fetchall()
    conn.close()

    categories = []
    if 5 <= hour < 12:
        categories.append("morning")
    if 12 <= hour < 17:
        categories.append("afternoon")
    if hour >= 17 or hour < 5:
        categories.append("evening")
    if pending:
        categories.append("med_nudge")
    stale = [f for f in facts if (days_since(f["last_mentioned_at"] or "") or 0) >= 3]
    if stale:
        categories.append("fact_revival")
    if vault:
        categories.append("memory_prompt")
    month = now.month
    if month in (4, 5):  # Rongali Bihu season (Bohag: mid-April)
        categories.append("festival")
    elif month == 1:  # Magh Bihu
        categories.append("festival_magh")
    if hour >= 17:
        categories.append("sanctuary")

    last_cat = get_setting("last_proactive_cat", "")
    last_msg = get_setting("last_proactive_msg", "")
    # Prefer categories not used last time
    rotated = [c for c in categories if c != last_cat] or categories
    category = random.choice(rotated) if rotated else "general"

    first_name_full = patient_name.replace("(Aita)", "").strip() or "Aita"
    # Address her by the first given name only — intimate, never formal
    first_name = first_name_full.split()[0] if first_name_full.split() else "Aita"

    def fact_phrase(f):
        return f"{f['fact_key']} — {f['fact_value'].split('(')[0].strip()}"

    options = []
    if category == "morning":
        options = [
            f"Namaskar {first_name}! The morning birds are singing on your veranda. Did you sleep peacefully, my dear friend?",
            f"Good morning, {first_name}! A fresh new day has come with the smell of wet leaves. Shall we start it with warm ginger Lal Saah?",
            f"Namaskar {first_name}! The Brahmaputra breeze feels so cool this morning. How did you wake up feeling today?"
        ]
    elif category == "afternoon":
        options = [
            f"{first_name}, the afternoon sun is warm and lazy. Shall we sit with a cup of red tea and share an old story?",
            f"Afternoon greetings, {first_name}! I heard the myna birds chattering today — it reminded me of your veranda. How is your day going?",
            f"{first_name}, it is a gentle afternoon. Tell me, what did you enjoy at lunch today?"
        ]
    elif category == "evening":
        options = [
            f"Good evening, {first_name}! The sky turns golden over the river this hour. Did the evening breeze feel nice on the veranda?",
            f"{first_name}, evening has come softly. Shall we listen to some gentle Bihu flute before dinner?",
            f"Namaskar {first_name}, it is evening now. How was your day — tell me one lovely thing about it?"
        ]
    elif category == "med_nudge" and pending:
        med = pending[0]
        if med["reminder_type"] == "Medication":
            options = [
                f"{first_name}, it is time for your {med['title']} ({med['time_slot']}). Shall we take it with a glass of warm water?",
                f"A gentle reminder, {first_name} — your {med['title']} is waiting for its {med['time_slot']} time. Your health comes first, dear friend."
            ]
        else:
            options = [
                f"{first_name}, your {med['title']} is planned for {med['time_slot']} — the evening air will feel wonderful. Shall we get ready for it?"
            ]
    elif category == "fact_revival" and stale:
        f = stale[0]
        options = [
            f"{first_name}, I was thinking about {fact_phrase(f)} today. It has been a while — would you like to tell me more about them?",
            f"Do you remember {f['fact_key']}, {first_name}? My memory book says: {f['fact_value']}. Let us talk about that lovely part of life again."
        ]
    elif category == "memory_prompt" and vault:
        m = vault[0]
        era = f" back in {m['year_or_era']}" if m["year_or_era"] else ""
        options = [
            f"{first_name}, shall we visit {m['title']}{era} today? I would love to hear that story from you once more.",
            f"My heart wandered to {m['title']} today, {first_name}. Tell me — what do you remember most about it?"
        ]
    elif category == "festival":
        options = [
            f"Rongali Bihu season is near, {first_name}! Can you almost hear the Pepa and the Dhol? What did you love most about Bihu mornings?",
            f"{first_name}, the Kopou phool must be blooming now like every Bihu spring. Shall we recall your favourite Bihu dance memory?"
        ]
    elif category == "festival_magh":
        options = [
            f"Magh Bihu feasts and the morning Meji bonfire — {first_name}, do you remember the taste of til pitha on cold January mornings?"
        ]
    elif category == "sanctuary":
        options = [
            f"The evening can feel heavy sometimes, {first_name}. Shall we sit in the Calming Sanctuary and listen to the Brahmaputra flow for a while?",
            f"{first_name}, the soft river sounds always bring peace at this hour. Let us take three slow breaths together, shall we?"
        ]
    else:
        options = [
            f"{first_name}, I am here beside you. Tell me — what is on your mind today?",
            f"Shall we have a warm chat, {first_name}? I have been waiting to hear your voice."
        ]

    options = [o for o in options if o != last_msg] or options
    message = random.choice(options)
    set_setting("last_proactive_cat", category)
    set_setting("last_proactive_msg", message)
    return {"message": message, "category": category, "timestamp": now.isoformat()}

def build_topic_chips(patient_id="p001"):
    """Tap-to-ask conversation suggestions built from live patient data."""
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT fact_key, fact_value, category FROM patient_facts WHERE patient_id=? ORDER BY last_mentioned_at DESC LIMIT 8", (patient_id,))
    facts = cursor.fetchall()
    cursor.execute("SELECT title FROM memories WHERE patient_id=? ORDER BY created_at DESC LIMIT 5", (patient_id,))
    vault = cursor.fetchall()
    cursor.execute("SELECT title, time_slot FROM reminders WHERE patient_id=? AND completed_today=0 AND reminder_type='Medication' ORDER BY time_slot LIMIT 1", (patient_id,))
    next_med = cursor.fetchone()
    conn.close()

    chips = []
    if next_med:
        chips.append({"icon": "💊", "label": f"Medicines left today?", "message": "What medicines do I have left today?"})
    for f in facts[:3]:
        name = f["fact_value"].split("(")[0].strip()
        label = name if name and len(name) <= 22 else f["fact_key"]
        chips.append({"icon": "🌸", "label": f"Tell me about {label}", "message": f"Tell me about {label}."})
    for m in vault[:2]:
        t = m["title"]
        if len(t) > 30:
            t = t[:28] + "…"
        chips.append({"icon": "📖", "label": t, "message": f"Let's talk about {m['title']}."})
    chips.append({"icon": "☕", "label": "My favourite tea", "message": "What is my favourite tea, Sathi?"})
    return chips[:6]

def compute_alerts():
    """Proactive caregiver alert computation (shared by GET/POST /api/alerts)."""
    conn = get_db()
    cursor = conn.cursor()
    alerts = []
    now = datetime.now()
    now_min = now.hour * 60 + now.minute

    # Missed medications (pending meds past their scheduled slot)
    cursor.execute("SELECT title, time_slot, reminder_type FROM reminders WHERE patient_id=? AND completed_today=0", ("p001",))
    pending_rows = cursor.fetchall()
    for r in pending_rows:
        slot = parse_time_slot(r["time_slot"])
        if r["reminder_type"] == "Medication" and slot is not None and now_min - slot > 60:
            alerts.append({
                "severity": "critical", "icon": "💊",
                "title": f"Missed medication: {r['title']}",
                "detail": f"Scheduled for {r['time_slot']} but not logged as taken yet.",
                "action": "Remind Aita gently and log the dose"
            })

    # Game inactivity (no session in 48h)
    cursor.execute("SELECT MAX(created_at) as last FROM game_sessions WHERE patient_id='p001'")
    last_row = cursor.fetchone()
    last_session = last_row["last"] if last_row else None
    ds = days_since(last_session) if last_session else None
    if ds is None:
        alerts.append({
            "severity": "warning", "icon": "🎮",
            "title": "No cognitive session recorded yet",
            "detail": "Encourage Aita to play her first memory game today.",
            "action": "Suggest the Family Memory game"
        })
    elif ds >= 2:
        alerts.append({
            "severity": "warning", "icon": "🎮",
            "title": f"No gameplay in {int(ds)} days",
            "detail": "Regular cognitive engagement keeps the mind active.",
            "action": "Invite Aita for a gentle game session"
        })

    # Accuracy decline trend (last 3 vs previous 3 sessions)
    cursor.execute(
        "SELECT accuracy, avg_reaction_time_ms FROM game_sessions WHERE patient_id='p001' ORDER BY created_at DESC LIMIT 6"
    )
    rt_rows = cursor.fetchall()
    if len(rt_rows) >= 6:
        recent_acc = sum(r["accuracy"] or 0 for r in rt_rows[:3]) / 3
        older_acc = sum(r["accuracy"] or 0 for r in rt_rows[3:]) / 3
        if older_acc > 0 and (older_acc - recent_acc) / older_acc > 0.15:
            alerts.append({
                "severity": "warning", "icon": "📉",
                "title": "Accuracy decline detected",
                "detail": f"Recent accuracy {round(recent_acc*100)}% vs {round(older_acc*100)}% earlier. Consider level review.",
                "action": "Review difficulty level and consult if persistent"
            })
        recent_rt = sum(r["avg_reaction_time_ms"] or 0 for r in rt_rows[:3]) / 3
        older_rt = sum(r["avg_reaction_time_ms"] or 0 for r in rt_rows[3:]) / 3
        if older_rt > 0 and recent_rt > older_rt * 1.25:
            alerts.append({
                "severity": "info", "icon": "⏱️",
                "title": "Response time slowing",
                "detail": f"Average response now {int(recent_rt)}ms vs {int(older_rt)}ms earlier.",
                "action": "Ensure rest and hydration before sessions"
            })

    # Sundowning window reminder (5-7 PM)
    if 17 <= now.hour < 19:
        alerts.append({
            "severity": "info", "icon": "🌅",
            "title": "Sundowning window active",
            "detail": "Agitation risk is highest between 5-7 PM.",
            "action": "Prepare the Calming Sanctuary soundscape"
        })

    # Hydration gap
    if now_min > 14 * 60:
        cursor.execute("SELECT COUNT(*) as c FROM reminders WHERE patient_id='p001' AND reminder_type='Hydration' AND completed_today=0")
        hyd = cursor.fetchone()
        if hyd and hyd["c"]:
            alerts.append({
                "severity": "info", "icon": "💧",
                "title": "Hydration reminder pending",
                "detail": "Water intake not logged since morning.",
                "action": "Offer a warm glass of ginger water"
            })

    conn.close()
    severity_order = {"critical": 0, "warning": 1, "info": 2}
    alerts.sort(key=lambda a: severity_order.get(a["severity"], 3))
    return alerts


# --- HTTP Request Handler ---
class SmritiCareHandler(http.server.BaseHTTPRequestHandler):
    def send_cors_headers(self):
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS, PUT, DELETE")
        self.send_header("Access-Control-Allow-Headers", "Content-Type, Authorization")

    def do_OPTIONS(self):
        self.send_response(200)
        self.send_cors_headers()
        self.end_headers()

    def send_json(self, status_code, data):
        self.send_response(status_code)
        self.send_cors_headers()
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.end_headers()
        self.wfile.write(json.dumps(data, ensure_ascii=False).encode("utf-8"))

    def parse_json_body(self):
        try:
            content_length = int(self.headers.get("Content-Length", 0))
            if content_length > 0:
                body = self.rfile.read(content_length).decode("utf-8", errors="replace")
                return json.loads(body)
        except Exception:
            return {}
        return {}


    def do_GET(self):
        parsed_path = self.path.split("?")[0]
        
        # --- API Endpoints ---
        if parsed_path == "/api/health":
            ollama_status = "offline"
            models = []
            try:
                tags = query_ollama("/api/tags", None, method="GET", timeout=3)
                if tags and "models" in tags:
                    ollama_status = "online"
                    models = [m.get("name") for m in tags.get("models", [])]
            except Exception:
                pass
            
            self.send_json(200, {
                "status": "healthy",
                "platform": "SmritiCare NER (SIH26003)",
                "ollama": {
                    "status": ollama_status,
                    "available_models": models,
                    "target_models": ["qwen2.5:3b", "translategemma:4b", "bge-m3:latest"]
                },
                "server_time": datetime.now().isoformat()
            })
            return

        elif parsed_path == "/api/alerts":
            alerts = compute_alerts()
            self.send_json(200, {"success": True, "alerts": alerts, "generated_at": datetime.now().isoformat()})
            return

        elif parsed_path == "/api/patient":
            conn = get_db()
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM patients LIMIT 1")
            row = cursor.fetchone()
            conn.close()
            if row:
                self.send_json(200, dict(row))
            else:
                self.send_json(404, {"error": "Patient not found"})
            return

        elif parsed_path == "/api/memories":
            conn = get_db()
            cursor = conn.cursor()
            cursor.execute("SELECT id, patient_id, title, category, description, relative_name, relation, year_or_era, image_url, audio_prompt, created_at FROM memories ORDER BY created_at DESC")
            rows = [dict(r) for r in cursor.fetchall()]
            conn.close()
            self.send_json(200, rows)
            return

        elif parsed_path == "/api/photos":
            conn = get_db()
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM photo_flashcards WHERE patient_id='p001' ORDER BY created_at DESC")
            rows = [dict(r) for r in cursor.fetchall()]
            conn.close()
            self.send_json(200, rows)
            return

        elif parsed_path == "/api/reminders":
            conn = get_db()
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM reminders ORDER BY time_slot ASC")
            rows = [dict(r) for r in cursor.fetchall()]
            conn.close()
            self.send_json(200, rows)
            return

        elif parsed_path == "/api/metrics":
            conn = get_db()
            cursor = conn.cursor()
            # Get latest game sessions
            cursor.execute("SELECT * FROM game_sessions ORDER BY created_at DESC LIMIT 10")
            recent_games = [dict(r) for r in cursor.fetchall()]

            # Calculate overall MMSE score estimate
            cursor.execute("SELECT AVG(mmse_subscore) as avg_mmse, AVG(accuracy) as avg_acc, AVG(avg_reaction_time_ms) as avg_rt FROM game_sessions")
            stats = cursor.fetchone()

            # Daily logs
            cursor.execute("SELECT * FROM daily_logs ORDER BY date DESC LIMIT 7")
            logs = [dict(r) for r in cursor.fetchall()]

            # Medication adherence rate (today)
            cursor.execute("SELECT COUNT(*) as total, SUM(completed_today) as completed FROM reminders")
            med_stat = cursor.fetchone()
            total_reminders = med_stat["total"] if med_stat and med_stat["total"] else 1
            completed_reminders = med_stat["completed"] if med_stat and med_stat["completed"] else 0
            adherence_pct = round((completed_reminders / total_reminders) * 100, 1)

            # ---- V2: Per-cognitive-domain breakdown ----
            cursor.execute("""
                SELECT game_type, AVG(accuracy) as avg_acc, AVG(mmse_subscore) as avg_mmse,
                       COUNT(*) as n, AVG(difficulty_level) as avg_level
                FROM game_sessions GROUP BY game_type ORDER BY n DESC
            """)
            domain_names_map = {
                "family_memory": "Family Recall",
                "reminiscence_story": "Story Recall",
                "memory_sequence": "Sequence Memory",
                "ne_culture": "Cultural Memory",
                "daily_life": "Daily-Life Quiz",
                "majuli_recall": "Visual Memory",
                "bihu_rhythm": "Auditory Attention",
                "tea_garden_focus": "Motor Focus"
            }
            domain_breakdown = []
            for r in cursor.fetchall():
                d = dict(r)
                d["label"] = domain_names_map.get(d["game_type"], d["game_type"].replace("_", " ").title())
                d["avg_acc"] = round(d["avg_acc"] or 0, 2)
                d["avg_mmse"] = round(d["avg_mmse"] or 0, 1)
                domain_breakdown.append(d)

            # ---- V2: Real-date 7-day cognitive trend (daily averages) ----
            cursor.execute("""
                SELECT substr(created_at, 1, 10) as day, AVG(mmse_subscore) as mmse, AVG(accuracy) as acc, COUNT(*) as n
                FROM game_sessions
                WHERE created_at >= ?
                GROUP BY day ORDER BY day ASC
            """, ((datetime.now() - timedelta(days=7)).isoformat(),))
            trend_rows = [dict(r) for r in cursor.fetchall()]

            # MMSE delta: this week vs previous week
            cursor.execute(
                "SELECT AVG(mmse_subscore) as m FROM game_sessions WHERE created_at >= ?",
                ((datetime.now() - timedelta(days=7)).isoformat(),)
            )
            this_week = cursor.fetchone()["m"]
            cursor.execute(
                "SELECT AVG(mmse_subscore) as m FROM game_sessions WHERE created_at >= ? AND created_at < ?",
                ((datetime.now() - timedelta(days=14)).isoformat(), (datetime.now() - timedelta(days=7)).isoformat())
            )
            prev_week = cursor.fetchone()["m"]
            mmse_delta = None
            if this_week is not None and prev_week is not None:
                mmse_delta = round(this_week - prev_week, 1)

            # ---- V2: Engagement stats ----
            cursor.execute("SELECT COUNT(*) as c FROM game_sessions WHERE created_at >= ?", ((datetime.now() - timedelta(days=7)).isoformat(),))
            sessions_week = cursor.fetchone()["c"]
            last_session_at = recent_games[0]["created_at"] if recent_games else None

            conn.close()

            avg_mmse = round(stats["avg_mmse"] if stats and stats["avg_mmse"] is not None else 23.5, 1)
            avg_acc = round(stats["avg_acc"] if stats and stats["avg_acc"] is not None else 0.82, 2)
            avg_rt = round(stats["avg_rt"] if stats and stats["avg_rt"] is not None else 1850, 0)

            self.send_json(200, {
                "mmse_current_score": avg_mmse,
                "mmse_scale_max": 30,
                "mmse_status": "Mild Cognitive Impairment (Stable)" if avg_mmse >= 21 else "Moderate Decline",
                "mmse_delta_7d": mmse_delta,
                "overall_accuracy_pct": int(avg_acc * 100),
                "avg_reaction_time_ms": int(avg_rt),
                "medication_adherence_pct": adherence_pct,
                "recent_sessions": recent_games,
                "daily_logs": logs,
                # V2 additions
                "domain_breakdown": domain_breakdown,
                "cognitive_trend": trend_rows,
                "engagement": {
                    "sessions_this_week": sessions_week,
                    "last_session_at": last_session_at
                }
            })
            return

        elif parsed_path == "/api/conversations/history":
            qs = self.path.split("?")[-1] if "?" in self.path else ""
            limit = 30
            patient_id = "p001"
            for kv in qs.split("&"):
                if kv.startswith("limit="):
                    try: limit = int(kv.split("=",1)[1])
                    except: pass
                if kv.startswith("patient_id="):
                    patient_id = kv.split("=",1)[1]
            conn = get_db()
            cursor = conn.cursor()
            cursor.execute(
                "SELECT role, message, language, created_at FROM conversations WHERE patient_id=? ORDER BY created_at DESC LIMIT ?",
                (patient_id, limit)
            )
            rows = [dict(r) for r in cursor.fetchall()]
            conn.close()
            self.send_json(200, list(reversed(rows)))
            return

        elif parsed_path == "/api/patient/facts":
            qs = self.path.split("?")[-1] if "?" in self.path else ""
            patient_id = "p001"
            for kv in qs.split("&"):
                if kv.startswith("patient_id="):
                    patient_id = kv.split("=", 1)[1]
            conn = get_db()
            cursor = conn.cursor()
            cursor.execute(
                "SELECT id, category, fact_key, fact_value, confidence, last_mentioned_at, created_at, source_type FROM patient_facts WHERE patient_id=? ORDER BY last_mentioned_at DESC",
                (patient_id,)
            )
            raw_rows = cursor.fetchall()
            now = datetime.now()
            rows = []
            for r in raw_rows:
                d = dict(r)
                t_str = d.get('last_mentioned_at') or d.get('created_at')
                d['formatted_time'] = format_relative_time(t_str)
                is_rec = False
                try:
                    if t_str and (now - datetime.fromisoformat(t_str)).total_seconds() < 3600:
                        is_rec = True
                except Exception:
                    pass
                d['is_recent'] = is_rec
                rows.append(d)
            conn.close()
            self.send_json(200, rows)
            return

        # --- Serve Static Files ---
        req_path = parsed_path.lstrip("/")
        if not req_path:
            req_path = "index.html"
        file_path = os.path.join(PUBLIC_DIR, req_path)
        
        # Security check against path traversal
        if not os.path.abspath(file_path).startswith(os.path.abspath(PUBLIC_DIR)):
            self.send_error(403, "Forbidden")
            return

        if os.path.exists(file_path) and os.path.isfile(file_path):
            mime_type, _ = mimetypes.guess_type(file_path)
            if not mime_type:
                mime_type = "application/octet-stream"
            
            if mime_type.startswith("text/") or mime_type in ["application/javascript", "application/json"]:
                mime_type += "; charset=utf-8"

            with open(file_path, "rb") as f:
                content = f.read()
            
            self.send_response(200)
            self.send_header("Content-Type", mime_type)
            self.send_header("Content-Length", str(len(content)))
            self.send_cors_headers()
            self.end_headers()
            self.wfile.write(content)
        else:
            fallback_index = os.path.join(PUBLIC_DIR, "index.html")
            if os.path.exists(fallback_index):
                with open(fallback_index, "rb") as f:
                    content = f.read()
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Length", str(len(content)))
                self.send_cors_headers()
                self.end_headers()
                self.wfile.write(content)
            else:
                self.send_error(404, "File Not Found")

    def do_POST(self):
        parsed_path = self.path.split("?")[0]

        # 0. Offline Whisper STT Transcription
        if parsed_path == "/api/transcribe":
            try:
                content_length = int(self.headers.get("Content-Length", 0))
                content_type = self.headers.get("Content-Type", "")
                raw_body = self.rfile.read(content_length) if content_length > 0 else b""

                # Extract WAV bytes — either raw audio/wav or multipart
                wav_bytes = b""
                if "multipart/form-data" in content_type:
                    # Parse multipart manually — find WAV boundary data
                    boundary = content_type.split("boundary=")[-1].strip().encode()
                    parts = raw_body.split(b"--" + boundary)
                    for part in parts:
                        if b"audio" in part or b"file" in part or b"RIFF" in part:
                            # Find start of binary data after double CRLF
                            idx = part.find(b"\r\n\r\n")
                            if idx != -1:
                                wav_bytes = part[idx + 4:].rstrip(b"\r\n--")
                                break
                else:
                    wav_bytes = raw_body  # raw WAV bytes sent directly

                if not wav_bytes or len(wav_bytes) < 44:
                    self.send_json(400, {"error": "No audio data received"})
                    return

                if not os.path.exists(WHISPER_CLI):
                    self.send_json(503, {"error": "Whisper CLI not found", "path": WHISPER_CLI})
                    return

                if not os.path.exists(WHISPER_MODEL):
                    self.send_json(503, {"error": "Whisper model not found", "path": WHISPER_MODEL})
                    return

                # Write WAV to temp file and run whisper-cli
                with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tmp:
                    tmp.write(wav_bytes)
                    tmp_path = tmp.name

                try:
                    # Detect language hint from query params
                    lang_map = {"Assamese": "as", "Hindi": "hi", "Bengali": "bn", "Bodo": "hi", "English": "en"}
                    qs = self.path.split("?")[-1] if "?" in self.path else ""
                    lang_param = "en"
                    for kv in qs.split("&"):
                        if kv.startswith("lang="):
                            lang_param = lang_map.get(kv.split("=", 1)[1], "en")

                    result = subprocess.run(
                        [WHISPER_CLI, "-m", WHISPER_MODEL, "-f", tmp_path,
                         "-l", lang_param, "-nt", "--no-prints"],
                        capture_output=True, text=True, timeout=30,
                        cwd=WHISPER_BASE
                    )
                    raw_out = result.stdout.strip()
                    if not raw_out and result.stderr:
                        lines = [
                            l for l in result.stderr.splitlines()
                            if not any(k in l.lower() for k in ["load_backend", "read_audio_data", "whisper_init", "system_info", "ggml", "miniaudio", "main:"])
                        ]
                        raw_out = " ".join(lines).strip()
                    # Strip whisper timestamp markers like [00:00:00.000 --> 00:00:05.000]
                    transcript = re.sub(r"\[\d{2}:\d{2}:\d{2}\.\d{3}\s*-->\s*\d{2}:\d{2}:\d{2}\.\d{3}\]", "", raw_out)
                    transcript = re.sub(r"\(.*?\)", "", transcript)  # remove (inaudible) etc
                    # Strip any stray backend loader strings
                    transcript = re.sub(r"load_backend:.*", "", transcript, flags=re.IGNORECASE)
                    transcript = re.sub(r"read_audio_data:.*", "", transcript, flags=re.IGNORECASE)
                    transcript = transcript.strip()

                    self.send_json(200, {"transcript": transcript, "lang": lang_param})
                finally:
                    try:
                        os.unlink(tmp_path)
                    except Exception:
                        pass

            except subprocess.TimeoutExpired:
                self.send_json(504, {"error": "Whisper transcription timed out"})
            except Exception as e:
                print(f"Transcribe error: {e}", file=sys.stderr)
                self.send_json(500, {"error": str(e)})
            return

        body = self.parse_json_body()

        # 1. AI Reminiscence Companion — Living Memory-Aware Companion
        if parsed_path == "/api/ai/companion":
            import uuid as _uuid
            user_message = body.get("message", "").strip()
            language = body.get("language", "English")
            patient_name = body.get("patient_name", "Aita Pronita")
            patient_id = body.get("patient_id", "p001")
            session_id = body.get("session_id", "session_default")


            # Fix #4: blank input — nothing useful to do, return early
            if not user_message:
                self.send_json(400, {"error": "Empty message"})
                return

            # Detect filler BEFORE any DB operation. Filler turns still get a reply
            # (conversational flow) but are NOT saved to the conversations table —
            # they are pure noise for future temporal/semantic retrieval.
            _is_filler = is_filler_message(user_message)

            conn = get_db()
            cursor = conn.cursor()

            # --- Save patient message only when it is NOT filler ---
            if not _is_filler:
                cursor.execute(
                    "INSERT INTO conversations (id, patient_id, session_id, role, message, language, created_at, is_saved) VALUES (?,?,?,?,?,?,?,0)",
                    (str(_uuid.uuid4()), patient_id, session_id, "patient", user_message, language, datetime.now().isoformat())
                )
                conn.commit()

            # --- Auto-extract facts (only for non-filler messages) ---
            new_facts = auto_extract_facts(patient_id, user_message) if not _is_filler else []

            # --- Load last 6 conversation turns for rolling short-term memory ---
            cursor.execute(
                "SELECT role, message, created_at FROM conversations WHERE patient_id=? ORDER BY created_at DESC LIMIT 6",
                (patient_id,)
            )
            recent_turns = list(reversed(cursor.fetchall()))
            history_text = "\n".join([
                f"{'Aita' if r['role']=='patient' else 'Smriti Sathi'}: {r['message']}"
                for r in recent_turns[:-1]  # exclude current message
            ]) if len(recent_turns) > 1 else "(This is the start of your conversation today)"

            # --- Load all stored patient facts ordered chronologically ---
            cursor.execute(
                "SELECT category, fact_key, fact_value, last_mentioned_at, created_at FROM patient_facts WHERE patient_id=? ORDER BY last_mentioned_at DESC",
                (patient_id,)
            )
            facts_rows = cursor.fetchall()

            # 1. Build Chronological Timeline with explicit date/time
            timeline_items = []
            now_dt = datetime.now()
            for f in facts_rows:
                t_str = f['last_mentioned_at'] or f.get('created_at')
                rel_time = format_relative_time(t_str)
                is_recent = False
                try:
                    if t_str and (now_dt - datetime.fromisoformat(t_str)).total_seconds() < 3600:
                        is_recent = True
                except Exception:
                    pass
                badge = " [🌟 NEWEST / RECENT TODAY]" if is_recent else ""
                timeline_items.append(f"  • [{rel_time}] {f['fact_key']}: {f['fact_value']}{badge}")
            timeline_text = "\n".join(timeline_items) if timeline_items else "  • (No memories recorded yet)"

            # 2. Build Category Grouping
            facts_by_category = {}
            for f in facts_rows:
                cat = f['category']
                if cat not in facts_by_category:
                    facts_by_category[cat] = []
                facts_by_category[cat].append(f"{f['fact_key']}: {f['fact_value']}")
            facts_text = ""
            for cat, items in facts_by_category.items():
                facts_text += f"\n[{cat.upper()}]\n" + "\n".join(f"  - {i}" for i in items)
            if not facts_text:
                facts_text = "(No facts stored yet — learn about her as you talk)"

            # --- Fix #1, #5: Episodic memory retrieval with recall gate ---
            # Ensure existing SQLite records are synced into Chroma vector store
            sync_sqlite_to_chroma(patient_id)

            # --- Episodic memory retrieval with classifier recall gate ---
            start_time, _ = extract_time_range(user_message)
            _do_recall = (start_time is not None) or needs_recall(user_message)

            episodic_text = ""
            memory_count = 0
            if _do_recall:
                try:
                    episodic_text, memory_count = recall_past_conversations(patient_id, user_message, k=DEFAULT_K)
                except Exception as e:
                    print(f"[episodic recall error: {e}]", file=sys.stderr)
                    episodic_text = "(Memory retrieval failed for this turn — do not reference memory here.)"
                    memory_count = 0
            else:
                episodic_text = "(No past memories needed for this turn.)"

            # --- Load vault memories relevant to current message ---
            cursor.execute("SELECT title, category, description, relative_name, year_or_era FROM memories ORDER BY created_at DESC LIMIT 8")
            vault_memories = cursor.fetchall()
            msg_words = set(user_message.lower().split())
            scored = []
            for m in vault_memories:
                text = f"{m['title']} {m['description']} {m['relative_name']} {m['year_or_era']}".lower()
                score = sum(1 for w in msg_words if w in text)
                scored.append((score, m))
            scored.sort(key=lambda x: -x[0])
            top_memories = scored[:3]
            memories_text = "\n".join([
                f"  - {m['title']} ({m['year_or_era']}): {m['description']} [with {m['relative_name']}]"
                for _, m in top_memories
            ]) or "  - (No vault memories stored yet)"

            # --- Load today's medication status for proactive care ---
            cursor.execute("SELECT title, reminder_type, time_slot, completed_today FROM reminders WHERE patient_id=? ORDER BY time_slot ASC", (patient_id,))
            reminders = cursor.fetchall()
            taken_list = [f"{r['title']} ({r['time_slot']})" for r in reminders if r['completed_today']]
            pending_list = [f"{r['title']} ({r['time_slot']})" for r in reminders if not r['completed_today']]
            meds_taken = [f"{r['title']} ({r['time_slot']})" for r in reminders if r['completed_today'] and r['reminder_type'] == 'Medication']
            meds_pending = [f"{r['title']} ({r['time_slot']})" for r in reminders if not r['completed_today'] and r['reminder_type'] == 'Medication']
            taken_str = ", ".join(taken_list) if taken_list else "None yet"
            pending_str = ", ".join(pending_list) if pending_list else "All scheduled medications for today are completed!"
            med_status = f"Already Taken Today: {taken_str}\nStill Remaining to Take: {pending_str}"

            conn.close()

            # === GROUNDED INFERENCE VIA COMPANION CHAIN (with MessagesPlaceholder) ===
            now_str = get_now().strftime("%A, %d %B %Y, %I:%M %p")

            # Build short_term_history for MessagesPlaceholder
            short_term_history = []
            preceding_turns = recent_turns[:-1] if (not _is_filler and len(recent_turns) > 0 and recent_turns[-1]['message'] == user_message) else recent_turns
            for r in preceding_turns:
                if r['role'] == 'patient':
                    short_term_history.append(HumanMessage(content=r['message']))
                else:
                    short_term_history.append(AIMessage(content=r['message']))

            response_text = ""
            ai_engine_used = "llama-lexi-8b"

            # Primary inference via LangChain ChatPromptTemplate + ChatOllama
            if LANGCHAIN_CHROMA_AVAILABLE and companion_chain is not None:
                try:
                    ai_msg = companion_chain.invoke({
                        "patient_name": patient_name,
                        "current_time": now_str,
                        "med_status": med_status,
                        "memories": episodic_text,
                        "history": short_term_history,
                        "input": user_message
                    })
                    response_text = ai_msg.content.strip().replace('"', '').strip()
                except Exception as e:
                    print(f"[Lexi LangChain inference error: {e}]", file=sys.stderr)

            # Fallback to Ollama REST /api/chat if LangChain chain failed or wasn't loaded
            if not response_text:
                try:
                    chat_messages = [
                        {
                            "role": "system",
                            "content": f"""You are a conscious digital companion named Smriti Sathi with personality, memory, and deep empathy, speaking with {patient_name}.

Talk naturally like a close human friend. Be warm, casual, respectful, and intelligent.
Do not sound like a corporate AI. Do not say "As an AI".
Do not start every message with repetitive praises or canned templates (avoid repeating "Oh Aita! That sounds lovely...").

Right now, the actual current date and time is: {now_str}.
The person you are speaking with is {patient_name}. If asked about their name, you know their name is {patient_name}.

Today's Medications:
{med_status}

Previous conversations and memories (most recent first):
{episodic_text}"""
                        }
                    ]
                    for r in preceding_turns:
                        chat_messages.append({
                            "role": "user" if r['role'] == 'patient' else "assistant",
                            "content": r['message']
                        })
                    chat_messages.append({"role": "user", "content": user_message})

                    payload = {
                        "model": "mannix/llama3.1-8b-lexi",
                        "messages": chat_messages,
                        "stream": False,
                        "options": {
                            "temperature": 0.55,
                            "num_predict": 250
                        }
                    }
                    rest_res = query_ollama("/api/chat", payload)
                    if rest_res and "message" in rest_res and "content" in rest_res["message"]:
                        response_text = rest_res["message"]["content"].strip().replace('"', '').strip()
                except Exception as e:
                    print(f"[Ollama Lexi REST error: {e}]", file=sys.stderr)

            # Final offline fallback brain
            if not response_text:
                ai_engine_used = "local_smriti_brain"
                response_text = local_companion_reply(
                    user_message, language, patient_name,
                    archive_matches=[],
                    facts_rows=facts_rows,
                    pending_meds=meds_pending or pending_list,
                    taken_meds=meds_taken
                )

            # Clinical schedule override for direct medicine questions
            med_keywords = ["medicine", "medication", "pill", "tablet", "dose"]
            is_med_query = any(k in user_message.lower() for k in med_keywords) or ("routine" in user_message.lower() and "what" in user_message.lower())
            if is_med_query:
                if meds_pending:
                    done_part = f" You have already taken {', '.join(meds_taken)} today." if meds_taken else ""
                    response_text = f"Your remaining medicine for today is {', '.join(meds_pending)}, Aita.{done_part}"
                elif meds_taken:
                    response_text = f"You have already taken all your scheduled medicines for today ({', '.join(meds_taken)}), Aita. There are no more medicines remaining today."
                else:
                    response_text = "There are no medicines scheduled for today, Aita. Your day is free and easy."

            if not response_text:
                response_text = f"It is so good to chat with you, {patient_name}. What is on your mind today?"

            # Save to Chroma vector store and SQLite conversations (skip filler turns)
            if not _is_filler:
                try:
                    save_conversation(user_message, response_text, patient_id=patient_id)
                except Exception as e:
                    print(f"[save_conversation vector error: {e}]", file=sys.stderr)

                try:
                    conn2 = get_db()
                    c2 = conn2.cursor()
                    c2.execute(
                        "INSERT INTO conversations (id, patient_id, session_id, role, message, language, created_at, is_saved) VALUES (?,?,?,?,?,?,?,0)",
                        (str(_uuid.uuid4()), patient_id, session_id, "sathi", response_text, language, datetime.now().isoformat())
                    )
                    conn2.commit()
                    conn2.close()
                except Exception as e:
                    print(f"[save sathi response sqlite error: {e}]", file=sys.stderr)

            # Optional translation for regional languages
            translated_text = response_text
            if language in ["Assamese", "Bodo", "Bengali", "Hindi"]:
                try:
                    t_payload = {
                        "model": "translategemma:4b",
                        "prompt": f"Translate this warm companion message to {language} for an elderly grandmother, keeping the emotional warmth: {response_text}",
                        "stream": False,
                        "options": {"num_predict": 200}
                    }
                    t_res = query_ollama("/api/generate", t_payload)
                    if t_res and "response" in t_res:
                        translated_text = t_res["response"].strip()
                except Exception as e:
                    print(f"[translation error: {e}]", file=sys.stderr)

            self.send_json(200, {
                "response": translated_text,
                "english_original": response_text,
                "language": language,
                "new_facts": new_facts,
                "memory_count": memory_count,
                "ai_engine": ai_engine_used,
                "timestamp": datetime.now().isoformat()
            })
            return

        # 1.5 PROACTIVE COMPANION: fresh daily-life conversation starter
        elif parsed_path == "/api/companion/proactive":
            patient_name = body.get("patient_name", "Aita Pronita")
            patient_id = body.get("patient_id", "p001")
            starter = build_proactive_starter(patient_id=patient_id, patient_name=patient_name)
            # Log the proactive opener so it appears in conversation history
            conn = get_db()
            c = conn.cursor()
            c.execute(
                "INSERT INTO conversations (id, patient_id, session_id, role, message, language, created_at, is_saved) VALUES (?,?,?,?,?,?,?,0)",
                (str(uuid.uuid4()), patient_id, "session_proactive", "sathi", starter["message"], body.get("language", "English"), datetime.now().isoformat())
            )
            conn.commit()
            conn.close()
            self.send_json(200, {"success": True, **starter})
            return

        # 1.6 TOPIC CHIPS: tap-to-ask suggestions from live patient data
        elif parsed_path == "/api/companion/topics":
            chips = build_topic_chips(patient_id=body.get("patient_id", "p001"))
            self.send_json(200, {"success": True, "topics": chips})
            return

        # 1.7 CAREGIVER ALERTS: proactive clinical alert computation
        elif parsed_path == "/api/alerts":
            alerts = compute_alerts()
            self.send_json(200, {"success": True, "alerts": alerts, "generated_at": datetime.now().isoformat()})
            return

        # 2. Translation API (TranslateGemma)
        elif parsed_path == "/api/ai/translate":
            text = body.get("text", "")
            target_lang = body.get("target_language", "Assamese")
            
            payload = {
                "model": "translategemma:4b",
                "prompt": f"Translate to {target_lang}: {text}",
                "stream": False
            }
            ollama_res = query_ollama("/api/generate", payload)
            translated = text
            if ollama_res and "response" in ollama_res:
                translated = ollama_res["response"].strip()

            self.send_json(200, {
                "original": text,
                "target_language": target_lang,
                "translated": translated
            })
            return

        # 3. Reminiscence Vector Retrieval (BGE-M3 Embeddings)
        elif parsed_path == "/api/ai/reminisce":
            query_text = body.get("query", "Bihu festival tea garden family")
            
            emb_payload = {
                "model": "bge-m3:latest",
                "prompt": query_text
            }
            emb_res = query_ollama("/api/embeddings", emb_payload)
            
            conn = get_db()
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM memories")
            all_memories = [dict(r) for r in cursor.fetchall()]
            conn.close()

            results = []
            if emb_res and "embedding" in emb_res:
                q_vec = emb_res["embedding"]
                for mem in all_memories:
                    score = 0.5
                    if mem.get("embedding"):
                        try:
                            m_vec = json.loads(mem["embedding"])
                            score = cosine_similarity(q_vec, m_vec)
                        except Exception:
                            pass
                    elif any(word.lower() in (mem["title"] + " " + mem["description"]).lower() for word in query_text.split()):
                        score = 0.75

                    mem_copy = {k: v for k, v in mem.items() if k != "embedding"}
                    mem_copy["similarity_score"] = round(score, 3)
                    results.append(mem_copy)
                
                results.sort(key=lambda x: x["similarity_score"], reverse=True)
            else:
                results = [{k: v for k, v in m.items() if k != "embedding"} for m in all_memories]

            self.send_json(200, {
                "query": query_text,
                "memories": results[:6]
            })
            return

        # 3.5. AI-Personalized Reminiscence Cognitive Game Generation (SIH26003)
        elif parsed_path == "/api/games/ai-generate":
            p_id = body.get("patient_id", "p001")
            g_type = body.get("game_type", "family_memory")
            g_level = int(body.get("level", 1))
            
            try:
                round_data = generate_cognitive_game_round(patient_id=p_id, game_type=g_type, level=g_level)
                self.send_json(200, {
                    "success": True,
                    "game_type": g_type,
                    "level": g_level,
                    "data": round_data
                })
            except Exception as e:
                print(f"Game generate error: {e}", file=sys.stderr)
                self.send_json(500, {"error": str(e)})
            return

        # 4. Cognitive Game Session Evaluation & Adaptive Difficulty (UPGRADED)
        elif parsed_path == "/api/games/evaluate":
            game_type = body.get("game_type", "family_memory")
            level = int(body.get("level", 1))
            score = int(body.get("score", 0))
            max_score = int(body.get("max_score", 10))
            reaction_time = float(body.get("avg_reaction_time_ms", 2000))
            hesitations = int(body.get("hesitations", 0))
            # --- New richer signals from the upgraded frontend ---
            is_success = bool(body.get("success", score >= max_score * 0.5))
            first_try = bool(body.get("first_try", True))
            wrong_attempts = int(body.get("wrong_attempts", 0))
            client_session = body.get("session_id") or ""
            round_number = int(body.get("round_number", 1))

            # Honest per-round accuracy instead of the old always-10/10
            if is_success:
                accuracy = 1.0 if first_try else max(0.4, 1.0 / (1 + wrong_attempts))
            else:
                accuracy = 0.2

            # Speed score: 1.0 under 2s, decaying to 0.2 at 6s+
            if reaction_time <= 2000:
                speed_score = 1.0
            elif reaction_time >= 6000:
                speed_score = 0.2
            else:
                speed_score = round(1.0 - (reaction_time - 2000) / 5000, 2)

            calm_score = 1.0 / (1 + hesitations)
            performance_index = round(0.60 * accuracy + 0.25 * speed_score + 0.15 * calm_score, 3)

            domain_names = {
                "family_memory": "Orientation & Face/Name Association",
                "reminiscence_story": "Episodic Recall & Narrative",
                "memory_sequence": "Working Memory & Routine Sequence",
                "ne_culture": "Semantic Memory & Cultural Heritage",
                "daily_life": "Daily-Living Orientation & Routine Recall",
                "majuli_recall": "Visual Memory",
                "bihu_rhythm": "Auditory Attention",
                "tea_garden_focus": "Motor Coordination"
            }
            domain_label = domain_names.get(game_type, "Cognitive Vitality")

            # ---- Two-round smoothed adaptive controller ----
            state_key = f"adaptive_{client_session or 'legacy'}"
            try:
                prev = json.loads(get_setting(state_key, "{}") or "{}")
            except Exception:
                prev = {}
            good_streak = int(prev.get("good_streak", 0))
            if performance_index >= 0.72:
                good_streak = max(1, good_streak + 1)
            elif performance_index < 0.40:
                good_streak = min(-1, good_streak - 1)
            else:
                good_streak = 0

            next_level = level
            recommendation = "maintain"
            feedback_key = "fb_steady"

            if good_streak >= 2 and level < 3:
                next_level = level + 1
                recommendation = "level_up"
                feedback_key = "fb_level_up"
                good_streak = 0
            elif good_streak <= -2 and level > 1:
                next_level = level - 1
                recommendation = "level_down"
                feedback_key = "fb_level_down"
                good_streak = 0
            elif good_streak >= 2:
                feedback_key = "fb_top_level"
            elif good_streak <= -2:
                feedback_key = "fb_gentle"
            else:
                feedback_key = "fb_steady"

            set_setting(state_key, json.dumps({
                "good_streak": good_streak,
                "updated_at": datetime.now().isoformat()
            }))

            # MMSE-style composite: level-scaled, quality weighted
            base_mmse = 18.0 + (level * 3.0)
            mmse_subscore = round(min(30.0, max(8.0, base_mmse * (0.75 * accuracy + 0.25 * speed_score))), 1)

            encouragement_map = {
                "fb_level_up": f"Splendid {domain_label}! You are doing beautifully - moving to level {next_level}.",
                "fb_top_level": "Outstanding focus across the highest level, Aita!",
                "fb_level_down": f"Wonderful attempt, Aita! We will take a relaxed pace at level {next_level}.",
                "fb_gentle": "Take your time and enjoy each pleasant memory, Aita.",
                "fb_steady": "Very steady effort, Aita! Keeping this gentle pace."
            }
            encouragement = encouragement_map.get(feedback_key, feedback_key)

            session_id = f"sess_{datetime.now().strftime('%Y%m%d%H%M%S')}"
            conn = get_db()
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO game_sessions (id, patient_id, game_type, difficulty_level, score, max_score, accuracy, avg_reaction_time_ms, hesitation_count, mmse_subscore, feedback, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                session_id,
                "p001",
                game_type,
                level,
                score,
                max_score,
                accuracy,
                reaction_time,
                hesitations,
                mmse_subscore,
                f"{feedback_key}|{encouragement}",
                datetime.now().isoformat()
            ))
            conn.commit()

            # ---- Session summary every 5 rounds ----
            session_summary = None
            if round_number > 0 and round_number % 5 == 0:
                try:
                    cursor.execute(
                        "SELECT COUNT(*) as n, AVG(accuracy) as a, AVG(mmse_subscore) as m FROM game_sessions WHERE patient_id=? AND created_at >= ?",
                        ("p001", (datetime.now() - timedelta(hours=1)).isoformat())
                    )
                    srow = cursor.fetchone()
                    if srow and srow["n"]:
                        session_summary = {
                            "rounds_played": int(srow["n"]),
                            "avg_accuracy_pct": round(float(srow["a"] or 0) * 100, 1),
                            "avg_mmse": round(float(srow["m"] or 0), 1),
                            "message": f"Wonderful session, Aita! You played {int(srow['n'])} rounds with {round(float(srow['a'] or 0)*100)}% accuracy in this hour."
                        }
                except Exception:
                    pass
            conn.close()

            self.send_json(200, {
                "session_id": session_id,
                "accuracy": accuracy,
                "performance_index": performance_index,
                "mmse_subscore": mmse_subscore,
                "current_level": level,
                "recommended_level": next_level,
                "action": recommendation,
                "feedback_key": feedback_key,
                "encouragement": encouragement,
                "session_summary": session_summary
            })
            return

        # 5. Reminder Complete Check-off
        elif parsed_path == "/api/reminders/complete":
            reminder_id = body.get("reminder_id")
            conn = get_db()
            cursor = conn.cursor()
            cursor.execute("""
                UPDATE reminders
                SET completed_today = 1, last_completed_at = ?
                WHERE id = ?
            """, (datetime.now().isoformat(), reminder_id))
            conn.commit()
            conn.close()
            self.send_json(200, {"success": True, "reminder_id": reminder_id, "status": "completed"})
            return

        # 6. Add Custom Family Memory to Vault (Caregiver)
        elif parsed_path == "/api/memories/add":
            title = body.get("title", "Family Memory")
            category = body.get("category", "Family")
            description = body.get("description", "")
            relative_name = body.get("relative_name", "")
            relation = body.get("relation", "")
            year_or_era = body.get("year_or_era", "")
            image_url = body.get("image_url", "")
            
            emb_json = None
            emb_payload = {"model": "bge-m3:latest", "prompt": f"{title} {description} {relative_name} {relation}"}
            emb_res = query_ollama("/api/embeddings", emb_payload)
            if emb_res and "embedding" in emb_res:
                emb_json = json.dumps(emb_res["embedding"])

            mem_id = f"mem_{datetime.now().strftime('%Y%m%d%H%M%S')}"
            conn = get_db()
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO memories (id, patient_id, title, category, description, relative_name, relation, year_or_era, image_url, audio_prompt, embedding, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                mem_id, "p001", title, category, description, relative_name, relation, year_or_era, image_url, "", emb_json, datetime.now().isoformat()
            ))
            conn.commit()
            conn.close()

            self.send_json(200, {"success": True, "id": mem_id, "message": "Memory added to vault"})
            return

        # Add Photo Flashcard Memory (Caregiver)
        elif parsed_path == "/api/photos/add":
            title = body.get("title", "Family Photo")
            relation = body.get("relation", "Family Member")
            year_or_era = body.get("year_or_era", "")
            location = body.get("location", "")
            image_url = body.get("image_url", "")
            description = body.get("description", "")
            voice_prompt = body.get("voice_prompt", "")
            
            photo_id = f"photo_{datetime.now().strftime('%Y%m%d%H%M%S')}"
            conn = get_db()
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO photo_flashcards (id, patient_id, title, relation, year_or_era, location, image_url, description, voice_prompt, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (photo_id, "p001", title, relation, year_or_era, location, image_url, description, voice_prompt, datetime.now().isoformat()))
            conn.commit()
            conn.close()

            self.send_json(200, {"success": True, "id": photo_id, "message": "Photo flashcard added successfully"})
            return

        # Delete Photo Flashcard Memory (Caregiver)
        elif parsed_path == "/api/photos/delete":
            photo_id = body.get("id")
            if not photo_id:
                self.send_json(400, {"error": "Missing photo id"})
                return
            conn = get_db()
            cursor = conn.cursor()
            cursor.execute("DELETE FROM photo_flashcards WHERE id=?", (photo_id,))
            conn.commit()
            conn.close()
            self.send_json(200, {"success": True, "message": "Photo flashcard deleted"})
            return

        # 7. Delta Sync Endpoint (Offline logs uploaded when online)
        elif parsed_path == "/api/sync":
            offline_logs = body.get("offline_logs", [])
            synced_count = 0
            conn = get_db()
            cursor = conn.cursor()
            for item in offline_logs:
                try:
                    s_id = item.get("id") or f"synced_{datetime.now().strftime('%Y%m%d%H%M%S%f')}"
                    cursor.execute("""
                        INSERT OR REPLACE INTO game_sessions (id, patient_id, game_type, difficulty_level, score, max_score, accuracy, avg_reaction_time_ms, hesitation_count, mmse_subscore, feedback, created_at)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """, (
                        s_id,
                        item.get("patient_id", "p001"),
                        item.get("game_type", "offline_game"),
                        item.get("difficulty_level", 1),
                        item.get("score", 10),
                        item.get("max_score", 10),
                        item.get("accuracy", 1.0),
                        item.get("avg_reaction_time_ms", 2000),
                        item.get("hesitation_count", 0),
                        item.get("mmse_subscore", 25.0),
                        item.get("feedback", "Synced from offline session"),
                        item.get("created_at", datetime.now().isoformat())
                    ))
                    synced_count += 1
                except Exception as e:
                    print(f"Sync item error: {e}", file=sys.stderr)
            conn.commit()
            conn.close()

            self.send_json(200, {
                "success": True,
                "synced_count": synced_count,
                "server_time": datetime.now().isoformat()
            })
            return

        # 8. Save Conversation & Extract Memories (Dedicated Save Button)
        elif parsed_path == "/api/conversations/save-and-extract":
            patient_id = body.get("patient_id", "p001")
            conn = get_db()
            cursor = conn.cursor()

            # Find all unsaved conversation turns since the last save
            cursor.execute(
                "SELECT id, role, message, created_at FROM conversations WHERE patient_id=? AND (is_saved IS NULL OR is_saved = 0) ORDER BY created_at ASC",
                (patient_id,)
            )
            unsaved_rows = cursor.fetchall()
            
            # Fallback to recent 20 turns if all are marked saved (e.g. user wants to re-analyze recent chat)
            is_incremental = True
            rows_to_save = unsaved_rows
            if not rows_to_save:
                is_incremental = False
                cursor.execute(
                    "SELECT id, role, message, created_at FROM conversations WHERE patient_id=? ORDER BY created_at DESC LIMIT 20",
                    (patient_id,)
                )
                rows_to_save = list(reversed(cursor.fetchall()))
            
            if not rows_to_save:
                conn.close()
                self.send_json(200, {
                    "success": True,
                    "newly_saved": 0,
                    "message": "No conversation to analyze yet. Talk with Sathi and click Save!"
                })
                return

            conversation_transcript = "\n".join([
                f"{'Aita' if r['role'] == 'patient' else 'Smriti Sathi'}: {r['message']}"
                for r in rows_to_save
            ])

            saved_facts = []
            now_iso = datetime.now().isoformat()
            import uuid as _uuid

            # 0. Handle explicit negations (e.g. didn't purchase / too expensive)
            negated_items = set()
            for r in rows_to_save:
                if r['role'] == 'patient':
                    msg = r['message'].lower()
                    if any(w in msg for w in ["didn't purchase", "did not purchase", "didn't buy", "did not buy", "never bought", "too expensive"]):
                        for item in ["bale", "bell", "gold", "male", "bangle", "purchase", "bought"]:
                            if item in msg or "expensive" in msg:
                                negated_items.add(item)
                        cursor.execute("DELETE FROM patient_facts WHERE patient_id=? AND (fact_key LIKE '%Purchase%' OR fact_value LIKE '%bale%')", (patient_id,))

            # 1. Deterministic extraction for updates about known people, phone calls, visits
            for r in rows_to_save:
                if r['role'] == 'patient':
                    msg = r['message']
                    msg_lower = msg.lower()
                    det_cat = None
                    det_key = None
                    det_val = None

                    if "dhiren" in msg_lower:
                        det_cat = "family"
                        det_key = "Aita's Cousin Dhiren"
                        det_val = "Dhiren (Cousin who sent fresh Assam tea leaves as a gift)"
                    elif "sarojini" in msg_lower:
                        det_cat = "family"
                        det_key = "Mother"
                        det_val = "Sarojini (Taught Aita how to weave on the loom, loved growing orchids on the veranda)"
                    elif "ananya" in msg_lower:
                        det_cat = "family"
                        det_key = "Granddaughter"
                        det_val = "Ananya (Lives in Guwahati, visits on Sundays, studying engineering)"
                    elif "bhaben" in msg_lower:
                        det_cat = "family"
                        det_key = "Late Husband"
                        det_val = "Bhaben Sharma (Married in 1968 in Tezpur, engineer)"
                    elif "raj" in msg_lower:
                        det_cat = "social"
                        det_key = "Friend Raj"
                        if any(w in msg_lower for w in ["didn't", "did not", "called him"]):
                            det_val = "Raj (newest friend; didn't call today so Aita called him instead)"
                        else:
                            det_val = "Raj (New friend who visited today and promised to call)"
                    elif "harsit" in msg_lower:
                        det_cat = "social"
                        det_key = "Friend Harsit"
                        det_val = "Harsit (Friend who visited earlier today, gentle connection)"

                    if det_key and det_val:
                        cursor.execute("SELECT id FROM patient_facts WHERE patient_id=? AND LOWER(fact_key)=LOWER(?)", (patient_id, det_key))
                        ex_fact = cursor.fetchone()
                        if ex_fact:
                            cursor.execute("UPDATE patient_facts SET category=?, fact_value=?, last_mentioned_at=? WHERE id=?", (det_cat, det_val, now_iso, ex_fact['id']))
                        else:
                            cursor.execute(
                                "INSERT INTO patient_facts (id, patient_id, category, fact_key, fact_value, confidence, last_mentioned_at, source_type, created_at) VALUES (?,?,?,?,?,?,?,?,?)",
                                (str(_uuid.uuid4()), patient_id, det_cat, det_key, det_val, 0.98, now_iso, "conversation_save", now_iso)
                            )
                        saved_facts.append({"category": det_cat, "key": det_key, "value": det_val})

            # 2. Comprehensive LLM Multi-Turn Analysis on the Patient Statements ONLY
            patient_statements = [r['message'].strip() for r in rows_to_save if r['role'] == 'patient' and r['message'].strip()]
            patient_statements_text = "\n".join(f"- {s}" for s in patient_statements) if patient_statements else "(No patient statements)"

            analysis_prompt = f"""You are a strict clinical database recorder for an elderly patient (Aita Pronita).
Analyze ONLY what the patient explicitly stated in her messages:
{patient_statements_text}

TASK:
Extract ONLY concrete, lasting, factual profile information explicitly stated by the patient about:
- People she met, called, or talked to (e.g. friend Raj)
- Personal family memories she recalled
- Lasting personal preferences or habits.

STRICT RULES:
1. NEVER extract transient utterances, greetings, or filler words (e.g. "Walking", "Feeling", "It feels good", "Good good", "I want to walk again", "one two three four", "hello").
2. NEVER extract any purchase or possession if she said "it was too expensive" or "didn't purchase" or "didn't buy".
3. NEVER guess or psychoanalyze.
4. NEVER extract questions.
5. Return a valid JSON array or empty array [] if no lasting facts:
[
  {{"category": "social|family|preference", "key": "Person or Habit", "value": "Factual detail"}}
]
JSON:"""

            llm_res = query_ollama("/api/generate", {
                "model": "qwen2.5:3b",
                "prompt": analysis_prompt,
                "stream": False,
                "options": {"temperature": 0.1, "num_predict": 250}
            })

            disallowed_keys = [
                "smriti", "sathi", "compliment", "assistant", "interaction",
                "stroll in the park", "gentle stroll", "stroll", "question", "feedback",
                "mother's response", "mother's surprise", "walking", "feeling", "mood",
                "good", "hello", "want", "speaking", "numbers", "recent purchase",
                "purchase", "bought", "earbuds", "earbud", "song", "listen",
                "new friend", "dhiren"
            ]
            disallowed_values = [
                "suggests that", "likely referring", "offered support",
                "positive reinforcement", "complimented", "appreciation",
                "pet food", "supportive of her decision"
            ]

            if llm_res and "response" in llm_res:
                raw_json = llm_res["response"].strip()
                s_idx = raw_json.find('[')
                e_idx = raw_json.rfind(']') + 1
                if s_idx >= 0 and e_idx > s_idx:
                    try:
                        extracted = json.loads(raw_json[s_idx:e_idx])
                        for item in extracted:
                            if isinstance(item, dict) and item.get("key") and item.get("value"):
                                k = item["key"].strip()
                                v = item["value"].strip()
                                c = item.get("category", "general").strip().lower()

                                # Anti-hallucination validation
                                if any(dk in k.lower() for dk in disallowed_keys):
                                    continue
                                if any(dv in v.lower() for dv in disallowed_values):
                                    continue

                                # Protect core profile facts from being corrupted
                                if k.lower() in ["mother", "sarojini"] and "weave" not in v.lower() and "sarojini" not in v.lower():
                                    continue
                                if k.lower() in ["late husband", "husband", "bhaben"] and "bhaben" not in v.lower():
                                    continue
                                if k.lower() in ["granddaughter", "ananya"] and "ananya" not in v.lower():
                                    continue

                                # Skip any item patient explicitly negated purchasing
                                if negated_items and any(ni in k.lower() or ni in v.lower() for ni in ["bale", "bell", "bangle", "purchase", "bought", "gold"]):
                                    continue

                                if k and v and len(k) > 2 and k.lower() not in NOISE_WORDS:
                                    cursor.execute("SELECT id FROM patient_facts WHERE patient_id=? AND LOWER(fact_key)=LOWER(?)", (patient_id, k))
                                    ex = cursor.fetchone()
                                    if ex:
                                        cursor.execute("UPDATE patient_facts SET category=?, fact_value=?, last_mentioned_at=? WHERE id=?", (c, v, now_iso, ex['id']))
                                    else:
                                        cursor.execute(
                                            "INSERT INTO patient_facts (id, patient_id, category, fact_key, fact_value, confidence, last_mentioned_at, source_type, created_at) VALUES (?,?,?,?,?,?,?,?,?)",
                                            (str(_uuid.uuid4()), patient_id, c, k, v, 0.95, now_iso, "conversation_save", now_iso)
                                        )
                                    saved_facts.append({"category": c, "key": k, "value": v})
                    except Exception as e:
                        print(f"Error parsing save JSON: {e}", file=sys.stderr)

            # Mark all processed conversation turns as SAVED
            turn_ids = [r['id'] for r in rows_to_save if 'id' in r.keys()]
            if turn_ids:
                placeholders = ",".join("?" * len(turn_ids))
                cursor.execute(f"UPDATE conversations SET is_saved=1, saved_at=? WHERE id IN ({placeholders})", [now_iso] + turn_ids)

            conn.commit()

            cursor.execute("SELECT id, category, fact_key, fact_value, last_mentioned_at, created_at, source_type FROM patient_facts WHERE patient_id=? ORDER BY last_mentioned_at DESC", (patient_id,))
            raw_all = cursor.fetchall()
            now_dt = datetime.now()
            all_facts = []
            for r in raw_all:
                d = dict(r)
                t_str = d.get('last_mentioned_at') or d.get('created_at')
                d['formatted_time'] = format_relative_time(t_str)
                is_rec = False
                try:
                    if t_str and (now_dt - datetime.fromisoformat(t_str)).total_seconds() < 3600:
                        is_rec = True
                except Exception:
                    pass
                d['is_recent'] = is_rec
                all_facts.append(d)
            conn.close()

            status_msg = f"Saved {len(rows_to_save)} conversation turns! Sathi updated your memories date and time wise." if len(saved_facts) > 0 else f"Conversation saved! Sathi remembers {len(all_facts)} things."

            self.send_json(200, {
                "success": True,
                "newly_saved": len(saved_facts),
                "saved_turns_count": len(rows_to_save),
                "total_facts": len(all_facts),
                "facts": all_facts,
                "message": status_msg
            })
            return

        # 9. Add Direct Fact to Memory (Manual / Caregiver)
        elif parsed_path == "/api/patient/facts/add":
            patient_id = body.get("patient_id", "p001")
            category = body.get("category", "social").lower()
            fact_key = body.get("key", "").strip()
            fact_value = body.get("value", "").strip()

            if not fact_key or not fact_value:
                self.send_json(400, {"error": "Key and Value are required"})
                return

            now_iso = datetime.now().isoformat()
            import uuid as _uuid
            conn = get_db()
            cursor = conn.cursor()
            cursor.execute("SELECT id FROM patient_facts WHERE patient_id=? AND (fact_key=? OR fact_value LIKE ?)", (patient_id, fact_key, f"%{fact_key}%"))
            ex = cursor.fetchone()
            if ex:
                cursor.execute("UPDATE patient_facts SET category=?, fact_value=?, last_mentioned_at=? WHERE id=?", (category, fact_value, now_iso, ex['id']))
            else:
                cursor.execute(
                    "INSERT INTO patient_facts (id, patient_id, category, fact_key, fact_value, confidence, last_mentioned_at, source_type, created_at) VALUES (?,?,?,?,?,?,?,?,?)",
                    (str(_uuid.uuid4()), patient_id, category, fact_key, fact_value, 1.0, now_iso, "manual", now_iso)
                )
            conn.commit()

            cursor.execute("SELECT category, fact_key, fact_value, last_mentioned_at FROM patient_facts WHERE patient_id=? ORDER BY last_mentioned_at DESC", (patient_id,))
            all_facts = [dict(r) for r in cursor.fetchall()]
            conn.close()

            self.send_json(200, {
                "success": True,
                "message": f"Saved '{fact_key}' to memory",
                "facts": all_facts
            })
            return

        # 10. Delete a Fact from Memory
        elif parsed_path == "/api/patient/facts/delete":
            patient_id = body.get("patient_id", "p001")
            fact_key = body.get("key", "").strip()
            if fact_key:
                conn = get_db()
                cursor = conn.cursor()
                cursor.execute("DELETE FROM patient_facts WHERE patient_id=? AND fact_key=?", (patient_id, fact_key))
                conn.commit()
                conn.close()
            self.send_json(200, {"success": True, "message": f"Removed '{fact_key}' from memory"})
            return

        else:
            self.send_json(404, {"error": "Endpoint not found"})

class ThreadingServer(socketserver.ThreadingTCPServer):
    # On Windows, SO_REUSEADDR allows multiple processes to bind to the exact same port
    # simultaneously (port hijacking / zombie collisions), causing dropped requests.
    # Only enable allow_reuse_address on non-Windows platforms.
    allow_reuse_address = (sys.platform != "win32")
    daemon_threads = True

def run_server():
    init_db()
    os.makedirs(PUBLIC_DIR, exist_ok=True)
    server_address = ("", PORT)
    try:
        httpd = ThreadingServer(server_address, SmritiCareHandler)
    except OSError as e:
        if getattr(e, "winerror", None) == 10048 or "already in use" in str(e).lower():
            print(f"\n[ERROR] Port {PORT} is already in use by another running process.", file=sys.stderr)
            print(f"Please close the existing SmritiCare server or kill the process on port {PORT}.\n", file=sys.stderr)
            sys.exit(1)
        raise
    print(f"==================================================")
    print(f" SmritiCare NER Platform (SIH26003)")
    print(f" Server active on: http://localhost:{PORT}")
    print(f" Connected to Ollama: {OLLAMA_URL}")
    print(f"==================================================")
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down server.")
        httpd.server_close()

if __name__ == "__main__":
    run_server()

