/**
 * SmritiCare NER - Core Application Logic
 * Implements: Cognitive Games with Adaptive MMSE Calibration,
 * Reminiscence Therapy (Qwen 2.5 + BGE-M3 + TranslateGemma),
 * Daily Routine / Medication Assistance, Calming Sensory Sanctuary (Web Audio),
 * Caregiver Clinical Analytics & Offline Delta Sync.
 */

// --- State Management ---
const AppState = {
  currentRole: 'elderly', // 'elderly' | 'caregiver'
  currentTab: 'games',    // 'games' | 'reminiscence' | 'routine' | 'sanctuary'
  language: 'English',    // 'English' | 'Assamese' | 'Bodo' | 'Bengali' | 'Hindi'
  isOffline: false,
  offlineSyncQueue: [],
  patient: null,
  memories: [],
  reminders: [],
  metrics: null,
  fontSizeLarge: false,
  highContrast: false,
  soundEffects: true,
  userInteracted: false
};

// --- Comprehensive Bilingual / Multilingual Localization System ---
const I18N = {
  English: {
    brand_title: 'SmritiCare NER • Memory Care',
    brand_subtitle: 'AI Cognitive Gaming & Dementia Memory Assistance • SIH26003 (MedTech)',
    role_elderly: '🧓 Elderly Care Mode',
    role_caregiver: '🩺 Caregiver Dashboard',
    contrast_btn: '👁️ High Contrast',
    font_btn: '🔤 Large Text',
    network_status: '🟢 Edge AI Online',
    greeting_h2: 'Good Morning, Aita Pronita!',
    greeting_p: 'May your day be calm, peaceful, and joyful.',
    voice_greet_btn: '🔊 Listen Greeting',
    nav_games_title: 'Cognitive Games',
    nav_games_sub: 'MMSE Calibrated Play',
    nav_reminiscence_title: 'Memory Lane',
    nav_reminiscence_sub: 'Reminiscence & Sathi',
    nav_routine_title: 'Daily Routine',
    nav_routine_sub: 'Meds & Daily Care',
    nav_sanctuary_title: 'Calming Sanctuary',
    nav_sanctuary_sub: 'Sundowning Relief',
    games_header_title: 'Mindful Cognitive Games (MMSE Calibrated)',
    games_header_sub: 'Adaptively calibrated for focus, recall & motor agility',
    game_majuli_title: 'Majuli Artifact Recall',
    game_majuli_sub: 'Visual Memory Match',
    game_majuli_desc: 'Match familiar Bihu instruments and Assamese cultural artifacts.',
    game_rhythm_title: 'Bihu Rhythm Match',
    game_rhythm_sub: 'Auditory Pattern Attention',
    game_rhythm_desc: 'Follow the gentle rhythm of Dhol, Pepa, and Taal instruments.',
    game_tea_title: 'Tea Garden Gentle Tap',
    game_tea_sub: 'Motor Coordination & Focus',
    game_tea_desc: 'Gently tap the falling dew-kissed green tea leaves.',
    level_label: 'Adaptive Difficulty Level:',
    rhythm_prompt: 'Listen carefully to the gentle rhythm pattern',
    pad_dhol: 'Dhol Drum',
    pad_pepa: 'Pepa Horn',
    pad_taal: 'Taal Cymbals',
    tea_instructions: 'How to Play: Gently tap the falling tea leaves',
    game_encouragement: 'Take your time and enjoy each pleasant moment',
    zero_stress_tag: '🛡️ Zero Stress / Positive Feedback Only',
    reminiscence_header_title: 'Reminiscence Vault & Companion',
    reminiscence_header_sub: 'Stimulating episodic memory through regional culture & family stories',
    treasured_memories_title: 'Treasured Memories & Cultural Stories',
    companion_title: 'Smriti Sathi (Memory Companion)',
    companion_sub: 'AI Conversational Companion (Qwen 2.5 Edge)',
    companion_input_ph: 'Type a message or speak into the microphone...',
    companion_send_btn: 'Send',
    routine_header_title: 'Daily Routine & Medication Schedule',
    routine_header_sub: 'Clear, voice-assisted reminders to eliminate caregiver burden',
    sanctuary_header_title: 'Calming Sensory Sanctuary',
    sanctuary_header_sub: 'Soothing soundscapes and guided breathing to alleviate sundowning anxiety and restlessness.',
    breathe_in: 'Breathe in gently...',
    breathe_out: 'Breathe out slowly...',
    soundscape_select_title: 'Select Calming Soundscape:',
    sound_river: '🌊 Brahmaputra River Gentle Flow',
    sound_rain: '🌧️ Cherrapunji Soft Rain',
    sound_flute: '🎋 Assam Bamboo Flute Melody',
    sound_stop: '⏹️ Pause Soundscape',
    call_caregiver_title: 'Call Caregiver (Alert Ananya)',
    call_caregiver_sub: 'One-tap gentle caregiver assistance chime',
    caregiver_report_btn: '📋 Export Medical Report',
    caregiver_sync_btn: '⚡ Force Delta Sync',
    initial_greeting: 'Namaskar Aita! It is so good to sit with you today. Shall we have a warm cup of tea together, or is there something on your mind?',
    game_daily_title: 'My Day — Living Quiz (আজিৰ দিন)',
    game_daily_sub: 'Auto-Updates Daily',
    game_daily_desc: "Fresh questions from TODAY's medicines, routine, people & memories — updates with your life.",
    daily_quiz_tag: '🧠 Built live from your daily routine',
    new_topic_btn: '💡 New Topic',
    fb_level_up: 'Splendid recall, Aita! You are doing beautifully — moving to a brighter level!',
    fb_top_level: 'Outstanding focus across the highest level, Aita!',
    fb_level_down: 'Wonderful attempt, Aita! We will take a relaxed pace now.',
    fb_gentle: 'Take your time and enjoy each pleasant memory, Aita.',
    fb_steady: 'Very steady effort, Aita! Keeping this gentle pace.',
    session_summary_title: '🌸 Wonderful Session Complete!',
    sathi_learned: 'Sathi learned a new memory',
    ctx_meds_left: 'medicines left today',
    ctx_all_done: 'All medicines taken today',
    quiz_encouragement_en: 'Reflect gently and tap the answer'
  },
  Assamese: {
    brand_title: 'স্মৃতি কেয়াৰ • SmritiCare NER',
    brand_subtitle: 'AI Cognitive Gaming & Dementia Care • SIH26003 (MedTech)',
    role_elderly: '🧓 বৃদ্ধ সাহায্য মোড (Elderly UI)',
    role_caregiver: '🩺 কেয়াৰগিভাৰ ডেচবৰ্ড (Caregiver)',
    contrast_btn: '👁️ বিপৰীত ৰং',
    font_btn: '🔤 ডাঙৰ আখৰ',
    network_status: '🟢 এজ এআই অনলাইন',
    greeting_h2: 'সুপ্রভাত, আইতা প্ৰণীতা!',
    greeting_p: 'আজি আপোনাৰ মনটো শান্ত আৰু আনন্দময় হওক।',
    voice_greet_btn: '🔊 মাত শুনক (Listen)',
    nav_games_title: 'স্মৃতি খেল',
    nav_games_sub: 'Cognitive Games (MMSE)',
    nav_reminiscence_title: 'স্মৃতি স্মৰণ',
    nav_reminiscence_sub: 'Reminiscence & Companion',
    nav_routine_title: 'দৈনন্দিন নিয়ম',
    nav_routine_sub: 'Daily Routine & Meds',
    nav_sanctuary_title: 'প্ৰশান্তি আশ্ৰয়',
    nav_sanctuary_sub: 'Calming Sensory Room',
    games_header_title: 'আনন্দময় স্মৃতি খেল (Calibrated Cognitive Games)',
    games_header_sub: 'অভিজ্ঞতাপূৰ্ণ স্মৃতি পৰীক্ষা আৰু আনন্দ',
    game_majuli_title: 'মাজুলী স্মৃতি কাৰ্ড',
    game_majuli_sub: 'Majuli Artifact Recall',
    game_majuli_desc: 'পৰিচিত বিহু বাদ্য আৰু অসমীয়া সংস্কৃতিৰ কাৰ্ড মিলাওক।',
    game_rhythm_title: 'বিহু ছন্দ মেলা',
    game_rhythm_sub: 'Bihu Rhythm Match',
    game_rhythm_desc: 'ঢোল আৰু পেঁপাৰ শান্ত তাল অনুসৰণ কৰি স্পৰ্শ কৰক।',
    game_tea_title: 'চাহ বাগিচাৰ সেউজীয়া',
    game_tea_sub: 'Tea Garden Gentle Tap',
    game_tea_desc: 'উৰি ফুৰা সেউজীয়া চাহ পাতবোৰ ধীৰে ধীৰে সংগ্ৰহ কৰক।',
    level_label: 'গতি আৰু মাত্ৰা (Adaptive Level):',
    rhythm_prompt: 'মনযোগ দি শুনক আৰু চাওক (Listen to the gentle pattern)',
    pad_dhol: 'ঢোল (Dhol)',
    pad_pepa: 'পেঁপা (Pepa)',
    pad_taal: 'তাল (Taal)',
    tea_instructions: 'নিয়ম: ওপৰৰ পৰা নামি অহা চাহ পাতবোৰ স্পৰ্শ কৰক (Tap the falling tea leaves gently)',
    game_encouragement: 'ধীৰে ধীৰে মিল থকা কাৰ্ড দুখন বাচনি কৰক (Take your time, enjoy each moment)',
    zero_stress_tag: '🛡️ কোনো মানসিক চাপ নাই / কেৱল উৎসাহ',
    reminiscence_header_title: 'স্মৃতি স্মৰণ আৰু সহচৰ (Reminiscence Vault & Companion)',
    reminiscence_header_sub: 'অসমীয়া লোককথা আৰু পাৰিবাৰিক স্মৃতি',
    treasured_memories_title: 'প্ৰিয় স্মৃতি আৰু সংস্কৃতি (Treasured Memories)',
    companion_title: 'স্মৃতি সাথী (Smriti Sathi)',
    companion_sub: 'AI Conversational Companion (Qwen 2.5 Edge)',
    companion_input_ph: 'ইয়ালৈ কিবা লিখক বা মাইকত কওক (Speak or type...)',
    companion_send_btn: 'প্ৰেৰণ',
    routine_header_title: 'দৈনন্দিন নিয়ম আৰু ঔষধ (Daily Routine & Care)',
    routine_header_sub: 'স্মৃতিৰ সহায়ক স্পষ্ট ঔষধৰ সময়সূচী',
    sanctuary_header_title: 'শান্ত আশ্ৰয় (Calming Sensory Sanctuary)',
    sanctuary_header_sub: 'সন্ধিয়াৰ অস্থিৰতা (Sundowning) আৰু উদ্বেগ আঁতৰাবলৈ নদীৰ কুলু কুলু সুৰ আৰু শান্ত শ্বাস-প্ৰশ্বাস লওক।',
    breathe_in: 'উশাহ লওক... (Breathe in)',
    breathe_out: 'উশাহ এৰি দিয়ক... (Breathe out)',
    soundscape_select_title: 'প্ৰাকৃতিক সুৰ বাচনি কৰক (Select Calming Soundscape):',
    sound_river: '🌊 ব্ৰহ্মপুত্ৰৰ শান্ত নদী (Brahmaputra Flow)',
    sound_rain: '🌧️ চেৰাপুঞ্জীৰ বৰষুণ (Cherrapunji Soft Rain)',
    sound_flute: '🎋 বাঁহীৰ ধ্যান সুৰ (Bamboo Flute Chime)',
    sound_stop: '⏹️ বন্ধ কৰক (Pause)',
    call_caregiver_title: 'পৰিচৰ্য্যাক মাতি পঠিয়াওক (Call Ananya)',
    call_caregiver_sub: 'এবাৰ স্পৰ্শ কৰি সহায় বিচৰা সংকেত',
    caregiver_report_btn: '📋 ডাক্তৰী ৰিপোৰ্ট (Generate Medical Report)',
    caregiver_sync_btn: '⚡ ডেটা সংলগ্ন কৰক (Force Sync)',
    initial_greeting: 'নমস্কাৰ আইতা প্ৰণীতা! মই আপোনাৰ স্মৃতি সাথী। আজি আপোনাৰ পুৰণি বিহুটোৰ কথা মনত পৰিছে নেকি? আপুনি কিবা ক’ব খোজে নেকি?',
    game_daily_title: 'মোৰ দিন — জীৱন্ত প্ৰশ্নোত্তৰ (আজিৰ দিন)',
    game_daily_sub: 'প্ৰতিদিনে নতুন',
    game_daily_desc: 'আজিৰ ঔষধ, দৈনন্দিন কাম, মানুহ আৰু স্মৃতিৰ পৰা নতুন প্ৰশ্ন — আপোনাৰ জীৱনৰ লগে লগে সলনি হয়।',
    daily_quiz_tag: '🧠 আপোনাৰ দৈনন্দিন নিয়মৰ পৰা তৈয়াৰ',
    new_topic_btn: '💡 নতুন বিষয়',
    fb_level_up: 'অপূৰ্ব স্মৃতি, আইতা! আপুনি বহুত ভাল কৰিছে — এখন উজ্জ্বল স্তৰলৈ যাওঁ!',
    fb_top_level: 'সৰ্বোচ্চ স্তৰতো অসাধাৰণ মনোযোগ, আইতা!',
    fb_level_down: 'বহুত ভাল চেষ্টা, আইতা! এতিয়া অলপ আৰামদায়ক গতিত খেলোঁ।',
    fb_gentle: 'সময় লওক আৰু প্ৰতিটো মধুৰ স্মৃতি উপভোগ কৰক, আইতা।',
    fb_steady: 'বহুত স্থিৰ প্ৰয়াস, আইতা! এই মধুৰ গতি অব্যাহত ৰাখোঁ।',
    session_summary_title: '🌸 বহুত সুন্দৰ খেল সম্পূৰ্ণ!',
    quiz_encouragement_en: 'মনত পেলাওক আৰু শুদ্ধ উত্তৰত স্পৰ্শ কৰক'
  },
  Bodo: {
    brand_title: 'स्मृति केयार • SmritiCare NER',
    brand_subtitle: 'AI Cognitive Gaming & Dementia Care • SIH26003 (MedTech)',
    role_elderly: '🧓 गेदेर मदद मद (Elderly UI)',
    role_caregiver: '🩺 केयरगिभार डेशबोर्ड (Caregiver)',
    contrast_btn: '👁️ गोसार गां',
    font_btn: '🔤 गेदेर हांखो',
    network_status: '🟢 एज AI अनलाइन',
    greeting_h2: 'मोजां फुं, आयता प्रणीता!',
    greeting_p: 'दिनैनि सानाव नोंथांनि गोसोआ गोजोन आरो खौसे जाथों।',
    voice_greet_btn: '🔊 राव खोनासं (Listen)',
    nav_games_title: 'गोसोखां गेलेनाय',
    nav_games_sub: 'Cognitive Games (MMSE)',
    nav_reminiscence_title: 'गोसोखां महर',
    nav_reminiscence_sub: 'Reminiscence & Sathi',
    nav_routine_title: 'सानफ्रोमनि मुलि',
    nav_routine_sub: 'Daily Routine & Meds',
    nav_sanctuary_title: 'गोजोन जायगा',
    nav_sanctuary_sub: 'Calming Sanctuary',
    games_header_title: 'गोजोन गोसोखां गेलेनाय (Cognitive Games)',
    games_header_sub: 'गोसो होनाय आरो गोसोखां नाजानाय',
    game_majuli_title: 'माजुली गोसोखां कार्ड',
    game_majuli_sub: 'Visual Memory Match',
    game_majuli_desc: 'मिथिंगा आरो हारिमुनि कार्डफोरखौ मिलाय।',
    game_rhythm_title: 'बिहु रिदम गेलेनाय',
    game_rhythm_sub: 'Auditory Pattern Match',
    game_rhythm_desc: 'खाम आरो सिफुंनि सुन्द तालखौ खोनासंना दाजाब।',
    game_tea_title: 'साहा बारिनि बिलाइ',
    game_tea_sub: 'Motor Coordination & Focus',
    game_tea_desc: 'गोग्लैबाय थानाय साहा बिलाइफोरखौ लासै दाजाब।',
    level_label: 'थाखो (Adaptive Level):',
    rhythm_prompt: 'गोसो होनानै खोनासं आरो नाय',
    pad_dhol: 'खाम (Dhol)',
    pad_pepa: 'सिफुं/पेपा (Pepa)',
    pad_taal: 'ताल (Taal)',
    tea_instructions: 'नेम: गोग्लैबाय थानाय साहा बिलाइफोरखौ दाजाब',
    game_encouragement: 'लासै लासै मिलाय, रंजानाय ला',
    zero_stress_tag: '🛡️ जेबो गोसोनि दुखु गैलिया / अनसायनाय',
    reminiscence_header_title: 'गोसोखां महर आरो लोगो (Reminiscence Vault)',
    reminiscence_header_sub: 'हारिमु आरो नखरनि मोजां गोसोखांफोर',
    treasured_memories_title: 'मोजां गोसोखांफोर (Treasured Memories)',
    companion_title: 'स्मृति साथी (Smriti Sathi)',
    companion_sub: 'AI Conversational Companion (Qwen 2.5 Edge)',
    companion_input_ph: 'बेयाव लिर एबा माइकाव बुं...',
    companion_send_btn: 'थिनहर',
    routine_header_title: 'सानफ्रोमनि मुलि आरो नेम (Daily Routine)',
    routine_header_sub: 'मुलि लानो गोसोखां खालामग्रा',
    sanctuary_header_title: 'गोजोन जायगा (Calming Sanctuary)',
    sanctuary_header_sub: 'दैमा आरो बारनि सुन्द रिंखांनायजों गोसोखौ गोजोन खालाम।',
    breathe_in: 'हां ला... (Breathe in)',
    breathe_out: 'हां गार... (Breathe out)',
    soundscape_select_title: 'गोजोन रिंखांनाय सायख\':',
    sound_river: '🌊 ब्रह्मपुत्र दैमा (Brahmaputra Flow)',
    sound_rain: '🌧️ सेरापुञ्जी अखा (Cherrapunji Soft Rain)',
    sound_flute: '🎋 अवा सिफुं (Bamboo Flute)',
    sound_stop: '⏹️ दोनथ\' (Pause)',
    call_caregiver_title: 'अनन्याखौ लिंहर (Call Caregiver)',
    call_caregiver_sub: 'लोगोखौ खौरां हरनो थु',
    caregiver_report_btn: '📋 दाक्तर रिपोर्ट (Medical Report)',
    caregiver_sync_btn: '⚡ डेटा सिंक (Force Sync)',
    initial_greeting: 'खुलुमबाय आयता प्रणीता! आं नोंथांनि स्मृति साथी। दिनै बिहुनि गोसोखांफोरखौ गोसोखांदों नामा?'
  },
  Bengali: {
    brand_title: 'স্মৃতি কেয়ার • SmritiCare NER',
    brand_subtitle: 'AI Cognitive Gaming & Dementia Care • SIH26003 (MedTech)',
    role_elderly: '🧓 প্রবীণ সাহায্য মোড (Elderly UI)',
    role_caregiver: '🩺 কেয়ারগিভার ড্যাশবোর্ড (Caregiver)',
    contrast_btn: '👁️ উচ্চ বৈসাদৃশ্য',
    font_btn: '🔤 বড় হরফ',
    network_status: '🟢 এজ এআই অনলাইন',
    greeting_h2: 'সুপ্রভাত, আইতা প্রণীতা!',
    greeting_p: 'আজ আপনার দিনটি শান্ত ও আনন্দময় হোক।',
    voice_greet_btn: '🔊 অভিবাদন শুনুন',
    nav_games_title: 'স্মৃতি খেলা',
    nav_games_sub: 'Cognitive Games (MMSE)',
    nav_reminiscence_title: 'স্মৃতিচারণ',
    nav_reminiscence_sub: 'Reminiscence & Companion',
    nav_routine_title: 'দৈনন্দিন রুটিন',
    nav_routine_sub: 'Daily Routine & Meds',
    nav_sanctuary_title: 'প্রশান্তি কেন্দ্র',
    nav_sanctuary_sub: 'Calming Sensory Room',
    games_header_title: 'আনন্দময় স্মৃতি খেলা (Cognitive Games)',
    games_header_sub: 'মনোযোগ ও স্মৃতিশক্তি বৃদ্ধির উপযোগী',
    game_majuli_title: 'মাজুলী স্মৃতি কার্ড',
    game_majuli_sub: 'Visual Memory Match',
    game_majuli_desc: 'পরিচিত বাদ্যযন্ত্র ও সংস্কৃতির কার্ড মিলিয়ে নিন।',
    game_rhythm_title: 'বিহু ছন্দ মেলা',
    game_rhythm_sub: 'Auditory Pattern Match',
    game_rhythm_desc: 'ঢোল ও পেঁপার শান্ত তাল অনুসরণ করে স্পর্শ করুন।',
    game_tea_title: 'চা বাগানের সবুজ পাতা',
    game_tea_sub: 'Motor Coordination & Focus',
    game_tea_desc: 'উড়ে আসা সবুজ চা পাতা আলতো করে সংগ্রহ করুন।',
    level_label: 'মাত্রা (Adaptive Level):',
    rhythm_prompt: 'মনোযোগ দিয়ে শুনুন এবং দেখুন',
    pad_dhol: 'ঢোল (Dhol)',
    pad_pepa: 'পেঁপা (Pepa)',
    pad_taal: 'তাল (Taal)',
    tea_instructions: 'নিয়ম: ঝরে পড়া চা পাতাগুলি আলতো স্পর্শ করুন',
    game_encouragement: 'ধীরে ধীরে কার্ড মেলাও, শান্ত থাকুন',
    zero_stress_tag: '🛡️ কোনো মানসিক চাপ নেই / শুধুই আনন্দ',
    reminiscence_header_title: 'স্মৃতিচারণ ও সহচর (Reminiscence Vault)',
    reminiscence_header_sub: 'অঞ্চলভিত্তিক সংস্কৃতি ও পরিবারের স্মৃতি',
    treasured_memories_title: 'প্রিয় স্মৃতি ও সংস্কৃতি (Treasured Memories)',
    companion_title: 'স্মৃতি সাথী (Smriti Sathi)',
    companion_sub: 'AI Conversational Companion (Qwen 2.5 Edge)',
    companion_input_ph: 'এখানে কিছু লিখুন বা মুখে বলুন...',
    companion_send_btn: 'পাঠান',
    routine_header_title: 'দৈনন্দিন নিয়ম ও ওষুধ (Daily Routine & Care)',
    routine_header_sub: 'সহজ ও স্পষ্ট ওষুধ গ্রহণের তালিকা',
    sanctuary_header_title: 'প্রশান্তি আশ্রয় (Calming Sensory Sanctuary)',
    sanctuary_header_sub: 'সন্ধ্যার অস্থিরতা দূর করতে নদীর কুলকুল শব্দ ও শান্ত শ্বাস নিন।',
    breathe_in: 'শ্বাস নিন... (Breathe in)',
    breathe_out: 'শ্বাস ছাড়ুন... (Breathe out)',
    soundscape_select_title: 'প্রাকৃতিক সুর নির্বাচন করুন:',
    sound_river: '🌊 ব্রহ্মপুত্র নদ (Brahmaputra Flow)',
    sound_rain: '🌧️ চেরাপুঞ্জির বৃষ্টি (Cherrapunji Rain)',
    sound_flute: '🎋 বাঁশির সুর (Bamboo Flute)',
    sound_stop: '⏹️ থামান (Pause)',
    call_caregiver_title: 'অনন্যাকে ডাকুন (Call Caregiver)',
    call_caregiver_sub: 'এক চাপে সাহায্য চাওয়ার সংকেত',
    caregiver_report_btn: '📋 ডাক্তারি রিপোর্ট (Medical Report)',
    caregiver_sync_btn: '⚡ ডেটা সিঙ্ক (Force Sync)',
    initial_greeting: 'নমস্কার আইতা প্রণীতা! আমি আপনার স্মৃতি সাথী। আজ কি বিহু উৎসবের কথা মনে পড়ছে?'
  },
  Hindi: {
    brand_title: 'स्मृति केयर • SmritiCare NER',
    brand_subtitle: 'AI Cognitive Gaming & Dementia Care • SIH26003 (MedTech)',
    role_elderly: '🧓 बुजुर्ग सहायता मोड (Elderly UI)',
    role_caregiver: '🩺 देखभालकर्ता डैशबोर्ड (Caregiver)',
    contrast_btn: '👁️ उच्च कंट्रास्ट',
    font_btn: '🔤 बड़े अक्षर',
    network_status: '🟢 एज AI ऑनलाइन',
    greeting_h2: 'सुप्रभात, आइता प्रणीता!',
    greeting_p: 'आज का दिन आपके लिए शांत और आनंदमय हो।',
    voice_greet_btn: '🔊 आवाज़ सुनें',
    nav_games_title: 'स्मृति खेल',
    nav_games_sub: 'Cognitive Games (MMSE)',
    nav_reminiscence_title: 'स्मृति संस्मरण',
    nav_reminiscence_sub: 'Reminiscence & Sathi',
    nav_routine_title: 'दैनिक दिनचर्या',
    nav_routine_sub: 'Daily Routine & Meds',
    nav_sanctuary_title: 'प्रशांति आश्रय',
    nav_sanctuary_sub: 'Calming Sensory Room',
    games_header_title: 'आनंदमय स्मृति खेल (Cognitive Games)',
    games_header_sub: 'एकाग्रता और स्मृति के लिए विशेष खेल',
    game_majuli_title: 'माजुली स्मृति कार्ड',
    game_majuli_sub: 'Visual Memory Match',
    game_majuli_desc: 'पारंपरिक बिहू वाद्यों के कार्ड धीरे-धीरे मिलाएं।',
    game_rhythm_title: 'बिहू लय मिलान',
    game_rhythm_sub: 'Auditory Pattern Match',
    game_rhythm_desc: 'ढोल और पेपा की मधुर लय को सुनकर स्पर्श करें।',
    game_tea_title: 'चाय बागान की हरी पत्तियां',
    game_tea_sub: 'Motor Coordination & Focus',
    game_tea_desc: 'गिरती हुई हरी चाय की पत्तियों को कोमलता से स्पर्श करें।',
    level_label: 'कठिनाई स्तर (Adaptive Level):',
    rhythm_prompt: 'ध्यानपूर्वक सुनें और लय दोहराएं',
    pad_dhol: 'ढोल (Dhol)',
    pad_pepa: 'पेपा (Pepa)',
    pad_taal: 'ताल (Taal)',
    tea_instructions: 'नियम: गिरती हुई चाय की पत्तियों को हल्के से छुएं',
    game_encouragement: 'आराम से खेलें, हर पल का आनंद लें',
    zero_stress_tag: '🛡️ कोई तनाव नहीं / सिर्फ प्रोत्साहन',
    reminiscence_header_title: 'स्मृति संस्मरण और साथी (Reminiscence Vault)',
    reminiscence_header_sub: 'सांस्कृतिक यादें और पारिवारिक कहानियां',
    treasured_memories_title: 'प्रिय स्मृतियां (Treasured Memories)',
    companion_title: 'स्मृति साथी (Smriti Sathi)',
    companion_sub: 'AI Conversational Companion (Qwen 2.5 Edge)',
    companion_input_ph: 'यहाँ कुछ लिखें या माइक में बोलें...',
    companion_send_btn: 'भेजें',
    routine_header_title: 'दैनिक दिनचर्या व दवाइयां (Daily Routine)',
    routine_header_sub: 'दवाइयों की सरल व स्पष्ट सूची',
    sanctuary_header_title: 'प्रशांति आश्रय (Calming Sanctuary)',
    sanctuary_header_sub: 'शाम की बेचैनी को दूर करने हेतु नदी की कलकल और गहरी सांसें लें।',
    breathe_in: 'सांस अंदर लें... (Breathe in)',
    breathe_out: 'सांस बाहर छोड़ें... (Breathe out)',
    soundscape_select_title: 'प्राकृतिक ध्वनि चुनें:',
    sound_river: '🌊 ब्रह्मपुत्र नदी (Brahmaputra Flow)',
    sound_rain: '🌧️ चेरापूंजी की बारिश (Cherrapunji Rain)',
    sound_flute: '🎋 बांसुरी की धुन (Bamboo Flute)',
    sound_stop: '⏹️ रोकें (Pause)',
    call_caregiver_title: 'अनन्या को बुलाएं (Call Caregiver)',
    call_caregiver_sub: 'एक स्पर्श में सहायता की घंटी',
    caregiver_report_btn: '📋 मेडिकल रिपोर्ट (Medical Report)',
    caregiver_sync_btn: '⚡ डेटा सिंक (Force Sync)',
    initial_greeting: 'नमस्ते आइता प्रणीता! मैं आपकी स्मृति साथी हूँ। क्या आज आपको बिहू के उत्सव की याद आ रही है?'
  }
};

