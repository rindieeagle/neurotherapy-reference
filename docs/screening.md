# Intake crosswalk for a future menu quiz

Use the blank 19-page adult intake when the request refers to the combined adult form. The shorter qEEG intake asks a different set of questions. Confirm which version the user supplies. The [question bank](screening.json) records each proposed question, affected option, actions for each answer and sources. The [device screening guide](additions/device-screening-guide.md) explains how the questions apply to each option. Use clear choices for Yes, No, Not sure and Prefer to skip. A blank checkbox or an unmentioned symptom is unknown.

| Adult form | What can carry forward | What a menu quiz still needs to ask |
|---|---|---|
| Goals and recent testing, pp. 1–2 | Reason for inquiry, interest in office or home options | Ask about preferred experience: active feedback, breathing practice, sensory relaxation, stimulation or assessment. A symptom score does not select a device. |
| Medical and injury history, pp. 4–6 | Seizures, epilepsy, PNES, loss of consciousness, stroke, head injury, pregnancy, cancer and cardiac/thyroid conditions | Clarify seizure triggers, the type and timing of a bleed, active or metastatic cancer versus remission, specific thyroid concerns, relevant surgery, skin integrity, and whether the issue is new or ongoing. |
| Medications and procedures, pp. 7–8 | Medication list, pacemaker and head implants/hardware | Ask specifically about a defibrillator, other active implants, metal near the neck, concurrent stimulators, light-sensitive medicines and electrode sites. A metal allergy and implanted metal have different implications. |
| Mental health and substance history, pp. 9–10 | Changes in mood or sleep, treatment and medication context | Ask about recent destabilization, intoxication or adverse responses where relevant. A family diagnosis does not count as the visitor's own history. |
| Current symptoms, pp. 13–18 | Dizziness, light/strobe sensitivity, migraine and other sensory complaints | A rating over the last 30 days does not answer “Have you ever had a seizure?” Ask about light-triggered migraine, comfort with a screen, breathing-related faintness, and vibration tolerance for the selected method. |

Keep names, dates of birth, trauma details, ACE responses, medication lists and free-text medical histories in the clinical workflow. A public quiz can ask the limited yes/no questions needed for the options a visitor wants to explore, without requiring identity or storing responses. If someone wants individual review, use the practice contact route. The complete blank intake remains a clinician resource.

## Routing

1. Show the menu or general explanations without a health history. Ask what the visitor wants to learn about and where they intend to use the device. For home-only inquiries exclude office-only CES, the office helmet and the practice cushion from home suggestions.
2. Use the question bank to select the questions for the option, setting and model. Use the menu questions first. Before a planned visit or home session, ask the additional questions marked `before_use` and revisit answers that may have changed. If an answer identifies immediate danger, end matching and direct the visitor to emergency help. In the US, call 911 for suspected stroke or immediate danger. [CDC stroke guidance](https://www.cdc.gov/stroke/signs-symptoms/index.html)
3. Apply the strictest action for each option. **Suppress** means omit the option from personalized suggestions for that circumstance. **Hold** means a clinician must clarify before it can appear as a possible fit. Both still allow general educational information. **Discuss** means explain a limitation, such as an unreliable HeartMath score. Preserve all applicable reasons when several conditions apply.
4. Follow the per-question next step when the visitor answers Yes. With No, continue to the next applicable question. With Not sure, offer a clarification first. With Prefer to skip, respect the choice. Hold the affected option if a relevant answer remains unknown, skipped or missing at the end of screening. A visitor may decline screening and continue reading. When all relevant answers are negative, the strongest result is an option to discuss with the practice. Do not generate eligibility, a diagnosis, a prescription, settings, a medication change or permission for home use.
5. For combined AVE/CES apply the union of both screens. A device that can deliver CES does not establish that CES is active in a particular session. Verify the planned mode and model. The office Premier is the default for questions about the practice CES service. Use the Delight Pro rule when that model is confirmed. Hold CES when a visitor asks about their own unidentified model. The [device guide](options.md) and source directory document the practice's home AVE and office CES distinction.

## Cases to rerun after an edit

| Visitor profile | Expected behavior |
|---|---|
| Wants DAVID for home use, has had a seizure | Hold AVE for specialized review. Omit home CES. |
| Pacemaker, interested in CES, Pulsetto and HeartMath | Suppress CES and Pulsetto. Explain that pacing can limit HeartMath score interpretation. Ask the remaining breathing-related questions independently. |
| Requests combined light and ear-clip stimulation, has a recent earlobe wound | Suppress the combination. The wound alone cannot decide whether light-only AVE is suitable. |
| Wants the 1070 helmet, unsure about a head implant | Hold the helmet. A definite metal head implant suppresses it. A free-text “titanium” answer cannot override the manufacturer warning. |
| Selects the cushion, reports a current clot | Hold the cushion for medical review. |
| Wants Pulsetto, reports metal plate in neck or age under 18 | Suppress Pulsetto. |
| No health answers, wants to know what a qEEG costs | Show the general fee explanation without matching a device. |
| All selected screening answers negative | Offer an educational description and a question to bring to the clinician. |
| Reports new one-sided weakness happening now | Stop the quiz and give emergency direction before displaying any device suggestions. |

This is a proposed implementation from the named sources. Rindie has not approved a public screening instrument. If the intake changes, compare question meanings, timing and answer choices before reusing an old field mapping.
