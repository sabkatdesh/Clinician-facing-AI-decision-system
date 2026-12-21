# Version 1: Diagnosis and management (Stage 1 + 2)

Dec 21, 2026 · @Sabkat

## লক্ষ্য ও স্কোপ

ভার্সন ১ হলো লঞ্চ করার মতো প্রথম প্রোডাক্ট: রোগী আসা থেকে provisional diagnosis ও প্রাথমিক management plan পর্যন্ত, প্রতিটা ধাপে ডাক্তারের অনুমোদনসহ। শুরু হবে শিশুরোগ (পেডিয়াট্রিক্স) দিয়ে, বাংলাদেশের জেলা ও উপজেলা পর্যায়ের নন-স্পেশালিস্ট ডাক্তারদের জন্য।

**ভার্সন ১-এ থাকবে:**

- Stage 1: intake, systemic examination সুপারিশ, provisional diagnosis
- Stage 2: investigation plan ও supportive management
- প্রতিটা AI সুপারিশে HITL: accept, modify বা override, override-এ কারণ লেখা বাধ্যতামূলক
- কেস-চক্র: follow-up ভিজিটে SOAP note ও management আপডেট, ডাক্তার বন্ধ না করা পর্যন্ত কেস খোলা (AI আগে থেকে অনুমান করবে না)

**ভার্সন ১-এ থাকবে না:**

- Follow-up prediction ও simulation (ভার্সন ২)
- Final diagnosis ও specific management plan (ভার্সন ২)
- অন্য স্পেশালিটি (gynae-obs, medicine) ও আন্তর্জাতিক বাজার
- অন্য EHR-এর সাথে integration: পার্টনার হাসপাতাল কাগজে চলে, তাই সিস্টেম নিজেই রেকর্ড রাখবে, FHIR কাঠামোয়

## ব্যবহারকারী ও রোল

ভার্সন ১-এ চারটা রোল থাকবে; রোগী নিজে সিস্টেম ব্যবহার করবেন না।

| রোল | কী করতে পারবেন | কী পারবেন না |
| --- | --- | --- |
| Health assistant | নতুন রোগী, intake, vitals, general exam লেখা; AI-এর exam সুপারিশ দেখা | diagnosis বা management অনুমোদন |
| Doctor | সব HITL ধাপে accept / modify / override; exam findings লেখা; চূড়ান্ত সই | অন্য ডাক্তারের সই করা নোট বদলানো |
| Senior doctor / consultant | নিজের ইউনিটের সব রোগী দেখা; override রিভিউ | audit log মুছে ফেলা |
| Admin | ব্যবহারকারী ও রোল তৈরি, হাসপাতালের সেটিংস | রোগীর ক্লিনিক্যাল তথ্য দেখা (break-the-glass ছাড়া) |

## Stage 1: intake থেকে provisional diagnosis

Stage 1-এ AI তিনবার প্রস্তাব দেয়, আর প্রতিবার ডাক্তারের অনুমোদন ছাড়া পরের ধাপে যাওয়া যায় না।

*Diagram: ডাক্তারের অনুমোদন ছাড়া কোনো ধাপ এগোয় না (Stage 1 workflow · ৬ ধাপ, ৩টি HITL, ১টি loop)*

Intake: health assistant · রোগীর তথ্য, complaint, vitals, general exam\
AI: complaint গুছানো (1A) · free text থেকে structured তথ্য\
AI: systemic exam সুপারিশ (1B) · প্রধান + ২টি বিকল্প, কারণ ও সূত্রসহ\
HITL 1: ডাক্তার exam অনুমোদন করেন · accept, modify বা override (কারণসহ)\
HITL 2: ডাক্তার exam findings লেখেন · প্রতিটা system-এর জন্য আলাদা ঘর\
AI: provisional diagnosis · disease card + নিয়ম, ranked differentials\
প্রমাণ পূর্ণ ও · confidence যথেষ্ট?\
HITL 3b: missing data · ডাক্তার AI-এর প্রশ্নের উত্তর দেন · সর্বোচ্চ ৩ বার\
HITL 3: ডাক্তার diagnosis রিভিউ করেন · accept বা override (কারণসহ)\
Stage 2-এ যায় · investigation ও management\
না\
হ্যাঁ\
আবার চালায়