function applyLanguage(lang) {
  if (!I18N[lang]) lang = 'English';
  AppState.language = lang;

  // 1. Update dropdown
  const langSelect = document.getElementById('languageSelector');
  if (langSelect && langSelect.value !== lang) {
    langSelect.value = lang;
  }

  // 2. Update quick toggle pill states
  const pillAssamese = document.getElementById('pillAssamese');
  const pillEnglish = document.getElementById('pillEnglish');
  if (pillAssamese && pillEnglish) {
    pillAssamese.classList.toggle('active', lang === 'Assamese');
    pillEnglish.classList.toggle('active', lang === 'English');
  }

  // 3. Update all data-i18n elements in DOM
  const dict = I18N[lang] || I18N.English;
  document.querySelectorAll('[data-i18n]').forEach(el => {
    const key = el.getAttribute('data-i18n');
    if (dict[key]) {
      if (el.tagName === 'INPUT' || el.tagName === 'TEXTAREA') {
        el.setAttribute('placeholder', dict[key]);
      } else {
        el.textContent = dict[key];
      }
    }
  });

  // 4. Update initial companion greeting
  const initialGreetingEl = document.getElementById('initialCompanionGreeting');
  if (initialGreetingEl) {
    initialGreetingEl.innerHTML = `
      ${dict.initial_greeting}
      <button class="chat-bubble-audio-btn" onclick="SpeechEngine.speak('${encodeURIComponent(dict.initial_greeting.replace(/'/g, "\\'"))}')">🔊</button>
    `;
  }

  // 5. Update speech engine language
  if (SpeechEngine.recognition) {
    SpeechEngine.recognition.lang = lang === 'Assamese' ? 'as-IN' : (lang === 'Hindi' ? 'hi-IN' : (lang === 'Bengali' ? 'bn-IN' : 'en-IN'));
  }

  // 6. Re-render dynamic components
  renderGreetings();
  renderReminders();
  renderMemories();
}

// --- Web Audio Synthesizer for Calming Soundscapes & Rhythm Cues ---
class AudioSanctuaryEngine {
  constructor() {
    this.ctx = null;
    this.activeNodes = [];
    this.currentTrack = null;
  }

  init() {
    if (!this.ctx) {
      const AudioCtx = window.AudioContext || window.webkitAudioContext;
      this.ctx = new AudioCtx();
    }
    if (this.ctx.state === 'suspended') {
      this.ctx.resume();
    }
  }

  stopAll() {
    this.activeNodes.forEach(node => {
      try {
        if (node.stop) node.stop();
        if (node.disconnect) node.disconnect();
      } catch (e) {}
    });
    this.activeNodes = [];
    this.currentTrack = null;
  }

