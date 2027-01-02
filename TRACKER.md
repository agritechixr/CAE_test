# Development Tracker

A running record of everything added or changed during development, the
decisions behind it, and what is still open. Newest entries go at the top of
the **Change log**.

## Roadmap progress

| Week | Milestone | Status | Completed |
|---|---|---|---|
| 1 | Project foundation | ✅ Done | 2026-12-15 |
| 2 | Authentication and student portal | ✅ Done | 2026-12-15 |
| 3 | Question management | ✅ Done (tools + 18 starter questions; bank content still to be written) | 2026-12-15 |
| 4–5 | Mock test engine | ✅ Done | 2026-12-15 |
| 6 | Results and analytics | ✅ Done | 2026-12-15 |
| 7 | Payments and test series | ✅ Done (needs Razorpay keys to take real payments) | 2026-12-16 |
| 8 | Deployment and testing | ✅ Done (deployment kit and tests; the actual VPS, domain and beta launch need the owner: items 26–28) | 2026-12-16 |

## Open items and decisions needed

| # | Item | Owner | Status |
|---|---|---|---|
| 1 | Decide which UPSC exam to target (ESE has no Agricultural Engineering stream). `UPSC_IES` is seeded but inactive. | Product | Open |
| 2 | Verify GATE AG and ICAR PG patterns against the latest official notifications, then set `is_verified`. | Content | Open |
| 3 | BPSC Agricultural Engineering Papers 1 and 2 now have a pattern taken from the 2023 question booklets (100 MCQs, 200 marks, 2 each, 2 hours, no negative marking), marked unverified: confirm it against the current advertisement and tick it verified in Admin. Decide which other states to add. (UPPSC: item 10; RPSC: item 11.) | Content | Partly done |
| 4 | Create a GitHub repository and push: https://github.com/agritechixr/CAE_test (public; private for part of 2026-12-18, public again the same day because private repositories need a paid GitHub plan for the build features). | Dev | Done 2026-12-15 |
| 5 | Run `docker compose up --build` (dev) and `docker-compose.prod.yml` on a machine with Docker: not yet built (no Docker on the development Mac). Compose files and scripts are syntax-checked; backup/restore scripts tested against PostgreSQL directly. | Dev | Open |
| 6 | Terms of service, privacy, refund policy, GST/business registration before launch. Razorpay requires the policy pages to be linked on the site before activating live payments. | Business Draft pages are live (2026-12-18): /terms, /privacy, /refund-policy, /contact. Owner: read them (ideally with a lawyer or CA), set `BUSINESS_NAME` and the `CONTACT_*` values on the server, confirm the 7-day refund rule; GST registration still open. | Business | Partly done |
| 7 | Add official syllabus PDFs for ICAR PG and UPPSC (BPSC and RPSC added 2026-12-15). | Content | Open |
| 8 | Confirm Agricultural Engineering eligibility for CWC Management Trainee (Technical) in the next CWC advertisement. | Content | Open |
| 9 | OTP by email over SMTP added 2026-12-16 (logins by mobile number get the code by email). Still to choose: the SMTP provider (Gmail app password for the beta; SES/Brevo/ZeptoMail later) and an SMS provider (MSG91/Twilio; India needs DLT registration). Phone-number verification needs SMS. | Business/Dev | Open (SMS) |
| 10 | UPPSC AE: send the official Agricultural Engineering syllabus for Mains Papers I and II, the question split inside each Mains paper, and the official notification PDF; then verify the three papers. | Content | Open |
| 11 | RPSC Assistant Agriculture Engineer: confirm the negative marking (the syllabus says only "There will be Negative Marking"; 1/3 assumed) and the year from the advertisement, then verify the pattern. The 2026 question paper's instructions agree (150 questions, 2 h 30 min, one-third deducted per wrong answer); the advertisement is still to be checked before marking the pattern verified. | Content | Open |
| 12 | RPSC Assistant Agriculture Engineer: General Hindi and General Studies are not in RPSC's official syllabus for this post (Agriculture Engineering only); they follow the UPPSC syllabus. Replace them if RPSC publishes its own, and decide whether mock tests should include them. | Content | Open |
| 13 | Write the real question bank: subject experts to author or import questions per exam and topic (starter file has 18). Keep paid questions out of this public repository (import them from files kept elsewhere). | Content | Open |
| 14 | Upgrade Next.js 15 → 16 for the PostCSS advisory. Done in build v1.1.0: Next 16.5.3, `npm audit` reports 0 vulnerabilities, `middleware.ts` renamed `proxy.ts` (Next 16 convention). | Dev | Done 2026-12-18 |
| 16 | Scanned (image-only) question papers: OCR is not set up, so "Extract questions" finds no text in them. Options: Tesseract (free, Hindi + English) or a paid OCR/AI service. Type or import those papers meanwhile. | Dev | Open |
| 17 | Documents in production: stored in the backed-up app data volume (or Google Drive, item 25). Later, if the library grows: Cloudflare R2 or S3 with short-lived signed links (only `app/storage.py` needs a new class). | Dev | Open (later) |
| 18 | Answer keys published separately (e.g. BPSC): match an uploaded answer key to the extracted questions automatically. Today the answers are ticked by hand on the review screen. | Dev | Open |
| 19 | Copyright: previous-year papers are government/commission papers, but coaching-made copies (with their branding) and paid notes are not ours. Use only the questions, retype explanations in our own words, and keep the files private. | Business | Open |
| 15 | Orders and entitlements now use CSV user ids (migration 0010, 2026-12-16), like questions, tests and attempts. The unused PostgreSQL `users`/`audit_logs`/`auth_tokens` tables remain; consider moving accounts into PostgreSQL once there are many thousands of students. | Dev | Done 2026-12-16 |
| 20 | Section-wise timers (e.g. CWC MT has a time limit per section). | Dev | Done 2026-12-18 (own time bank per section, switchable) |
| 21 | Paid access: tests not marked Free open only through a valid test series (Week 7). | Dev | Done 2026-12-16 |
| 22 | Answer positions: checked 2026-12-18 on every published MCQ; the correct option is spread evenly over A–D in every source (about 25% each), so no option shuffling is needed. Past papers keep their original option order. | Content | Done 2026-12-18 |
| 23 | Look over the exam screen and result charts on a phone and a laptop. Done 2026-12-18: exam screen, result page, My results and dashboard checked at 375 px; the exam buttons and the dashboard progress strip were fixed for phones. | Dev | Done 2026-12-18 |
| 25 | Google Drive connected 2026-12-15 (folder "exam_storage"; `DOCUMENTS_STORAGE=gdrive` in `backend/.env`; upload/download/delete checked). Still to do (**urgent: the nightly off-site backups now depend on it**): click **Publish app** in Google Auth Platform → Audience, otherwise Google ends the login after 7 days (then run `python -m app.gdrive_auth backend/data/google_client_secret.json` again). | Owner | Open (publish app) |
| 26 | Razorpay: complete KYC, create test-mode keys and the webhook, run the test-mode checklist in docs/deployment.md §8, then switch to live keys. | Owner | Open |
| 27 | Rent the VPS (2 vCPU / 4 GB, India region), buy the domain, point DNS, fill `deploy/stack.env` and `deploy/backend.env`, start the stack and pass `deploy/smoke_test.py`. | Owner/Dev | Open |
| 28 | Beta launch: work through the checklist in docs/deployment.md §8 (content, free demo tests, coupon for testers, backups copied off the server, policy pages), then invite 20–50 students. | Owner | Open |
| 29 | Copy backups off the server every day. | Owner/Dev | Done 2026-12-18 (encrypted copy to Google Drive nightly; needs item 25's Publish app or it stops after 7 days) |
| 30 | GST invoices/receipts for purchases (the purchases page shows the Razorpay payment ID; a downloadable invoice needs the GSTIN and business details). | Business/Dev | Open |
| 31 | Rate limits are counted per API worker process (in memory). Enough for the beta; for several servers move them (and pending OTPs, now in a shared file) to Redis. | Dev | Open (later) |
| 24 | Full GATE AG papers now exist as tests: the previous-year papers 2012 and 2014–2022 (item 32). Topic-wise and mixed full-length tests from the bank still need the written bank (item 13). | Content | Partly done 2026-12-16 |
| 32 | GATE AG previous-year papers 2007–2011 and 2013 are not loaded: their PDFs have no answer key and only official keys are used. Send the official keys (or decide to use another source) and they can be added the same way. 2007–2011 are scans and 2007–2009 follow the old pattern (85 questions / 150 marks or 60 questions, no GA section). | Owner/Content | Open |
| 33 | The 646 previous-year questions have no written solutions yet (the loader reports "No solution yet"). Write them in our own words (item 19). | Content | Open |
| 34 | Previous-year tests are all marked Free; change it per test in Admin → Tests if some should be paid. Managing them needs an admin account: `python -m app.auth.manage make-admin <email>`. | Owner | Open |
| 35 | Previous-year paper limits: GATE 2021 AG Q.14 (paper AG Q.4) officially accepts two ranges (13.47–13.57 or 15.93–16.03) but a NAT answer here has one range, so 13.47–13.57 is used and the solution text says so. Linked-answer pairs (2012) are scored independently, with negative marks on both. "Marks to All" questions are left out (2019 AG Q.37 and Q.55, 2012 AG Q.42 and Q.45), so those tests total 96 marks. | Dev | Open (known limits) |
| 36 | BPSC AE 2023 Papers I and II are loaded with answers worked out by our team (no official key was available). Check them against BPSC's official final answer key for booklet series A when you have it, and correct any that differ (Admin → Questions, codes `BPSCAE23P1-Qnn` / `BPSCAE23P2-Qnn`). A few were judgment calls: Paper I Q.37, 48, 57, 68, 81, 99; Paper II Q.5, 8, 15, 17, 18, 25, 28, 40, 41, 47, 49, 53, 56, 59, 61, 65, 73–77, 88. The tests and every solution say the answers are not BPSC's official key. Questions are in English only (the booklet's standard version); the Hindi text in the PDFs is in a legacy font. | Owner/Content | Open |
| 37 | The syllabus crosswalk (`backend/app/seed/crosswalk.py`) links each state exam topic to the GATE/ICAR topics it covers; test generation uses it to draw from every exam's bank. The links are our judgment: a subject expert should review them, especially BPSC Paper 2 (food processing, farm power) and UPPSC Engineering Aptitude. Topics with no counterpart (Workshop Technology, Factory Management, Rajasthan programmes) stay with their own exam. General Hindi: the UPPSC/RPSC topics for idioms, one-word substitution, spelling and synonyms link to the matching BPSC General Hindi topics (2026-12-19). Edit the file and re-run the seed to change them. | Content | Open |
| 38 | 157 new practice questions written from the study material in `books/` (hydrology, groundwater and wells, open channels and rivers, drip irrigation, water planning) are published with source **AI-generated** and worked solutions. An expert should review them (Admin → Questions, filter AI-generated; codes `WRHYD-`, `WRGW-`, `WROCF-`, `WRDRP-`) and change the source to Original once checked. The source files are private (`paper/bank/`); `books/` is third-party material and is git-ignored. | Content | Open |
| 39 | Six free topic practice tests were built from the whole bank (GATE AG: Hydrology, Groundwater hydrology, Wells and pumps, Fluid mechanics and open channel flow; BPSC AE: Hydrology, Groundwater and wells). Each mixes GATE and BPSC previous-year questions with the new questions. Review them in Admin → Tests and change free/paid as needed. | Owner | Open |
| 40 | Theory/numerical mix: every question is marked theory or numerical (needs a calculation). Existing questions were classified automatically (migration 0012); 12 past-paper guesses were corrected by hand on the dev database (BPSC 2023 Paper II Q.13, 45, 53 and GATE 2016 Q.27 set to theory; GATE 2012 Q.7, 2016 Q.14, 2017 Q.12, 2018 Q.5, 2019 Q.40, 2020 Q.11 and Q.42, 2022 Q.36 set to numerical). Re-apply these on the production database after migrating (Admin → Questions → Kind). Pattern shares are set from past papers for GATE AG (30% GA, 80% technical), BPSC AE (5%) and RPSC AE (3%, from the 2026 paper); ICAR PG 18% (111 of 600 questions in the 2020–2024 papers); set the UPPSC share once its papers are loaded, or choose a share per test. | Content | Open |
| 41 | RPSC Assistant Agriculture Engineer 2026 paper (150 questions, codes `RPSCAE26-Qnn`) is loaded as a free previous-year test with answers worked out by our team; RPSC's official answer key was not used. Check against the official final key when available and correct any that differ (Admin → Questions). The copy we had was a coaching institute's typed version: only the questions were used, its branding and adverts were left out, explanations are our own, and the file stays private (`paper/rajasthanpcs/`). Where our answer differs from the coaching copy's marked answer: Q.13 (drip system, ours D) and Q.113 (survey instrument, ours C). Judgment calls where we kept the coaching answer: Q.3, 22, 93, 102, 111, 116, 146 (Q.111, 116 and 146 say so in the solution). Printing errors fixed: Q.103 options (b) and (c) were identical, (c) read as q^{3/2}; Q.126 option (b) "by 105" read as "by 10%". Q.54 and Q.87 ask the same thing in the paper; both are kept. Questions are in English only. | Owner/Content | Open |
| 42 | Site footer contact details: set `CONTACT_EMAIL`, `CONTACT_PHONE`, `CONTACT_WHATSAPP`, `CONTACT_ADDRESS` and `CONTACT_HOURS` in `deploy/stack.env` on the server (any left blank is hidden). Local preview uses sample values in `frontend/.env.local` (git-ignored); replace them with the real ones. | Owner | Open |
| 43 | Full-length mock tests for every exam. | Content | Done 2026-12-18: GATE AG, ICAR PG, BPSC AE (both papers), RPSC AAE and UPPSC AE Prelims, two each (mock 1 free) |
| 44 | Free tests and paid packs (changed 2026-12-16). Each exam now has **one complete free test per section** (previous-year paper, full-length mock, topic-wise), taken after logging in; the 20/10-question demos are archived (students keep their results). Production steps after deploying: `alembic upgrade head` (migrations 0013–0015), then `python -m app.mocktests.demo --retire-demos --one-free-per-section --packs 499` (run with `--dry-run` first). It picks the newest previous-year paper, the first full mock and the first topic test; change the choice with each test's **Free test** box (Admin → Tests). Packs: ₹1,999 for 1 year per exam since 2026-12-19 (were ₹499), now including CWC MT (Technical). RPSC AAE has only one test, so its pack has nothing paid yet. Dev database: done. **For each new test**: publish it, leave it paid and re-run `--packs 1999` (only adds what is missing; existing prices are kept). | Owner | Open |
| 45 | ICAR AIEEA PG Agricultural Engineering papers 2019–2024 (codes `ICARPG19-Qnn` … `ICARPG24-Qnn`; 2019 has 160 questions, the rest 120) are loaded with answers worked out by our team; NTA's answer key was not used. Check against the official final keys and correct any that differ (Admin → Questions). Judgment calls to check first: 2019 Q.3, 7, 21, 32, 37, 45, 59, 84, 91, 112, 115, 120, 151; 2020 Q.14, 35, 40, 49, 60, 100, 105, 113, 115, 117; 2021 Q.91, 97, 98, 101, 106, 107, 113, 115, 118; 2023 Q.15, 30, 52, 83, 94, 95, 109, 117; 2024 Q.14, 15, 16, 40, 62, 65, 67, 75, 83, 92 (2022 as listed before). Questions changed so they have an answer (each solution says so): 2019 Q.116 plant spacing 0.5 m added (missing in the paper); 2022 Q.110 asks for station A (paper printed D); 2023 Q.63 final moisture 20% dry basis (as printed, 20% wet basis gives 62.5 kg, not an option); 2020 Q.106 delta written Δ (two options differed only in case). Misprints explained in solutions, answers unchanged: 2019 Q.27 (Manning n printed ×10), 2020 Q.28 (units), Q.83 ("beyond" break-even), Q.96 (278 for 27.8), 2023 Q.10 (kV for kVA), Q.86 (no exact option, nearest taken), 2024 Q.57 ("specific draft"). Copies used were coaching scans: only the questions were used, explanations are our own, files stay private (`paper/icarpg/`). | Content | Open |
| 46 | Question reports (migration 0014): check **Admin → Reports** regularly. For a real error: fix the question, publish it, then **Apply fix to published tests** in the editor (updates the tests' frozen copies, re-marks finished attempts, closes the open reports). Not applied when the type or number of options changed: fix those tests by hand. Production: run `alembic upgrade head`. | Owner/Content | Open |
| 47 | Subject weightage drives full-length tests but is only set for GATE AG (GA 15%, Engg Maths 13%) and CWC MT (official shares); it lives in `app/seed/data.py` (re-run the seed to change). Add weightage for other exams when known, and consider an admin screen to edit it. | Content | Open |
| 48 | ICAR PG papers of other subjects (moved from CWC MT to ICAR PG on 2026-12-17, listed by paper): ICAR AIEEA PG papers (codes `ICPG<PAPER>-Qnn`, e.g. `ICPGDAIRY23-Q05`) loaded with answers by our team; no official key was used. Check against NTA final keys. Judgment calls to check first: Dairy 2023 Q.2, 12, 15, 17, 33, 36, 37, 54, 55, 68, 73, 98, 119; Q.114 has no exact option (nearest taken, explained). Entomology 2023 Q.1, 6, 8, 10, 17 (no option fully right), 20, 53, 66, 67, 70, 89, 103, 105, 109, 110; Q.111 and Q.119 print the same option twice (we changed one pair in option 4 so all four differ). Food Science 2023 Q.8, 12, 46, 48, 56, 59, 73, 88, 101, 109; Q.74 is loosely worded (answered ½Vmax) and Q.80 leaves out the air temperature (2 °C assumed, explained). Plant Biotechnology 2023 Q.17, 21, 33, 83, 110, 116 (no option fully right; nearest taken), 119. Plant Sciences 2023 Q.14, 22 (only statement B fits Drosophila), 38, 44, 45, 89, 101. Agronomy 2023 Q.1, 4, 7, 15, 20, 32, 35, 38, 39, 48, 68, 70, 73, 74, 75, 84, 85, 87, 97, 107, 109; Q.10 has no correct option (Mg²⁺ is the real answer), Q.103 leaves out the spray volume (500 L assumed) and Q.111 has no exact option (nearest taken, explained). Dairy 2024 Q.7, 12, 13, 21, 23 (published ratios vary; option 2 keeps chymosin first), 26, 27, 28, 30, 41, 47, 67, 70, 76, 81, 85, 90, 94, 95, 99, 101; Q.110's graph options are described in words. Entomology 2024 Q.2, 4, 6, 13, 20, 22, 30, 61, 62, 65, 83, 89, 96, 100, 103, 108, 115; Q.85 had no correct option as printed (Assertion and Reason both false: allopatric and sympatric swapped), so option 2 was changed to "Both A and R are not correct" (the solution says so); Q.90 has no fully right sequence (true order C, B, D, A; nearest taken). Food Science 2024 Q.33, 36, 42, 47, 55, 60, 61, 63, 69, 70, 107, 109; Q.34 is flawed as printed (all four List I rows are the same process, so any match fits; the listed order was taken); Q.67 says "red onion" where red squill is meant (scilliroside). Plant Biotechnology 2024 Q.3, 13 (no option fully right; nearest taken), 36 (options 2 and 3 both describe the coding strand; 2 taken), 42, 44, 50, 84 (light taken as the flowering cue), 92 (B is also true but no option pairs it with A and D), 96 (horticultural maturity not offered; physiological taken), 105, 114 (rice taken as the top agricultural export earner). Plant Sciences 2024 Q.7, 41, 42, 84 (option 2 is a true postulate but not the first; option 4 taken), 120; Q.20 had no right option as printed ("NOT correct" fits only A), so it was set as "correct" (B, C, D); Q.36, 51 and 104 have no fully right option (nearest taken, explained). Agronomy 2024 Q.25, 36, 41, 42, 49, 51, 55, 56, 61, 69, 83, 85, 106, 111, 116; Q.47 is low confidence (no source found for the "most water-saving aromatic rice" claim; Pusa 1121 taken; a candidate to drop on the review page); Q.4 has no right option (oat protein is mostly globulin; glutelin taken as nearest). Water Science 2019 Q.25, 33, 39, 45, 58, 80, 81, 82, 89, 110, 127, 138, 141, 151, 152; Q.128 is low confidence (the stem's "total groundwater potential" matches no standard figure; 185 Mha-m taken; a candidate to drop). Water Science 2020 Q.29 (six IUB enzyme classes; a seventh was added in 2018), 32, 52, 71, 78, 79, 80, 104, 110; Q.9 and Q.58 have no fully right option (nearest taken, explained); Q.68 is low confidence (state acid-soil areas vary by source). Water Science 2021 Q.54, 58, 60, 71, 76, 78, 86, 87, 92, 99, 102, 103, 110, 115; Q.61 is low confidence (RCC pipe mix); Q.70 had no correct option as printed (the probability is 0.28), so option 4 was changed to 0.28 (the solution says so). Agronomy 2019 Q.5, 15, 19 (anaphase I taken; strictly sister chromatids part at anaphase II), 59, 62 ("four CMS" read as *tour* CMS), 63, 69, 104, 109, 111, 116, 130, 138, 140, 142, 145 (six wheat zones), 148, 152, 159; Q.100 printed 60% as both options 3 and 4, so option 3 was changed to 50% (the solution says so); Q.76 and Q.149 have no exact option (nearest taken, explained); Q.127 misprints the Mitscherlich equation (option 1 taken). Agronomy 2020 Q.4 (Statement I drops "except"; read as the textbook statement), 13, 16, 20, 29, 31, 52, 59, 79, 81, 84, 103, 105, 108, 109, 118; Q.32 is low confidence (first AER map 1990–92, not offered; 1999 taken); Q.62 has no exact sequence (nearest taken); Q.98 has two non-1:1 minerals (nontronite taken, chlorite also fits); Q.114 had no correct option as printed (RSC is 1.1 me/L), so option 3 was changed to 1.1 (the solution says so). Agronomy 2021 Q.3, 7 (glyceraldehyde taken; dihydroxyacetone is also a triose), 35 (both statements misstate India's extent), 36, 37, 52, 57, 64, 74, 75, 102, 104, 105, 114 (USSL pH ≤ 8.5 taken; some texts say > 8.5); Q.66 leaves out the tembotrione rate (120 g a.i./ha assumed, explained); Q.106 misprints the De Martonne index limits; Q.71 had no correct option as printed (both statements swap blue and green water), so option 2 was changed to "Both A and R are false" (the solution says so). Dairy 2019 Q.1 (protein names garbled in the paper; read as α-lactalbumin), 11, 19, 22, 31, 38, 41, 51, 65, 68, 80, 105, 129, 144, 145, 147; Q.101 has two right options (area and thickness; area taken). Dairy 2020 Q.17, 18, 21, 23, 24, 27, 44, 48, 51, 55, 67, 86, 96, 102, 109, 112 (Lotus used + or @; "=" taken), 114; Q.94 was missing from the draft (merged into Q.93) and was typed in from the paper. Dairy 2021 Q.26, 34, 44, 84, 102, 109, 116 (low confidence); Q.46 matches option 4 only if the 0.5% fat in buttermilk is ignored (exact 904.6 kg; nearest taken, explained); the draft lost most options, so all 120 questions were typed in from the page images. Entomology 2019 Q.6, 35, 41, 53 (male medfly also produces pheromone; boll weevil taken), 62, 73, 101, 107, 111, 120, 128 (low confidence); Q.22 and Q.2 stems were missing from the draft and were typed in; Q.9 had no correct option as printed (option 1 said 75% fibroin and 75% sericin), so option 1 was changed to 75% fibroin and 25% sericin (the solution says so). Entomology 2020 Q.1, 17, 22, 53 (dicliny taken; protandry also applies), 83, 88, 93, 102, 112, 118 (low confidence); Q.70 has no right option as printed (12 L of 50 EC at 0.5% makes 1200 L of spray), so it was read as the formulation needed for 12 L of spray (120 ml, explained); Q.80 has no fully right match (foulbrood bacteria use old names; the only option with A and B right taken). Entomology 2021 Q.6, 11, 25, 46, 54, 55, 60 (organic colloids are also not clay minerals; apatite taken), 86, 95 (low confidence); Q.36 pairs the earwig with turnip yellow mosaic as printed; the draft was re-made in question-image mode (the first one merged Q.99 and Q.100). Food Science 2019 Q.15, 27, 79, 89, 106, 120, 139, 156 (low confidence); Q.40 has no listed producer (ATA is from *Fusarium*; 'none of the above' taken); Q.61 gives the microwave frequency in Hz (2450 MHz meant). Food Science 2020 Q.9, 23, 54, 71, 87, 94, 110 (low confidence); Q.115 has no right option (beta rays penetrate poorly; 'may induce radioactivity' taken as nearest); Q.96 says cellulose where cellulase is meant. Food Science 2021 Q.18, 41, 45 (no option is difluoroethene; R-500 taken), 51, 80, 90, 110 (low confidence); Q.85 has no fully right match (fortification 2018 and nutraceuticals 2016 as notified; option 3 taken as intended); the draft was re-made in question-image mode. Plant Biotechnology 2019 Q.13, 19, 34 (SWISS-PROT is also not a nucleotide database; Pfam taken), 36, 63, 83, 92 (China taken for aerobic rice; SRI is from Madagascar), 141, 151, 153 (low confidence); Q.7 and Q.107 had no correct option as printed (no stevia sweetener; no biotin), so option 1 was changed to stevioside and to vitamin B7 (biotin) (the solutions say so); Q.157 pairs *bar* with EPSPS as printed (strictly *bar* codes PAT); Q.62 was missing from the draft and many option lists were glued, so they were typed in from the page images. Plant Biotechnology 2020 Q.1 (true pH 6.98; 6.96 nearest), 9 (cap taken as correct; strictly m⁷G), 40, 45, 72 (transduction is also natural; conjugation taken), 81 (low confidence); Q.25 option 4 is printed as a stray symbol (shown as DNA polymerase ε). Plant Biotechnology 2021 Q.11, 26 (R taken as explaining A), 34 (15 °C taken), 68, 87, 91 (plasma membrane taken; tonoplast also fits), 94 (totipotency taken) (low confidence); Q.31 counts the stop codon (906). Plant Sciences 2019 Q.4, 21, 43, 106, 107, 125, 136, 140 (low confidence); Q.105 lists *Aegilops tauschii* and its synonym *Ae. squarrosa* as separate options (the current name taken). Plant Sciences 2020 (shift 1) Q.22 (maize is Central American), 39, 45, 46, 53, 65 (low confidence); Q.34 has no right order as printed (true order B, A, D, E, C; nearest option taken). Plant Sciences 2020 (shift 2) Q.12 (classical answer; comammox bacteria do both steps), 29, 31, 45, 63, 72, 82 (low confidence); Q.30 printed options 3 and 4 identically, so option 4 was changed to 'A, D only' (the solution says so); Q.64 says metalaxyl where Bordeaux mixture is meant; Q.81 options carry plain-word labels because the loader treats Aa/AA as the same text. Plant Sciences 2021: Q.3, 14, 23, 32, 34, 52, 72, 73, 104, 119; Q.53 has no exact option (the seed coat comes from the integuments; 'testa' is taken); Q.104 prints 'phototrophic' where 'prototrophic' is meant; Q.67 prints 'androgyny' for protandry. Agronomy 2022: Q.6, 31, 35, 41, 44, 48, 49, 52, 54, 73, 81, 94, 99, 118; Q.60 has no exact option (nearest taken, explained); Q.82 works out to 53% with the printed 15 hours (66.7% with 12 hours, taken). Dairy 2022: Q.2, 8, 11, 15, 18, 24, 25, 52, 59, 66, 81, 111, 113; Q.71 and Q.73 options were garbled in the PDF (exponent signs, μ ranges) and were retyped; Q.117 printed 'Conductive' twice (option 3 made 'Convective'); Q.88 asks for the reason, so 'Statement I is true' is taken although II is also true. Entomology 2022: Q.6, 11, 12, 37, 38, 49, 103, 108, 110, 118; Q.87 pairs cotton wilt with grasshopper and citrus canker with psyllid (the only consistent option taken); Q.119 has no 'A only' option (A and B taken). Food 2022: Q.31, 56, 87, 90, 91, 102; Q.26's stem is an image (typed by our team); Q.49 does not say which ingredient is asked (beef meat taken); Q.83 has no exact option (CPCB limit 30 mg/L; 100 taken, explained); Q.98 asks for 'a step' and three options fit (withering taken). Plant Biotechnology 2022: Q.8, 23, 40, 57, 67, 104, 120; Q.107 was merged into Q.108 in the PDF's text layer and was typed from the page. Plant Sciences 2022: Q.10, 11, 14, 23, 49, 78, 91, 92, 105; Q.53 printed options 1 and 2 identically (option 2 restored); Q.106 has no exact order (nearest taken, explained); Q.3 options carry plain-word labels (genotypes differing only in case). Water Science 2022: Q.7, 10, 13, 36, 40, 52, 81, 106, 112, 114, 115 (low confidence); Q.63–65 are images in the paper (two differential equations and one elimination, typed by our team); Q.3 prints "1000 km" without the unit's square; Q.78 options are misprinted and were retyped; Q.88 labels both statements "Statement I" (the second read as Statement II). The 2022 papers did not convert with Docling (8–64 of 120 questions read); they are now read straight from the PDFs' own text layer (all 120 questions), with subscripts and match tables retyped. All 41 papers are loaded (2026-12-17). Files stay private (`paper/cwc/`). | Content | Open |
| 49 | Admin test review (Admin → Tests → Review): every question of a test with its answer, solution, how many students got it right and their open reports. **Correct it** fixes the question in the bank, publishes it again, copies it into every published test using it and re-marks finished attempts. **Drop from test** takes a faulty question out of the paper and the marking; **Give as bonus** gives everyone its full marks; **Restore** undoes either. Solutions can carry screenshots (paste with Ctrl/Cmd+V or Insert image). Production: `alembic upgrade head` (migration 0015). | Owner | Open |
| 50 | Topic-wise practice questions written in our own words from the course material in `books/f1` (ANGRAU semester papers and notes, read locally by text recognition; nothing copied). Source **AI-generated**, each with a worked solution; numerical answers are computed in the source scripts. Every stem was checked against the whole bank for look-alikes and near-copies were dropped. Codes: `F1FM-` farm machinery, `F1GW-` groundwater, wells and pumps, `F1HMT-` heat and mass transfer, `F1HY-` hydrology and watershed characteristics, `F1MI-` sprinkler and micro irrigation, `F1EN-` small hydro, tidal, ocean, MHD and hydrogen energy and electrical machines, `F1WS-` watershed planning and erosion, `F1PH-` post-harvest engineering, `F1TR-` tractor systems, `F1ST-` farm and storage structures and RCC design. 542 in all. An expert should review them (Admin → Questions, filter AI-generated) and change the source to Original once checked. | Content | Open |
| 51 | Topic-wise practice questions written in our own words from the course material in `books/f2` (ANGRAU semester papers, notes, slides and photographed papers, read locally by text recognition; nothing copied). Same method as item 50: source **AI-generated**, worked solutions, numericals computed in the source scripts, every stem checked against the whole bank and fact repeats dropped. Codes: `F2FM-` farm machinery, `F2TR-` tractor systems, `F2MI-` sprinkler and micro irrigation, `F2ST-` rural housing, storage structures, strength of materials and soil mechanics, `F2PH-` post-harvest engineering, `F2WS-` watershed, erosion and drainage, `F2BE-` bio-energy, `F2EL-` electrical machines, `F2DF-` thermodynamics, refrigeration, heat transfer and dairy/food process engineering, `F2DY-` milk and dairy products (CWC MT), `F2AG-` agronomy (CWC MT), `F2CO-` computer basics and HTML (CWC MT). 301 in all. Not yet written: engine questions from the ITI motor-vehicle MCQ book in `books/f2`. An expert should review them (Admin → Questions, filter AI-generated). | Content | Open |
| 52 | Practice questions for the CWC Assistant Manager (Technical) professional paper (`CWC_PROF`), written in our own words from the topics in `books/cwcbook` and the syllabus (nothing copied). Source **AI-generated**, each with a worked solution; numerical answers are computed in the source scripts, and every question is checked for duplicate options. Every stem was checked against the whole bank and the earlier CWC sets, and fact repeats were dropped. Codes by syllabus part: `CWPA` Agricultural Process Engineering & Storage Systems (384), `CWPB` Food Engineering & Preservation (331), `CWPC` Food Chemistry & Nutrition (298), `CWPD` Food Microbiology & Pest Control (333), `CWPE` General Biology & Biotechnology (319), `CWPF` Grain Storage, Quality Control & Chemical Preservation (338): 2,003 published. Three found later to repeat an earlier question were archived, not deleted: CWPC4-Q031 (repeats F2PH-Q025), CWPC6-Q013 and CWPC6-Q014 (repeat CWPE2-Q007/Q008). Because of these, the private source files for sets C4 and C6 must not be regenerated, as their codes would renumber. 41 topic-wise tests use them (Admin → Tests, titles ending "(CWC AM)"). An expert should review them (Admin → Questions, filter AI-generated). | Content | Open |
| 53 | General-section practice questions (general awareness, quantitative aptitude, reasoning, computer aptitude, English) for CWC Assistant Manager and the state AE / GATE general-aptitude sections, written in our own words in the style of SSC CGL / CAT / bank-exam questions, using question types and facts from the SSC CGL 2024 and vocabulary material in `books/cwcbook/gk_quant_aptitude` (nothing copied; only facts and words the bank had not already used). Source **AI-generated**, each with a solution; numerical answers and every puzzle (seating, floors, inequalities, syllogisms, blood relations) are computed in the source scripts, with a brute-force check that each puzzle has exactly one answer. Every stem was checked against the whole bank and fact repeats dropped. Codes: `GAW3`, `GAW3B` general awareness (215); `GAQ2A`, `GAQ2B` quantitative aptitude (353) and `GAQ2C` data interpretation from invented tables (64); `GAR3A`, `GAR3B` reasoning (414); `GCA` computer aptitude, CWC only (210); `GAEN4` English (299). 1,555 published. An expert should review them (Admin → Questions, filter AI-generated). | Content | Open |
| 54 | UPPSC AE now has tests (shared chapter tests) but its pack, **UPPSC AE complete pack**, is not on sale (like the CWC pack): set a price and switch it on in Admin → Sales when UPPSC is ready to sell. Its first shared test is free. | Owner | ✅ Done 2026-12-19 (on sale at ₹1,999, launch offer ₹999; checked 2026-12-21) |
| 55 | Sharing the site with testers on other networks. Until the server (item 27) exists: run the development site on this Mac with `OTP_SHOW_CODE_ONLY_FOR=<testing account email>,<testing mobile>` set for the backend, and open a temporary internet link to port 3000 (e.g. a Cloudflare quick tunnel). Only the listed testing account sees its login code on screen; every other account, admins included, cannot log in through the link. The link works only while this Mac is awake and both servers run, and changes each time the tunnel restarts. Long term: the server with OTP by email (item 9). | Owner/Dev | Open |
| 56 | Results name another exam's subjects for questions shared from that exam's bank. | Dev | Done 2026-12-18 |
| 57 | Chapter-wise practice questions written in our own words from the course material in `books/f3` (ANGRAU semester papers and notes on food packaging, dairy and food engineering, remote sensing and GIS, mechatronics, agricultural structures, soil mechanics, watershed planning, irrigation, drainage, farm power and renewable energy; read locally by text recognition; nothing copied). Same method as items 50-51: source **AI-generated**, worked solutions, numericals computed in the source scripts, every stem checked against the whole bank and fact repeats dropped. Codes: `F3PK-` food packaging (58), `F3DE-` dairy and food engineering (45), `F3RS-` remote sensing and GIS (49), `F3MC-` sensors, actuators, microcontrollers and robotics (30), `F3ST-` grain bins and storage (9), `F3RH-` animal housing, roads and estimating, RPSC only (18), `F3SM-` soil mechanics (40), `F3WS-` gully control, water harvesting and watershed programmes (28), `F3IR-` sprinkler, drip and surface irrigation (34), `F3DR-` drainage design (15), `F3FP-` I.C. engines and tractor systems (39), `F3RE-` solar, wind and other renewable energy (33), `F3PH-` engineering properties, drying and horticultural processing (37): 435 published. 79 chapter tests use them (Admin → Tests; instructions start "Chapter practice:"). An expert should review them (Admin → Questions, filter AI-generated). | Content | Open |
| 58 | BPSC 66th and 67th CCE Prelims GS papers: the files given are Hindi only. Send the English versions to add them to the GS question bank. | Owner | Open |
| 59 | BPSC General Hindi set (`BHIN-`, 1,500 questions, 15 full tests): written by AI from a school grammar book's lists and checked by script and by spot reading, not by a Hindi teacher. Have a Hindi expert read at least the sentence-correction and error-spotting items (600), where a "wrong" option could be acceptable in some usage; fix any in Admin → Questions. A printable review sheet (all 1,500 by test, with answers, explanations and tick boxes) is in the private documents folder (`review/bpsc_hindi_review.html`, not in git). | Content | Open |
| 60 | Google Search Console: add the domain agriengg-tests.in (verify with a DNS record in Cloudflare) and submit `https://agriengg-tests.in/sitemap.xml`, so Google finds the exam and pack pages. Done: domain verified, sitemap read with Success, 22 pages discovered. | Owner | Done 2026-12-19 |
| 61 | Exam notifications: approve or hide the new notices in Admin → Notifications (the reader runs daily at 7:30 and keeps them waiting). The GATE source URL is the yearly GATE website (now gate2027.iitm.ac.in) and must be changed in `backend/app/notices/fetch.py` when the next GATE site opens. UPPSC, RPSC, CWC and ICAR (NTA) websites cannot be read automatically (their pages are built by scripts); add their notices by hand with "Add a notification by hand". If a source shows a warning, its website has changed. | Owner | Open |
| 62 | OTP emails can still land in Spam because they are sent from a new free Gmail address. For reliable delivery, send them from the site's own address (for example no-reply@agriengg-tests.in) through an email service with a free tier (Brevo, Resend, Zoho or Amazon SES), and add the SPF, DKIM and DMARC records it gives in Cloudflare DNS; then change the SMTP settings in `backend/.env`. Meanwhile, ask early users to press "Report not spam". | Owner | Open |
| 63 | Practice questions written in our own words from the material in `books/f4` (a fact-list review book on agricultural engineering, ANGRAU semester papers, spraying-equipment notes, a set of GATE numericals and a CSAT practice test; read locally by text recognition; nothing copied, new numbers in every numerical). Same method as item 57: source **AI-generated**, worked solutions, numericals computed in the source scripts, every stem checked against the whole bank (15,856 stems) and against each other, and fact or same-template repeats dropped (over 150 dropped). Codes: `F4SP-` sprayers and dusters (53), `F4TL-` tillage implements (48), `F4TS-` tractor systems (42), `F4TR-` tractors and power tillers (10), `F4FP-` I.C. engine fundamentals (46), `F4FM-` sowing, harvesting and threshing machinery (23), `F4PH-` post-harvest processing and milling (48), `F4AP-` process engineering (33), `F4DF-` heat transfer and food preservation (10), `F4ST-` storage structures (17), `F4SM-` strength of materials (14), `F4MI-` micro irrigation (40), `F4WL-` wells and pumps (53), `F4LD-` land development, RPSC only (8), `F4WS-` watershed management (44), `F4SV-` surveying and levelling (59), `F4GI-`/`F4GS-` GATE-style numericals in IDE and SWCE (32 + 20), `F4BH-` hydrology, erosion control, fluid flow and soil water (61), `F4BI-` irrigation methods, canals, salinity, drainage and groundwater (50), `F4RP-` hydro, tidal, ocean and hydrogen energy (50), `F4EN-` solar, biogas, wind and electrification (28), `F4RH-`/`F4HS-` rural housing and building materials, RPSC only (43 + 12), `F4CS-` aptitude in CSAT styles (21): 865 published. 150 chapter tests use them (Admin → Tests; instructions start "Chapter practice:"). An expert should review them (Admin → Questions, filter AI-generated). | Content | Open |
| 64 | GATE AG previous-year questions **1988–2005** (except 1993, which the source lacks), taken from a solved-paper book in `books/f5` (read locally; not committed). The official question wording is kept (text-recognition errors cleaned). Descriptive questions are asked one part at a time as numerical-answer questions, and the book's fill-in-the-blank, true/false and matching items are left out. Questions that need a chart, have missing or garbled data, or have more than one defensible answer were skipped. **Answers and worked solutions are our own** (computed in the source scripts): the book's printed key is wrong in a number of places, e.g. 1988 Q3.4, 3.12, 3.19 and 3.24, and 2003 Q5 and Q6. Source: previous year, GATE AG, with year and question number. Codes `GATEAG88L-`…`GATEAG02L-` (descriptive parts as numericals, 206), `GATEAG88O-`…`GATEAG02O-` (objective MCQs, 274), `GATEAG03S-`…`GATEAG05S-` (2003–05 MCQs, 120): **600 published**. 17 year-wise tests "GATE AG <year> previous-year paper" (19–50 questions each) are in the GATE AG complete pack. An expert should check the answers (Admin → Questions, search the codes). | Content | Open |
| 65 | Questions from a farm power and machinery guide book in `books/f5` (questions with answers, 10 chapters; read locally, not committed). **GATE AG 2006–2011 and 2013 questions** tagged in the book are kept as previous-year questions in the official wording, with **our own answers and solutions**; GATE questions of years already in the bank were not added again (one 2007 item that the bank already holds as GATE AG 2012 Q47 was dropped). Codes `GATEAG06B-`…`GATEAG13B-`: 2006 (12), 2007 (15), 2008 (11), 2009 (12), 2010 (2), 2011 (6), 2013 (9) = **67**. All other questions were **re-written in our own words** (source AI-generated, worked solutions; numericals use new numbers with answers computed in the source script); items with a wrong or doubtful key, absurd values or trivia were left out, and every stem was checked against the bank and against each other (31 repeats dropped before loading, 2 more archived after the loader flagged them). Codes `F5E-` engine and systems (119), `F5T-` clutch, transmission and machine elements (79), `F5L-` tillage (69), `F5W-` sowing and fertilizer application (38), `F5P-` plant protection (46), `F5H-` harvesting, mowing and chaff cutting (50), `F5R-` threshing (25), `F5C-` tractor chassis, traction and tests (32), `F5N-` renewable energy (53), `F5K-` cost and ergonomics (30): **541 published**. Tests: 5 partial year tests "GATE AG <year> previous-year questions (partial)" (2006–2009, 2013) in the GATE AG complete pack, and 66 chapter tests "… practice set (<exam>)" for GATE AG, ICAR PG, BPSC AE and RPSC AAE in each exam's pack. An expert should review them (Admin → Questions, search the codes). | Content | Open |
| 66 | Questions from a refrigeration and air-conditioning textbook in `books/f5` (read locally, not committed): 700 questions, 100 each for chapters 1, 2, 3, 4, 8, 13 and 22 (thermodynamics basics, air refrigeration cycles, aircraft air refrigeration, vapour compression refrigeration, refrigerants, food preservation by refrigeration, applications of refrigeration and air conditioning), codes RA01–RA22, all in our own words and numbers. The PDF is a partial preview, so chapters 8, 13 and 22 were written from the chapter topics. 58 chapter practice sets for GATE, ICAR, BPSC, RPSC and UPPSC. **To do:** expert review of the RA questions, especially the numerical answers (Admin → Questions, search the codes). | Content | Open |
| 67 | New exam **ICAR Technical Assistant (T-3) / Senior Technical Assistant (T-4), Workshop Staff (Agricultural Engineering)** (code ICAR_TA_AE), ASRB Centralized Combined Examination 2026 (notification dated 11.11.2026; CBT Prelims February 2027, Mains date to be announced). Prelims (qualifying): 100 questions in 1 hour, GK/English/Quant/General Agriculture 25 each, −0.25. Mains: 100 questions of 3 marks in 2 hours, −1. Tests draw from the whole bank through the crosswalk. 32 tests: 5 Prelims and 5 Mains full mocks (mock 1 of each free), 14 Mains unit tests, 8 Prelims section tests, in a ₹1999 pack. **To do:** (a) the Mains unit "Soil Mechanics, Engineering Mechanics and Strength of Materials" has few questions (second unit test has 25); (b) no questions on fundamentals of computers, farmstead planning, waste management or plant layout and feasibility reports yet; (c) General Agriculture has almost nothing on animal science, fisheries and agricultural acts; (d) RPSC "Rural Housing" questions are excluded from these tests by the build script only; (e) consider adding asrb.gov.in to the notice reader (its certificate chain failed for one fetch tool). | Content | Open |
| 68 | **Trust and notifications, owner to do:** (a) the About page (/about) says how questions are made and checked but has no owner bio: add your name, qualification and a photo yourself if you want them shown (never invent credentials); (b) approve real student reviews in Admin › Reviews; none are shown until you do; (c) phone notifications send every 15 minutes from a LaunchAgent (com.agriengg.push, outside the repo, log in ~/agriengg-server/logs/push.log); the VAPID private key is in backend/data/ and must be backed up with it (a new key cancels every subscription); (d) question difficulty is measured once 8 students have answered a question; until then the writer's estimate is used. | Site | Open |
| 69 | Questions from a soil and water conservation field-manual source book in `books/f5` (read locally, not committed): **500 published**, codes SB01 watershed concepts (56), SB02 maps, toposheets and delineation (27), SB03 soil properties and erosion (48), SB04 groundwater, rainfall and runoff (62), SB05 land capability (33), SB06 levelling, compass and minor instruments (76), SB07 conservation structures (153), SB08 estimating and costing (32), SB09 measurement book and labour (15), all in our own words and numbers. Tagged for GATE AG, ICAR PG, BPSC AE, RPSC AAE and ICAR TA (AE). 85 chapter practice sets. **To do:** expert review of the SB questions, especially the numerical answers (Admin → Questions, search the codes). | Content | Open |
| 70 | Questions from an on-farm irrigation and drainage course material in `books/f5` (read locally, not committed): **421 published**, codes OF01 irrigation basics, projects and groundwater resources (42), OF02 duty, delta and base period (23), OF03 measurement of irrigation water (22), OF04 evapotranspiration (35), OF05 crop water requirement and scheduling (26), OF06 irrigation efficiencies (23), OF07 border, check basin and furrow irrigation (76), OF08 waterlogging and salinity (34), OF09 surface drainage and drainage coefficient (41), OF10 hydraulic conductivity tests (18), OF11 subsurface (tile) drainage (81), all in our own words and numbers. 76 chapter practice sets. **To do:** expert review of the OF questions, especially the numerical answers (Admin → Questions, search the codes). | Content | Open |
| 71 | Questions from a post-harvest management of fruits and vegetables course material in `books/f5` (read locally, not committed): **521 published**, codes PH01 losses and value addition (24), PH02 maturity indices (51), PH03 harvesting and pre-harvest factors (41), PH04 respiration, ethylene and ripening (53), PH05 handling: precooling, curing, grading, waxing (49), PH06 storage (41), PH07 packaging (41), PH08 preservation principles (45), PH09 canning (57), PH10 drying and freezing (33), PH11 fruit and vegetable products (86), all in our own words and numbers. 77 chapter practice sets. **To do:** expert review of the PH questions, especially product standards and doses (Admin → Questions, search the codes). | Content | Open |
| 72 | 1,239 of our own MCQs had a correct option much longer than the wrong ones. All rewritten on 2026-12-20 so the answer is at most 1.6× the longest wrong option. Note: these edits live in the database only; reloading those sets from their source files would bring the old options back. | Content | Done |
| 73 | 645 official GATE previous-year questions have no solution: write our own explanations (they also cannot appear in the daily quiz without one). | Content | Open |
| 74 | Hindi medium for BPSC, RPSC and UPPSC: built (stored Hindi per question, "View in English / हिन्दी" on the test screen, Hindi in the review, "हिन्दी" tag on fully translated tests). Translated so far: BPSC AE Paper 1 and Paper 2 full mock 1 (200 questions, question and options). Next: the other 22 BPSC mocks in batches, then RPSC and UPPSC; Hindi solutions; a Hindi-knowing expert should check the translations. | Product | In progress |
| 75 | Move the site off the Mac to a rented server (the Docker production stack in `docker-compose.prod.yml` is ready): needs a server and SSH access from the owner. | Hosting | Open |
| 76 | UPPSC AE Mains: the 25 + 100 question split per paper (75 marks General Hindi or General Studies, 300 marks engineering) is from a third-party summary; check against the official notification. | Content | Open |
| 77 | Questions from a renewable energy course material in `books/f5` (read locally, not committed): **673 published**, codes RE01 energy sources and programmes (59), RE02 biomass characterisation (35), RE03 briquetting (30), RE04 combustion and co-firing (33), RE05 gasification (52), RE06 pyrolysis and charcoal (28), RE07 biogas plants and uses (48), RE08 anaerobic digestion and plant design (49), RE09 biodiesel (50), RE10 bioethanol and biofuels (38), RE11 solar PV and PV pumping (61), RE12 solar driers, water heaters and collectors (54), RE13 hydro, pumped storage and ocean energy (40), RE14 wind energy (62), RE15 energy conservation in agriculture (34), all in our own words and numbers. 97 chapter practice sets. **To do:** expert review of the RE questions, especially the numerical answers (Admin → Questions, search the codes). | Content | Open |
| 78 | Questions from a second renewable energy course material in `books/f5` (read locally, not committed): **349 published**, codes RN01 solar radiation and heat transfer (50), RN02 solar collectors and air heaters (43), RN03 solar heating, cookers, stills, absorption cooling and solar ponds (49), RN04 PV physics and PV devices (39), RN05 wind machines and wind pumps (33), RN06 biomass resources and biogas plants (50), RN07 gasifier operation and briquetting machines (41), RN08 oil extraction, biodiesel and ethanol processing (44), all in our own words and numbers. 41 chapter practice sets. **To do:** expert review of the RN questions, especially the numerical answers (Admin → Questions, search the codes). | Content | Open |
| 79 | Second round of post-harvest questions from the same course material as PH01-PH11 in `books/f5` (read locally, not committed): **367 published, all MCQ**, codes PQ01 maturity indices by crop (44), PQ02 harvesting and pre-harvest factors (30), PQ03 deterioration and handling (34), PQ04 ripening and its control (30), PQ05 storage methods (24), PQ06 packaging and cushioning (34), PQ07 preservation principles and preservatives (35), PQ08 canning, cans and can spoilage (51), PQ09 drying and freezing (29), PQ10 juices, pickles, sauces and preserves (56). 67 chapter practice sets, 12 of them for CWC. **To do:** expert review of the PQ questions (Admin → Questions, search the codes). | Content | Open |
| 80 | CWC questions from a crop and storage pests course material in `books/cwcbook` (read locally, not committed): **175 published, all MCQ**, codes CWPD8 stored grain insects and mites (54), CWPD9 rodents, birds and pest management terms (62), CWPF9 hygiene and protection of stored grain (29), CWPA9 grain storage structures and silos (30). 6 CWC chapter practice sets. **To do:** expert review of these questions (Admin → Questions, search the codes). | Content | Open |
| 81 | Unit operations questions from a unit operations of agricultural processing textbook in `books/cwcbook` (read locally, not committed): **294 published** (281 MCQ, 13 NAT), codes UO01-UO11, focused on formulas, SI units, standard values and computed numericals. 79 chapter practice tests across seven exams. **To do:** expert review of these questions, especially the numerical answers (Admin → Questions, search UO). | Content | Open |
| 82 | Engineering Mathematics questions on the chapters of a GATE all-branch mathematics compilation in `books/gate` (read locally, not committed): **262 published** (250 MCQ, 12 NAT), codes EM01-EM08, all our own questions and numbers. 28 chapter practice tests (GATE, ICAR PG, ICAR T-3/T-4). **To do:** expert review, especially the computed answers (Admin → Questions, search EM). | Content | Open |
| 83 | Food packaging (FP01-FP05, 102), agricultural microbiology (AM01-AM03, 64) and C programming and data structures (CP01-CP04, 93) questions on the topics of three course notes in `books/cwcbook` (read locally, not committed): **259 published**, all in our own words. The output shown for every C program was found by compiling and running it. 51 chapter practice tests. **To do:** expert review (Admin → Questions, search FP, AM or CP). | Content | Open |
| 84 | Questions on the topics of ten course notes in `books/f6` (read locally, not committed): **502 published**, all in our own words: surveying (SV, 91), computer applications (CA, 60), seed technology (SD, 62), kharif and rabi crops (KH, RB, 108), practical crop production (PC, 19), fruit and vegetable post-harvest (PV, 41), marketing, trade and prices (MK, 45), plant biotechnology (BT, 47), agricultural heritage and indigenous livestock (IA, 29). 58 chapter practice tests. **To do:** expert review (Admin → Questions, search the codes above). | Content | Open |
| 85 | Fishery science questions written from a fishery textbook (read locally, not committed): **87 published** (FS01-FS04), all in our own words, tagged for ICAR T-3/T-4 (AE) only. 4 chapter practice tests. **To do:** expert review (Admin → Questions, search FS0). | Content | Open |
| 86 | Manual UPI payments are live (no Razorpay yet): check each UPI payment message in Admin → Messages against the bank app before giving access in Admin → Sales → Student access. Switch to Razorpay (item 26) when sales grow. | Owner | Open |
| 87 | Telegram bot: create the bot with @BotFather and a public channel, make the bot an administrator of the channel (and add it to groups whose admins agree), put `TELEGRAM_BOT_TOKEN` and `TELEGRAM_CHATS` in `backend/.env`, then run `python -m app.telegram chats` and `python -m app.telegram test`. It posts daily at 8:00 (LaunchAgent `com.agriengg.telegram`). | Owner | Open |
| 88 | Weekly student email: the first one goes out on Sunday 27 Dec at 9:00. Before then, send yourself a sample (`python -m app.weekly --to ADDRESS`) and read it. Exam dates (for a countdown) are still missing. | Owner | Open |
| 89 | General Hindi set GHN (690 questions, UPPSC/RPSC): written by AI from facts in Hindi grammar books, checked by script and spot reading, not by a Hindi teacher. Have a Hindi expert read the samaas and sandhi items first (where grammars differ), then the rest; fix in Admin → Questions (search GHN-). | Content | Open |

## Builds

A build is a frozen, tested version of the site. Work after a build goes into the next one.

| Build | Date | Code (git tag) | Database copy | What it contains |
|---|---|---|---|---|
| v1.0.0 | 2026-12-18 | `v1.0.0` | `backups/build-v1.0.0-db.dump` on the development Mac (not in git: it holds the question bank) | 6 exams (GATE AG, ICAR PG, CWC AM (Technical), BPSC AE, RPSC AAE, UPPSC AE); 60 previous-year papers, 15 CWC full mocks with section timing, 193 subject and topic tests (45 shared across exams); student dashboard hub; separate Syllabus, Previous papers and Mock tests pages; test series and admin grants; testing-team account. Checks: 225 backend tests pass, front end type-checks and builds, all 18 main pages load, all 268 tests open for the testing account. |
| v1.1.0 | 2026-12-18 | `v1.1.0` | `backups/build-v1.1.0-db.dump` on the development Mac (not in git) | First release build. Everything in v1.0.0, plus: Next.js 16 (0 known vulnerabilities); safe login for testers over a link (`OTP_SHOW_CODE_ONLY_FOR`); no mobile-verification warning (SMS not available yet); footer hides sample contact details; phone fixes for the dashboard progress strip. Checks: 226 backend tests pass, front end type-checks and builds with no warnings, a full test taken end to end through the site (log in, start, save, reload, submit, result), result and dashboard pages checked on a phone. |

To restore a build's database on another machine: `pg_restore --clean --no-owner -d <database> backups/build-v1.0.0-db.dump`, then check out the tag (`git checkout v1.0.0`).

## Change log

### 2027-01-02 — Finish-your-test email, Google "Preparing for", 7-day summary, site check for the new screens
- `app.unfinished_mail`: one email to a student whose test has been left unfinished for 20 hours to 7 days (time
  left, answered of total, a Resume link); each test once (data/unfinished_reminded.json). Same recipients and
  opt-out link as the weekly email. `--print` only shows. Daily at 19:00 through `deploy/install-unfinished-mail.sh`
  (LaunchAgent com.agriengg.unfinished; copies the database address from the weekly job). Live preview: 12 students,
  15 tests.
- "Answered" in the unfinished list and the email counts only real answers (a visited question was counted).
- Google sign-up asks the optional "Preparing for" with the mobile number.
- Daily owner summary: a "Last 7 days" part — new students by what they prepare for, tests started and how they
  ended, the busiest exams.
- Site check (private copy): the signup dropdown and saved choice, the resume popup, Later, the box at the top of
  an exam page and Resume; screenshots with SITECHECK_SHOTS. `NEXT_DIST_DIR=.next-check` builds and checks the
  website from the working tree without touching the live build. Box spacing tightened.
- UPSSSC JE: the Commission's notices of 24 Dec 2026 and 1 Jan 2027 confirm the main exam on 10 January 2027,
  10:00 to 12:00, for PET-2025 shortlisted candidates (admit card after the main exam fee). The question split is
  still from summaries: the advertisement is no longer listed. Seed text updated (not yet applied to the live
  database).
- Result page already links the weakest topics to chapter tests: no change.

### 2027-01-02 — Signup: optional "Preparing for"
- The signup form has an optional dropdown: GATE, ICAR, State PCS, PSU, Others. Saved in a new `preparing` column
  of the user store (older rows read as empty) and returned with the user.
- Admin People list, person page and the people CSV show it.
- Test: the choice is saved, an empty choice is allowed, an unknown value is refused.

### 2027-01-02 — Watchdog: every minute, slowness, network changes, full check after a recovery
- The watchdog LaunchAgent now runs every minute (was 5). An email goes out after 3 failed checks in a row
  (about 3 minutes), so a short restart still sends nothing.
- The public website and backend are timed: slower than 8 s for 3 checks in a row sends a "Website slow" email.
- A change of the computer's network (another Wi-Fi, a hotspot) is logged; if the public pages then fail or lag,
  the tunnel is restarted once, and the problem email names the network change.
- When everything works again, the "working again" email is followed by the full live site check
  (`tools.sitecheck --live --email`), which emails its report.
- A problem that could not be emailed (this computer had no internet) is reported when the connection is back:
  "working again" with the time it started, then the full site check.
- Tests: two new (slow site → email → full check; network change → one tunnel restart).

### 2027-01-02 — Left test pauses after 1 minute
- `AWAY_SECONDS` 120 → 60: a test page not heard from for 1 minute is paused (from its last save).

### 2027-01-02 — Resume a test left without submitting
- A running test with no save from its page for 2 minutes (tab closed, phone locked, connection lost), left while
  time remained, is now paused from the last save instead of being submitted when its time runs out
  (`engine.pause_if_away`, `AWAY_SECONDS = 120`). The student finds it paused with the time they had left.
  A student who stays on the page to the end is still submitted automatically. Live counts before this change:
  19 auto-submitted attempts, 16 of them with less than a quarter of the questions answered.
- New `GET /api/v1/attempts/unfinished` (optional `?exam=`): the student's started, unsubmitted tests with time left,
  answered of total, paused or running.
- Website: after login a popup lists the unfinished tests with Resume / Later (once per browser session, again when
  another test is left); every exam's mock-test pages show a "Continue your test" box at the top.
- Test page: a save or time-up submit the server refuses because the test was paused reloads it and shows the
  paused screen with a note; unsaved answers stay on the device and are sent after resuming.
- Tests: three new (left open → paused, time-up submit after being away, there to the end → submitted); older timing
  tests mark the student as staying on the page.

### 2027-01-02 — GS/GK drafts: world history, ancient and medieval India, and history notes
- N1WH (114 questions): revolutions in Europe and America, nationalism and unification, imperialism, the two world wars and their causes, the Russian Revolution, fascism, the Cold War and decolonisation, reform movements in West Asia.
- N1AM (121 questions): prehistory and the Harappan age, the Vedic period, Buddhism and Jainism, Mauryas and later kingdoms, Guptas and Vakatakas, southern dynasties, the Delhi Sultanate, Vijayanagara and Bahmani, the Mughals, foreign travellers, art and architecture.
- N1MHL (8 questions): tribal and peasant risings (khuntkatti, the Santhal and Birsa risings, Pabna, the Mappila risings, the Deccan riots).
- N1HN (79 questions): short notes across ancient, medieval and modern Indian history, early newspapers and land laws; this source was a scan and was read with local OCR.
- All loaded as drafts with a note for every option (322 in all); repeats found by the checks were replaced, and wrong dates and claims in the notes were left out. All 36 files of this batch are now done.

### 2027-01-02 — GS/GK drafts: geography I and II
- N1GEO1 (116 questions): stars and the solar system, geological time, the earth's interior, earth movements, plates and mountains, rocks and volcanism, earthquakes and tsunamis, landforms, atmosphere, heat and humidity, winds and cyclones, El Nino, ocean currents and tides, minerals and fuels, soils, ocean relief, temperature and salinity.
- N1GEO2 (99 questions): India's rock systems, Himalayan ranges and valleys, northern plains, Peninsular plateau and hills, coasts and islands, river systems, dams and waterfalls, natural vegetation, climate and monsoon, soils and glaciers.
- Both loaded as drafts with a note for every option (215 in all); repeats found by the checks were replaced, and figures that change over time (coastline lengths, forest report numbers) were left out.

### 2027-01-02 — GS/GK drafts: Indian polity III and IV
- N1POL3 (137 questions): panchayats and municipalities, Centre-state relations, courts, the Election Commission, service and other commissions, CAG and law officers, NITI Aayog, human rights, information and vigilance bodies, Lokpal and key basic-structure cases.
- N1POL4 (115 questions): court language, cabinet and parliamentary committees, tribunals, special provisions for certain classes, property and suits, election laws and reforms, parties and pressure groups, governance laws and portals, some central schemes and international bodies.
- Both loaded as drafts with a note for every option (252 in all); three repeats found by the checks were replaced. Facts that have changed since, such as the old rural job guarantee law, were left out.

### 2027-01-02 — GS/GK drafts: Indian polity I and II

- Two more GS question sets loaded as drafts (not published), 258 questions in all, every option with a short
  note: N1POL1 110 (making of the Constitution, British-era Acts, federal features, Preamble, states, citizenship,
  Fundamental Rights, Directive Principles, duties, amendment, emergency provisions) and N1POL2 148 (Rajya Sabha,
  members, presiding officers, motions, bills, budget, privileges, President, Vice-President, Prime Minister,
  state legislature, Chief Minister and Governor).
- Facts already in the bank or in earlier sets were left out; three repeats found by the checks were replaced.

### 2027-01-01 — GS/GK drafts: Indian art and culture

- One more GS question set loaded as drafts (not published): N1ART, 167 questions, every option with a short note.
  It covers caves, temple schools, Sultanate, provincial and Mughal buildings, sculpture, crafts, painting schools,
  sects and schools of philosophy, theatre, music, puppetry, dance, Sufi orders, and old science and literature.
- Facts already in the bank or in earlier sets were left out; doubtful claims in the notes were skipped.

### 2027-01-01 — GS/GK drafts: modern Indian history, 1905 to 1950

- Two more GS question sets loaded as drafts (not published), 184 questions in all, every option with a short
  note: N1MOD2 90 (Swadeshi and the Surat split, revolutionaries, the Acts of 1909 and 1919, Gandhi in South
  Africa and his first campaigns, Rowlatt and Jallianwala, Swarajists, the left, Simon Commission to Lahore) and
  N1MOD3 94 (Civil Disobedience, Round Tables, the 1935 Act, Bose, wartime offers, Quit India, INA, partition and
  after, peasant and tribal risings, women and the press).
- Same method as the sets below. Nobody sees these until they are published.

### 2027-01-01 — GS/GK drafts: ancient, medieval and modern Indian history

- Four more GS question sets loaded as drafts (not published), 391 questions in all, every option with a short
  note: N1AN1 99 and N1AN2 86 (ancient India), N1MED 97 (medieval India: early medieval kingdoms, Cholas,
  Vijayanagara and Bahmanis, Delhi Sultanate, Mughals, Marathas) and N1MOD1 109 (European companies, British
  expansion, Governors-General, early revolts, 1857, reform movements, early Congress).
- Same method as the sets below: our own words from the owner's study notes, repeats with the old bank and the
  earlier sets left out, doubtful claims in the notes skipped. Nobody sees these until they are published.

### 2027-01-01 — GS/GK drafts: world politics, human geography, society, economics and modern history

- Eight more GS question sets loaded as drafts (not published), 504 questions in all, every option with a short
  note: N12CWP 75 (world politics), N12HG 83 (human geography), N12IPE 84 (India's people and economy), N12SOC 47
  (Indian society), N12ECN 43 (macro and micro economics), N12PII 61 (politics since independence), N12SCD 34
  (social change and development) and N12TIH 77 (modern Indian history, 1757 to 1946).
- Same method as the ten sets below: our own words from the owner's study notes, repeats across sets and with the
  old bank dropped, doubtful or dated claims left out. Tests from them only when the owner asks.

### 2027-01-01 — GS/GK drafts: school-level polity, science, economy, geography, art and world history

- Ten new GS question sets loaded as drafts (not published, nobody sees them yet), 1,045 questions in all, every
  option with a short note: N10POL 85 (polity), N10SCI 97 (science), N11ECO 90 (Indian economy), N11PGEO 100
  (physical geography), N11IPE 112 (India's physical environment), N11CON 92 (constitution at work), N11ART 86
  (Indian art), N11PT 58 (more constitution and government), N11SCI 93 (science) and N11WH 132 (world history).
- Written in our own words from the owner's study notes, with a mix of one-answer, statement and a few match
  questions. Facts that repeat between sets or match the old bank were dropped, and so were doubtful claims.
- Tests from them only when the owner asks. Database backed up before the first load.

### 2027-01-01 — Telegram poster: new colours every day, new background for each post

- The exams poster now has seven colour themes (forest, ocean, maroon, teal, purple, harvest, slate), a new one
  each day (no repeat within a week; both posts of a day share it), and seven background patterns (rings, dots,
  stripes, waves, wheat leaves, hexagons, sun rays), different for the 10:00 and the 20:00 post. The layout and
  text stay the same so it stays easy to read; patterns are faint and kept to the corners.
- `promo.design(day, slot)` picks them; the Telegram job passes the slot. Test: colours differ across a week,
  same colours morning and evening, different pattern morning and evening.

### 2027-01-01 — Evening Telegram poster at 20:00

- The evening free-test poster now goes out at 20:00 instead of 21:00 (LaunchAgent `com.agriengg.promo`, changed
  and reloaded on the server; the morning post stays at 10:00). The code needs no change: any run after 15:00 is the
  evening post. Notes in `app/telegram.py` and `app/promo.py` updated.

### 2026-12-31 — BPSC General Knowledge full mocks 11 to 13

- 3 more full mocks from the latest questions, made the same way as mocks 6 to 10 and opened today at the owner's request. The 187 chapter tests they came from, which nobody had opened, are now 174.
- New History questions are nearly used up (17 are needed for each mock): more mocks need new history material.

### 2026-12-31 — 5 new BPSC General Knowledge full mocks from the latest questions

- BPSC General Knowledge full mocks 6 to 10 are open (100 questions, 2 hours, no negative marking, same share of topics as mocks 1 to 5). Opened today with the owner's approval.
- Their 500 questions came out of the BPSC chapter tests opened earlier today, so no question repeats inside the exam. Those 202 chapter tests, which nobody had opened, were made again as 187; the old ones are archived.

### 2026-12-31 — Current affairs, Bihar GK and maths tests opened early

- The owner opened the 539 new chapter tests today instead of 1 February 2027: BPSC AE 202 (42 of them Bihar GK), UPPSC AE 160, RPSC AAE 160, GATE AG 9 and ICAR PG 8 (maths). The two entries below give the old date.
- The scheduled full mocks keep their dates: 1 February, 1 March and 1 April 2027.

### 2026-12-31 — Engineering maths tests for 1 February 2027, and news notes

- 212 new B.Tech-level engineering maths questions (calculus, differential equations, linear algebra, vector calculus, numerical methods) built into 17 chapter tests, scheduled for 1 February 2027, 10:00 IST: GATE AG 9, ICAR PG 8. Not used for the diploma-level exams. Every numerical answer was checked by computer.
- Gap: the study material has no probability or statistics chapter.
- 45 approved December news items now have a short note in our own words; 52 opinion, forecast, promotion, training and repeated items were hidden.

### 2026-12-31 — Daily, weekly and monthly current affairs magazine

- Each issue is made by itself from the approved agriculture news: daily; weekly (Monday to Sunday, out on Monday); monthly (out on the 1st). Nothing extra is stored: hiding or correcting a news item changes every issue it is in.
- Pages `/current-affairs/daily`, `/weekly` and `/monthly` always show the newest issue; each issue also has its own address with its date, and is in the sitemap.
- An issue has our short notes by subject, then the headlines without a note, each with its source link. It can be downloaded as one HTML file or printed / saved as PDF.
- Three cards on the home page and on the Current affairs page. A week or month with fewer than 5 items gets no issue.
- Backend: `app/news/issues.py`, `GET /current-affairs/issues` and `/current-affairs/issues/{kind}`; tests added, smoke test opens the new pages.

### 2026-12-31 — Current affairs and Bihar GK tests for 1 February 2027

- 5,816 new current-affairs, GS and Bihar GK questions (with a note for every option) built into 522 chapter tests, scheduled for 1 February 2027, 10:00 IST: BPSC AE 202 (42 of them Bihar GK), UPPSC AE 160, RPSC AAE 160.
- Tests have 30 questions; the last test of a month or group may be shorter (63 are, 13 to 25 questions).
- No question repeats inside an exam. Students see nothing before the release. Database backed up first.

### 2026-12-31 — Old notices leave the website by themselves
- An OPSC notice of 2021 was shown as new: the website writes the date in a column of its own, which was not read. The date in a
  notice's table or list row is now read.
- Every morning notices older than 30 days, or past their last day, are hidden, also the approved ones (before, only waiting
  ones). The public lists leave them out too, even if the morning job did not run. Nothing is deleted.
- Three old OPSC notices were hidden (backup taken first).

### 2026-12-30 — WhatsApp channel and LinkedIn logos in the footer

- The footer shows two more logos after Instagram and Telegram: WhatsApp (opens the channel) and LinkedIn (opens the AgriEngg page).
- Addresses are in `frontend/lib/site.ts`; the WhatsApp logo is one shared drawing in `components/WhatsApp.tsx`.

### 2026-12-30 — Notices with the same name are told apart
- Institutes give different jobs one name ("Young Professional-II"), so the notice list seemed to repeat. When a name is already
  there, the title now adds the division from the file's name and the day. PAU's department stands next to the post.
- One page linked twice (http or https, with or without www) is added once.
- The titles of 23 waiting notices were changed the same way (backup taken first); none was deleted.

### 2026-12-30 — Google: every page names its own address
- Most pages told Google that their main address was the home page (321 of 428 pages looked at), so Google could leave them out
  of search. The root layout set one fixed canonical address for all; now each page names itself.
- The sitemap no longer lists the syllabus addresses that only send people on to another page.
- Clearer page titles for search (mock tests, free tests, syllabus, previous-year papers, each exam), and a short text with links
  near the bottom of the home page.
- The weekly website check reports a sitemap page that names another address or redirects, and two pages with one address.
- UPPSC Mains Paper 1: its 11 Hindi topics all had the same address, so 10 of them opened the first topic. Each has its own now.

### 2026-12-30 — Free access is shown without an end date
- Students with free access, already registered or new, no longer see "valid until" or "days left" on the pack page, test
  series, exam pages, dashboard and My purchases. The date returns only in the last 30 days. Bought packs still show it.
- The end date itself (365 days) is unchanged in the system. The weekly website check looks for it on these pages.

### 2026-12-30 — Free for the first 100 students
- The free offer goes from the first 50 to the first 100 students (27 places taken today): every exam, no last date. The website, the Telegram posters and their captions take the number from the same setting.
- While the free places last, the pages and posters no longer say how long the free access is; the owner decides that later.
  Prices of paid packs still say 1 year. Nothing changes for the 27 students registered so far: they have every pack.

### 2026-12-30 — Students who already have a pack are not asked to pay
- A student with a free place (first 50 students) still saw the "Pay by UPI" form on the pack page, and sent payment
  details for a pack that was already open to them.
- The pack page now says "You already have this pack. There is nothing to pay." and shows no price or payment form. It can
  be bought again only in its last 30 days. The server refuses payment details in the same case.
- While the page is still finding out if free places are left, it shows no payment form.
- One backend test and one website check added.

### 2026-12-30 — Daily quiz is no longer in the left menu
- The home page already has the daily quiz card, so the link in the left side menu is removed. The page itself and all
  other links to it stay.

### 2026-12-30 — Simpler admin menu, no icons in the menus
- Admin menu: Statistics, Overview, People and Users are now two entries. **Statistics** has the buttons Visitors and
  Overview; **Students** has Progress (before: People) and Accounts (before: Users). The old addresses still work.
- No icons in the admin menu or in the left side menu. The buttons for search, open and close keep their symbols.
- The left menu, when closed on a computer, shows only the logo, search and the open button.
- The profile link in the left menu says "Profile" with the first name.
- The weekly website check opens the pages behind the new buttons too.

### 2026-12-30 — No Back links on pages
- The "← …" links at the top of a notice, "Try 10 questions" and a student's profile are removed: the browser and the phone have
  their own Back. The path line on exam pages (Mock tests › exam › paper) stays. A notice page ends with a link to all notices.

### 2026-12-30 — Home page: only the heading at the top
- The large banner (text, buttons, sample test picture and the numbers only admins saw) is removed. The heading "Prepare for
  Agricultural Engineering exams" stays, with the exam cards below it.
- New table under the heading: last date to apply and exam date of the seven exams whose dates we have. A last date
  to apply changes to "Completed" by itself, and an exam that is over leaves the table. The nearest exam is on top. Four rows show; the rest scroll. The dates are in `frontend/lib/examabout.ts`.

### 2026-12-30 — Admin: Leaderboard
- New menu **Leaderboard** (owner only): the students who took tests today, yesterday, in the last 7 or 30 days or ever, ranked
  by their average score. A click on a student opens every test: score, right, wrong, blank, time taken and when.
- Only the first try of each test counts for the rank; repeats and tests not finished yet are listed and marked.

### 2026-12-30 — Telegram posts: Instagram and the short sign-up link
- Every post, also a notice shared from Admin, ends with Telegram, WhatsApp, Instagram (`INSTAGRAM_PAGE` in `backend/.env`),
  LinkedIn, sign-up and mock test links. The morning and evening posters use the plain `/signup` address.

### 2026-12-30 — Exam notifications: nothing older than one month
- Every website now has the same limit of 30 days (it was 45, and BPSC and GATE had none). When a notice shows no date, the
  reader asks the website when the file was uploaded and uses that day. Old ones go to Hidden.
- Notices that wait for approval for more than a month also move to Hidden. "no date" now means that the website gives none.

### 2026-12-30 — Daily poster: OICL AO added
- The Telegram poster and its captions now show seven exams. OICL AO shows "Apply by 12 January 2027", then its Prelims and
  Mains months. The rows are a little lower, so everything still fits.

### 2026-12-30 — Telegram: the same follow and practice links on every post
- Every post (notice, daily quiz, posters, Sunday list, new mocks, top scorers, pinned list) ends with the site's Telegram
  channel, its WhatsApp channel (`WHATSAPP_CHANNEL` in `backend/.env`), its LinkedIn page (`LINKEDIN_PAGE`) and the link to the mock tests.
- The nightly script finds the project from the home folder instead of a full path.

### 2026-12-30 — Admin notifications: Share on Telegram button
- Each waiting or shown notification has a button that sends it at once to the Telegram channel and groups, after a
  confirmation. On a waiting one it also approves it, because the message links to its page on the website.
- A shared notification shows the time it was sent, and the morning and Sunday posts leave it out. If Telegram refuses the
  message everywhere, nothing changes and it can be tried again.

### 2026-12-30 — Telegram: approved links in one weekly post
- Every Sunday at 8:00 the bot sends one message with the week's approved links (up to 20; the rest are on the notices page),
  in two parts: exams and government posts, then project jobs and interviews. Nothing is sent in a week without links.
- Only notices of an exam on the site are still posted by themselves the next morning, so many approvals do not fill the groups.

### 2026-12-30 — Exam notifications: 74 official websites in place of 2
- The morning reader now also reads NTA, IBPS, ASRB, ICAR, state commissions, agricultural universities and the vacancy
  pages of ICAR institutes (project posts: Young Professional, SRF, Project Associate). List and filters:
  `backend/app/notices/sources.py`. Everything still waits for an admin's approval.
- State websites give only farm posts and Assistant or Junior Engineer posts of no other branch. Old notices, results, tenders
  and closed interviews are left out. Titles start with the institute's or state's name.
- Project posts leave the home page after 30 days, come after exam notices there, and send no phone alert.
- The pages are read side by side. Certificates are checked against the computer's own list (new package `truststore`), which
  opens several government websites the reader could not open before.
- Admin page: websites in four groups, and a list of websites to open by hand because they cannot be read.

### 2026-12-30 — Reports page: Reported and Reviewed
- Two sections in place of four: **Reported** (waiting) and **Reviewed** (fixed or no change needed, last reviewed first, with
  the date and the reply). A report moves to Reviewed when its question's fix is applied or it is closed; Reopen takes it back.
- The question editor shows the waiting reports first and keeps the reviewed ones folded. The weekly check covers the move.

### 2026-12-30 — Report box starts empty for each question
- During a test, the text and reason of the last report stayed in the box when the student reported another question. Now
  each question has its own box: empty at first, or with that question's own report under "Edit report".
- The weekly website check now also reports a question in its private copy and checks that the next box is empty. No saved
  report had repeated text.

### 2026-12-29 — New exam: OICL AO (Agriculture Specialist)
- `OICL_AO_AG`: Administrative Officer, Agriculture Specialist, advertisement OICL/RECRT/DR-AO 2026, read in full. Prelims: 100
  questions in 60 minutes; Mains: 200 questions in 150 minutes, each section with its own time; 0.25 mark cut for a wrong
  answer. Prelims 25 January 2027, Mains 7 March 2027 (both tentative).
- The advertisement gives no topics for the Agriculture section: the 12 topics are our own and the page says so. The English
  writing test is not in our tests. No questions special to insurance and banking yet.
- First set: 3 full Prelims mocks, 3 full Mains mocks and chapter tests of 30, made only from questions already on the site.
  No question is used twice within the exam.
- `app/mocktests/small_set.py`: an exam can now have two papers, each with its own mocks, time and note.
- Menu, search, exam cards, Exam info (who can apply, seats, dates, official links), notices, help pages, traffic report.

### 2026-12-29 — Left menu: Exams and More are drop-downs
- The exams and the "More" pages of the left menu open and close with a click; both are closed at first and only one is open at a time, so the menu fits without scrolling. A closed group is shaded when the open page is inside it. On the slim icon menu each group is one icon that opens the menu.

### 2026-12-29 — About this exam: who can apply, seats, dates and the official website
- Each exam's Mock tests, Syllabus and guide page has an "About this exam" box: seats, degree and last date at a glance; post, seats by category, age limit, selection and exam date when opened; and a link to the official website. "Apply by" changes to "Applications closed" by itself. Facts are in `frontend/lib/examabout.ts`.
- GATE AG, ICAR T-3/T-4, BPSC AE, MPESB and NSC were read from the official notices. UPSSSC JE (notice could not be opened) and MPESB's second application window come from job news websites, and the box says so. CWC, RPSC and UPPSC have the official website link only; ICAR PG has none yet.
- New menu item **Exam info** (`/exam-info`), just below Syllabus: all these boxes on one page, exams still open for applications first. Also in the footer, the site search and the sitemap.

### 2026-12-29 — Daily poster: UPSSSC JE, MPESB Sub Engineer and NSC Diploma Trainee added
- The Telegram poster and its captions (Telegram and Instagram) now show six exams, one short row each. NSC shows
  "Apply by 8 January 2027", then the exam month; MPESB says that its exam date is not confirmed.

### 2026-12-29 — Two new exams: MPESB Sub Engineer (Paper J) and NSC Diploma Trainee
- `MPESB_G3_AE`: MPESB Group-3 Sub Engineer, Agricultural Engineering (Paper J): 200 questions, 3 hours, 0.25 mark cut for
  a wrong answer (rule 3.8 of the rulebook). The rulebook gives no topics for Agricultural Engineering and no marks for
  each general subject, so the split in our tests is our own and the page says so. No separate part on Madhya Pradesh yet.
- `NSC_DT_AE`: National Seeds Corporation Diploma Trainee (Agri. Engg.): 100 questions, 90 minutes (70 professional
  knowledge in 60 minutes, 30 aptitude in 30 minutes), 0.25 mark cut; computer based test on 21 February 2027 (tentative).
- First set for each: 2 full mock tests and chapter tests of 30, made only from questions already on the site; opened
  early with the owner's approval. No mock question is used in another test of the same exam.
- `app/mocktests/small_set.py`: the plan now lists each mock with its parts (each can have its own time) and chapters
  that may cover a whole subject.
- Both exams added to the menu, search, exam cards, notices, help pages and the traffic report.

### 2026-12-29 — New exam: UPSSSC Junior Engineer (Agriculture)

- New exam page with the pattern (100 questions, 100 marks, 2 hours, one-fourth cut for a wrong answer) and the full
  syllabus: Agricultural Engineering 65, Computer 15, Uttar Pradesh 20. The exam is on 10 January 2027.
- A small first set, opened before the 1st with the owner's approval because of the exam date: 2 practice tests of 80
  questions and 29 chapter tests of 30, all from questions already on the site (1,009, none used twice).
- Not included: questions on Uttar Pradesh (no study material yet). Little material: khandsari and jaggery, sand dunes,
  ravines, dragline and drag hoe. The exam's pages say what is missing, and that the pattern is not yet checked with
  the official notice.
- `python -m app.mocktests.small_set PLAN.json` builds such a set for a new exam (check first, `--apply` to open).

### 2026-12-29 — Free wording, shorter home page, small fixes
- While free places are left, no page shows a price or "Locked": exam pages, packs, test lists, guides and About say
  "Free: sign up to open". Prices come back by themselves when the places are taken.
- Home page about 4 phone screens instead of 12: free offer, exam choice, today's quiz, three notices, and links to the
  rest. News and research papers stay on their own pages; starred research papers come first on the Research page.
- Home and Free tests pages no longer jump while loading.
- Symbols typed with an underscore (i_c, C_p, theta_s) are shown with a real subscript; no question was changed.
- Home page notices: those about our exams come first.

### 2026-12-28 — Daily poster: BPSC applications are open
- The Telegram poster and its text said "Applications closed" for BPSC AE. They now say "Apply by 12 January 2027" (official
  notice, advertisement 17/2026) and change to "Applications closed" by themselves the day after.

### 2026-12-28 — BPSC marking as in the 2026 notice
- Official notice (advertisement 17 to 21/2026, page 3): five choices A to E, E means "I do not want to answer", and 1/3 mark
  is cut for a question with none of the five marked. It gives no cut for a wrong answer.
- BPSC full mocks: a last choice "Not attempted" (no cut) and 1/3 mark cut for each blank question, shown before the test, on
  each question, before submitting and in the result. BPSC chapter tests: no cut for a wrong answer any more.
- BPSC exam page and guide explain the rule. Other exams are unchanged.
- The rule is in code (`backend/app/mocktests/paper_rules.py`); nothing in the database was changed. The six tests students
  had already opened and the 2023 papers keep their old marking.

### 2026-12-28 — WhatsApp help number
- The footer, the contact page and the help box under login, sign-up and forgot password show a WhatsApp number below the
  email, with the green logo; a tap opens a chat. Marked "WhatsApp messages only".
- The number comes from the server setting `CONTACT_WHATSAPP`, not from the code.

### 2026-12-28 — Weekly check of the whole website
- `python -m tools.sitecheck` opens every page of the sitemap (a sample of the single-question pages), every link on them
  and their files, and clicks through the whole menu in Chrome on computer and phone size. The live site is only looked at.
- On a private copy with its own empty database it signs up, logs in by email and mobile, tries a wrong code, logs out,
  takes a test, and opens every student and admin page.
- LaunchAgent `com.agriengg.sitecheck` runs it every Saturday at 06:30 and emails the report (`deploy/install-sitecheck.sh`).

### 2026-12-28 — Current affairs questions for General Studies (drafts)
- 30 questions (CA2612) from the approved agriculture news of December 2026, each with a note for every option and a link
  to the news. Loaded as drafts; planned as a monthly current affairs test for the 1 February 2027 release.

### 2026-12-28 — More websites for current affairs
- The daily reader also reads The Hindu (agriculture), BusinessLine (agri-business), Rural Voice and IWMI (water and
  irrigation) through their RSS feeds: the last 7 days (IWMI 30), at most 15 headlines per website, waiting for approval as before.
- PIB refuses automated readers, so its releases are still added by hand; the form now links to the PIB releases page.

### 2026-12-28 — The nightly update waits for students in a test

- Before merging, the 01:00 job waits until nobody is in the middle of a test (up to 3 hours); if someone still is, the
  update stays for the next night. It looks once more just before the build and restart, which now follow each other.
- `nightly-merge.sh --busy` prints how many students are in a test now. A clear message when macOS blocks the job.

### 2026-12-28 — "Continue with Google"

- Login and sign-up pages: a Google button logs a student in with no code and no typed email. A new student gives the
  mobile number once. An account with the same Gmail address is used, not made again.
- Shown only when `GOOGLE_CLIENT_ID` is set in `backend/.env` (a public ID; no client secret). Google's signature, our
  client ID, the expiry and a verified Gmail or Workspace address are checked on the server. The owner pages still need
  the email code. Not offered inside the Instagram and Facebook apps, where Google blocks it. Tests added.

### 2026-12-28 — "Wrong email? Correct it" on the code page

- A student who mistyped the email at sign-up never got the code and could not sign up again with the same mobile number.
  The code page now offers to correct the address: a new code goes there and the account stays the same.
- Only for a student account nobody has ever logged in to, with the password chosen at sign-up, at most 5 tries in 15
  minutes. The code sent to the wrong address stops working. Each correction is in the audit log. Tests added.

### 2026-12-28 — Instagram and Telegram in the footer; Install app moved

- The footer links to the Instagram page (@agrienggtest) and the Telegram channel (@agriengg_test), logos only.
- "Install app" no longer floats over the page (it covered part of the footer): it is a row at the bottom of the menu,
  and a small button in the top bar on phones.

### 2026-12-28 — Ready messages for students

- Admin: clicking a student's email (People, Users, Messages) opens ready messages: email not confirmed, code not coming,
  payment not finished, test not finished, no test yet, away for long, feedback, thank you and others. The ones that fit
  the student come first. The text can be changed, then opened in Gmail, the Mail app or WhatsApp, or copied. The site
  itself sends nothing.

### 2026-12-28 — People page: right labels for new sign-ups

- A student who signed up but never entered the email code was shown as "Inactive 30+ days" at once. The 30 days now
  count from the sign-up when there is no visit yet.
- Such accounts show a new label, "Email not confirmed". Test added.

### 2026-12-28 — Shared posters kept by date

- Each poster sent to Telegram is also saved in `instagram/DATE/` in the project folder (not in the repository), ready to upload
  to Instagram, with a caption and five hashtags (Instagram's limit) in that day's `captions.txt`.
- A day's folder is deleted by itself after five days. Tests added.

### 2026-12-28 — Monthly reminder email

- On the first Sunday of a month, students who have not used the site for 7 days get one short email with a poster of their own
  exam, in place of that Sunday's weekly email (`app/reminder.py`). Verified emails only; no database change.
- The link that stops the weekly email stops the reminder too; the page behind it now says so. Test added.

### 2026-12-28 — Users page: the real last visit

- "Last login" showed the last time a login code was typed. A login lasts 30 days, so students who came back later looked inactive.
- The Users page and each person's page now show "Last visit": the latest of page views, work on a test, purchases and logins.
  The login time stays below it in small text. Test added.

### 2026-12-28 — GATE AG: full papers for 2007, 2008, 2009 and 2013

- The four partial previous-year tests are replaced by full papers: 2007 (85 questions, 150 marks), 2008 (83, 147), 2009 (59, 98) and
  2013 (65, 100). Nobody had opened the partial ones; they are archived. 2006 stays partial: there is no paper file and students have taken it.
- 2013 follows a copy of the official key. No official key was found for 2007 to 2009, so those answers are worked out; the start page says so.
- Left out: two questions of 2008 (one has no finite answer, one needs a value that is not printed) and one of 2009 (two options are equal).
- Every question has a short solution. Doubtful ones say so in the solution.
- Marking as in the real papers: 1/4 negative in 2007 and 2008, 1/3 in 2009 and 2013, none on the second question of a linked pair.

### 2026-12-28 — GATE AG: six more previous-year papers (2010, 2011, 2023–2026)

- 388 questions, each with a short solution in simple words, 26 pictures; 180-minute tests in the GATE AG pack.
- 2023–2026: answers from the official keys. One 2023 question is left out because the key gave marks to all.
- 2010 and 2011: no official key was found, so the answers are our own working (the test page says so). One 2010
  question is left out because its data do not lead to any of its options.
- Checked on a copy of the database first: a trial student giving the listed answers gets full marks in all six;
  all formulas render.
- Previous-year paper list: the years now line up on the left (a style of the research page was changing the rows).

### 2026-12-27 — One way through every exam; drop-downs; BPSC Hindi chapter tests; faster pages for students

- Every exam now works the same way: exam → Full mock tests, Chapter-wise tests or Previous-year papers → paper (or
  subject) → tests. Exams with one paper show their tests at once; ICAR PG's previous-year papers are chosen by subject.
  Earlier addresses lead to the new pages.
- Long pages have drop-downs on top (paper, topic, chapter, test); the normal page stays below (`components/GoTo.tsx`).
- The Syllabus / Mock tests / Preparation guide tabs under the exam's banner are gone: the menu and the trail do it.
- The footer shows only on the home, help, about and contact pages. "Free for the first students … Sign up free" is
  hidden from students who are logged in.
- BPSC General Hindi: 50 chapter tests of 30 on its 7 topics (`general_mocks.py --hindi`), from the 1,500 questions of
  the full tests.
- The list of tests for a logged-in student counts questions in the database instead of loading them all: 0.3 s instead of 3.2 s.

### 2026-12-27 — Full mocks: a square for each paper

- Mock tests → exam → Full mock tests now shows a square for each paper (BPSC: Paper 1, Paper 2, General Hindi,
  General Knowledge (GS)); a paper's square opens its tests at `/mock-tests/CODE/full/PAPER`. Chapter-wise tests work the
  same way. An exam with one paper opens its tests at once.

### 2026-12-27 — ICAR PG: chapter tests for 16 more subjects; free places for registered students

- 412 chapter tests (12,040 questions, 30 a test, 4 marks and 1 deducted as in the papers) from the previous-year papers
  of ICAR PG's other subjects: Agronomy, Horticulture, Dairy, Fisheries, Veterinary Science and so on, topic by topic
  (`app/mocktests/subject_papers.py`; plan, apply, undo). Rehearsed on a copy; opened together with the website update.
- ICAR PG chapter-wise page: Agricultural Engineering first, then a tile for each other subject.
- Free for the first 50 students: the two registered students who had not yet logged in got their place too. All 9
  registered students now have every pack; 41 places left. Papers stay in the packs, which the first 50 get free.

### 2026-12-27 — ICAR PG: previous-year papers of nine more subjects open, subject by subject

- The 54 papers of 2019–2024 in Animal Biotechnology, Animal Sciences, Fisheries Science, Forestry, Home Science,
  Horticulture, Physical Science, Social Science and Veterinary Science had no subject label and were in no pack, so
  students could not unlock them. Each now stands under its own subject, like Agricultural Engineering, and is in the
  ICAR PG pack: 17 subjects, 101 papers. Questions unchanged; database backup taken first.

### 2026-12-27 — The waiting questions released; exam page by kind of test, then by paper

- The owner released the draft questions early, because the exams are in February: 6,562 questions published, in 902
  new chapter tests of 30 (105 short tests nobody had opened were remade with them). 20 questions on rules and
  schemes that need checking stay drafts.
- `app/mocktests/chapter_release.py`: publishes drafts into chapter tests, for each exam by its own syllabus; plan,
  build, check, open and undo. For the monthly release from now on.
- BPSC: 5 new General Knowledge full mocks (100 questions, 2 hours), and the 15 General Hindi full tests moved from the
  chapter tests to the full mocks (`app/mocktests/general_mocks.py`). To check: the marking rule of the General
  Knowledge paper (no negative marking assumed).
- Mock tests → an exam now shows Full mock tests, Chapter-wise tests and Previous-year papers. Each opens one page
  with the tests under the name of each paper (BPSC: Paper 1, Paper 2, General Hindi, General Knowledge; ICAR T-3/T-4:
  Prelims and Mains by group; UPPSC: Prelims, Mains Paper 1, Mains Paper 2), with links to jump to a paper.
- Fixed: UPPSC's Mains mocks showed under all three papers.

### 2026-12-27 — Chapter tests: 30 questions each, one card for each chapter

- The chapter-wise pages (public and student) show one card for each chapter: tests, questions, how many are done, and
  a button for the next test. "See all tests" opens the full list, topic by topic.
- All chapter tests remade with 30 questions (only a chapter's last test can be shorter): 2,143 old tests become 2,235
  new ones, with the same questions. A topic with 30 questions or more has its own tests; the rest are in
  "mixed topics" tests, whose start page lists the topics.
- Left as they are: the 9 tests students had opened, and the full Hindi papers (15, one of them opened).
- Old tests are archived, not deleted. `app/mocktests/rechapter.py` has plan, build, check, switch and undo.
- The 1 January 2027 release opens now instead (22 full mocks and the January chapter questions). There is no release
  on 1 January; the next one is 1 February 2027.

### 2026-12-27 — New draft questions on food plant design and layout

- 254 new questions loaded as drafts, so students do not see them yet. They cover feasibility and break-even,
  plant location, plant size and utilities, lighting and ventilation, plant layout, pilot plants, engineering
  economics, process schedules, operations research, building materials, and floors, walls and drains of food plants.
- They fill the topic "Cost analysis, food processing plant layout and feasibility reports", which had no questions
  (198), and add to "Building materials and their properties" (48) and "Waste management" (8).
- 209 of them have a short note for every option. The numericals have a worked solution.
- 17 repeats of questions already in the bank were left out. The database was backed up first.

### 2026-12-27 — New draft questions: machine design, design of structures, thermodynamics and steam

- 860 new questions loaded as drafts, not visible to students: machine design 295, design of structures 297,
  thermodynamics and steam (steam properties, boilers, vapour power cycles, steam engines) 268.
- 586 theory questions have a short simple-English note for every option. Numericals have worked solutions.
- Questions that repeated ones already in the bank were removed. Values changed by the newer concrete code were left out;
  the steel design questions follow the older working stress method and say so.
- Still to do before publishing: `SOM` has no topics for Theory of Machines, Machine Design or Design of Structures, so
  these drafts sit under Strength of Materials for now.

### 2026-12-27 — New draft questions: irrigation, micro irrigation, command area and drainage

- 617 new questions written from study material the owner supplied, in our own words with our own numbers: minor
  irrigation and command area 225, drip, sprinkler and greenhouse 199, irrigation engineering 140, drainage 53.
- 398 are multiple-choice, statement, match or numerical-choice questions with worked answers; 204 ask for a number and
  15 are multiple-select or assertion-reason. The 406 theory questions have a short note for every option.
- New coverage: land levelling, water conveyance structures, measurement of irrigation water, project economics.
- Checked against the whole bank before loading: 59 questions that repeated an existing one were left out.
- Loaded as drafts. Students see none of them; they wait for a monthly release. Database backed up first.

### 2026-12-27 — Explanations for every option of theory questions

- Result page: under each option of a theory question, one short line says what the option means and why it is right
  or wrong. Shown only after the test, never on the exam screen. Numerical questions keep their worked solution.
- New column `questions.option_notes` (migration 0031) and loader `python -m app.questions.option_notes`. Questions,
  options, answers and marks do not change. The lines are read from the question bank, so tests already taken get
  them too; they are left out where a test's frozen copy has other options or another answer.
- Changing a question's options or answer removes its explanations, so an old explanation never stays on a new option.
- Written for all 9,027 live theory questions of the main subjects, in simple words. New theory questions get them while
  they are being made.

### 2026-12-27 — Simpler words in questions and options

- All of our own questions read: main subjects, warehousing and state sections, general agriculture, GK, reasoning,
  maths, Hindi, and the drafts not yet live. 2,198 changed in all (1,910 live, 288 drafts). Hard everyday words
  ("flow regime", "hasten", "inadvisable") replaced, and options rewritten where they did not fit the question.
- Options and explanations that had been cut short completed. Numbers such as "1e+06" and "sqrt(3)" in the changed
  sections now read 10⁶ and √3.
- Mistakes corrected: two wrong answers (RA04-Q003, F4ST-Q001); club root is common in acid soils (TAH-Q311); a reasoning
  statement that did not support its answer (GAR3B-Q226); four Hindi questions with two possible answers
  (BHIN-Q475, Q477, Q514, Q1482); misspelt Hindi idioms.
- Apart from the two corrected answers, answers did not change; nor did option order, publish status or dates. The
  copies in published tests nobody has taken were updated too. Official previous-year questions, exam terms,
  English-vocabulary questions and tests already taken were left alone. Database content only, no code change. A backup
  was taken before each batch except one, whose old text is saved in its change file.

### 2026-12-27 — Owner: "Ask feedback" button for students

- Admin → People, the student's page and the overview list: a new button next to WhatsApp opens a chat with a short
  message, with the student's first name, asking what they liked and what to improve. Nothing is sent by itself.
- Shown only for students who have started a test, as the message thanks them for practising.

### 2026-12-27 — No limit on pausing a test (for now)

- Students can pause a test as often as they need and finish it in several sittings; the limit was 2 pauses. This also
  holds for tests already started, including those that had used both pauses.
- The Pause button and the paused screen no longer show "pauses left". The pauses used are still counted.
- To bring a limit back: set `MAX_PAUSES` in `backend/app/mocktests/engine.py` to a number.

### 2026-12-27 — Soil mechanics: 609 draft questions

- New set `SLM`, in the subject Soil and Water Conservation Engineering (topic Soil Mechanics, 459) and the Bihar
  AE Paper I topic Hydraulic Machines and Soil Mechanics (150): index properties, permeability and seepage, shear
  strength, stresses, slopes, earth pressure and retaining walls, bearing capacity and piles, settlement and
  consolidation, compaction, subgrades, unsaturated soils, critical state, site investigation, ground improvement.
- 416 single-answer, 187 numerical and 6 multiple-answer questions, all with worked solutions (282 easy, 279
  moderate, 48 difficult). The 459 are for GATE, ICAR PG, ICAR T-3/T-4, BPSC, RPSC and UPPSC; the 150 for BPSC only.
- 3 questions close to ones already in the bank were removed before loading.
- Loaded as drafts only: not visible to students and not in any test. Database backed up first.

### 2026-12-27 — Theory of machines: 440 draft questions

- New set `TMK` on the supplied course outline, in the subject Engineering Mechanics and Strength of Materials (topic
  Engineering Mechanics): links, pairs, mechanisms, instantaneous centres, velocity and acceleration (117); friction,
  screws, pivots and collars, clutches, belts, ropes and chains (126); gears and gear trains (100); turning moment
  diagrams, flywheels, governors and balancing of rotating masses (97).
- 273 single-answer, 160 numerical and 7 multiple-answer questions, all with worked solutions (184 easy, 203 moderate,
  53 difficult). For ICAR PG, ICAR T-3/T-4, BPSC, RPSC and UPPSC.
- Little or nothing on rolling friction, anti-friction bearings and worm gears: the material barely covers them.
- 2 questions that repeated official ones were removed before loading.
- Loaded as drafts only: not visible to students and not in any test. Database backed up first.

### 2026-12-27 — Strength of materials: 364 draft questions

- New set `SMK` on the supplied course outline, in the subject Engineering Mechanics and Strength of Materials: stresses,
  tapered and composite bars, thermal stress, elastic constants (82); slope and deflection, moment-area and conjugate beam
  (62); columns (47); propped, fixed and continuous beams, moment distribution, riveted and welded joints, dams (173).
- 261 single-answer, 98 numerical and 5 multiple-answer questions, all with worked solutions (146 easy, 160 moderate,
  58 difficult). For ICAR PG, ICAR T-3/T-4, BPSC, RPSC and UPPSC; not GATE, whose syllabus does not have this subject.
- 5 questions that repeated points already in the bank were removed before loading.
- Loaded as drafts only: not visible to students and not in any test. Database backed up first.

### 2026-12-27 — Fluid mechanics, second set: 285 draft questions

- New set `FLB` on the same course outline, only on points the first set (`FLM`) does not have: ideal flow patterns
  (source, sink, doublet, half body), rotating closed vessels, sprinklers, turbulent velocity profiles, friction in smooth
  and rough pipes, model laws, jets on plates and vanes, turbine ratios and curves, cavitation, pumps, hydraulic devices.
- 210 single-answer, 74 numerical and 1 multiple-answer questions, all with worked solutions (130 easy, 120 moderate,
  35 difficult). 80 of them, on hydraulic machines and flow measurement, are for the BPSC exam only.
- 11 questions that repeated points already in the bank were removed before loading.
- Loaded as drafts only: not visible to students and not in any test. Database backed up first.

### 2026-12-27 — Fluid mechanics and open channel hydraulics: 379 draft questions

- New set `FLM` on the supplied course outline: fluid properties, pressure and gauges, forces on surfaces, buoyancy,
  kinematics, energy equation and flow meters, orifices and mouthpieces, notches and weirs, pipe flow and networks,
  laminar and turbulent flow, open channels, dimensional analysis, models and basic hydraulic machines.
- 285 single-answer, 91 numerical and 3 multiple-answer questions, all with worked solutions (184 easy, 161 moderate,
  34 difficult).
- 23 questions that repeated points already in the bank were removed before loading.
- Loaded as drafts only: not visible to students and not in any test. Database backed up first.

### 2026-12-27 — 206 thermodynamics, refrigeration and air-conditioning questions (drafts)

- Loaded 206 new questions (codes TRA) as drafts; no student can see them until a monthly release.
- Topics: gas processes and entropy, steady flow, gas mixtures, Carnot, Otto, diesel and dual cycles, psychrometry,
  air-conditioning calculations, refrigeration load, cold store design, absorption and steam jet systems, components.
- 167 single-answer, 36 numerical, 3 multiple-answer; 91 easy, 94 moderate, 21 difficult.
- 12 written questions were dropped because the bank already asks the same point.
- Gaps, as the supplied material has no readable pages on them: duct design and room air distribution, physiological
  principles of comfort, detailed building cooling load, humidifier, dehumidifier and air-conditioner types.

### 2026-12-27 — 175 more heat and mass transfer questions (drafts for a later monthly release)
- Add-on set `HMR` (175 questions: 156 single choice including match, assertion-reason and statement types, 17 numerical, 2 multiple-correct) from the theory, summaries and review questions of another file the owner supplied; only points the `HMT`, `HMP` and `HMN` sets did not cover, in our own words and with new numbers.
- Topics: heat generation in spheres and slabs, dielectric heating, fin limits, semi-infinite solids and periodic soil temperature, similarity, turbulent boundary layer, packed beds, tube banks, free convection by geometry, exchanger construction and fouling types, gas radiation, radiation enclosures and shields, diffusion through shells and films, combined heat and mass transfer.
- Five repeats were dropped after comparison with the whole bank. Loaded as drafts only; database backed up first.

### 2026-12-27 — 92 more heat and mass transfer questions (drafts for a later monthly release)
- Add-on set `HMN` (92 questions: 85 single choice including match, assertion-reason and statement types, 6 numerical, 1 multiple-correct) after a full second read of a file the owner supplied; only points the `HMT` and `HMP` sets did not cover, in our own words and with new numbers.
- Topics: transfer processes in unit operations, film coefficient ranges, radiation bodies and laws, thermometer wells, unsteady temperature profiles, laminar and turbulent tube correlations, cross-flow exchangers and the LMTD correction factor, fouling coefficients, diffusion.
- Seven repeats were dropped after comparison with the whole bank. Loaded as drafts only; database backed up first.

### 2026-12-27 — 51 more heat and mass transfer questions (drafts for a later monthly release)
- Add-on set `HMP` (51 questions: 40 single choice, 11 numerical) after a page-by-page read of two more files the owner supplied; only points the `HMT` set did not cover, in our own words and with new numbers.
- Topics: driving force and resistance, methods of measuring conductivity, layers and parallel paths, overall coefficient by area, finned cylinders, dimensional homogeneity, boundary layer growth, radiation resistance, cooling time, 1–2 exchangers, effectiveness, diffusion.
- Repeats were dropped after comparison with the whole bank. Loaded as drafts only; database backed up first.

### 2026-12-27 — 539 heat and mass transfer questions (drafts for a later monthly release)
- New set `HMT` (539 questions: 490 single choice including match, assertion-reason and statement types, 41 numerical, 8 multiple-correct), written in our own words from study material the owner supplied, only on the topics of the course outline the owner gave. Every calculated answer comes from the build script.
- Topics: modes and conductivity, conduction with and without heat generation, composite walls, critical insulation, insulation materials, fins, forced, free and mixed convection, dimensional analysis, boundary layers, lumped heating and cooling, radiation laws and exchange, heat exchangers (LMTD, fouling, NTU), diffusion and mass transfer analogies.
- Compared with the whole bank before loading; 26 repeats were dropped. Three own diagrams. All formulas tested with the site's formula renderer.
- Gap: the hot wire method of measuring conductivity is only named in the material, so there is no question on how it works.
- Loaded as drafts only: nothing is published and no test uses them. Database backed up first.

### 2026-12-27 — 535 watershed planning and management questions (drafts for a later monthly release)
- New set `WSP` (535 questions: 446 single choice including match, assertion-reason and statement types, 68 numerical, 21 multiple-correct), written in our own words from study material the owner supplied. Every numerical answer is computed in the build script.
- Topics: watershed concept and surveys, land capability, geomorphology and stream patterns, contours, delineation with GIS, codification, priority indices, sediment yield and sampling, water budget, rainwater harvesting, dry farming, integrated management, monitoring and evaluation, people's participation, project economics.
- Compared with the whole bank before loading; repeats were dropped. Two own diagrams (stream network, cash flow).
- Loaded as drafts only: nothing is published and no test uses them. Database backed up first.

### 2026-12-27 — 548 hydrology and groundwater questions (drafts for a later monthly release)

- New set HYA (548 questions, loaded as drafts, nothing published, no test uses them), our own questions and
  numbers on the topics of a hydrology text the owner supplied: water balance, precipitation, evaporation and
  infiltration, runoff, recession and unit hydrographs, stream gauging and rating curves, groundwater and wells,
  flood estimation, frequency and control, reservoir and Muskingum routing, mass curves, pondage and flow
  duration, reservoir sedimentation, climatic regions, regression and statistics, instantaneous unit hydrograph
  models, synthetic flow, cloud seeding, snowmelt, overland flow and unsteady flow to wells.
- Fills thin parts of the bank: Muskingum routing, Gumbel and other flood frequency methods, instantaneous unit
  hydrograph models, flow duration and pondage, rating curves, trap efficiency, open and cavity wells.
- Formats: 400 plain multiple-choice (including formula questions), 28 statement, 13 match,
  15 assertion-reason, 2 labelled-diagram (our own drawings), 10 multiple-select and 80 numerical-answer.
  Numerical-answer values are computed in the build script. Doubtful or misprinted statements in the text are not used.
- 41 questions that repeated ones already in the bank or in this set were dropped before loading. Filed under Soil
  and Water Engineering and Irrigation and Drainage, for all six engineering exams. Database backed up first.

### 2026-12-27 — Owner: each student's full activity on their People page

- Admin → People → a student now shows everything they did on the site, to decide whom to message and what to
  offer:
  - "What to offer" hints: the exam they look at most, the pack pages they opened and how often, tests opened but
    never started, chapters they browse, the hour they are usually online, days since the last visit.
  - Visits (sessions split at 30 minutes without a page), estimated time on site, pages a visit, first visit and
    where they came from, devices.
  - Last 30 days chart (pages viewed, minutes on site, tests started), when they are online by hour and weekday,
    and bars for the exams, packs and chapters they are interested in.
  - One timeline, day by day, with readable names (test, pack and exam titles instead of addresses): pages,
    tests opened, started, written and finished with the score, results, checkouts, payments, pack access,
    messages and sign-up; filters for tests, packs and payments, pages, sign-up and messages.
- Includes pages opened in the same browser while not logged in (before sign-up or after logging out), marked so.
  Built from the visit statistics the privacy policy already describes; owner-only, like the rest of People.
- New `app/owner/journey.py`; the owner test checks the visits, page names, checkout, hints and charts.

### 2026-12-27 — Help contacts on the login, sign-up and password pages

- A box under the login, sign-up and forgot-password forms: "Problem signing up or logging in?" with the support
  email and the Telegram channel link, so a student with no code or a failing login knows where to write.
- Both come from the website's server settings (`CONTACT_EMAIL`, new `CONTACT_TELEGRAM`), like the footer, not
  from the code; the box is hidden until one is set. `.env.example` documents the new setting.

### 2026-12-26 — Spam-folder note made easier to see

- The sign-up form and the code screen now open their note with a bold "Check your Spam folder" line at normal
  text size (it was small print), so students look in Spam, Promotions or Updates when the code is not in
  their Inbox.

### 2026-12-26 — Test rows open the test for admins, testers and pack holders on every exam; spam note on signup

- The rows on the public exam pages showed "Locked" with an Unlock button (to the pack page) for any test outside
  the account's own chosen exams, even for an admin or tester, or a student holding that exam's pack: the page
  asked the server only for the account's own exams. It now asks for every exam (`GET /tests?all=true`), so the
  rows match the test page: Start test for admins, testers and pack holders, Unlock only for students without
  the pack. New backend test covers all four accounts.
- Sign-up form: a note above the button that the 6-digit code may land in Spam, Promotions, Updates or another
  mail folder; the code screen's note now names the Updates folder too.

### 2026-12-26 — 151 ocean, tidal, MHD, hydrogen and small hydro questions (drafts for the 1 February release)

- New set RPS (151 questions, loaded as drafts, nothing published), our own questions and numbers on the topics
  of a two-part lecture course and a practical question sheet on renewable energy that the owner added. The
  course is the same one behind earlier sets, so only facts the bank did not yet cover were used; one of the
  four files is an older copy of another and was skipped.
- Topics: conventional and non-conventional sources; OTEC (Anderson cycle, open-cycle flash evaporation, direct
  contact condensers, working fluids, heat exchanger materials, siting); tidal barrage components and operation,
  single and double basin energy and power; MHD generator voltage, internal resistance and matched-load power,
  magnets, preheating, duct and electrode materials, closed-cycle and liquid-metal systems; hydrogen production
  (tank and filter-press electrolysers, hybrid thermochemical cycles, biological and photo methods) and
  storage; fuel cell types, electrolytes and ions, reforming, cell voltage, polarization losses; small hydro
  classes, intake weirs, desilting tanks, forebay and surge tank sizing, tube, bulb and rim-generator turbines.
- Formats per the style guide: 136 multiple-choice (including formula, 4 statement, 5 match, 1 assertion-reason
  and 1 labelled-diagram question on our own small hydro layout drawing), 7 multiple-select and 8
  numerical-answer. Every number is computed and checked in the build script. Dated capacity and potential
  figures are left out; where the notes give two head classifications for small hydro, the standard one is used.
- Filed under the reference Renewable Energy subject (all six engineering exams) and the BPSC syllabus topic.
  Database backed up before the load.

### 2026-12-26 — 219 renewable energy sources questions (drafts for the 1 February release)

- New set RES (219 questions, loaded as drafts, nothing published), our own questions and numbers on the topics
  of two documents the owner supplied (renewable energy lecture notes and a chapter on wind energy). Two other
  files in the same folder are copies of material already used for the RE and RN sets and were skipped.
- Topics: solar spectrum, solar constant and its yearly variation, radiometers and sunshine recorder, tilt
  factors; sensible, latent, chemical and plastic crystal heat storage; flat-plate, evacuated-tube and
  concentrating collectors; solar water heater types, dryers and greenhouses; BOD/COD, aerobic, anoxic and
  anaerobic digestion; fixed-dome and floating-drum biogas designs; geothermal plants (dry steam, flash, binary,
  combined); OTEC (closed, Kalina, open, lift and hybrid cycles); tidal barrages, turbines and operating modes;
  wave energy devices; Carnot cycle, thermoelectric effects, MHD and fuel cells; wind rotor momentum theory,
  thrust, torque coefficient, lift and drag, solidity and blade number; wind data, siting, WECS components,
  generating schemes (CSCF, VSCF, VSVF), generator control, storage, safety and environmental effects.
- Aimed at topics the bank had little or nothing on (thermoelectric effects, Kalina and lift-cycle OTEC,
  geothermal plant types, tidal turbines, wind generating schemes, heat storage materials). 30 draft questions
  that repeated facts already in the bank were dropped before loading.
- Formats per the style guide: 199 multiple-choice (including formula and 10 statement questions, 6 match, 6
  assertion-reason and 1 labelled-diagram question on our own closed-cycle OTEC drawing), 6 multiple-select and
  14 numerical-answer. Every number is computed and checked in the build script. Claims in the notes that are
  doubtful or outdated (the earth nearest the sun in summer, wave energy as 1000 times the kinetic energy of wind,
  MHD as cheaper than conventional generators) are not used.
- Filed under the reference Renewable Energy subject (all six engineering exams) and the BPSC, RPSC and UPPSC
  syllabus topics. Database backed up before the load.

### 2026-12-26 — 258 surface water hydrology and watershed management questions (drafts for the 1 February release)

- New set SWH (258 questions, loaded as drafts, nothing published), our own questions and numbers on the topics
  of lecture notes the owner supplied: forms and measurement of precipitation, rain gauge networks, mean areal
  rainfall, Weibull probability and return period, DAD and IDF relations, phi- and W-index, stream gauging
  (current meters, mid-section and slope-area methods), runoff components and kinds of streams, rainfall-runoff
  regression, hydrologic soil groups, hydrographs and base flow separation, unit hydrographs (superposition,
  S-curve, Snyder and SCS triangular synthetic unit hydrographs, IUH), reservoir routing by the modified Puls
  method, watershed management and treatments, physiographic parameters and evaluation of treatment effects.
- Fills thin parts of the bank: unit hydrograph theory (+80), infiltration indices (+19) and flood routing (+17).
- Formats per the style guide: 230 multiple-choice (including formula, statement, 7 match, 7 assertion-reason and
  2 labelled-diagram questions on our own hydrograph drawing), 10 multiple-select and 18 numerical-answer.
  Every number is computed and checked in the build script. Some worked examples in the notes have misprints (a
  catchment length, a reservoir storage value, length units); none of their numbers is used.
- Filed under the reference Soil and Water Engineering subject, so all six engineering exams get them. Three
  near-repeats of questions already in the bank were dropped. Database backed up first.

### 2026-12-26 — 3,888 questions published and 343 chapter practice tests for the 1 January release

- The draft sets waiting for the release are published (owner's go-ahead): strength of materials (BSM 142),
  livestock housing and aquacultural engineering (LV2 511), farm power and machinery (LV3 898), agro-processing
  (LV4 530), energy and biomass (LV5 429), land and water engineering (LW1 497), soil and water conservation
  structures (SCD 787) and its exam-style formats (SCF 94). A published question reaches students only inside
  an open test, so nothing shows early.
- 343 chapter practice tests built from them, filed under each exam's own syllabus chapters through the crosswalk
  (same rule as the earlier chapter tests): GATE AG 52, ICAR PG 58, BPSC AE 69, RPSC AAE 60, UPPSC AE 17,
  ICAR T-3/T-4 82, CWC AM (Technical) 5 (MCQ only). Long chapters are split into numbered tests of up to 50
  questions; small leftovers of several sets in one chapter make one "<chapter>: more practice test".
  Questions with no matching chapter in an exam (or too few for a test) are left out of that exam's tests.
- Marking as before: GATE style for the engineering exams (MCQ 1 mark, ⅓ negative; NAT and MSQ 2 marks, no
  negative), ICAR T-3/T-4 Mains style (3 marks, 1 deducted), CWC 1 mark with ¼ negative. Not free; added to each
  exam's pack.
- All scheduled with `release_at` = 1 January 2027, 10:00 IST (rule 11); checked that none is listed on the live
  site yet. The full mocks already scheduled for that release are unchanged.
- Four agro-processing drafts had lost their solutions on loading; they were restored from the source before
  publishing. Database backed up first. The builder script is private.

### 2026-12-26 — 94 soil and water conservation questions in exam-style formats (drafts for the 1 January release)

- New set SCF (94 questions, loaded as drafts, nothing published), using the same study material as SCD but in
  the formats of the commission and GATE papers: 17 match-the-list, 17 assertion–reason, 14 statement
  questions ("which is/are correct"), 10 multiple-select, 15 numerical-answer (each value checked in the
  source script), 18 formula questions written in LaTeX, and 5 labelled-diagram questions.
- The three diagrams (drop spillway, earthen embankment, bench terraces) are our own drawings, uploaded as
  question media; nothing is copied from the source figures.
- First multiple-select questions in the bank. Answer positions balanced (A 18, B 18, C 17, D 16).
- A private style guide for future question sets now records this mix of formats, so later books get them as
  well.

### 2026-12-26 — 787 soil and water conservation structures questions (drafts for the 1 January release)

- New set SCD (787 questions, loaded as drafts, nothing published), read chapter by chapter: erosion types, causes
  and effects; water erosion mechanics, gully classes and control measures; soil loss estimation (USLE and its
  factors, RUSLE, MUSLE, curve number and rational method, plots and process models); terraces and bunds
  (types, spacing, cross-sections, earthwork); vegetated waterways; gully control and temporary check dams,
  specific energy and hydraulic jump; drop, drop-inlet and chute spillways (hydrologic, hydraulic and structural
  design, ogee crests, stilling basins); wind erosion (WEQ, RWEQ, windbreaks and shelterbelts); earthen
  embankments (seepage, phreatic line, filters, failures) and farm ponds (capacity, dimensions, sealing and
  linings); remote sensing and GIS; climate and land use change and soil erosion.
- Per exam: BPSC AE 550, ICAR T3/T4 517, RPSC AE 514, UPPSC AE 448, GATE AG 414, ICAR PG 414. Answer letters
  balanced (A 196, B 197, C 197, D 197); 180 difficult, 412 moderate, 195 easy; every question has a worked
  solution and every numerical answer is checked in the build script.
- Checked against each other and against existing questions; four duplicates dropped. Database backed up first.

### 2026-12-26 — 429 energy and biomass questions (drafts for the 1 January release)

- New set LV5 (429 questions, loaded as drafts, nothing published): natural energy and energy analysis in
  agriculture, energy and environment, solar radiation and solar air heaters and dryers, photovoltaics (cells,
  modules, solar home systems, PV pumping and drives), greenhouse heat storage and control, wind energy (resource,
  siting, machine types, mechanical and wind-electric pumping), small hydro, ethanol and methanol, vegetable oils
  and biodiesel, methane fermentation, pyrolysis and gasification, solid biofuels (fuel wood, charcoal, residues,
  energy crops), green manures, and bio-oil and chemicals from biomass.
- Per exam: RPSC AE 263, ICAR T3/T4 260, BPSC AE 177, UPPSC AE 143, GATE AG 138, ICAR PG 138. Answer letters
  balanced (A 107, B 107, C 107, D 108); every question has a worked solution; numerical answers checked in the
  build script.
- Filed under each exam's own renewable-energy, farm-power, biofuel, pump, oilseed-processing, agroforestry and
  soil-fertility chapters. Checked against existing questions for near-duplicates (two reworded).
- Database backed up first.

### 2026-12-26 — 44 chapter-wise aptitude tests (open with the 1 January release)

- The 196 general-aptitude questions (GAQ4) are published and built into 11 chapter practice tests for each exam
  with an aptitude paper: GATE AG, CWC AM (Technical), RPSC AAE and UPPSC AE (44 tests). BPSC AE has no aptitude
  paper, so it gets none.
- Chapters: numbers and series (24 questions); algebra, permutations and probability (24); averages, ages and
  mixtures (15); percentages and ratio (18); profit, loss and interest (19); time and work, speed and distance
  (19); geometry and mensuration (15); data interpretation (14); blood relations, coding and operations (18);
  directions, ranking, puzzles and spatial (21); syllogisms and Venn diagrams (9). Each question is used once per
  exam.
- Filed under each exam's own aptitude chapter (GATE General Aptitude; CWC Quantitative Aptitude, Data Analysis and
  Reasoning; RPSC and UPPSC Elementary Mathematics and Logical Reasoning), with the exam's own marking (1 mark;
  GATE, RPSC and UPPSC ⅓ negative, CWC ¼), not free, added to each exam's pack.
- Scheduled with `release_at` = 1 January 2027, 10:00 IST (rule 11): nothing opens early. Database backed up
  first. The builder script is private.

### 2026-12-26 — 530 agro-processing questions (drafts for the 1 January release)

- 530 new questions (LV4) with worked solutions, in our own words and numbers, from an agro-processing handbook
  volume the owner supplied, every chapter and sub-chapter: grain quality, drying and storage; tropical root and
  tuber crops (potato, onion, cassava, yam, aroids); fruit and vegetable quality, maturity, respiration and
  ethylene; handling, impact damage and packing; cold stores and controlled atmosphere; fruit and vegetable
  processing; wine, olive oil and coffee processing; effluent treatment (winery and olive-mill effluents,
  activated sludge, filter beds, lagoons, anaerobic digestion, evaporation, reverse osmosis, composting).
- 165 fit reference subjects and so reach every exam: agricultural processing (148), dairy and food
  engineering (13), biogas (4).
- Filed under each exam's own subject as well: ICAR T3/T4 agriculture mains (117) and agricultural engineering
  mains (93, including 52 on waste management), BPSC AE paper 2 (85), CWC grain storage (43), RPSC AE processing
  (25) and renewable energy (1), home science mains (1).
- Per exam: ICAR T3/T4 376, BPSC AE 250, CWC MT Tech 208, RPSC AE 191, GATE AG 165, ICAR PG 165.
- Every numerical answer is computed and checked by the build script; tables whose units or arithmetic did not
  agree were recomputed in our own numbers or left out, as were country production statistics. Checked for
  near-duplicates against the 13,700 existing questions in the same subjects (two reworded); no brand, author or
  institution names.
- Loaded as drafts (not published); database backed up first.

### 2026-12-26 — 898 farm power and machinery questions (drafts for the 1 January release)

- 898 new questions (LV3) with worked solutions, in our own words and numbers, from a farm power and machinery
  handbook volume the owner supplied, every chapter and sub-chapter: human and animal power, engines, two-wheel
  tractors, tractors, tillage, seeders and planters, fertiliser distributors, plant protection, grain harvesting,
  forage, root crops, fruit and vegetables, tropical crops (sugarcane, cotton, groundnut, cassava), transport and
  handling, greenhouse machinery, forest machinery, standards, operations research (LP, CPM/PERT, queuing,
  simulation), mechanisation strategy and technology transfer, field machinery management and cost analysis,
  sustainable engineering and precision farming.
- 417 fit reference subjects and so reach every exam (GATE AG, ICAR PG, ICAR T3/T4, BPSC AE, RPSC AE): farm power
  (211), farm machinery (190), probability (16).
- Filed under each exam's own subject as well: BPSC AE paper 2 (169), RPSC AE farm power and machinery (120), ICAR
  T3/T4 agricultural engineering mains (86), agriculture mains (82) and general agriculture (24).
- Per exam: ICAR T3/T4 609, BPSC AE 586, RPSC AE 537, GATE AG 417, ICAR PG 417.
- Every numerical answer is computed and checked by the build script; equations the source printed illegibly or
  inconsistently were left out or replaced by our own worked numbers. Checked for near-duplicates against the
  7,650 existing questions in the same subjects (two reworded); no brand, author or institution names.
- Loaded as drafts (not published); database backed up first.

### 2026-12-26 — 511 livestock-housing and aquacultural-engineering questions (drafts for the 1 January release)

- 511 new questions (LV2) with worked solutions, in our own words and numbers, from a handbook volume the owner
  supplied on animal production and aquacultural engineering (building materials, animal environment and
  ventilation, housing for cattle, sheep, pigs and poultry, feeding and milk-cooling equipment, forage handling,
  manure management and biogas, draught animals, aquaculture systems, ponds, raceways and tanks, feeders, pumps,
  harvesting gear, monitoring, biofilters, solids removal and carbon dioxide stripping).
- Filed under each exam's own subject: ICAR T3/T4 fisheries (179), animal science (63) and agricultural engineering
  (46) mains; RPSC AE rural housing (85); BPSC AE paper 1 (20) and paper 2 (35).
- 83 fit reference subjects and so reach every exam (GATE AG, ICAR PG, ICAR T3/T4, BPSC AE, RPSC AE): pumps (21),
  animal power (20), heat transfer and refrigeration (18), psychrometry, conveying and storage (12), biogas (6),
  stress and strain (3), open-channel flow (3).
- Per exam: ICAR T3/T4 371, RPSC AE 168, BPSC AE 138, GATE AG 83, ICAR PG 83.
- Every numerical answer is computed and checked by the build script. Equations the source printed illegibly were
  left out rather than guessed.
- Loaded as drafts (not published); database backed up first.

### 2026-12-26 — 497 land and water engineering questions for all exams (drafts for the 1 January release)

- 497 new questions (LW1) with worked solutions, in our own words and numbers, from a land and water engineering
  handbook the owner supplied (land reclamation, erosion and its control, crop water requirements, soil water,
  irrigation scheduling, irrigation methods, crop water management, drainage, conveyance and water quality).
- Filed under the reference subjects so they reach every exam through the crosswalk: Irrigation and Drainage
  (369) and Soil and Water Conservation (128). Tagged GATE AG, ICAR PG, ICAR T3/T4, BPSC AE and RPSC AE; the 109 on
  hydrology, erosion and watershed topics are also tagged UPPSC AE.
- Gaps filled: irrigation water infiltration (17, none before), design and evaluation of irrigation methods
  (17, 6 before), drainage water quality and reuse (37, 3 before), irrigation scheduling (25, 10 before).
- Every numerical answer is computed and checked by the build script. Where the source printed a formula wrongly
  (soil water stress threshold, effective saturation, Horton decay sign, travelling-gun and sprinkler
  application-rate units), the questions use the correct form and the solution says so.
- Loaded as drafts (not published); database backed up first.

### 2026-12-27 — 142 strength-of-materials questions for BPSC AE (drafts for the 1 January release)

- 142 new questions (BSM) with worked solutions, in our own words and numbers, on the theory and results of a
  strength-of-materials textbook, using only the chapters that match the BPSC AE syllabus.
- Paper 1, Strength of Materials: types of loads and stresses (54: stress and strain, elastic constants,
  principal stresses, strain energy, direct and bending stresses, thin cylinders, dams); shear distribution (19:
  S.F. and B.M., shear stresses in beams); trusses and beams (39: bending stresses, perfect frames, deflection,
  propped, fixed and continuous beams). Paper 1, earth pressure: 5 (Rankine).
- Paper 2: moment of inertia (12), equilibrium of forces (3), types of welding (10: butt and fillet welds).
- Every numerical answer is computed and checked in the source script; the loader found no duplicates. Loaded as
  drafts (rule 11), so they reach students with the 1 January release. Database backed up first.

### 2026-12-27 — 196 general-aptitude questions (drafts for the 1 January release)

- 196 new questions (GAQ4) with worked solutions, in our own words and numbers, from the question types of a
  reasoning-and-aptitude study book: number system, averages, ratio, percentages, profit and loss, interest, time
  and work, speed and distance, ages, mixtures, surds and logarithms, series, permutations and probability,
  geometry, mensuration; blood relations, coding, symbol operations, directions, ranking, puzzles, calendars and
  clocks, Venn diagrams, syllogisms, cubes and dice; data interpretation from tables, bar, pie and line data.
- Every numerical answer is computed and checked in the source script; none repeats a question already in the
  bank (one clock question that did was changed).
- Filed under General Aptitude for GATE AG, CWC, BPSC AE, RPSC AAE and UPPSC AE. Loaded as drafts (rule 11): they
  reach students with the 1 January release.

### 2026-12-26 — Daily merge into main at 01:00

- Work goes on the `develop` branch during the day; nothing is merged into `main` and nothing waits for the
  GitHub checks until night.
- `deploy/nightly-merge.sh` (LaunchAgent `com.agriengg.nightly`, 01:00, installed by `deploy/install-nightly.sh`):
  one pull request `develop` -> `main`, merged when the checks pass with a confidence of 75 or more, then the site is
  deployed (database backup and migrations when there are new ones, new dependencies, website build, restarts,
  health check). A failing check leaves the pull request open and deploys nothing.
- AGENTS.md rule 1 rewritten for this.

### 2026-12-26 — Monthly release on the 1st; scheduled mocks moved onto the 1sts

- New tests open only on the 1st of each month at 10:00 IST; between releases the questions and the number of
  tests stay the same. New questions are loaded as drafts and published with that month's tests (rule 11 in
  AGENTS.md).
- `app/release.py`: `next_release()`, a report of what opens at each release and the drafts waiting, and `spread`,
  which moves scheduled full mocks onto the 1sts: 2 of each paper per release, all before the exam when its date
  is known (GATE AG: 4 on 1 Jan, 3 on 1 Feb).
- The 70 weekly-scheduled full mocks (27 Dec to 7 Feb, none attempted) moved to 1 Jan, 1 Feb, 1 Mar and 1 Apr.
- Telegram: a release with more than two new mocks is announced in one message per chat, by exam.
- Tests: `tests/test_release.py`.

### 2026-12-26 — Pack page: no price while the first-50 offer is open

- While free places are left, a pack page shows only the free offer (sign up / log in / get it free), not the
  launch price and buy button under it.

### 2026-12-26 — Free for the first 50 students; one combined Telegram poster

- The first 50 students get every paid exam pack free for 12 months (the pack's normal validity), with nothing
  to pay or type: a place is taken at login (`app/commerce/early.py`, setting `EARLY_FREE_STUDENTS`, default 50;
  0 ends it for new students). A student with a place also gets packs added later; a pack already bought is left
  as it is; admins and testers take no place. `python -m app.commerce.early backfill` gives places to students
  who signed up before the offer.
- API: `GET /early-offer` (places left, or null) and `POST /early-offer/claim` (for a session from before the
  offer).
- Website: a "100% FREE" strip at the top of the home page and a free offer banner with the places left; the
  site-wide strip and the pack pages show the free offer instead of the launch price while places are left.
- Telegram: the morning and night posts are now one combined poster for GATE AG, ICAR T-3/T-4 and BPSC AE,
  with "free for the first 50 students" and the places left; no single-exam posters. The morning caption links
  today's free GATE AG mock.
- Tests: `tests/test_early_free.py`, updated Telegram tests.

### 2026-12-26 — 149 dryland-agriculture questions and 7 ICAR T-3/T-4 practice tests

- New set `DRY` (149 questions, AI-generated source, each with a solution) written in our own words from dryland-agriculture study notes the owner supplied: dry, dryland and rainfed farming; research institutes; moisture index; drought types and IMD categories; drought escape, avoidance and tolerance; mulches and plastic mulch colours; anti-transpirants; in-situ moisture conservation; evapotranspiration, crop coefficient and ET methods; watershed sizes, structures and aquifers; traditional water harvesting of Rajasthan; watershed programmes; weather aberrations, mid-season correction and contingency cropping; PMFBY and weather-based insurance.
- Filed in the ICAR T-3/T-4 Mains (Agriculture) syllabus: Dryland agriculture and rainfed farming (97), Soil conservation and integrated watershed management (24), Water-use efficiency (14), Stress physiology: drought (14). All published.
- Doubtful points in the notes were left out rather than used (moisture availability index at 50% probability, location of NCMRWF, zing-terrace slope, kaolin concentration, LGP week limits, some crop water requirements, dryland area statistics); programme years are worded as "adopted the watershed approach" where the programme itself is older.
- Seven chapter practice tests for ICAR T-3/T-4 (14 to 30 questions, Mains marking: 3 marks, 1 deducted), published and added to the T-3/T-4 pack.
- Database backed up first (`before_dry_dryland_20261226.dump`).

### 2026-12-26 — 181 computer-awareness questions and 6 CWC practice tests

- New set `GCB` (181 questions, AI-generated source, each with a solution) written in our own words from a computer-awareness question collection the owner supplied (previous-year questions of state-level general exams). Topics: history and generations, hardware and memory, operating systems, MS Word and Excel, e-mail, internet protocols, networking, DNS, IoT, printers, digital payments, e-governance, cyber security, AI and machine learning, big data, cloud, mobile and wireless.
- Filed under Reasoning and Computer Aptitude › Computer Aptitude, tagged for CWC AM (Technical); all published.
- Checked every answer: one wrong key in the source fixed (`=MID("library",4,2)` gives "ra"); questions where two options were right were given new options; three repeated questions merged; three left out because their answers are doubtful or cannot be checked (blockchain as the "most secure" way to share patient data, the "three layers" of the National e-Governance Plan, "a packet is a physical thing on the wire").
- Six new CWC chapter practice tests (Computer Aptitude, 26 to 36 questions, 1 mark each with ¼ negative), published and added to the CWC pack.
- Database backed up first (`before_gcb_computer_20261226.dump`).

### 2026-12-26 — Branches, pull requests, checks and confidence score

- New workflow `.github/workflows/checks.yml` on every pull request to main and every merge: backend tests with coverage, website type check, website build, and a smoke test that starts the backend on a fresh SQLite database with the website and opens 27 pages and 3 API routes (`.github/scripts/smoke.sh`, `backend/tools/ci_seed_db.py`).
- `.github/scripts/confidence.py` turns the results into a confidence score out of 100 (tests 35, type check 10, build 15, smoke 20, coverage 10, size and risk of the change 10; any failure caps it at 49).
- The score is commented on the pull request; a merge into main that passes every check publishes a GitHub release (`vYYYY.MM.DD.N`) with the score and the changes. GitHub emails both.
- AGENTS.md: changes now go on a branch and into main through a pull request; merge at a score of 75 or more.

### 2026-12-26 — Syllabus and Mock tests separate on every exam

- Exam tabs are now Syllabus | Mock tests | Preparation guide (was "Syllabus & tests").
- The combined pages redirect: /exams/CODE opens /mock-tests/CODE; a paper's /exams/CODE/PAPER opens its tests; a paper set per group opens the exam's Mock tests tab.
- The Mock tests tab carries the free tests list, the "Your paper" chip and the course data for search engines; the paper's syllabus and tests pages remember the paper and offer "keep as your paper".
- Breadcrumbs stay on the tab you are on; "Back" goes to that tab's paper list.
- Sidebar exams, home page cards, footer, search, sitemap, help pages (English and Hindi) and "Your exams" now link to the separate pages.
- Fixed extra space above "Exam pattern" on syllabus pages.

### 2026-12-25 — Admin Statistics tab

- New Admin → 📈 Statistics tab (first tab), backed by `GET /api/v1/admin/stats?days=7|30|90` (admins only).
- Tiles with change versus the previous period: online now, visitors (new and returning), pages opened, logged-in students, new sign-ups, tests started and finished.
- Charts: day-by-day bars with a metric switch, visit-to-test funnel, where visitors came from (with Telegram posts), hour of day (India time), day of the week, site sections, exams, first page seen, most opened pages, phone or computer, country. Each chart has a table view.
- Staff accounts and their browsers are not counted. The page refreshes every 2 minutes.
- Telegram links now report which post brought the visitor (`utm_source` sent as `telegram:campaign`).
- Backend: `app/owner/traffic.py`, `tests/test_traffic.py`.

### 2026-12-25 — Telegram: two more groups; automatic posting back on

- New setting `TELEGRAM_GROUPS` (backend/.env): groups that get the same posts as the channel (daily quiz, 10:00 and 21:00 posters, notices, Sunday top scorers; no pinned list). Set to the two agricultural engineering groups the owner named. They receive posts once their admins add the bot; until then they are skipped.
- A chat that refuses a post (bot not added, or removed) no longer stops the others: each failure is written to the log and the rest still get the post.
- Automatic posting turned back on (`TELEGRAM_PROMO=true`) after the owner approved the posters: from 26 December, 8:00 pinned list (channel), 10:00 daily GATE AG mock poster, 21:00 rotating poster.
- 1 new backend test.

### 2026-12-25 — All-exams poster

- New `promo.all_exams_poster` / `all_exams_caption`: one tall poster (1080×1350) with GATE AG, CWC AM, ICAR T-3/T-4 and BPSC AE, each with its month or status and what is free, and a caption with a sign-up link per exam (`utm_campaign=allexams`). For sharing in other channels and groups by hand.

### 2026-12-25 — Telegram posters open sign-up; daily GATE mock poster; posting paused for approval

- Every poster link now opens the sign-up page, which goes straight to the test after signing up (or at once if already logged in): `/signup?next=/student/tests/<test>`. The poster's button reads "SIGN UP FREE · agriengg-tests.in".
- 10:00 post: a poster of today's free GATE AG mock ("FREE TODAY ONLY", open 10 AM to midnight), with the sign-up link. 21:00 post: the rotating poster, taking turns among CWC AM, ICAR T-3/T-4 and BPSC AE (GATE AG has its poster every morning).
- The daily mock card on the site tells signed-out visitors that a free account is needed, with "Sign up free and start" and "Log in" buttons that open the mock afterwards.
- Automatic posters and the pinned list are **paused** (`TELEGRAM_PROMO=false`) until the owner approves the new posters; the 8:00 daily quiz post continues.

### 2026-12-25 — Daily free GATE mock, try 10 questions, previous-year question pages, Telegram groups, pinned list, weekly top scorers

- **Free GATE AG mock every day** (`app/mocktests/daily.py`): each day one paid GATE AG full mock or previous-year paper (44 take turns) is free for every signed-in student from 10:00 to midnight India time; the next day it is another one. An attempt started before midnight can still be finished. Card "Today's free GATE AG mock" on the home page, Free tests and Mock tests (`GET /api/v1/daily-mock`); the 10:00 Telegram run announces it.
- **Try 10 questions without signing up** (`/try`, `/try/CODE`; `app/freebies.py`): ten MCQs a day from the exam's free tests, checked on the server (rate-limited), then an invitation to sign up for a full test with rank. Linked from the login page, Free tests and every question page.
- **Previous-year question pages** for search engines (`/pyq`, `/pyq/CODE/YEAR`, `/pyq/q/ID`): 2,423 questions of GATE AG, ICAR PG (Agricultural Engineering), BPSC AE and RPSC AAE, one page each with the answer and our solution where written, question-and-answer structured data, previous/next links and the way to the timed paper. All in the sitemap. Official question text kept; answers and solutions are ours.
- **Telegram groups:** any group whose admins add the bot is found by itself at each run and gets the same posts (quiz, posters, daily mock, notices); it stops when they remove the bot. `python -m app.telegram chats` lists them.
- **Pinned "Everything free" message** in the channel: posted and pinned once, then edited in place when the list of free tests changes (8:00 run).
- **Sunday 21:00: the week's top scorers** (best first attempt per student, top five, real results only, admins left out), first name and last initial only. Privacy policy updated (and how to be left out).
- Tests: 9 new backend tests; 291 pass.

### 2026-12-25 — Telegram poster updates itself when an exam is over

- Once an exam's last day has passed, its poster and caption drop the month and say "Exam over · start early for the next one" (📚 instead of ⏳). The exam stays in the rotation, so its free tests keep being shared for the next round.
- GATE AG now has its month as a date too (end of February 2027), so it switches by itself after February; CWC switches after 29 December. ICAR T-3/T-4 and BPSC AE keep "Applications closed · exam coming up" until their exam month is added to `FEATURED` in `app/promo.py`.

### 2026-12-25 — Free-test poster twice a day: 10:00 and 21:00

- The poster now goes out twice a day at 10:00 and 21:00 (new LaunchAgent `com.agriengg.promo` running `python -m app.telegram promo`), no longer with the 8:00 quiz run.
- Morning and night feature different exams, so all four exams appear every two days, each time with its next free test. Each slot posts once; a run missed while the Mac slept posts when it wakes, for the slot of that hour.
- 1 new backend test; Telegram tests 6 pass.

### 2026-12-25 — Telegram poster: month only, papers listed

- Posters and captions no longer show an exam's day or a countdown, only the month ("Exam in December 2026").
- Each poster and caption now lists what is on the site: ICAR T-3/T-4 Paper I (Prelims) and Paper II (Mains) with every subject (Agriculture, Agricultural Engineering, Animal Science, Fisheries Science, Home Science); BPSC AE Paper 1 and Paper 2 with their main subjects, plus General Hindi and chapter-wise tests; GATE and CWC their kinds of tests. Content is centred on the poster.

### 2026-12-25 — Daily free-test poster on Telegram

- New `app/promo.py`: every day at the 8:00 Telegram run the bot posts a 1080×1080 poster with a caption to the channel: one exam in turn (GATE AG, CWC AM, ICAR T-3/T-4, BPSC AE), one of its free full mocks or previous-year papers in turn, the exam's date (CWC: countdown to 29 December; GATE: February 2027; ICAR T-3/T-4 and BPSC: applications closed, exam coming up), a direct "Start free" link, and links to the other three exams' free tests. Links carry `utm_campaign=promo`, so the owner dashboard shows the visits.
- An exam drops out by itself after its exam day; dates are edited in `FEATURED` at the top of `app/promo.py`.
- Turned on with `TELEGRAM_PROMO=true` in `backend/.env` (off by default). Preview without posting: `python -m app.promo [YYYY-MM-DD]` writes the poster to `backend/data/promo/` and prints the caption.
- Pillow added to the backend requirements (draws the poster). 1 new backend test; 283 pass.

### 2026-12-25 — Testers count in the figures

- Testers are counted like students in the owner's visitor and sales figures, the daily summary and the weekly email (the site is given free to early users through this role). Only admins and the owner stay out.

### 2026-12-25 — Tester role instead of a shared testing account

- New role **tester**, next to student and admin. In Admin → Users each account now has the buttons for the other two roles (Make student / Make tester / Make admin), each with a confirmation; testers are marked in the list and can be filtered (`GET /admin/users?role=tester`).
- A tester opens every test without buying a pack (pack pages say "Admin / tester: every test is open to you") but cannot open any admin page. Testers are left out of the owner's visitor and sales figures like admins. Command line: `python -m app.auth.manage make-tester <email>`.
- **The shared testing account is removed:** its row in the accounts file, its 6 pack grants and its 1 test attempt. Its on-screen login code setting was taken out of the backend service, so no account sees its code on screen any more; everyone logs in with the code sent by email. Backups first: the accounts file, the backend service file and `before_tester_removal_20261225.dump`.
- 1 new backend test (an admin makes a student a tester: tests unlock, admin pages stay closed, back to student locks them again); 282 pass.

### 2026-12-25 — Syllabus and Mock tests as separate menu entries

- The menu's single "Exams: syllabus & tests" entry is now two: **Syllabus** (/syllabus) and **Mock tests** (/mock-tests).
- Each goes exam → paper (→ functional group) and lands straight on that paper's syllabus or its tests; an exam with one paper skips the paper step. Each page still links to the other ("Go to mock tests →", "See the syllabus →").
- /mock-tests is a real page again (exam cards with PYQ / full mock / chapter counts and price); /tests now opens it. /exams and every old address keep working.
- First-visit note, help pages (English and Hindi), home page tile and sitemap updated.

### 2026-12-25 — Project notes: ARCHITECTURE.md and AGENTS.md

- `ARCHITECTURE.md`: one page on how the site fits together (website, API, database, tunnel, scheduled jobs, roles, content flow).
- `AGENTS.md`: commands and standing rules for AI coding assistants; `CLAUDE.md` points Claude Code to it. No secrets or personal details in either.

### 2026-12-25 — Site alerts, "Your paper", Hindi help, first-visit note, /tests link, clearer answer options

- **Down alerts:** a watchdog on the server checks the website, the API and the public address every 5 minutes. On a failure it restarts the broken service once, and emails the inbox if the site is still down on the next check; it sends a "working again" email when it recovers. It also warns when free disk space is under 5 GB or when the off-site backup has failed or is more than 36 hours old (once a day).
- **Outside check:** a GitHub Actions job opens the home page and /api/health every 15 minutes, so GitHub emails the owner if the whole computer is off.
- **Off-site backup:** the nightly upload to Google Drive has been failing since 23 December because the Drive sign-in expired. Local nightly backups are fine. The Drive sign-in must be renewed (`python -m app.gdrive_auth data/google_client_secret.json`).
- **Answer options:** 14 correct options that had been cut down to a fragment ("obligate", "above the critical", "traditional") now read as complete answers, still no longer than they need to be. Backup taken first: `before_fragment_options_20261225.dump`.
- **Report a question:** already on the test and results pages (no change).
- **First visit:** new visitors see a short note: choose your exam, then your paper, then Syllabus or Tests, with links to the help page in English and Hindi. It shows once per browser.
- **Your paper:** on any paper page a logged-in student can press "Make this my paper". It is saved on their account (`PUT/DELETE /api/v1/me/home`), shown on their student page and as "Your paper" on the exam pages, on any device.
- **Hindi help:** new page /help/hi, linked from /help and in the sitemap.
- **/tests:** /tests, /test, /mock and /mocks now open the Exams page.

### 2026-12-23 — Answer keys fixed in 13 questions

- Found while checking the plain-English work: an earlier pass (2026-12-20, "options rewritten to similar lengths") moved the right answer's text into a different option but left the answer mark on the old option. 13 questions were affected: 8317, 11064, 11159, 11429, 17159, 19191, 19421, 19577, 19578, 19614, 20222, 20451, 20642.
- Each one was checked by hand against its previous version, and the mark was moved to the option that now holds the right answer. Saved as a new question version with the note "Answer key fixed". 52 test copies were refreshed; none of these questions was in a test that students have attempted.
- The other 1,229 questions from that pass, and the 204 from the "correct option shortened" pass, were checked and their keys are right.
- Backup before the fix: `before_key_fix_20261223.dump`.

### 2026-12-23 — Plain-English wording for our own questions

- Some question wording was bookish or hard to read. Rewrote our own questions in plain English. The meaning stays the same, and options, answers, numbers and formulas are not changed. Official previous-year questions are left exactly as printed.
- Pass 1: replaced hard words with simple ones in 211 questions (172 by rule, 39 by hand).
- Pass 2: turned unfinished-sentence stems ("X is used to …") into direct questions ("What is X used for?"). Long setups are split into a short statement plus the question. Questions whose options only make sense as the end of the stem's sentence were left as they were. Per subject: Professional Knowledge (warehousing and food) 2,147; Agricultural Process Engineering 1,227; Dairy and Food Engineering 927; Soil and Water Conservation 892; Renewable Energy 847; Farm Power 659; Irrigation and Drainage 659; Farm Machinery 474; Basic Agriculture 316; General Aptitude 247; Engineering Mathematics 246; Reasoning and Computer Aptitude 235; General Awareness 195; Farm Electrification and Rural Housing 117; smaller subjects (seed technology, biotechnology, strength of materials, dairy science, mechatronics, land levelling, tractors) 169.
- 9,416 questions changed in all. Each change is saved as a new question version with the note "Plain English: simpler wording, same meaning", so it can be undone. Test copies are refreshed, except in tests that students have already attempted.
- Database backup taken before the work: `before_plain_english_20261223.dump`.

### 2026-12-23 — Site check; ICAR T-3/T-4 pack renamed

- Checked 18 live pages on a computer and a phone screen: all load, old links send you to the new pages, and nothing runs off the screen on a phone.
- The single ICAR T-3/T-4 pack (all 406 tests, every group) was named "Workshop Staff (AE) complete pack", which showed on the Agriculture, Animal Science, Fisheries and Home Science Tests pages. Renamed it "ICAR T-3/T-4 complete pack" and updated its description to list every group; the link address is unchanged. Backup: `before_t3t4_pack_rename_20261223.dump`.

### 2026-12-22 — Drawings on the Syllabus and Tests tiles

- New `components/TileArt.tsx`: small inline SVG drawings (no image files) for the big tiles: Syllabus (open book with topic tree), Tests (answer sheet and pencil), Previous-year papers, Full mocks (sheet with stopwatch) and Chapter-wise tests (chapter cards and target).
- Shown on every paper hub (Syllabus / Tests) and the Tests page (PYQ / Full / Chapter-wise), and on the two branch cards of the Help page. The drawings zoom a little on hover; this is off for reduced motion.
- Help page: renamed its flow container so the old `.flow` list style no longer applies; fixed the heading gap on the help cards.
- Phones: big tiles are now one per row.

### 2026-12-22 — Help page: how to use the site
- New `/help` page ("Help: how it works" in the sidebar, the footer and on Exams). It draws the flow (exam → paper → group where there is one → Syllabus or Tests → PYQ / full mocks / chapter-wise) with a real example on every step (ICAR T-3/T-4 › Mains (Paper II) › Agriculture), each opening that page. Below it: what happens during a test (full screen, copy warning, Esc and pause, review marks, GATE calculator, Hindi switch, separately timed sections), after a test (score, rank, solutions, strong/weak subjects, saved questions), free tests and packs, and where to get help. The footer's old Syllabus / Previous papers / Mock tests links became one "Exams: syllabus & tests" link.

### 2026-12-22 — One flow for every exam: exam → paper → Syllabus or Tests
- Every exam now works the same way, under `/exams/CODE`: choose the exam, then the paper (for ICAR T-3/T-4 Mains, then the functional group), then **Syllabus** or **Tests**. Tests open previous-year papers, full-length mocks or chapter-wise tests, and chapter-wise tests are grouped by the paper's own broad topics (one subject's paper: its syllabus topics, e.g. T-3/T-4 Agriculture: Horticulture, Soil Science…; a paper of several subjects: its subjects). Steps with one choice are skipped (GATE AG, ICAR PG and CWC go straight to Syllabus / Tests).
- Papers come from the exam patterns; papers named "<paper> - <group>" are one step with a group to choose; subjects no paper covers form a "General subjects" paper (BPSC, RPSC). A test belongs to its pattern's paper, else to the papers that cover its subject (`frontend/lib/paperflow.ts`).
- Syllabus page: the exam pattern on top, then each broad topic with its detailed topics and a "Practise this topic" link to its tests; official PDFs below. PYQs are newest first and, where a year has several subject papers (ICAR PG), grouped by subject. A breadcrumb on every page; the site remembers the last paper a visitor opened ("Last time you were on …"); signed-in students see "You have taken N of M tests here".
- Old addresses (`/mock-tests/CODE…`, `/syllabus/CODE…`, `/papers/CODE`, `/mock-tests`) redirect permanently to their place in the new flow. The menu has one "Exams: syllabus & tests" entry instead of Mock tests / Previous papers / Syllabus; sitemap and site search list the new pages.
- Seen while testing (not changed): UPPSC AE Mains Paper 1 and 2 list Agricultural Engineering subjects (RJ_SWC, RJ_IDE, RJ_SURVEY, RJ_FPM, …) that are not linked to the UPPSC exam, so their syllabus pages show only General Hindi / General Studies.

### 2026-12-22 — ICAR T-3/T-4 Mains (Paper II) full-length mocks for the Field/Farm groups
- 20 Mains (Paper II) full-length mock tests added, 5 each for Field/Farm and Laboratory Technician (Agriculture), (Animal Science), (Fisheries Science) and (Home Science); Workshop Staff (AE) already had 12. Official pattern: 100 MCQs, 3 marks each, 1 deducted for a wrong answer, 2 hours. Questions come from the T-3/T-4-tagged questions on the group's Mains topics; each topic's share grows with the square root of the questions it has, so every topic appears and the largest ones (Horticulture, Agricultural Economics and Extension, Animal Diseases) do not swamp the paper. No question repeats within a group's 5 mocks. Mock 1 is free; all are in the T-3/T-4 pack. DB backup: `before_t3t4_mains_mocks_20261222.dump`.

### 2026-12-22 — ICAR T-3/T-4 Mains topic tests from ICAR PG questions
- 139 topic tests (6,069 questions) added to the four Field/Farm and Laboratory Technician Mains groups, which had none: Agriculture 61, Animal Science 38, Fisheries Science 22, Home Science 18. Each test takes the ICAR AIEEA PG previous-year questions filed on one Mains topic (up to 50 a test, numbered 1, 2, …; papers and years mixed). They use the same format as the Workshop Staff (AE) Mains tests: the group's Mains pattern, 3 marks each with 1 deducted for a wrong answer, 72 seconds a question; published, not free, in the T-3/T-4 pack. Topics with fewer than 10 questions were left out for now (Agriculture: Agricultural Engineering 4, Food Science 6; Fisheries: Ornamental Fish 4). No question appears in two T-3/T-4 tests. DB backup: `before_t3t4_mains_topic_tests_20261222.dump`.

### 2026-12-22 — ICAR AIEEA PG subject papers 2019–2024 and T-3/T-4 groups B, C, D syllabus
- ICAR T-3/T-4 Mains groups B (Animal Science), C (Fisheries) and D (Home Science) now have their chapter trees from the official T-3/T-4 syllabus (11, 15 and 6 chapters with subtopics); they were empty before.
- Horticulture papers 2019–2024 loaded as ICAR PG previous-year tests ("ICAR AIEEA PG Horticulture <year> paper": 160 questions in 2019, 120 in the other years, 760 in all). Answers and one-line explanations are our own (NTA's key not used). Each question sits on a T-3/T-4 syllabus topic and is also tagged for ICAR T-3/T-4 (2 statistics questions also for CWC).
- Judgment calls noted in the solutions: 2019 Q76 (no listed option is fully right), 2020 Q12 (misprinted spacing read as 6.5 m), 2020 Q65 (options differing only in letter case get a short description), 2022 Q58 and 2023 Q60 (two options printed the same; one changed), 2023 Q2 (options printed out of order), 2023 Q7 (no exact option; nearest taken).
- Forestry (Forestry, Agroforestry and Silviculture) papers 2019–2024 loaded the same way (760 questions; tagged ICAR T-3/T-4, and CWC for the 17 statistics, general-science and agrometeorology questions). Judgment calls noted in the solutions: 2019 Q56 (2 m × 2 m spacing: printed 25,000 shown as 2,500) and Q99 (no option right; 25% shown as 2.5%), 2021 Q24 (answer follows the quarter-girth volume), 2022 Q33 (CBD articles: option shown as 8 & 9) and Q61 (two options printed the same; one changed).
- Social Science papers 2019–2024 loaded the same way (760 questions: 160 in 2019, 120 in the other years; tagged ICAR T-3/T-4, and CWC for the 18 statistics and general-science questions). Judgment calls noted in the solutions: 2021 Q16 and Q42 (two options printed the same; one changed), 2021 Q20 and 2023 Q17, Q18 and Q41 (no exact option; nearest taken), 2023 Q75 (no option right; option 4 replaced with the correct match), 2022 Q50 (MRS read as L replacing K).
- Forestry 2024 Q3: "Statement (Il)" corrected to "Statement (II)" in the loaded question.
- Animal Sciences papers 2019–2024 loaded the same way (760 questions: 160 in 2019, 120 in the other years; tagged ICAR T-3/T-4, and CWC for the 49 statistics questions). Judgment calls noted in the solutions: 2020 Q72 (no option right; option 4 replaced with factor VIII), 2022 Q63 and 2023 Q43 (repeated or no correct option; one option changed), 2022 Q31 (options differing only by letter case got a short description so they stay distinct), 2022 Q111 (two options arguably wrong; option 4 taken), 2024 Q118 (stem read as intended), and several statistics-report questions answered from the published figures.
- OCR typos "approprinte"/"approprite" fixed in Horticulture 2020/2023 and Social Science 2020/2023 (8 questions).
- Veterinary Science papers 2019–2024 loaded the same way (760 questions: 160 in 2019, 120 in the other years; tagged ICAR T-3/T-4; no statistics questions, so no CWC tags). Judgment calls noted in the solutions: options with no correct answer or printed twice were changed (2020 Q31, 2021 Q83, 2022 Q97 and Q99, 2024 Q93); 2019 Q111 (two options fit; option 3 taken), 2019 Q99 (the stem says deficiency where excess fluoride is meant), 2019 Q157 (permanganate note), 2020 Q89 (read as the mA setting), 2023 Q97 (EVA and EHV abortion timing), 2024 Q9 and Q32 (closest option taken) and 2024 Q108 (worked calculation).
- Animal Biotechnology papers 2019–2024 loaded the same way (760 questions). Physiology, nutrition, immunology, reproduction and genetics questions (234) are tagged ICAR T-3/T-4; biochemistry, molecular biology and microbiology questions (527) sit on the Biotechnology topics and are tagged CWC. Options with no correct answer or printed twice were changed with a note (2020 Q45, 2021 Q50, 2023 Q112, 2024 Q97 and Q112); where two options fit, one was taken and the solution says so (2020 Q67, 2021 Q53 and Q75, 2022 Q50 and Q97, 2023 Q111).
- Fisheries Science papers 2019–2024 loaded the same way (760 questions), all on the T-3/T-4 Fisheries topics and tagged ICAR T-3/T-4. Six picture questions (2022 Q4 and Q7; 2023 Q1, Q6, Q11 and Q118) now show the picture cropped from the paper: the paper builder takes a `fig=` page and clip, and the sync script compares stems without the picture links so it never overwrites them. Options with no correct answer or printed twice were changed with a note (2019 Q117; 2020 Q87 and Q93; 2021 Q79, Q102, Q107 and Q114); where two options fit, one was taken and the solution says so (2019 Q119; 2022 Q109; 2023 Q59; 2024 Q29).
- Home/Community Science papers 2019–2024 loaded the same way (760 questions), each placed on the six T-3/T-4 Home Science topics (agriculture basics, food and nutrition, human development, family resource management, textiles and clothing, extension) and tagged ICAR T-3/T-4. The 2021 and 2023 papers are scans, so damaged match tables and options were rebuilt from the page images. Options printed twice or with no correct answer were changed with a note (2019 Q41 and Q155; 2020 Q120; 2021 Q100); where two options fit or an item is missing, one was taken and the solution says so (2019 Q143; 2020 Q79; 2024 Q92).
- Physical Science papers 2019–2024 loaded the same way (760 questions), placed on the soil, agrometeorology, agronomy, plant physiology, environment, plant protection and chemistry topics; 709 are tagged ICAR T-3/T-4 and 132 (chemistry, statistics and general science) CWC. The 2023 paper is a scan, so its match tables were rebuilt from the page images. Options printed twice or with no correct answer were changed with a note (2021 Q81; 2022 Q84; 2023 Q2, Q102 and Q115; 2024 Q30); where no option is exact or two fit, the closest was taken and the solution says so (2019 Q102 misprint; 2022 Q104; 2023 Q80, Q109 and Q120; 2024 Q20 and Q22).
- All ICAR PG subject papers in this batch (2019–2024) are now loaded.

### 2026-12-22 — Food processing technology question bank and chapter practice tests
- 802 new MCQs on food processing technology in 25 chapter sets (food properties, raw material preparation, size reduction, mixing, separation, fermentation, irradiation, non-thermal methods, blanching, pasteurisation, sterilisation/UHT, evaporation, extrusion, dehydration, baking, frying, dielectric/ohmic/IR heating, chilling, CA/MAP, freezing, freeze drying, coating, packaging, filling and sealing, handling and wastes). Written in our own words from user-supplied material and checked against the existing bank for near-duplicates; tagged for GATE AG, ICAR PG, BPSC AE, RPSC AAE, UPPSC AE, CWC AM (Technical) and ICAR T-3/T-4.
- 183 chapter practice tests built ("Food processing: …") and added to each exam's pack: GATE 33, ICAR PG 33, BPSC 32, RPSC 25, UPPSC 8, CWC 26, ICAR T-3/T-4 26.

- **2026-12-22 · Mock tests ask for the functional group first; "Syllabus & pattern" is one tab.**
  - Exams with a separate paper per functional group (two or more patterns named "<paper> - <group>", now ICAR T-3/T-4) first show a grid of groups on the Mock tests tab. A group shows its own Mains tests plus the common Prelims and general-subject tests; groups without Mains tests yet say so and still offer the Prelims tests. The choice is kept as `?g=<group>` through the full-mock and chapter pages and the breadcrumbs, with a "Change group" link. The pack box shows only when the group has tests of its own.
  - The public tests API (`/catalog/tests`) now gives each test's `pattern` (paper name) so tests can be matched to a group.
  - For every exam, the "Syllabus" and "Exam pattern" tabs are now one tab, "Syllabus & pattern": the pattern first, then the subjects, with a link to the full pattern and official PDF (the overview page, which now highlights this tab). Other exams keep the same tiles and flow.

- **2026-12-22 · Syllabus tab: one row for the Mains format, shorter group tiles.** With five T-3/T-4 functional groups, the syllabus tab repeated the same Mains row five times. Papers that share a name before " - " and the same questions, marks, time and marking are now one row ("Mains (Paper II)") with a line naming the groups. Subject tiles drop the " - <exam> Mains" suffix and mark each group by its branch (A, AS, FS, HS, AE). Other exams unchanged.

- **2026-12-22 · ICAR T-3/T-4: only the agriculture-related functional groups kept.** At the owner's request, the Civil, Electrical, Electronics & Instrumentation Engineering workshop-staff groups and the Library/Documentation and Information Technology groups were removed from the merged exam: their Mains patterns and empty subjects were deleted (none had tests or questions) and their search words dropped. The exam now offers Prelims plus Mains for (A) Agriculture, (B) Animal Science, (C) Fisheries Science, (D) Home/Community Science and (F) Workshop Staff (Agricultural Engineering). DB backup: `before_t3t4_trim_20261222.dump`.

- **2026-12-22 · ICAR T-3/T-4 merged into one exam with all 10 functional groups (`ICAR_T3_T4`).**
  - The official syllabus has one Prelims for everyone and a separate Mains (Paper II) for each of 10 functional groups, (A) to (J). Before this, the site had two separate exams (`ICAR_TA_AE`, `ICAR_TA_AGRI`) and the T-3/T-4 page showed only one group.
  - Now there is a single exam, `ICAR_T3_T4` (the old AE exam, renamed so its 221 tests, pack and URLs carry over). It has Prelims (Paper I) and 10 Mains (Paper II) patterns with the same format (100 MCQs, 300 marks, 2 hours, −1). The groups are Agriculture, Animal Science, Fisheries Science, Home/Community Science, Civil, Agricultural, Electrical and Electronics & Instrumentation Engineering workshop staff, Library/Documentation and Information Technology. Each group is listed as a Mains subject; the 8 groups with no study material show a note pointing to the official PDF.
  - `ICAR_TA_AGRI` is deactivated by the seed and its 1,980 question tags were copied to the merged exam. Old URLs (`/exams`, `/syllabus`, `/guides`, `/mock-tests`, `/papers` + either old code) redirect permanently to `ICAR_T3_T4`. Header, search, notice labels and exam art are updated.
  - Test titles retitled: Prelims tests are now "ICAR T-3/T-4 Prelims ..." (common to all groups); Mains tests are "... Workshop Staff (AE) ...". No tests had attempts. DB backup: `before_t3t4_merge_20261222.dump`.
  - **To do:** tests for the Agriculture group (bank ready, tests not built); questions for groups B, C and D need source books.

- **2026-12-22 · ICAR T-3/T-4 Agri: 100 more Economics and Extension questions (`TAE-Q705`–`TAE-Q804`, published; 804 in all).**
  - Written in our own words only from the agricultural extension course book the owner supplied (extension concepts and principles, pre- and post-independence programmes, community development and Panchayati Raj, IADP/IAAP/HYVP, IVLP, NATP and ATMA, watershed schemes, SFDA, IRDP, SGSY, TRYSEM, JRY, IAY, DWCRA, ICDS, micro-finance and women's credit, T and V and broad-based extension).
  - Fills most of the old KVK/NGO/SHG gap: that subtopic goes from 1 to 24 questions (self-help groups, NGOs in watersheds, ATMA and training, women's credit). Extension subtopic now 153.
  - Appended after the first 704 without changing them (stems checked against the database); 20 long answers given longer distractors. DB backup taken before the load.

- **2026-12-22 · ICAR T-3/T-4 Agri: 839 Horticulture questions (`TAH-Q001`–`TAH-Q839`, published).**
  - Written in our own words only from the horticulture course books the owner supplied (fruit crops; vegetables and flowers; protected cultivation and post-harvest technology; post-harvest management and value addition). Each fact was checked against the book text.
  - Coverage: fruits and plantation crops (158); vegetables and spices (251); flowers, floriculture and landscaping (80); protected cultivation (71); post-harvest technology and value addition (244); medicinal/aromatic plants and nutrition (35).
  - Balanced answer keys (210/210/210/209); distractors for 132 long answers lengthened so length does not give the key away. Difficulty: easy 99, moderate 514, hard 226.
  - The loader's dry run does not catch options that differ only in letter case (e.g. msms/MsMs); the publish step does, so one onion male-sterility question was reworded. DB backup taken before the load.

- **2026-12-22 · ICAR T-3/T-4 Agri: 704 Agricultural Economics and Extension questions (`TAE-Q001`–`TAE-Q704`, published).**
  - Written in our own words only from the seven course books the owner supplied (agricultural economics, farm business management, finance and co-operation, marketing, marketing management, economic analysis, rural sociology and educational psychology).
  - Coverage: farm management, production economics, finance and national income (292); marketing, price policy, co-operatives, credit, crop insurance, storage, futures, WTO and dairy marketing (335); extension, rural sociology, leadership, training and learning psychology (76); socio-economic survey / KVKs / NGOs / SHGs (1).
  - Balanced answer keys (176 each); distractors for 71 long answers rewritten so length does not give the key away. Difficulty: easy 195, moderate 375, hard 134.
  - Still no material: KVKs, NGOs, self-help groups and socio-economic survey methods. DB backup taken before the load.

- **2026-12-22 · ICAR T-3/T-4 Agri: 337 Agroforestry and Forestry questions (`TAF-Q001`–`TAF-Q337`, published).**
  - Written in our own words only from the source books the owner supplied (agroforestry FAQs and agroforestry models); no question was written without material.
  - Coverage: agroforestry systems and silviculture (105); social forestry, plantations, forest products and propagation (232) — species biology, nurseries, spacing, rotation, intercrops, felling and transit rules, bamboo, homegardens, regional models.
  - Balanced answer keys (A 84 / B 84 / C 85 / D 84); distractors rewritten so the key is not given away by length. Difficulty: easy 45, moderate 197, hard 95.
  - Still no material: forest ecology, mensuration and wildlife management; conservation of forest flora and fauna. DB backup taken before the load.

- **2026-12-22 · New exam: ICAR T-3/T-4 Field/Farm and Laboratory Technician (Agriculture), `ICAR_TA_AGRI`.**
  - **Subject `TA_AGRI_MAINS`** (Mains, Agriculture group) with the 12 syllabus chapters: Ecology, Environment and Climate Change; Agronomy, Cropping and Farming Systems; Agroforestry and Forestry; Soil Science and Water Management; Agricultural Economics and Extension; Agricultural Engineering; Genetics, Plant Breeding and Biotechnology; Seed Science and IPR; Plant Physiology and Biochemistry; Horticulture; Plant Protection; Food Science, Nutrition and Food Security. Subtopics follow the syllabus items.
  - **Exam pattern:** Prelims as for the AE group (100 questions, 60 min, 1/4 negative, shared general sections incl. `TA_GEN_AGRI`, qualifying); Mains 100 questions, 300 marks, 120 min, 1/3 negative. Notification note: 699 T-3 posts (476 Field/Farm, 223 Laboratory).
  - **Crosswalk:** Mains chapters linked to existing agriculture, plant science, biotech, entomology, food science and engineering topics, so 10,991 published questions already match. Gaps (need source books from the owner; no questions are written without material): Agroforestry (337 added; forest ecology/mensuration/wildlife and conservation still need a book), Ecology (106), Horticulture (839 added; medicinal and aromatic plants still thin), Seed and IPR (173), Economics and Extension (804 added; KVK detail and socio-economic survey methods still thin); Prelims Animal Science and Fisheries (98), Institutions and Regulation (123).
  - **Frontend:** exam label, search words, card art (green/wheat) and sidebar entry. Backup: `before_ta_agri_exam_20261222.dump`.

- **2026-12-22 · README trimmed; research papers searched every 14 days.**
  - **README:** the owner is the only developer and tester, so the README now keeps only the live site and page links, the licence note, the stack, the commands to run it locally and the scheduled jobs. Removed: Docker quick start, account and admin walkthroughs, question-bank, mock-test and payment details, the code layout, the weekly roadmap, deployment and the pre-sale checklist (these are in git history and in docs/).
  - **Research schedule:** the arXiv search in the daily 7:30 job now runs only when the last good search is 14 days old (`app/research/fetch.py` INTERVAL). It fetches up to 60 papers (was 30). "Search arXiv now" on the admin page and `python -m app.research.fetch --now` search at once. The admin page shows "every 14 days, next on …"; the missed-search warning now comes after 17 days. Next automatic search: 2027-01-05.

- **2026-12-22 · Research and development: agriculture research papers on the home page and at `/research`.**
  - **New table and data:** `research_papers` (migration 0030; backup `before_research_papers_20261222.dump`).
  - **Starting list (`app/research/curated.py`):** 27 papers, each checked against arXiv or Crossref (and the FAO site) on 2026-12-22, with authors, venue, year, link and our own one- or two-line note on why it matters. Topics:
    - farm machinery and robotics (4);
    - computer vision (5: PlantVillage, Mohanty et al., PlantDoc, DeepWeeds, GWHD);
    - vision-language and AI models (5: AgroGPT, AgroBench, AgriBench, AgEval, LLMs in smart agriculture);
    - satellite and remote sensing (5: Agriculture-Vision, Prithvi, SatMAE, BreizhCrops, PASTIS);
    - irrigation (4: FAO-56, DRLIC, IrrMap, smallholder irrigation detection);
    - soil and water conservation (3: Borrelli et al. 2017, the Pan-European erosion map, MIS-ME);
    - review (1: Kamilaris).
  - **Home page:** six papers are featured, one per topic, in a "Research and development" section of colour-coded cards. Each card shows topic, year, title, note, citation and "Reference: arXiv/DOI/fao.org ↗". "All research papers" opens `/research` (topic filter chips) in a new tab.
  - **Daily arXiv search:** `app/research/fetch.py` runs in the daily 7:30 job. It makes one arXiv API request for the newest papers whose abstract mentions agriculture (cs.CV, cs.AI, cs.RO, cs.LG, eess.IV), guesses a topic from the title and stores them as pending. The first run found 30 pending papers. Only the citation and link are kept, never abstracts.
  - **Admin → Research papers:** approve (with our note), approve as it is, hide, ★ show on the home page, edit the topic, add a paper by hand (journals, ICAR, Indian research).
  - **Navigation:** sidebar link "Research papers", search entry, sitemap. New icons: gear, eye, satellite, drop, sprout, chip, flask.
  - **Tests:** `tests/test_research.py` (2); the security list was updated. 275 passed.

- **2026-12-22 · First current-affairs review; reference links.**
  - **Review:** the owner asked us to review the first 44 headlines (approval stays on). 21 were approved, each with our own summary, a category and the real date where the article gives one:
    - 11 from ICAR: MAHARISHI fellows, the ACASA-India climate atlas, natural farming for Krishi Sakhis, AI training at RCER, aquafeed training at CIBA, CIAE's millet-soy milk plant, the Kashi Shreshth tomato, the Vitapat-1 jute variety, in-situ jute retting, kinnow at Abohar, CITH training;
    - all 6 from FAO;
    - 4 from Down To Earth: rabi sowing, WINDS, Bio-input Resource Centres, AgriStack.
  - **Hidden:** 23 items (events, sports, cleanliness drives, opinion pieces, a duplicate, a September story, a video).
  - **How the summaries were written:** the facts were read from each approved article once, and the text is in our own words. Backup: `before_news_review_20261222.dump`.
  - **Reference links:** every item on the home feed and the Current affairs page now ends with "Reference: <source> ↗", linking to the original.
  - **Fix:** the count on the selected month chip is now readable.

- **2026-12-22 · Home page: daily agriculture news feed.** A new "Daily agriculture news" section on the home page, below the exam notifications, shows the 5 newest approved current-affairs items. Each shows the date, category, headline (linking to the original in a new tab), our summary (up to 2 lines) and the source, with an "Updated daily" badge. "More news" opens `/current-affairs` in a new tab. Before anything is approved, a short placeholder is shown. New endpoint `GET /current-affairs/latest?limit=5` (public, approved items only; added to the security test's list). Files: `components/NewsFeed.tsx`, `app/page.tsx`, `lib/api.ts`, `globals.css`, `api/v1/news.py`, `tests/test_news.py`.

- **2026-12-22 · Agriculture current affairs (daily news reader, admin approval, public page).**
  - **Reader:** the daily 7:30 job (`app.notices.fetch`) now also runs `app.news.fetch`. It reads ICAR news (icar.org.in home page, story links only), the FAO newsroom and Down To Earth's agriculture section (headlines and links only), with one request per source.
  - **Storage:** new headlines go to `news_items` (migration 0029) as pending. The read state is kept in `notice_sources` as `news-<code>`.
  - **Not readable automatically:** PIB refuses automated readers (403 from its firewall; not worked around), and the Department of Agriculture's site is built with JavaScript. Items from both are added by hand.
  - **Admin → Current affairs:** shows the sources' health, Approve (with a one-line summary in our own words, a category and a date), Approve as it is, Hide, and "Add news by hand", which is shown at once.
  - **Public page `/current-affairs`:** approved items by month and day, with category, headline, our summary and a link to the original. It is in the sidebar (More), search (aliases news, current, affairs, gk) and the sitemap.
  - **Copyright:** we never store article text.
  - **First read:** 44 headlines are waiting for approval.
  - **Tests:** `tests/test_news.py`; the public endpoint was added to the security test's list. 273 passed.
  - **Backup:** `before_news_items_20261222.dump`.
  - **Next:** a monthly current-affairs quiz built from the approved items.

- **2026-12-22 · NEP 2020 questions for ICAR T-3/T-4 General Agriculture (60).** The T-3/T-4 syllabus (Paper I, General Agriculture) lists the New Education Policy 2020. We wrote 60 MCQs in our own words from the policy text, code prefix `NEP`, subject General Agriculture (ICAR T-3/T-4), chapter "Agricultural Institutions, Extension and Regulation", subtopic NEP 2020. They are tagged for ICAR_TA_AE and published. Half cover the agriculture parts: agricultural education (para 20.2-20.3, Agricultural Technology Parks, the 9% / under 1% figures), ICAR as a Professional Standard Setting Body, the NRF and ICAR funding, AI in agriculture, natural farming under Indian Knowledge Systems, and vocational education. The other half cover the core facts: 5+3+3+4, GER targets, the HECI verticals, ABC, MERU, PARAKH, 6% of GDP. Answers are spread evenly over A-D. The source file and generator are kept private. Backup: `before_nep_load_20261222.dump`. A gap list of the agriculture group's syllabus against the bank was shared with the owner; the agriculture test series is not built yet.

- **2026-12-21 · Left sidebar menu (like a chat app).** The top bar is replaced by a sidebar on the left. It holds the main links (Home, Free tests, Mock tests, Previous papers, Syllabus, Daily quiz, Test series), an Exams list (a student's own exams come first and are marked), More (guides, notifications, About, Contact), and search ("/" or Ctrl+K). The account sits at the bottom. On desktop a button collapses the sidebar to an icon rail, and the choice is remembered. On phones there is a slim top bar with a menu button that slides the sidebar in. The sidebar is hidden on the exam screen. Files: `SiteHeader.tsx`, `AuthNav.tsx` (side variant), `SiteSearch.tsx` (`openSearch()`), `Icon.tsx`, `layout.tsx`, `globals.css`.

### 2026-12-21: Top bar: menu, search and login grouped on the right

- Desktop: logo on the left; the menu links, the search button, then Log in / Sign up (or the account links) together on the right. The links' wrapper uses `display: contents` above 760 px so search sits between the menu and the account links; phones are unchanged (logo, search icon, menu button).
- Tight widths fit on one line: icons drop below 1240 px, the search button shrinks to an icon below 1360 px, smaller text below 900 px, and the logo alone (no "AgriEngg" text) at 761-840 px. Checked at 1440, 1100, 820, 768 and 390 px.

### 2026-12-21: Site search in the top bar, with aliases; About page explains what we provide

- **Search ("go to"):** a Search button in the top bar (also "/" or Ctrl+K; not on the exam screen) opens a quick-jump box. Before typing it shows recent picks, the student's own exams and the main pages (Home, Free tests, Mock tests, PYQ, Syllabus, Daily quiz, Test series, My dashboard). Arrow keys, Enter and Esc work; it fits phones.
- **What it finds:** every public and account page, and per exam (from `/search-index`, built on the server from live data, cached 10 min, about 440 entries): mock tests, PYQ, full mocks, chapter tests, each chapter-test area and chapter, syllabus and each syllabus subject (with its topics), exam pattern, guide, notifications, the pack with its price, each previous-year paper and full mock.
- **Aliases** (`frontend/lib/search.ts`): pyq / old paper / question paper, full length / grand, chapter wise / topic wise, fees / price / buy / coupon / test series, admit card / exam date / vacancy, how to prepare / strategy / books, login / sign up, result / rank / score, exams by state or other name (bihar, rajasthan, up, aieea, jrf, t3/t4, central water), subjects (swce, fmp, pfe, ide, rest, tractor, drip, dairy, gs, maths, हिंदी). One- and two-letter words match whole words only.
- **About page** rewritten: what the site is, the exams covered (live, with test counts), what we provide (8 cards with links), the test-screen features, free and paid, then the existing sections on where questions come from, how they are checked, reviews and contact. No names or credentials (open item 16 still waits for the owner's details).

### 2026-12-21: Hindi medium (item 28): language switch on the test screen; BPSC mock 1 in Hindi

- **Storage:** `questions.hindi` (migration 0028; DB backup first) holds a question's Hindi version: stem, options in the same order, optional solution. English stays the reference text. Published tests get it in their frozen copies, so translating never changes a question (safe for tests already taken).
- **Loader:** `python -m app.questions.hindi_loader file.json [--dry-run]` ({code: {stem, options, solution?}}); checks the option count and empty or repeated options; reports unknown codes.
- **Where it shows:** only in Hindi-medium exams (BPSC AE, RPSC AAE, UPPSC AE; GATE, ICAR and CWC stay English) and never in previous-year papers (official wording). The test screen has "View in English / हिन्दी" (remembered on the device; "हिन्दी (n/m प्रश्न)" when a test is partly translated), with the note that the English version is final. The review has "हिन्दी में देखें" on each question. Fully translated tests carry a "हिन्दी" tag in the lists.
- **Content:** BPSC AE Paper 1 and Paper 2 full-length mock test 1 (both free; 200 questions) translated by us (question and options; numbers, units and formulas unchanged; solutions still English). The same questions also reach 87 BPSC, 64 RPSC and 11 UPPSC chapter-test copies and some RPSC/UPPSC mocks. Translation sources kept in `private_documents/hindi_medium/`.
- Tests: 2 new (`test_hindi.py`); 272 pass.

### 2026-12-21: Scanned papers read with OCR; separate answer keys matched by question number (items 30, 31)

- **OCR (item 30):** PDF pages with no text layer are drawn at 200 dpi and read on this Mac by Apple Vision (free, offline, English and Hindi) through a small helper, `backend/tools/ocr/ocr.swift`, built to `~/agriengg-server/bin/agri-ocr` (build line in `backend/tools/ocr/README.md`). Two-column pages are put back in reading order. Every question read this way carries "Read by OCR ... check the wording, numbers and symbols". Without the helper, extraction says OCR is not available, as before. Test: a picture-only copy of 6 pages of the BPSC 2023 Paper 1 gave all 20 questions with clean wording (equations need hand fixing) in about 26 s.
- **Answer keys (item 31):** "Extract questions" takes an optional answer key: an uploaded PDF of kind "Answer key" (same exam and year listed first; scanned keys use OCR too) or the key pasted as text. `app/questions/answer_key.py` reads number-answer pairs ("1. B", "2-(c)", one cell per line), row tables ("Q.No. 1 2 3" over "Ans. B C A"), option numbers ("1 (3)" = C), several accepted options ("5 A, C") and dropped questions ("6 Deleted", "*"). Answers are matched by number: filled-in, changed (paper differs from key: key used) and dropped questions are flagged on each question and summed up in the notes.
- Tests: 4 new (OCR stubbed, two-column order, key layouts, extract with key PDF and pasted key). 270 pass.

### 2026-12-21: Home and Test series counts match Mock tests; Test series page uses the exam cards (items 29, 32)

- Pack cards now carry `open_contents` (every test of the exam open today, free ones included: the exact counts Mock tests shows) and `coming` (tests in the pack released later). Home cards and Test series cards show the open counts plus a dashed "+N coming" chip (e.g. UPPSC AE: 15 full mocks, 129 chapter, +21 coming). The pack page itself still lists everything the pack contains.
- Test series page: the plain boxes are replaced by the same exam cards as the home page and Mock tests (drawing, validity and free count, chips, price or "Active · N days left", View pack). Shared helper `frontend/lib/packchips.ts`.

### 2026-12-21: Admin › Sales: coupon Generate button no longer hidden

- The Code box did not shrink, so the "Generate" button slid under the next field. The box now shrinks, the button keeps its size, and the box matches the other fields' height (`globals.css`).

### 2026-12-21: Leftover test purchase removed (BPSC tests opened without payment)

- One student account had the BPSC AE pack from two test-checkout orders on 20 Dec, made before UPI mode was switched on; no money was received. That access is ended and the 3 test orders are marked failed with a note. The account now unlocks no paid tests. Live payments stay in UPI mode (owner approves each payment).
- DB backup taken first: `before_revoke_test_purchase_20261221.dump`.

### 2026-12-21: UPPSC AE full mocks rebuilt with the larger Hindi bank

- All 36 UPPSC AE full-length mocks (Prelims 1-12, Mains Paper 1 1-12, Mains Paper 2 1-12) rebuilt in place; none had attempts. Same ids, titles, free flags, release dates and pack places; patterns, marks and time unchanged.
- New GHN- Hindi questions weighted 3x within the Hindi group, so Prelims and Mains Paper 1 mocks now carry 19-23 General Hindi questions each, 15-21 of them from GHN. Mains Paper 2 has no Hindi section and was simply reshuffled. No question repeats across the 12 mocks of any paper.
- DB backup taken first: `before_uppsc_mocks_20261221.dump`.

### 2026-12-21: General Hindi for UPPSC AE and RPSC AAE: 690 questions and 66 chapter tests

- Five Hindi grammar MCQ books (`books/hindi`, about 1,240 scanned pages, not committed) read with on-device OCR (Apple Vision, Hindi); about 6,800 of their questions sorted by topic to see which words and facts exams ask. New set **GHN-** (690 MCQs, our own wording, options and explanations in Hindi; nothing copied from the books, every answer checked against standard grammar): sandhi 112, samaas 90, synonyms 118, opposites 81, one-word substitutes 76, idioms and proverbs 73, letters, sounds and spelling 70, multiple-meaning words 60, prefixes and suffixes 55, ras/alankaar/chhand 35, fill-in-the-blank 30.
- Checks built into the set: wrong options never also right (sandhi splits that give the same word, e.g. "महा + ओषधि"; samaas kinds that overlap, e.g. कर्मधारय/बहुव्रीहि, are never offered together; synonym groups without two-meaning words like हरि, कर, सोम, चपला; opposite-word and idiom meanings kept apart by meaning family); words with two accepted spellings left out; 37 questions skipped because the bank already asked them (GHI, BHIN).
- **66 chapter tests** "सामान्य हिंदी: <topic> n (UPPSC AE / RPSC AAE)", 33 per exam, 19–35 questions, ⅓ negative marking, published and added to both packs. On the site they sit under Chapter-wise tests › Hindi, grouped by topic. General Hindi in the bank: 818 questions (was 128).
- DB backup before the load: `before_ghn_hindi_20261221.dump`. Bank: 23,729 published questions. Expert review: open item 89.

### 2026-12-21: Exam pages as tiles, each opening its own page

- Syllabus of an exam: the pattern, then a square tile for each subject (marks share, topic count, technical and general apart). Each subject has its own page `/syllabus/<EXAM>/<subject>` with numbered topics, "Practise with chapter tests", and previous/next subject.
- Mock tests of an exam: the pack box, then three big tiles (Previous-year papers, Full-length mocks, Chapter-wise tests) with real counts and a Free badge. Each opens its own page: `/mock-tests/<EXAM>/pyq`, `/full`, `/chapter`. Chapter-wise shows a tile per area (Farm machinery, Irrigation, … and GS, Hindi, English apart); each area opens `/mock-tests/<EXAM>/chapter/<area>` with its chapters and tests.
- Breadcrumbs on every sub-page (All exams › GATE AG mock tests › Chapter-wise tests › Farm machinery) and previous/next links at the bottom; a smaller banner on sub-pages. Two columns of tiles on phones. The new pages are in the sitemap (127 addresses).

### 2026-12-21: Stronger Google titles and descriptions on each exam's pages

- Mock tests: "GATE AG mock tests 2027: online test series with solutions", with the real counts of full mocks, chapter tests and papers in the description. Papers: "… previous year question papers (years) with solutions". Syllabus: "… syllabus 2027: chapter-wise topics and exam pattern", naming the subjects. Each has its canonical address. The year in titles is the coming exam year (this year until February, then next year).

### 2026-12-21: Weekly email to students

- `app/weekly.py`, every Sunday at 9:00 (LaunchAgent `com.agriengg.weekly`, log `~/agriengg-server/logs/weekly.log`). To each student with a verified email: the tests opened this week in their exams (the exams they picked, or else the exams of the tests they took), up to 4 weak chapters from their results of the last 60 days (only results that are out), exam notifications approved this week, and the daily quiz link. A student with nothing new gets nothing; never two in six days; 2 seconds between emails.
- Every email has "Stop these weekly emails" (page `/unsubscribe`, signed link, no login) and a one-click unsubscribe header for Gmail. Table `email_prefs` (migration 0027).
- No exam countdown: the site has no exam dates yet (notifications only).
- Preview without sending: `python -m app.weekly --print`; a sample to one account: `python -m app.weekly --to ADDRESS`.

### 2026-12-21: Public exam-notification pages and preparation guides

- **Notifications:** `/notices` lists every approved exam notification (also past ones), with exam filter chips. Each one has its own page `/notices/<id>-<title-words>` (Google can index it, NewsArticle data), a button to the official notice, links to that exam's tests and syllabus, and more notifications of the same exam. Pending and hidden notices give "not found". The home page and the Telegram posts link to these pages. New public API: `GET /notices/all?exam=`, `GET /notices/{id}`.
- **Preparation guides:** `/guides` and `/guides/<EXAM>` ("GATE AG syllabus, exam pattern and preparation guide"), built from the real pattern, syllabus and the tests on the site: pattern table, marks share, subjects with topics, a five-step plan linking the PYQs, chapter tests and mocks, the pack, and common questions (FAQ data for Google). No invented dates or facts; every guide tells students to confirm with the official notification. A "Preparation guide" tab in each exam's header.
- Both are in the sitemap and the footer.

### 2026-12-21: Each exam has its own pages

- Clicking an exam card on Mock tests, Previous papers or Syllabus now opens that exam's own page instead of expanding below the cards:
  - /mock-tests/GATE_AG: the pack box, PYQ, full mocks and chapter tests;
  - /papers/GATE_AG: the pack box and the papers, newest first;
  - /syllabus/GATE_AG: the pattern and the subjects with their topics.
- Every exam page opens with a banner (the exam's drawing and name), a "← All exams" link and tabs: Mock tests · Previous papers · Syllabus · Exam pattern. The exam pattern page (/exams/GATE_AG) has the same banner and tabs.
- Old links with ?exam=GATE_AG redirect to the new pages. The home page cards link to them directly. They are in the sitemap for Google.
- Syllabus search still shows every matching exam on the list page, each with an "Open →" button.
- Pages load in 0.15-0.3 s; switching tabs takes 0.14-0.3 s in a browser.

### 2026-12-21: Coupons for one student; Telegram bot

- **Coupons for one student:**
  - Admin → Sales → Discount coupons has a new field, "Only for this student (email or mobile)". Anyone else who types the code is told "This coupon is not for your account". The student must have signed up first. The coupon list shows "only <student>".
  - A **Generate** button makes a hard-to-guess code, e.g. RAVI-7KQ2MX, without look-alike characters.
  - Database migration 0026 (`coupons.user_id`); backup before_coupon_student_20261221.dump.
- **Telegram bot** (`app/telegram.py`): posts to the site's Telegram channel and to groups whose admins add the bot (never to individuals):
  - every morning at 8:00: one of the day's quiz questions as a Telegram quiz poll (tap an answer, see whether it is right, with a short explanation), plus a link to the full 5-question quiz;
  - newly approved exam notices, with the official link;
  - full mocks that opened on their release date.
  - Each item is posted once (state in data/telegram_state.json). Questions with formulas, tables or pictures are not sent as polls. Links carry `utm_source=telegram`, so the admin page shows the visitors Telegram brings.
  - Commands: `python -m app.telegram chats` lists the chats the bot is in; `python -m app.telegram test` sends a test message.
  - Off until `TELEGRAM_BOT_TOKEN` and `TELEGRAM_CHATS` are set in backend/.env (open item 87).
- Tests: 4 new (263 pass).

### 2026-12-21: Faster pages

- The public test list (used by the home, Mock tests, Previous papers and exam pages) took about 1.5 s to build on every visit. It is now kept in memory and rebuilt only when something it shows changes: a test added, published, edited, released on its date, or put in a pack; questions or marks changed; an exam switched on or off. That check takes a few milliseconds.
- The Mock tests page no longer sends every exam's tests up front. It sends only the open exam's, and fetches another exam's when its card is clicked ("Loading…" on the card meanwhile).

| Page or call | Before | After |
|---|---|---|
| Test list | 1.5 s | 0.14 s |
| Home | 1.6 s | 0.2 s |
| Mock tests | 1.56 s, 1.27 MB | 0.3 s, 37 KB |
| Previous papers | 1.4 s | 0.23 s |
| Exam pages | 1.4 s | 0.21 s |

- In a real browser, opening an exam card takes about 0.3 s, and going from one section to another 0.03-0.3 s.

### 2026-12-21: Picture cards on Previous papers, Syllabus and the home page

- The exam cards from Mock tests (own drawing and colours per exam) are now also used on:
  - **Previous papers:** chips for the number of papers, the years covered and free papers, plus the pack price. Clicking a card opens its papers.
  - **Syllabus:** chips for subjects, topics and exam papers; no price, since the syllabus is free. Clicking a card opens the pattern and subjects. While searching, every matching exam's syllabus is shown open, one under the other.
  - **Home page, "Choose your exam":** the same drawing and name, linking to the exam's mock tests, with chips for what the pack holds, links to Syllabus, Papers and Mock tests, and the pack price.
- The old row-style exam list component was removed (no page uses it now).
- Note: home cards count everything in the pack, including mocks scheduled to open weekly (e.g. GATE AG mocks 6-12 open from 27 Dec to 7 Feb). The Mock tests page counts only tests already open.

### 2026-12-21: Mock tests page shows exams as picture cards

- The exam list on Mock tests is now a grid of cards, one per exam. Each card has:
  - its own drawing and colours (our own artwork, not exam logos): tractor for GATE AG, wheat for ICAR PG, warehouse and silo for CWC, gear and wrench for ICAR T-3/T-4, canal for BPSC, sun and dunes for RPSC, water drop for UPPSC;
  - the exam's short and full name;
  - counts of PYQ papers, full mocks and chapter tests;
  - the pack price (launch offer shown as ₹1,999 struck through, ₹999), or "Unlocked" for students who own the pack.
- Clicking a card opens that exam's tests in a panel under its group (pack box, PYQ, full mocks, chapter tests) and puts ?exam= in the link; clicking again, or Close, shuts it. A student's own exams still come first, with their main exam open.
- Phones get two cards per row.
- Previous papers and Syllabus pages keep the list layout.

### 2026-12-21: Pack price shown once per exam, not on every test

- Mock tests and exam pages: locked tests now show a plain "Unlock" button instead of "Unlock · ₹1,999" on every row.
- Each exam's section now opens with one pack box:
  - It shows the pack name, what it holds (PYQ, full mocks, chapter tests), 1 year access, and the price with the launch offer (₹1,999 struck through, ₹999).
  - It has an "Unlock all" button to the pack page.
  - Students who already own the pack see "unlocked · valid until …" with an Extend button instead.

### 2026-12-21: Pay by UPI on the pack pages; test-payment button closed

- The live site was still in development payment mode, so a logged-in student could press "Simulate payment (dev)" and unlock a pack without paying. That mode is now off on the live site.
- New payment mode `PAYMENTS_PROVIDER=upi` (UPI_ID and UPI_NAME are kept in backend/.env, not in the repo). Each paid pack page now shows a "Pay by UPI" box to logged-in students:
  - a QR code with the price already filled in (launch offer or coupon applied);
  - the UPI ID with a Copy button, and an "Open UPI app" button on phones;
  - a form for the 12-digit UPI reference number (UTR) and mobile number.
- Sending that form unlocks nothing by itself. It files a message under Admin → Messages (and emails it to the site inbox) with the pack, amount, reference number and the student's email. The owner checks the bank app, then gives access in Admin → Sales → Student access (the days box now defaults to 365).
- A 100% coupon still unlocks a pack straight away, so a single-use 100% coupon can also be sent after a UPI payment.
- Online checkout is refused in UPI mode. A student can send at most 5 payment messages a day.
- Terms, refund and privacy pages now cover UPI payments (UPI refunds go back to the same UPI account).
- Tests: 3 new (259 pass).

### 2026-12-21: 87 fishery questions, 4 chapter tests and ICAR T-3/T-4 mocks reshuffled

- 87 new fishery science questions (FS01-FS04, published, our own wording and numbers), tagged for ICAR T-3/T-4 (AE) under General Agriculture › Animal Science and Fisheries:
  - FS01 fish biology and cultured fishes (26): body plan, scales, age reading, Indian major and exotic carps, air-breathing and cold-water fishes, migration.
  - FS02 induced breeding and fish seed (17, 1 numerical): hypophysation, hormone doses, hapas and hatcheries, seed stages, hybrids.
  - FS03 pond management, crafts, gears and aquarium (30, 4 numerical): pond poisons and liming, manuring, weeds, plankton, water quality, stocking and feeding, integrated farming, boats, nets and knots, aquarium fishes.
  - FS04 Indian fisheries and fish preservation (14): production, schemes, research institutes, marine and cold-water fisheries, spoilage.
- One question that repeated a fact already in the bank (salting of fish) was left out. No question has a much longer correct option than its wrong ones.
- Animal Science and Fisheries now has 98 questions (was 11).
- 4 fishery chapter practice tests for ICAR T-3/T-4 (AE), published and in the exam's pack (3 marks each, 1 deducted for a wrong answer).
- ICAR T-3/T-4 (AE) Prelims and Mains full mocks 1-12 rebuilt with a new shuffle (none had attempts); 0 repeats between mocks. The 12 Prelims mocks now carry 72 fishery questions (about 6 each). The Mains paper is engineering only, so it has none.
- DB backups taken: before_fishery_20261221.dump and before_icar_ta_reshuffle_fish_20261221.dump.
- Open item 85: expert review of the fishery questions.

### 2026-12-21: ICAR T-3/T-4 Prelims mocks rebuilt and 32 General Agriculture chapter tests

- ICAR T-3/T-4 (AE) Prelims (Paper I) full mocks 1-12 rebuilt with a new shuffle (none had attempts). Sections unchanged (Quantitative Aptitude, General English, General Agriculture and General Knowledge, 25 questions each; 60 min); no question repeats between the 12 mocks. They now include 36 of the new crop, seed, marketing and post-harvest questions. Correction to the previous entry: full mocks choose questions by syllabus, not by exam tag, so the General Agriculture section was already being filled; the tags matter for chapter tests and question lists.
- 32 General Agriculture chapter practice tests for ICAR T-3/T-4 (AE) from the 1,288 tagged questions (published, in the exam's pack; 3 marks each, 1 deducted for a wrong answer): Principles of Crop Production 7, Soil Science 6, Plant Breeding 3, Seed Science and Technology 3, Crop Protection 3, Agrometeorology 2, Horticulture 2, Agriculture Extension 2, and one each for Environmental Science, Post-harvest Care, Grain Protection and Distribution and Economic Scenario.
- DB backup taken before the mock rebuild: before_icar_ta_prelims_rebuild_20261221.dump.

### 2026-12-21: 1,289 existing agriculture questions opened to ICAR T-3/T-4 (AE)

- The ICAR T-3/T-4 General Agriculture paper had almost no questions tagged for it: the bank's agriculture questions (mostly official ICAR PG previous-year questions) were tagged for CWC only. 1,289 published questions are now also tagged for ICAR T-3/T-4 (AE): all Basic Agriculture chapters (634), Soil Science, Agrometeorology and Environmental Science (400), and Plant Breeding and Seed Science (255). Previous-year questions keep their original paper and year; the tag only makes them available to ICAR T-3/T-4 tests.
- Not tagged: Biotechnology, Genetics, Plant Physiology, Biochemistry and Nematology, which the ICAR T-3/T-4 syllabus does not cover.
- Questions now available per General Agriculture chapter: crops and crop protection 1,363, plant breeding and seed 378, farm machinery, post-harvest and agri-business 329, soil testing 294, institutions and extension 63, agri-business and price policy 58. Animal Science and Fisheries is still thin (11).
- No tests changed. New ICAR T-3/T-4 full mocks and chapter tests can now draw on these questions.
- DB backup taken before tagging: before_icar_ta_agri_tags_20261221.dump.

### 2026-12-21: 502 questions from ten agriculture, surveying and computer course notes, and 58 chapter practice tests

- 502 new questions on the topics of ten course notes (kept private, not in the repo), written in our own words; no text, worked examples or answers were copied, and numerical questions use our own numbers. Only national-level facts are used (no state-specific variety lists).
  - Surveying and levelling, SV01-SV04 (91): chain and tape corrections, compass bearings and local attraction, plane tabling, levelling and its corrections, contouring, areas and volumes, theodolite traversing, simple curves. Tagged for GATE AG, ICAR PG, BPSC, RPSC, UPPSC and ICAR T-3/T-4 (AE).
  - Computer applications, CA01-CA03: hardware, memory, booting, viruses, DOS and Windows, MS Word, Excel and Access, internet and e-mail, flowcharts and number systems (60). Tagged for CWC AM (Technical), UPPSC AE and ICAR T-3/T-4 (AE).
  - Seed technology SD01-SD03 (62), kharif crops KH01-KH04 and rabi crops RB01-RB04 (108), practical crop production PC01-PC02 (19, including fertiliser, seed-rate and plant-population calculations), fruit and vegetable post-harvest PV01-PV03 (41), marketing, trade and prices MK01-MK03 (45), plant biotechnology BT01-BT03 (47), agricultural heritage and indigenous livestock IA01-IA02 (29). Tagged for CWC AM (Technical) and ICAR T-3/T-4 (AE).
- These are the first questions tagged for the ICAR T-3/T-4 General Agriculture paper's crop, seed, livestock and agri-business chapters.
- Every question has an explanation. Options balanced (0 flagged). 66 dropped because the same fact is already in the bank.
- 58 chapter practice tests (published, in each exam's pack): ICAR T-3/T-4 28, CWC 9 (computers, biotechnology, fruit and vegetable post-harvest; MCQ only), RPSC 6, GATE, ICAR PG and BPSC 4 each, UPPSC 3. Crop, seed, marketing and heritage sets have no matching CWC chapter, so they are not in CWC tests; surveying has no UPPSC chapter in the syllabus map.
- DB backup taken before loading: before_f6_books_20261221.dump.
- Open item 84: expert review.

### 2026-12-21: Food packaging, agricultural microbiology and C programming questions, and 51 chapter practice tests

- 259 new questions on the topics of three course notes (kept private, not in the repo), written in our own words; no text, worked examples or answers were copied.
  - Food packaging, FP01-FP05 (102; 2 numerical-answer): shelf life and spoilage, aseptic, modified-atmosphere, active and intelligent packaging, paper, glass, plastics and metals, cans, moulding and packaging machines, barrier properties and WVTR, package testing, printing, labelling and recycling codes. Tagged for all seven engineering exams.
  - Agricultural microbiology, AM01-AM03 (64; 3 numerical-answer on generations and generation time): history, cell structure and staining, growth and metabolism, microbial genetics, nitrogen, sulphur and phosphorus cycles, biofertilisers, mycorrhiza, biogas, biopesticides and silage. Tagged for CWC AM (Technical) and ICAR T-3/T-4 (AE).
  - C programming and data structures, CP01-CP04 (93; 3 numerical-answer): data types, operators, loops, switch, functions, recursion, storage classes, arrays, strings, pointers, structures and unions, stacks, queues, linked lists, searching and sorting. 51 of them show a short C program (formatted as code) and ask for its output; each output was found by compiling and running the program. Two programs whose output depends on the compiler's order of evaluation were rewritten so the answer is fixed. Tagged for CWC AM (Technical), UPPSC AE (ICT chapter) and ICAR T-3/T-4 (AE).
- Options balanced (0 flagged). 14 dropped because the same fact is already in the bank (for example the definition of aseptic packaging, the can double seam, the Gram-positive cell wall and biogas composition).
- 51 chapter practice tests (published, in each exam's pack): CWC 12 (MCQ only, 1 mark, ¼ negative), ICAR T-3/T-4 10, UPPSC 9, GATE, ICAR PG, BPSC and RPSC 5 each. C programming tests sit under UPPSC "Information and Communication Technologies" and ICAR T-3/T-4 "Electric Motors, Instruments, Computers and Power Distribution"; the soil microbiology set sits under ICAR T-3/T-4 "Agro-ecosystems, Crops and Crop Protection". The cell-biology and growth sets (AM01-AM02) have no matching ICAR T-3/T-4 chapter, so they are in CWC tests only.
- DB backup taken before loading: before_cwc3_books_20261221.dump.
- Open item 83: expert review.

### 2026-12-21: Engineering mathematics questions EM01-EM08 and 28 chapter practice tests

- 262 new Engineering Mathematics questions (250 MCQ, 12 numerical-answer), the subject that had the fewest questions (about 170 before). Chapters and question types follow a GATE all-branch mathematics question compilation (kept private, not in the repo), but every question, number and solution is our own; the source's questions and worked solutions were not copied. Numerical answers are computed in the source script, and matrices are written in LaTeX, as in the previous-year papers:
  - EM01 (33): determinants and their properties, inverse, special matrices (symmetric, skew-symmetric, idempotent, involutory, orthogonal) and rank;
  - EM02 (31): consistency of linear systems, Cramer's rule, Gauss elimination and LU, eigenvalues and eigenvectors, diagonalisation, Cayley-Hamilton;
  - EM03 (38): limits, continuity and differentiability, Rolle's and mean value theorems, convergence of series, Taylor-Maclaurin and Fourier series;
  - EM04 (42): definite and improper integrals, gamma function, double and triple integrals, partial derivatives, Euler's theorem, total derivative and error estimates, maxima-minima;
  - EM05 (29): gradient, directional derivative, divergence, curl, potentials, line and flux integrals, Green's, Gauss's and Stokes' theorems;
  - EM06 (29): first-order ODEs (linear, exact, Bernoulli, homogeneous), Newton's law of cooling, higher-order ODEs and particular integrals, classifying PDEs;
  - EM07 (31): Laplace transforms and inverses, initial and final value theorems, Newton-Raphson, bisection, trapezoidal and Simpson's rules, Euler and Runge-Kutta;
  - EM08 (29): mean, median, mode and SD, probability and Bayes' theorem, random variables, binomial, Poisson and normal distributions, regression and correlation.
- Options balanced while writing; 3 dropped because the same question is already in the bank.
- Tagged for GATE AG, ICAR PG and ICAR T-3/T-4 (AE). 28 chapter practice tests built (published, in each exam's pack): GATE 10, ICAR PG 10, ICAR T-3/T-4 8. The new questions will also appear in full mocks built from now on.
- DB backup taken before loading: before_engg_math_20261221.dump.
- Open item 82: expert review.

### 2026-12-21: CWC full mock tests 2-15 reshuffled with the new agriculture questions

- CWC AM (Technical) full mock tests 2-15 were rebuilt from the current bank with a fresh shuffle, so the CWC questions added since the last rebuild (unit operations UO, post-harvest PQ, storage pests and structures CWPD8/D9/F9/A9; 823 MCQs, none of which were in any full mock) now appear in them.
- Those questions are given extra weight in the draw (2.5 times as likely within their syllabus group), so each mock has 7-16 of them (about 10 on average) in its 60 Professional/Subject Knowledge questions. The spread over syllabus chapters and the other four sections follow the pattern as before.
- Same pattern as before: 200 questions, 200 marks, 150 min, ¼ negative marking, section times unchanged; no question repeats between the 15 mocks. Titles, links, free flag (mock 1) and pack places are unchanged.
- Full mock test 1 has student attempts, so it was kept exactly as it was; the others avoid its questions.
- DB backup before the rebuild: before_cwc_mock_reshuffle_20261221.dump.

### 2026-12-21: Unit operations questions UO01-UO11 (formulas, SI units, standard values) and 79 chapter practice tests

- 294 new questions (281 MCQ, 13 numerical-answer) on the unit operations of agricultural processing, written in our own words and with our own numbers from the topics of a unit operations textbook (kept private, not in the repo; the scanned book was read with on-device text recognition only). They are built for variety: formula identification, SI units and dimensions, unit conversions, standard values and worked numericals whose answers are computed in the source script:
  - UO01 (37): grain size, sphericity, density and porosity, terminal velocity and drag, friction, Rankine and Janssen bin pressures, orifice flow, rheology and electrical properties;
  - UO02 (24): thermal conductivity, diffusivity and specific heat of grain, the line-heat-source probe, conduction through walls and pipes, convection, radiation and dimensionless numbers;
  - UO03 (28): thermodynamics, Carnot COP, tonne of refrigeration, the vapour-compression cycle, fan laws and efficiency, pitot and manometer readings, and temperature and pressure instruments;
  - UO04 (30): screen open area and mesh, screen effectiveness by mass balance, separators matched to seed properties, cyclones, Stokes' law, centrifuges, fluidisation, filtration and membranes;
  - UO05 (25): wet- and dry-basis moisture, water removed in drying, Henderson's EMC equation, humidity ratio, RH, enthalpy, specific volume and psychrometric processes;
  - UO06 (28): drying periods, thin-layer models, drying-time calculations, heat utilisation factor, dryer COP and effective heat efficiency, air and fuel needed, dryer types, aeration and moisture migration;
  - UO07 (30): Rittinger, Kick and Bond laws worked on the same case, fineness modulus and average size, specific surface, mill types, hammer tip speed, ball mill critical speed and roll nip angle;
  - UO08 (20): paddy make-up, hulling efficiency, degree of milling, shellers, parboiling, bran and husk, pulse and wheat milling, maize wet milling and oil recovery;
  - UO09 (21): belt capacity and lifting power, belt tension ratio, bucket elevator discharge speed and capacity, screw conveyor capacity, pneumatic, chute and chain conveyors;
  - UO10 (22): pasteurisation, D, z and F values and lethal rate, LMTD, evaporator mass balance, steam use and area, freezing (Plank) and extrusion, biogas and producer gas;
  - UO11 (29): unit conversions (kcal, kWh, hp, Btu, kgf/cm², atm, poise, stokes, °F), dimensions, Reynolds number, pipe velocity, bin capacity and storage practice.
- Options were balanced while writing (the correct answer is never the obviously longest). 59 questions were dropped because the same fact is already in the bank; 9 questions that matched an existing question were changed instead (new numbers, or the sphere in place of the slab).
- Tagged for GATE AG, ICAR PG, BPSC AE, RPSC AAE, UPPSC AE, CWC AM (Technical) and ICAR T-3/T-4 (AE). 79 chapter practice tests built (published, in each exam's pack): GATE 17, ICAR PG 17, BPSC 15, RPSC 11, UPPSC 2, CWC 11 (MCQ only), ICAR T-3/T-4 11. Questions that fit no chapter of an exam's syllabus were left out of that exam's tests.
- DB backup taken before loading: before_uo_book_20261221.dump.
- Open item 81: expert review.

### 2026-12-21: CWC storage pests and structures: questions CWPD8, CWPD9, CWPF9, CWPA9 and 6 chapter practice tests

- 175 more CWC professional-knowledge questions (all MCQ), from the stored-grain, vertebrate-pest and storage-structure chapters of a crop and storage pests course material (kept private, not in the repo), in our own words:
  - CWPD8 (54): stored grain insects and mites: internal and external feeders, rice weevil, lesser grain borer, flour beetles, khapra beetle, pulse beetles, Angoumois grain moth, the storage moths, grain mite, with family, signs, damaging stage and habits;
  - CWPD9 (62): rodents (species, habits, damage, acute and anticoagulant baits, burrow fumigation, rat-proofing), pest birds and their non-lethal control, and pest-management terms (ETL, EIL, key, occasional and secondary pests, host range, IPM, biological control);
  - CWPF9 (29): hygiene before storage, gangways, the three conditions that drive infestation, heat, airtight and modified-atmosphere control, traps, store disinfestation sprays and grain protectants;
  - CWPA9 (30): bag versus bulk storage, traditional and improved structures (Pusa bin, CAP, metal bins), godowns and silos, and farm silos for silage.
- The material's field-crop pest chapters (about 270 pages) were not used, as they are outside the CWC syllabus. Banned chemicals in the material (EDB, EDCT, lindane), bird poisons and the institute's brand names were left out.
- Options were balanced while writing; 7 questions dropped because the same fact is already in the bank.
- Tagged for CWC AM (Technical). 6 chapter practice tests built (published, in the CWC pack): 2 on stored grain insects, 2 on rodents, birds and pest terms, 1 on protecting stored grain and 1 on storage structures.
- DB backup taken before loading: before_cwc_storage_pests_20261221.dump.
- Open item 80: expert review.

### 2026-12-21: Post-harvest second round: questions PQ01-PQ10 (all MCQ, for CWC too) and 67 chapter practice tests

- 367 more post-harvest questions, all MCQ so they also work in CWC tests. They come from the same course material as PH01-PH11 (kept private, not in the repo), written in our own words, and cover details the first round left out:
  - maturity signs by crop (shape, TSS, juice and oil content, days from fruit set, starch test); harvesting rules and harvesters; pre-harvest effects of weather, nutrients and growth regulators;
  - why produce deteriorates; precooling, curing, degreening, disinfestation and waxing values; ripening and the chemicals that speed it up or slow it down;
  - traditional and modern stores (pits, clamps, windbreaks, cool chambers, night ventilation, ULO, CA conditions for mango, papaya and pineapple);
  - packaging types and their drawbacks, active packaging and cushioning;
  - preservation principles and preservatives; the processing unit; canning steps, can types and spoilage, discolouration;
  - drying, conditioning and freezing methods; juice clarification and pasteurisation; pickles, sauces, ketchup, preserves and permitted colours.
- Left out on purpose: dated statistics, company and brand names, and figures in the material that are wrong (for example an "iron powder CO₂ scavenger", a peeling temperature of 40 °C and a KMS dose that is ten times too small).
- Options were balanced while writing: no correct option is much longer than the wrong ones.
- 79 questions dropped because the same fact is already in the bank, mostly in PH01-PH11.
- Tagged for GATE AG, ICAR PG, BPSC AE, RPSC AAE, CWC AM (Technical) and ICAR T-3/T-4 (AE).
- 67 chapter practice tests built (published, in each exam's pack): 12 each for GATE, ICAR PG, BPSC, CWC and ICAR T-3/T-4, and 7 for RPSC (the chapters its syllabus covers). CWC's syllabus names its own chapters, so for CWC the sets are filed under Process Engineering & Storage, Food Chemistry (quality and deterioration) and Food Engineering & Preservation.
- DB backup taken before loading: before_pq_book_20261221.dump.
- Open item 79: expert review.

### 2026-12-21: Second renewable energy book: questions RN01-RN08 and 41 chapter practice tests

- 349 more renewable energy questions (277 MCQ, 72 NAT) from a second course material (kept private, not in the repo), in our own words and numbers. It overlaps a lot with the first one (RE01-RE15), so these sets cover mainly what was new:
  - solar radiation and sun angles, heat transfer, flat-plate and concentrating collectors, solar air heaters;
  - passive and active space heating, solar cookers, water heater systems, solar stills, absorption cooling, solar ponds;
  - band-gap physics for PV; Savonius and Darrieus rotors;
  - biogas waste measures (BOD, COD, solids), digester modes and the Pragati and Janata designs; gasifier operating parameters and briquetting machines;
  - oil extraction and refining for biodiesel, and the steps of ethanol production.
- Left out on purpose: dated statistics, brand names, and figures in the material that are wrong or out of date (solar constant 1353 W/m², collector efficiency said to rise with temperature, most methane said to come from propionic acid).
- Options were balanced while writing: no correct option is much longer than the wrong ones.
- 14 questions dropped because the same fact or the same sum is already in the bank, including the RE sets loaded earlier today.
- Tagged for GATE AG, ICAR PG, BPSC AE, RPSC AAE, UPPSC AE and ICAR T-3/T-4 (AE). Not for CWC.
- 41 chapter practice tests built (published, in each exam's pack): 8 each for ICAR PG, BPSC, RPSC, UPPSC and ICAR T-3/T-4, and 1 for GATE (oil, biodiesel and ethanol, the part its syllabus covers).
- DB backup taken before loading: before_reen_book_20261221.dump.
- Open item 78: expert review.

### 2026-12-21: Renewable energy questions (RE01-RE15) and 97 chapter practice tests

- 673 new questions written from a renewable energy course material (kept private, not in the repo), in our own words and with our own numbers: biomass characterisation, briquetting, combustion, gasification, pyrolysis, biogas, biodiesel, bioethanol, solar PV and PV pumping, solar driers and water heaters, small hydro and pumped storage, wind energy, and energy conservation in agriculture. 543 MCQ and 130 NAT.
- Left out on purpose: dated statistics and prices in the material, and a few figures in it that are wrong (wood gas composition, India's land area, the collector size for a 100 L water heater, downwind rotors said to be preferred for large turbines).
- Options were balanced while writing: no correct option is much longer than the wrong ones.
- 14 questions were dropped because the same fact or the same sum is already in the bank; similar questions with other numbers were kept.
- Tagged for GATE AG, ICAR PG, BPSC AE, RPSC AAE, UPPSC AE and ICAR T-3/T-4 (AE). Not for CWC.
- 97 chapter practice tests built (published, in each exam's pack): ICAR PG 20, ICAR T-3/T-4 19, BPSC 18, RPSC 18, UPPSC 18, GATE 4. GATE gets only the energy sources and biofuel tests, because its syllabus covers solar, wind and biomass only as farm power sources. Hydro and ocean energy fall only under ICAR PG, the only one of these syllabi that names them. When a set is split into two tests, the numericals are shared between both parts.
- DB backup taken before loading: before_ren_book_20261221.dump.
- Open item 77: expert review.

### 2026-12-20: Tests of each exam in three parts, chapter-wise tests grouped by area

- Every exam's tests now show in three parts, in this order: Previous-year papers (PYQ), Full-length mock tests, Chapter-wise tests. Used on the Mock tests page (each exam's drop-down), on each exam's own page (new "All tests" section) and in the student area (tabs: Previous-year papers, Full-length mocks, Chapter-wise tests; the old "Subject tests" and "Topic tests" tabs are one tab now, and an old ?type=subject_wise link opens it).
- Chapter-wise tests are grouped by area, the same for every exam:
  - Agricultural Engineering: Farm machinery and power; Irrigation and drainage; Soil and water conservation and watershed management; Renewable energy and electrification; Food processing and dairy engineering (extra group asked for: processing, dairy, food, grain storage, CWC professional paper); Basic engineering and science (workshop, fluid and soil mechanics, strength of materials, thermodynamics, machine design, surveying, engineering maths, general agriculture).
  - General Studies, Hindi and English: Science; Polity and economy; Geography; History and culture; Current affairs; State GK; Maths, reasoning and aptitude; Hindi; English; Mixed GS practice (practice tests that cover all of GS).
  - Inside an area, tests are listed by chapter; repeated test names get "· test 1", "· test 2".
- The area is worked out from each test's subject and topic names (frontend/lib/testgroups.ts). Checked against all 915 chapter tests: none fall into "Other chapters". A new subject or topic with an unusual name may need a word added there.
- Backend: the student test list now also returns each test's subject and topic.
- Not checked in a browser: the logged-in student tests page (type check and 256 backend tests pass).
- Files: frontend/lib/testgroups.ts (new), frontend/components/ExamTests.tsx (new), frontend/app/mock-tests/page.tsx, frontend/app/exams/[code]/page.tsx, frontend/app/student/tests/page.tsx, frontend/app/student/page.tsx, frontend/lib/tests.ts, frontend/app/globals.css, backend/app/api/v1/student_tests.py, backend/app/schemas/mocktests.py.

### 2026-12-20: Brand name shortened to "AgriEngg"

- The logo text in the top bar and footer now reads "AgriEngg" (was "AgriEngg Mock Tests"). Page titles, the copyright line and search-engine text are unchanged.
- Files: frontend/components/SiteHeader.tsx, SiteFooter.tsx.

### 2026-12-20: Home page and top bar refresh

- Top bar: a slim green launch-offer strip above the menu (price, places left, "Get it" link). It shows only while offer places are left, and is hidden on test, admin and pack pages. The menu links have small icons (on wide screens), rounded hover highlights and a highlighted current page. On the home page the bar stays at the top while scrolling, with a soft shadow.
- Hero: soft green dotted background, and a row of exam badges (GATE AG, ICAR PG, CWC, ICAR T-3/T-4, BPSC, RPSC, UPPSC) linking to each exam.
- Exams listed once: the pack list inside the offer box is removed. Each card under "Choose your exam" now shows its category tag, what the pack contains (only counts above zero, so no more "0 PYQ papers"), the price, and a "View pack" link.
- Less empty space above the footer.
- Files: frontend/components/OfferStrip.tsx (new), SiteHeader.tsx, OfferBanner.tsx, frontend/app/layout.tsx, page.tsx, globals.css.

### 2026-12-20: Smaller footer

- The footer no longer fills the screen at the bottom of a page. The contact form is folded behind a "Send us a message" button (it opens in place), the Explore links sit in two columns, and the padding and text size are smaller.
- Fix: the opened form first showed as a large white box (the site-wide style for collapsible sections gave it a white card background, hiding the white labels). The footer form now keeps the dark background.
- Files: frontend/components/SiteFooter.tsx, frontend/app/globals.css.

### 2026-12-20: Long-answer clean-up finished (1,239 questions)

- All 1,239 of our own MCQs whose correct option was much longer than the wrong ones now have four options of similar
  length (the answer is at most 1.6× the longest wrong option). The correct option stays in the same place; where its
  wording changed, the solution starts with "Answer: new wording (old wording)". Each edit is recorded as a question
  revision, and frozen copies in tests nobody has attempted were refreshed. Tests with attempts were left as they were.
- Sets covered: CW (CWC AM papers), PH, RA, SB, OF, F1–F5, GA, SW, WR, GC, BH. Official previous-year questions were
  not touched (the 30 still flagged by the automatic check are all official papers).
- The edits are in the database only. Reloading one of these sets from its source file would bring the old options
  back, so do not reload them without first copying the new options into the source.
- Database backup taken before the work started.

### 2026-12-20: Weekly mock schedule, UPPSC Mains mocks, backup restore test, option clean-up, daily post

- New full mocks 6–12 of every paper open one a week, Sundays 10:00 IST, from 27 Dec 2026 to 7 Feb 2027 (students
  see "Opens <date>" in the pack; mocks 1–5 stay open). A test published with a later opening time is now announced
  by phone notification when it opens (`app.push.queue_opened`, run before each send; test added).
- UPPSC AE Mains Papers 1 and 2: patterns set from the 2024 Main Examination syllabus (25 General Hindi or General
  Studies + 100 Agricultural Engineering I or II questions, 375 marks, 150 min); 12 full mocks each, mock 1 free,
  6–12 on the weekly schedule, no repeats between mocks. Open item 76: check the split.
- Backup restore test: last night's encrypted copy was downloaded from Google Drive, decrypted, restored into a
  separate database and compared with the live one (same data as at 03:00); the test database and files were removed.
- Automatic check of all 20,071 published questions: every MCQ has one answer, no blank or repeated options, every
  NAT has a valid range; the only repeats are 5 official questions asked in two exams. 204 of our own MCQs whose
  correct option gave the answer away by its length were shortened (explanation moved to the solution, revision
  recorded, frozen copies refreshed in unattempted tests). Open items 72 (the rest) and 73 (GATE solutions).
- Admin → Daily post: today's free quiz as ready-to-copy morning (question) and evening (answer) posts for a
  Telegram or WhatsApp channel, both linking back to the site.
- DB backups: `before_uppsc_mains_20261220.dump`, `before_option_trim_20261220.dump`.
- Open items 74 (Hindi medium) and 75 (move to a rented server).

### 2026-12-20: Full-length mock tests rebuilt from the current bank; 12 per paper

- Every paper's full-length mocks were rebuilt from the whole current bank (20,071 published questions, including
  the question sets added since the mocks were first made), on the official pattern of each paper (questions, marks,
  time, marking, subject weightage, theory/numerical share).
- At least 12 per paper: GATE AG 12, ICAR PG 12, BPSC AE Paper 1 12 and Paper 2 12, RPSC AAE 12, UPPSC AE Prelims 12,
  CWC AM (Technical) 15, ICAR TA (AE) Prelims 12 and Mains 12. 56 new tests; mock 1 of each paper stays free, the
  new ones are in the exam's pack.
- No question repeats between the mocks of one paper (checked for every test).
- Existing tests keep their titles, links, free flag and pack place; only their questions changed (54 tests).
  CWC full mock test 1 already has student attempts, so it was kept exactly as it was, and the other CWC mocks
  avoid its questions.
- UPPSC AE Mains Papers 1 and 2 still have no full mocks: their Agricultural Engineering syllabus is not yet in
  the pattern.
- DB backup before the rebuild: `before_full_mock_rebuild_20261220.dump`.

### 2026-12-20: 521 post-harvest fruit and vegetable questions and 77 chapter practice sets

- Source: a post-harvest management of fruits and vegetables course material in `books/f5` (123 pages; read locally,
  not committed). Every question is in our own words, with our own numbers and solutions. Where the material is out
  of date or wrong, the questions follow current practice: ripening with calcium carbide is stated as prohibited,
  specific gravity uses weight in air ÷ (weight in air − weight in water), iron powder is an oxygen (not CO₂)
  scavenger, and SO₂ doses are worked from KMS ≈ 57.6 % SO₂.
- Codes and counts: PH01 importance, losses and value addition 24, PH02 maturity and maturity indices (incl. degree-days
  and specific gravity) 51, PH03 harvesting and pre-harvest factors 41, PH04 respiration, transpiration, ethylene,
  mechanical damage and ripening 53, PH05 precooling, curing, de-greening, washing, grading, disinfestation, waxing,
  palletisation, transport and irradiation 49, PH06 traditional stores, zero energy cool chamber, cold, CA and
  hypobaric storage 41, PH07 packages, cushioning, active and modified atmosphere packaging 41, PH08 principles and
  methods of preservation, preservatives and factory layout 45, PH09 canning, cans, spoilage and discolouration 57,
  PH10 drying, dehydration and freezing 33, PH11 juices, squash, RTS, jam and jelly, pickles, ketchup, preserves,
  candied fruit and food colours 86: **521 published**.
- Filed under Agricultural Processing (processing of fruits and vegetables, value addition, storage, packaging,
  drying) and Dairy and Food Engineering (preservation, freezing, sterilisation). Tagged for GATE AG, ICAR PG,
  BPSC AE, RPSC AAE, CWC AM (Technical) and ICAR TA (AE).
- Repeat check against the bank (19,550 questions): 86 written questions were left out because the bank already
  tests the same fact or the same kind of numerical; the loader flagged no further repeats.
- 77 chapter practice sets in each exam's pack: GATE AG 16, ICAR PG 16, BPSC AE 17, ICAR TA 15 (3 marks each, −1),
  RPSC AAE 7 and CWC AM (Technical) 6 (MCQs only, ¼ negative); questions with no matching RPSC or CWC chapter are
  left out of those exams' sets.
- DB backup before loading: `before_ph_book_20261220.dump`.
- Open item 71: expert review.

### 2026-12-20: 421 on-farm irrigation and drainage questions and 76 chapter practice sets

- Source: an on-farm irrigation and drainage course material in `books/f5` (118 pages, 16 lectures; read locally,
  not committed). Every question is in our own words, with our own numbers; numerical answers are computed in the
  (private) source scripts, not copied from the material's worked examples.
- Codes and counts: OF01 irrigation basics, project classes and groundwater resources 42, OF02 duty, delta and base
  period 23, OF03 measurement of irrigation water 22, OF04 evapotranspiration (Blaney-Criddle, Thornthwaite, Penman,
  Penman-Monteith, pan) 35, OF05 crop water requirement and scheduling 26, OF06 irrigation efficiencies 23, OF07 border,
  check basin and furrow irrigation (incl. Israelsen's equation) 76, OF08 waterlogging and salinity 34, OF09 surface
  drainage, Manning's formula, drainage coefficient and Cypress Creek formula 41, OF10 auger-hole and inverse
  auger-hole tests 18, OF11 subsurface (tile) drainage, Hooghoudt spacing, pipes, loads and envelopes 81:
  **421 published**.
- Filed under Irrigation and Drainage Engineering (drainage, conveyance and application, soil-water-plant,
  groundwater) and Soil and Water Conservation Engineering (stream-flow measurement, open-channel flow). Tagged for
  GATE AG, ICAR PG, BPSC AE, RPSC AAE and ICAR TA (AE).
- Repeat check against the bank (19,129 questions): 45 written questions were left out because the bank already
  tests the same fact or the same kind of numerical; the loader flagged no further repeats.
- 76 chapter practice sets in each exam's pack: GATE AG 17, ICAR PG 17, BPSC AE 15, ICAR TA 14 (3 marks each, −1),
  RPSC AAE 13 (29 questions fit no RPSC chapter set).
- DB backup before loading: `before_ofi_book_20261220.dump`.
- Open item 70: expert review.

### 2026-12-20: 500 soil and water conservation questions and 85 chapter practice sets

- Source: a soil and water conservation field-manual source book in `books/f5` (209 pages; read locally, not committed).
  Every question is written in our own words, with our own numbers and solutions; no source wording, names or
  worked examples copied (two worked examples in the source had arithmetic slips; ours use correct values).
- Codes and counts: SB01 watershed concepts 56, SB02 maps, toposheets and delineation 27, SB03 soil properties and
  erosion 48, SB04 groundwater, rainfall and runoff 62, SB05 land capability 33, SB06 levelling, compass and minor
  instruments 76, SB07 conservation structures (trenches, bunds, checks, gabions, earthen dams, farm ponds) 153,
  SB08 estimating and costing 32, SB09 measurement book and labour 15: **500 published**.
- Filed under Soil and Water Conservation Engineering (watershed management, erosion, hydrology, surveying and
  levelling, soil mechanics) and Irrigation and Drainage (groundwater, soil-water-plant). Tagged for GATE AG,
  ICAR PG, BPSC AE, RPSC AAE and ICAR TA (AE).
- Repeat check against the bank (word overlap ≥ 0.8): 8 repeats dropped before loading; 2 more flagged by the
  loader were archived (SB01-Q019, SB04-Q025) and replaced by new questions appended at the end of those chapters.
- 85 chapter practice sets added to each exam's pack: BPSC AE 19, GATE AG 18, ICAR PG 18, ICAR TA 14, RPSC AAE 16
  (ICAR TA sets use 3 marks each, −1, as in its Mains paper).
- DB backup before loading: `before_swc_book_20261220.dump`.
- Open item 69: expert review.

### 2026-12-20: Question difficulty from students' answers, topper comparison, GATE number pad, About and sample report, reviews, phone notifications

- **Difficulty (easy / medium / hard) measured from attempts.** Each question gets a score from first attempts:
  wrong share among those who answered (weight 0.5), skipped share among those who opened it (0.2), and time
  against the time the paper allows per question (0.3, capped at twice). Under 0.35 is easy, 0.60 and above
  is hard. Needs 8 students; until then the writer's level is used. Updated after every first attempt
  (new table question_stats; `python -m app.mocktests.difficulty` recomputes everything).
- **Test builder:** optional easy / medium / hard percentages (must add up to 100). Any shortfall in a level is
  filled from the others, with a warning. A pattern can carry a default `difficulty_mix` in its blueprint.
- **Results page:**
  - A level badge on each question (marked * while it is the writer's estimate).
  - A marks table by difficulty.
  - The topper's answer, result and time on each question, next to yours (shown once 10 students have taken the test).
  - "You are the topper" when that is so.
  - A "Questions where you spent too long" table: your time over 1.5 times the average, or over 3 times your
    own usual time when there are too few students.
  - Filters by level and "Took too long".
- **GATE number pad** for numerical-answer questions: Backspace, 0–9, decimal point, minus, Clear All. In GATE
  tests the box takes the keypad only (as in the real exam); other exams also allow typing.
- **/about** (how questions are written, checked and corrected; no invented names or credentials) and
  **/sample-result** (a clearly labelled example report with made-up numbers). Both are linked from the footer,
  the home page and the sitemap.
- **Student reviews:**
  - One per student, after at least one finished test: 1–5 stars and 20–600 characters.
  - Shown on the home page ("What students say", first name and initial only) after an admin approves it in
    Admin › Reviews. Editing sends it back for checking.
  - The section stays hidden until there is a real review.
- **Phone / browser notifications (Web Push):**
  - A "Notify me" button on the home page and the student dashboard.
  - Messages go out when a full-length mock or previous-year paper is published (not chapter tests or demos,
    not before its release time), and when an official notice is approved for the first time.
  - Messages are held 10 minutes, so tests published together go out as one ("5 new tests for GATE AG").
  - Logged-in students hear only about their own exams' tests.
  - Sent every 15 minutes by `python -m app.push.send` (LaunchAgent com.agriengg.push).
  - The service worker (v2) shows the notification and opens the page.
  - Keys come from `python -m app.push.keys`; the private key stays in backend/data/.
- Migration 0025 (question_stats, reviews, push_subscriptions, push_outbox); new dependency pywebpush.
- Rate limits: 10 push requests and 5 review saves per 10 minutes per address.
- 5 new backend tests; 255 pass.

- **2026-12-20 — Site look refreshed: drawn icons instead of emoji, flat surfaces, a test-screen preview instead of clip art.** A logo mark matching the app icon in the header and footer; one line-icon set (new icons: megaphone, mail, phone, message, pin, smartphone, calculator, pause, timer, alert, tag, award, menu, close, arrow) replacing the emoji on public and student pages (header menu, home hero and offer, notices, daily quiz, pack pages, locked tests, demo banner, test screen pause/calculator/section timer, Esc warning, leaderboard medals, footer contacts, Install app). The home illustration (tractor, sun) is now a drawn preview of the real test screen with a result card; the offer section is a plain card with the price in its own panel (its clip art was removed); no coloured strips on card edges and no tinted gradients; buttons, cards and shadows made consistent. Also fixed: the daily quiz card stacked vertically (an older `a.card` rule won), quiz option letters sat below the text, and an empty answer chip showed as a dash. Admin pages keep their emoji labels.

- **2026-12-20 — New exam: ICAR Technical Assistant (T-3/T-4), Workshop Staff (Agricultural Engineering), with 32 tests.** Seeded from the ASRB notification and ICAR syllabus (open item 67): two patterns (Prelims Paper I, qualifying, 1/4 negative; Mains Paper II, 300 marks, 1/3 negative), two new subjects (General Agriculture with the 4 official units; the 7 Mains units with their syllabus lines), crosswalk links from every syllabus line to the GATE/ICAR topics (AGRI_SCI and PLANT_SCI became reference subjects for General Agriculture), the official syllabus and notification PDFs under /syllabus/, the exam label and site descriptions on the frontend. Built 5 Prelims and 5 Mains full-length mocks, 14 Mains unit tests and 8 Prelims section tests, all published, mock 1 of each paper free, and a ₹1999 complete pack (the launch coupon applies). DB backup taken before seeding.

- **2026-12-20 — 700 refrigeration and air-conditioning questions and 58 chapter tests.** From a refrigeration textbook in `books/f5` (open item 66): 100 questions each for 7 chapters (codes RA01, RA02, RA03, RA04, RA08, RA13, RA22; 491 MCQ and 209 NAT), written in our own words with our own numbers and explanations, checked for repeats against the bank (14 dropped and replaced). Tagged under Dairy and Food Engineering › Preservation of Food (refrigeration and freezing) and, for chapter 1, under Farm Power › thermodynamic principles. 58 published chapter practice sets (2 per chapter per exam). DB backup taken before the load.

- **2026-12-20 — 608 questions from a farm power and machinery guide book; 5 partial GATE year tests and 66 chapter tests.** From `books/f5` (open item 65): 67 GATE AG questions of 2006–2011 and 2013 in the official wording with our own answers, and 541 questions re-written in our own words across the book's 10 chapters, including new-number numericals. Repeats of the bank were dropped. DB backup `before_f5ss_20261220.dump` taken first; loaded with `set_loader --publish`. Bank: 17,929 published questions.

- **2026-12-20 — GATE AG previous-year questions 1988–2005: 600 questions and 17 year-wise tests.** From the solved-paper book in `books/f5` (open item 64): official wording, our own answers and solutions (the book's key was wrong in several places), descriptive questions split into numerical parts, and ambiguous or incomplete items skipped. Loaded with `set_loader --publish` (source previous year, GATE AG, year and question number; bank now 17,324 questions) after a database backup (`before_gate_old_20261220.dump`). One "GATE AG <year> previous-year paper" test per year (1988–1992, 1994–2005), published and added to the GATE AG complete pack. 11 of the questions also appear, reused, in ICAR PG, BPSC or RPSC papers already in the bank; they are kept as separate previous-year questions of each exam.

- **2026-12-19 — 865 practice questions from books/f4 and 150 chapter tests.** New sets written in our own words from the material in `books/f4` (open item 63): the fact-list review book chapter by chapter (hydrology and erosion, irrigation, canals, drainage and groundwater, wells and land development, farm power and machinery, processing, renewable energy, farm structures), the ANGRAU papers, the spraying notes and problems, the GATE numericals (new numbers) and aptitude questions in the styles of a CSAT practice test. Every stem was checked against the 15,856 questions already in the bank and against the other new sets; repeats of the same fact or the same numerical template were dropped. Codes `F4xx-`, source AI-generated, all with worked solutions; the published bank is now 16,721 questions. 150 chapter practice tests were built from them for GATE AG (34), ICAR PG (36), BPSC AE (33), RPSC AAE (41), UPPSC AE (4) and CWC AM (2, aptitude only), filed under each exam's own chapters, published (not free) and added to each exam's pack. Database backup taken first (`before_f4_20261219_2255.dump`). The question files and scripts stay private in `paper/` (not in the repository).

- **2026-12-19 — Daily quiz has its own page.** The questions moved off the home page to **/daily-quiz** (also in the header menu and the sitemap); the home page shows a small "Today's quiz" card with the visitor's score and streak. The quiz page keeps the last 7 days' quizzes (chips: Today, Yesterday, dates, with ✓ score once done); `GET /api/v1/daily-quiz?date=` and `GET /api/v1/daily-quiz/days` (public), answers accepted for those days. The streak counts only today's quiz. Tests: 250 pass.

- **2026-12-19 — Daily quiz, saved questions, admin daily summary email, cleaner home and exam pages.** (1) **Today's quiz** on the home page (`components/DailyQuiz.tsx`, public `GET /api/v1/daily-quiz` and `POST /api/v1/daily-quiz/answers`, rate-limited 20 a minute): five previous-year MCQs a day, the same for everyone, changing at midnight India time (`app/practice.py`). Only published PYQ MCQs of GATE AG, ICAR PG (Agricultural Engineering papers only), BPSC AE, RPSC AAE, UPPSC AE and CWC with a written solution and no images (1,110 today); previous-year tests are free, so nothing paid is given away. No login; answers are checked on the server; the score and a day streak are kept in the visitor's browser. (2) **Saved questions:** a ☆ Save button on every question of a result's review (only after the answers are released), a "★ Saved" filter there, and **My saved questions** (`/student/saved`, dashboard tile): try each question again, then show the answer and solution; filter by subject; remove. Table `saved_questions` (migration 0024) holds the frozen test copy the student saw. (3) **Admin daily summary email** (`app/summary.py`, LaunchAgent `com.agriengg.summary`, 8:00, to OWNER_EMAILS): last 24 hours' new students, logins, visitors, purchases and revenue, tests started and finished, new reports and messages, plus what is waiting (open reports, unanswered messages, notifications to approve) with links. `python -m app.summary --print` shows it without sending. New setting `SITE_URL` (default https://agriengg-tests.in) for links in emails; question-report emails used the CORS address before and linked to localhost. (4) Home page: the row of exam names under the heading is removed (the "Choose your exam" cards below list them) and exam cards no longer show paper and test counts. Exam pages: a subject with no official topic list is shown plainly instead of a drop-down saying "No topic list in the official syllabus". Tests: 250 pass.

- **2026-12-19 — Stay logged in, OTP emails less likely in spam, notices box always shown, README.** (1) Logins now last 30 days (`SESSION_DAYS` default 30, was 7) and `GET /me` renews a login older than a day, so students who keep visiting are not asked to log in again after closing the tab; the renewed cookie does not carry the email-code mark, so the owner's tracking pages still need a fresh code every 12 hours. The header shows "Log in" only when the server says the user is not logged in (a network error is retried), and `/login` and `/signup` go straight on when already logged in. (2) The OTP email now has a sender name, Date, Message-ID and Auto-Submitted headers, and a matching plain-text and HTML part with no links or images; the code screen tells users to look in Spam/Promotions and press "Report not spam". (3) The "Latest exam notifications" box is always on the home page ("No new notifications right now" when none are approved). (4) README: live-site link and page links at the top, local addresses removed, notices and login length documented. Tests: 247 pass.

- **2026-12-19 — Exam notifications from official websites, after admin approval.** A daily job (LaunchAgent `com.agriengg.notices`, 7:30, `python -m app.notices.fetch`) reads the BPSC home page notices and the GATE website news ticker (one request per site, own user agent), keeps new links as *pending* in `exam_notices` (migration 0023; `notice_sources` holds each site's last read, links found and errors) and marks the ones about agriculture or engineering posts. Nothing reaches visitors until an admin approves it in the new **Admin → Notifications** page (`/admin/notices`): tabs for waiting, shown and hidden, an agriculture-only filter, Approve / Hide / Edit (title, exam, show until), "Read the websites now", warnings when a site fails, has not been read for 3 days or shows no links, and a form to add a notice by hand (shown at once) for sites that cannot be read. The home page shows up to 8 approved, unexpired notices under "Latest exam notifications" (public `GET /api/v1/notices`; nothing is shown when there are none). Tests: `backend/tests/test_notices.py`.

- **2026-12-19 — Less noise for students.** (1) "Provisional: being checked against the official notification" on exam patterns is now shown to admins only (new `components/AdminOnly.tsx`, also used by the home-page counts). (2) Results page: rank, percentile, the "Compared with other students" box, the score chart, the leaderboard and the per-question "average time / % got it right" appear only once at least 10 students have taken the test; before that the rank card says it will be shown then. (3) Wording: "(estimated)" and "first to take it" removed from the percentile.

- **2026-12-19 — Home page counts for admins only.** The four counts under the home page hero (exams covered, previous-year papers, solved PYQs, mock and practice tests) are now shown only to a signed-in admin (`components/AdminStats.tsx`), with a note "Visible to admins only". Visitors and students no longer see them.

- **2026-12-19 — Pause limit, leaderboard, weak-topic practice, report emails, install as an app, search-engine pages.**
  - **Pause limit:** a test can be paused 2 times (migration 0022, `attempts.pause_count`). The Pause button shows the pauses left and is disabled when none are left; the Esc warning then offers only "Back to the test". The paused screen shows the pauses left. Test: `test_a_test_can_be_paused_only_twice`.
  - **Leaderboard** on the results page: the top 10 first attempts (ties: less time first), names shortened to first name and initial ("Ravi K."), the student's own row marked (and added if outside the top 10). Rank and percentile were already there.
  - **Practise your weak topics** on the results page: the 3 weakest topics of the attempt (below 50 % of their marks, with at least one question missed), each with up to 3 chapter or subject tests of the same exam that ask most about that topic (and whether the student already took them).
  - **Question reports by email:** the "Report a mistake" button already existed in the test and the solutions; now each report also emails the site inbox (test, question number and code, reason, comment, link to Admin → Reports). Best effort: the report is saved even if the email fails.
  - **Install as an app (PWA):** web app manifest, app icons (`app/icon.png`, `app/apple-icon.png`, `public/icons/`), and a service worker (`public/sw.js`) that caches only built static files and icons, never pages or the API; offline, pages show `offline.html`. An "Install app" button appears where the browser offers installation (Chrome, Edge, Android), hidden during a test.
  - **Search engines:** `robots.txt` (keeps out /student, /admin, /api, login pages), `sitemap.xml` (main pages, every exam page and every pack), a site-wide title template, description, keywords and Open Graph tags; each exam page has its own title and description, structured data (schema.org Course), and a new "Start practising" box with the exam's free tests and its pack; pack pages get their own title and description. Next step for the owner: open item 60 (Search Console).
  - **BPSC General Hindi full test 1 is free** (a sample before buying, like mock 1 of the other exams).
  - **Hindi review sheet** for an expert (item 59), kept private.
  - Backend tests: 243 passed; frontend type-check and production build pass.

- **2026-12-19 — BPSC General Hindi: 1,500 questions and 15 full tests.** New set **BHIN-** (1,500 MCQs, AI-generated, explanations in Hindi), built on the BPSC General Hindi paper (sample paper 2023: 100 questions in seven parts). Source material: the idiom list and word lists of a school Hindi grammar book (read with on-device OCR, kept private in `paper/`). The questions, sentences and distractors are our own. Seven new topics in BPSC's General Hindi subject, in paper order: वाक्य शुद्धि (300), वाक्य में अशुद्ध अंश (300, about a quarter with "कोई त्रुटि नहीं"), शब्दार्थ (150, words in our own sentences and in old public-domain verse lines), वाक्यांश के लिए एक शब्द (150), तत्सम-तद्भव (150), मुहावरे (300), शुद्ध वर्तनी (150). Each sentence-correction item has two error points, and its options cover every right/wrong combination, so the answer cannot be guessed from the options. Script checks: four different options, no near-synonym distractors (idioms and one-word answers grouped by meaning), and misspellings that are not real words. **15 full tests** "BPSC General Hindi (सामान्य हिन्दी) full test 1–15": 100 questions each in the paper's order (20/20/10/10/10/20/10), 1 mark each, no negative marking, 2 hours, no question repeated across the 15 tests, and no test showing the same sentence in both sentence types. Kind: subject test (BR_HINDI), published and added to the BPSC AE pack (now 70 tests). Crosswalk: BR_HINDI is now a reference subject, and the UPPSC/RPSC General Hindi topics for idioms, one-word substitution, spelling and synonyms link to it, so UPPSC tests can draw these questions too. Expert review: open item 59. DB backup before the load: `db-before-bpsc-hindi-20261219.dump`. Backend tests: 242 passed.

- **2026-12-19 — Pause and resume a test; Esc warning; GATE calculator.** Pressing Esc during a test (which also leaves full screen) now shows a warning with two choices: back to the test, or pause it. A ⏸ Pause button is also in the exam header. Pausing saves the answers and stops the clock on the server (`attempts.paused_at`, `paused_seconds`, migration 0021): while paused nothing can be saved (423), the section clocks of separately timed tests stand still, and the attempt never expires or is auto-submitted. Resuming (from the paused screen or later from My tests) moves the deadline and the section clock on by the time paused; time taken in results leaves out paused time. New endpoints `POST /attempts/{id}/pause` and `/resume`; the paper now carries `exam_code`, `paused` and `paused_at`. GATE AG tests get a 🧮 Calculator button: a draggable on-screen scientific calculator like GATE's virtual one (degrees/radians, trigonometric, inverse and hyperbolic functions, log/ln/log₂, powers and roots, factorial, mod, π, e, brackets, memory and Ans; own parser, no eval). Checked in a browser with the testing account (the check attempt was deleted). 2 new backend tests.

- **2026-12-19 — Admins see every test open.** Admins could already start any paid test from the test lists; the pack pages still showed them the price and "Buy" with tests marked locked. Pack data now carries `admin_view` (true for an admin), and for admins the pack page shows "Admin: every test in this pack is open to you" in place of the buy box, every test has "Take test →", the launch offer is not auto-applied, and the packs list shows "Admin: all open" with an Open button. Students are unchanged. New test `test_admin_sees_every_test_open_without_buying`.

- **2026-12-19 — Full mocks 3–5 for every exam; CWC and UPPSC packs on sale.** 18 new full-length mocks, built from the whole bank with each exam's pattern and weightage, with no question repeated from that exam's earlier full mocks or between the new ones: GATE AG 3–5 (65 questions, 100 marks as 5+5 and 25+30 one- and two-mark questions, 1-mark questions first), ICAR PG 3–5, BPSC AE Paper 1 and Paper 2 3–5, RPSC AAE 3–5, UPPSC AE Prelims 3–5. All paid and in the packs (each exam now has 5 full mocks per paper, the first free). The CWC AM and UPPSC AE packs are now on sale at ₹1,999 for a year (launch offer applies). DB backup before: `db-before-mocks-3-5-20261219.dump`.

- **2026-12-19 — General Studies previous-year questions from the BPSC Combined Competitive (Prelims) papers.** 579 questions from the 60th–62nd (2017), 63rd and 64th (2018), 65th (2019), 68th (2023), 70th (2024) and 71st (2025) GS papers. The 63rd–65th and 60th–62nd papers were typed PDFs; the 68th, 70th and 71st were scanned and read with on-device OCR (Apple Vision), English pages only. Every question was checked by hand: answers and explanations are our own, OCR errors were fixed, and current-affairs, ambiguous, garbled and figure questions were left out (about 470 of 1,050). Repeated questions across papers appear once. Labelled as previous-year questions of a new inactive exam `BPSC_CCE` (seed; it is not shown on the site), with the paper and question number. Filed as General Awareness (History, Geography, Polity, Economy, Science, Art; tagged BPSC AE, RPSC AAE, UPPSC AE and CWC AM), a new "Bihar General Knowledge" topic in BPSC's General Knowledge paper (BPSC AE only, 77 questions), and General Aptitude reasoning (34). `set_loader` now takes a per-question `source` (paper, year, reference). 94 GS chapter tests built ("GS previous-year (BPSC CCE): <topic> n (<exam>)", about 20–25 questions each, the exam's own marking) and added to the packs: BPSC AE 25, RPSC AAE 23, UPPSC AE 23, CWC AM 23. Not used: the 66th and 67th papers (Hindi only in the files given) and the 71st Mains Geography paper (descriptive). Question files and review notes stay private in `paper/`. DB backup before the load: `db-before-bpsc-gs-20261219.dump`.

- **2026-12-19 — Packs ₹1,999 for 1 year; launch offer ₹999 for the first 50.** Every exam pack (GATE AG, ICAR PG, BPSC AE, RPSC AAE on sale; CWC and UPPSC packs priced too but still off sale) now costs ₹1,999 for 365 days and includes every previous-year paper, full-length mock and chapter-wise test of that exam, plus new tests added during the year (descriptions rewritten). Launch coupon **LAUNCH50**: ₹1,000 off any pack (= 50%, so ₹999), 50 uses, one per student (Admin → Sales → Coupons to change or end it; the setting `LAUNCH_OFFER_CODE` names it). It applies by itself on the pack page for logged-in students. New public `GET /api/v1/offer` (code, discount, places left); pack cards now carry `contents` (PYQ papers, full mocks, chapter tests) and the offer price. Home page: new offer banner with an original illustration (`components/OfferBanner.tsx`, `OfferArt.tsx`): price, what is included, places-left meter, a link to each exam's pack. Pack list and pack page show the contents and the offer price. New packs from `python -m app.mocktests.demo --packs 1999`. Backup taken first. Tests: 239 pass.

- **2026-12-19 — Owner dashboard: Admin → Overview and People.** Owner-only pages (`require_owner`): the account must be an admin whose email is in `OWNER_EMAILS` (server `backend/.env` only), logged in with that email and the code sent to it (sessions now record `via`), within the last `OWNER_SESSION_HOURS` (12). The owner's code is never shown on screen, and each owner login is written to the audit log. **Overview** (`app/owner/stats.py`, `GET /admin/owner/overview?days=7|30|90`): online now, visitors, sign-ups, logins, students, customers, revenue, tests, checkouts not finished, open messages and reports; day-by-day bars; visit-to-sale funnel; follow-up leads with WhatsApp/call/email offer buttons; latest activity; sales by pack; most taken tests; top pages, sources, devices, countries; students by exam; recent orders. Refreshes every minute. **People** (`/admin/owner/people`, CSV download, `/admin/owner/people/{id}`): every student with last active, tests, best score, purchases, unpaid checkouts, tags and a lead score; filters (leads, checkout not finished, customers, new, active, no test, inactive); per-person page with orders, pack access, tests, messages and the pages they visited. Staff (admins, owner, testing account) are never counted. **Visit counting:** `components/Tracker.tsx` posts each page view to `POST /api/v1/track` (random browser id, page, referring site, device, Cloudflare country, account if logged in; no IP; bots, admin pages and Do Not Track skipped; 120/min per IP; kept 400 days). New `page_views` table and `contact_messages.created_at` with time zone (migration 0020). Privacy policy updated (visit statistics, offers). Tests: `tests/test_owner.py` (3); 238 pass. Checked live: a visit is saved with country IN.

- **2026-12-19 — Contact form at the bottom of every page.** "Send us a message" in the footer (`components/ContactForm.tsx`): name, mobile number, email and message, all required and checked on the server (same name/mobile/email rules as signup). Messages are saved in the new `contact_messages` table (migration 0019), emailed to the site inbox with Reply-To set to the visitor (`app/contact.py`; inbox = `CONTACT_INBOX`, else `SMTP_USERNAME`; a failed email is only logged) and listed under **Admin → Messages** with New/Done tabs. Public `POST /api/v1/contact`, limited to 5 per 10 minutes per IP, with a hidden bot trap field. Tests: `tests/test_contact.py` (4); 235 pass. Checked live: message saved, email sent, test row removed.

- **2026-12-19 — Home page graphics and footer email.** New original illustration on the home page (`frontend/components/HeroArt.tsx`: field, tractor, sprinkler, answer sheet and score chart, with gentle animations that switch off for reduced-motion users). Hero now has a badge and exam chips; feature cards have coloured top borders and icons; "How it works" steps use numbered circles. The footer shows the contact email (set via `CONTACT_EMAIL` / `CONTACT_HOURS` in the server's `frontend/.env.local`, not in the repo). Checked on desktop and phone widths.

### 2026-12-19 — Login codes by email (Gmail)

- **Students now get login codes by email**, from **AgriEngg Tests <agrienggtest@gmail.com>** (a Gmail account made for the site), sent with a Gmail app password named "AgriEngg site". Settings are in `backend/.env` only (git-ignored, owner-only): `OTP_DELIVERY=email`, `SMTP_HOST=smtp.gmail.com`, port 587, the account and its app password. To cut access: that Google account → Security → App passwords → delete "AgriEngg site". Checked: a test code email was accepted by Gmail.
- The testing accounts listed in `OTP_SHOW_CODE_ONLY_FOR` keep seeing their code on screen and are not emailed (their address is not a real inbox); before, the on-screen code worked only with console delivery. `app/auth/service.py`.
- Also added, as a fallback if app passwords become unavailable: `OTP_DELIVERY=gmail` sends through the Gmail API with "Sign in with Google" (send-only permission, no password stored), connected once with `python -m app.gmail_auth`. Not in use. 2 new tests (231 pass).
- Gmail's free limit is about 500 emails a day; move to a sending service (Brevo, Amazon SES, ZeptoMail) before that many students log in daily (item 9).

### 2026-12-19 — Domain live on Cloudflare; backup upload retries; Mac kept awake on battery

- **agriengg-tests.in is live.** The owner switched the nameservers at GoDaddy to Cloudflare's (`chip` and `ollie`); the .in registry shows them and `https://agriengg-tests.in` answers through the tunnel on this Mac. `www.` follows once resolvers drop GoDaddy's old parking address (up to a day).
- **Off-site backup failed on its first night** (03:01–03:28): this Mac had no internet then, and a lost connection was not retried (only errors from Google were). `app/offsite_backup.py` now retries the folder lookup and the upload on any connection error, 7 tries 5 minutes apart (about 30 minutes), and a failure to remove old copies no longer marks a finished upload as failed. Ran it again: uploaded, three copies now in Drive.
- **Why there was no internet: the Mac went to sleep.** The power log shows it on battery and the lid closed overnight; the keep-awake service (`caffeinate -s`) only works on the charger. It now runs `caffeinate -ims` (also stops idle sleep on battery). A closed lid still forces sleep unless the owner runs `sudo pmset -a disablesleep 1` once (needs the Mac password). For the site to stay up: keep the Mac plugged in and the lid open (or run that command), and do not shut it down.

### 2026-12-18 — 128 General Hindi questions; UPPSC AE Prelims full-length mocks

- New set **GHI-** (128 MCQs, source AI-generated, our own questions with explanations in Hindi) for the General Hindi subject used by UPPSC AE and RPSC AAE: about 10 per syllabus topic: स्वर-व्यंजन-रस, प्रत्यय, समास, मुहावरे-लोकोक्तियाँ, अनेक शब्दों के लिए एक शब्द, रिक्त स्थान (including gender and परसर्ग agreement), पर्यायवाची-शब्द युग्म-लिंग-वचन, वर्तनी और उच्चारण, वाक्य-क्रम, उपसर्ग, विलोम, संधि, अनेकार्थक शब्द. The bank had no General Hindi questions before. Each was checked for a single correct option (e.g. word-order items list no second valid order). An expert should review them with the other AI-generated questions.
- **UPPSC AE Prelims full-length mock tests 1 and 2** built on the Prelims pattern: General Knowledge 25, General Hindi 25, Engineering Aptitude 100; 150 questions, 300 marks, 120 minutes. Mock 1 free, mock 2 in the UPPSC pack. Every active exam now has full-length mocks (item 43 done). Backup taken before loading.

### 2026-12-18 — Off-site backups, result subject names, policy pages, full-length mocks for every exam

- **Backups (item 29):** the nightly 03:00 backup job had been **failing every night** since the Mac install: macOS does not let a background shell script read the Desktop folder (`backend/data`), so only hand-run backups existed. The job is now `~/agriengg-server/backup.py`, run by the backend's Python (which has that permission); `backup.sh` just calls it for manual runs. It keeps the database dump and data archive here for 14 days, then encrypts both into one file (AES-256, key in `~/agriengg-server/backup.key`, owner-only) and uploads it to a `site-backups` folder inside the Google Drive folder, keeping 14 days there. New `backend/app/offsite_backup.py` (`--list`, `--download NAME OUT`). `site.sh status` shows the last upload. Checked: ran the job, downloaded the copy from Drive, decrypted it, and `pg_restore --list` read the dump (33 tables) and the archive held `users.csv`.
  - Restore: `python -m app.offsite_backup --download agriengg-backup-<stamp>.tar.enc x.enc`, then `openssl enc -d -aes-256-cbc -pbkdf2 -iter 200000 -pass file:backup.key -in x.enc | tar -xf -`, then `pg_restore` the `db-*.dump`.
  - **The owner must keep a copy of `backup.key` somewhere off this Mac** (password manager): without it the Drive copies cannot be opened.
  - The upload uses the Google Drive login, which ends after 7 days until the Google app is published (item 25).
- **Result subject names (item 56):** results, weak/strong subjects and the performance page now name a shared question under the test exam's own subject and chapter (through the syllabus crosswalk), e.g. "English Language" instead of "General Aptitude" in CWC tests, "Agricultural Engineering Paper 1 (BPSC)" instead of the GATE subject in BPSC tests. 4,318 of 17,628 question placements are renamed; questions with no match (the ICAR PG papers of other subjects) keep their own names. `ExamLabels` in `app/mocktests/analytics.py`; 2 new tests (229 pass).
- **Policy pages (item 6):** new pages Terms of use, Privacy policy (written for the DPDP Act 2023), Refund and cancellation (full refund within 7 days if no paid test of the pack was started; double charges and missing packs always refunded; refunds in 5–7 working days through Razorpay) and Contact us, linked in the footer of every page. They show `BUSINESS_NAME` and the `CONTACT_*` details from the server's environment once set (samples are never shown). Drafts: the owner should review them.
- **Full-length mocks (item 43):** 10 new tests built with the test generator on each exam's official pattern from the whole bank: GATE AG, ICAR PG (Agricultural Engineering), BPSC AE Paper 1, BPSC AE Paper 2 and RPSC AAE, two each. Mock 1 is free (item 44), mock 2 is in the exam's pack. GATE marks are set by position as in the real paper (5×1 + 5×2 General Aptitude, 25×1 + 30×2 subject), so every test totals the official marks (GATE 100, ICAR 480, BPSC 200, RPSC 150). Mock 2 shares few questions with mock 1 (GATE 3, ICAR 5, BPSC 19 and 24, RPSC 18: the bank is smaller there). UPPSC AE Prelims is not built: no General Hindi questions exist yet. Builder: `private_documents/build_scripts/build_full_mocks.py` (git-ignored). The testing account opens all 10.

### 2026-12-18 — GitHub repository public again, with protection

- The owner asked to make `agritechixr/CAE_test` public again: private repositories need a paid GitHub plan for the build and protection features. Checked first that nothing private was committed while it was private (no question bank, `paper/`, `books/`, backups, `.env`, keys or account details).
- Still protected: `LICENSE` stays "all rights reserved", so the code may be viewed but not used, copied or hosted without written permission. New ruleset **protect-main**: the main branch cannot be deleted or force-pushed (history cannot be rewritten). Private vulnerability reporting is on, so security problems are reported privately, not in public issues. Wiki stays off; Dependabot alerts stay on.
- Unchanged rule: never commit `paper/`, `books/`, `private_documents/`, `backend/data/`, backups or `.env` files.

### 2026-12-18 — Testing account moved to a hard-to-guess login

- The testing-team account (the one whose login code shows on screen and that holds every pack) had an easy-to-guess email and mobile, and the site is now on the public domain. It now has a random email and mobile, and everyone signed in as it was signed out. The new login is kept only in `private_documents/testing_account_login.txt` on this Mac (git-ignored, owner-only); it is never written in this repository. The backend service's `OTP_SHOW_CODE_ONLY_FOR` was updated to match and the backend restarted. Checked: the old email and mobile no longer log in; the new email shows its code on screen. Same account, same packs; `backend/data/users.csv` was backed up first.

### 2026-12-18 — Security: private GitHub repository, copy protection on results, locked-down private folders

- **GitHub:** the repository `agritechixr/CAE_test` is now **private** (only the owner can see or clone it; nobody else had been added, and it had no forks or stars). Wiki and Projects are off and Dependabot security alerts are on. Branch protection for a private repository needs GitHub Pro, so it is not set; with no other collaborators it is not needed yet. New `LICENSE`: all rights reserved, no use without written permission, including by anyone who saw the repository while it was public.
- **What was ever in the repository** (checked over the whole history): source code, documentation, the official syllabus PDFs and the 18-question starter file. The question bank (13,000+ questions), the question JSON sets in `paper/bank/json`, `books/`, `private_documents/`, backups, `.env` files and keys were never committed. Copies cloned while the repository was public cannot be recalled, but they hold none of that.
- **This Mac:** `paper/`, `books/`, `private_documents/`, `backend/data/`, the database folder and the backups folder are now readable by the owner's macOS account only (`chmod 700`; `backend/.env` 600). FileVault disk encryption is on.
- **Website:** the results and solutions page now has the same copy protection as the exam screen (no text selection, copy, right-click or printing, with a warning at the top), without full screen. `ExamGuard` takes `exam={false}` for this.
- Already in place and checked: API docs (`/docs`, `/openapi.json`) are not served; security headers (CSP, no framing, nosniff); questions are served only inside a running attempt, one section at a time for timed tests, and answers and solutions only after submitting; per-IP limits on login, payments and test starts. Site rebuilt and restarted.

### 2026-12-18 — Exam screen in full screen without copying; switchable timed sections (CWC)

- **Full screen and no copying** on the exam screen (new `components/ExamGuard.tsx`):
  - Clicking "Start the test" (or "Resume the test") also puts the browser in full screen. If the browser refused, or the student leaves full screen (Esc), a box asks them to enter full screen again; the timer keeps running. Phones that have no full screen (iPhone Safari) skip the box.
  - Text on the exam screen cannot be selected, and copy, cut, right-click, long-press, dragging text, Ctrl/Cmd + C, X, A, P, S, U, F12 and printing are blocked. Each attempt shows a warning at the top for five seconds ("Copying is not allowed during the test."). Leaving full screen, switching to another tab or window, and the Print Screen key also show a warning. The answer box for numerical questions still works normally.
  - Nothing is recorded or penalised: a browser cannot fully stop copying (a phone camera or another device still works), so this discourages it. Full screen ends when the test is submitted.
  - The test instructions page says so in "How the test works".
- **Switchable timed sections** (CWC and any test whose sections have their own minutes):
  - Each section keeps its own time bank. The section bar shows every section with its time left; clicking a section saves the open section's answers, stops its clock and opens the other one. Coming back later carries on from the time it had left.
  - Only the open section's clock runs and only its questions are served and saved. When a section's time runs out, the next section with time left opens by itself. A section whose time is used up cannot be opened again. The whole test ends when every section's time is used, so the test deadline no longer changes.
  - Replaces "Next section" (unused minutes lost, no going back). API: `POST /attempts/{id}/next-section` is replaced by `POST /attempts/{id}/section` with `{"to": <section index>, "answers": [...]}`; the paper and save replies carry `section_left_seconds`. `attempts.section_progress` now stores the open section, since when, the seconds used per section and the section just left (its late saves are still accepted for a minute). Attempts started under the old rule keep their closed sections closed.
  - `tests/test_section_timing.py`: switching both ways, frozen clocks, automatic switch, used-up sections and old attempts (227 pass).
- Checked in headless Chrome on a temporary 3-section test (since deleted): the copy, right-click and Ctrl+A warnings appear; switching from section 1 to 3 froze section 1 at 1:49 while section 3 counted down; going back kept the answer; when a section's time ran out the page opened the next section with time by itself and marked the used one "Time over"; the full-screen box shows when full screen is not on. Site rebuilt and restarted.

### 2026-12-18 — Only one dropdown open at a time

- Opening a dropdown now closes the one opened before it, at the same level: exam rows on Syllabus, Previous papers and Mock tests close each other, and so do the sections inside one exam (subjects, paper groups, test groups). This also covers the student pages, such as the test groups and the solutions on the results page. Rows a page opens by itself stay as they were (the student's own exam, or every row while searching the syllabus). Admin pages keep the normal behaviour, since editors need several open at once. New `components/OneOpen.tsx`, added once in the root layout.
- Checked in headless Chrome on all three pages: after opening ICAR PG and then BPSC AE, only BPSC AE is open; inside an exam, opening a second subject closes the first. Site rebuilt and restarted.

### 2026-12-18 — 435 chapter-wise practice questions from books/f3 and 79 chapter tests across all exams

- New practice sets written in our own words from the topics in `books/f3` (open item 57): ANGRAU papers and notes on food packaging (PFEN 423), dairy and food engineering (PFEN 324), remote sensing and GIS (SWCE 444), mechatronics (FMPE 417), agricultural structures (PFEN 321), soil mechanics, watershed planning and gully control (SWCE 341), sprinkler, micro and surface irrigation (IDEN 331, IDEN 232), drainage, I.C. engines and tractor systems (FMPE 211, FMPE 312), renewable energy (REEN 251) and post-harvest engineering (PFEN 221, 222, 322, 323). All read locally by text recognition (PDFs and phone photos); five PDFs were exact copies of others and were skipped. The entrepreneurship paper (AEAS 272) has no syllabus home in any exam and was not used.
- 435 questions (241 MCQ, 194 NAT), published, source AI-generated, tagged to each exam's syllabus:
  - GATE AG, ICAR PG, BPSC AE, RPSC AE and UPPSC AE: packaging, dairy/food engineering, soil mechanics, gully control and watershed, irrigation, drainage, engines and tractors, post-harvest, storage structures.
  - ICAR PG and the state exams only: remote sensing and GIS, and renewable energy (not in the GATE AG syllabus).
  - CWC AM (Technical): packaging, storage structures and the food preservation questions.
  - RPSC AE only: animal housing, village roads and estimating (Rural Housing).
  - UPPSC AE Engineering Aptitude: robotics, PLCs and microcontrollers, and actuators. This paper had no questions of its own before.
- Syllabus: new subtopic SWCE › Watershed Management › "Remote sensing and GIS applications"; the RPSC "Watershed" chapter links to it in the crosswalk.
- Duplicate check: every stem was compared with the whole bank (13,214 questions) by text similarity, plus a keyword search for the same fact in other words. 37 repeats of facts already in the bank were dropped. Examples: LTLT and HTST pasteurisation, the flow diversion valve, the 1 mmho/cm conversion, the hydrocyclone and disc filter, the Pusa bin and Bukhari, the grizzly, vacuum and hydro-cooling, ballasting, the tie rod, the solar constant and the pyrheliometer. Numericals were kept where the numbers are new.
- 79 chapter tests (GATE AG 18, ICAR PG 21, BPSC AE 15, RPSC AAE 16, UPPSC AE 8, CWC AM 1), built per exam. Each test is filed under the chapter of that exam's own syllabus that covers its questions (by the crosswalk), titled by topic, and added to the exam's pack. Marking: GATE style for the engineering exams; 1 mark each with ¼ negative, MCQ only, for CWC. The testing account sees all 347 published tests, none locked. One test was started, answered and submitted end to end as the tester, and that attempt was then deleted.
- Database backed up before loading (`~/agriengg-server/backups/before-f3-*.dump`). Backend tests: 226 passed.

### 2026-12-18 — This Mac runs the site permanently (until a rented server)

- Installed with Homebrew: PostgreSQL 16, Node 22, Python 3.14 and cloudflared. The database moved to its own permanent folder, `~/agriengg-server/pgdata` (local only, port 55432); every row was copied and the counts checked (13,217 questions, 293 tests). The backend has its own environment, `backend/.venv` (git-ignored); 226 tests pass on it. The front end is rebuilt with the installed Node.
- Six macOS services (LaunchAgents `com.agriengg.*`, started at login, restarted if they stop): **postgres**, **backend** (2 workers, local only), **frontend** (local only), **tunnel** (`agriengg-tests.in` through Cloudflare), **awake** (keeps the Mac from sleeping while on power) and **backup** (03:00 every night: database and the backend's data folder, kept 14 days, in `~/agriengg-server/backups`).
- Control: `~/agriengg-server/site.sh status | start | stop | restart | logs`. Logs are in `~/agriengg-server/logs`.
- Conditions: the Mac must stay logged in, on power and online. If it restarts, the site comes back after login (turn on automatic login, or log in after a restart). Copy a backup off the Mac now and then (item 29).

### 2026-12-18 — Domain agriengg-tests.in and a permanent link to this Mac

- Domain **agriengg-tests.in** bought at GoDaddy (expires 2027-12-18; lock on; DNSSEC off). Its DNS is moving to a free Cloudflare account (nameservers `chip.ns.cloudflare.com` and `ollie.ns.cloudflare.com`, set at GoDaddy; the switch can take up to 24 hours).
- A named Cloudflare Tunnel, `agriengg`, sends `agriengg-tests.in` and `www.agriengg-tests.in` to the site on this Mac (port 3000); nothing on the Mac is opened to the internet. Its config and credentials are in `~/.cloudflared/` on this Mac only (never in git). The site answers on the domain once the nameserver switch completes.
- Until then, testers keep using the temporary trycloudflare.com link.

### 2026-12-18 — Build v1.1.0 (first release build)

- **Next.js 16** (16.5.3): clears the PostCSS advisories (`npm audit`: 0 vulnerabilities). `middleware.ts` is now `proxy.ts`, as Next 16 names it; the login redirect for `/student` and `/admin` still works. Docker already uses Node 22.
- **Dashboard:** the "not verified" notice asks only for the email. Mobile numbers cannot be verified until an SMS service exists, so the notice no longer nags about them. The progress strip fits phones (three numbers on one row, the weakest subject below).
- **Footer:** sample contact details (example.com addresses, 00000 numbers, "Your office address") are never shown; until real ones are set in `deploy/stack.env` the footer says "Contact details will be added soon".
- **Checked, no change needed:** correct answers are spread evenly over options A–D (item 22).
- **End-to-end check** through the site as the testing account: log in with the testing mobile number, start a GATE practice test, save 10 answers, reload (all kept), submit, open the result (all 30 questions reviewed). The check's attempt was deleted afterwards. Result page, My results and dashboard checked on a phone.
- Found and logged for v1.2: results can name another exam's subject (item 56).

### 2026-12-18 — Safe login for testers reaching the development site from outside

- New backend setting `OTP_SHOW_CODE_ONLY_FOR` (development only; emails or mobile numbers, comma separated). When it is set, the login page shows the one-time code only to those accounts; any other account's code goes to the server log only, so it cannot log in from outside. Used to share the development site with testers on other networks (item 55). Left empty (the default), development behaves as before. New test in `tests/test_auth.py`.

### 2026-12-18 — Build v1.0.0: UI improvements and chapter tests shared across exams

- **Chapter tests shared across exams.** A practice test now also appears in every other exam whose syllabus has the same chapter, decided by the syllabus crosswalk: all of a test's questions must lie inside one chapter of that exam. A copy is skipped when more than 30% of its questions are already in that exam's tests (the GATE and CWC aptitude tests already share their pool, so they are not copied to each other). 45 copies published: ICAR PG 4 and BPSC AE 3 (watershed, drainage basins, river morphology, soil erosion); RPSC AAE 19 and UPPSC AE 19 (the same water chapters, plus quantitative aptitude and reasoning for General Studies). Each copy says which exam it was shared from, is filed under the exam's own chapter and added to the exam's pack. ICAR PG, RPSC AAE and UPPSC AE get their first shared test free. New pack **UPPSC AE complete pack** (not on sale, item 54), given to the testing-team account.
- **Public pages know who is logged in.** Buttons follow the student's own access (Start, Resume, Take again and Result, or Unlock), and every test has a label: Free, Locked, Unlocked, In progress or Taken.
- **Your exams first.** On Syllabus, Previous papers and Mock tests, a logged-in student's chosen exams come first under "Your exams", with their main exam open. Exams with nothing yet are listed last.
- **Shorter names and compact rows.** Inside an exam, tests drop the exam's name ("Full mock test 7") and are listed as one-line rows instead of tall cards.
- **Syllabus search** is back: search a topic across every exam; matching exams and subjects open with the matches highlighted.
- **Dashboard progress strip:** tests taken, average and best score, and the weakest subject with a link to the analysis (or, before the first test, a link to the free tests).
- **Icons:** one set of line icons replaces emoji (they looked different on every phone).
- **Loading placeholders** (grey shapes) instead of "Loading…" on the dashboard and the mock tests page.
- **Header** stays on one line when logged in (narrow laptops hide the "Hi, name" link). **Exam screen on phones:** the four buttons sit in a 2 × 2 grid, Previous and Save & next on top.

### 2026-12-18 — Separate pages for each menu item

- The top menu is now **Free tests · Syllabus · Previous papers · Mock tests · Test series**. Each opens its own page with only that content (before, Syllabus and Mock tests scrolled to parts of the long home page). The current page is underlined in the menu.
- **/syllabus**, **/papers** and **/mock-tests** list only the exam names, grouped by category, with a short count (subjects and topics, papers and years, or full-length and topic-wise tests). Clicking an exam opens it like a dropdown: its pattern and whole syllabus, its papers newest first (by subject for ICAR PG), or its full-length tests and topic tests by subject. A link such as `/papers?exam=GATE_AG` opens that exam directly.
- The home page is shorter: introduction, what we provide, a "Choose your exam" card per exam (links to its syllabus, papers and mock tests), and how it works. The old all-in-one exam section on the home page is removed.
- Tests whose pack is not on sale show a "View test" button instead of no button. The exam detail page links to the exam's papers and mock tests. Footer links updated.

### 2026-12-18 — Cleaner student dashboard and mock tests page

- **Dashboard is now a hub.** Instead of every test on one page, it shows four practice tiles (Full-length mocks, Previous-year papers, Subject tests, Topic tests) with test counts, plus tiles for Results and progress, Test series, My examinations and Profile. A "Resume" bar appears when a test is in progress. On phones the tiles sit two to a row.
- **Mock tests page has type tabs.** Choosing "Full-length mocks" shows only full tests, and so on. Each tab shows its count. Filters: Exam, Show (all / not taken / in progress / taken / free) and a search box. The filters are kept in the address (`/student/tests?type=full_length&exam=...`), so a link opens the same view. On phones the tabs become a Type dropdown.
- Full-length and previous-year tests are grouped by exam and sorted in order (mock test 1, 2, 3 …; newest year first). Subject and topic tests are in collapsible groups by exam and topic.
- New test cards: status chip (Free, Locked, In progress, Taken), questions / marks / minutes, best score, and one clear action button (Start, Resume, Take again, Unlock).
- My examinations: each exam card links to its pattern and syllabus page.

### 2026-12-18 — Testing team account and guide

- A shared **Testing Team** student account (placeholder `@example.com` address) on the local database, with every pack for one year. It can start every test, including the CWC tests not on sale, and gets 403 on every admin page.
- The local admin guide (`private_documents/admin_guide`, HTML and PDF, not in the repository) has a new section 13 "Testing team". It covers the login details, how to share the site with testers, giving testers their own accounts with "All packs", what testers see, and instructions to send them (how to report mistakes).
- Before the live launch: change the account's email to a real inbox, since login codes are emailed. Testers can only reach the site once it is deployed; it runs on `localhost` today.

### 2026-12-18 — Tester access to every test

- Access an admin gives by hand (Admin → Sales → Student access) now also works for packs that are not on sale (such as the CWC pack). Purchases still stop working when a pack is taken off sale.
- The grant form has a new choice, "All packs: every test (for testers)". It gives the student every pack in one go, so every paid test is unlocked; free tests are open anyway. Access ends after the days chosen and can be revoked from the same screen.
- New test in `tests/test_commerce.py` (225 pass).

### 2026-12-18 — Sectional timing; 15 CWC full mock tests with section times

- **Separately timed sections** (new): a test whose every section has its own minutes runs its sections one after another, as in the CWC Assistant Manager exam.
  - Only the open section is shown and can be answered. When its time ends the next section opens by itself.
  - A student may move on early with "Next section". The unused minutes are lost and a closed section never reopens.
  - *Changed later the same day: sections can now be switched freely, each keeping its own time (see "Switchable timed sections").*
  - Timing is server-side, like the test timer. Saves for the section just closed are accepted for one minute.
  - The exam screen shows the section clock, the whole-test clock and a locked section bar. The test page lists the section times before starting.
- Admin side:
  - Sections can carry `duration_minutes`. Publishing requires every section or none to have a time, and the section times must add up to the test duration.
  - Saving sections from the editor keeps the times already set.
  - Full-length tests generated from a pattern with `separately_timed` (CWC) get the pattern's section times.
- Database migration 0018 adds `attempts.section_progress`. 4 new tests in `tests/test_section_timing.py` (224 pass).
- **CWC Assistant Manager (Technical) full mock tests 1–15**, all on the pattern's sections and times:
  - Professional/Subject Knowledge: 60 questions, 55 min.
  - General Awareness: 40 questions, 20 min.
  - English: 40 questions, 25 min.
  - Reasoning & Computer Aptitude: 30 questions, 25 min.
  - Data Analysis & Interpretation and Quantitative Aptitude: 30 questions, 25 min.
  - 200 marks, 150 min, −¼ marking.
- How the questions are spread:
  - Professional: 10 per syllabus part A–F (6 theory + 4 calculations) in every test.
  - Reasoning: about 7–9 computer-aptitude questions per test.
  - Quant: 3–4 data-interpretation questions per test.
  - No question appears in two of the 15 tests, in any section.
- Tests 1–10 (no attempts yet) were rebuilt and 11–15 are new. Test 1 stays CWC's free full-length test. Tests 11–15 were added to the CWC pack (122 tests; still not on sale).

### 2026-12-18 — 1,555 general-section practice questions; CWC full mocks rebuilt without repeats

- New published practice questions for the general sections (open item 53), all source AI-generated:
  - General awareness `GAW3`, `GAW3B`: 215 (history, geography, polity, economy and schemes, science, culture, sports, awards and books) for CWC, BPSC, UPPSC and RPSC.
  - Quantitative aptitude `GAQ2A`, `GAQ2B`: 353 (number system, simplification, percentages, profit and loss, interest, averages, ages, mixtures, partnership, work, speed, algebra, geometry, trigonometry, mensuration, statistics, permutations and probability, quadratic comparison). `GAQ2C`: 64 data-interpretation questions on 8 tables.
  - Reasoning `GAR3A`, `GAR3B`: 414 (series, coding, analogy, odd one out, direction, ranking, clocks and calendars, symbol operations, alphabet, Venn counting, linear and circular seating, floor puzzles, direct and coded inequalities, syllogisms, blood relations, missing-number grids, dictionary order, statements and conclusions).
  - Computer aptitude `GCA`: 210 (hardware, software and operating systems, MS Office, internet, networking and security, databases and programming, number systems and logic gates) for CWC's Reasoning & Computer Aptitude section.
  - English `GAEN4`: 299 (synonyms, antonyms, one-word substitution, word meaning, idioms, phrasal verbs, spelling, confusable words), only words not used by the earlier English sets.
  - These are for GATE AG and the state AE exams' general aptitude as well as CWC; computer aptitude is CWC only.
- Catalogue: new subtopics under General Aptitude. Quantitative Aptitude gets number system/HCF/LCM, algebra, geometry, trigonometry, statistics and data interpretation. Analytical Aptitude gets direction sense, order and ranking, clocks and calendars, seating arrangement and puzzles, coded inequalities, statements and conclusions, and Venn diagrams. Six subtopics are added under Reasoning and Computer Aptitude → Computer Aptitude. The CWC crosswalk now maps "Data Analysis and Interpretation" to the new data-interpretation subtopic.
- CWC Assistant Manager (Technical) full mock tests 1–10 (no attempts yet) rebuilt with the larger pools. The professional sections are unchanged. The Reasoning & Computer Aptitude and Quant/DI sections no longer repeat any question across the ten tests, and each test now has data-interpretation questions. Test 1 is still CWC's free full-length test.

### 2026-12-18 — 10 full-length CWC Assistant Manager (Technical) mock tests

- New published tests: **CWC Assistant Manager (Technical) full mock test 1–10**, on the current pattern: Professional/Subject Knowledge 60, General Awareness 40, English 40, Reasoning & Computer Aptitude 30, Data Analysis & Quantitative Aptitude 30. 200 questions, 200 marks, 150 min, −¼ marking.
- Professional section: from the CWP topic-wise questions (item 52), 10 per syllabus part A–F in every test (6 theory and 4 calculations, so 36 theory and 24 calculations per test). No question appears in two tests (600 of the 2,003 used).
- Other sections come from the whole bank through the crosswalk, spread over topics. General Awareness (515 available) and English (749) have no repeats across tests. Reasoning & Computer Aptitude (172 available for 300 places) and Quant (199 for 300) are short, so 128 reasoning and 101 quant questions appear in two of the ten tests, never twice in one test. Data interpretation has no questions yet (the DI set needed graphs), so that section is all quantitative aptitude.
- Separate section timing (55/20/25/25/25 min) is not enforced; the test runs on one 150-minute timer.
- Added to the CWC pack (now 117 tests; still not on sale). With the one-free-test-per-section rule (item 44), full mock test 1 is CWC's free full-length test.

### 2026-12-18 — 41 topic-wise practice tests for the CWC professional paper

- New published topic-wise tests for CWC Assistant Manager (Technical), one series per syllabus part, titled "<part> practice test N (CWC AM)": A Agricultural Process Engineering & Storage Systems 1–8, B Food Engineering & Preservation 1–7, C Food Chemistry & Nutrition 1–6, D Food Microbiology & Pest Control 1–7, E General Biology & Biotechnology 1–6, F Grain Storage, Quality Control & Chemical Preservation 1–7.
- All 2,003 CWP questions are used once (item 52). Each part's questions are dealt round-robin subtopic by subtopic, so every test covers all subtopics of its part in even shares. 47–54 questions per test, 1 mark each, −¼ marking, time at the real section's pace (55 min per 60 questions: 44–50 min).
- They are paid and were added to the CWC pack with `--packs 499` (now 107 tests). The pack is still not on sale (`is_active` false since it was created), so students see these tests as locked until the owner turns the pack on. CWC's free topic-section test stays General Awareness practice test 1.

### 2026-12-18 — 2,003 practice questions for the CWC professional paper

- New practice questions for the professional/subject-knowledge section of the CWC Assistant Manager (Technical) exam (open item 52), spread across the six syllabus parts: A 384, B 331, C 298, D 333, E 319, F 338. They are tagged with the CWC exam and the `CWC_PROF` subject, with the syllabus part as topic and the syllabus item as subtopic.
- About two-thirds are calculation drills with worked solutions (drying, milling and handling; heat transfer, refrigeration, thermal processing and water activity; food analysis and nutrition; microbial growth, fumigation, pest and rodent control; lab, fermentation and genetics calculations; sampling, grading, storage losses and warehouse quality control); the rest are concept and scenario questions.
- With the crosswalked subjects, the CWC professional section can now draw on 3,138 published questions.
- The question files stay private. Three repeats found after publishing were archived (see item 52).

### 2026-12-18 — CWC exam now follows the Assistant Manager (Technical) syllabus

- The CWC exam (code `CWC_MT_TECH`, unchanged so tests, packs and student choices keep working) is now **CWC Assistant Manager (Technical)**, Post Code 02, with the pattern the owner sent: Professional/Subject Knowledge 60 questions in 55 min, General Awareness 40 in 20 min, English 40 in 25 min, Reasoning & Computer Aptitude 30 in 25 min, Data Analysis & Quantitative Aptitude 30 in 25 min (200 objective questions, 150 min, separately timed). The 30-mark descriptive English test (2 questions, 30 min) is listed in the pattern note but is not an online test here. The ¼ negative marking is carried over from the 2024 advertisement and the pattern is left unverified until it is checked against the new advertisement.
- New subject **Professional Knowledge (Warehousing, Food Processing and Storage)** (`CWC_PROF`) with the six syllabus parts as topics and their items as subtopics: A Agricultural Process Engineering & Storage Systems, B Food Engineering & Preservation, C Food Chemistry & Nutrition, D Food Microbiology & Pest Control, E General Biology & Biotechnology, F Grain Storage, Quality Control & Chemical Preservation. (The syllabus repeats "Storage fungi and mycotoxins" under E.ii; it is kept once, under D.)
- Crosswalk: A and B link subtopic by subtopic to APE and DFE; C to Food Science › Food Chemistry and Nutrition; D to Food Microbiology, Storage Entomology, Vertebrate Pests and Grain Protection; E to three Biotechnology topics; F to Grain Protection and Post-harvest Care. Food Science, Entomology, Biotechnology and Basic Agriculture became reference subjects for this. 1,135 published questions already fit the new professional paper. The seed now accepts "Topic/Subtopic" keys in the crosswalk.
- The old 2024 Management Trainee pattern (admin-verified) was hidden, not deleted, so existing CWC tests keep working. Basic Agriculture, Biotechnology, Entomology and Chemistry stay in the catalogue with their questions but are no longer CWC sections. Existing test and pack titles still say "CWC MT".

### 2026-12-18 — 301 topic-wise practice questions from books/f2

- New practice sets written in our own words from the topics in `books/f2` (open item 51). The material was read locally by text recognition (PDFs, Word files, slides and phone photos of papers); five PDFs identical to `books/f1` files were skipped.
- Engineering sets, tagged GATE AG, ICAR PG, BPSC AE, RPSC AE and UPPSC AE (micro irrigation and watershed also CWC MT):
  - farm machinery 40 (tillage, sowing, plant protection, weeders, harvesting, costs)
  - tractor systems 28
  - sprinkler and micro irrigation 24
  - rural housing, storage structures, strength of materials and soil mechanics 33
  - post-harvest engineering 29 (size reduction, drying, processing)
  - watershed, erosion and drainage 31
  - bio-energy 25 (biomass properties, pyrolysis, gasification, biogas, ethanol, biodiesel)
  - electrical machines 21 (transformers, d.c. machines, induction motors, starters)
  - thermodynamics, refrigeration, heat transfer and dairy/food process engineering 21
- CWC MT sets: milk and dairy products 14 (Dairy Science), agronomy 19 (Basic Agriculture › Principles of Crop Production), and computer basics and HTML 16 (Reasoning and Computer Aptitude › Computer Aptitude, which had no questions before).
- 301 in all (239 MCQ, 62 NAT), published, source AI-generated.
- Duplicate check: every stem was compared with the whole bank (9,355 stems) by text similarity, plus a keyword search for the same fact in other words. About 35 repeats of facts already in the f1 sets or the ICAR/GATE papers were dropped, for example the commutator, transformer laminations, Kirchhoff's law, the 12D target organism, bactofugation, the nitrification inhibitor and Azolla's partner. Numericals were kept where the numbers are new; the three-phase power question was given new numbers because it was too close to `F1EN-Q057`.

### 2026-12-17 — 162 quantitative aptitude questions (GAQA) for GATE, CWC and the state exams; 16 practice tests

- Catalogue: GA › Quantitative Aptitude now has subtopics (number series, approximation, profit/loss/discount, averages, ages, interest, time-speed-distance, time and work, mixtures, partnership, percentages and ratio, quadratic inequalities, mensuration, permutations and probability). CWC's "Data Analysis & Interpretation and Quantitative Aptitude" subject has two topics, Quantitative Aptitude and Data Analysis and Interpretation.
- Crosswalk: CWC "Quantitative Aptitude" and the UPPSC/RPSC General Studies "Elementary Mathematics" topic link to GA/Quantitative Aptitude (all 162 fit GA, CWC and both GS papers). No separate "general" section was needed: every exam already had a matching topic.
- The owner sent a bank-exam quant compilation from a PDF website (our own wording and solutions; site name and book/exam tags removed; the file stays private). 162 published as `GAQA-Q001`–`Q162`, tagged GATE AG, CWC MT, BPSC AE, UPPSC AE and RPSC AE.
- Left out (27): the 20 data-interpretation questions (graphs and tables missing), one repeat, and six with a wrong or impossible key or missing data. Fixed keys or options in 16 others (e.g. alloy alligation is 2 : 3, not 3 : 2; an inequality key was x ≥ y but is x ≤ y; Khush's age 70 was not an option; series answer 108 was not an option).
- Tests (published): Quantitative aptitude practice test 1–8 (GATE AG), GATE marking, 1.5 min a question, in the GATE AG pack; Quantitative aptitude practice test 1–8 (CWC MT), −¼, 17–18 min, in the CWC MT pack. Questions are dealt round-robin so each test mixes topics.

### 2026-12-17 — 68 more reasoning questions (GARS2) and 8 more practice tests

- The owner sent four more SSC-style general intelligence shifts of 25 (same coaching copy: our own wording and solutions, no branding; the file stays private). 68 published as `GARS2-Q001`–`Q068` under GA › Analytical Aptitude subtopics, tagged GATE AG, CWC MT, BPSC AE, UPPSC AE and RPSC AE. All 68 fit GATE GA, CWC Reasoning and UPPSC/RPSC General Studies Logical Reasoning through the crosswalk. The bank now has 138 reasoning questions.
- Every kept key was checked and all were right. Fixed one analogy ("Frivolous : Big" → "Frivolous : Serious", the intended opposites).
- Left out (32): 27 that need a figure the file does not have (dice and cube nets, mirror images, paper folding, figure series and analogies, counting, embedded figures) and 5 with the equation or question text missing.
- Tests (published): Reasoning practice test 5–8 (GATE AG) in the GATE AG pack and Reasoning practice test 5–8 (CWC MT) in the CWC MT pack, same settings as tests 1–4.

### 2026-12-17 — General English for CWC MT (bank link and 28 section tests)

- CWC MT has a 25-question English Language section; the state AE exams (BPSC, UPPSC, RPSC) test General Hindi, not English, so only CWC needed the English bank.
- Catalogue: CWC's English Language subject has one topic, Verbal Ability; the crosswalk links it to GA/Verbal Aptitude, so CWC full tests can draw on all 711 GATE English questions (GAEN, GAEN2, GAEN3), and on GATE verbal-ability PYQs. The 711 questions are now tagged CWC MT as well as GATE AG.
- Tests (published, CWC MT pack): English practice test 1–28 (CWC MT), the 711 questions dealt round-robin so each test of 25–26 mixes all the question types; −¼ marking, 0.8 min a question (20–21 min), like the real section.

### 2026-12-17 — 70 reasoning questions (GARS) for GATE, CWC and the state exams; 8 practice tests

- Catalogue: GA › Analytical Aptitude now has subtopics (number and letter series, analogy, classification, coding-decoding, blood relations, syllogisms, mathematical operations, alphabet and word arrangement). CWC's "Reasoning and Computer Aptitude" subject has two topics, Reasoning and Computer Aptitude.
- Crosswalk: CWC "Reasoning" and the UPPSC/RPSC General Studies "Logical Reasoning" topic link to GA/Analytical Aptitude, so full tests for those papers can use the reasoning bank (all 70 fit GA, CWC Reasoning, UPPSC GS and RPSC GS). BPSC's general knowledge syllabus has no reasoning topic, so it gets none.
- The owner sent four SSC-style general intelligence shifts of 25 (a coaching institute's copy: our own wording and solutions, no branding; the file stays private). 70 published as `GARS-Q001`–`Q070`, tagged GATE AG, CWC MT, BPSC AE, UPPSC AE and RPSC AE. Every key was checked and all were right.
- Left out (29): all the questions that need a figure the file does not have (paper folding, mirror images, figure series, embedded figures, dice, counting triangles, Venn diagrams).
- Tests (published): Reasoning practice test 1–4 (GATE AG), GATE marking, 1 min a question, in the GATE AG pack; Reasoning practice test 1–4 (CWC MT), −¼ marking, 14 min each, in the CWC MT pack.

### 2026-12-17 — 372 more General Awareness questions (GAW2), 16 CWC practice tests, and state GK papers linked

- Crosswalk (`app/seed/crosswalk.py`): `GEN_AWARENESS` is now a reference subject, and the state exams' general knowledge papers link to its topics: BPSC General Knowledge, UPPSC General Knowledge and General Studies, RPSC General Studies, and the shared General Studies subject. State tests built from the whole bank can now use the general awareness questions (all 515 fit each of these papers); GATE and ICAR tests do not pick them up.
- The owner sent 16 more sets of 25 SSC-style general awareness questions (the same coaching institute's copy: facts only, our own wording, no branding; the file stays private). 372 published as `GAW2-Q001`–`Q372`, tagged CWC MT, BPSC AE, UPPSC AE and RPSC AE. The first batch (`GAW-Q…`) was tagged for the three state exams too.
- Left out (28): 10 with the match table or question text missing; 12 repeats of a question already in the bank or in the batch; 6 with doubtful or unverifiable keys (e.g. the Sikkim "Mero Rukh Mero Santati" scheme plants 108 trees, not an option; banks lend to SHGs as groups, not to members). Fixed: an option that made a second answer right (silver chloride); Girija Devi was a thumri singer, not ghazal; Bhimsen Joshi was not the first vocalist with a Bharat Ratna (M. S. Subbulakshmi, 1998), question reworded; garbled options (Khudai Khidmatgar); the 1791 Benares college was the Sanskrit College. Solutions written for all.
- **General Awareness practice test 7–22 (CWC MT)**: 21–25 questions each, CWC timing, 1 mark, −1/4, in the CWC MT (Technical) pack.

### 2026-12-17 — 143 General Awareness questions (GAW) and six CWC practice tests

- Catalogue: **General Awareness** (`GEN_AWARENESS`, the CWC MT section) gets topics: History, Geography, Indian Polity, Economy and Government Schemes, General Science, Art, Culture and Festivals, Sports, and Awards, Books and Personalities (`app/seed/data.py`).
- The owner sent six sets of 25 SSC-style general awareness questions (a coaching institute's typed copy). Only the facts were used: questions reworded in our own words, no branding or links, and the file stays private (`paper/bank/`). 143 published as `GAW-Q001`–`Q143` for CWC MT (Technical).
- Left out (7): one needs a missing figure; one repeats another question; one has three right answers (Jhelum, Indus and Ravi all flow from India into Pakistan); one where the textbook and measured salinity figures disagree (Dead Sea vs Lake Van); three whose facts could not be checked (an award year, a state unemployment ranking, an awarding state). Fixed: the "monoecious" question (the key described a bisexual flower; options rewritten); the first men's Asia Cup (1982) was won by Pakistan, so the question now asks about the first Asian Champions Trophy (2011, India). Solutions written for all; options shuffled (key A 43, B 34, C 37, D 29).
- **General Awareness practice test 1–6 (CWC MT)**: 23–25 questions each, CWC timing (20 questions in 15 minutes), 1 mark, −1/4, in the CWC MT (Technical) pack. CWC full tests can draw on them for the General Awareness section.
- Note: the state exams' GK papers (BPSC, UPPSC, RPSC) are separate subjects and do not draw on these questions.

### 2026-12-17 — 195 more General English questions (GAEN3) and four practice tests

- Third English file from the owner (200 questions). 195 published as `GAEN3-Q001`–`Q195`, GA › Verbal Aptitude, GATE AG only. Left out: three ordering questions whose sentences were missing or cut short, one antonym with two arguable answers ("forgive": requite / loathe), and a repeat of the "flour" homophone.
- Fixed: one wrong key (the "world tour … seasick" ordering is D B C A, not B A D C); a cloze set where three questions showed "company", the answer to another; a passive-voice question now carries the full sentence its options use; context added to a cloze question whose passage was missing; "Greenbalt" → Greenblatt; underlined words in bold; solutions written for all. Options shuffled (key A 44, B 55, C 53, D 43). No repeats of questions already in the bank.
- **General English practice test 12–15 (GATE AG)**: 49, 49, 49 and 48 questions, one minute each, 1 mark, −1/3, in the GATE AG pack.

### 2026-12-17 — 295 more General English questions (GAEN2) and six practice tests

- The owner sent a second English file of 300 questions. 295 published as `GAEN2-Q001`–`Q295` under **GA › Verbal Aptitude** (its nine subtopics; homophones under vocabulary, phrasal verbs under idioms), GATE AG only, like the first set. Left out: one whose underlined part was lost and whose key is doubtful, one where no option keeps the meaning, two whose keys are wrong or unclear ("a jaundiced eye", the antonym of "jibes"), and one whose sentence was missing.
- Fixed: underlined and italicised words now in bold; "Fill blank n" items turned into self-contained sentences, and two cloze pairs reworded so neither gives away the other's answer; one key changed ("suggested him to apply" is ungrammatical, so the answer is now "encouraged"); typos in options ("Polem ist", "OS PQR"); a missing sentence in an ordering question; short solutions written for all 295 (the file only said "As per answer key"). Options shuffled (key A 77, B 61, C 72, D 85).
- Duplicate check against the 259 verbal questions already in the bank: none repeated. "Pugnacious" is asked again, with different options.
- **General English practice test 6–11 (GATE AG)**: 49, 50, 50, 50, 49 and 47 questions, one minute each, 1 mark, −1/3, in the GATE AG pack.

### 2026-12-17 — 221 General English questions (GAEN) and five practice tests

- Catalogue: **GA › Verbal Aptitude** gets nine subtopics (synonyms and antonyms; one-word substitution and vocabulary; idioms and phrases; spelling; grammar and error spotting; sentence improvement; active and passive voice; fill in the blanks and cloze; sentence and paragraph arrangement) in `app/seed/data.py`. The 38 verbal questions already there stay on the topic itself.
- The owner sent 225 English questions in five files. 221 published as `GAEN-Q001`–`Q221` for GATE AG (General Aptitude). Not tagged ICAR PG: its papers have no English section. Left out: a question no option fits, one whose sentence parts were missing, one with two misspelt words, and one with two fitting answers. Fixed: "underlined" words now in bold (the underline did not survive); a spelling question whose options were just "A B C D"; an offensive distractor replaced; cloze questions reworded so one question's text does not give away another's answer; "Fill blank n" made "Fill in the blank" (the passage is not shown); options shuffled (key A 42, B 48, C 60, D 71).
- **General English practice test 1–5 (GATE AG)**: 48, 49, 49, 50 and 25 questions, one minute each, 1 mark, −1/3, in the GATE AG pack. GATE full tests can draw on them for the General Aptitude section.

### 2026-12-17 — River Morphology topic; 49 Kosi and Brahmaputra questions (SWRM) and a practice test

- New catalogue topic **SWCE › River Morphology** (subtopics *Kosi river*, *Brahmaputra river*) in `app/seed/data.py`, applied with `python -m app.seed.run`. It is a GATE/ICAR reference-subject topic, so whole-bank GATE AG and ICAR PG full tests can draw on it; the state exams' syllabi are not linked to it, so their full tests do not.
- The owner sent 50 questions on the morphology of the Kosi and the Brahmaputra, written from a textbook chapter. 49 published as `SWRM-Q001`–`Q049` (46 MCQ, 3 NAT) for GATE AG and ICAR PG. Left out: one made-up calculation (0.297 m³/s/km² × 510,450 km² gives twice the largest flood ever recorded). Fixed: one answer key was "1150" instead of a letter; the Bhutan-share calculation (areas were ten times too small, and the remainder is Bhutan plus Bangladesh: now 45,000 of 580,000 km² ≈ 7.8%); the Saptakosi explanation (seven Himalayan streams, not the plains rivers); Majuli's spelling; the geometric standard deviation turned into a calculation; options shuffled (the file's key was nearly always C).
- **Kosi and Brahmaputra river morphology practice test (GATE AG)**: 49 questions, 136 min, GATE marking, in the GATE AG pack.

### 2026-12-17 — 48 soil erosion and sediment yield questions (SWES) and a topic-wise practice test

- The owner sent 50 questions on soil erosion and sediment yield, written from a textbook chapter. 48 published as `SWES-Q001`–`Q048` (45 MCQ, 3 NAT), SWCE › Soil and Water Erosion (subtopics: erosion types and factors; mechanics of erosion; soil loss estimation), for GATE AG and ICAR PG.
- Two answers were wrong and were corrected: the slope-steepness question (the formula given is $LS/\sqrt{\lambda}$; on the 9% unit plot $S$ must be 1, so it now asks $LS$ on the unit plot = 1.0, where the file had 0.118) and the Garde–Kothyari calculation (0.059 cm, where the file had 0.0079 cm). Also fixed: a Wischmeier–Smith option that was the same equation in other units (two right answers), "erodibility decreases with particle size" limited to non-cohesive particles, references to the book's "Table 3.x" removed, options shuffled (the key is spread over A–D), and the Fournier options written in words (p²/P and P²/p count as the same text). Left out: a value read off one table of the book, and "RUSLE R relates to EI15" (RUSLE keeps EI30), held until the owner checks the book.
- **Soil erosion and sediment yield practice test (GATE AG)**: 48 questions, 133 min, GATE marking, in the GATE AG pack.
- The full-length test builder (whole bank, matched by syllabus) can now pick the SWDB, SWDB2 and SWES questions: GATE AG all 125; ICAR PG, BPSC, RPSC and UPPSC 105 (MCQ only, as their patterns have no NAT).

### 2026-12-17 — 67 more drainage-basin questions (SWDB2) and two topic-wise practice tests

- The owner sent 75 more questions on drainage basins and channel networks, written from a textbook chapter (introduction, drainage patterns and texture, stream order, Horton's laws, basin area and shape, lithology, vegetation, drainage density, relief, basin hydrology, random walk model). 67 were published as `SWDB2-Q001`–`Q067` (52 MCQ, 15 NAT), SWCE › Watershed Management › Watershed characterization, for GATE AG and ICAR PG.
- Left out: 6 repeats of the SWDB set already loaded, and the two questions on Melton's relation ($F = 0.434\,D_d^2$ in the file; Melton (1958) gives 0.694), held until the owner checks the book. Fixed: the bifurcation-ratio definition (it is $N_u/N_{u+1}$, not $N_u/N_{u-1}$), a "which is dimensional" question with two dimensional options, a question that referred to "the chapter"; units written as km⁻¹, km²; options shuffled so the key is spread over A–D (the file had nearly every answer as A).
- Two topic-wise tests, published in the GATE AG pack: **Drainage basins and channel networks practice test 1** (36 questions, 100 min: introduction to basin area) and **test 2** (41 questions, 114 min: basin shape to the random walk model), with all 77 SWDB/SWDB2 questions, GATE marking. Generator: private `paper/bank/src/swce_drainage_basins2.py`.

### 2026-12-17 — 10 drainage-basin questions from the owner (SWDB set)

- The owner wrote 10 questions (8 MCQ, 2 NAT) on drainage basin morphometry from a textbook: drainage patterns, Strahler order, Horton's law of stream numbers, drainage density, constant of channel maintenance, hypsometric integral, relief ratio and the random walk model. All answers were checked and are correct; none duplicates a question in the bank.
- Before loading: the topic "Drainage Basins and Channel Networks" is not in the catalogue, so they were put under SWCE › Watershed Management › Watershed characterization (with the bank's other morphometry questions); options were reordered so the key is spread over A–D (it was only A and B); units written as km⁻¹. Published as `SWDB-Q001`–`Q010` for GATE AG and ICAR PG. The file stays in the private `paper/bank/json/`.

### 2026-12-17 — Admin guide with screenshots (private)

- A step-by-step guide for admins: log in, the admin tabs, finding a question, checking questions one by one, correcting the question, options or answer, adding a worked solution with a picture (Insert image or paste a screenshot), deleting and restoring, the full editor, test review (correct, drop, bonus), student reports, test series and what students see. Each step has a screenshot with numbered red markers that match the numbered steps.
- It contains the local admin login, so it is kept in `private_documents/admin_guide/` (git-ignored) as `index.html` (pictures inside the file) and `admin_guide.pdf`; it is not in the repository. Screenshots show no student's contacts. Nothing on the site was changed while taking them: the correction form was opened and cancelled.

### 2026-12-17 — Admin: Check questions screen, fixes from the bank, admins open every test

- **Admin → ✓ Check questions** (`/admin/questions/check`): the bank one question at a time, as students see it (rendered maths and pictures), with the correct option highlighted (or the NAT range) and the worked solution. Buttons: **It's correct, next** (C), **Correct it** (E), **Delete** (archive; restorable), Skip (→) and Back (←). Filters: not checked / checked / all, exam, subject and topic, source, type, status, words or a code prefix (`ICPGAGRON22-`, `F1FM-`). A progress bar shows how many of the matching questions are checked.
- **Correct it** changes the question text, option texts, the correct option(s) or NAT range and the solution (Insert image or paste a screenshot), with a note kept in the question's history. Saving publishes it again, copies it into every test that uses it, re-marks the attempts (students see the new solution in their result analysis) and closes open student reports, as the test review's fix did; the number of options stays the same.
- New columns `questions.checked_at` / `checked_by_id` (migration 0017). Editing a question anywhere else clears "checked". New API: `POST /admin/questions/{id}/check`, `POST /admin/questions/{id}/fix`; the list takes `checked`, `sort=code`, and returns `checked` and `matching` counts. The question list shows a ✓ checked badge, a Checked filter and the count.
- Admin question list and checker: the exam filter also finds the exam's previous-year questions (e.g. ICAR PG Agronomy papers, which keep their CWC MT tag); searching a code works for every code format, not only `AG-`.
- Admins can open and take every published test, paid ones included, without a pack (Tests → Open ↗, or "Open as a student" on a test). Their attempts count in the test's statistics like any other.
- Tests: `tests/test_question_check.py` (check/uncheck and filter, edit clears checked, code search, fix from the bank re-marks and shows the solution, admin opens a paid test while a student cannot). 220 backend tests pass.

### 2026-12-17 — Local admin account

- The owner asked for an admin login on this computer. A separate admin account was added to the local `backend/data/users.csv` (not in git) with a `.local` email, so it works only where login codes are shown on screen (development, `OTP_DELIVERY=console`) and is not removed with the `@example.com` test users. The owner's own account stays a student account. Login is by one-time code to an email or mobile number; the site has no username-and-password login.

### 2026-12-17 — ICAR PG papers of every subject moved from CWC MT to ICAR PG, listed by paper

- The 41 ICAR AIEEA PG previous-year tests of other subjects (Agronomy, Dairy Science and Technology, Entomology and Nematology, Food Science and Technology, Plant Biotechnology, Plant Sciences, Water Science and Technology) moved from CWC MT (Technical) to ICAR PG, which now has 47 papers in 8 subjects. Attempts and results stay with their tests; the tests' questions are unchanged.
- New column `mock_tests.paper` (migration 0016): which paper of the exam a previous-year test is. The migration fills it from the "ICAR AIEEA PG <paper> <year>" titles, moves those tests, moves their items from the CWC pack to the ICAR PG pack (now 47 tests) and switches off the CWC pack, now empty. The 5,200 questions of those papers now give ICAR PG as their previous-year exam; their CWC MT tag stays, so CWC topic mocks can still draw on them.
- Home page: when an exam's papers have more than one paper name, **Previous-year papers** lists one collapsible subsection per paper (paper count and years shown; the exam's own paper first and open). `/?exam=ICAR_PG` opens the page on one exam.
- Admin: "Paper" field when building or editing a previous-year test. Generating a previous-year paper with a paper name takes only that paper's questions (matched as a whole word in the question reference, so "Paper I" is not "Paper II"); without one, an exam's own paper (references with no paper name) if it has any, else all, as before for BPSC. Test: `tests/test_paper_filter.py`.
- Free tests re-chosen with `--one-free-per-section`: ICAR PG keeps Agricultural Engineering 2024 free; Dairy Science and Technology 2024 (CWC's free paper before) is now in the pack. CWC MT has no tests for now.

### 2026-12-17 — Topic-wise practice questions from books/f1

- New practice sets written in our own words from the topics in `books/f1` (open item 50): farm machinery 83 (tillage, sowing, spraying, earth moving, costs, materials), groundwater, wells and pumps 61, heat and mass transfer 60, hydrology and watershed characteristics 48, sprinkler and micro irrigation 45, renewable power and electrical machines 62, watershed planning and erosion 42, post-harvest engineering 37 (cleaning, size reduction, conveying, drying, milling, oil extraction), tractor systems 52 (transmission, clutch, steering, hydraulics, hitch, traction, stability, noise) and farm structures, storage and RCC design 52: 542 questions (418 MCQ, 124 NAT), published, tagged GATE AG, ICAR PG, BPSC AE, RPSC AE and UPPSC AE (water topics also CWC MT).
- Duplicate check: each stem compared with the whole bank (about 7,600 questions) and with the other new sets, first by close wording and then by a looser word-overlap pass whose hits were read by hand. 21 questions that repeated a fact already tested were dropped; look-alikes that ask something different, or numericals with new data, were kept. Sets that had a duplicate removed after loading were deleted and reloaded (none was yet used in a test), so codes stay sequential.
- Catalogue: new Renewable Energy topic "Hydro, Tidal, Ocean and Hydrogen Energy" (small hydro, tidal and wave, OTEC, MHD, hydrogen and fuel cells) in `backend/app/seed/data.py`; the seed was re-run.
- The scans were read on this machine with macOS text recognition; the books and the question scripts stay private (`books/`, `paper/bank/`).

### 2026-12-17 — CWC MT bank: OCR look-alike letters fixed

- Four loaded ICAR PG questions carried OCR look-alike letters (Cyrillic "СаСОз" for CaCO₃; Turkish dotless ı/İ in "glutamıne", "sİRNA", "Spadıx"), and two stems said "oppropriate". Fixed in the bank (Agronomy 2021 Q.45 and Q.116, Plant Biotechnology 2023 Q.20, Plant Sciences 2023 Q.68 and Q.118) and in the private paper files. The paper build now maps look-alike letters to Latin and stops if any Cyrillic is left, so this cannot recur. A scan of the whole bank found no others.

### 2026-12-16 — Admin test review page; one free test per section after login

- **Admin → Tests → Review** (`/admin/tests/<id>/review`): schedule (published, opens, answers shown, free or paid), attempt stats (finished, taking it now, average and highest score), and every question with its options and correct answer, NAT range, solution, marks, % of students correct, and open reports. Filters: reported, few got it right, no solution, bank has a newer version, dropped or bonus; section and text search.
- Fix a question inline (text, options, answer, NAT range, solution); the fix goes to the question bank, is published again and copied into every published test that uses it, and finished attempts are re-marked. Open reports can be closed with a reply.
- Remove a faulty question from a test students have taken: **drop** (out of the paper and the marking) or **bonus** (full marks to everyone), or restore it. In a draft test, drop simply removes it. Migration 0015 adds `removal`, `removed_at` and `removed_note` to `mock_test_questions`; students' result pages flag bonus questions.
- Solutions and questions accept pasted screenshots (Ctrl/Cmd+V) as well as **Insert image**; the image field is now a shared component (`components/RichField.tsx`).
- Tests list: new Schedule column (opens / answers shown) and a Review link. The **Make free demo** button is gone.
- Free tests: the 20/10-question demos are replaced by one complete free test per section for each exam, listed on **Free tests** (`/demo`) after login (logged-out visitors are asked to log in). New command options `--one-free-per-section` and `--retire-demos` in `app.mocktests.demo`. Dev database: 25 demos archived, 11 tests changed free/paid, CWC MT pack created (₹499).
- Site wording updated from "free demo" to "free tests". Tests: 213 passed.

### 2026-12-16 — CWC MT question bank from ICAR AIEEA PG papers (all 41 loaded 2026-12-17)

- 41 ICAR AIEEA PG papers (2019–2024: Agronomy, Dairy, Entomology and Nematology, Food Science, Plant Biotechnology, Plant Sciences, Water Science) are being added for CWC MT (Technical) as previous-year tests and bank questions. Each question is tagged to the CWC syllabus where it fits; the rest go to new subjects.
- New subjects in the seed: Plant Sciences, Dairy Science and Technology, Food Science and Technology, General Agricultural Science (with topics).
- PDF to JSON tool: new `--question-images` mode for NTA papers where each question is a picture (macOS text recognition, runs locally).
- Loaded so far: Dairy Science and Technology 2023, Entomology and Nematology 2023, Food Science and Technology 2023, Plant Biotechnology 2023, Plant Sciences 2023, Agronomy 2023: all six 2023 papers; Dairy Science and Technology 2024 (now CWC's free previous-year paper, the newest), Entomology and Nematology 2024, Food Science and Technology 2024, Plant Biotechnology 2024, Plant Sciences 2024, Agronomy 2024: all twelve 2023 and 2024 papers; Water Science and Technology 2019 (160 questions, 150 minutes), 2020, 2021 and 2022; Agronomy 2019 (160 questions, 150 minutes), 2020, 2021 and 2022; Dairy Science and Technology 2019 (160 questions, 150 minutes), 2020, 2021 and 2022; Entomology and Nematology 2019 (160 questions, 150 minutes), 2020, 2021 and 2022; Food Science and Technology 2019 (160 questions, 150 minutes), 2020, 2021 and 2022; Plant Biotechnology 2019 (160 questions, 150 minutes), 2020, 2021 and 2022; Plant Sciences 2019 (160 questions, 150 minutes), 2020 shift 1 and shift 2, 2021 and 2022 (120 questions each unless noted; +4/−1; scores checked: full marks with our answers, −1 each when all are wrong).
- All 41 papers loaded (2026-12-17): the CWC MT pack now holds 41 previous-year tests.
- No answer keys come with these papers: answers and explanations are by our team (see open item 48).

### 2026-12-16 — Report a question; full mock tests follow subject weightage

- **Report a problem** on every question, during a test and in the result review: reason (question not clear / option wrong, missing or repeated / correct answer wrong / something else) and a comment (up to 1000 characters; needed for "something else"). One report per student per question (sending again updates it). The student sees its status and the admin's reply next to the question. Table `question_reports` (migration 0014); APIs `POST /attempts/{id}/questions/{qid}/report`, `GET /attempts/{id}/reports`; rate-limited (20 a minute per address).
- **Admin → Reports**: open / fixed / no change needed / all, filter by reason, reporter, test and question number, how many students reported the same question; reply, close or reopen. The question editor shows its reports and **Apply fix to published tests**: published tests keep a frozen copy, so after correcting and publishing the question this copies it into every published test (and demo) using it, re-marks finished attempts and closes the open reports as fixed. Refused while the question is in review, and skipped for a test when the type or number of options changed (students' choices are option positions).
- **Weightage in generated full-length tests**: inside each section, every subject with a weightage gets its share (weight × paper marks ÷ section marks, largest-remainder rounding), picked at random over its topics from the whole bank; unweighted subjects share the rest; a subject that runs short is filled from the section's others, with a warning. CWC MT Professional Knowledge now gives Basic Agriculture 30, Biotechnology 20, Entomology 30, Chemistry 20 questions; GATE AG technical section Engineering Mathematics 8 of 55. Options `use_weightage` (default on; checkbox in Build a test) and `weightage` (own shares). Questions loaded from every paper JSON are in the bank and are drawn this way by syllabus topic.
- 9 new tests (`test_question_reports.py`, `test_weightage.py`); 207 pass. Checked live: a throwaway student reported a question of the ICAR 2019 demo through the site proxy; the check account and its report were removed afterwards.

### 2026-12-16 — PDF to JSON with Docling

- New tool `tools/pdf_to_json/convert.py`: reads a question-paper PDF with [Docling](https://github.com/docling-project/docling) (layout + OCR, Apple Vision OCR on a Mac, all local) and writes a **draft** paper JSON for the paper loader, with `warnings` on every question that needs a look (answer missing, option count, maths, figures, guessed question numbers). Handles NTA papers (2023-on and up-to-2022 layouts) and printed papers with `12.` / `(a)` numbering and printed answers.
- Measured on hand-checked papers: ICAR PG 2024 found 120/120 questions, 106 with all options right; ICAR PG 2019 160/160, 129 with all options right; an OPSC printed paper read questions, options and answers cleanly. Maths and match-the-list tables still need fixing by hand (flagged). A filled-in draft passes the loader's dry run.
- Kept separate from the backend (own `requirements.txt`, Python 3.14): Docling brings PyTorch, which the server does not need. MinerU was not used: AGPL-3.0 licence and much heavier. See `tools/pdf_to_json/README.md`.

### 2026-12-16 — ICAR AIEEA PG Agricultural Engineering papers 2019–2024

- Six previous-year papers loaded as tests: 2019 (160 questions, 150 min, 640 marks) and 2020–2024 (120 questions, 120 min, 480 marks each), +4 / −1 marking, English only, figures included. Answers and explanations are our own (open item 45 lists judgment calls, question fixes and misprints).
- Every paper passed the render check (no broken maths or figures) and a scoring check (all correct = full marks, all wrong = −¼ of full marks); the check accounts were removed afterwards.
- Each has a free 20-question demo; the full papers are paid and in the new **ICAR PG complete pack** (₹499, 1 year).
- ICAR PG pattern's theory/numerical share set to **18%** (measured: 111 of 600 questions in 2020–2024 need a calculation; 123 of 760 including 2019).
- Paper loader: `--dry-run` now also applies the same structure checks as saving (e.g. two options with the same text), so such problems show before loading.

### 2026-12-16 — Free demo tests; full tests need a pack

- **Free demo of every test**: a separate free test with 20 questions of a previous-year paper or full mock (10 of a topic test), spread over the sections and evenly through the paper, same marks and marking, time cut in proportion (rounded up to 5 min). Linked to its full test by `mock_tests.demo_of_id` (migration 0013). Built by `app/mocktests/demo.py`; admins can make or refresh one with **Make free demo** on a published test (`POST /admin/tests/{id}/demo`). A demo students have taken is never changed; archiving or unpublishing the full test archives its demo.
- **Full tests are paid**: all 19 tests were made paid and put in one pack per exam: *GATE AG complete pack* (14 tests), *BPSC AE complete pack* (4), *RPSC AAE complete pack* (1), each ₹499 for 1 year. `python -m app.mocktests.demo --all --paid --packs 499` does all of this and keeps packs up to date (open item 44).
- **New page `/demo` (🎁 Free demo in the menu)**: pick an exam, see its pack and price, filter by previous-year papers / full-length / topic-wise, and for every test a **Try free** demo button and a 🔒 **Unlock · ₹499** button.
- Demos are not listed on their own; they appear on their full test everywhere: home page (paper rows and test tiles have *Free demo* and *Full test · ₹499* buttons), student test list (*Free demo* on locked tests), the locked test page (*Unlock* or *Try the free demo*), the demo's own page (banner with its full test and price), and the demo's result (*See the full test*).
- APIs: `TestCard.demo`, `TestInfo.full_test`, `Result.full_test_slug`, public `catalog/tests` adds `demo` and `unlock_with`. 6 new tests (`tests/test_demo_tests.py`); 198 pass.

### 2026-12-16 — Home page made interactive

- **Pick your exam once**: an "I am preparing for" bar (stays at the top while scrolling, remembered on the device) switches the whole page to that exam.
- **Section 1** for the chosen exam: *Exam at a glance* (questions, marks, time, negative marking per paper), the syllabus as expandable subjects with a live **topic search**, and its previous-year papers as clickable rows (latest five, "Show all").
- **Section 2**: Full-length / Topic-wise switch with counts; topic tests have a search box and subject filters. Empty states point to what is available instead.
- **Compare exams** table: all exams side by side; clicking a row switches the page to it.
- Phone menu (☰) in the header, back-to-top button, hover and fade effects (switched off for users who prefer reduced motion). "What we provide" cards link to their sections.

### 2026-12-16 — New home page and site footer

- The home page now says what the site offers (syllabus and pattern, previous-year papers, mock tests, result analysis), with live counts, and has two numbered sections:
  1. **Syllabus & previous-year papers**: a card per exam with its syllabus link and every past paper as a year chip (e.g. 2023 · Paper II) that opens the test.
  2. **Mock tests**: pick an exam, then **Full-length test** or **Topic-wise test**; topic tests are grouped by subject. When an exam has no tests of a type yet, it says so and offers its past papers.
  Then a short "How it works" with a sign-up button.
- New public endpoint `GET /api/v1/catalog/tests` (no sign-in): published, released tests with title, kind, size, year and subject/topic, never the questions. Taking a test still needs an account (the test pages send visitors to log in first).
- Every page has a footer with links and **contact details**, read from `CONTACT_*` environment variables when the page is served, so they stay out of the public repo (open item 42). The header links now go to the two home sections.
- Checked on desktop and at 375 px phone width (no sideways scrolling); 192 backend tests pass.

### 2026-12-16 — RPSC Assistant Agriculture Engineer 2026 paper

- The RPSC AE 2026 question paper (150 MCQs, 1 mark each, 2 h 30 min, one-third negative marking) is in the bank as previous-year questions (`RPSCAE26-Q1`–`Q150`), mapped to the seven RPSC syllabus units, and published as a **free** full-length test. Answers and explanations are our own (open item 41).
- Checked: loader dry run, formula rendering (0 problems), and a full sitting through the API: 150/150 with every answer right, −50 with every answer wrong.
- 4 of the 150 questions need a calculation, so the RPSC pattern's theory/numerical share is set to **3%** (`numerical_percent` in `app/seed/data.py`). Generated RPSC tests now keep that mix. Q.32, 54 and 87 are marked theory by hand (the detector took their numbers for working).
- The paper's source files stay private in `paper/rajasthanpcs/` (git-ignored), like the GATE and BPSC papers.

### 2026-12-16 — Theory and numerical questions; tests keep a set mix

- Each question is now **theory** or **numerical** (answering needs a calculation): new `questions.is_numerical` (migration 0012, which also classifies existing questions). NAT questions are always numerical. MCQ/MSQ are detected by `app/questions/nature.py`: the stem needs mathematical working (matrix, integral, limit, series, derivative), or it gives at least two values and either most options are values ("4.95 m³/s", "0.35 and 7373") or it asks to calculate. A single number in the stem is treated as recall, and options like "1 and 2 only" or "P-3, Q-2" are choices, not values.
- Admins can set it: **Kind** in the question editor (Detect automatically / Theory / Numerical), a `kind` column in CSV/Excel/JSON imports (theory or numerical; blank = detect), and `kind` in the paper and set loaders. The question list shows it and has a Theory/Numerical filter (`numerical=true|false` on `GET /admin/questions`).
- **Test generation keeps the mix**: a pattern (or one of its sections) can set `numerical_percent` in its blueprint, and the Build-a-test form has **Theory / numerical mix**: as in the exam pattern, any mix, or a set share (e.g. 20% numerical, 80% theory). Subject and topic tests use the share of the pattern section that holds their subject. If one kind runs short, the other fills the gap and a warning gives the actual mix. The test page shows each section's theory/numerical counts. API: `numerical_percent` and `use_pattern_mix` on `POST /admin/tests/generate`.
- Measured on the loaded past papers: GATE AG 2012–2022 is about 70% numerical every year (General Aptitude about 34%, technical section about 78%); BPSC AE 2023 is about 6% numerical. Pattern defaults set from these: GATE GA 30%, GATE technical 80%, BPSC 5%. Dry run: full GATE, BPSC and RPSC (with 20% asked) papers come out at exactly the target mix.
- Tests: new `tests/test_question_kind.py` (detection cases, editor override, NAT always numerical, list filter, import `kind` check, generator mix with pattern/section share, any mix and shortfall warning). 191 passed.


### 2026-12-16 — Tests drawn from the whole question bank, matched by syllabus; 157 new questions

- **Syllabus crosswalk**: new `topic_links` table (migration 0011) and `backend/app/seed/crosswalk.py`, which links each topic of BPSC Papers 1–2, the seven RPSC units and UPPSC Engineering Aptitude to the GATE/ICAR topics or subtopics it covers. The seed rebuilds the links and stops on any unknown topic.
- **Test generation** (Admin → Tests → Build a test) now uses the **whole bank by default**: GATE and state PSC previous-year questions and new questions all qualify when their topic falls within the target exam's syllabus. A question is included when everything its topic covers lies inside what the test's topic, subject or section covers, so a BPSC hydrology question can go into a GATE SWCE test, but a BPSC workshop question never goes into GATE. Only the question types the pattern allows are used (BPSC, RPSC and ICAR are MCQ-only, so GATE NAT/MSQ questions stay out). Subject tests spread questions across topics. The draft says how many questions came from other exams' banks. New options: untick "Use the whole question bank" for the old behaviour (only questions tagged for the exam), and "Avoid questions already in" a test series, so a new test in a series does not repeat questions. API: `whole_bank`, `question_types`, `avoid_series_id` on `POST /admin/tests/generate`.
- **BPSC patterns**: Agricultural Engineering Paper 1 and Paper 2 (from the 2023 booklets, unverified), so full BPSC papers can be generated. Dry run on the current bank: both BPSC papers fill all 100 questions (about half from GATE), and RPSC (150) and ICAR PG (120) papers, which had no questions of their own, now fill completely.
- **157 new questions** (101 MCQ, 56 NAT) written in our own words from the study material in `books/`, tagged GATE AG, ICAR PG, BPSC AE and RPSC AE, all with worked solutions; NAT answers are computed in the source scripts. Loaded with the new `python -m app.questions.set_loader <file.json> [--publish] [--dry-run]` (for question sets that are not past papers; no test is built). Every stem, option and solution passed the maths-rendering check.
- Six free topic practice tests published (item 39).
- Tests: 2 new (cross-exam selection, question-type filter, BPSC paper marks, series avoidance); BPSC catalogue test updated for the new patterns. 178 passed. `books/` added to `.gitignore`.


### 2026-12-16 — BPSC AE 2023 previous-year papers

- Loaded and published, both free: **BPSC AE 2023 Paper I** and **Paper II** (Agricultural Engineering, booklet series A): 100 MCQs each, 2 marks each, 2 hours, no negative marking. Questions transcribed in English with LaTeX maths and tables, tagged to the BPSC Paper 1 / Paper 2 syllabus topics.
- No official key was available, so the answers and a short explanation for each question were prepared by our team; each solution and the test instructions say so (item 36).
- `paper_loader`: an exam with several papers a year is now told apart by the test title; a paper file can set `marking_scheme`, `instructions` and `reference_prefix` (e.g. "Paper I, Q.12").
- Checked: all stems, options and explanations render; a throwaway student sat both tests through the API (200/200 with the answers, 0 with all wrong as there is no negative marking) and was removed afterwards.

### 2026-12-16 — GATE AG previous-year papers as mock tests

- New `backend/app/questions/paper_loader.py`: `python -m app.questions.paper_loader <paper.json> [--publish] [--free] [--dry-run]`. It reads a transcribed paper (questions, official key, figure crops), crops figures from the PDF (pen marks/annotations ignored), validates every question with the importer, adds new ones to the bank (codes `GATEAG<yy>-Q<nn>`, existing codes skipped), publishes them and builds a "GATE AG <year> previous-year paper" test (General Aptitude Q.1–10, Agricultural Engineering Q.11–65, GATE marking). Authorship falls back to a fixed importer id when there is no admin account.
- Loaded and published, all free: **2022, 2021, 2020, 2019, 2018, 2017, 2016, 2015, 2014, 2012** — 646 questions with LaTeX maths, tables and cropped figures, each tagged with subject, topic and subtopic. Answers, types and marks come only from the official keys (2015 from the official response sheet ticks).
- Checked per paper: every question renders without KaTeX/Markdown errors, the figure crops were looked at, and a throwaway student sat each test through the API with the official answers (full marks every time) and with wrong answers (−1/3 per MCQ mark as expected). The throwaway accounts and their attempts were removed afterwards.
- The transcriptions and the papers stay in `paper/` (git-ignored, not in this public repository).
- Not loaded: 2007–2011 and 2013 (no answer key in the PDFs; item 32). Known limits in item 35.

### 2026-12-16 — Week 8: deployment and testing

**Added**
- **Production stack** `docker-compose.prod.yml`: Caddy (automatic HTTPS for the domain, HSTS,
  HTTP→HTTPS, `www` redirect), Next.js, FastAPI (3 workers, health check, migrations + seed on
  start), PostgreSQL 16 (not exposed), and a backup service. `.dockerignore` files keep `.env`,
  `data/` and tests out of the images. Env examples in `deploy/` (filled copies are git-ignored).
- **Backups**: `deploy/backup.sh` (daily `pg_dump` checked readable + app data archive, 14-day
  retention) and `deploy/restore.sh` (restores into a new database, swaps only on success, keeps
  the old one). Round trip tested on PostgreSQL: identical migration version and row counts.
- **OTP by email** (`OTP_DELIVERY=email`, any SMTP server); production refuses to start without it.
  Mobile-number logins receive the code at the registered email until SMS is added.
- **Security**: per-IP rate limits (login/OTP, orders and payments, test starts, uploads),
  security headers on the API and the website (CSP allowing only our scripts and Razorpay, no
  framing, nosniff, `no-store` on API responses, no `X-Powered-By`), API docs hidden in production.
- **Tests (176 in total, up from 141)**: security tests walk every API route (login required, admin
  only), rate limiting, headers; recovery tests (browser crash and resume, switching device,
  offline answers sent with Submit, lost submit response retried, two tabs, late submit after
  the grace period); OTP shared between worker processes; email OTP sender.
- `deploy/smoke_test.py`: checks a deployed site from outside (HTTPS, headers, pages, public API,
  protected API, webhook signature, no simulated payments). Passes against the local build.
- `loadtest/exam_rush.py`: N students start the same test at once, autosave, submit, open results.
- `docs/deployment.md`: VPS, DNS/HTTPS, SMTP, Razorpay, Google Drive token, start/update, backups
  and restore, security measures, load-test results, beta-launch checklist.

**Fixed (found by the load test)**
- Deadlock under a burst: worker threads waited for database connections that were only returned by
  request clean-ups waiting for a free thread → 30 s timeouts. Requests in progress are now limited to
  the connection pool and sessions close on the event loop. 200 students: 28 failures → 0.
- The accounts CSV was parsed on every request: now cached until the file changes.
- Result page loaded every student's answers: question statistics are now summed by PostgreSQL.
  Submit p50 at 500 simultaneous students: 2.9 s → 0.25 s.
- Pending OTPs lived in one worker's memory, so with several workers a code could be checked by a
  worker that never issued it: they are now in a shared, locked file (`data/otp_state.json`, hashes only).

**Load test** (laptop, 4 API workers): 500 students starting together all finished with no server errors;
start test p95 0.88 s, autosave p95 0.38 s, submit p95 0.56 s. Details in docs/deployment.md §7.

**Security check**: `pip-audit` no known vulnerabilities; `npm audit` PostCSS advisories via Next.js 15
(build-time only; item 14).

### 2026-12-16 — Week 7: test series and payments

**Added**
- **Test series** (`/admin/series`): tests for one exam, price, validity in days, tests can open on
  a date, on sale or hidden; warnings for unpublished or other-exam tests; cannot delete a series
  that has orders. Public catalogue `/series` filtered by exam, and a page per series.
- **Free demo tests**: tests marked Free are open to every signed-in student. Other tests show a lock
  and "Unlock with <series> (₹…)"; starting one without access is refused (an attempt already
  running can always be finished).
- **Razorpay**: server creates the order → Razorpay Checkout → the server verifies the signature,
  fetches the payment (captures it if only authorised) and checks order and amount before giving
  access. Signed webhooks (`payment.captured`, `order.paid`, `payment.failed`, refunds) are stored
  once and give access even if the browser never returns; refunds end access.
- Double-clicked Buy makes one order (idempotency key). Buying again while access is valid adds the
  days to the current end date. Order history keeps the series name and validity at the time of sale.
- **Coupons** (`/admin/sales`): percent or rupees, maximum discount, minimum price, one series or
  all, number of uses, end date, one use per student; a 100% coupon gives access without payment.
- **Purchases** (`/student/purchases`): access with days left (renew/extend), payment history with
  payment IDs and failure reasons. Dashboard shows "My test series".
- **Admin sales**: revenue, paid/unpaid/failed/refunded orders, students with access, order list,
  give access by email or mobile (days added to any current access, reason logged), end access.
- Development: simulated gateway with a "Simulate payment (dev)" button; impossible in production
  (startup check requires Razorpay and all three keys).
- Migration 0010: orders and entitlements use CSV user ids, entitlement notes, order snapshot columns.
- 18 commerce tests, including the real Razorpay client against a mocked Razorpay API (signature,
  capture, wrong amount, webhook duplicates, failure, refund, API errors).

**Checked end to end** through the website: series ₹499 with a 20% coupon charged ₹399.20, the paid
test locked before and open after, free demo open, sales figures updated, all new pages load.

### 2026-12-15 — Google Drive as document storage

**Added**
- Documents (papers, answer keys, notes) can be stored in a Google Drive folder: set
  `DOCUMENTS_STORAGE=gdrive` and `GDRIVE_FOLDER_ID` in `backend/.env`. Upload, view, extract questions
  and delete work the same; files are still served only to admins, through the app.
- `python -m app.gdrive_auth <client_secret.json>`: one-time Google sign-in that saves the login to
  `backend/data/gdrive_token.json` (owner-only file permissions), checks the folder can be written,
  and warns if the folder is shared with anyone who has the link.
- Files uploaded before switching stay readable (keys tell where each file is). Clear errors when the
  Drive login expires; a failed upload saves nothing.
- `docs/google-drive-storage.md` (setup), settings in `.env.example`, backend package `httpx`.
- 4 new tests against a fake Drive API (141 in total).
- The owner's folder id is kept in `backend/.env` only (git-ignored), not in this public repository.
  Connected the same day: new documents now go to the owner's Drive folder (open item 25).


### 2026-12-15 — Mock test engine and results (Weeks 4–6)

**Added — building tests (admin, `/admin/tests`, new "Tests" tab)**
- "Build from the question bank" for an exam: **full-length** (follows the pattern's sections and
  spreads questions across subjects), **subject test**, **topic test** (includes subtopics) or
  **previous-year paper** (that exam and year, in question-number order). Uses published questions
  tagged for the exam; warns when there are too few, when total marks differ from the pattern, and when
  the pattern is unverified; empty sections are left out. Or start an empty test.
- Test editor: title, duration, opening time, when answers/scores are shown, free-demo label,
  instructions; sections with a marking scheme each; add published questions with a search, set marks
  and an optional negative-mark override, reorder or remove.
- Publish checks every question is published and freezes a snapshot of each one. Unpublish only before
  anyone has taken it; archive hides it from students but keeps results; delete only unused drafts.

**Added — taking a test (students)**
- `/student/tests` (by the student's chosen exams) and the dashboard show open tests with attempts,
  best score, last result and Resume.
- Instructions page with the marking for each section, then the **exam screen**:
  - server-side timer (keeps running if the page is closed), red in the last 5 minutes, automatic
    submission at zero;
  - section tabs, question palette with the usual colours (not visited, not answered, answered, marked
    for review, answered and marked), Save & next, Mark for review & next, Clear response, Previous;
  - MCQ, MSQ and NAT (number input with unit); equations and images;
  - **autosave** every 5 seconds and on every move; if the internet drops, answers are kept in the
    browser and sent when it is back; reloading or reopening resumes where the student left off;
  - submit with a summary (answered, marked, not answered, time left).
- Server rules: one running attempt per test; out-of-order saves are ignored; saves accepted until
  60 s after the deadline, then the attempt is submitted automatically (also when the student never
  returns); double submission is harmless; time per question cannot exceed the time since starting;
  nothing that reveals answers is sent while the test runs; tests appear only from their opening time.
- Marking from the frozen snapshot with the section's marking scheme: negative marks (fraction or
  fixed, or the per-question override) and MSQ partial marks where the scheme allows them.

**Added — results and analytics (Week 6)**
- Result page: score and percentage, rank and estimated percentile, accuracy, correct / wrong / partly
  correct / not answered, time taken; strong subjects (≥ 70% of the marks) and subjects to work on
  (< 40%); breakdown by section, subject (with accuracy bars) and topic, with time spent; comparison
  with other students (highest, average, average time, score distribution chart); every question with
  your answer, the correct answer, marks, your time vs the average, % of students who got it right and
  the worked solution (with equations); filters (wrong, not answered, marked...).
- Only each student's first attempt is ranked; repeat attempts show where they would place.
- Results wait for the test's answer-release time when one is set.
- `/student/performance`: tests taken, average and best score, progress chart, subject accuracy across
  all tests, every attempt with score, rank and percentile.
- Audit log records each submission.
- Migration `0009` (see docs/database.md). Tested on PostgreSQL (upgrade, downgrade, upgrade,
  `alembic check` clean).
- 16 new tests (137 in total): building, publishing and freezing, generation, paper without answers,
  marking with negative/partial marks, autosave ordering and validation, server time and automatic
  submission, abandoned attempts, double submit, opening time, answer release, rank/percentile/
  comparison, repeat attempts, performance history. End-to-end through the website: starter bank
  imported and published, GATE AG test built and published, taken by a student, result and history
  checked, all new pages load; test data removed afterwards.


### 2026-12-15 — Document library, PDF to questions, JSON import and question IDs

Follows the review of the "question data organisation" and "document storage" proposals: the parts we
agreed on.

**Added**
- **Private document library** (`/admin/documents`, new "Documents" tab): upload previous-year papers,
  answer keys and notes (PDF or Word .docx, up to 50 MB, recognised by file content), tagged by kind,
  examination, year, paper/set and notes. Search and filter by kind, exam and year; question count per
  document. Files are stored in `backend/data/documents/` under random names (never in the public repo
  or the public image folder), served to admins only with `private, no-store` and `nosniff`. The same
  file cannot be uploaded twice (SHA-256). A document that questions were made from cannot be deleted.
  Storage sits behind `app/storage.py`, so cloud storage (R2/S3) can replace the local folder later.
- **Extract questions from a PDF** (document page → "Extract questions"), using PyMuPDF:
  - finds numbered questions, options (a)/(A)/a./A., answer lines ("Answer: c", "Ans. (B)") and
    explanations; skips the cover page's numbered instructions, repeated headers/footers, page numbers
    and watermarks;
  - bilingual papers: keeps the readable English copy of each question (Hindi in legacy fonts extracts
    as unreadable text) and notes how many copies were skipped;
  - match-the-list questions keep their List-I / List-II rows in the question;
  - drops RPSC's "Question not attempted" option;
  - every question gets warnings to check: no or few options, no answer, equations or fractions that
    did not extract well, a figure on the page, garbled text, match tables; plus notes for missing
    question numbers and scanned PDFs.
  - **Review screen**: select / skip each question, edit the text, options, correct answer (MCQ, MSQ or
    NAT) and explanation, preview with equations, open the PDF at that page; choose the subject, topic,
    difficulty and exams for the batch; "Check", then "Create drafts". Questions from a question paper
    with an exam and year become previous-year questions with reference `Q.n` (and the paper/set), linked
    to the document and page. Nothing is saved until "Create drafts", and drafts still need review.
  - Tried on the three local papers: RPSC AEn 2026 (150 questions, 149 answers), BPSC 2023 Paper 1 and
    Paper 2 (100 questions each; no answers in the booklet). These papers stay out of git.
- **JSON import**: `.json` files on the Import page (a list, or `{"questions": [...]}`) in the agreed
  format (`exam`, `subject`, `topic`, `subtopic`, `type`, `question`, `options` [{key, text}],
  `correct_answer`, `numerical_answer` {min, max, unit}, `explanation`, `difficulty`, `marks`,
  `question_id`, `source` {type PYQ/original/AI, exam, year, reference}); `status` is ignored (always
  drafts). API: `POST /api/v1/admin/questions-import/json`.
- **Readable question IDs** such as `AG-SWCE-0001`: given automatically per subject, or set in the
  editor, the `question_id` column or JSON. Unique; repeated IDs in a file are errors. Shown in the list
  and editor; searching `AG-...` finds a question by ID.
- **"AI-generated" source**: option in the editor, list filter and badge, import word `AI`. An
  AI-generated question cannot be published without a worked solution.
- **Tables in questions**: Markdown tables (`| List-I | List-II |`) render in questions, options and
  solutions (remark-gfm).
- The question editor shows the source document and page, with a link to open the PDF there.
- Migration `0008`: `documents` table; `questions.code` (existing questions numbered per subject),
  `questions.source_document_id`, `questions.source_page`; `ai_generated` source. Tested on PostgreSQL
  (upgrade, downgrade, upgrade, `alembic check` clean).
- `.gitignore`: `paper/`, `private_documents/`, `uploads/` so exam papers are never pushed to the
  public repository. Setting `DOCUMENTS_DIR` (default `data/documents`, inside the backed-up data folder).
- Backend package `pymupdf`; website package `remark-gfm`.
- 16 new tests (121 in total): extraction on generated PDFs, document upload/permissions/duplicates/
  download headers/delete protection, extract → drafts linked to the document, JSON import, question IDs,
  AI-generated rule. End-to-end through the website with the RPSC paper; test data removed afterwards.

**Decided (not changed)**
- Marks and negative marks stay in each exam's marking scheme, not on each question.
- Local private storage now; Cloudflare R2/S3 at deployment (open item 17).


### 2026-12-15 — Question management (Week 3)

**Added**
- **Question bank admin** (`/admin/questions`): list with status tabs and counts, search, filters (subject, topic incl. subtopics, examination, type, difficulty, original/previous-year), pagination.
- **Question editor** (`/admin/questions/new`, `/admin/questions/{id}`):
  - MCQ (exactly one correct), MSQ (one or more correct), NAT (accepted range, optional unit); 2–8 options.
  - Markdown with LaTeX equations (`$...$`, `$$...$$`) rendered with KaTeX, live preview for question, options and solution.
  - "Insert image": PNG/JPEG/GIF/WebP up to 2 MB, recognised by file content (SVG refused), stored in `backend/data/media/`, served at `/api/v1/media/{key}` with nosniff and a locked-down CSP. Only images from this site are displayed.
  - Difficulty (easy / moderate / difficult), marks, subject, topic/subtopic, linked examinations, previous-year details (exam, year, reference), worked solution.
  - Validation shared with the importer: empty text, too few options, duplicate options, wrong number of correct answers, NAT range, topic belonging to the subject, unknown exams, previous-year details. Possible duplicates (same wording in the subject) and missing solutions are warnings.
- **Review and publishing**: Draft → Submit → In review → Publish, or Send back to draft with a required note shown to the author; Archive and Restore. Publishing needs a topic and at least one examination. Editing a published question sends it back to review. Every save keeps a full revision snapshot (history on the edit page); every status change is in the audit log.
- **CSV/Excel import** (`/admin/import`): template download, "Check file" (dry run) with errors and warnings by spreadsheet row, then import. All or nothing; imported questions are drafts. Subjects and topics by code or name; correct answers as letters (`A`, `A,C`); up to 2000 rows / 5 MB; UTF-8 CSV or .xlsx.
- **Catalogue management** (`/admin/catalog`): examinations (add, edit, hide/show, choose subjects and mark Hindi/GS as general), subjects (add, rename), topics and subtopics (add, rename, delete when unused) with question counts.
- **Starter question bank**: `question_bank/gate_ag/starter_questions.csv`, 18 original questions (MCQ, MSQ, NAT) across Engineering Mathematics and all seven GATE AG technical sections, tagged GATE AG and ICAR PG, each with a worked solution. A test checks it always imports cleanly.
- Admin tabs: Users, Questions, Import, Catalogue.
- Migration `0007`: question author/reviewer/uploader ids are CSV user ids (foreign keys to the unused `users` table removed); `questions.review_note`; `admin_edited` on examinations, subjects and topics. Tested on PostgreSQL (upgrade, downgrade, upgrade, `alembic check` clean).
- Backend packages `python-multipart`, `openpyxl`; website packages `react-markdown`, `remark-math`, `rehype-katex`, `katex` (pinned to 0.19.1, which fixes a KaTeX advisory).
- 35 new tests (105 in total). End-to-end through the website: admin login, check and import the starter file, submit and publish, image upload and display headers, template download, all admin pages, logged-out redirect. Test data removed afterwards.

**Changed**
- The seed script no longer overwrites or deletes anything changed in the admin catalogue (`admin_edited`), and never retires admin-created examinations.

**Decisions**
- Questions are edited by admins only; review is a separate step but the same admin may publish (one-person team for now).
- A published question that is edited goes back to review, so students never see an unchecked change.
- Deleting a seeded topic is temporary: the next seed run adds it back (rename it instead, or remove it from the seed data).

### 2026-12-15 — General Hindi and General Studies for every state exam

**Added**
- Every State AE exam page now ends with a **General Hindi and General Studies** section, after the technical syllabus and before the official PDF links:
  - BPSC: its own official General Hindi and General Knowledge syllabus (PDF linked).
  - RPSC: RPSC publishes no Hindi/GS syllabus for this post, so General Hindi uses the UPPSC topic list and **General Studies (Rajasthan)** uses the UPPSC General Studies topics with "History, Culture and Geography of Rajasthan" in place of the Uttar Pradesh topic. The exam description says so.
  - UPPSC: General Hindi, General Knowledge and General Studies moved to this section; Engineering Aptitude stays in the main syllabus.
- General Studies topics are defined once (`general_studies()` in the seed data) and shared by states, each adding one topic about the state.
- Migration `0006`: `examination_subjects.is_general`; tested on PostgreSQL (upgrade, downgrade, upgrade, `alembic check` clean, seed twice). Seed key `general_subjects` per exam.
- 1 new test (70 in total).

**Decisions**
- A state's own official Hindi/GS syllabus is used when it exists (BPSC); otherwise the UPPSC syllabus is the default (owner's request).
- The RPSC pattern is unchanged (150 Agriculture Engineering questions): Hindi/GS are listed for preparation only.

### 2026-12-15 — BPSC and RPSC official syllabi

**Added**
- **BPSC AE** = Bihar Agriculture Service Category-2 (Agri. Engg.), from the official syllabus PDFs (2024):
  - Agricultural Engineering Paper 1: 11 topics (fluid mechanics, soil mechanics, irrigation, drainage, groundwater and wells, land development, surveying, strength of materials, hydrology, dryland farming, soil and water conservation).
  - Agricultural Engineering Paper 2: 10 topics (engineering mechanics and thermodynamics, farm power and renewable energy, workshop, farm machinery, factory management, food processing, grain drying and storage, heat transfer, dairy and food engineering, machine design and farm structures).
  - General Hindi (standard of Bihar Board Class 10, original Hindi text kept) and General Knowledge.
  - No paper pattern yet: the PDFs do not give questions, marks or time.
- **RPSC AE** renamed to Rajasthan PSC Assistant Agriculture Engineer (Agriculture Department), from the official RPSC syllabus:
  - 7 units: Surveying, Levelling and Land Development; Soil and Water Conservation; Irrigation and Drainage; Farm Power and Machinery; Agricultural Processing; Farm Electrification and Rural Housing; Renewable Energy (including Rajasthan programmes: IWDP, DDP, RAJAD, CAD, SMAM, CHC).
  - Pattern (provisional): one objective paper, 150 questions, 150 marks, 2 h 30 min, English medium, negative marking (1/3 assumed).
- PDFs served at `/syllabus/BPSC_Agri_Engg_Syllabus_2024.pdf`, `/syllabus/BPSC_General_Hindi_GK_Syllabus_2024.pdf`, `/syllabus/RPSC_Assistant_Agriculture_Engineer_Syllabus.pdf` and linked at the bottom of each exam page. Originals committed in `syllabus/`.
- Subjects can have a description (shown above their topics). Migration `0005`: several syllabus PDFs per exam and year (unique by URL); tested on PostgreSQL (upgrade, downgrade, upgrade, `alembic check` clean, seed twice).
- 3 new tests, including one that every linked syllabus PDF exists (69 in total).

**Changed**
- BPSC and RPSC no longer use the generic placeholder subject list; each has its own official syllabus subjects. Obvious scan errors in the BPSC PDF were corrected (e.g. "movement of Inertia" → moment of inertia, "Boud's" → Bond's, "outlast" → outlets, "PEA" → PFA).

**Decisions**
- State syllabi are kept as separate subjects (suffix BPSC/RPSC) rather than mapped onto the GATE subjects, so each exam page matches its official syllabus word for word.
- The RPSC PDF is undated: its pattern and document use 2026 (the year added) until the advertisement is checked.

### 2026-12-15 — UPPSC AE syllabus and pattern

**Added**
- UPPSC AE (advertisement A-9/E-1/2024) now has three papers, all marked provisional (from details supplied by the owner, not yet checked against the official notification):
  - **Prelims** (qualifying only): 150 questions, 300 marks (2 each), 2 hours: General Knowledge 25, General Hindi 25, Engineering Aptitude 100.
  - **Mains Paper 1**: 125 questions, 375 marks, 2 h 30 min: General Hindi + Agricultural Engineering Paper I.
  - **Mains Paper 2**: 125 questions, 375 marks, 2 h 30 min: General Studies + Agricultural Engineering Paper II.
  - 1/3 negative marking (new marking scheme `THIRD_NEGATIVE`).
- Syllabus subjects: General Knowledge (6 topics), General Hindi (13 topics, in Hindi), Engineering Aptitude (22 topics), General Studies for UPPSC Mains (11 topics with subtopics, including Culture and Traditions of Uttar Pradesh).
- Exam page shows "Qualifying only" for Prelims and what each Mains paper covers.
- Migration `0004`: an exam can have several papers in one year (unique on exam + year + name, new `display_order`). Tested on PostgreSQL: upgrade, downgrade, upgrade, `alembic check` clean, seed run twice.
- Seeding now unlinks subjects removed from an exam and hides papers removed or renamed (unless verified). Hindi topic names get hash-based codes.
- 4 new tests (66 in total).

**Decisions**
- The pasted Mains engineering syllabus was for **Civil Engineering**, so it was not added. The Agricultural Engineering parts of Mains Papers I and II are marked "syllabus to be added" (owner's choice). UPPSC AE no longer lists the generic technical subjects (Farm Machinery etc.) until the official syllabus is available.
- Promotional text in the pasted material (coaching enrolment links) was left out.

### 2026-12-15 — Student portal, password reset and admin (Week 2 complete)

**Added**
- **Forgot password:** `/forgot-password` page and `POST /auth/password/forgot` + `/password/reset`. OTP to the registered email or mobile; a reset logs the account out on every device. A login OTP cannot be used to reset a password (each OTP is tied to its purpose).
- **Email and mobile verification:** verify buttons on the profile page (`/me/verify/request`, `/me/verify/confirm`); the dashboard shows a reminder until both are verified.
- **Student profile** (`/student/profile`): change name; change email or mobile (needs the current password, then an OTP sent to the *new* address/number); change password (needs the current password, logs out other devices).
- **Student dashboard** (`/student`): welcome, verification reminder, chosen examinations with the main one highlighted and links to pattern/syllabus, a placeholder for mock tests, account summary.
- **Exam selection** (`/student/exams`): pick any active examinations grouped by General / State AE and mark the main one (`GET`/`PUT /me/exams`, max 10, checked against the database).
- **Roles (student, admin):** `/admin` page lists users with search, verification status, chosen exams, joined and last-login times; admins can disable/enable users and make them admin/student (not themselves). Disabling logs the user out immediately. Non-admins get 403 from the API and are sent back to `/student`.
- Admin CLI: `python -m app.auth.manage make-admin <email|phone>`, `make-student`, `list` (run in `backend/`).
- **Audit log** `backend/data/audit_log.csv` (git-ignored): password changes/resets, contact changes, admin actions.
- New CSV columns: `exam_codes`, `primary_exam`, `session_version` (raised on password change/reset or deactivation to revoke existing sessions). Older files load with defaults.
- Website: `/student` and `/admin` are protected by middleware (redirect to `/login?next=…`); after login students land on `/student` or the page they asked for (same-site paths only). Header shows My dashboard, Admin (admins only), the user's name and Log out.
- 18 new tests (62 in total). End-to-end check through the website: signup, OTP login, email verification, name/exam/password changes, forgot password, old session revoked, admin promotion via CLI, admin search and deactivation.

**Changed**
- OTP resend cooldown (60 s) now applies per purpose instead of per account: previously, verifying an email right after logging in with an OTP failed with "wait 60 seconds". The limit of 5 OTPs per account per 15 minutes still covers all purposes.

**Decisions**
- The first admin is created from the command line, never from the website.
- Admin access is checked by the API on every request; the website only hides links.

### 2026-12-15 — Signup and OTP login (Week 2, part 1)

**Added**
- Signup with name, email, mobile number and password (`POST /api/v1/auth/signup`).
  - Email lower-cased; mobile normalised to 10 digits (accepts +91/91/0 prefixes); names in any script.
  - Password: 8–128 characters with a letter and a number, stored only as an Argon2id hash.
  - Duplicate email or mobile rejected; names/emails that Excel would run as formulas rejected.
- Login with email **or** mobile + 6-digit OTP (`/otp/request`, `/otp/verify`); no password at login.
  - OTP valid 5 minutes, single use, stored only as an HMAC; 5 wrong entries cancel it.
  - Resend after 60 s; at most 5 OTPs per account per 15 minutes (HTTP 429 with Retry-After).
  - Verifying an OTP marks that email/phone as verified and records last login.
- Session: signed HTTP-only cookie (7 days, SameSite=Lax, Secure outside development); `GET /me`, `POST /logout`.
- **User accounts stored in one CSV file**: `backend/data/users.csv` (Docker volume `userdata`). Columns: id, name, email, phone, password_hash, role, is_active, email_verified_at, phone_verified_at, created_at, last_login_at. Atomic writes with file locking; file permissions 600; ignored by git.
- Website: `/signup` and `/login` pages, OTP entry with resend countdown, login status and logout in the header. A Next.js `/api` proxy keeps the cookie on the website's own domain.
- 25 new tests (44 in total), including concurrent signups, OTP expiry/lockout/rate limits and tampered cookies.

**Decisions**
- Users live in the CSV file as requested, not in the PostgreSQL `users` table. Fine for one server and thousands of users; move to PostgreSQL before running several API instances or linking attempts/payments to users.
- Pending OTPs are kept in the API's memory: a restart cancels them (students just request a new one).
- OTP delivery is `console` (printed in the server log and shown on screen) in development only; the API refuses to start in production with console delivery or the default SECRET_KEY.

### 2026-12-15 — GitHub repository

**Added**
- Remote `origin` = https://github.com/agritechixr/CAE_test.git (public then; private since 2026-12-18); `main` pushed and tracking `origin/main`.

**Decisions**
- The repository is public: keep paid question-bank content (`question_bank/`, imports) out of it, or make the repository private before adding questions.

### 2026-12-15 — CWC Management Trainee (Technical)

**Added**
- Exam `CWC_MT_TECH` (Central Warehousing Corporation, Management Trainee (Technical)) in **General examinations**, from advertisement No. CWC/1-Manpower/DR/Rectt/2024/01 (`syllabus/cwc.pdf`). Only the Management Trainee (Technical) syllabus and pattern are used.
- Subjects: Basic Agriculture (30), Biotechnology (20), Entomology (30), Chemistry (20) with their official topics, plus General Awareness, English Language, Reasoning and Computer Aptitude, Data Analysis & Quantitative Aptitude (no official topic list).
- Pattern (marked verified, taken from the advertisement): 200 questions, 200 marks, 150 minutes in 5 separately timed sections; 1/4 negative marking; 60% minimum in Professional Knowledge.
- Advertisement PDF served at `/syllabus/CWC_2024_Advertisement.pdf` and linked at the bottom of the exam page.
- Exam page shows each section's time limit and notes subjects with no official topic list. 19 tests passing.

**Decisions**
- Added at the owner's request. Note: this advertisement lists eligibility as a PG in Agriculture (Entomology/Microbiology/Biochemistry) or Biochemistry/Zoology with Entomology; the exam description makes no eligibility claim.

### 2026-12-15 — Exam categories: General and State AE

**Added**
- `exam_categories` table and `examinations.category_id`; migration `20261215_0003_add_exam_categories.py`.
- Two categories: **General examinations** (GATE AG, ICAR PG; UPSC hidden until confirmed) and **State AE examinations** (BPSC AE – Bihar, RPSC AE – Rajasthan, UPPSC AE – Uttar Pradesh).
- New exams `RPSC_AE` and `UPPSC_AE` (Engineering subjects + General Studies; patterns to be added).
- API `GET /api/v1/exam-categories` (categories with their active exams); exam detail now includes its category.
- Examinations page grouped into the two categories; breadcrumb (Examinations › category) on each exam page.
- Tests for category grouping and exam retirement (18 tests passing).

**Removed**
- Generic `STATE_AE` examination, replaced by one exam per state. The seed now **deactivates** (never deletes) any exam dropped from the seed data, so existing tests and purchases keep their links.

**Decisions**
- A new state is added by copying a State AE entry in `backend/app/seed/data.py` and running the seed; no code change.

### 2026-12-15 — Official GATE 2026 AG syllabus

**Added**
- `syllabus_documents` table (exam, year, title, URL) and migration `20261215_0002_add_syllabus_documents.py`; returned by `GET /api/v1/examinations/{code}`.
- Official PDF served by the website at `/syllabus/GATE_AG_2026_Syllabus.pdf` (copy of `syllabus/AG_2026_Syllabus.pdf`).
- "Official syllabus" section with the PDF link at the bottom of each exam page.
- Tests for syllabus documents, topic-code uniqueness and outdated-topic cleanup (16 tests passing).

**Changed**
- GATE AG Sections 1–7 (Engineering Mathematics to Dairy and Food Engineering) now follow the official GATE 2026 syllabus (IIT Guwahati): 43 topics, 230 topic and subtopic entries in all subjects. General Aptitude kept as the common GATE section.
- Subject "Agricultural Processing Engineering" renamed to the official "Agricultural Process Engineering".
- Subtopic codes now end in a short hash of the topic and subtopic names, so long names cannot collide.
- Seed now deletes topics that are no longer in the syllabus, unless a question or mock test uses them (those are kept and reported).

**Decisions**
- Syllabus PDFs are data (`syllabus_documents`), so ICAR, BPSC and state PDFs can be added the same way.
- `syllabus/` at the repo root holds the source files; the copy in `frontend/public/syllabus/` is what the website serves.

### 2026-12-15 — Week 1: Project foundation

**Added**
- Repository layout: `backend/`, `frontend/`, `docs/`, `question_bank/`, `docker-compose.yml`, `README.md`, `.gitignore`.
- **Database schema** (27 tables) in `backend/app/models/`:
  - Users: `users`, `auth_tokens`, `user_examinations`
  - Catalogue: `examinations`, `exam_patterns`, `marking_schemes`, `subjects`, `examination_subjects`, `topics`
  - Question bank: `questions`, `question_options`, `question_examinations`, `question_media`, `question_revisions`
  - Mock tests: `mock_tests`, `mock_test_sections`, `mock_test_questions`
  - Attempts: `attempts`, `attempt_responses`
  - Commerce: `test_series`, `test_series_items`, `coupons`, `orders`, `payments`, `payment_webhook_events`, `entitlements`
  - Audit: `audit_logs`
- Alembic setup and initial migration `20261215_0001_initial_schema.py` (tested on PostgreSQL 16: upgrade, downgrade, re-upgrade).
- Scoring engine `backend/app/evaluation/scoring.py`: MCQ, MSQ (none/proportional partial) and NAT, driven by marking-scheme rules; exact fraction arithmetic.
- Idempotent seed (`python -m app.seed.run`): 5 examinations, 4 marking schemes, 11 subjects, 155 topics/subtopics, GATE AG and ICAR PG patterns (unverified).
- API: `GET /health`, `GET /api/v1/examinations`, `GET /api/v1/examinations/{code}`, `GET /api/v1/subjects`.
- Frontend (Next.js 15): home page, `/exams`, `/exams/[code]` (pattern and syllabus).
- Docker: backend and frontend Dockerfiles, Compose stack with PostgreSQL.
- Docs: `docs/database.md`, `docs/wireframes.md`.
- Tests: 14 backend tests (scoring, catalogue API, seed idempotency), all passing.

**Decisions**
- Enums stored as VARCHAR + CHECK (not native PG enums) so values can be added easily.
- Money stored as integer paise.
- Exam patterns, marking rules and subject weightage are data, editable without code changes.
- One in-progress attempt per student per test, enforced by a partial unique index.
- `docker-compose.yml` at repo root and migrations in `backend/migrations/` (deviation from the original plan's layout).

**Fixed**
- Exam detail endpoint filtered patterns by reassigning the ORM relationship, which could delete inactive patterns on commit; moved the filter into the query.

---

<!--
Template for new entries (copy above the previous entry):

### YYYY-MM-DD — Week N: Title

**Added**
-

**Changed**
-

**Fixed**
-

**Removed**
-

**Decisions**
-
-->