প্রমাণ অসম্পূর্ণ হলে বা top ২টি diagnosis খুব কাছাকাছি হলে AI ডাক্তারকে নির্দিষ্ট প্রশ্ন করে আবার diagnosis চালায়। তিনবারের পরও অনিশ্চিত থাকলে সিদ্ধান্ত সরাসরি ডাক্তারের হাতে যায়।

## Stage 2: investigation ও supportive management

ডাক্তার provisional diagnosis অনুমোদন করলে Stage 2 নিজে থেকে শুরু হবে। প্রতিটা ধাপে AI-এর প্রস্তাব আগে নিয়মভিত্তিক safety check পার হবে, তারপর ডাক্তারের সামনে যাবে।

1. **Investigation plan:** কোন ল্যাব বা ইমেজিং লাগবে, প্রতিটার কারণ, অগ্রাধিকার (urgent / routine) আর কী ফল পেলে diagnosis নিশ্চিত বা বাতিল হবে।
2. **Supportive management:** ওষুধ, ফ্লুইড, ডায়েট, বিশ্রাম ও counseling। শিশুর ওজন অনুযায়ী ডোজ হিসাব করবে dosing engine, LLM না।
3. **Safety check:** drug–allergy, drug–drug interaction, সর্বোচ্চ ডোজ আর red-flag নিয়ম। কোনো নিয়ম ভাঙলে প্রস্তাব আটকে যাবে আর ডাক্তারকে কারণ দেখাবে।
4. **HITL:** ডাক্তার পুরো plan বা প্রতিটা আইটেম accept, modify বা override করবেন। override-এ কারণ লেখা বাধ্যতামূলক।
5. **সংরক্ষণ:** অনুমোদিত plan FHIR কাঠামোয় (ServiceRequest, MedicationRequest, CarePlan) draft থেকে signed অবস্থায় যাবে।
6. **Follow-up note:** পরের ভিজিটে ডাক্তার SOAP note লিখবেন, আর AI সেই অবস্থা দেখে management আপডেট প্রস্তাব করবে (নিচে কেস-চক্র)। এই note-গুলোই ভার্সন ২-এর ডেটা।

## কেস-চক্র: follow-up ও কেস বন্ধ

প্রতিটা রোগীর অসুখের জন্য একটা কেস (FHIR EpisodeOfCare) খোলা হয়, আর সেটা খোলা থাকে যতক্ষণ না ডাক্তার নিজে বন্ধ করেন। প্রতিটা ভিজিট একটা আলাদা Encounter।

*Diagram: ডাক্তার বন্ধ না করা পর্যন্ত কেস খোলা থাকে (কেসের অবস্থা · ৪টি অবস্থা)*

চলমান · পরের ভিজিটের তারিখ ঠিক\
follow-up বাকি · ডাক্তারের তালিকায় দেখায়\
Lost to follow-up · resolved না, ফল অজানা\
বন্ধ (শুধু ডাক্তার) · সেরে গেছে / রেফার / মৃত্যু\
follow-up ভিজিট: management আপডেট\
তারিখ পার\
রোগী এলেন\
N দিন পার\
ফিরে এলেন: কেস আবার খোলে\
ডাক্তার বন্ধ করেন

1. **প্রথম ভিজিট:** Stage 1 ও 2 শেষে কেস "চলমান"; ডাক্তার পরের ভিজিটের তারিখ দেন।
2. **পরের ভিজিট:** ডাক্তার SOAP note লেখেন; AI রোগীর বর্তমান অবস্থা দেখে management আপডেট প্রস্তাব করে (স্তর বাড়ানো, কমানো, বন্ধ, নতুন পরীক্ষা)। ডাক্তার অনুমোদন বা override করেন; এটা যতবার ভিজিট ততবার চলে।
3. **তারিখ পার হলে:** কেস “follow-up বাকি”, আর ডাক্তারের তালিকায় দেখায় কোন রোগী আসেননি।
4. **N দিন পরেও না এলে:** কেস “lost to follow-up”, resolved না। N হাসপাতাল ঠিক করবে, ডিফল্ট ১৫ দিন।
5. **রোগী ফিরলে:** কেস আবার "চলমান"; লগে থাকে কবে বন্ধ হয়েছিল, কবে খুলল, কে খুললেন।
6. **বন্ধ:** শুধু ডাক্তার, কারণসহ: সেরে গেছে, রেফার, বা মৃত্যু।