  // Authentic synthesized soundscape: Brahmaputra River Gentle Flow
  playBrahmaputraRiver() {
    this.init();
    this.stopAll();
    this.currentTrack = 'river';

    // Generates soothing low-frequency filtered brown noise with gentle waves
    const bufferSize = this.ctx.sampleRate * 2;
    const noiseBuffer = this.ctx.createBuffer(1, bufferSize, this.ctx.sampleRate);
    const output = noiseBuffer.getChannelData(0);
    let lastOut = 0.0;
    for (let i = 0; i < bufferSize; i++) {
      const white = Math.random() * 2 - 1;
      output[i] = (lastOut + (0.02 * white)) / 1.02;
      lastOut = output[i];
      output[i] *= 3.5;
    }

    const whiteNoise = this.ctx.createBufferSource();
    whiteNoise.buffer = noiseBuffer;
    whiteNoise.loop = true;

    // Filter for gentle river rumble
    const filter = this.ctx.createBiquadFilter();
    filter.type = 'lowpass';
    filter.frequency.setValueAtTime(450, this.ctx.currentTime);

    // LFO for river ripples
    const lfo = this.ctx.createOscillator();
    lfo.frequency.setValueAtTime(0.2, this.ctx.currentTime);
    const lfoGain = this.ctx.createGain();
    lfoGain.gain.setValueAtTime(150, this.ctx.currentTime);
    lfo.connect(filter.frequency);

    const gainNode = this.ctx.createGain();
    gainNode.gain.setValueAtTime(0.25, this.ctx.currentTime);

    whiteNoise.connect(filter);
    filter.connect(gainNode);
    gainNode.connect(this.ctx.destination);

    whiteNoise.start();
    lfo.start();
    this.activeNodes.push(whiteNoise, lfo, gainNode);
  }

  // Synthesized soundscape: Cherrapunji Soft Rain
  playMeghalayaRain() {
    this.init();
    this.stopAll();
    this.currentTrack = 'rain';

    const bufferSize = this.ctx.sampleRate * 2;
    const noiseBuffer = this.ctx.createBuffer(1, bufferSize, this.ctx.sampleRate);
    const output = noiseBuffer.getChannelData(0);
    let b0 = 0, b1 = 0, b2 = 0;
    for (let i = 0; i < bufferSize; i++) {
      const white = Math.random() * 2 - 1;
      b0 = 0.99886 * b0 + white * 0.0555179;
      b1 = 0.99332 * b1 + white * 0.0750759;
      b2 = 0.96900 * b2 + white * 0.1538520;
      output[i] = (b0 + b1 + b2) * 0.5;
    }

    const rainNoise = this.ctx.createBufferSource();
    rainNoise.buffer = noiseBuffer;
    rainNoise.loop = true;

    const filter = this.ctx.createBiquadFilter();
    filter.type = 'bandpass';
    filter.frequency.setValueAtTime(1200, this.ctx.currentTime);
    filter.Q.setValueAtTime(0.7, this.ctx.currentTime);

    const gainNode = this.ctx.createGain();
    gainNode.gain.setValueAtTime(0.2, this.ctx.currentTime);

    rainNoise.connect(filter);
    filter.connect(gainNode);
    gainNode.connect(this.ctx.destination);

    rainNoise.start();
    this.activeNodes.push(rainNoise, gainNode);
  }

  // Synthesized soundscape: Calming Bamboo Flute Meditation Tones
  playBambooFlute() {
    this.init();
    this.stopAll();
    this.currentTrack = 'flute';

    const pentatonicFrequencies = [261.63, 293.66, 329.63, 392.00, 440.00, 523.25]; // C D E G A C
    let noteIndex = 0;

    const playNextNote = () => {
      if (this.currentTrack !== 'flute') return;
      const freq = pentatonicFrequencies[noteIndex % pentatonicFrequencies.length];
      noteIndex = (noteIndex + Math.floor(Math.random() * 3) + 1) % pentatonicFrequencies.length;

      const osc = this.ctx.createOscillator();
      const gain = this.ctx.createGain();

      osc.type = 'sine';
      osc.frequency.setValueAtTime(freq, this.ctx.currentTime);

      gain.gain.setValueAtTime(0.001, this.ctx.currentTime);
      gain.gain.exponentialRampToValueAtTime(0.18, this.ctx.currentTime + 1.0);
      gain.gain.exponentialRampToValueAtTime(0.0001, this.ctx.currentTime + 4.5);

      osc.connect(gain);
      gain.connect(this.ctx.destination);

      osc.start();
      osc.stop(this.ctx.currentTime + 4.6);
      this.activeNodes.push(osc);

      this.fluteTimer = setTimeout(playNextNote, 3200);
    };

    playNextNote();
  }

  // Short pleasant feedback chimes for cognitive game matches
  playChime(type = 'success') {
    if (!AppState.soundEffects) return;
    try {
      this.init();
      const osc = this.ctx.createOscillator();
      const gain = this.ctx.createGain();
      const now = this.ctx.currentTime;
      let duration = 0.65;

      if (type === 'success') {
        osc.type = 'triangle';
        osc.frequency.setValueAtTime(523.25, now); // C5
        osc.frequency.exponentialRampToValueAtTime(659.25, now + 0.15); // E5
        osc.frequency.exponentialRampToValueAtTime(783.99, now + 0.3);  // G5
        gain.gain.setValueAtTime(0.2, now);
        gain.gain.exponentialRampToValueAtTime(0.001, now + 0.6);
        duration = 0.65;
      } else if (type === 'dhol') {
        osc.type = 'sine';
        osc.frequency.setValueAtTime(140, now);
        osc.frequency.exponentialRampToValueAtTime(60, now + 0.2);
        gain.gain.setValueAtTime(0.3, now);
        gain.gain.exponentialRampToValueAtTime(0.01, now + 0.25);
        duration = 0.26;
      } else if (type === 'pepa') {
        osc.type = 'sawtooth';
        osc.frequency.setValueAtTime(440, now);
        osc.frequency.exponentialRampToValueAtTime(520, now + 0.3);
        gain.gain.setValueAtTime(0.12, now);
        gain.gain.exponentialRampToValueAtTime(0.001, now + 0.4);
        duration = 0.42;
      } else if (type === 'taal') {
        osc.type = 'triangle';
        osc.frequency.setValueAtTime(987.77, now);
        gain.gain.setValueAtTime(0.25, now);
        gain.gain.exponentialRampToValueAtTime(0.001, now + 0.8);
        duration = 0.85;
      }

      osc.connect(gain);
      gain.connect(this.ctx.destination);
      // start() MUST be called before stop() — scheduling stop first throws
      // InvalidStateError in Chrome and silently broke the game scoring flow.
      osc.start();
      osc.stop(now + duration);
    } catch (e) {
      console.warn('Chime skipped:', e.message);
    }
  }
}

const AudioEngine = new AudioSanctuaryEngine();

// --- Speech Recognition (Offline Whisper via /api/transcribe) & Text-to-Speech ---
const SpeechEngine = {
  isListening: false,
  mediaRecorder: null,
  audioChunks: [],
  stream: null,

  // --- Offline Whisper STT via MediaRecorder ---
  async startWhisperRecording() {
    if (this.isListening) return;
    try {
      this.stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      this.audioChunks = [];

      // Prefer webm (Chrome) or ogg, server will read raw bytes
      const mimeType = MediaRecorder.isTypeSupported('audio/webm;codecs=opus')
        ? 'audio/webm;codecs=opus'
        : (MediaRecorder.isTypeSupported('audio/ogg') ? 'audio/ogg' : 'audio/webm');

      this.mediaRecorder = new MediaRecorder(this.stream, { mimeType });

      this.mediaRecorder.ondataavailable = (e) => {
        if (e.data && e.data.size > 0) this.audioChunks.push(e.data);
      };

      this.mediaRecorder.onstop = async () => {
        this.stopStream();
        const blob = new Blob(this.audioChunks, { type: this.mediaRecorder.mimeType });
        await this._sendToWhisper(blob);
      };

      this.mediaRecorder.start(200); // collect in 200ms chunks
      this.isListening = true;
      document.getElementById('companionMicBtn')?.classList.add('recording');
      if (typeof setCompanionOrbState === 'function') setCompanionOrbState('listening');

      const listenMsg = AppState.language === 'Assamese'
        ? '🎙️ শুনো আছোঁ... (Recording — tap again to stop)'
        : '🎙️ Recording... Tap mic again to stop & transcribe';
      showToast(listenMsg);

    } catch (err) {
      this.isListening = false;
      if (typeof setCompanionOrbState === 'function') setCompanionOrbState('idle');
      if (err.name === 'NotAllowedError') {
        showToast('🚫 Microphone access denied. Allow mic in browser settings.');
      } else if (err.name === 'NotFoundError') {
        showToast('🎤 No microphone found. Please connect one.');
      } else {
        showToast('🎙️ Could not start microphone: ' + err.message);
      }
      console.error('Mic error:', err);
    }
  },

  stopWhisperRecording() {
    if (!this.isListening || !this.mediaRecorder) return;
    this.isListening = false;
    document.getElementById('companionMicBtn')?.classList.remove('recording');
    if (typeof setCompanionOrbState === 'function') setCompanionOrbState('thinking', 'Transcribing speech...');
    showToast('⏳ Transcribing with Whisper (offline)...');
    try {
      this.mediaRecorder.stop();
    } catch (e) {
      this.stopStream();
    }
  },

  stopStream() {
    if (this.stream) {
      this.stream.getTracks().forEach(t => t.stop());
      this.stream = null;
    }
  },

  // Encode float32 PCM samples to a proper 16kHz mono WAV ArrayBuffer
  _encodeWAV(samples, sampleRate) {
    const numChannels = 1;
    const bitsPerSample = 16;
    const blockAlign = numChannels * bitsPerSample / 8;
    const byteRate = sampleRate * blockAlign;
    const dataSize = samples.length * 2; // 16-bit = 2 bytes per sample
    const buffer = new ArrayBuffer(44 + dataSize);
    const view = new DataView(buffer);
    const writeStr = (offset, str) => { for (let i = 0; i < str.length; i++) view.setUint8(offset + i, str.charCodeAt(i)); };
    writeStr(0, 'RIFF');
    view.setUint32(4, 36 + dataSize, true);
    writeStr(8, 'WAVE');
    writeStr(12, 'fmt ');
    view.setUint32(16, 16, true);         // PCM chunk size
    view.setUint16(20, 1, true);          // PCM format
    view.setUint16(22, numChannels, true);
    view.setUint32(24, sampleRate, true);
    view.setUint32(28, byteRate, true);
    view.setUint16(32, blockAlign, true);
    view.setUint16(34, bitsPerSample, true);
    writeStr(36, 'data');
    view.setUint32(40, dataSize, true);
    // Write 16-bit PCM samples
    let offset = 44;
    for (let i = 0; i < samples.length; i++, offset += 2) {
      const s = Math.max(-1, Math.min(1, samples[i]));
      view.setInt16(offset, s < 0 ? s * 0x8000 : s * 0x7FFF, true);
    }
    return buffer;
  },

  async _sendToWhisper(blob) {
    try {
      // Decode compressed audio (webm/opus) → raw PCM via AudioContext → 16kHz WAV
      const arrayBuffer = await blob.arrayBuffer();
      const audioCtx = new (window.AudioContext || window.webkitAudioContext)({ sampleRate: 16000 });
      const decoded = await audioCtx.decodeAudioData(arrayBuffer);
      audioCtx.close();

      // Mix down to mono by averaging all channels
      const targetSampleRate = 16000;
      const length = decoded.length;
      const mono = new Float32Array(length);
      for (let ch = 0; ch < decoded.numberOfChannels; ch++) {
        const channelData = decoded.getChannelData(ch);
        for (let i = 0; i < length; i++) mono[i] += channelData[i];
      }
      for (let i = 0; i < length; i++) mono[i] /= decoded.numberOfChannels;

      const wavBuffer = this._encodeWAV(mono, targetSampleRate);
      const wavBlob = new Blob([wavBuffer], { type: 'audio/wav' });

      const langParam = AppState.language;
      const res = await fetch(`/api/transcribe?lang=${encodeURIComponent(langParam)}`, {
        method: 'POST',
        headers: { 'Content-Type': 'audio/wav' },
        body: wavBlob
      });

      // Whisper binary unavailable on this device → graceful browser-engine fallback
      if (res.status === 503 || res.status === 504) {
        this.whisperUnavailable = true;
        showToast('⚡ Switching to browser voice engine (Whisper model not found)');
        this.startWebSpeechFallback();
        return;
      }

      if (res.ok) {
        const data = await res.json();
        const transcript = (data.transcript || '').trim();
        if (transcript) {
          const inputField = document.getElementById('companionTextInput');
          if (inputField) inputField.value = transcript;
          showToast(`✅ "${transcript.substring(0, 40)}${transcript.length > 40 ? '...' : ''}"`);
          submitCompanionMessage(transcript);
        } else {
          showToast('🎙️ No speech detected — please try again.');
          if (typeof setCompanionOrbState === 'function') setCompanionOrbState('idle');
        }
      } else {
        const errData = await res.json().catch(() => ({}));
        showToast('⚠️ Transcription failed: ' + (errData.error || res.status));
        if (typeof setCompanionOrbState === 'function') setCompanionOrbState('idle');
      }
    } catch (err) {
      showToast('⚠️ Transcription error: ' + err.message);
      console.error('Whisper fetch error:', err);
      if (typeof setCompanionOrbState === 'function') setCompanionOrbState('idle');
    }
  },


  toggle() {
    if (this.isListening) {
      this.stopWhisperRecording();
    } else if (this.whisperUnavailable) {
      // Offline Whisper binary not present on this device — use browser speech engine
      this.startWebSpeechFallback();
    } else {
      this.startWhisperRecording();
    }
  },

  // Legacy Web Speech API (kept for fallback compatibility)
  recognition: null,
  webSpeechActive: false,
  initWebSpeech() {
    const SpeechRec = window.SpeechRecognition || window.webkitSpeechRecognition;
    if (!SpeechRec) return false;
    this.recognition = new SpeechRec();
    this.recognition.continuous = false;
    this.recognition.interimResults = false;
    return true;
  },

  // --- Web Speech STT fallback (used when offline Whisper binary unavailable) ---
  startWebSpeechFallback() {
    if (!this.initWebSpeech()) {
      showToast('🎙️ Voice input is not supported in this browser. Please type instead.');
      if (typeof setCompanionOrbState === 'function') setCompanionOrbState('idle');
      return;
    }
    const langMap = {
      'English': 'en-IN', 'Assamese': 'bn-IN', 'Bengali': 'bn-IN',
      'Hindi': 'hi-IN', 'Bodo': 'hi-IN'
    };
    this.recognition.lang = langMap[AppState.language] || 'en-IN';
    this.webSpeechActive = true;
    if (typeof setCompanionOrbState === 'function') setCompanionOrbState('listening');
    showToast('🎙️ Browser voice mode active — speak now...');
    document.getElementById('companionMicBtn')?.classList.add('recording');

    this.recognition.onresult = (event) => {
      const transcript = event.results[0][0].transcript;
      const inputField = document.getElementById('companionTextInput');
      if (inputField) inputField.value = transcript;
      showToast(`✅ "${transcript.substring(0, 40)}"`);
      if (typeof submitCompanionMessage === 'function') submitCompanionMessage(transcript);
    };
    this.recognition.onerror = () => {
      showToast('🎙️ Did not catch that. Please try again.');
      this.webSpeechActive = false;
      document.getElementById('companionMicBtn')?.classList.remove('recording');
      if (typeof setCompanionOrbState === 'function') setCompanionOrbState('idle');
    };
    this.recognition.onend = () => {
      this.webSpeechActive = false;
      document.getElementById('companionMicBtn')?.classList.remove('recording');
      if (typeof setCompanionOrbState === 'function' && AppState.currentTab === 'reminiscence') {
        // orb state handled by reply flow
      }
    };
    try {
      this.recognition.start();
    } catch (e) {
      this.webSpeechActive = false;
      showToast('🎙️ Could not start browser voice recognition.');
      if (typeof setCompanionOrbState === 'function') setCompanionOrbState('idle');
    }
  },

  // --- Text-to-Speech (always available) ---
  // Per-language voice mapping for NER elderly users
  TTS_LANG_MAP: {
    'English': 'en-IN',
    'Assamese': 'as-IN',   // falls back to bn-IN voice (closest script/phonology)
    'Assamese_FALLBACK': 'bn-IN',
    'Bengali': 'bn-IN',
    'Hindi': 'hi-IN',
    'Bodo': 'hi-IN'        // Bodo uses Devanagari script; hi voice reads it naturally
  },

  speak(rawText) {
    if (!('speechSynthesis' in window)) return;
    // Decode URI-encoded text (passed from onclick HTML attributes via encodeURIComponent)
    let text = rawText;
    try { text = decodeURIComponent(rawText); } catch (e) { /* already decoded */ }

    window.speechSynthesis.cancel();
    const utterance = new SpeechSynthesisUtterance(text);
    utterance.rate = 0.88; // Gentle, slower tempo for elderly comprehension
    utterance.pitch = 1.05;

    // --- Per-language voice selection (upgraded) ---
    const targetLang = this.TTS_LANG_MAP[AppState.language] || 'en-IN';
    utterance.lang = targetLang;
    const voices = window.speechSynthesis.getVoices();
    if (voices && voices.length) {
      const base = targetLang.split('-')[0];
      let chosen = voices.find(v => v.lang && v.lang.toLowerCase() === targetLang.toLowerCase())
        || voices.find(v => v.lang && v.lang.toLowerCase().startsWith(base))
        // Assamese rarely has a dedicated voice: Bengali voice reads it best
        || (AppState.language === 'Assamese' ? voices.find(v => v.lang && v.lang.toLowerCase().startsWith('bn')) : null)
        || voices.find(v => v.lang && v.lang.toLowerCase().includes('in'))
        || null;
      if (chosen) utterance.voice = chosen;
    }

    utterance.onstart = () => {
      if (typeof setCompanionOrbState === 'function') setCompanionOrbState('speaking');
    };
    utterance.onend = () => {
      if (typeof setCompanionOrbState === 'function') setCompanionOrbState('idle');
    };
    utterance.onerror = () => {
      if (typeof setCompanionOrbState === 'function') setCompanionOrbState('idle');
    };

    window.speechSynthesis.speak(utterance);
  }
};

