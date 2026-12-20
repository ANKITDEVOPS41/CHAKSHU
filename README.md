# CHAKSHU | Occlusion-aware roadside warnings

**IIT Madras CoERS Road Safety Hackathon 2027 · Card 02 · Software proof of concept**

## 1. Theme and problem

**Theme 2 — Protecting Two-Wheeler Riders and Pedestrians.** A bus stops beside a crossing. A pedestrian steps out in front of it while a motorcycle approaches from behind. The bus blocks their view of each other, leaving the rider little distance to react and brake.

CHAKSHU models this encounter at a proposed NH-16 service-road crossing near Balugaon, Khordha, Odisha. The crossing dimensions are synthetic. A field survey is still required.

## 2. Solution overview

An approach radar tracks motorcycles. A separate kerb sensor watches pedestrian entry. A local processor estimates when both could occupy the same patch of road and issues an advisory warning. **No state grants permission to cross.** A silent display gives no assurance of safety.

For a quick demonstration, play the **45 km/h bus-occluded scenario**. Compare the rider’s view with roadside perception, then inspect the reachability timeline and warning state. Drop the kerb sensor or inject stale packets to see predictive warnings stop. The other tabs compare four methods, explore stopping distance and estimate pilot costs.

![Five synchronized views of the 45 km/h scenario at 1.2 seconds](docs/console.png)

The workbench replays 10 Hz frames. Use **Space** to play or pause, **← / →** to step and **R** to replay. **Compare** shows both warning timelines. Select a timeline to jump to its first warning. Fault changes take effect at the selected tick and persist through replay. The detail views zoom in on the crossing. Use the numeric readouts for distances.

- **Custom sandbox** sends the five controls to `POST /api/sim/custom`. Bus offset moves the bus 0–10 m upstream. The selected deceleration is already effective, so rain affects the sensors without reducing deceleration again. A new custom run starts with the current fault settings.
- **Benchmark lab** filters saved rows through `GET /api/benchmark/cases`. **Replay in Workbench** calls `GET /api/benchmark/case/{case_id}/replay` and locks the original conditions. For example, inspect nominal CHAKSHU misses to see sudden emergence.
- **Export audit** calls `POST /api/sim/export` for the entire selected replay. JSON and CSV use elapsed simulation time. The scene margin compares crossing entry distance with stopping distance for the first motorcycle. Prediction margins use sensor tracks. The sign and beacon are advisory simulations only.

## 3. How it works

1. [Physics](backend/simulation/physics_engine.py) moves synthetic road users every 0.1 s. An independent [evaluator](benchmark/ground_truth.py) checks for first contact between moving rectangular footprints, including between ticks.
2. [Sensor emulation](backend/simulation/sensor_emulator.py) tests each sightline against the bus rectangle from each mount, then adds noise, delay and weather effects. The rider has a separate geometric blind polygon. Only sensor observations and the clock enter the [decision engine](backend/core/conflict_engine.py).
3. [Occupancy tracking](backend/core/occupancy.py) distinguishes observed-empty, occupied and unknown entry cells. A previously seen pedestrian track can persist for up to 3.5 s while its projected footprint intersects unknown space.
4. [Reachability](backend/core/reachability.py) projects bounded two-dimensional envelopes over six seconds. Overlapping vehicle and pedestrian time windows (`T_v ∩ T_p ≠ ∅`) require supporting physical footprint overlap. Longer-range overtaking predictions also require persistent evidence.
5. [Braking](backend/core/braking.py) uses `D_stop = v × t_r + v² / (2 × a_eff)` with speed in m/s. **[MODELED CALCULATION]** At 45 km/h, 2 s reaction time and 3 m/s² deceleration, stopping takes 51.04 m. Visibility at 15 m leaves a 36.04 m deficit. Warning at 70 m leaves an 18.96 m margin.

| State | Meaning |
|---|---|
| `MONITORING` | No active alert or caution |
| `OCCLUDED` | General caution for hidden entry risk or an uncertain passing manoeuvre |
| `CONFLICT` | Predicted overlap in space and time |
| `CRITICAL` | Predicted overlap with a currently detected pedestrian and no remaining stopping margin |
| `DEGRADED` | Predictive output suspended after a missing viewpoint, failed heartbeat, future timestamp or packet older than 300 ms |

Escalation is immediate. The [state machine](backend/core/safety_state.py) requires two healthy updates to recover from a fault and three lower-priority updates to release other warnings.

## 4. Setup and run

Use Python 3.13, Node.js 22.19 and npm. Start in the repository root. Dependency installation may require internet access. The simulation, API and console run locally after installation.

### Windows PowerShell

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
cd frontend
npm ci
npm run build
cd ..
powershell -NoProfile -ExecutionPolicy Bypass -File .\start.ps1
```

For subsequent starts, run just the last command.

### Linux

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
(cd frontend && npm ci && npm run build)
python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
```