সিস্টেম কখনো নিজে থেকে “resolved” লিখবে না: রোগী না আসার কারণ সুস্থতা, অন্য হাসপাতাল বা অবনতি, যেকোনোটাই হতে পারে। সব অবস্থা-পরিবর্তন audit log-এ থাকে: কে, কখন, কী।

## এখন কোডে যা আছে বনাম যা বানাতে হবে

Stage 1-এর বেশিরভাগ কাজ করে; Stage 2, safety engine আর নতুন knowledge base এখনো বাকি।

**এখন আছে (`app/` ও `frontend/`):**

- ৫ ধাপের intake ফর্ম (Step1Who থেকে Step5History)
- Stage 1A complaint extraction, 1B exam সুপারিশ, HITL 1–3 ও 3b-এর স্ক্রিন
- LangGraph pipeline, Postgres checkpoint, Celery worker
- CRAG যাচাই: ৬ ধাপের chain-of-thought, ০.৯০ threshold, সর্বোচ্চ ৩ বার
- Weaviate retrieval, Cohere rerank, chapter matching
- Supabase-এ doctor auth, patient, session, HITL log, final report

**বানাতে বা বদলাতে হবে:**

- [ ] Stage 2-এর নোড ও স্ক্রিন: investigation plan, supportive management
- [ ] Pediatric dosing engine ও safety rules (allergy, interaction, red-flag)
- [ ] নতুন ingestion pipeline ও disease card knowledge base
- [ ] ০.৯০ self-reported confidence-এর বদলে calibrated confidence
- [ ] চারটা রোলসহ role-based access, এখন শুধু doctor login আছে
- [ ] FHIR resource হিসেবে ডেটা রাখা, Provenance ও AuditEvent log; FHIR API ও SMART on FHIR sandbox demo
- [ ] Override-এর কারণ আলাদা structured field হিসেবে রাখা
- [ ] বাংলাদেশের ভেতরে ডেটা রাখার ব্যবস্থা (PDPO 2025)

## Knowledge base ও retrieval

হাফ রিট্রিভাল থামানোর উপায় ছোট টুকরা খোঁজা না, বরং প্রতিটা রোগের জন্য একটা পূর্ণ ও যাচাই করা “disease card”। কার্ড পুরোটা একসাথে model-এর কাছে যাবে, তাই management-এর অংশ আর হারাবে না।

**Disease card-এ থাকবে:** সংজ্ঞা, diagnostic criteria, প্রয়োজনীয় systemic exam, investigation, first-line ও escalation management, ওজন-ভিত্তিক ডোজ, red flag, complication, আর প্রতিটা তথ্যের সাথে সূত্র (বই, অধ্যায়, পৃষ্ঠা)।

**কার্ড বানানোর পদ্ধতি:**

1. PDF পড়া: PaddleOCR-VL (Apache-2.0), কঠিন পাতায় দ্বিতীয় পার্সার হিসেবে Mistral OCR। টেবিল পুরোটা এক ইউনিট, ফ্লোচার্ট ছবি + decision-path টেক্সট।
2. বইয়ের heading tree বানানো, প্রতিটা রোগের সব সেকশন একসাথে জোড়া দেওয়া।
3. LLM দিয়ে schema অনুযায়ী কার্ডের খসড়া, নিজের ভাষায়।
4. পেডিয়াট্রিশিয়ানের রিভিউ ও অনুমোদন; অনুমোদিত কার্ডই শুধু প্রোডাক্টে যাবে।

**Retrieval:** রোগীর তথ্য থেকে hybrid search ও rerank দিয়ে প্রথমে সম্ভাব্য রোগের কার্ড বেছে নেওয়া, তারপর পুরো কার্ড model-এ দেওয়া। কার্ডে নেই এমন প্রশ্নে বইয়ের পুরো parent সেকশন ফেরত আসবে, ছোট টুকরা না।