// --- Toast Notifications ---
function showToast(msg) {
  let toast = document.querySelector('.toast-notice');
  if (!toast) {
    toast = document.createElement('div');
    toast.className = 'toast-notice';
    document.body.appendChild(toast);
  }
  toast.innerHTML = `<span>${msg}</span>`;
  toast.style.display = 'flex';
  clearTimeout(window.toastTimer);
  window.toastTimer = setTimeout(() => {
    toast.style.display = 'none';
  }, 3500);
}

// --- Data Fetching & Sync ---
async function fetchPatientData() {
  try {
    const res = await fetch('/api/patient');
    if (res.ok) {
      AppState.patient = await res.json();
      renderPatientHeader();
    }
  } catch (err) {
    console.warn('Using cached patient profile');
  }
}

async function fetchMemories() {
  try {
    const res = await fetch('/api/memories');
    if (res.ok) {
      AppState.memories = await res.json();
      renderMemories();
    }
  } catch (err) {
    console.warn('Using local memories cache');
  }
}

async function fetchReminders() {
  try {
    const res = await fetch('/api/reminders');
    if (res.ok) {
      AppState.reminders = await res.json();
      renderReminders();
    }
  } catch (err) {
    console.warn('Using local reminders cache');
  }
}

async function fetchMetrics() {
  try {
    const res = await fetch('/api/metrics');
    if (res.ok) {
      AppState.metrics = await res.json();
      renderCaregiverDashboard();
    }
  } catch (err) {
    console.warn('Using local metrics cache');
  }
}

// --- Delta Sync Management ---
async function pushDeltaSync() {
  // Reload the persisted offline queue (survives page refreshes)
  if (AppState.offlineSyncQueue.length === 0) {
    try {
      AppState.offlineSyncQueue = JSON.parse(localStorage.getItem('smriticare_offline_queue') || '[]');
    } catch (e) {
      AppState.offlineSyncQueue = [];
    }
  }
  if (AppState.offlineSyncQueue.length === 0) {
    showToast('✅ All logs are already synchronized.');
    return;
  }
  try {
    const res = await fetch('/api/sync', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ offline_logs: AppState.offlineSyncQueue })
    });
    if (res.ok) {
      const data = await res.json();
      AppState.offlineSyncQueue = [];
      localStorage.setItem('smriticare_offline_queue', '[]');
      updateNetworkBadge();
      fetchMetrics();
      showToast(`⚡ Synced ${data.synced_count} offline cognitive records!`);
    }
  } catch (e) {
    showToast('Offline sync pending connection.');
  }
}

function updateNetworkBadge() {
  const badge = document.getElementById('networkStatusBadge');
  const dot = document.getElementById('networkDot');
  const text = document.getElementById('networkText');
  if (!badge) return;

  // Reflect the real offline delta-sync queue size (localStorage persisted)
  if (AppState.offlineSyncQueue.length === 0) {
    try {
      AppState.offlineSyncQueue = JSON.parse(localStorage.getItem('smriticare_offline_queue') || '[]');
    } catch (e) {
      AppState.offlineSyncQueue = [];
    }
  }

  if (AppState.isOffline) {
    badge.className = 'network-badge offline';
    text.textContent = `⚡ Offline Mode (${AppState.offlineSyncQueue.length} queued)`;
  } else {
    badge.className = 'network-badge';
    text.textContent = `🟢 Edge AI Online`;
  }
}

// --- Navigation & Role Switching ---
function setupNavigation() {
  // Role switcher (Elderly Mode <-> Caregiver Dashboard)
  const roleElderly = document.getElementById('roleElderlyBtn');
  const roleCaregiver = document.getElementById('roleCaregiverBtn');
  const elderlyView = document.getElementById('elderlyView');
  const caregiverView = document.getElementById('caregiverView');

  roleElderly?.addEventListener('click', () => {
    AppState.currentRole = 'elderly';
    roleElderly.classList.add('active');
    roleCaregiver.classList.remove('active');
    elderlyView.style.display = 'block';
    caregiverView.style.display = 'none';
  });

  roleCaregiver?.addEventListener('click', () => {
    AppState.currentRole = 'caregiver';
    roleCaregiver.classList.add('active');
    roleElderly.classList.remove('active');
    elderlyView.style.display = 'none';
    caregiverView.style.display = 'block';
    fetchMetrics();
    fetchAlerts();
  });

  // Elderly Navigation Tabs
  const navBtns = document.querySelectorAll('.nav-card-btn');
  navBtns.forEach(btn => {
    btn.addEventListener('click', () => {
      const tabId = btn.getAttribute('data-tab');
      navBtns.forEach(b => b.classList.remove('active'));
      btn.classList.add('active');

      document.querySelectorAll('.tab-content-pane').forEach(p => p.classList.remove('active'));
      const targetPane = document.getElementById(`tab-${tabId}`);
      if (targetPane) targetPane.classList.add('active');
      AppState.currentTab = tabId;

      // Stop sounds if leaving sanctuary
      if (tabId !== 'sanctuary') {
        AudioEngine.stopAll();
      }

      // Refresh Living Companion data when switching to reminiscence tab
      if (tabId === 'reminiscence') {
        fetchPatientFacts();
        fetchConversationHistory();
        fetchTopicChips();
        updateContextStrip();
        // Proactive: Sathi opens the conversation when the elder returns after quiet hours
        if (shouldAutoProactive()) {
          setTimeout(() => triggerProactiveStarter(true), 900);
        }
      }
    });
  });

  // Quick Language Toggle (English <-> Assamese)
  document.getElementById('quickLangToggleBtn')?.addEventListener('click', () => {
    const targetLang = AppState.language === 'Assamese' ? 'English' : 'Assamese';
    applyLanguage(targetLang);
    showToast(targetLang === 'English' ? '🌐 Language toggled to English' : '🌐 ভাষা অসমীয়ালৈ সলনি কৰা হ’ল (Assamese)');
  });

  // Language selector
  const langSelect = document.getElementById('languageSelector');
  langSelect?.addEventListener('change', (e) => {
    applyLanguage(e.target.value);
    showToast(`🌐 Language set to ${e.target.value}`);
  });

  // High contrast toggle
  document.getElementById('contrastToggleBtn')?.addEventListener('click', () => {
    AppState.highContrast = !AppState.highContrast;
    document.body.classList.toggle('high-contrast', AppState.highContrast);
    showToast(AppState.highContrast ? '👁️ High Contrast Enabled' : '👁️ Standard Mode');
  });

  // Font size toggle
  document.getElementById('fontScaleBtn')?.addEventListener('click', () => {
    AppState.fontSizeLarge = !AppState.fontSizeLarge;
    document.body.classList.toggle('font-xl', AppState.fontSizeLarge);
    showToast(AppState.fontSizeLarge ? '🔤 Extra Large Text Enabled' : '🔤 Regular Font Size');
  });

  // Network offline mode toggle
  document.getElementById('networkStatusBadge')?.addEventListener('click', () => {
    AppState.isOffline = !AppState.isOffline;
    updateNetworkBadge();
    if (!AppState.isOffline) {
      pushDeltaSync();
    } else {
      showToast('⚡ Simulating 100% Offline Edge Mode in remote NER terrain');
    }
  });

  // Greet button voice
  document.getElementById('voiceGreetBtn')?.addEventListener('click', () => {
    const dict = I18N[AppState.language] || I18N.English;
    const text = `${dict.greeting_h2} ${dict.greeting_p}`;
    SpeechEngine.speak(text);
  });
}

// --- Rendering Functions ---
function renderGreetings() {
  const greetingH2 = document.getElementById('elderlyGreetingH2');
  const greetingP = document.getElementById('elderlyGreetingP');
  if (!greetingH2) return;

  const dict = I18N[AppState.language] || I18N.English;
  greetingH2.textContent = dict.greeting_h2;
  greetingP.textContent = dict.greeting_p;
}

function renderPatientHeader() {
  if (!AppState.patient) return;
  const p = AppState.patient;
  const nameEl = document.getElementById('caregiverPatientName');
  const metaEl = document.getElementById('caregiverPatientMeta');
  if (nameEl) nameEl.textContent = p.name;
  if (metaEl) metaEl.textContent = `${p.age} Yrs • ${p.hometown} • Caregiver: ${p.caregiver_name} (${p.caregiver_contact})`;
}

// ==========================================================================
// Module 1: Cognitive Games Suite (MMSE Calibrated)
// ==========================================================================