In a second terminal from the repository root, run the frontend.

```bash
cd frontend
npm run dev -- --host 127.0.0.1 --port 5173 --strictPort
```

Open the [console](http://127.0.0.1:5173/) and check [API health](http://127.0.0.1:8000/api/health). Expect `status` to be `ok`, `processing_hz` to be `10` and `offline_capable` to be `true`.

The production build can also be served by FastAPI at `http://127.0.0.1:8000/`. The Render service uses the same single-service setup. Its browser interface requires an internet connection even though the simulation engine has no external API dependency. The offline-mode switch records a simulated fault setting and does not disconnect the browser or server.

### Record the demo on Windows

Start the local application first. With Chrome or Edge, FFmpeg and an English Windows SAPI voice installed, run these commands from the repository root.

```powershell
.\.venv\Scripts\python.exe -m pip install playwright==1.66.1
.\.venv\Scripts\python.exe -m playwright install ffmpeg
.\.venv\Scripts\python.exe scripts\record_demo.py
```

The script saves silent and locally narrated MP4 files in `docs/videos/`. The videos are excluded from Git and the submission ZIP.

### Reproduce the checks

From the root, activate the environment with `.\.venv\Scripts\Activate.ps1` on Windows or `source .venv/bin/activate` on Linux.

```sh
pytest
python benchmark/run_benchmark.py --scenarios 1000 --seed 2026
```

The CLI replaces both saved reports. Copy them first to preserve the original timings. The seeded trajectories and warning decisions are repeatable. Wall-clock latency varies by run. To try a smaller sample without replacing the files, run a subset from the benchmark tab.

## 5. Data or components

[Site geometry](data/site_geometry.json) defines the synthetic bus bay, kerb, crossing and sensor mounts in metres. The [generator](backend/simulation/scenario_generator.py) samples crossings, overtakes, multiple motorcycles, stationary pedestrians, reversals, sudden emergence and empty crossings. Rain, glare, sensor loss and delayed packets form the degraded cohort.

The [case CSV](results/benchmark_cases.csv) contains 4,000 rows, one per scenario and method. Blank times indicate unavailable or inapplicable measurements.

| Field group | CSV columns |
|---|---|
| Case identity | `case`, `seed` (individual trial), `cohort`, `motion`, `bus_present`, `method` |
| Conditions | `rain_intensity`, `night_glare`, `kerb_sensor_dropped`, `approach_sensor_dropped`, `stale_packet_ms`, `offline_mode` |
| Timing in seconds | `collision_s`, `first_warning_s`, `lead_s`, `stopping_lead_s` |
| Outcomes | `hit`, `false_warning`, `late` |
| Exposure | `frames`, `degraded_frames`, `caution_frames`, `caution_episodes` |

### Preliminary pilot cost per carriageway

**[MODELED CALCULATION]** These planning estimates require supplier quotations and a site survey.

| Component | Low (₹ lakh) | High (₹ lakh) |
|---|---:|---:|
| Approach radar | 0.70 | 1.40 |
| Kerb sensing | 0.20 | 0.45 |
| Edge processor | 0.15 | 0.30 |
| Warning displays | 0.40 | 0.90 |
| Power and installation | 0.55 | 1.10 |
| **Total** | **2.00** | **4.15** |

The proposed Balugaon pilot starts with a site survey and geometry validation. Next, log observations in shadow mode without public warnings, audit independently annotated events, conduct an authorised controlled warning trial and evaluate outcomes per crossing exposure.

## 6. Results

The [saved summary](results/benchmark_summary.json) covers **1,000 synthetic scenarios**, seed **2026**, sampled at **10 Hz**. The following tables preserve its numerical values. Rates and fractions range from 0 to 1.

Line-of-sight triggers on ideal geometric visibility. Presence-based triggers on a kerb detection. The ablation runs CHAKSHU on the same packets with hidden-occupancy modelling disabled.

- **Recall** counts conflicts with a predictive alert strictly before first contact. The false-warning rate uses non-conflict cases as its denominator. Only `CONFLICT` and `CRITICAL` count as predictive alerts.
- **Lead** measures time from the first qualifying alert to contact. A hit is late if its lead is below `2 + v / (2 × a_eff)` seconds, with `a_eff = 3 − rain_intensity`. Late rate uses hits as its denominator.
- **Availability** is the fraction of frames outside `DEGRADED`. Caution counts `OCCLUDED` and `DEGRADED` separately from alerts. Evaluation stops before first contact or at the end of a non-conflict run.
- **Latency** measures the decision call alone, excluding sensor generation, scoring and rendering. The simulator uses the measured benchmark median as a reference. Lead-time gain uses the full replay and requires qualifying warnings from both methods.

### Nominal · 620 scenarios

| Metric | CHAKSHU | Line-of-sight | Presence-based | Without unknown |
|---|---:|---:|---:|---:|
| Scenarios | 620 | 620 | 620 | 620 |
| Conflicts | 272 | 272 | 272 | 272 |
| Hits | 270 | 272 | 220 | 270 |
| Misses | 2 | 0 | 52 | 2 |
| False warnings | 48 | 292 | 261 | 46 |
| Late warnings | 131 | 241 | 13 | 138 |
| Conflict recall | 0.992647 | 1.0 | 0.808824 | 0.992647 |
| False-warning rate | 0.137931 | 0.83908 | 0.75 | 0.132184 |
| Late-warning rate | 0.485185 | 0.886029 | 0.059091 | 0.511111 |
| Median lead (s) | 4.263153 | 1.480809 | 5.378947 | 4.176609 |
| P25 lead (s) | 1.846063 | 0.998352 | 4.743155 | 1.453815 |
| P50 latency (ms) | 0.077 | 0.0025 | 0.0017 | 0.0643 |
| P95 latency (ms) | 0.1358 | 0.0042 | 0.0027 | 0.1239 |
| Availability | 1.0 | 1.0 | 1.0 | 1.0 |
| Caution fraction | 0.568658 | 0.0 | 0.0 | 0.009827 |
| Caution episodes | 608 | 0 | 0 | 93 |
| Caution duration (s) | 2158.4 | 0.0 | 0.0 | 37.3 |
| Evaluated frames | 37956 | 37956 | 37956 | 37956 |

### Degraded · 380 scenarios

| Metric | CHAKSHU | Line-of-sight | Presence-based | Without unknown |
|---|---:|---:|---:|---:|
| Scenarios | 380 | 380 | 380 | 380 |
| Conflicts | 161 | 161 | 161 | 161 |
| Hits | 75 | 161 | 85 | 75 |
| Misses | 86 | 0 | 76 | 86 |
| False warnings | 39 | 182 | 130 | 37 |
| Late warnings | 42 | 146 | 19 | 42 |
| Conflict recall | 0.465839 | 1.0 | 0.52795 | 0.465839 |
| False-warning rate | 0.178082 | 0.83105 | 0.593607 | 0.16895 |
| Late-warning rate | 0.56 | 0.906832 | 0.223529 | 0.56 |
| Median lead (s) | 4.271789 | 1.201832 | 5.183044 | 4.192994 |
| P25 lead (s) | 0.919128 | 0.734835 | 4.479228 | 0.919128 |
| P50 latency (ms) | 0.0098 | 0.0021 | 0.0014 | 0.0081 |
| P95 latency (ms) | 0.11989 | 0.004 | 0.0023 | 0.11149 |
| Availability | 0.468733 | 1.0 | 0.665968 | 0.468733 |
| Caution fraction | 0.810769 | 0.0 | 0.334032 | 0.53619 |
| Caution episodes | 530 | 0 | 268 | 431 |
| Caution duration (s) | 1894.2 | 0.0 | 780.4 | 1252.7 |
| Evaluated frames | 23363 | 23363 | 23363 | 23363 |

### Where It Fails

- **Late warnings.** Of 270 nominal CHAKSHU hits, 131 arrived too late for the modeled stopping opportunity (**48.52%**). Both nominal misses involved sudden emergence. Pedestrian reversals accounted for 29 of 48 nominal false warnings.
- **Sensor failure.** CHAKSHU missed 86 of 161 conflicts under degraded conditions. The case log attributes 31 misses to stale packets, 29 to approach sensor loss and 26 to kerb sensor loss. The engine suspends prediction while data are invalid. General caution cannot substitute for a timely predictive alert.
- **Caution burden.** Compared with the ablation, hidden occupancy reduced nominal late warnings from 138 to 131 but added two false warnings. Caution occupied 56.87% of nominal frames. An independent pilot should measure whether frequent cautions reduce rider response.
- **Evidence limits.** Development included inspection of seed 2026. The simulation assumes stable track IDs, a mapped bus and synthetic sensor errors. Independent trials must establish field accuracy, response and any reduction in crashes.

## 7. Demo and pitch links

- [Live Deployed Workbench (Render)](https://chakshu-road-safety.onrender.com/)
- [INSERT GOOGLE DRIVE DEMO VIDEO LINK]
- [INSERT PITCH DECK LINK]

## 8. Team

**Team FusionX — C. V. Raman Global University, Bhubaneswar**

| Member | Technical responsibilities |
|---|---|
| Ankit Dash | Team Lead, System Architecture, Safety Algorithms & Full-Stack Workbench |
| Snehashree Panda | Edge Sensing, Fault Injection & Degraded-Mode Validation |
| Akanksha Pattanaik | Benchmark Suite, Evidence Analysis & Pilot Planning |
| Rakhsanda Tanweer | Reachable-Zone Geometry, Telemetry & Documentation |