**কপিরাইট:** Cecil, Davidson, Nelson Elsevier-এর কপিরাইট করা বই। প্রোডাক্টে বইয়ের লেখা হুবহু থাকবে না, শুধু নিজের ভাষায় লেখা কার্ড ও সূত্রের নাম। সাথে যোগ হবে WHO ও বাংলাদেশের জাতীয় গাইডলাইন (IMCI ইত্যাদি)। লঞ্চের আগে আইনি পরামর্শ নিতে হবে।

## Safety, confidence ও নিয়মভিত্তিক ইঞ্জিন

যে কাজে ভুল হলে রোগীর ক্ষতি হয়, সেখানে LLM সিদ্ধান্ত নেবে না; সেগুলো চলবে নির্দিষ্ট নিয়মে।

**নিয়মভিত্তিক ইঞ্জিন (LLM ছাড়া):**

- Dosing: ওজন ও বয়স অনুযায়ী ডোজ, সর্বোচ্চ ডোজ সীমা, ফ্লুইড হিসাব
- Interaction: drug–drug ও drug–allergy, স্থানীয় ওষুধের তালিকা (formulary) ধরে
- Red flag: IMCI danger sign-এর মতো নিয়ম, যা AI-এর উত্তর যা-ই হোক সবসময় সতর্কতা দেবে
- Vitals: বয়স অনুযায়ী স্বাভাবিক সীমার বাইরে গেলে চিহ্ন

**Confidence:** LLM-এর নিজের বলা confidence-এ ভরসা করা যায় না (JMIR 2025-এর একটা গবেষণায় accuracy-র সাথে সম্পর্ক r = −০.৪০)। তাই ০.৯০ threshold-এর বদলে:

- একই প্রশ্ন কয়েকবার চালিয়ে উত্তরের মিল (self-consistency), সাথে token probability
- Top ২ diagnosis কাছাকাছি হলে বা কার্ডের criteria অপূর্ণ থাকলে ডাক্তারকে missing data জিজ্ঞেস করা
- Gold set দিয়ে threshold ঠিক করা, অনুমানে না

**বাকি সব নিয়ম:** AI-এর সব আউটপুট draft, ডাক্তারের সই ছাড়া চূড়ান্ত হবে না। প্রতিটা সুপারিশের সাথে কার্ডের সূত্র দেখানো হবে, যাতে ডাক্তার নিজে যাচাই করতে পারেন।

## Privacy, FHIR ও RBAC

ভার্সন ১-এ পূর্ণ EHR integration লাগবে না, কিন্তু নিচের কাঠামো এখনই রাখতে হবে; পরে যোগ করা অনেক বেশি খরচের।

- **FHIR R4 কাঠামো:** Patient, Encounter, Observation, Condition, ServiceRequest, MedicationRequest, CarePlan। Open-source সার্ভার হিসেবে HAPI FHIR বা Medplum।
- **Audit:** প্রতিটা AI আউটপুট, ব্যবহৃত কার্ড, model version ও ডাক্তারের সিদ্ধান্ত FHIR Provenance ও AuditEvent হিসেবে লগ, যা কেউ মুছতে পারবে না।
- **Access control:** Keycloak দিয়ে রোল (উপরের টেবিল), সাথে care-team নিয়ম: ডাক্তার শুধু নিজের রোগী দেখবেন। জরুরি অবস্থায় break-the-glass, কারণসহ লগ।
- **AI-ও একই নিয়মে:** retrieval ও pipeline চলবে যিনি চালাচ্ছেন তাঁর permission নিয়ে।
- **ডেটার জায়গা:** PDPO 2025 দেশের বাইরে ডেটা পাঠানো সীমিত করে। রোগীর ডেটা দেশের সার্ভারে রাখা বা LLM-এ পাঠানোর আগে নাম-ঠিকানা সরানোর ব্যবস্থা নিতে হবে। আইনটা এখনো চূড়ান্ত কিনা যাচাই করা বাকি।
- **Encryption:** ডেটাবেসে ও পাঠানোর সময় দুই জায়গায়।

**Interoperability demo:** কোনো হাসপাতালের EHR ছাড়াই পাবলিক sandbox-এ দেখানো হবে যে সিস্টেম যেকোনো FHIR-সমর্থিত EHR-এ বসানো যায়।