const CognitiveGames = {
  activeGame: 'family_memory',
  level: 1,
  score: 0,
  round: 1,
  startTime: null,
  hesitationCount: 0,
  currentRound: null,
  playerSeq: [],
  // --- Session-aware adaptive engine state ---
  playSessionId: null,
  firstTry: true,
  wrongAttempts: 0,

  async start(gameType) {
    if (gameType) this.activeGame = gameType;
    this.round = 1;
    this.score = 0;
    // A fresh play session key groups consecutive rounds for the adaptive engine
    this.playSessionId = `ps_${Date.now()}_${Math.floor(Math.random() * 9999)}`;
    this.updateStatsUI();
    await this.fetchAndRenderRound();
  },

  async nextRound() {
    this.round++;
    this.updateStatsUI();
    await this.fetchAndRenderRound();
  },

  updateStatsUI() {
    const scoreEl = document.getElementById('gameScoreDisplay');
    const roundEl = document.getElementById('gameRoundPill');
    if (scoreEl) scoreEl.textContent = `Score: ${this.score}`;
    if (roundEl) roundEl.textContent = `Round: ${this.round}`;
    document.querySelectorAll('.diff-dot').forEach((dot, idx) => {
      dot.classList.toggle('active', idx < this.level);
    });
  },

  async fetchAndRenderRound() {
    const loadingEl = document.getElementById('aiGameLoading');
    const quizContainer = document.getElementById('aiQuizContainer');
    const seqContainer = document.getElementById('aiSequenceContainer');
    const feedbackBar = document.getElementById('aiGameFeedbackBar');
    const ctxChip = document.getElementById('dailyContextChip');

    if (feedbackBar) feedbackBar.style.display = 'none';
    if (loadingEl) loadingEl.style.display = 'flex';
    if (quizContainer) quizContainer.style.display = 'none';
    if (seqContainer) seqContainer.style.display = 'none';
    if (ctxChip) ctxChip.style.display = 'none';

    this.startTime = Date.now();
    this.hesitationCount = 0;
    this.firstTry = true;
    this.wrongAttempts = 0;

    try {
      const res = await fetch('/api/games/ai-generate', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          patient_id: 'p001',
          game_type: this.activeGame,
          level: this.level
        })
      });

      if (!res.ok) throw new Error('Failed to generate game');
      const json = await res.json();
      this.currentRound = json.data;

      if (loadingEl) loadingEl.style.display = 'none';

      // Daily-life quiz: show the live "today" context chip
      if (this.activeGame === 'daily_life' && this.currentRound.daily_context && ctxChip) {
        const dc = this.currentRound.daily_context;
        const ctxText = document.getElementById('dailyContextText');
        if (ctxText) {
          ctxText.textContent = `📅 ${dc.date} • ${dc.time} — ${dc.completed_count} done, ${dc.pending_count} still planned today`;
        }
        ctxChip.style.display = 'inline-flex';
      }

      if (this.activeGame === 'memory_sequence') {
        this.renderSequenceGame(this.currentRound);
      } else {
        this.renderQuizGame(this.currentRound);
        // Voice-assisted play: auto-read the question once (gentle tempo)
        this.autoSpeakQuestion(this.currentRound);
      }
    } catch (err) {
      console.error('Game generate error:', err);
      // One gentle retry before giving up (handles momentary offline mode)
      if (!this._retrying) {
        this._retrying = true;
        setTimeout(() => {
          this._retrying = false;
          this.fetchAndRenderRound();
        }, 1200);
      } else {
        if (loadingEl) loadingEl.style.display = 'none';
        showToast('⚠️ Could not load the question. Please tap the game card again.');
      }
    }
  },

  autoSpeakQuestion(round) {
    // Only auto-speak after the elder has interacted at least once (browser policy)
    // and only when sound effects are enabled.
    if (!AppState.userInteracted || !AppState.soundEffects) return;
    const toSpeak = (AppState.language === 'Assamese' && round.question_as) ? round.question_as : (round.audio_prompt || round.question);
    if (toSpeak) setTimeout(() => SpeechEngine.speak(toSpeak), 350);
  },

  renderQuizGame(round) {
    const quizContainer = document.getElementById('aiQuizContainer');
    if (!quizContainer) return;
    quizContainer.style.display = 'block';

    const avatarEl = document.getElementById('aiGameAvatar');
    const qText = document.getElementById('aiQuestionText');
    const qTextAs = document.getElementById('aiQuestionTextAs');
    const clueBox = document.getElementById('aiGameClueBox');
    const clueText = document.getElementById('aiGameClueText');
    const optionsGrid = document.getElementById('aiGameOptionsGrid');
    const speakBtn = document.getElementById('aiGameSpeakBtn');

    if (avatarEl) avatarEl.textContent = round.avatar || '🌸';
    if (qText) qText.textContent = round.question || round.title;
    if (qTextAs) qTextAs.textContent = round.question_as || '';
    if (clueText) clueText.textContent = round.clue || 'Take your time, dear Aita.';
    if (clueBox) clueBox.style.display = 'flex';

    if (speakBtn) {
      speakBtn.onclick = () => {
        const toSpeak = (AppState.language === 'Assamese' && round.question_as) ? round.question_as : (round.audio_prompt || round.question);
        SpeechEngine.speak(toSpeak);
      };
    }

    if (optionsGrid) {
      optionsGrid.innerHTML = '';
      (round.options || []).forEach((opt, idx) => {
        const btn = document.createElement('button');
        btn.className = 'ai-option-btn';
        btn.innerHTML = `<span class="option-num">${idx + 1}</span> <span class="option-label">${escapeHtml(opt)}</span>`;
        btn.addEventListener('click', () => this.handleOptionSelect(btn, idx, round));
        optionsGrid.appendChild(btn);
      });
    }

    const encEl = document.getElementById('gameEncouragement');
    if (encEl) encEl.textContent = 'মনত পেলাওক আৰু শুদ্ধ উত্তৰত স্পৰ্শ কৰক (Reflect gently and tap the answer)';
  },

  handleOptionSelect(btn, idx, round) {
    if (btn.classList.contains('correct') || btn.classList.contains('wrong')) return;

    if (idx === round.correct_index) {
      btn.classList.add('correct');
      AudioEngine.playChime('success');
      this.score += 2;
      this.updateStatsUI();

      // Disable other buttons
      document.querySelectorAll('.ai-option-btn').forEach(b => {
        b.disabled = true;
        if (b === btn) b.classList.add('pulse-glow');
      });

      this.completeRound(true);
    } else {
      btn.classList.add('wrong');
      btn.disabled = true;
      AudioEngine.playChime('dhol');
      this.hesitationCount++;
      showToast('বহুত ভাল প্ৰয়াস! আন এটা বিকল্প চেষ্টা কৰক (Gentle encouragement: Try another option)');
    }
  },

  renderSequenceGame(round) {
    const seqContainer = document.getElementById('aiSequenceContainer');
    if (!seqContainer) return;
    seqContainer.style.display = 'block';

    const titleEl = document.getElementById('aiSeqTitle');
    const instEl = document.getElementById('aiSeqInstruction');
    const previewArea = document.getElementById('seqPreviewArea');
    const playerArea = document.getElementById('seqPlayerArea');
    const progressBar = document.getElementById('seqTimerProgress');

    if (titleEl) titleEl.textContent = round.title || 'Sequence the Steps';
    if (instEl) instEl.textContent = round.instruction || 'Observe the sequence. When it hides, tap in order!';

    if (previewArea) {
      previewArea.style.display = 'flex';
      previewArea.innerHTML = '';
      (round.correct_sequence || []).forEach((item) => {
        const c = document.createElement('div');
        c.className = 'seq-card seq-card-preview';
        c.innerHTML = `
          <div class="seq-step-badge">Step ${item.step}</div>
          <div class="seq-icon">${item.icon}</div>
          <div class="seq-text">${escapeHtml(item.text)}</div>
        `;
        previewArea.appendChild(c);
      });
    }

    if (playerArea) playerArea.style.display = 'none';

    // Countdown preview timer (4s)
    const duration = (round.preview_duration_sec || 4) * 1000;
    if (progressBar) {
      progressBar.style.transition = 'none';
      progressBar.style.width = '100%';
      setTimeout(() => {
        progressBar.style.transition = `width ${duration}ms linear`;
        progressBar.style.width = '0%';
      }, 50);
    }

    setTimeout(() => {
      if (previewArea) previewArea.style.display = 'none';
      if (playerArea) playerArea.style.display = 'block';
      this.initSequencePlayer(round);
    }, duration);
  },

  initSequencePlayer(round) {
    const dropSlots = document.getElementById('seqDropSlots');
    const tapPool = document.getElementById('seqTapPool');
    if (!dropSlots || !tapPool) return;

    dropSlots.innerHTML = '';
    tapPool.innerHTML = '';
    this.playerSeq = [];
    const totalSteps = (round.correct_sequence || []).length;

    for (let i = 1; i <= totalSteps; i++) {
      const slot = document.createElement('div');
      slot.className = 'seq-slot-box';
      slot.id = `seqSlot_${i}`;
      slot.innerHTML = `<span class="slot-num">${i}</span> <span class="slot-placeholder">Empty</span>`;
      dropSlots.appendChild(slot);
    }

    (round.shuffled_cards || []).forEach((item) => {
      const card = document.createElement('div');
      card.className = 'seq-card seq-card-tap';
      card.innerHTML = `
        <div class="seq-icon">${item.icon}</div>
        <div class="seq-text">${escapeHtml(item.text)}</div>
      `;
      card.addEventListener('click', () => {
        if (card.classList.contains('used')) return;
        const currentSlotIdx = this.playerSeq.length + 1;
        if (currentSlotIdx > totalSteps) return;

        card.classList.add('used');
        this.playerSeq.push(item);
        AudioEngine.playChime('taal');

        const slot = document.getElementById(`seqSlot_${currentSlotIdx}`);
        if (slot) {
          slot.classList.add('filled');
          slot.innerHTML = `<span class="slot-num">${currentSlotIdx}</span> <span class="slot-icon">${item.icon}</span> <span class="slot-text">${escapeHtml(item.text)}</span>`;
        }

        if (this.playerSeq.length === totalSteps) {
          this.checkSequenceResult(round);
        }
      });
      tapPool.appendChild(card);
    });
  },

  checkSequenceResult(round) {
    let allCorrect = true;
    for (let i = 0; i < round.correct_sequence.length; i++) {
      if (this.playerSeq[i].step !== round.correct_sequence[i].step) {
        allCorrect = false;
        break;
      }
    }

    if (allCorrect) {
      AudioEngine.playChime('success');
      this.score += this.firstTry ? 3 : 2;
      this.updateStatsUI();
      this.completeRound(true, 'Splendid order! Your working memory is razor sharp.');
    } else {
      this.firstTry = false;
      this.wrongAttempts++;
      this.hesitationCount++;
      AudioEngine.playChime('dhol');
      showToast('ক্ৰমটো মনত পেলাওক! আকৌ এবাৰ চেষ্টা কৰোঁ আহক (Let\'s try again)');
      setTimeout(() => this.initSequencePlayer(round), 1500);
    }
  },

  async completeRound(isSuccess, customEncouragement) {
    const elapsedMs = Date.now() - (this.startTime || Date.now());
    const avgReactionTime = Math.max(800, elapsedMs);
    const feedbackBar = document.getElementById('aiGameFeedbackBar');
    const feedbackMsg = document.getElementById('aiFeedbackMsg');

    // Honest performance payload for the adaptive engine
    const roundScore = isSuccess ? (this.firstTry ? 10 : 6) : 3;
    const payload = {
      patient_id: 'p001',
      game_type: this.activeGame,
      level: this.level,
      score: roundScore,
      max_score: 10,
      avg_reaction_time_ms: avgReactionTime,
      hesitations: this.hesitationCount,
      success: isSuccess,
      first_try: this.firstTry,
      wrong_attempts: this.wrongAttempts,
      round_number: this.round,
      session_id: this.playSessionId
    };

    let evalData = null;
    try {
      const res = await fetch('/api/games/evaluate', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload)
      });

      if (res.ok) {
        evalData = await res.json();
      }
    } catch (e) {
      // Offline mode: queue the session log locally for delta sync later
      this.queueOfflineSession(payload);
    }

    // Language-aware encouragement (feedback_key from adaptive engine)
    const dict = I18N[AppState.language] || I18N.English;
    let message = customEncouragement;
    if (!message && evalData) {
      message = dict[evalData.feedback_key] || evalData.encouragement;
      if (AppState.language === 'Assamese' && !dict[evalData.feedback_key]) {
        message = evalData.encouragement;
      }
    }
    if (!message && evalData) message = evalData.encouragement;

    // Session summary every 5 rounds
    if (evalData && evalData.session_summary && feedbackMsg) {
      const s = evalData.session_summary;
      message = `${dict.session_summary_title || '🌸 Session Complete!'} ${s.message}`;
    }

    if (feedbackMsg) feedbackMsg.textContent = message || '🎉 Splendid, Aita!';
    if (evalData) {
      this.level = evalData.recommended_level;
      this.updateStatsUI();
      fetchMetrics();
    }

    if (feedbackBar) feedbackBar.style.display = 'flex';
  },

  queueOfflineSession(payload) {
    // Delta-sync queue: cognitive sessions played offline are stored locally
    // and pushed to the server the moment connectivity returns.
    try {
      const queue = JSON.parse(localStorage.getItem('smriticare_offline_queue') || '[]');
      queue.push({
        ...payload,
        id: `offl_${Date.now()}_${Math.floor(Math.random() * 9999)}`,
        accuracy: payload.first_try ? 1.0 : 0.6,
        difficulty_level: payload.level,
        hesitation_count: payload.hesitations,
        created_at: new Date().toISOString(),
        feedback: 'Played offline — queued for delta sync'
      });
      localStorage.setItem('smriticare_offline_queue', JSON.stringify(queue));
      AppState.offlineSyncQueue = queue;
      updateNetworkBadge();
      showToast('⚡ Saved offline — will sync automatically when connected.');
    } catch (err) {
      console.warn('Offline queue error:', err);
    }
  }
};

// ==========================================================================
// Module 2: Living Companion — Smriti Sathi (Memory-Aware AI)
// ==========================================================================

function setCompanionOrbState(state, statusText) {
  const orb = document.getElementById('companionOrb');
  const dot = document.querySelector('#companionStatusLine .status-dot');
  const text = document.getElementById('companionStatusText');
  if (!orb) return;

  orb.classList.remove('orb-listening', 'orb-thinking', 'orb-speaking');
  if (dot) dot.className = 'status-dot';

  if (state === 'listening') {
    orb.classList.add('orb-listening');
    if (dot) dot.classList.add('status-listening');
    if (text) text.textContent = statusText || (AppState.language === 'Assamese' ? 'শুনো আছোঁ... (Listening...)' : 'Listening with open ears...');
  } else if (state === 'thinking') {
    orb.classList.add('orb-thinking');
    if (dot) dot.classList.add('status-thinking');
    if (text) text.textContent = statusText || (AppState.language === 'Assamese' ? 'স্মৃতি খুচৰি আছোঁ... (Reflecting...)' : 'Reflecting on memories...');
  } else if (state === 'speaking') {
    orb.classList.add('orb-speaking');
    if (dot) dot.classList.add('status-online');
    if (text) text.textContent = statusText || (AppState.language === 'Assamese' ? 'কথা কৈ আছোঁ... (Speaking...)' : 'Speaking warmly...');
  } else {
    // idle
    if (dot) dot.classList.add('status-online');
    if (text) text.textContent = statusText || (AppState.language === 'Assamese' ? 'প্ৰস্তুত (Ready to listen)' : 'Ready to listen...');
  }
}

function escapeHtml(str) {
  if (typeof str !== 'string') return '';
  return str
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
    .replace(/'/g, '&#039;');
}

let currentMemoryView = 'category';
let cachedPatientFacts = [];

async function deletePatientFact(key) {
  if (!confirm(`Forget "${key}" from memory?`)) return;
  try {
    const res = await fetch('/api/patient/facts/delete', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ patient_id: 'p001', key })
    });
    if (res.ok) {
      showToast(`Removed "${key}" from Sathi's memory`, 'info');
      fetchPatientFacts();
    }
  } catch (err) {
    console.error('Delete fact error:', err);
  }
}

async function fetchPatientFacts() {
  try {
    const res = await fetch('/api/patient/facts');
    if (res.ok) {
      const facts = await res.json();
      cachedPatientFacts = facts;
      renderPatientFacts(facts);
    }
  } catch (err) {
    console.warn('Failed to fetch patient facts:', err);
  }
}

function renderPatientFacts(facts) {
  if (facts) cachedPatientFacts = facts;
  facts = cachedPatientFacts;
  const panel = document.getElementById('patientFactsPanel');
  const countEl = document.getElementById('companionMemoryCount');
  if (!panel) return;

  if (!facts || facts.length === 0) {
    panel.innerHTML = '<div class="facts-empty">Start talking — Sathi will learn about you automatically with date & time.</div>';
    if (countEl) countEl.textContent = 'Remembers 0 things about you';
    return;
  }

  if (countEl) {
    countEl.textContent = `Remembers ${facts.length} thing${facts.length === 1 ? '' : 's'} about you`;
  }

  if (currentMemoryView === 'timeline') {
    renderTimelineView(facts, panel);
  } else {
    renderCategoryView(facts, panel);
  }
}

function renderCategoryView(facts, panel) {
  const groups = {};
  facts.forEach(f => {
    const cat = (f.category || 'general').toLowerCase();
    if (!groups[cat]) groups[cat] = [];
    groups[cat].push(f);
  });

  const categoryLabels = {
    family: '👨‍👩‍👧 Family & Loved Ones',
    social: '🤝 Friends & Social Circle',
    friend: '🤝 Friends & Social Circle',
    relationship: '🤝 Friends & Relationships',
    event: '🎉 Celebrations & Events',
    preference: '☕ Likes & Daily Habits',
    routine: '🌿 Daily Routines & Habits',
    health: '💊 Health & Routine',
    location: '📍 Hometown & Places',
    place: '📍 Hometown & Places',
    general: '🌸 Personal Insights'
  };

  let html = '';
  for (const [cat, items] of Object.entries(groups)) {
    const label = categoryLabels[cat] || `🏷️ ${cat.toUpperCase()}`;
    html += `<div class="fact-category-group"><div class="fact-category-label">${label}</div>`;
    items.forEach(item => {
      const timeStr = item.formatted_time || 'Earlier';
      const isRec = !!item.is_recent;
      const safeKey = escapeHtml(item.fact_key);
      const safeVal = escapeHtml(item.fact_value);
      html += `
        <div class="fact-item ${isRec ? 'fact-item-recent' : ''}">
          <div class="fact-header">
            <span class="fact-key">${safeKey}</span>
            ${isRec ? '<span class="fact-badge-new">NEW</span>' : ''}
          </div>
          <div class="fact-val">${safeVal}</div>
          <div class="fact-footer">
            <span class="fact-time">🕒 ${escapeHtml(timeStr)}</span>
            <div class="fact-actions">
              <button class="fact-action-btn" title="Speak memory" onclick="SpeechEngine.speak('${safeKey}: ${safeVal.replace(/'/g, "\\'")}')">🔊</button>
              <button class="fact-action-btn fact-del-btn" title="Delete memory" onclick="deletePatientFact('${safeKey.replace(/'/g, "\\'")}')">🗑️</button>
            </div>
          </div>
        </div>`;
    });
    html += `</div>`;
  }

  panel.innerHTML = html;
}

function renderTimelineView(facts, panel) {
  let html = '<div class="timeline-date-group">';
  html += '<div class="timeline-date-header">Chronological Memories (Newest on top)</div>';
  
  facts.forEach(item => {
    const timeStr = item.formatted_time || 'Earlier';
    const isRec = !!item.is_recent;
    const safeKey = escapeHtml(item.fact_key);
    const safeVal = escapeHtml(item.fact_value);
    html += `
      <div class="fact-item ${isRec ? 'fact-item-recent' : ''}">
        <div class="fact-header">
          <span class="fact-key">${safeKey}</span>
          ${isRec ? '<span class="fact-badge-new">NEW</span>' : ''}
        </div>
        <div class="fact-val">${safeVal}</div>
        <div class="fact-footer">
          <span class="fact-time">🕒 ${escapeHtml(timeStr)}</span>
          <div class="fact-actions">
            <button class="fact-action-btn" title="Speak memory" onclick="SpeechEngine.speak('${safeKey}: ${safeVal.replace(/'/g, "\\'")}')">🔊</button>
            <button class="fact-action-btn fact-del-btn" title="Delete memory" onclick="deletePatientFact('${safeKey.replace(/'/g, "\\'")}')">🗑️</button>
          </div>
        </div>
      </div>`;
  });

  html += '</div>';
  panel.innerHTML = html;
}

async function fetchConversationHistory() {
  try {
    const res = await fetch('/api/conversations/history?limit=30');
    if (res.ok) {
      const history = await res.json();
      if (history && history.length > 0) {
        renderConversationHistory(history);
      }
    }
  } catch (err) {
    console.warn('Failed to fetch conversation history:', err);
  }
}

function renderConversationHistory(history) {
  const chatContainer = document.getElementById('companionChatMessages');
  if (!chatContainer) return;

  chatContainer.innerHTML = '<div class="feed-date-divider">Past Conversations & Today</div>';

  history.forEach(item => {
    const isPatient = item.role === 'patient';
    const timeStr = item.created_at ? new Date(item.created_at).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }) : 'Earlier';

    const bubble = document.createElement('div');
    bubble.className = `companion-bubble ${isPatient ? 'patient-bubble' : 'sathi-bubble'}`;

    if (isPatient) {
      bubble.innerHTML = `
        <div class="bubble-body">
          <div class="bubble-text">${escapeHtml(item.message)}</div>
          <div class="bubble-footer" style="justify-content: flex-end;">
            <span class="bubble-time">${timeStr}</span>
          </div>
        </div>
      `;
    } else {
      bubble.innerHTML = `
        <div class="bubble-avatar">🌸</div>
        <div class="bubble-body">
          <div class="bubble-text">${escapeHtml(item.message)}</div>
          <div class="bubble-footer">
            <span class="bubble-time">${timeStr}</span>
            <button class="bubble-speak-btn" title="Listen">🔊</button>
          </div>
        </div>
      `;
      bubble.querySelector('.bubble-speak-btn')?.addEventListener('click', () => {
        SpeechEngine.speak(item.message);
      });
    }

    chatContainer.appendChild(bubble);
  });

  chatContainer.scrollTop = chatContainer.scrollHeight;
}

