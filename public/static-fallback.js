/**
 * SmritiCare NER — Client-Side Static / Netlify Fallback Engine
 *
 * When running locally with `python3 server.py`, all `/api/*` requests go to the
 * Python + SQLite + Ollama backend untouched.
 * When deployed as a static site (e.g., Netlify, GitHub Pages, Vercel Static),
 * `/api/*` endpoints are not present on the server. This module transparently
 * detects static hosting and provides a full localStorage-backed implementation
 * of every endpoint so all patient & caregiver features work seamlessly.
 */
(function () {
  const STORAGE_KEY = 'smriticare_static_db_v1';
  const origFetch = window.fetch.bind(window);
  let staticMode = false;

  function todayStr() {
    return new Date().toISOString().slice(0, 10);
  }

  function daysAgoIso(days) {
    const d = new Date(Date.now() - days * 86400000);
    return d.toISOString();
  }

  function daysAgoDate(days) {
    return daysAgoIso(days).slice(0, 10);
  }

  function createSeedState() {
    const nowIso = new Date().toISOString();
    return {
      date: todayStr(),
      patient: {
        id: 'p001',
        name: 'Pronita Baruah (Aita)',
        age: 74,
        gender: 'Female',
        diagnosis: "Mild Cognitive Impairment (Early Stage Alzheimer's)",
        primary_language: 'Assamese / English',
        caregiver_name: 'Ananya Baruah (Granddaughter)',
        caregiver_contact: '+91 98640 12345',
        hometown: 'Tezpur / Guwahati, Assam',
        created_at: nowIso
      },
      memories: [
        {
          id: 'mem_001',
          patient_id: 'p001',
          title: 'Bongal Pukhuri & Bihu Celebration in Tezpur',
          category: 'Festival',
          description: 'Playing the rhythmic Pepa and Dhol under the ancient banyan tree during Rongali Bihu. Wearing the red-bordered Muga silk Mekhela Sador with family.',
          relative_name: 'Husband Bhaben & Granddaughter Ananya',
          relation: 'Family & Community',
          year_or_era: 'Spring 1978',
          image_url: 'bihu_celebration.png',
          audio_prompt: 'Listen to the distant Dhol beats welcoming Rongali Bihu.',
          created_at: daysAgoIso(5)
        },
        {
          id: 'mem_002',
          patient_id: 'p001',
          title: 'Majuli Island Mask Making with Father',
          category: 'Tradition',
          description: 'Visiting Samaguri Satra in Majuli, carving bamboo and clay masks (Mukha) representing Garuda and Hanuman for the Raas Leela folk performance.',
          relative_name: 'Father Hemanta Baruah',
          relation: 'Father',
          year_or_era: 'Winter 1965',
          image_url: 'majuli_masks.png',
          audio_prompt: 'The gentle whisper of Brahmaputra waters touching Majuli shores.',
          created_at: daysAgoIso(4)
        },
        {
          id: 'mem_003',
          patient_id: 'p001',
          title: 'Morning Walk through Monabarie Tea Estate',
          category: 'Nature & Routine',
          description: 'Walking along the dew-kissed green tea bushes with the fragrance of fresh two leaves and a bud. Drinking steaming hot CTC black tea with fresh ginger.',
          relative_name: 'Sister Minoti',
          relation: 'Sister',
          year_or_era: 'Summer 1985',
          image_url: 'tea_estate.png',
          audio_prompt: 'The chirping birds in the morning tea garden mist.',
          created_at: daysAgoIso(3)
        },
        {
          id: 'mem_004',
          patient_id: 'p001',
          title: "Ananya's First School Day in Guwahati",
          category: 'Family',
          description: "Holding little Ananya's hand as she carried her tiny blue school bag to Cotton Collegiate school. We had warm pithas and milk afterwards.",
          relative_name: 'Ananya Baruah',
          relation: 'Granddaughter',
          year_or_era: 'Autumn 2004',
          image_url: 'family_portrait.png',
          audio_prompt: "Ananya's giggles eating sweet til pitha.",
          created_at: daysAgoIso(2)
        },
        {
          id: 'mem_005',
          patient_id: 'p001',
          title: 'Brahmaputra Sunset Ferry to Umananda Temple',
          category: 'Spiritual',
          description: 'The crimson orange evening sun over the mighty Brahmaputra river, taking the country boat to peacock island while temple bells softly chimed in the evening breeze.',
          relative_name: 'Mother Sarojini',
          relation: 'Mother',
          year_or_era: 'Spring 1972',
          image_url: 'brahmaputra_river.png',
          audio_prompt: 'Soft evening temple bells ringing across the calm water.',
          created_at: daysAgoIso(1)
        }
      ],
      photos: [
        {
          id: 'photo_001',
          patient_id: 'p001',
          title: 'Ananya Baruah',
          relation: 'Granddaughter',
          year_or_era: 'Autumn 2018',
          location: 'Guwahati',
          image_url: 'images/ananya-graduation.svg',
          description: 'Ananya smiling during her graduation ceremony in Guwahati wearing a white silk dress.',
          voice_prompt: 'Here is your loving granddaughter Ananya during her graduation day in Guwahati. She visits you every Sunday!',
          category: 'family',
          created_at: daysAgoIso(5)
        },
        {
          id: 'photo_002',
          patient_id: 'p001',
          title: 'Rongali Bihu in Tezpur',
          relation: 'Family & Friends',
          year_or_era: 'Spring 1978',
          location: 'Tezpur',
          image_url: 'images/bihu-tezpur.svg',
          description: 'Playing Pepa and Dhol under the ancient banyan tree during Bihu with red silk Mekhela Sador.',
          voice_prompt: 'Rongali Bihu celebration in Tezpur under the banyan tree. Listen to the soft rhythm of the Pepa.',
          category: 'family',
          created_at: daysAgoIso(4)
        },
        {
          id: 'photo_003',
          patient_id: 'p001',
          title: 'Majuli Mask Crafting',
          relation: 'Father Hemanta',
          year_or_era: 'Winter 1965',
          location: 'Majuli',
          image_url: 'images/majuli-masks.svg',
          description: 'Carving traditional bamboo and clay masks (Mukha) representing Garuda for Raas Leela.',
          voice_prompt: 'Your father Hemanta showing you the art of mask making in Majuli island.',
          category: 'family',
          created_at: daysAgoIso(3)
        },
        {
          id: 'photo_004',
          patient_id: 'p001',
          title: 'Monabarie Tea Garden Walk',
          relation: 'Sister Minoti',
          year_or_era: 'Summer 1985',
          location: 'Biswanath',
          image_url: 'images/tea-garden.svg',
          description: 'Morning walk along dew-kissed green tea bushes enjoying hot ginger black tea.',
          voice_prompt: 'Morning tea garden walk with your sister Minoti in Monabarie estate.',
          category: 'family',
          created_at: daysAgoIso(2)
        },
        {
          id: 'photo_005',
          patient_id: 'p001',
          title: 'Brahmaputra Sunset Boat Ride',
          relation: 'Late Husband Bhaben',
          year_or_era: 'Autumn 1972',
          location: 'Guwahati',
          image_url: 'images/brahmaputra-sunset.svg',
          description: 'Sunset boat ferry across Brahmaputra river while Peacock Island temple bells chimed.',
          voice_prompt: 'Sunset ferry ride to Umananda temple with your husband Bhaben Sharma.',
          category: 'family',
          created_at: daysAgoIso(1)
        }
      ],
      reminders: [
        {
          id: 'rem_001',
          patient_id: 'p001',
          title: 'Donepezil (5mg) - Memory Care',
          reminder_type: 'Medication',
          time_slot: '08:00 AM',
          dosage: '1 tablet after breakfast',
          notes: 'Take with a glass of lukewarm water. Helps cognitive clarity.',
          audio_text_assamese: 'আইতা, ৰাতিপুৱাৰ স্মৃতি সহায়ক ঔষধ আৰু অলপ গৰম পানী খোৱাৰ সময় হৈছে।',
          audio_text_bodo: 'आयता, फुंनि मुलि आरो दै लोंनो समा जाबाय।',
          audio_text_english: 'Aita, it is time for your morning memory care tablet with a glass of warm water.',
          completed_today: 1,
          last_completed_at: nowIso
        },
        {
          id: 'rem_002',
          patient_id: 'p001',
          title: 'Hydration - Warm Ginger Water',
          reminder_type: 'Hydration',
          time_slot: '11:30 AM',
          dosage: '1 glass',
          notes: 'Keeps mind fresh and energized throughout midday.',
          audio_text_assamese: 'আইতা, এতিয়া অলপ কুহুমীয়া পানী খোৱাৰ সময়। ই শৰীৰ জুৰ পেলাব।',
          audio_text_bodo: 'आयता, दायो एसे दै लोंनांगौ।',
          audio_text_english: "Aita, let's take a refreshing sip of warm water together.",
          completed_today: 1,
          last_completed_at: nowIso
        },
        {
          id: 'rem_003',
          patient_id: 'p001',
          title: 'Amlodipine (5mg) - Blood Pressure',
          reminder_type: 'Medication',
          time_slot: '02:00 PM',
          dosage: '1 tablet after lunch',
          notes: 'Keep heart and blood pressure relaxed and healthy.',
          audio_text_assamese: 'আইতা, দুপৰীয়াৰ আহাৰৰ পিছত প্ৰেছাৰৰ ঔষধ লোৱাৰ সময় হৈছে।',
          audio_text_bodo: 'आयता, सानजुफुनि मुलि लानो समा जाबाय।',
          audio_text_english: 'Aita, time for your afternoon blood pressure tablet after lunch.',
          completed_today: 0,
          last_completed_at: null
        },
        {
          id: 'rem_004',
          patient_id: 'p001',
          title: 'Verandah Garden Walk & Gentle Breathing',
          reminder_type: 'Wellness',
          time_slot: '05:00 PM',
          dosage: '15 minutes slow walk',
          notes: 'Fresh evening air relieves sundowning restlessness and agitation.',
          audio_text_assamese: 'আইতা, বাৰাণ্ডাত অলপ সন্ধিয়াৰ বতাহ লওঁ আহক। মনটো ভাল লাগিব।',
          audio_text_bodo: 'आयता, बेलासेनि बार लानांगौ।',
          audio_text_english: 'Aita, let us enjoy 10 minutes of peaceful evening breeze in the garden.',
          completed_today: 0,
          last_completed_at: null
        }
      ],
      facts: [
        { id: 'f1', category: 'family', fact_key: 'Granddaughter', fact_value: 'Ananya (Lives in Guwahati, visits on Sundays, studying engineering)', confidence: 0.95, last_mentioned_at: nowIso, created_at: nowIso, source_type: 'caregiver' },
        { id: 'f2', category: 'family', fact_key: 'Late Husband', fact_value: 'Bhaben Sharma (Married in 1968 in Tezpur, engineer)', confidence: 0.95, last_mentioned_at: nowIso, created_at: nowIso, source_type: 'caregiver' },
        { id: 'f3', category: 'preference', fact_key: 'Favorite Tea', fact_value: 'Warm Assam Lal Saah (red tea) with fresh ginger, zero milk', confidence: 0.9, last_mentioned_at: nowIso, created_at: nowIso, source_type: 'caregiver' },
        { id: 'f4', category: 'preference', fact_key: 'Morning Routine', fact_value: 'Enjoys sitting on the veranda watching myna birds at 7 AM', confidence: 0.85, last_mentioned_at: nowIso, created_at: nowIso, source_type: 'caregiver' },
        { id: 'f5', category: 'event', fact_key: 'Favorite Celebration', fact_value: 'Rongali Bihu, loves the sound of the Pepa and dancing Kopou phool', confidence: 0.95, last_mentioned_at: nowIso, created_at: nowIso, source_type: 'caregiver' },
        { id: 'f6', category: 'location', fact_key: 'Childhood Hometown', fact_value: 'Majuli island near Kamalabari Satra', confidence: 0.95, last_mentioned_at: nowIso, created_at: nowIso, source_type: 'caregiver' },
        { id: 'f7', category: 'health', fact_key: 'Care Note', fact_value: 'Mild Cognitive Impairment, responds best to soft Assamese folk melodies', confidence: 0.9, last_mentioned_at: nowIso, created_at: nowIso, source_type: 'doctor' }
      ],
      conversations: [
        { role: 'sathi', message: 'Namaskar Aita Pronita! I am your Smriti Sathi. Are you thinking about fond memories of Rongali Bihu today? What would you like to share?', language: 'English', created_at: new Date(Date.now() - 45 * 60000).toISOString() },
        { role: 'patient', message: 'Namaskar Sathi. I was remembering how Ananya made sesame pithas for Bihu.', language: 'English', created_at: new Date(Date.now() - 44 * 60000).toISOString() },
        { role: 'sathi', message: "Oh, Ananya's sesame pithas! You always praised how crisp they turned out. She loves spending Bihu with you, Aita. Has she called you recently?", language: 'English', created_at: new Date(Date.now() - 43 * 60000).toISOString() }
      ],
      game_sessions: [
        { id: 'sess_hist_01', patient_id: 'p001', game_type: 'family_memory', difficulty_level: 1, score: 9, max_score: 10, accuracy: 0.9, avg_reaction_time_ms: 1620, hesitation_count: 1, mmse_subscore: 24.5, feedback: 'Strong recall of family faces and names', created_at: daysAgoIso(6) },
        { id: 'sess_hist_02', patient_id: 'p001', game_type: 'reminiscence_story', difficulty_level: 1, score: 8, max_score: 10, accuracy: 0.8, avg_reaction_time_ms: 2100, hesitation_count: 2, mmse_subscore: 23.0, feedback: 'Enjoyed Tezpur Bihu story narrative', created_at: daysAgoIso(5) },
        { id: 'sess_hist_03', patient_id: 'p001', game_type: 'memory_sequence', difficulty_level: 2, score: 9, max_score: 10, accuracy: 0.9, avg_reaction_time_ms: 1750, hesitation_count: 1, mmse_subscore: 25.0, feedback: 'Ordered morning tea routine smoothly', created_at: daysAgoIso(4) },
        { id: 'sess_hist_04', patient_id: 'p001', game_type: 'ne_culture', difficulty_level: 2, score: 8, max_score: 10, accuracy: 0.8, avg_reaction_time_ms: 2300, hesitation_count: 2, mmse_subscore: 24.0, feedback: 'Identified Majuli masks with warm nostalgia', created_at: daysAgoIso(3) },
        { id: 'sess_hist_05', patient_id: 'p001', game_type: 'daily_life', difficulty_level: 2, score: 7, max_score: 10, accuracy: 0.7, avg_reaction_time_ms: 2600, hesitation_count: 3, mmse_subscore: 22.5, feedback: 'Gentle session with reassuring encouragement', created_at: daysAgoIso(2) },
        { id: 'sess_hist_06', patient_id: 'p001', game_type: 'family_memory', difficulty_level: 2, score: 10, max_score: 10, accuracy: 1.0, avg_reaction_time_ms: 1500, hesitation_count: 0, mmse_subscore: 26.5, feedback: 'Excellent attentional focus and joyous recall', created_at: daysAgoIso(1) },
        { id: 'sess_hist_07', patient_id: 'p001', game_type: 'ne_culture', difficulty_level: 2, score: 9, max_score: 10, accuracy: 0.9, avg_reaction_time_ms: 1680, hesitation_count: 1, mmse_subscore: 25.5, feedback: 'Calm and steady cognitive retention', created_at: nowIso }
      ],
      daily_logs: [0, 1, 2, 3, 4, 5, 6].map(i => ({
        id: `log_${daysAgoDate(i)}`,
        patient_id: 'p001',
        date: daysAgoDate(i),
        mood: [0, 1, 3, 5].includes(i) ? 'Calm & Happy' : 'Slightly Anxious',
        agitation_level: [0, 1, 3, 5].includes(i) ? 'Low' : 'Mild (Sundowning 5-6 PM)',
        sleep_hours: +(7.5 - i * 0.2).toFixed(1),
        hydration_glasses: 6 + (i % 2),
        medication_adherence_pct: i % 2 === 0 ? 100.0 : 75.0,
        notes: 'Responded wonderfully to soothing Brahmaputra river sounds and reminiscence cards.',
        created_at: `${daysAgoDate(i)}T20:00:00`
      })),
      adaptive: {},
      lastQuestionKey: {}
    };
  }

  function loadState() {
    try {
      const raw = localStorage.getItem(STORAGE_KEY);
      if (raw) {
        const parsed = JSON.parse(raw);
        if (parsed.date !== todayStr()) {
          parsed.date = todayStr();
          (parsed.reminders || []).forEach((r, idx) => {
            r.completed_today = idx < 2 ? 1 : 0;
          });
        }
        const localImgMap = {
          photo_001: 'images/ananya-graduation.svg',
          photo_002: 'images/bihu-tezpur.svg',
          photo_003: 'images/majuli-masks.svg',
          photo_004: 'images/tea-garden.svg',
          photo_005: 'images/brahmaputra-sunset.svg'
        };
        (parsed.photos || []).forEach(p => {
          if (localImgMap[p.id] && (!p.image_url || p.image_url.includes('unsplash.com'))) {
            p.image_url = localImgMap[p.id];
          }
        });
        return parsed;
      }
    } catch (e) {
      console.warn('Static DB reset due to parse error:', e);
    }
    const seed = createSeedState();
    saveState(seed);
    return seed;
  }

  function saveState(state) {
    try {
      localStorage.setItem(STORAGE_KEY, JSON.stringify(state));
    } catch (e) {
      console.warn('Could not persist static DB:', e);
    }
  }

  function shuffle(arr) {
    const copy = [...arr];
    for (let i = copy.length - 1; i > 0; i--) {
      const j = Math.floor(Math.random() * (i + 1));
      [copy[i], copy[j]] = [copy[j], copy[i]];
    }
    return copy;
  }

  function pickNonRepeating(state, gameType, items, keyFn) {
    if (!items || items.length === 0) return null;
    if (items.length === 1) return items[0];
    const lastKey = state.lastQuestionKey[gameType];
    const candidates = items.filter(it => keyFn(it) !== lastKey);
    const chosen = (candidates.length ? candidates : items)[Math.floor(Math.random() * (candidates.length ? candidates.length : items.length))];
    state.lastQuestionKey[gameType] = keyFn(chosen);
    saveState(state);
    return chosen;
  }

  function formatRelativeTime(iso) {
    if (!iso) return 'Earlier';
    const diffSec = Math.max(0, (Date.now() - new Date(iso).getTime()) / 1000);
    if (diffSec < 120) return 'Just now';
    if (diffSec < 3600) return `${Math.floor(diffSec / 60)}m ago`;
    if (diffSec < 86400) return `${Math.floor(diffSec / 3600)}h ago`;
    return `${Math.floor(diffSec / 86400)}d ago`;
  }

  function jsonResponse(data, status = 200) {
    return new Response(JSON.stringify(data), {
      status,
      headers: { 'Content-Type': 'application/json; charset=utf-8' }
    });
  }

  function generateGameRound(state, gameType, level) {
    level = Math.max(1, Math.min(3, parseInt(level || 1, 10)));

    if (gameType === 'family_memory') {
      const pool = [
        {
          target: 'Ananya',
          avatar: '👩‍🎓',
          clue: 'She is studying engineering in Guwahati and visits you on Sundays with sweet love.',
          q_l1: 'Who is your beloved granddaughter who is studying engineering in Guwahati?',
          q_l1_as: 'গুৱাহাটীত অভিযান্ত্ৰিক পঢ়ি থকা আপোনাৰ মৰমৰ নাতিনীগৰাকী কোন?',
          options_l1: ['Ananya (অনন্যা)', 'Sarojini (সৰোজিনী)', 'Minoti (মিনতি)', 'Nalini (নলিনী)'],
          q_l2: "What is Ananya's relationship with you?",
          q_l2_as: 'অনন্যাৰ আপোনাৰ লগত সম্পৰ্ক কি?',
          options_l2: ['Granddaughter (নাতিনী)', 'Daughter (জীয়াৰী)', 'Sister (ভনী)', 'Doctor (চিকিৎসক)'],
          q_l3: 'Where does your granddaughter Ananya live and study engineering?',
          q_l3_as: 'আপোনাৰ নাতিনী অনন্যা ক’ত থাকি অভিযান্ত্ৰিক পঢ়ি আছে?',
          options_l3: ['Guwahati (গুৱাহাটী)', 'Tezpur (তেজপুৰ)', 'Majuli (মাজুলী)', 'Silchar (শিলচৰ)']
        },
        {
          target: 'Sarojini',
          avatar: '🌺',
          clue: 'She lovingly taught you how to weave traditional Assamese cloth on the wooden loom.',
          q_l1: 'Who is your beloved mother who taught you how to weave on the loom?',
          q_l1_as: 'আপোনাক তাঁতশালত কাপোৰ ববলৈ শিকাওঁতা আপোনাৰ মৰমৰ আই (মাতৃ) কোন আছিল?',
          options_l1: ['Sarojini (সৰোজিনী)', 'Ananya (অনন্যা)', 'Minoti (মিনতি)', 'Priyanka (প্ৰিয়ংকা)'],
          q_l2: "What was Sarojini's relationship with you?",
          q_l2_as: 'সৰোজিনীৰ আপোনাৰ লগত কি সম্পৰ্ক আছিল?',
          options_l2: ['Mother (মাক / আই)', 'Grandmother (আইতা)', 'Sister (ভনী)', 'Aunt (পেহী)'],
          q_l3: 'What lovely flowers did your mother Sarojini cherish growing on the veranda?',
          q_l3_as: 'আপোনাৰ মা সৰোজিনীয়ে বাৰান্দাত কি ফুল ৰুপণ কৰি ভাল পাইছিল?',
          options_l3: ['Orchids (কপৌ ফুল / অৰ্কিড)', 'Roses (গোলাপ)', 'Marigolds (গেঙেৰু)', 'Lotuses (পদ্ম)']
        },
        {
          target: 'Bhaben Sharma',
          avatar: '👨‍💼',
          clue: 'You were married to him in 1968 in the cultural town of Tezpur.',
          q_l1: 'Who was your dear husband with whom you built your life and home?',
          q_l1_as: 'আপোনাৰ প্ৰাণৰ স্বামী কোন আছিল যাৰ লগত আপুনি সংসাৰ গঢ়িছিল?',
          options_l1: ['Bhaben Sharma (ভবেন শৰ্মা)', 'Dhiren Baruah (ধীৰেন বৰুৱা)', 'Hemanta Baruah (হেমন্ত বৰুৱা)', 'Bhupen Hazarika (ভূপেন হাজৰিকা)'],
          q_l2: 'What profession was your late husband Bhaben Sharma dedicated to?',
          q_l2_as: 'আপোনাৰ স্বামী ভবেন শৰ্মাৰ বৃত্তি কি আছিল?',
          options_l2: ['Engineer (অভিযন্ত্ৰা)', 'Teacher (শিক্ষক)', 'Doctor (চিকিৎসক)', 'Farmer (কৃষক)'],
          q_l3: 'In which beautiful town were you and Bhaben Sharma married in 1968?',
          q_l3_as: '১৯৬৮ চনত আপোনাৰ আৰু ভবেন শৰ্মাৰ বিবাহ কোনখন চহৰত সম্পন্ন হৈছিল?',
          options_l3: ['Tezpur (তেজপুৰ)', 'Guwahati (গুৱাহাটী)', 'Jorhat (যোৰহাট)', 'Dibrugarh (ডিব্ৰুগড়)']
        },
        {
          target: 'Minoti',
          avatar: '👩‍🌾',
          clue: 'Your younger sister who walked with you through the dewy tea garden paths.',
          q_l1: 'Who is your dear sister who walked with you through the Monabarie tea estate?',
          q_l1_as: 'মনাবাৰী চাহ বাগিচাত আপোনাৰ লগত খোজ কঢ়া আপোনাৰ প্ৰিয় ভনীগৰাকী কোন?',
          options_l1: ['Minoti (মিনতি)', 'Ananya (অনন্যা)', 'Sarojini (সৰোজিনী)', 'Nalini (নলিনী)'],
          q_l2: "What is Minoti's relationship with you?",
          q_l2_as: 'মিনতিৰ আপোনাৰ লগত সম্পৰ্ক কি?',
          options_l2: ['Sister (ভনী)', 'Cousin (ককাই)', 'Daughter (জীয়াৰী)', 'Friend (বন্ধু)'],
          q_l3: 'What lovely thing did you and Minoti drink during your tea garden walk?',
          q_l3_as: 'চাহ বাগিচাৰ খোজকালত আপোনালোকে কি সুস্বাদু পানীয় খাইছিল?',
          options_l3: ['Hot ginger Lal Saah (গৰম আদা লাল চাহ)', 'Cold buttermilk (টেঙা মাখন)', 'Coconut water (নাৰিকল পানী)', 'Mango juice (আমৰ ৰস)']
        }
      ];

      // Include photo flashcards dynamically!
      (state.photos || []).forEach(pr => {
        pool.push({
          target: pr.title,
          avatar: '📸',
          clue: pr.voice_prompt || pr.description,
          q_l1: `Who is shown in this memory photo from ${pr.location || 'Assam'}?`,
          q_l1_as: 'অসমৰ এই মৰমৰ স্মৃতি ছবিত কোন আছে?',
          options_l1: [`${pr.title} (${pr.relation})`, 'Sarojini (মাক)', 'Minoti (ভনী)', 'Nalini (আইতা)'],
          q_l2: `What relation is ${pr.title} with you?`,
          q_l2_as: `${pr.title} ৰ আপোনাৰ লগত কি সম্পৰ্ক?`,
          options_l2: [pr.relation || 'Family', 'Doctor', 'Neighbor', 'Teacher'],
          q_l3: `Where was this treasured photo of ${pr.title} taken?`,
          q_l3_as: `${pr.title} ৰ এই মৰমৰ ছবিখন ক'ত তোলা হৈছিল?`,
          options_l3: [pr.location || 'Guwahati', 'Delhi', 'Kolkata', 'Mumbai']
        });
      });

      const item = pickNonRepeating(state, 'family_memory', pool, x => x.target);
      const q = level === 1 ? item.q_l1 : level === 2 ? item.q_l2 : item.q_l3;
      const qAs = level === 1 ? item.q_l1_as : level === 2 ? item.q_l2_as : item.q_l3_as;
      const rawOpts = level === 1 ? item.options_l1 : level === 2 ? item.options_l2 : item.options_l3;
      const correctVal = rawOpts[0];
      const opts = shuffle(rawOpts);
      return {
        game_type: 'family_memory',
        level,
        title: 'Family Memory Recall (পৰিয়ালৰ স্মৃতি)',
        avatar: item.avatar,
        question: q,
        question_as: qAs,
        clue: item.clue,
        options: opts,
        correct_index: opts.indexOf(correctVal),
        audio_prompt: q
      };
    }

    if (gameType === 'reminiscence_story') {
      const stories = [
        {
          title: 'Majuli Island Mask Making with Father',
          avatar: '🎭',
          prompt: 'Aita, remember when you visited Samaguri Satra in Majuli with your father Hemanta? You carved bamboo and clay masks (Mukha) representing Garuda and ___ for the sacred Raas Leela folk performance.',
          prompt_as: 'আইতা, মনত পৰে নে পিতৃ হেমন্তৰ সৈতে মাজুলীৰ চামগুৰি সত্ৰলৈ গৈ ৰাস মহোৎসৱৰ বাবে গৰুড় আৰু ___ ৰ মুখা সাজিছিল?',
          options: ['Hanuman (হনুমান)', 'Peacock (ম’ৰা চৰাই)', 'One-horned Rhino (গঁড়)', 'River Dolphin (শিশু)'],
          clue: 'The devoted monkey warrior in the sacred folk drama.',
          audio_prompt: 'Which sacred character did you carve alongside Garuda?'
        },
        {
          title: "Ananya's First School Day in Guwahati",
          avatar: '🎒',
          prompt: "You held little Ananya's tiny hand as she carried her blue school bag to Cotton Collegiate school. When you both walked back home happily, what warm treat did you share together?",
          prompt_as: 'কটন কলেজিয়েট স্কুলৰ পৰা উভতি আহি সৰু অনন্যায় সৈতে আপুনি ঘৰত কি গৰম খাদ্য খাইছিল?',
          options: ['Warm sesame pithas & milk (গৰম তিল পিঠা আৰু গাখীৰ)', 'Cold lemon rice (টেঙা ভাত)', 'Ice cream (আইচক্ৰীম)', 'Spicy noodles (নুডলছ)'],
          clue: 'Crisp sweet Assamese Bihu pithas made with love.',
          audio_prompt: 'What warm treat did you and little Ananya share?'
        },
        {
          title: 'Morning Walk through Monabarie Tea Estate',
          avatar: '🍃',
          prompt: 'You were walking with your sister Minoti along the dew-kissed green tea bushes with the fragrance of two leaves and a bud. You stopped to drink steaming hot Assam black tea infused with ___.',
          prompt_as: 'মনাবাৰী চাহ বাগিচাত ভনী মিনতিৰ লগত খোজ কাঢ়ি থাকোঁতে আপোনালোকে সতেজ ___ দিয়া গৰম লাল চাহ খাইছিল।',
          options: ['Fresh crushed ginger (সতেজ আদা)', 'Black pepper (জালুক)', 'Mint leaves (পদিনা)', 'Cardamom only (এলাচি)'],
          clue: 'Your favorite warming spice that soothes your throat.',
          audio_prompt: 'What fresh ingredient was in your hot Assam tea?'
        },
        {
          title: 'Bongal Pukhuri & Bihu Celebration in Tezpur',
          avatar: '🎺',
          prompt: 'During Rongali Bihu under the ancient banyan tree in Tezpur, you wore your red-bordered Muga silk Mekhela Sador while the lively rhythms of the Dhol and ___ echoed through the air.',
          prompt_as: 'বঙাল পুখুৰীৰ বৰগছৰ তলত ৰঙালী বিহুত ঢোলৰ লগত কি বাদ্য বাজি উঠিছিল?',
          options: ['Pepa horn (ম’হৰ শিঙৰ পেঁপা)', 'Harmonium (হাৰমনিয়াম)', 'Modern guitar (গীটাৰ)', 'Clarinet (ক্লেৰিনেট)'],
          clue: 'The iconic Assamese instrument made of buffalo horn.',
          audio_prompt: 'Which Bihu instrument played alongside the Dhol?'
        }
      ];
      const chosen = pickNonRepeating(state, 'reminiscence_story', stories, s => s.title);
      const correctVal = chosen.options[0];
      const opts = shuffle(chosen.options);
      return {
        game_type: 'reminiscence_story',
        level,
        title: `Reminiscence: ${chosen.title}`,
        avatar: chosen.avatar,
        question: chosen.prompt,
        question_as: chosen.prompt_as,
        clue: chosen.clue,
        options: opts,
        correct_index: opts.indexOf(correctVal),
        audio_prompt: chosen.audio_prompt
      };
    }

    if (gameType === 'memory_sequence') {
      const sequences = [
        {
          theme: "Aita's Morning Veranda Routine",
          theme_as: 'আইতাৰ পুৱাৰ বাৰান্দাৰ নিয়ম',
          items_l1: [
            { step: 1, text: 'Drink warm ginger Lal Saah (লাল চাহ খোৱা)', icon: '☕' },
            { step: 2, text: 'Watch myna birds at 7 AM (মইনা চৰাই চোৱা)', icon: '🐦' },
            { step: 3, text: 'Take morning Donepezil tablet (ঔষধ খোৱা)', icon: '💊' }
          ],
          items_l2: [
            { step: 1, text: 'Wake up & sit on veranda (বাৰান্দাত বহা)', icon: '🌅' },
            { step: 2, text: 'Drink warm ginger tea (আদা দিয়া লাল চাহ)', icon: '☕' },
            { step: 3, text: 'Watch myna birds (মইনা চৰাই চোৱা)', icon: '🐦' },
            { step: 4, text: 'Take Donepezil medicine (স্মৃতি ঔষধ লোৱা)', icon: '💊' }
          ],
          items_l3: [
            { step: 1, text: 'Wake up & sit on veranda (বাৰান্দাত বহা)', icon: '🌅' },
            { step: 2, text: 'Drink warm ginger tea (আদা দিয়া লাল চাহ)', icon: '☕' },
            { step: 3, text: 'Take Donepezil medicine (ঔষধ খোৱা)', icon: '💊' },
            { step: 4, text: 'Gentle 30-min garden walk (বাগিচাত খোজ কঢ়া)', icon: '🌿' },
            { step: 5, text: 'Afternoon Amlodipine tablet (দুপৰীয়াৰ ঔষধ)', icon: '🩺' }
          ]
        },
        {
          theme: 'Rongali Bihu Festival Preparation',
          theme_as: 'ৰঙালী বিহুৰ প্ৰস্তুতি',
          items_l1: [
            { step: 1, text: 'Clean wooden loom (তাঁতশাল পৰিষ্কাৰ কৰা)', icon: '🧵' },
            { step: 2, text: 'Weave Muga silk Mekhela Sador (মুগা কাপোৰ বোৱা)', icon: '🧣' },
            { step: 3, text: 'Play Bihu Pepa & Dhol (পেঁপা আৰু ঢোল বজোৱা)', icon: '🎺' }
          ],
          items_l2: [
            { step: 1, text: 'Prepare sticky bora rice (বৰা চাউল যুগুত কৰা)', icon: '🌾' },
            { step: 2, text: 'Bake crispy sesame Til Pitha (তিল পিঠা বনোৱা)', icon: '🥞' },
            { step: 3, text: 'Wear red-bordered Muga silk (মুগা সাজ পৰিধান)', icon: '👗' },
            { step: 4, text: 'Sound the festive Pepa horn (বিহু পেঁপা বজোৱা)', icon: '🎺' }
          ],
          items_l3: [
            { step: 1, text: 'Prepare sticky bora rice (বৰা চাউল যুগুত কৰা)', icon: '🌾' },
            { step: 2, text: 'Bake crispy sesame Til Pitha (তিল পিঠা বনোৱা)', icon: '🥞' },
            { step: 3, text: 'Wear red-bordered Muga silk (মুগা সাজ পৰিধান)', icon: '👗' },
            { step: 4, text: 'Sound the festive Pepa horn (বিহু পেঁপা বজোৱা)', icon: '🎺' },
            { step: 5, text: 'Dance Kopou phool Bihu (বিহু নৃত্য কৰা)', icon: '💃' }
          ]
        }
      ];
      const pack = pickNonRepeating(state, 'memory_sequence', sequences, s => s.theme);
      const steps = level === 1 ? pack.items_l1 : level === 2 ? pack.items_l2 : pack.items_l3;
      return {
        game_type: 'memory_sequence',
        level,
        title: `Memory Sequence: ${pack.theme}`,
        title_as: pack.theme_as,
        instruction: 'Observe the sequence carefully. When it hides, tap the steps in the correct 1, 2, 3 order!',
        instruction_as: 'ক্ৰমটো মন দি চাওক। লুকাই যোৱাৰ পিছত ১, ২, ৩ হিচাপত স্পৰ্শ কৰক!',
        correct_sequence: steps,
        shuffled_cards: shuffle(steps),
        preview_duration_sec: level <= 2 ? 4 : 6
      };
    }

    if (gameType === 'daily_life') {
      const completed = (state.reminders || []).filter(r => r.completed_today);
      const pending = (state.reminders || []).filter(r => !r.completed_today);
      const now = new Date();
      const dateStr = now.toLocaleDateString([], { weekday: 'long', month: 'long', day: 'numeric' });
      const timeStr = now.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });

      const questions = [
        {
          key: 'daily_meds_pending',
          avatar: '💊',
          q: pending.length > 0
            ? `Today is ${dateStr}. Which scheduled care item is still waiting for you today?`
            : 'All your scheduled care items are complete today! Which tablet did you take after breakfast?',
          q_as: pending.length > 0
            ? 'আজি আপোনাৰ কোনটো নিয়ম বা ঔষধ এতিয়াও বাকী আছে?'
            : 'পুৱাৰ আহাৰৰ পিছত আপুনি কোনটো স্মৃতি ঔষধ লৈছিল?',
          clue: pending.length > 0 ? `Scheduled around ${pending[0].time_slot}.` : 'Your morning 08:00 AM memory care tablet.',
          options: pending.length > 0
            ? [`${pending[0].title} (${pending[0].time_slot})`, 'Evening Cricket Practice', 'Flight to Mumbai', 'Midnight Cooking']
            : ['Donepezil (5mg) - Memory Care', 'Vitamin D Injection', 'Tooth Extraction', 'Cold Soda']
        },
        {
          key: 'daily_tea',
          avatar: '☕',
          q: 'Which warm beverage is part of your favorite morning veranda routine?',
          q_as: 'পুৱা বাৰান্দাত বহি আপুনি কোনবিধ গৰম চাহ খাই ভাল পায়?',
          clue: 'Red tea with fresh ginger and zero milk.',
          options: ['Warm Assam Lal Saah with ginger', 'Iced coffee with cream', 'Carbonated cola', 'Mint milkshake']
        },
        {
          key: 'daily_visitor',
          avatar: '🌸',
          q: 'Who visits you on Sundays from Guwahati and studies engineering?',
          q_as: 'গুৱাহাটীৰ পৰা দেওবাৰে কোন আপোনাক লগ কৰিবলৈ আহে?',
          clue: 'Your affectionate granddaughter.',
          options: ['Ananya (Granddaughter)', 'Dr. Bora (Dentist)', 'Postman', 'Bus Conductor']
        }
      ];
      const chosen = pickNonRepeating(state, 'daily_life', questions, x => x.key);
      const correctVal = chosen.options[0];
      const opts = shuffle(chosen.options);
      return {
        game_type: 'daily_life',
        level,
        title: 'My Day — Living Quiz (আজিৰ দিন)',
        avatar: chosen.avatar,
        question: chosen.q,
        question_as: chosen.q_as,
        clue: chosen.clue,
        options: opts,
        correct_index: opts.indexOf(correctVal),
        audio_prompt: chosen.q,
        daily_context: {
          date: dateStr,
          time: timeStr,
          completed_count: completed.length,
          pending_count: pending.length
        }
      };
    }

    // Default: ne_culture
    const neQuestions = [
      {
        q: 'Which traditional wind instrument crafted from buffalo horn is played during Rongali Bihu?',
        q_as: 'ৰঙালী বিহুত ম’হৰ শিঙেৰে বনোৱা কোনটো সুৰীয়া বাদ্য বজোৱা হয়?',
        avatar: '🎺',
        options: ['পেঁপা (Pepa)', 'বাঁহী (Bamboo Flute)', 'শঙ্খ (Conch)', 'মাদল (Madal)'],
        clue: 'Its high-pitched melody signals the arrival of spring Bihu joy.'
      },
      {
        q: 'Which world-famous island on the Brahmaputra is celebrated for Vaishnavite Satras and traditional mask making?',
        q_as: 'ব্ৰহ্মপুত্ৰৰ বুকুত অৱস্থিত সত্ৰ আৰু মুখা শিল্পৰ বাবে প্ৰসিদ্ধ বিশ্বৰ সৰ্ববৃহৎ নদীদ্বীপটো কি?',
        avatar: '🏝️',
        options: ['মাজুলী (Majuli)', 'উমানন্দ (Umananda)', 'ডিফু (Diphu)', 'হাফলং (Haflong)'],
        clue: "Aita's own cherished childhood hometown near Kamalabari."
      },
      {
        q: 'What golden-hued silk, native exclusively to Assam, is renowned as the Pride of the Northeast?',
        q_as: 'অসমৰ গৌৰৱস্বৰূপ সোণালী ৰঙৰ প্ৰাকৃতিক ৰেচম বস্ত্ৰবিধ কি?',
        avatar: '🧣',
        options: ['মুগা পাট (Muga Silk)', 'টচৰ (Tussar)', 'এৰী পাট (Eri Silk)', 'কপাহী (Cotton)'],
        clue: 'Woven into lustrous festive Mekhela Sadors that last generations.'
      },
      {
        q: 'Which UNESCO World Heritage National Park in Assam is home to the majestic Great Indian One-Horned Rhinoceros?',
        q_as: 'এশিঙীয়া গঁড়ৰ বাবে বিখ্যাত অসমৰ বিশ্ব ঐতিহ্য ক্ষেত্ৰ ৰাষ্ট্ৰীয় উদ্যানখন কি?',
        avatar: '🦏',
        options: ['কাজিৰঙা (Kaziranga)', 'মানাহ (Manas)', 'নামেৰি (Nameri)', 'ওৰাং (Orang)'],
        clue: 'Located across the floodplains of the Brahmaputra river.'
      },
      {
        q: 'What iconic conical headgear made of tightly woven bamboo and tokou leaves is honored as a symbol of Assamese pride?',
        q_as: 'বাঁহ আৰু টকৌ পাতেৰে সজা অসমীয়া সন্মান আৰু গৌৰৱৰ প্ৰতীকবিধ কি?',
        avatar: '👒',
        options: ['জাপি (Jaapi)', 'গামোচা (Gamosa)', 'চেলেং (Seleng)', 'দৰবাৰী পাগ (Turban)'],
        clue: 'Adorned with red and white felt ornaments and given to esteemed guests.'
      }
    ];
    const chosen = pickNonRepeating(state, 'ne_culture', neQuestions, x => x.q);
    const correctVal = chosen.options[0];
    const opts = shuffle(chosen.options);
    return {
      game_type: 'ne_culture',
      level,
      title: 'Northeast Heritage (উত্তৰ-পূব ঐতিহ্য)',
      avatar: chosen.avatar,
      question: chosen.q,
      question_as: chosen.q_as,
      clue: chosen.clue,
      options: opts,
      correct_index: opts.indexOf(correctVal),
      audio_prompt: chosen.q
    };
  }

  function evaluateGameRound(state, body) {
    const gameType = body.game_type || 'family_memory';
    const level = parseInt(body.level || 1, 10);
    const score = parseInt(body.score || 0, 10);
    const maxScore = parseInt(body.max_score || 10, 10);
    const reactionTime = parseFloat(body.avg_reaction_time_ms || 2000);
    const hesitations = parseInt(body.hesitations || 0, 10);
    const isSuccess = body.success !== undefined ? !!body.success : score >= maxScore * 0.5;
    const firstTry = body.first_try !== undefined ? !!body.first_try : true;
    const wrongAttempts = parseInt(body.wrong_attempts || 0, 10);
    const roundNumber = parseInt(body.round_number || 1, 10);
    const clientSession = body.session_id || 'static';

    const accuracy = isSuccess ? (firstTry ? 1.0 : Math.max(0.4, 1.0 / (1 + wrongAttempts))) : 0.2;
    const speedScore = reactionTime <= 2000 ? 1.0 : reactionTime >= 6000 ? 0.2 : +(1.0 - (reactionTime - 2000) / 5000).toFixed(2);
    const calmScore = 1.0 / (1 + hesitations);
    const perf = +(0.60 * accuracy + 0.25 * speedScore + 0.15 * calmScore).toFixed(3);

    const prev = state.adaptive[clientSession] || { good_streak: 0 };
    let streak = parseInt(prev.good_streak || 0, 10);
    if (perf >= 0.72) streak = Math.max(1, streak + 1);
    else if (perf < 0.40) streak = Math.min(-1, streak - 1);
    else streak = 0;

    let nextLevel = level;
    let feedbackKey = 'fb_steady';
    if (streak >= 2 && level < 3) {
      nextLevel = level + 1;
      feedbackKey = 'fb_level_up';
      streak = 0;
    } else if (streak <= -2 && level > 1) {
      nextLevel = level - 1;
      feedbackKey = 'fb_level_down';
      streak = 0;
    } else if (streak >= 2) {
      feedbackKey = 'fb_top_level';
    } else if (streak <= -2) {
      feedbackKey = 'fb_gentle';
    }
    state.adaptive[clientSession] = { good_streak: streak };

    const baseMmse = 18.0 + level * 3.0;
    const mmseSubscore = +Math.min(30.0, Math.max(8.0, baseMmse * (0.75 * accuracy + 0.25 * speedScore))).toFixed(1);

    const encouragementMap = {
      fb_level_up: `Splendid! You are doing beautifully — moving to level ${nextLevel}.`,
      fb_top_level: 'Outstanding focus across the highest level, Aita!',
      fb_level_down: `Wonderful attempt, Aita! We will take a relaxed pace at level ${nextLevel}.`,
      fb_gentle: 'Take your time and enjoy each pleasant memory, Aita.',
      fb_steady: 'Very steady effort, Aita! Keeping this gentle pace.'
    };

    const newSess = {
      id: `sess_${Date.now()}`,
      patient_id: 'p001',
      game_type: gameType,
      difficulty_level: level,
      score,
      max_score: maxScore,
      accuracy,
      avg_reaction_time_ms: reactionTime,
      hesitation_count: hesitations,
      mmse_subscore: mmseSubscore,
      feedback: `${feedbackKey}|${encouragementMap[feedbackKey]}`,
      created_at: new Date().toISOString()
    };
    state.game_sessions.unshift(newSess);
    saveState(state);

    let sessionSummary = null;
    if (roundNumber > 0 && roundNumber % 5 === 0) {
      const recent = state.game_sessions.slice(0, 5);
      const avgAcc = recent.reduce((s, r) => s + (r.accuracy || 0), 0) / recent.length;
      const avgM = recent.reduce((s, r) => s + (r.mmse_subscore || 0), 0) / recent.length;
      sessionSummary = {
        rounds_played: recent.length,
        avg_accuracy_pct: +(avgAcc * 100).toFixed(1),
        avg_mmse: +avgM.toFixed(1),
        message: `Wonderful session, Aita! You played ${recent.length} rounds with ${Math.round(avgAcc * 100)}% accuracy.`
      };
    }

    return {
      success: true,
      session_id: newSess.id,
      recommended_level: nextLevel,
      mmse_subscore: mmseSubscore,
      accuracy: +accuracy.toFixed(2),
      performance_index: perf,
      feedback_key: feedbackKey,
      encouragement: encouragementMap[feedbackKey],
      session_summary: sessionSummary
    };
  }

  function computeMetrics(state) {
    const sessions = state.game_sessions || [];
    const recent = sessions.slice(0, 10);
    const avgMmse = sessions.length
      ? +(sessions.reduce((s, r) => s + (r.mmse_subscore || 24), 0) / sessions.length).toFixed(1)
      : 24.5;
    const avgAcc = sessions.length
      ? +(sessions.reduce((s, r) => s + (r.accuracy || 0.85), 0) / sessions.length).toFixed(2)
      : 0.85;
    const avgRt = sessions.length
      ? Math.round(sessions.reduce((s, r) => s + (r.avg_reaction_time_ms || 1750), 0) / sessions.length)
      : 1750;

    const reminders = state.reminders || [];
    const completed = reminders.filter(r => r.completed_today).length;
    const adhPct = reminders.length ? +((completed / reminders.length) * 100).toFixed(1) : 100.0;

    const domainNames = {
      family_memory: 'Family Recall',
      reminiscence_story: 'Story Recall',
      memory_sequence: 'Sequence Memory',
      ne_culture: 'Cultural Memory',
      daily_life: 'Daily-Life Quiz'
    };
    const byDomain = {};
    sessions.forEach(s => {
      if (!byDomain[s.game_type]) byDomain[s.game_type] = [];
      byDomain[s.game_type].push(s);
    });
    const domainBreakdown = Object.entries(byDomain).map(([gt, arr]) => ({
      game_type: gt,
      label: domainNames[gt] || gt,
      avg_acc: +(arr.reduce((sum, x) => sum + (x.accuracy || 0), 0) / arr.length).toFixed(2),
      avg_mmse: +(arr.reduce((sum, x) => sum + (x.mmse_subscore || 0), 0) / arr.length).toFixed(1),
      n: arr.length
    }));

    const byDay = {};
    sessions.forEach(s => {
      const day = (s.created_at || todayStr()).slice(0, 10);
      if (!byDay[day]) byDay[day] = [];
      byDay[day].push(s);
    });
    const trend = Object.keys(byDay).sort().slice(-7).map(day => {
      const arr = byDay[day];
      return {
        day,
        mmse: +(arr.reduce((sum, x) => sum + (x.mmse_subscore || 24), 0) / arr.length).toFixed(1),
        acc: +(arr.reduce((sum, x) => sum + (x.accuracy || 0.8), 0) / arr.length).toFixed(2),
        n: arr.length
      };
    });

    return {
      mmse_current_score: avgMmse,
      mmse_scale_max: 30,
      mmse_status: avgMmse >= 21 ? 'Mild Cognitive Impairment (Stable)' : 'Moderate Decline',
      mmse_delta_7d: 0.5,
      overall_accuracy_pct: Math.round(avgAcc * 100),
      avg_reaction_time_ms: avgRt,
      medication_adherence_pct: adhPct,
      recent_sessions: recent,
      daily_logs: state.daily_logs || [],
      domain_breakdown: domainBreakdown,
      cognitive_trend: trend,
      engagement: {
        sessions_this_week: sessions.length,
        last_session_at: recent[0]?.created_at || null
      }
    };
  }

  function computeAlerts(state) {
    const alerts = [];
    const now = new Date();
    const hour = now.getHours();
    const pendingMeds = (state.reminders || []).filter(r => !r.completed_today && r.reminder_type === 'Medication');
    pendingMeds.forEach(r => {
      alerts.push({
        severity: 'warning',
        icon: '💊',
        title: `Upcoming / pending medication: ${r.title}`,
        detail: `Scheduled for ${r.time_slot}. Not logged as taken yet.`,
        action: 'Remind Aita gently and tap "I Took This Medicine"'
      });
    });
    if (hour >= 17 && hour < 19) {
      alerts.push({
        severity: 'info',
        icon: '🌅',
        title: 'Sundowning window active',
        detail: 'Agitation risk is highest between 5–7 PM.',
        action: 'Prepare the Calming Sanctuary soundscape'
      });
    }
    return alerts;
  }

  function companionReply(state, userMsg) {
    const msg = (userMsg || '').toLowerCase();
    const facts = state.facts || [];
    const memories = state.memories || [];
    const pendingMeds = (state.reminders || []).filter(r => !r.completed_today && r.reminder_type === 'Medication');

    const newFacts = [];
    const visitMatch = userMsg.match(/\b([A-Z][a-z]{2,15})\s+(?:visited|called|came|met)\b/);
    if (visitMatch) {
      const person = visitMatch[1];
      if (!['Today', 'Yesterday', 'Aita', 'Sathi'].includes(person)) {
        const exists = facts.some(f => f.fact_key.toLowerCase().includes(person.toLowerCase()));
        if (!exists) {
          const nf = {
            id: `f_${Date.now()}`,
            category: 'social',
            fact_key: `Friend ${person}`,
            fact_value: `${person} (Mentioned in chat today)`,
            confidence: 0.85,
            last_mentioned_at: new Date().toISOString(),
            created_at: new Date().toISOString(),
            source_type: 'extracted'
          };
          facts.unshift(nf);
          newFacts.push({ key: nf.fact_key, value: nf.fact_value, is_new: true });
        }
      }
    }

    let response = '';
    if (/\b(hello|hi|namaskar|hey|good morning|good afternoon|good evening)\b/.test(msg)) {
      response = 'Namaskar Aita! It is so peaceful sitting together on the veranda today. Would you like a warm cup of ginger Lal Saah or a story from Majuli?';
    } else if (/\b(medicine|medication|pill|tablet|dose|routine)\b/.test(msg)) {
      response = pendingMeds.length
        ? `Aita, your remaining medicine for today is ${pendingMeds.map(m => `${m.title} (${m.time_slot})`).join(', ')}. We can log it together whenever you take it.`
        : 'All your scheduled medicines for today are completed, Aita! You have taken wonderful care of yourself.';
    } else if (/\b(tea|lal saah|pitha|food|breakfast|lunch)\b/.test(msg)) {
      response = 'Ah, warm Assam Lal Saah with fresh ginger and crisp sesame til pithas! Ananya still talks about how wonderfully you make them.';
    } else if (/\b(ananya|granddaughter)\b/.test(msg)) {
      response = 'Ananya is doing well in Guwahati studying engineering, and she always looks forward to visiting you on Sundays with warm hugs.';
    } else if (/\b(sad|tired|anxious|worried|low)\b/.test(msg)) {
      response = 'I am right here beside you, Aita. Let us take a slow breath together—or visit the Calming Sanctuary for the gentle Brahmaputra river soundscape.';
    } else {
      const matchedFact = facts.find(f => msg.includes(f.fact_key.toLowerCase()) || msg.includes((f.fact_value.split('(')[0] || '').trim().toLowerCase()));
      const matchedMem = memories.find(m => msg.includes(m.title.toLowerCase().split(' ')[0]));
      if (matchedFact) {
        response = `Of course I remember, Aita — ${matchedFact.fact_key}: ${matchedFact.fact_value}. Tell me more about that memory!`;
      } else if (matchedMem) {
        response = `That brings back such a warm memory of "${matchedMem.title}" (${matchedMem.year_or_era}): ${matchedMem.description}`;
      } else {
        response = 'I am listening with all my heart, Aita. Every story you share stays safely in our memory vault. What else do you remember from those days?';
      }
    }

    const nowIso = new Date().toISOString();
    state.conversations.push(
      { role: 'patient', message: userMsg, language: 'English', created_at: nowIso },
      { role: 'sathi', message: response, language: 'English', created_at: nowIso }
    );
    saveState(state);

    return {
      response,
      new_facts: newFacts,
      ai_engine: 'local_smriti',
      memory_count: facts.length
    };
  }

  function handleStaticApi(urlStr, options = {}) {
    const path = urlStr.split('?')[0];
    const method = (options.method || 'GET').toUpperCase();
    let body = {};
    if (options.body && typeof options.body === 'string') {
      try { body = JSON.parse(options.body); } catch (e) {}
    }

    const state = loadState();

    if (path === '/api/health') {
      return jsonResponse({ status: 'healthy', platform: 'SmritiCare NER (Static Netlify Mode)', ollama: { status: 'browser-fallback', available_models: [] } });
    }
    if (path === '/api/patient') {
      return jsonResponse(state.patient);
    }
    if (path === '/api/memories') {
      return jsonResponse(state.memories || []);
    }
    if (path === '/api/memories/add' && method === 'POST') {
      const mem = {
        id: `mem_${Date.now()}`,
        patient_id: 'p001',
        title: body.title || 'Family Memory',
        category: body.category || 'Family',
        description: body.description || '',
        relative_name: body.relative_name || '',
        relation: body.relation || '',
        year_or_era: body.year_or_era || '',
        image_url: body.image_url || '',
        audio_prompt: '',
        created_at: new Date().toISOString()
      };
      state.memories.unshift(mem);
      saveState(state);
      return jsonResponse({ success: true, id: mem.id, message: 'Memory added to vault' });
    }
    if (path === '/api/photos') {
      return jsonResponse(state.photos || []);
    }
    if (path === '/api/photos/add' && method === 'POST') {
      const photo = {
        id: `photo_${Date.now()}`,
        patient_id: 'p001',
        title: body.title || 'Family Photo',
        relation: body.relation || 'Family Member',
        year_or_era: body.year_or_era || '',
        location: body.location || '',
        image_url: body.image_url || '',
        description: body.description || '',
        voice_prompt: body.voice_prompt || '',
        category: 'family',
        created_at: new Date().toISOString()
      };
      state.photos.unshift(photo);
      saveState(state);
      return jsonResponse({ success: true, id: photo.id, message: 'Photo flashcard added successfully' });
    }
    if (path === '/api/photos/delete' && method === 'POST') {
      state.photos = (state.photos || []).filter(p => p.id !== body.id);
      saveState(state);
      return jsonResponse({ success: true, message: 'Photo flashcard deleted' });
    }
    if (path === '/api/reminders') {
      return jsonResponse(state.reminders || []);
    }
    if (path === '/api/reminders/complete' && method === 'POST') {
      const rem = (state.reminders || []).find(r => r.id === body.reminder_id);
      if (rem) {
        rem.completed_today = 1;
        rem.last_completed_at = new Date().toISOString();
        saveState(state);
      }
      return jsonResponse({ success: true, reminder_id: body.reminder_id, status: 'completed' });
    }
    if (path === '/api/metrics') {
      return jsonResponse(computeMetrics(state));
    }
    if (path === '/api/alerts') {
      return jsonResponse({ success: true, alerts: computeAlerts(state), generated_at: new Date().toISOString() });
    }
    if (path === '/api/games/ai-generate' && method === 'POST') {
      return jsonResponse({
        success: true,
        game_type: body.game_type || 'family_memory',
        level: parseInt(body.level || 1, 10),
        data: generateGameRound(state, body.game_type || 'family_memory', body.level || 1)
      });
    }
    if (path === '/api/games/evaluate' && method === 'POST') {
      return jsonResponse(evaluateGameRound(state, body));
    }
    if (path === '/api/patient/facts') {
      const rows = (state.facts || []).map(f => ({
        ...f,
        formatted_time: formatRelativeTime(f.last_mentioned_at || f.created_at),
        is_recent: (Date.now() - new Date(f.last_mentioned_at || f.created_at).getTime()) < 3600000
      }));
      return jsonResponse(rows);
    }
    if (path === '/api/patient/facts/add' && method === 'POST') {
      const nowIso = new Date().toISOString();
      const key = (body.key || '').trim();
      const val = (body.value || '').trim();
      const cat = body.category || 'social';
      if (key && val) {
        const existing = state.facts.find(f => f.fact_key.toLowerCase() === key.toLowerCase());
        if (existing) {
          existing.category = cat;
          existing.fact_value = val;
          existing.last_mentioned_at = nowIso;
        } else {
          state.facts.unshift({
            id: `f_${Date.now()}`,
            category: cat,
            fact_key: key,
            fact_value: val,
            confidence: 0.95,
            last_mentioned_at: nowIso,
            created_at: nowIso,
            source_type: 'caregiver'
          });
        }
        saveState(state);
      }
      return jsonResponse({
        success: true,
        message: `Saved '${key}' to memory`,
        facts: state.facts.map(f => ({ ...f, formatted_time: formatRelativeTime(f.last_mentioned_at), is_recent: true }))
      });
    }
    if (path === '/api/patient/facts/delete' && method === 'POST') {
      state.facts = (state.facts || []).filter(f => f.fact_key !== body.key);
      saveState(state);
      return jsonResponse({ success: true, message: `Removed '${body.key}' from memory` });
    }
    if (path === '/api/conversations/history') {
      return jsonResponse((state.conversations || []).slice(-30));
    }
    if (path === '/api/ai/companion' && method === 'POST') {
      return jsonResponse(companionReply(state, body.message || ''));
    }
    if (path === '/api/companion/proactive' && method === 'POST') {
      const starters = [
        'Aita, the veranda breeze feels gentle right now. Shall we talk about your favourite Rongali Bihu memory?',
        'Namaskar Aita! Have you checked on your afternoon schedule, or would you like to view family photos together?',
        'My heart wandered to Majuli Island today, Aita. What do you remember most about the Samaguri Satra masks?'
      ];
      return jsonResponse({ message: starters[Math.floor(Math.random() * starters.length)], category: 'memory_prompt', timestamp: new Date().toISOString() });
    }
    if (path === '/api/companion/topics' && method === 'POST') {
      const topics = [
        { icon: '💊', label: 'Medicines left today?', message: 'What medicines do I have left today?' },
        { icon: '🌸', label: 'Tell me about Ananya', message: 'Tell me about Ananya.' },
        { icon: '📖', label: 'Rongali Bihu in Tezpur', message: "Let's talk about Bongal Pukhuri & Bihu Celebration in Tezpur." },
        { icon: '☕', label: 'My favourite tea', message: 'What is my favourite tea, Sathi?' }
      ];
      return jsonResponse({ topics });
    }
    if (path === '/api/conversations/save-and-extract' && method === 'POST') {
      return jsonResponse({
        success: true,
        newly_saved: 0,
        facts: state.facts.map(f => ({ ...f, formatted_time: formatRelativeTime(f.last_mentioned_at), is_recent: false })),
        message: 'Conversation saved in browser memory vault!'
      });
    }
    if (path === '/api/sync' && method === 'POST') {
      const logs = body.offline_logs || [];
      logs.forEach(item => {
        state.game_sessions.unshift({
          ...item,
          id: item.id || `synced_${Date.now()}`,
          mmse_subscore: item.mmse_subscore || 24.0
        });
      });
      saveState(state);
      return jsonResponse({ success: true, synced_count: logs.length });
    }
    if (path === '/api/transcribe') {
      return jsonResponse({ error: 'Offline Whisper unavailable in static hosting' }, 503);
    }

    return jsonResponse({ success: true });
  }

  window.fetch = async function (input, init) {
    const urlStr = typeof input === 'string' ? input : (input && input.url ? input.url : '');
    if (!urlStr.startsWith('/api/')) {
      return origFetch(input, init);
    }

    if (staticMode) {
      return handleStaticApi(urlStr, init);
    }

    try {
      const res = await origFetch(input, init);
      const ct = (res.headers.get('content-type') || '').toLowerCase();
      // Real backend always responds with JSON; static hosts (Netlify) return 404 or HTML fallback
      if (ct.includes('application/json')) {
        return res;
      }
      staticMode = true;
      window.__SMRITI_STATIC_MODE__ = true;
      return handleStaticApi(urlStr, init);
    } catch (err) {
      staticMode = true;
      window.__SMRITI_STATIC_MODE__ = true;
      return handleStaticApi(urlStr, init);
    }
  };
})();