- **FHIR R4 API:** রোগী, encounter, observation, condition ও plan FHIR ফরম্যাটে পড়া ও লেখা।
- **SMART on FHIR app:** SMART Health IT sandbox-এ (পরে Epic-এর developer sandbox-এ) EHR-এর ভেতর থেকে অ্যাপ চালু হয়ে টেস্ট রোগীর ডেটা পড়বে ও diagnosis দেখাবে।
- **CDS Hooks:** EHR-এ রোগী খুললে (`patient-view`) বা ওষুধ লিখলে (`order-sign`) সিস্টেম নিজে থেকে পরামর্শের কার্ড দেখাবে।
- **প্রমাণ:** demo-র ভিডিও ও লিংক ইনভেস্টর, রিভিউয়ার ও হাসপাতালকে দেখানোর জন্য।

## কাগজে চলা হাসপাতালে কাজ

পার্টনার হাসপাতাল এখনো কাগজে রেকর্ড রাখে, তাই ভার্সন ১-এ EHR integration লাগবে না; সিস্টেম নিজেই রোগীর একমাত্র ডিজিটাল রেকর্ড হবে।

- **দ্রুত তথ্য লেখা:** ড্রপডাউন, আগে থেকে ভরা অপশন, ছোট ফর্ম। লিখতে কাগজের চেয়ে বেশি সময় লাগলে ডাক্তাররা ব্যবহার করবেন না, তাই silent mode-এ প্রতি রোগীর সময় মাপা হবে। পরে বাংলা ও ইংরেজি ভয়েস ইনপুট।
- **প্রিন্ট:** অনুমোদিত prescription, investigation তালিকা ও follow-up note প্রিন্ট করে ফাইলে রাখা যাবে, কারণ হাসপাতালের বাকি কাজ কাগজেই চলবে।
- **রেকর্ড ও ব্যাকআপ:** এটাই একমাত্র ডিজিটাল কপি, তাই নিয়মিত স্বয়ংক্রিয় ব্যাকআপ ও restore পরীক্ষা শুরু থেকেই। এই follow-up ডেটাই ভার্সন ২-এর ভিত্তি।
- **খোলা প্রশ্ন:** ইন্টারনেট দুর্বল হলে অফলাইনে চলা লাগবে কিনা, পার্টনার হাসপাতালের সংযোগ দেখে ঠিক করতে হবে।

## মূল্যায়ন ও লঞ্চের শর্ত

ভার্সন ১ লঞ্চ হবে তিনটা ধাপে, আর প্রতিটা ধাপে যাওয়ার আগে শর্ত পূরণ করতে হবে।

1. **Offline মূল্যায়ন:** পেডিয়াট্রিশিয়ানের বানানো ১০০–২০০টা বাংলাদেশি কেসের gold set। মাপা হবে: top-3 diagnosis accuracy, management checklist-এর কতটুকু আসলো, ডোজের ভুল, red flag মিস, আর calibration। GPT-5-শ্রেণীর মডেল একা কেমন করে, তার সাথে তুলনা।
2. **Silent mode:** পার্টনার হাসপাতালে আসল রোগীতে চলবে, কিন্তু ডাক্তার AI-এর উত্তর দেখবেন না; পরে ডাক্তারের সিদ্ধান্তের সাথে তুলনা।
3. **Live pilot:** অল্প কয়েকজন ডাক্তারের হাতে, সব override ও ভুলের ঘটনা সাপ্তাহিক রিভিউ।

**প্রতিটা ধাপে যাওয়ার শর্ত:**

- [ ] Gold set-এ কোনো গুরুতর ডোজ ভুল বা red flag মিস নেই
- [ ] সব কার্ড পেডিয়াট্রিশিয়ানের অনুমোদিত
- [ ] Audit log ও রোল-ভিত্তিক access পরীক্ষা করা
- [ ] পার্টনার হাসপাতালের লিখিত অনুমতি ও ethics approval
- [ ] কপিরাইট ও PDPO নিয়ে আইনি পরামর্শ

**খোলা প্রশ্ন:** accuracy-র লক্ষ্যমাত্রা কত হবে, সেটা gold set-এর প্রথম ফল দেখে ঠিক করতে হবে।