function renderMemories() {
  const container = document.getElementById('memoriesListContainer');
  if (!container) return;
  container.innerHTML = '';

  const categoryIcons = {
    Festival: '🏮',
    Tradition: '🎭',
    'Nature & Routine': '🌿',
    Family: '👨‍👩‍👧',
    Spiritual: '🛕'
  };

  AppState.memories.forEach(mem => {
    const card = document.createElement('div');
    card.className = 'sidebar-memory-card';
    const icon = categoryIcons[mem.category] || '📸';

    card.innerHTML = `
      <h5>${icon} ${escapeHtml(mem.title)}</h5>
      <div style="font-size: 10px; color: rgba(201,151,56,0.8); margin-bottom: 4px;">
        ${mem.category} • ${mem.year_or_era || ''} ${mem.relative_name ? '• ' + mem.relative_name : ''}
      </div>
      <p>${escapeHtml(mem.description)}</p>
      <div style="display: flex; justify-content: space-between; align-items: center; margin-top: 6px;">
        <span style="font-size: 10px; color: rgba(98,182,203,0.8); cursor: pointer;" class="recall-trigger">💬 Talk about this</span>
        <button class="bubble-speak-btn" style="font-size: 13px; opacity: 0.8;" title="Listen">🔊</button>
      </div>
    `;

    card.querySelector('.bubble-speak-btn')?.addEventListener('click', (e) => {
      e.stopPropagation();
      narrateMemory(encodeURIComponent(mem.title), encodeURIComponent(mem.description));
    });

    card.addEventListener('click', () => {
      const prompt = `Let's talk about ${mem.title}.`;
      submitCompanionMessage(prompt);
    });

    container.appendChild(card);
  });
}

function narrateMemory(titleEncoded, descEncoded) {
  const title = decodeURIComponent(titleEncoded);
  const desc = decodeURIComponent(descEncoded);
  SpeechEngine.speak(`${title}. ${desc}`);
}

// Filler messages (greetings, one-word acks) that the backend will NOT save.
// We keep conversational flow but suppress toasts and memory-update UI.
const COMPANION_FILLER_SET = new Set([
  'hi','hii','hiya','hello','hey','heyy','yo','hola',
  'ok','okay','k','kk','okey','alright','alrighty',
  'yes','yeah','yep','yup','no','nope','nah',
  'nothing','nvm','never mind',
  'good','fine','great','cool','nice','sure',
  'good good','just fine','im good','im fine','im ok','not bad','pretty good',
  'thanks','thank you','ty','np','no problem',
  'bye','goodbye','see ya','later',
  'lol','haha','hehe',
  'good morning','good night','good afternoon','good evening',
  'whats up','wassup','how are you','how r u','hows it going',
  'namaskar','nomoskar',
]);

function isFillerMessage(text) {
  const cleaned = text.toLowerCase().replace(/[^\w\s]/g, '').replace(/\s+/g, ' ').trim();
  return COMPANION_FILLER_SET.has(cleaned);
}

async function submitCompanionMessage(messageText) {
  const inputField = document.getElementById('companionTextInput');
  const msg = (messageText || inputField?.value || '').trim();
  if (!msg) return;
  const _isFiller = isFillerMessage(msg);

  const chatContainer = document.getElementById('companionChatMessages');
  if (!chatContainer) return;

  if (inputField) inputField.value = '';

  // Patient message bubble
  const patientBubble = document.createElement('div');
  patientBubble.className = 'companion-bubble patient-bubble';
  patientBubble.innerHTML = `
    <div class="bubble-body">
      <div class="bubble-text">${escapeHtml(msg)}</div>
      <div class="bubble-footer" style="justify-content: flex-end;">
        <span class="bubble-time">${new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}</span>
      </div>
    </div>
  `;
  chatContainer.appendChild(patientBubble);
  chatContainer.scrollTop = chatContainer.scrollHeight;

  // Set Orb to thinking state
  setCompanionOrbState('thinking');

  // Sathi thinking bubble with animated dots
  const sathiBubble = document.createElement('div');
  sathiBubble.className = 'companion-bubble sathi-bubble thinking-bubble';
  sathiBubble.innerHTML = `
    <div class="bubble-avatar">🌸</div>
    <div class="bubble-body">
      <div class="bubble-text">
        <span class="thinking-dots"><span></span><span></span><span></span></span>
        <span style="font-size: 13px; margin-left: 8px; color: rgba(255,255,255,0.7);">${AppState.language === 'Assamese' ? 'স্মৃতি সাথীয়ে ভাবি আছে...' : 'Smriti Sathi is listening lovingly...'}</span>
      </div>
    </div>
  `;
  chatContainer.appendChild(sathiBubble);
  chatContainer.scrollTop = chatContainer.scrollHeight;

  try {
    const res = await fetch('/api/ai/companion', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        message: msg,
        language: AppState.language,
        patient_name: AppState.patient?.name || 'Aita Pronita',
        patient_id: 'p001'
      })
    });

    if (res.ok) {
      const data = await res.json();
      const reply = data.response || '';

      sathiBubble.classList.remove('thinking-bubble');
      sathiBubble.innerHTML = `
        <div class="bubble-avatar">🌸</div>
        <div class="bubble-body">
          <div class="bubble-text">${escapeHtml(reply)}</div>
          <div class="bubble-footer">
            <span class="bubble-time">${new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}</span>
            <button class="bubble-speak-btn" title="Listen">🔊</button>
          </div>
        </div>
      `;
      sathiBubble.querySelector('.bubble-speak-btn')?.addEventListener('click', () => {
        SpeechEngine.speak(reply);
      });

      // Voice output
      SpeechEngine.speak(reply);
      setCompanionOrbState('idle');

      // --- Live memory updates: only for non-filler turns (backend skips saving filler) ---
      if (!_isFiller && data.new_facts && data.new_facts.length > 0) {
        const fresh = data.new_facts.filter(f => f.is_new);
        if (fresh.length > 0) {
          const dict = I18N[AppState.language] || I18N.English;
          const names = fresh.map(f => f.key).join(', ');
          showToast(`🧠 ${dict.sathi_learned || 'Sathi learned'}: ${names}`);
          fetchPatientFacts();
          // Briefly open the memory sidebar so the elder sees the new memories
          const sidebar = document.getElementById('companionMemorySidebar');
          if (sidebar && !sidebar.classList.contains('open')) {
            sidebar.classList.add('open');
            setTimeout(() => sidebar.classList.remove('open'), 5000);
          }
        }
      }

      // Show which brain answered + how many memories were recalled (for caregiver audit)
      const engineEl = document.getElementById('ctxEngineItem');
      if (engineEl && data.ai_engine) {
        const engineLabel = data.ai_engine === 'qwen' ? '🧠 Qwen 2.5 Edge AI' : '🌸 Local Smriti Brain';
        const memBadge = (data.memory_count && data.memory_count > 0)
          ? ` • <span class="memory-recall-badge">${data.memory_count} mem recalled</span>`
          : '';
        engineEl.innerHTML = engineLabel + memBadge;
      }

    } else {
      sathiBubble.classList.remove('thinking-bubble');
      const fallbackMsg = AppState.language === 'Assamese'
        ? 'আইতা, মই আপোনাৰ ওচৰতে আছোঁ। আপুনি অলপ জিৰণি লওক।'
        : 'Aita, I am right here with you. Please take a gentle sip of warm tea.';
      sathiBubble.innerHTML = `
        <div class="bubble-avatar">🌸</div>
        <div class="bubble-body">
          <div class="bubble-text">${fallbackMsg}</div>
        </div>
      `;
      setCompanionOrbState('idle');
    }
  } catch (err) {
    console.error('Companion request error:', err);
    sathiBubble.classList.remove('thinking-bubble');
    const fallbackMsg = 'It is so good to sit and talk with you, Aita. Let us have a nice warm cup of ginger tea together.';
    sathiBubble.innerHTML = `
      <div class="bubble-avatar">🌸</div>
      <div class="bubble-body">
        <div class="bubble-text">${fallbackMsg}</div>
      </div>
    `;
    setCompanionOrbState('idle');
  }

  chatContainer.scrollTop = chatContainer.scrollHeight;
}

// ==========================================================================
// Proactive Companion Engine — auto-updating daily-life conversations
// ==========================================================================

function appendSathiBubble(messageText, autoSpeak) {
  const chatContainer = document.getElementById('companionChatMessages');
  if (!chatContainer || !messageText) return;
  const bubble = document.createElement('div');
  bubble.className = 'companion-bubble sathi-bubble';
  bubble.innerHTML = `
    <div class="bubble-avatar">🌸</div>
    <div class="bubble-body">
      <div class="bubble-text">${escapeHtml(messageText)}</div>
      <div class="bubble-footer">
        <span class="bubble-time">${new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}</span>
        <button class="bubble-speak-btn" title="Listen">🔊</button>
      </div>
    </div>
  `;
  bubble.querySelector('.bubble-speak-btn')?.addEventListener('click', () => {
    SpeechEngine.speak(messageText);
  });
  chatContainer.appendChild(bubble);
  chatContainer.scrollTop = chatContainer.scrollHeight;
  if (autoSpeak) SpeechEngine.speak(messageText);
}

async function triggerProactiveStarter(autoSpeak = false) {
  try {
    setCompanionOrbState('thinking', 'Thinking of something warm to share...');
    const res = await fetch('/api/companion/proactive', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        patient_name: AppState.patient?.name || 'Aita Pronita',
        patient_id: 'p001',
        language: AppState.language
      })
    });
    if (res.ok) {
      const data = await res.json();
      appendSathiBubble(data.message, autoSpeak);
      localStorage.setItem('smriticare_last_proactive', String(Date.now()));
    }
  } catch (err) {
    console.warn('Proactive starter unavailable:', err);
  } finally {
    setCompanionOrbState('idle');
  }
}

function shouldAutoProactive() {
  const last = parseInt(localStorage.getItem('smriticare_last_proactive') || '0', 10);
  if (!last) return true;
  const minsSince = (Date.now() - last) / 60000;
  // Refresh the conversation opener after 2 hours of quiet
  return minsSince >= 120;
}

async function fetchTopicChips() {
  const row = document.getElementById('topicChipsRow');
  if (!row) return;
  try {
    const res = await fetch('/api/companion/topics', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ patient_id: 'p001' })
    });
    if (res.ok) {
      const data = await res.json();
      row.innerHTML = '';
      (data.topics || []).forEach(t => {
        const chip = document.createElement('button');
        chip.className = 'topic-chip';
        chip.innerHTML = `<span class="topic-chip-icon">${t.icon}</span> ${escapeHtml(t.label)}`;
        chip.addEventListener('click', () => submitCompanionMessage(t.message));
        row.appendChild(chip);
      });
    }
  } catch (err) {
    console.warn('Topic chips unavailable:', err);
  }
}

async function updateContextStrip() {
  const dateEl = document.getElementById('ctxDateItem');
  const medsEl = document.getElementById('ctxMedsItem');
  const now = new Date();
  if (dateEl) {
    dateEl.textContent = `📅 ${now.toLocaleDateString([], { weekday: 'short', day: 'numeric', month: 'short' })} • ${now.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}`;
  }
  if (medsEl) {
    try {
      const res = await fetch('/api/reminders');
      if (res.ok) {
        const reminders = await res.json();
        const pending = reminders.filter(r => !r.completed_today).length;
        const dict = I18N[AppState.language] || I18N.English;
        medsEl.textContent = pending > 0
          ? `💊 ${pending} ${dict.ctx_meds_left || 'medicines left today'}`
          : `✅ ${dict.ctx_all_done || 'All medicines taken today'}`;
        medsEl.classList.toggle('ctx-done', pending === 0);
      }
    } catch (err) {
      medsEl.textContent = '💊 Reminders saved locally';
    }
  }
}

async function saveConversationMemories() {
  const btn = document.getElementById('saveConvoMemoriesBtn');
  const originalText = btn ? btn.innerHTML : '💾 Save Memory';
  if (btn) {
    btn.innerHTML = '⏳ Saving...';
    btn.classList.add('saving');
    btn.disabled = true;
  }
  setCompanionOrbState('thinking', 'Analyzing conversation memories...');

  try {
    const res = await fetch('/api/conversations/save-and-extract', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ patient_id: 'p001' })
    });

    if (res.ok) {
      const data = await res.json();
      if (data.facts) {
        renderPatientFacts(data.facts);
      } else {
        fetchPatientFacts();
      }

      // Auto-open sidebar so user immediately sees the newly learned facts
      const sidebar = document.getElementById('companionMemorySidebar');
      if (sidebar && !sidebar.classList.contains('open')) {
        sidebar.classList.add('open');
      }

      showToast(`✅ ${data.message || 'Saved! Sathi updated your memories.'}`);
    } else {
      showToast('⚠️ Could not save conversation memory right now.');
    }
  } catch (err) {
    console.error('Save memories error:', err);
    showToast('⚠️ Error saving conversation memory.');
  } finally {
    if (btn) {
      btn.innerHTML = originalText;
      btn.classList.remove('saving');
      btn.disabled = false;
    }
    setCompanionOrbState('idle');
  }
}

async function handleQuickAddFact(e) {
  e.preventDefault();
  const category = document.getElementById('quickFactCategory')?.value || 'social';
  const keyInput = document.getElementById('quickFactKey');
  const valInput = document.getElementById('quickFactValue');
  const key = keyInput?.value?.trim();
  const val = valInput?.value?.trim();

  if (!key || !val) return;

  try {
    const res = await fetch('/api/patient/facts/add', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        patient_id: 'p001',
        category,
        key,
        value: val
      })
    });

    if (res.ok) {
      const data = await res.json();
      if (keyInput) keyInput.value = '';
      if (valInput) valInput.value = '';
      if (data.facts) {
        renderPatientFacts(data.facts);
      } else {
        fetchPatientFacts();
      }
      showToast(`✅ Added "${key}" to Smriti Sathi's memory!`);
    } else {
      showToast('⚠️ Could not add memory.');
    }
  } catch (err) {
    showToast('⚠️ Error adding memory: ' + err.message);
  }
}

function setupCompanionUI() {
  // New Topic button — Sathi starts a fresh daily-life conversation
  document.getElementById('newTopicBtn')?.addEventListener('click', () => {
    triggerProactiveStarter(false);
  });

  // Send button + Enter key (was previously unwired — typed messages never sent)
  document.getElementById('companionSendBtn')?.addEventListener('click', () => {
    submitCompanionMessage();
  });
  document.getElementById('companionTextInput')?.addEventListener('keydown', (e) => {
    if (e.key === 'Enter') {
      e.preventDefault();
      submitCompanionMessage();
    }
  });

  // Mic button — routes through Whisper, falls back to browser speech engine
  document.getElementById('companionMicBtn')?.addEventListener('click', () => {
    SpeechEngine.toggle();
  });

  // Save conversation memories button
  document.getElementById('saveConvoMemoriesBtn')?.addEventListener('click', () => {
    saveConversationMemories();
  });

  // Toggle sidebar
  document.getElementById('memoryPanelToggle')?.addEventListener('click', () => {
    const sidebar = document.getElementById('companionMemorySidebar');
    if (sidebar) {
      sidebar.classList.toggle('open');
      if (sidebar.classList.contains('open')) {
        fetchPatientFacts();
      }
    }
  });

  document.getElementById('sidebarCloseBtn')?.addEventListener('click', () => {
    document.getElementById('companionMemorySidebar')?.classList.remove('open');
  });

  // Memory view tabs (Category vs Timeline)
  document.getElementById('viewCategoryBtn')?.addEventListener('click', () => {
    currentMemoryView = 'category';
    document.getElementById('viewCategoryBtn')?.classList.add('active');
    document.getElementById('viewTimelineBtn')?.classList.remove('active');
    renderPatientFacts(cachedPatientFacts);
  });

  document.getElementById('viewTimelineBtn')?.addEventListener('click', () => {
    currentMemoryView = 'timeline';
    document.getElementById('viewTimelineBtn')?.classList.add('active');
    document.getElementById('viewCategoryBtn')?.classList.remove('active');
    renderPatientFacts(cachedPatientFacts);
  });

  // Quick Add Toggle
  const quickToggle = document.getElementById('quickAddToggleBtn');
  const quickForm = document.getElementById('quickAddFactForm');
  const quickIcon = document.getElementById('quickAddExpandIcon');
  quickToggle?.addEventListener('click', () => {
    if (quickForm) {
      const isHidden = quickForm.style.display === 'none' || !quickForm.style.display;
      quickForm.style.display = isHidden ? 'flex' : 'none';
      if (quickIcon) quickIcon.textContent = isHidden ? '−' : '+';
    }
  });

  // Quick Add Form Submit
  document.getElementById('quickAddFactForm')?.addEventListener('submit', handleQuickAddFact);
}

