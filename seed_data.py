import sqlite3
import json
import os
import urllib.request
from datetime import datetime, timedelta

DB_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "smriticare.db")
OLLAMA_URL = "http://127.0.0.1:11434"

def get_embedding(text):
    url = f"{OLLAMA_URL}/api/embeddings"
    payload = {"model": "bge-m3:latest", "prompt": text}
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(url, data=data, headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=15) as res:
            result = json.loads(res.read().decode("utf-8"))
            return result.get("embedding")
    except Exception as e:
        print(f"Embedding calculation skipped or failed: {e}")
        return None

def seed():
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()

    # 1. Clear existing sample data
    cursor.execute("DELETE FROM patients")
    cursor.execute("DELETE FROM memories")
    cursor.execute("DELETE FROM photo_flashcards")
    cursor.execute("DELETE FROM reminders")
    cursor.execute("DELETE FROM game_sessions")
    cursor.execute("DELETE FROM daily_logs")

    # 2. Insert Sample Patient Profile
    cursor.execute("""
        INSERT INTO patients (id, name, age, gender, diagnosis, primary_language, caregiver_name, caregiver_contact, hometown, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        "p001",
        "Pronita Baruah (Aita)",
        74,
        "Female",
        "Mild Cognitive Impairment (Early Stage Alzheimer's)",
        "Assamese / English",
        "Ananya Baruah (Granddaughter)",
        "+91 98640 12345",
        "Tezpur / Guwahati, Assam",
        datetime.now().isoformat()
    ))

    # 3. Cultural & Family Reminiscence Memories (NER Specific)
    memories_data = [
        {
            "id": "mem_001",
            "title": "Bongal Pukhuri & Bihu Celebration in Tezpur",
            "category": "Festival",
            "description": "Playing the rhythmic Pepa and Dhol under the ancient banyan tree during Rongali Bihu. Wearing the red-bordered Muga silk Mekhela Sador with family.",
            "relative_name": "Husband Bhupen & Granddaughter Ananya",
            "relation": "Family & Community",
            "year_or_era": "Spring 1978",
            "image_url": "bihu_celebration.png",
            "audio_prompt": "Listen to the distant Dhol beats welcoming Rongali Bihu."
        },
        {
            "id": "mem_002",
            "title": "Majuli Island Mask Making with Grandfather",
            "category": "Tradition",
            "description": "Visiting Samaguri Satra in Majuli, carving bamboo and clay masks (Mukha) representing Garuda and Hanuman for the Raas Leela folk performance.",
            "relative_name": "Father Hemanta Baruah",
            "relation": "Father",
            "year_or_era": "Winter 1965",
            "image_url": "majuli_masks.png",
            "audio_prompt": "The gentle whisper of Brahmaputra waters touching Majuli shores."
        },
        {
            "id": "mem_003",
            "title": "Morning Walk through Monabarie Tea Estate",
            "category": "Nature & Routine",
            "description": "Walking along the dew-kissed green tea bushes with the fragrance of fresh two leaves and a bud. Drinking steaming hot CTC black tea with fresh ginger.",
            "relative_name": "Sister Minoti",
            "relation": "Sister",
            "year_or_era": "Summer 1985",
            "image_url": "tea_estate.png",
            "audio_prompt": "The chirping birds in the morning tea garden mist."
        },
        {
            "id": "mem_004",
            "title": "Ananya's First School Day in Guwahati",
            "category": "Family",
            "description": "Holding little Ananya's hand as she carried her tiny blue school bag to Cotton Collegiate school. We had warm pithas and milk afterwards.",
            "relative_name": "Ananya Baruah",
            "relation": "Granddaughter",
            "year_or_era": "Autumn 2004",
            "image_url": "family_portrait.png",
            "audio_prompt": "Ananya's giggles eating sweet til pitha."
        },
        {
            "id": "mem_005",
            "title": "Brahmaputra Sunset Ferry to Umananda Temple",
            "category": "Spiritual",
            "description": "The crimson orange evening sun over the mighty Brahmaputra river, taking the country boat to peacock island while temple bells softly chimed in the evening breeze.",
            "relative_name": "Mother Nalini",
            "relation": "Mother",
            "year_or_era": "Spring 1972",
            "image_url": "brahmaputra_river.png",
            "audio_prompt": "Soft evening temple bells ringing across the calm water."
        }
    ]

    print("Populating reminiscence memories with BGE-M3 embeddings...")
    for m in memories_data:
        emb = get_embedding(f"{m['title']} {m['description']} {m['relative_name']}")
        emb_json = json.dumps(emb) if emb else None
        cursor.execute("""
            INSERT INTO memories (id, patient_id, title, category, description, relative_name, relation, year_or_era, image_url, audio_prompt, embedding, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            m["id"], "p001", m["title"], m["category"], m["description"], m["relative_name"], m["relation"], m["year_or_era"], m["image_url"], m["audio_prompt"], emb_json, datetime.now().isoformat()
        ))

    # 3b. Seed Photo Flashcards (100% offline local assets)
    sample_photos = [
        ("photo_001", "p001", "Ananya Baruah", "Granddaughter", "Autumn 2018", "Guwahati", "images/ananya-graduation.svg", "Ananya smiling during her graduation ceremony in Guwahati wearing a white silk dress.", "Here is your loving granddaughter Ananya during her graduation day in Guwahati. She visits you every Sunday!"),
        ("photo_002", "p001", "Rongali Bihu in Tezpur", "Family & Friends", "Spring 1978", "Tezpur", "images/bihu-tezpur.svg", "Playing Pepa and Dhol under the ancient banyan tree during Bihu with red silk Mekhela Sador.", "Rongali Bihu celebration in Tezpur under the banyan tree. Listen to the soft rhythm of the Pepa."),
        ("photo_003", "p001", "Majuli Mask Crafting", "Father Hemanta", "Winter 1965", "Majuli", "images/majuli-masks.svg", "Carving traditional bamboo and clay masks (Mukha) representing Garuda for Raas Leela.", "Your father Hemanta showing you the art of mask making in Majuli island."),
        ("photo_004", "p001", "Monabarie Tea Garden Walk", "Sister Minoti", "Summer 1985", "Biswanath", "images/tea-garden.svg", "Morning walk along dew-kissed green tea bushes enjoying hot ginger black tea.", "Morning tea garden walk with your sister Minoti in Monabarie estate."),
        ("photo_005", "p001", "Brahmaputra Sunset Boat Ride", "Late Husband Bhaben", "Autumn 1972", "Guwahati", "images/brahmaputra-sunset.svg", "Sunset boat ferry across Brahmaputra river while Peacock Island temple bells chimed.", "Sunset ferry ride to Umananda temple with your husband Bhaben Sharma.")
    ]
    for pid, pat_id, title, rel, era, loc, img, desc, v_prompt in sample_photos:
        cursor.execute("""
            INSERT INTO photo_flashcards (id, patient_id, title, relation, year_or_era, location, image_url, description, voice_prompt, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (pid, pat_id, title, rel, era, loc, img, desc, v_prompt, datetime.now().isoformat()))

    # 4. Daily Routine & Medication Reminders
    reminders_data = [
        {
            "id": "rem_001",
            "title": "Donepezil (5mg) - Memory Care",
            "reminder_type": "Medication",
            "time_slot": "08:00 AM",
            "dosage": "1 tablet after breakfast",
            "notes": "Take with a glass of lukewarm water. Helps cognitive clarity.",
            "audio_text_assamese": "আইতা, ৰাতিপুৱাৰ স্মৃতি সহায়ক ঔষধ আৰু অলপ গৰম পানী খোৱাৰ সময় হৈছে।",
            "audio_text_bodo": "आयता, फुंनि मुलि आरो दै लोंनो समा जाबाय।",
            "audio_text_english": "Aita, it is time for your morning memory care tablet with a glass of warm water.",
            "completed_today": 1
        },
        {
            "id": "rem_002",
            "title": "Hydration - Warm Ginger Water",
            "reminder_type": "Hydration",
            "time_slot": "11:30 AM",
            "dosage": "1 glass",
            "notes": "Keeps mind fresh and energized throughout midday.",
            "audio_text_assamese": "আইতা, এতিয়া অলপ কুহুমীয়া পানী খোৱাৰ সময়। ই শৰীৰ জুৰ পেলাব।",
            "audio_text_bodo": "आयता, दायो एसे दै लोंनांगौ।",
            "audio_text_english": "Aita, let's take a refreshing sip of warm water together.",
            "completed_today": 1
        },
        {
            "id": "rem_003",
            "title": "Amlodipine (5mg) - Blood Pressure",
            "reminder_type": "Medication",
            "time_slot": "02:00 PM",
            "dosage": "1 tablet after lunch",
            "notes": "Keep heart and blood pressure relaxed and healthy.",
            "audio_text_assamese": "আইতা, দুপৰীয়াৰ আহাৰৰ পিছত প্ৰেছাৰৰ ঔষধ লোৱাৰ সময় হৈছে।",
            "audio_text_bodo": "आयता, सानजुफुनि मुलि लानो समा जाबाय।",
            "audio_text_english": "Aita, time for your afternoon blood pressure tablet after lunch.",
            "completed_today": 0
        },
        {
            "id": "rem_004",
            "title": "Verandah Garden Walk & Gentle Breathing",
            "reminder_type": "Wellness",
            "time_slot": "05:00 PM",
            "dosage": "15 minutes slow walk",
            "notes": "Fresh evening air relieves sundowning restlessness and agitation.",
            "audio_text_assamese": "আইতা, বাৰাণ্ডাত অলপ সন্ধিয়াৰ বতাহ লওঁ আহক। মনটো ভাল লাগিব।",
            "audio_text_bodo": "आयता, बेलासेनि बार लानांगौ।",
            "audio_text_english": "Aita, let us enjoy 10 minutes of peaceful evening breeze in the garden.",
            "completed_today": 0
        }
    ]

    for r in reminders_data:
        cursor.execute("""
            INSERT INTO reminders (id, patient_id, title, reminder_type, time_slot, dosage, notes, audio_text_assamese, audio_text_bodo, audio_text_english, completed_today, last_completed_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            r["id"], "p001", r["title"], r["reminder_type"], r["time_slot"], r["dosage"], r["notes"], r["audio_text_assamese"], r["audio_text_bodo"], r["audio_text_english"], r["completed_today"],
            datetime.now().isoformat() if r["completed_today"] else None
        ))

    # 5. Historical Cognitive Game Sessions (MMSE progression)
    now = datetime.now()
    historical_sessions = [
        ("sess_hist_01", "p001", "majuli_recall", 1, 9, 10, 0.90, 1620, 1, 24.5, "Strong visual recall of Bihu instruments", (now - timedelta(days=6)).isoformat()),
        ("sess_hist_02", "p001", "bihu_rhythm", 1, 8, 10, 0.80, 2100, 2, 23.0, "Enjoyed rhythmic dhol beats, slight pause on step 3", (now - timedelta(days=5)).isoformat()),
        ("sess_hist_03", "p001", "tea_garden_focus", 2, 9, 10, 0.90, 1750, 1, 25.0, "Smooth motor movement picking tea leaves", (now - timedelta(days=4)).isoformat()),
        ("sess_hist_04", "p001", "majuli_recall", 2, 8, 10, 0.80, 2300, 2, 24.0, "Identified Majuli masks accurately with warm nostalgia", (now - timedelta(days=3)).isoformat()),
        ("sess_hist_05", "p001", "bihu_rhythm", 2, 7, 10, 0.70, 2600, 3, 22.5, "Gentle session, adaptive system offered reassuring encouragement", (now - timedelta(days=2)).isoformat()),
        ("sess_hist_06", "p001", "tea_garden_focus", 2, 10, 10, 1.00, 1500, 0, 26.5, "Excellent attentional focus and joyous engagement", (now - timedelta(days=1)).isoformat()),
        ("sess_hist_07", "p001", "majuli_recall", 2, 9, 10, 0.90, 1680, 1, 25.5, "Calm and steady cognitive retention", now.isoformat()),
    ]

    for s in historical_sessions:
        cursor.execute("""
            INSERT INTO game_sessions (id, patient_id, game_type, difficulty_level, score, max_score, accuracy, avg_reaction_time_ms, hesitation_count, mmse_subscore, feedback, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, s)

    # 6. Daily Mood & Clinical Logs
    for i in range(7):
        d_date = (now - timedelta(days=i)).strftime("%Y-%m-%d")
        cursor.execute("""
            INSERT INTO daily_logs (id, patient_id, date, mood, agitation_level, sleep_hours, hydration_glasses, medication_adherence_pct, notes, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            f"log_{d_date}", "p001", d_date,
            "Calm & Happy" if i in [0, 1, 3, 5] else "Slightly Anxious",
            "Low" if i in [0, 1, 3, 5] else "Mild (Sundowning 5-6 PM)",
            7.5 - (i * 0.2),
            6 + (i % 2),
            100.0 if i % 2 == 0 else 75.0,
            "Responded wonderfully to soothing Brahmaputra river sounds and reminiscence cards.",
            d_date + "T20:00:00"
        ))

    conn.commit()
    conn.close()
    print("Database seeded successfully with patient, memories, reminders, and clinical metrics!")

if __name__ == "__main__":
    from server import init_db
    init_db()
    seed()
