# V1 roadmap (বাংলা সারাংশ): diagnosis confirm পর্যন্ত

> মূল ইংরেজি doc: [`../../milestones/README.md`](../../milestones/README.md)। প্রতিটা milestone এর বিস্তারিত তার নিজের ফাইলে। তারিখ: ২২ ডিসেম্বর ২০২৬।

## বড় ছবি

এখন diagnosis তৈরি হয় LLM এর নিজের স্মৃতি থেকে, আর বই খোঁজা হয় শুধু পরে যাচাইয়ের জন্য। নতুন ডিজাইনে ক্রমটা উল্টে যাবে:

1. রোগীর findings দিয়ে প্রথমে সম্ভাব্য রোগ খোঁজা।
2. সেই রোগগুলোর পেডিয়াট্রিশিয়ান-অনুমোদিত **disease card** সরাসরি ID দিয়ে আনা।
3. card থেকে diagnosis করা, আর প্রতিটা দাবির সাথে সূত্র দেওয়া।
4. কোড দিয়ে সেই সূত্র যাচাই করা।
5. calibrated confidence হিসাব করা।
6. ডাক্তারের confirm নেওয়া।

## Milestone গুলো

| # | কী হবে | কীভাবে বুঝব শেষ |
| --- | --- | --- |
| **M00** | টেস্ট সিস্টেম, CI, Langfuse tracing, আর সব সার্ভিসের health check (`doctor.py`) | offline টেস্ট আর CI সবুজ; একটা রানের trace দেখা যায় |
| **M01** | Crash, retry, timeout, JSON parse, double resume ঠিক করা | fault-injection টেস্ট পাস; টানা ২০টা সেশনে ০ crash |
| **M02** | Supabase pgvector এ নতুন knowledge database; Weaviate বাদ | migration আর hybrid query এর টেস্ট পাস |
| **M03** | Nelson বই পড়ার pipeline: সূচিপত্র থেকে heading tree, টেবিল পূর্ণ ইউনিটে, ছবির বর্ণনা; কোন parser সবচেয়ে ভালো তার পরীক্ষা | ৯৯% টেক্সট কভারেজ; টেবিলে ৯৮% নির্ভুলতা; একই রান দুবার দিলে একই ফল |
| **M04** | প্রথম ১০টা রোগের disease card, নিজের ভাষায়, প্রতিটা ঘরে সূত্র, কপিরাইট মিল-পরীক্ষা, পেডিয়াট্রিশিয়ানের সই | ১০টা সই করা card; সূত্র ছাড়া একটাও ঘর নেই |
| **M05** | নতুন retrieval + eval harness (RAGAS + নিজস্ব মাপকাঠি) | Tier **T1** পূরণ |
| **M06** | Diagnosis flow উল্টানো: আগে retrieval, পরে diagnosis; calibrated confidence | gold set এ মাপ নেওয়া; সূত্র ছাড়া দাবি বাদ যায় |
| **M07** | ইনপুট দ্রুত করা: শিশুদের exam ঘর, "সব স্বাভাবিক" বোতাম, structured ল্যাব রিপোর্ট, "রিপোর্টের অপেক্ষায়" অবস্থা | প্রতি কেসে কত সময় লাগে মাপা |
| **M08** | ৫০টা gold case দিয়ে চূড়ান্ত ক্লিনিক্যাল মূল্যায়ন, RAG ছাড়া LLM এর সাথে তুলনা | Tier **T2** পাস, নয়তো কী ঠিক করতে হবে তার তালিকা |

ক্রম: M00 → (M01 আর M02 একসাথে চলতে পারে) → M03 → M04 → M05 → M06 → M07 → M08।

## "Clinical-grade" এর স্তর (সংখ্যাগুলো অস্থায়ী, প্রথম রানের পর আপনি চূড়ান্ত করবেন)

- **T1 (retrieval ঠিক আছে):**
  - সঠিক রোগ প্রথম ৮টার মধ্যে আসে ≥৯৫% কেসে।
  - জরুরি তথ্যের ≥৯৫% আসে।
  - ডোজ আর টেবিলের তথ্য ১০০% আসে।
  - noise ≤১০%।
  - faithfulness ≥০.৯৫।
- **T2 (diagnosis offline এ clinical-grade):**
  - must-not-miss রোগ ১০০% ধরা পড়ে।
  - সঠিক রোগ top-3 এ থাকে ≥৯০% কেসে।
  - সূত্র ছাড়া দাবি একটাও নেই।
  - calibration ভালো (ECE ≤০.১০)।
  - RAG ছাড়া LLM এর চেয়ে ভালো ফল।
- **T3 / T4:** silent mode আর pilot। এগুলো M08 এর পরে আসবে, কারণ RBAC, audit আর ethics approval লাগবে।

যেগুলো কখনো ছাড় দেওয়া হবে না: must-not-miss রোগ বাদ পড়া, ভুল ডোজ, সূত্র ছাড়া দাবি।

## আপনার আর পেডিয়াট্রিশিয়ানের কাজ (পাশাপাশি চলবে)

1. **M04 এর আগে:** ১০টা রোগ বাছাই।
2. **M05 এর আগে:** প্রতিটা রোগের "অবশ্যই থাকতে হবে" এমন তথ্যের তালিকা।
3. **M08 এর আগে:** ৫০টা gold case।

কীভাবে লিখবেন তা আছে [`../../evaluation/gold-set-guide.md`](../../evaluation/gold-set-guide.md) এ। Word বা বাংলায় লিখলেও চলবে।

**Account খুলবেন আপনি** (বিস্তারিত: [`../../architecture/infrastructure.md`](../../architecture/infrastructure.md)):
- Supabase এ `vector` চালু করা, আর টেস্টের জন্য আলাদা একটা dev project
- Langfuse
- কাজ করে এমন Azure embedding আর vision model
- GitHub Actions
- WHO Pocket Book আর বাংলাদেশ IMCI গাইডলাইনের বৈধ কপি

**এখনই করবেন:**
- GitHub এর অনুমতি ঠিক করা
- remote URL এ বসানো token revoke করা

## নতুন সেশন কীভাবে শুরু করবেন

1. নতুন Claude Code সেশন খুলে লিখুন `/milestone-start 00`।
2. Claude সব doc পড়ে বলবে আগের সেশন কোথায় থেমেছিল, তারপর plan mode এ বিস্তারিত ডিজাইন করবে। আপনি approve করবেন।
3. আগে টেস্ট লেখা হবে, তারপর কোড।
4. শেষে `/milestone-verify 00` দিয়ে প্রমাণসহ যাচাই, আর `/session-end` দিয়ে পরের সেশনের জন্য নোট।