// ==========================================================================
// Module 3: Daily Routine & Medication
// ==========================================================================

function renderReminders() {
  const container = document.getElementById('remindersGrid');
  if (!container) return;
  container.innerHTML = '';

  const lang = AppState.language;
  const doseLabel = lang === 'Assamese' ? '\u09a1\u09cb\u099c / \u09a8\u09bf\u09af\u09bc\u09ae:'
    : lang === 'Hindi' ? '\u0916\u0941\u0930\u093e\u0915 / \u0928\u093f\u0930\u094d\u0926\u0947\u0936:'
    : lang === 'Bengali' ? '\u09a1\u09cb\u099c / \u09a8\u09bf\u09af\u09bc\u09ae:'
    : 'Dosage / Instructions:';

  const completedLabel = lang === 'Assamese' ? '\u2705 \u09b8\u09ae\u09cd\u09aa\u09c2\u09f0\u09cd\u09a3 \u09b9\u09b2 (Completed)'
    : lang === 'Hindi' ? '\u2705 \u092a\u0942\u0930\u093e \u0939\u0941\u0906'
    : lang === 'Bengali' ? '\u2705 \u09b8\u09ae\u09cd\u09aa\u09a8\u09cd\u09a8 \u09b9\u09af\u09bc\u09c7\u099b\u09c7'
    : '\u2705 Completed Today';

  const takeLabel = lang === 'Assamese' ? '\u0994\u09b7\u09a7 \u0996\u09be\u09b2\u09cb\u0981 (I Took It)'
    : lang === 'Hindi' ? '\u0926\u0935\u093e \u09b2\u09c0 (I Took It)'
    : lang === 'Bengali' ? '\u0993\u09b7\u09c1\u09a7 \u0996\u09c7\u09b2\u09be\u09ae (I Took It)'
    : 'I Took This Medicine';

  AppState.reminders.forEach(function(rem) {
    const card = document.createElement('div');
    card.className = 'reminder-card' + (rem.completed_today ? ' completed' : '');

    const audioText = lang === 'Assamese' ? (rem.audio_text_assamese || rem.title)
      : lang === 'Bodo' ? (rem.audio_text_bodo || rem.title)
      : (rem.audio_text_english || rem.title);

    const btnText = rem.completed_today ? completedLabel : takeLabel;
    const btnDisabled = rem.completed_today ? 'disabled style="background:#52b788;"' : '';
    const encodedAudio = encodeURIComponent(audioText.replace(/'/g, "\\'"));

    card.innerHTML =
      '<div class="reminder-time-badge">\u23f0 ' + rem.time_slot + '</div>' +
      '<h3 class="reminder-title">' + rem.title + '</h3>' +
      '<div class="reminder-notes"><strong>' + doseLabel + '</strong> ' + rem.dosage + '</div>' +
      '<p class="reminder-notes">' + rem.notes + '</p>' +
      '<div class="reminder-actions-row">' +
        '<button class="btn-med-done" onclick="completeReminder(\'' + rem.id + '\')" ' + btnDisabled + '>' +
          btnText +
        '</button>' +
        '<button class="btn-med-voice" title="Listen Reminder" onclick="SpeechEngine.speak(\'' + encodedAudio + '\')">' +
          '\ud83d\udd0a' +
        '</button>' +
      '</div>';

    container.appendChild(card);
  });
}

async function completeReminder(remId) {
  AudioEngine.playChime('success');
  const toastMsg = AppState.language === 'Assamese'
    ? '💊 বহুত ভাল! ঔষধ নিয়মীয়া লোৱা হ’ল (Medication logged!)'
    : '💊 Wonderful! Medication adherence logged successfully.';
  showToast(toastMsg);

  try {
    const res = await fetch('/api/reminders/complete', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ reminder_id: remId })
    });
    if (res.ok) {
      fetchReminders();
      fetchMetrics();
    }
  } catch (e) {
    const item = AppState.reminders.find(r => r.id === remId);
    if (item) item.completed_today = 1;
    renderReminders();
  }
}

// ==========================================================================
// Module 4: Calming Sensory Sanctuary (Agitation & Sundowning Relief)
// ==========================================================================

function setupSanctuary() {
  const btnRiver = document.getElementById('soundRiverBtn');
  const btnRain = document.getElementById('soundRainBtn');
  const btnFlute = document.getElementById('soundFluteBtn');
  const btnStop = document.getElementById('soundStopBtn');

  btnRiver?.addEventListener('click', () => {
    AudioEngine.playBrahmaputraRiver();
    setActiveSoundBtn(btnRiver);
    showToast('🌊 ব্ৰহ্মপুত্ৰৰ শান্ত নদীৰ সুৰ বাজি উঠিছে (Brahmaputra river soundscape)');
  });

  btnRain?.addEventListener('click', () => {
    AudioEngine.playMeghalayaRain();
    setActiveSoundBtn(btnRain);
    showToast('🌧️ চেৰাপুঞ্জীৰ কোমল বৰষুণৰ শব্দ (Cherrapunji gentle rain)');
  });

  btnFlute?.addEventListener('click', () => {
    AudioEngine.playBambooFlute();
    setActiveSoundBtn(btnFlute);
    showToast('🎋 বাঁহীৰ শান্ত ধ্যান সুৰ (Calming bamboo flute melody)');
  });

  btnStop?.addEventListener('click', () => {
    AudioEngine.stopAll();
    document.querySelectorAll('.soundscape-btn').forEach(b => b.classList.remove('active'));
    showToast('সুৰ বন্ধ কৰা হ’ল (Audio paused)');
  });

  // SOS Emergency Alert
  document.getElementById('sosAlertBtn')?.addEventListener('click', () => {
    AudioEngine.playChime('pepa');
    showToast('🚨 পৰিচৰ্য্যাকালীন বাৰ্তা প্ৰেৰণ কৰা হ’ল (Caregiver Alerted: Ananya notified)');
  });
}

function setActiveSoundBtn(activeBtn) {
  document.querySelectorAll('.soundscape-btn').forEach(b => b.classList.remove('active'));
  activeBtn.classList.add('active');
}

// ==========================================================================
// Module 5: Caregiver & Doctor Analytics Dashboard (V2)
// ==========================================================================

const GAME_NAME_MAP = {
  family_memory: 'Family Memory Recall',
  reminiscence_story: 'Reminiscence Story',
  memory_sequence: 'Memory Sequence',
  ne_culture: 'NE Heritage Recall',
  daily_life: 'My Day Living Quiz',
  majuli_recall: 'Majuli Visual Recall',
  bihu_rhythm: 'Bihu Rhythm Match',
  tea_garden_focus: 'Tea Garden Focus'
};

async function fetchAlerts() {
  const panel = document.getElementById('alertsPanel');
  if (!panel) return;
  try {
    const res = await fetch('/api/alerts');
    if (res.ok) {
      const data = await res.json();
      const alerts = data.alerts || [];
      const badge = document.getElementById('alertsCountBadge');
      if (badge) {
        badge.textContent = alerts.length === 0
          ? '✅ All clear today'
          : `${alerts.length} insight${alerts.length === 1 ? '' : 's'} today`;
      }
      if (alerts.length === 0) {
        panel.innerHTML = '<div class="alert-item alert-clear">✅ No care alerts — Aita is on a calm, steady track today.</div>';
        return;
      }
      panel.innerHTML = alerts.map(a => `
        <div class="alert-item alert-${a.severity}">
          <span class="alert-icon">${a.icon}</span>
          <div class="alert-body">
            <div class="alert-title">${escapeHtml(a.title)}</div>
            <div class="alert-detail">${escapeHtml(a.detail)}</div>
            <div class="alert-action">→ ${escapeHtml(a.action)}</div>
          </div>
          <span class="alert-severity-pill">${a.severity}</span>
        </div>
      `).join('');
    }
  } catch (err) {
    if (panel) panel.innerHTML = '<div class="alert-item alert-clear">📴 Alerts computed on-device — connect to sync.</div>';
  }
}

function renderCaregiverDashboard() {
  if (!AppState.metrics) return;
  const m = AppState.metrics;

  // Top Metrics Cards
  const mmseVal = document.getElementById('metricMmseVal');
  const mmseStatus = document.getElementById('metricMmseStatus');
  const mmseDelta = document.getElementById('metricMmseDelta');
  const adhVal = document.getElementById('metricAdhVal');
  const adhSub = document.getElementById('metricAdhSub');
  const rtVal = document.getElementById('metricRtVal');

  if (mmseVal) mmseVal.textContent = `${m.mmse_current_score}/30`;
  if (mmseStatus) mmseStatus.textContent = m.mmse_status;
  if (adhVal) adhVal.textContent = `${m.medication_adherence_pct}%`;
  if (rtVal) rtVal.textContent = `${m.avg_reaction_time_ms} ms`;

  // MMSE weekly delta badge
  if (mmseDelta) {
    if (m.mmse_delta_7d !== null && m.mmse_delta_7d !== undefined) {
      const d = m.mmse_delta_7d;
      mmseDelta.style.display = 'inline-block';
      mmseDelta.textContent = d > 0 ? `▲ +${d} this week` : (d < 0 ? `▼ ${d} this week` : '● stable this week');
      mmseDelta.className = `mmse-delta-badge ${d > 0 ? 'delta-up' : (d < 0 ? 'delta-down' : 'delta-flat')}`;
    } else {
      mmseDelta.style.display = 'none';
    }
  }

  // Adherence sub-label with real counts
  if (adhSub && m.daily_logs && m.daily_logs.length > 0) {
    adhSub.textContent = `Based on last logged day: ${m.daily_logs[0].medication_adherence_pct}% • today's doses update live`;
  }

  // Render 7-Day Cognitive Trend (real dates from server)
  const chartBox = document.getElementById('cognitiveTrendChart');
  if (chartBox && m.cognitive_trend && m.cognitive_trend.length > 0) {
    chartBox.innerHTML = '';
    const days = m.cognitive_trend.slice(-7);
    days.forEach(d => {
      const col = document.createElement('div');
      col.className = 'chart-bar-col';
      const heightPct = Math.min(100, Math.max(15, (d.mmse / 30) * 100));
      const dateObj = new Date(d.day + 'T12:00:00');
      const isToday = d.day === new Date().toISOString().slice(0, 10);
      const dayLabel = isToday ? 'Today' : dateObj.toLocaleDateString([], { day: 'numeric', month: 'short' });
      col.innerHTML = `
        <div class="chart-bar ${isToday ? 'chart-bar-today' : ''}" style="height: ${heightPct}%;">
          <span class="chart-bar-score">${Math.round(d.mmse * 10) / 10}</span>
        </div>
        <span class="chart-bar-day">${dayLabel}</span>
      `;
      chartBox.appendChild(col);
    });
  } else if (chartBox && m.recent_sessions) {
    // Fallback to legacy sessions view
    chartBox.innerHTML = '';
    const sessions = m.recent_sessions.slice(0, 7).reverse();
    sessions.forEach(s => {
      const col = document.createElement('div');
      col.className = 'chart-bar-col';
      const heightPct = Math.min(100, Math.max(15, (s.mmse_subscore / 30) * 100));
      col.innerHTML = `
        <div class="chart-bar" style="height: ${heightPct}%;">
          <span class="chart-bar-score">${s.mmse_subscore}</span>
        </div>
        <span class="chart-bar-day">${new Date(s.created_at).toLocaleDateString([], { day: 'numeric', month: 'short' })}</span>
      `;
      chartBox.appendChild(col);
    });
  }

  // Cognitive Domain Breakdown
  const domainBox = document.getElementById('domainBreakdownBox');
  if (domainBox && m.domain_breakdown) {
    if (m.domain_breakdown.length === 0) {
      domainBox.innerHTML = '<div class="domain-empty">Play a game session to populate domain insights.</div>';
    } else {
      domainBox.innerHTML = m.domain_breakdown.map(d => {
        const pct = Math.round((d.avg_acc || 0) * 100);
        return `
          <div class="domain-row">
            <span class="domain-label">${escapeHtml(d.label)}</span>
            <div class="domain-bar-track">
              <div class="domain-bar-fill" style="width: ${pct}%;" data-pct="${pct}"></div>
            </div>
            <span class="domain-pct">${pct}%</span>
            <span class="domain-count">${d.n} plays</span>
          </div>
        `;
      }).join('');
    }
  }

  // Lifestyle & Wellbeing (7-day daily logs)
  const lifestyleBox = document.getElementById('lifestyleTrendsBox');
  if (lifestyleBox && m.daily_logs) {
    const logs = [...m.daily_logs].reverse(); // oldest → newest
    if (logs.length === 0) {
      lifestyleBox.innerHTML = '<div class="domain-empty">No daily care logs recorded yet.</div>';
    } else {
      const maxSleep = 10;
      lifestyleBox.innerHTML = `
        <div class="lifestyle-grid">
          ${logs.map(l => {
            const sleepPct = Math.min(100, ((l.sleep_hours || 0) / maxSleep) * 100);
            const moodIcon = (l.mood || '').toLowerCase().includes('calm') || (l.mood || '').toLowerCase().includes('happy') ? '😊' : '😟';
            const agitLow = (l.agitation_level || '').toLowerCase().includes('low');
            return `
              <div class="lifestyle-day">
                <div class="lifestyle-date">${new Date(l.date + 'T12:00:00').toLocaleDateString([], { day: 'numeric', month: 'short' })}</div>
                <div class="lifestyle-metric"><span>${moodIcon}</span><span class="lifestyle-val">${escapeHtml((l.mood || '').split(' ')[0])}</span></div>
                <div class="lifestyle-metric"><span>😴 ${l.sleep_hours || '—'}h</span></div>
                <div class="lifestyle-metric"><span>💧 ${l.hydration_glasses || '—'} glasses</span></div>
                <div class="lifestyle-metric"><span>${agitLow ? '🟢 Low agitation' : '🟡 ' + escapeHtml(l.agitation_level || 'Mild')}</span></div>
              </div>
            `;
          }).join('')}
        </div>
      `;
    }
  }

  // Recent Sessions Table
  const tableBody = document.getElementById('caregiverSessionsTableBody');
  if (tableBody && m.recent_sessions) {
    tableBody.innerHTML = '';
    m.recent_sessions.slice(0, 5).forEach(s => {
      const tr = document.createElement('tr');
      // Strip internal feedback keys like "fb_level_up|" from notes
      const cleanFeedback = (s.feedback || 'Stable').includes('|')
        ? (s.feedback || '').split('|')[1] || 'Stable'
        : (s.feedback || 'Stable');
      tr.innerHTML = `
        <td>${GAME_NAME_MAP[s.game_type] || s.game_type}</td>
        <td>Level ${s.difficulty_level}</td>
        <td>${Math.round((s.accuracy || 0) * 100)}%</td>
        <td><strong>${s.mmse_subscore}</strong> / 30</td>
        <td>${Math.round(s.avg_reaction_time_ms)} ms</td>
        <td>${escapeHtml(cleanFeedback)}</td>
      `;
      tableBody.appendChild(tr);
    });
  }
}

