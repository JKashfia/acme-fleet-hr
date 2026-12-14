# Personas - Acme Fleet and HR Letters

BMAD agent: Sally (UX Designer)

| Field | Value |
|---|---|
| Project | Acme Logistics - Fleet and HR letters (project-3) |
| Stage | INCEPTION - User Stories |
| Date | 2026-12-14 |
| Inputs | requirements.md, prd.md, srs.md, story-generation-plan.md |

The API is the product, so these personas shape the error messages, the mobile responses and the dry-run report. The people are invented.

## Persona Summary

| ID | Persona | Role in API | Channel | Language |
|---|---|---|---|---|
| P-01 | Rafiq Hasan, fleet manager | fleet_manager | /api/v1 through an office tool | English |
| P-02 | Nusrat Jahan, HR officer | hr_officer | /api/v1 through an office tool | English and Bangla |
| P-03 | Abdul Karim, truck driver | driver | /mobile/v1 through the future phone app | Bangla |

## P-01 Rafiq Hasan - Fleet Manager

| Aspect | Detail |
|---|---|
| Company | Fleet manager for one client company, works at the Acme depot |
| Day | Plans the next days' trips each afternoon; 25 to 30 trucks and 40 drivers for this client |
| Goals | Assign a safe truck and driver quickly; know before the day which documents run out; never face another police stop |
| Frustrations | Expiry dates live in a paper file; found out about the expired insurance only when the police called; the client now checks every trip |
| Device and network | Office PC on the depot network |
| What the API must do | Refuse an unsafe assignment and say exactly which document, for which truck or driver, expired on which date; list and search trucks and drivers with their expiry dates; page long lists |
| Quote | "If the system says no, tell me why in one line, so I can swap the truck and move on." |

## P-02 Nusrat Jahan - HR Officer

| Aspect | Detail |
|---|---|
| Company | HR officer for one client company's drivers |
| Day | Reviews driver issues weekly; writes and sends warning letters |
| Goals | Send fair, correct warning letters once, in the language each driver reads; change the rules without waiting for IT; check a rule before it sends anything |
| Frustrations | Letters were handwritten, late, sometimes sent twice; Bangla-reading drivers could not read English letters; any rule change needed a developer |
| Device and network | Office PC; reads and writes English and Bangla |
| What the API must do | Check templates and rules on save and explain every problem; show a dry run Nusrat can read: who would get which letter, who would be skipped and why, and the letter text; show letters that failed to send and let Nusrat retry them |
| Quote | "Before I press send, I want to see every letter and every driver it skips, in plain words." |

## P-03 Abdul Karim - Truck Driver

| Aspect | Detail |
|---|---|
| Company | Drives for one client company; based at the depot |
| Day | One or two trips a day, often starting before dawn on highways with weak mobile signal |
| Goals | See today's trips and whether their papers are in order; start and finish a trip with one tap, even when the signal drops |
| Frustrations | The old app logged two trips when the signal dropped and they were questioned about it; warning letters came in English they could not read |
| Device and network | Low-cost Android phone; 2G or weak 3G on the road; retries are common |
| Language | Reads Bangla; little English |
| What the API must do | Give the home screen in one call; accept a retried start or complete without doing it twice; explain a refusal in Bangla, ready to show as it is; never show them another driver's data |
| Quote | "When I press start, it should start once. If it cannot, tell me why in Bangla." |

## Persona to Epic Map

| Persona | E1 Safe trips | E2 Reliable mobile trips | E3 Company isolation and access | E4 HR letter rules | E5 Letter delivery |
|---|---|---|---|---|---|
| P-01 Fleet manager | Primary | - | Yes | - | - |
| P-02 HR officer | - | - | Yes | Primary | Primary |
| P-03 Driver | Affected (blocked trips) | Primary | Yes | Affected (receives letters) | Affected (receives letters) |