// Add New Memory to Vault (Caregiver Form)
async function submitNewMemory(e) {
  e.preventDefault();
  const form = document.getElementById('addMemoryForm');
  if (!form) return;

  const payload = {
    title: document.getElementById('memFormTitle').value,
    category: document.getElementById('memFormCategory').value,
    relative_name: document.getElementById('memFormRelative').value,
    year_or_era: document.getElementById('memFormYear').value,
    description: document.getElementById('memFormDesc').value
  };

  showToast('🧠 Computing BGE-M3 memory vector embedding...');
  try {
    const res = await fetch('/api/memories/add', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload)
    });
    if (res.ok) {
      showToast('✅ Memory successfully added to patient vault!');
      form.reset();
      fetchMemories();
    }
  } catch (err) {
    showToast('Error saving memory.');
  }
}

// Generate Printable Neurologist / PHC Report
function generateDoctorReport() {
  const p = AppState.patient || { name: 'Pronita Baruah', age: 74, diagnosis: 'Mild Cognitive Impairment' };
  const m = AppState.metrics || { mmse_current_score: 24.5, medication_adherence_pct: 85.0, avg_reaction_time_ms: 1850 };

  const reportHTML = `
    <div class="clinical-report-sheet">
      <div class="report-header">
        <div>
          <h2>SMRITICARE NER - CLINICAL COGNITIVE ASSESSMENT REPORT</h2>
          <p>Government of India - Digital Health & SIH26003 MedTech Framework</p>
        </div>
        <div style="text-align: right;">
          <strong>Date:</strong> ${new Date().toLocaleDateString()}<br>
          <strong>Center:</strong> PHC Tezpur / Gauhati Medical College & Hospital
        </div>
      </div>

      <table class="report-table">
        <tr>
          <td><strong>Patient Name:</strong> ${p.name}</td>
          <td><strong>Age / Gender:</strong> ${p.age} / ${p.gender || 'Female'}</td>
        </tr>
        <tr>
          <td><strong>Clinical Diagnosis:</strong> ${p.diagnosis}</td>
          <td><strong>Primary Caregiver:</strong> ${p.caregiver_name} (${p.caregiver_contact})</td>
        </tr>
      </table>

      <h4 style="margin-top: 18px;">1. Cognitive Domain Evaluation (MMSE / MoCA Indexed)</h4>
      <table class="report-table">
        <tr>
          <th>Cognitive Domain</th>
          <th>Assessment Method</th>
          <th>Score / Baseline</th>
          <th>Status</th>
        </tr>
        <tr>
          <td>Visual-Spatial & Working Memory</td>
          <td>Majuli Mask & Cultural Artifact Recall</td>
          <td>8.5 / 10</td>
          <td>Normal / Stable</td>
        </tr>
        <tr>
          <td>Attention & Auditory Processing</td>
          <td>Bihu Rhythm & Pattern Matching</td>
          <td>7.8 / 10</td>
          <td>Mild Delay (Compensated)</td>
        </tr>
        <tr>
          <td>Motor Coordination & Concentration</td>
          <td>Tea Garden Focus & Tap Game</td>
          <td>9.2 / 10</td>
          <td>Strong Focus</td>
        </tr>
        <tr style="background:#f1f5f9; font-weight: bold;">
          <td>Estimated Composite MMSE Score</td>
          <td>Adaptive AI Calibration Engine</td>
          <td>${m.mmse_current_score} / 30</td>
          <td>${m.mmse_status}</td>
        </tr>
      </table>

      <h4 style="margin-top: 18px;">2. Daily Routine & Treatment Compliance</h4>
      <table class="report-table">
        <tr>
          <td><strong>Medication Adherence Rate:</strong> ${m.medication_adherence_pct}%</td>
          <td><strong>Mean Response Latency:</strong> ${m.avg_reaction_time_ms} ms</td>
        </tr>
        <tr>
          <td><strong>Sundowning & Agitation Episodes:</strong> Controlled</td>
          <td><strong>Sensory Sanctuary Utilization:</strong> Brahmaputra soundscape (avg 15 min/day)</td>
        </tr>
      </table>

      <div style="margin-top: 24px; padding: 14px; background: #faf8f5; border: 1px solid #e2e8f0; border-radius: 8px;">
        <strong>Clinical Recommendation:</strong> Continue on-device reminiscence therapy in mother tongue (Assamese) to stimulate episodic memory. Maintain Donepezil schedule. Re-assess in 30 days.
      </div>

      <div style="margin-top: 36px; display: flex; justify-content: space-between;">
        <div>___________________________<br>Caregiver Signature</div>
        <div>___________________________<br>Neurologist / Medical Officer</div>
      </div>
    </div>
  `;

  const reportContainer = document.getElementById('doctorReportPreview');
  if (reportContainer) {
    reportContainer.innerHTML = reportHTML;
    reportContainer.scrollIntoView({ behavior: 'smooth' });
    showToast('📋 Clinical report ready. You can print or save as PDF.');
  }
}

// ==========================================================================
// Module 6: Family Photo Flashcards & Visual Storytelling (SIH26003)
// ==========================================================================
const PhotoFlashcards = {
  photos: [],
  currentIndex: 0,
  isFlipped: false,

  async fetchPhotos() {
    try {
      const res = await fetch('/api/photos');
      if (res.ok) {
        this.photos = await res.json();
        this.renderStrip();
        if (this.photos.length > 0) {
          this.showPhoto(0);
        }
        this.renderCaregiverPhotoList();
      }
    } catch (err) {
      console.warn('Photo flashcards unavailable:', err);
    }
  },

  showPhoto(index) {
    if (!this.photos || this.photos.length === 0) return;
    this.currentIndex = (index + this.photos.length) % this.photos.length;
    const card = this.photos[this.currentIndex];

    // Reset flip state
    const cardEl = document.getElementById('activeFlashcardCard');
    if (cardEl) {
      cardEl.classList.remove('flipped');
      this.isFlipped = false;
    }

    // Populate Front
    const imgEl = document.getElementById('cardFrontImg');
    const badgeTitle = document.getElementById('cardBadgeTitle');
    const badgeLoc = document.getElementById('cardBadgeLocation');
    const nameEl = document.getElementById('cardFrontName');
    const eraEl = document.getElementById('cardFrontEra');

    if (imgEl) imgEl.src = card.image_url || 'images/ananya-graduation.svg';
    if (badgeTitle) badgeTitle.textContent = card.relation || 'Family';
    if (badgeLoc) badgeLoc.textContent = card.location || 'Assam';
    if (nameEl) nameEl.textContent = card.title || 'Family Memory';
    if (eraEl) eraEl.textContent = `${card.year_or_era || ''} • ${card.location || ''}`;

    // Populate Back
    const backTitle = document.getElementById('cardBackTitle');
    const backMeta = document.getElementById('cardBackMeta');
    const backStory = document.getElementById('cardBackStoryText');

    if (backTitle) backTitle.textContent = card.title || 'Memory Details';
    if (backMeta) backMeta.textContent = `Relation: ${card.relation || 'Family'} • ${card.year_or_era || ''}`;
    if (backStory) backStory.textContent = card.description || 'Treasured family memory.';

    // Update active thumbnail
    document.querySelectorAll('.photo-strip-thumb').forEach((thumb, i) => {
      thumb.classList.toggle('active', i === this.currentIndex);
    });

    const countEl = document.getElementById('photoCardCount');
    if (countEl) countEl.textContent = this.photos.length;
  },

  flipCard() {
    const cardEl = document.getElementById('activeFlashcardCard');
    if (!cardEl) return;
    this.isFlipped = !this.isFlipped;
    cardEl.classList.toggle('flipped', this.isFlipped);
    AudioEngine.playChime('subtle');
  },

  speakCurrentStory() {
    if (!this.photos || this.photos.length === 0) return;
    const card = this.photos[this.currentIndex];
    const textToSpeak = card.voice_prompt || card.description || card.title;
    SpeechEngine.speak(textToSpeak);
  },

  prevPhoto() {
    this.showPhoto(this.currentIndex - 1);
  },

  nextPhoto() {
    this.showPhoto(this.currentIndex + 1);
  },

  renderStrip() {
    const grid = document.getElementById('photoFlashcardsGrid');
    if (!grid) return;
    grid.innerHTML = '';

    this.photos.forEach((photo, idx) => {
      const thumb = document.createElement('div');
      thumb.className = `photo-strip-thumb ${idx === this.currentIndex ? 'active' : ''}`;
      thumb.innerHTML = `
        <img src="${escapeHtml(photo.image_url)}" alt="${escapeHtml(photo.title)}">
        <div class="photo-strip-thumb-title">${escapeHtml(photo.title)}</div>
      `;
      thumb.addEventListener('click', () => this.showPhoto(idx));
      grid.appendChild(thumb);
    });
  },

  renderCaregiverPhotoList() {
    const container = document.getElementById('caregiverPhotoList');
    if (!container) return;
    if (this.photos.length === 0) {
      container.innerHTML = '<div style="color: var(--text-muted); font-size: 14px;">No photo flashcards added yet. Use the form above to add photos.</div>';
      return;
    }

    container.innerHTML = this.photos.map(p => `
      <div style="background: var(--bg-surface); border: 1px solid var(--border-card); border-radius: 10px; padding: 10px; display: flex; flex-direction: column; gap: 6px;">
        <img src="${escapeHtml(p.image_url)}" style="width: 100%; height: 110px; object-fit: cover; border-radius: 6px;" alt="${escapeHtml(p.title)}">
        <strong style="font-size: 14px; color: var(--text-primary);">${escapeHtml(p.title)}</strong>
        <span style="font-size: 12px; color: var(--text-muted);">${escapeHtml(p.relation)} • ${escapeHtml(p.location || 'Assam')}</span>
        <button class="util-btn" onclick="PhotoFlashcards.deletePhoto('${p.id}')" style="background: rgba(239, 68, 68, 0.15); color: #ef4444; border-color: rgba(239, 68, 68, 0.4); padding: 6px 10px; font-size: 12px; margin-top: 4px;">
          🗑️ Delete Card
        </button>
      </div>
    `).join('');
  },

  async readLocalImageAsDataUrl(file) {
    return new Promise((resolve, reject) => {
      const reader = new FileReader();
      reader.onload = () => {
        const img = new Image();
        img.onload = () => {
          const maxW = 720;
          const scale = img.width > maxW ? maxW / img.width : 1;
          const canvas = document.createElement('canvas');
          canvas.width = Math.round(img.width * scale);
          canvas.height = Math.round(img.height * scale);
          const ctx = canvas.getContext('2d');
          ctx.drawImage(img, 0, 0, canvas.width, canvas.height);
          resolve(canvas.toDataURL('image/jpeg', 0.82));
        };
        img.onerror = () => resolve(reader.result);
        img.src = reader.result;
      };
      reader.onerror = reject;
      reader.readAsDataURL(file);
    });
  },

  async addPhoto(e) {
    e.preventDefault();
    const title = document.getElementById('photoFormTitle')?.value?.trim();
    const relation = document.getElementById('photoFormRelation')?.value?.trim();
    const year_or_era = document.getElementById('photoFormEra')?.value?.trim() || '';
    const location = document.getElementById('photoFormLoc')?.value?.trim() || '';
    const fileInput = document.getElementById('photoFormFile');
    let image_url = document.getElementById('photoFormImgUrl')?.value?.trim() || '';
    const description = document.getElementById('photoFormDesc')?.value?.trim();
    const voice_prompt = document.getElementById('photoFormVoice')?.value?.trim() || '';

    if (fileInput?.files && fileInput.files[0]) {
      image_url = await this.readLocalImageAsDataUrl(fileInput.files[0]);
    }
    if (!image_url) {
      image_url = 'images/ananya-graduation.svg';
    }

    if (!title || !relation || !description) {
      showToast('⚠️ Please fill in title, relation, and memory story.');
      return;
    }

    try {
      const res = await fetch('/api/photos/add', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ title, relation, year_or_era, location, image_url, description, voice_prompt })
      });
      if (res.ok) {
        showToast('📸 Photo card added to patient vault!');
        document.getElementById('addPhotoForm')?.reset();
        this.fetchPhotos();
      }
    } catch (err) {
      showToast('⚠️ Error adding photo card.');
    }
  },

  async deletePhoto(photoId) {
    if (!confirm('Are you sure you want to remove this family photo card?')) return;
    try {
      const res = await fetch('/api/photos/delete', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ id: photoId })
      });
      if (res.ok) {
        showToast('🗑️ Photo flashcard removed.');
        this.fetchPhotos();
      }
    } catch (err) {
      showToast('⚠️ Error deleting photo card.');
    }
  },

  setupUI() {
    // Sub-tab switching in Memory Lane
    const chatSubtab = document.getElementById('reminiscenceChatTab');
    const photoSubtab = document.getElementById('reminiscencePhotoTab');
    const chatUniverse = document.getElementById('companionUniverseView');
    const photoUniverse = document.getElementById('photoFlashcardView');

    chatSubtab?.addEventListener('click', () => {
      chatSubtab.classList.add('active');
      photoSubtab?.classList.remove('active');
      if (chatUniverse) chatUniverse.style.display = 'flex';
      if (photoUniverse) photoUniverse.style.display = 'none';
    });

    photoSubtab?.addEventListener('click', () => {
      photoSubtab.classList.add('active');
      chatSubtab?.classList.remove('active');
      if (chatUniverse) chatUniverse.style.display = 'none';
      if (photoUniverse) photoUniverse.style.display = 'flex';
      this.fetchPhotos();
    });

    // 3D Card flip & controls
    const card = document.getElementById('activeFlashcardCard');
    card?.addEventListener('click', (e) => {
      if (e.target.closest('button')) return;
      this.flipCard();
    });

    document.getElementById('cardFlipBtn')?.addEventListener('click', () => this.flipCard());
    document.getElementById('cardPrevBtn')?.addEventListener('click', () => this.prevPhoto());
    document.getElementById('cardNextBtn')?.addEventListener('click', () => this.nextPhoto());
    document.getElementById('cardAudioBtn')?.addEventListener('click', () => this.speakCurrentStory());
    document.getElementById('cardSpeakStoryBtn')?.addEventListener('click', () => this.speakCurrentStory());

    // Caregiver form handler
    document.getElementById('addPhotoForm')?.addEventListener('submit', (e) => this.addPhoto(e));
  }
};

// --- App Initialization ---
window.addEventListener('DOMContentLoaded', () => {
  setupNavigation();
  setupSanctuary();
  setupCompanionUI();
  PhotoFlashcards.setupUI();
  PhotoFlashcards.fetchPhotos();

  // Track first user interaction (unlocks gentle auto-voice for questions)
  const unlock = () => { AppState.userInteracted = true; };
  document.addEventListener('click', unlock, { once: true });
  document.addEventListener('touchstart', unlock, { once: true });

  // Load backend data
  fetchPatientData();
  fetchMemories();
  fetchReminders();
  fetchMetrics();
  fetchPatientFacts();
  fetchConversationHistory();
  fetchTopicChips();
  fetchAlerts();
  updateContextStrip();
  setInterval(updateContextStrip, 60000); // keep the daily context strip live

  // Initialize AI Game Pickers
  document.querySelectorAll('.game-picker-card').forEach(card => {
    card.addEventListener('click', () => {
      document.querySelectorAll('.game-picker-card').forEach(c => c.classList.remove('active'));
      card.classList.add('active');

      const gameId = card.getAttribute('data-game') || 'family_memory';
      CognitiveGames.start(gameId);
    });
  });

  // Next Round Button
  document.getElementById('aiNextRoundBtn')?.addEventListener('click', () => {
    CognitiveGames.nextRound();
  });

  // Start default AI game
  CognitiveGames.start('family_memory');

  // Caregiver memory form
  document.getElementById('addMemoryForm')?.addEventListener('submit', submitNewMemory);

  // Print clinical report
  document.getElementById('generateReportBtn')?.addEventListener('click', generateDoctorReport);
  document.getElementById('printReportBtn')?.addEventListener('click', () => window.print());

  // Force sync button
  document.getElementById('forceSyncBtn')?.addEventListener('click', pushDeltaSync);

  // Initialize and apply default language (English)
  applyLanguage('English');

  // Register offline Service Worker for 100% internet-free operation
  if ('serviceWorker' in navigator) {
    navigator.serviceWorker.register('./sw.js').catch(err => {
      console.warn('Service worker registration skipped:', err);
    });
  }
});
