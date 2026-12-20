# CHAKSHU — Occlusion-Aware Roadside Collision Prevention for Two-Wheeler Riders and Pedestrians

[![IITM CoERS](https://img.shields.io/badge/IITM_CoERS-Theme_2-0B1424?style=flat-square)](https://coers.iitm.ac.in/road-safety-hackathon-2027/)
[![Tests](https://img.shields.io/badge/Tests-62%2F62_Passing-475569?style=flat-square)](tests/)
[![Benchmark](https://img.shields.io/badge/Benchmark-1000_Scenarios_%7C_Seed_2026-0284C7?style=flat-square)](results/benchmark_summary.json)
[![Live Demo](https://img.shields.io/badge/Live_Demo-Render-D97706?style=flat-square)](https://chakshu-road-safety.onrender.com/)

**IIT Madras Road Safety Innovation Challenge & Hackathon 2027**  
**Theme 2 — Protecting Two-Wheeler Riders and Pedestrians**  
**Team FusionX | C. V. Raman Global University, Bhubaneswar, Odisha**

CHAKSHU is a roadside collision-warning system designed for pedestrian crossings where stopped buses obstruct mutual visibility between pedestrians and approaching two-wheelers.

We built a software proof of concept that models physical occlusion, estimates possible road-user movement, evaluates stopping distance and issues local advisory warnings before a potential collision.

The core decision engine operates at 10 Hz. It requires no vehicle-mounted equipment, smartphone, GPS or internet connection when running locally.

**Current release:** v2.0 — Software Proof of Concept

[Live Workbench](https://chakshu-road-safety.onrender.com/) · [Official Demo Video](https://drive.google.com/file/d/1LKlg5M-ORI8Ms4GZ6Ev-Z3wHuZZH-3aL/view?usp=drivesdk) · [Benchmark Results](results/benchmark_summary.json) · [Quick Start](#4-setup-and-reproducibility) · [Known Limitations](#66-where-it-fails)

> **Safety boundary:** CHAKSHU is an advisory research prototype. It does not see through metal, control vehicles or grant pedestrians permission to cross. All performance results in this repository come from software simulation. Physical sensor validation, site surveying and road-authority approval remain pending.

---

## 1. Theme, Problem and Road Safety Evidence

### 1.1 The multiple-threat crossing

A bus stops near a roadside pedestrian crossing. A pedestrian steps out in front of it while a motorcycle approaches from behind and passes alongside the bus.

The bus obstructs their view of each other. By the time mutual visibility returns, the motorcycle may have insufficient distance to react and brake.

This is a multiple-threat pedestrian conflict. A conventional crossing marking or pedestrian-presence detector does not explicitly evaluate the combined effect of physical occlusion, approach speed and remaining stopping distance.

CHAKSHU addresses this specific failure mechanism.

### 1.2 National and Odisha road safety context

**[VERIFIED DATA] — MoRTH, Road Accidents in India 2024; IIT Madras CoERS competition brief.**

| Indicator | Published figure |
|---|---:|
| Total reported road accidents | 4,87,707 |
| Road fatalities | 1,77,175 |
| Road injuries | 4,71,441 |
| Two-wheeler occupants' share of fatalities | 46.2% |
| Pedestrians' share of fatalities | 20.6% |
| Combined two-wheeler and pedestrian fatalities | **66.8%** |
| Fatalities among people aged 18–45 | 66.1% |
| National crash severity | 36.3 |
| Odisha crash severity | 49.6 |

Crash severity is measured as deaths per 100 reported accidents. Odisha's figure is approximately 36.6% higher than the national figure.

These statistics establish the scale of road safety risk among vulnerable road users. They do not establish the proportion of fatalities specifically caused by bus occlusion.

FHWA research documents multiple-threat crashes in which a stopped vehicle screens a pedestrian from another approaching driver. Reporting on the 2026 Khordha NH-16 road safety audit also identifies inadequate pedestrian facilities, poor lighting and insufficient traffic-calming measures.

Relevant sources are listed in [Section 9](#9-references).

### 1.3 Proposed pilot location

| Parameter | Proposed scope |
|---|---|
| State | Odisha |
| District | Khordha |
| Corridor | NH-16, Balugaon bypass |
| Micro-location | Approved lower-speed pedestrian crossing adjacent to a bus stopping area on the service-road or feeder stretch |
| Primary road users | Motorcyclists, scooter riders and pedestrians |
| Vulnerable groups | Schoolchildren, elderly pedestrians and bus passengers |
| Proposed observation windows | 7:00–10:00 AM and 4:00–8:00 PM |
| Site survey | Pending |

The current geometry is synthetic. It does not represent surveyed dimensions of an existing Balugaon crossing.

CHAKSHU requires adequate upstream warning distance and independently observable sensor coverage. Uncontrolled crossings on high-speed main highway carriageways are outside the proposed initial deployment scope.

---

## 2. Proposed Solution and v2.0 Workbench

### 2.1 Roadside intervention

The proposed field architecture uses an upstream approach radar to observe vehicle movement and an independently positioned kerb sensor to observe pedestrian entry.

A local edge processor combines both observations with crossing geometry and bus-obstruction boundaries. It estimates whether road users could occupy the same conflict region during overlapping time intervals.

When the predicted interaction requires intervention, the processor activates an upstream amber caution display and a kerb-side caution lamp.

CHAKSHU does not assume that radar can see through a metal bus. Areas hidden from every sensor remain `UNKNOWN` rather than being classified as empty.

The current implementation emulates these sensors and roadside warning devices in software.

### 2.2 Engineering workbench

![CHAKSHU v2.0 — Five synchronized views of the 45 km/h bus-occluded crossing scenario](docs/console.png)

*Figure 1. Live software workbench showing the road geometry, rider visibility, roadside perception, reachable zones and advisory warning output.*

The v2.0 release includes the following engineering interfaces:

| Interface | Implemented functionality |
|---|---|
| **Live Occlusion Workbench** | Interactive road simulation, five synchronized views, rider blind cone, sensor fields of view, unknown occupancy, reachable envelopes and stopping-distance ruler |
| **Compare Mode** | CHAKSHU and Line-of-Sight warning timelines with first-alert timestamps and lead-time comparison |
| **Fault Injection Dock** | Rain, night glare, kerb sensor dropout, approach radar dropout, stale packets and simulated offline conditions |
| **Benchmark & Failure Inspector** | Nominal/degraded cohort comparison, individual case filtering, missed-conflict inspection and Case Replay |
| **Physics Lab** | Interactive stopping-distance calculations using speed, reaction time and effective deceleration |
| **Pilot & Cost Architecture** | Component-level installation estimates, deployment quantities and proposed Balugaon pilot sequence |

The workbench also provides JSON/CSV audit exports containing simulation timestamps, warning states and diagnostic information.

### 2.3 Suggested evaluation walkthrough

1. Open the workbench and select the **45 km/h bus-occluded multiple-threat scenario**.
2. Enable **Compare** mode.
3. Play the scenario and observe the rider's blind cone.
4. Inspect roadside perception and the `UNKNOWN` occupancy overlay.
5. Examine reachable-zone overlap, stopping margin and the virtual roadside caution display.
6. Compare the first CHAKSHU warning against the Line-of-Sight warning.
7. Enable **Drop kerb sensor** or **Inject stale packets**.
8. Confirm that the system enters `DEGRADED`, rejects invalid observations and suspends prediction.
9. Open the Benchmark Lab and replay a missed or late-warning case.
10. Export the selected replay as JSON or CSV.

Keyboard controls:

| Control | Action |
|---|---|
| `Space` | Play or pause |
| `←` / `→` | Step through frames |
| `R` | Replay scenario |
| `Compare` | Display warning timelines for both methods |
| Timeline selection | Jump to the selected method's first warning |

Fault changes take effect at the selected simulation tick and persist through replay.

---

## 3. System Architecture and Safety Logic

### 3.1 Data flow

```mermaid
flowchart TD
    A["Seeded scenario generator"] --> B["Independent physical simulation"]

    B --> C["Approach radar emulator"]
    B --> D["Kerb sensor emulator"]
    B --> G["Independent ground-truth evaluator"]

    F["Weather, noise, delay and fault injection"] --> C
    F --> D

    C --> E["Local edge decision engine · 10 Hz"]
    D --> E

    E --> H["Bus occlusion and occupancy model"]
    H --> I["Bounded 2D reachable zones"]
    I --> J["Conflict interval overlap"]
    J --> K["Stopping-distance assessment"]
    K --> L["Five-state safety machine"]

    L --> M["Virtual amber roadside warning"]
    L --> N["Decision log and JSON/CSV audit"]

    L --> O["Benchmark evaluator"]
    G --> O

    O --> P["Benchmark summary and case-level results"]
```

The physical simulator and ground-truth evaluator are separate from the warning engine.

The decision engine receives simulated sensor observations and timestamps. It does not receive privileged ground-truth trajectories or collision labels.

### 3.2 Core implementation

| Subsystem | Responsibility | Source |
|---|---|---|
| Physical simulation | Moves road users at 0.1-second intervals | [physics_engine.py](backend/simulation/physics_engine.py) |
| Scenario generation | Produces seeded motion patterns and fault conditions | [scenario_generator.py](backend/simulation/scenario_generator.py) |
| Sensor emulation | Applies geometric visibility checks, noise, delay and sensor faults | [sensor_emulator.py](backend/simulation/sensor_emulator.py) |
| Spatial occupancy | Maintains occupied, observed-empty and unknown entry regions | [occupancy.py](backend/core/occupancy.py) |
| Reachability | Estimates bounded two-dimensional movement | [reachability.py](backend/core/reachability.py) |
| Conflict assessment | Evaluates possible spatial and temporal overlap | [conflict_engine.py](backend/core/conflict_engine.py) |
| Braking calculations | Computes stopping distance and available margin | [braking.py](backend/core/braking.py) |
| Safety state machine | Controls warning escalation, release and fault recovery | [safety_state.py](backend/core/safety_state.py) |
| Ground truth | Evaluates physical footprint contact independently | [ground_truth.py](benchmark/ground_truth.py) |

### 3.3 Technical contribution

Radar-based pedestrian detection and roadside collision-warning systems already exist. Published research also describes reachable-area prediction followed by roadside LED warnings.

Our contribution is the explicit treatment of hidden occupancy at bus-obstructed crossings, combined with bounded movement prediction, braking-aware warning priority and documented failure behaviour.

#### A. Explicit spatial occupancy

The occupancy model distinguishes three conditions:

| Occupancy state | Meaning |
|---|---|
| `Occupied` | A road-user observation supports occupancy |
| `Observed-Empty` | Available observations support an empty region |
| `UNKNOWN` | The region cannot be adequately observed |

The sensor emulator evaluates sightlines against the bus geometry using ray-based intersection checks.

A previously observed pedestrian track can persist for up to 3.5 seconds while its projected footprint intersects unknown space.

Missing observations do not establish that the road is clear.

#### B. Bounded reachable-zone prediction

CHAKSHU estimates possible two-dimensional road-user movement over a six-second prediction horizon.

The implementation does not require motorcycles to remain in fixed lanes. Reachable envelopes account for longitudinal movement, lateral displacement and bounded motion uncertainty.

For a candidate physical conflict region:

$$
T_v = [t_{v,min}, t_{v,max}]
$$

$$
T_p = [t_{p,min}, t_{p,max}]
$$

A potential conflict requires overlapping vehicle and pedestrian occupancy intervals:

$$
T_v \cap T_p \neq \varnothing
$$

Temporal overlap alone is insufficient. The implementation also requires supporting physical footprint overlap. Longer-range overtaking predictions require persistent evidence.

The model supports mixed-traffic movement within its configured bounds. It cannot predict every abrupt or unobserved manoeuvre.

#### C. Braking-aware warning priority

The engine evaluates stopping distance using:

$$
D_{stop} = vt_r + \frac{v^2}{2a_{eff}}
$$

Where:

| Symbol | Definition |
|---|---|
| $v$ | Approach speed in metres per second |
| $t_r$ | Assumed rider reaction time |
| $a_{eff}$ | Effective braking deceleration |
| $D_{stop}$ | Required stopping distance |

The stopping margin is:

$$
M = D_{available} - D_{stop}
$$

A negative margin indicates insufficient available distance under the modeled assumptions.

This calculation does not certify actual braking capability, tyre grip or rider response.

### 3.4 Five-state safety machine

| State | Interpretation | Advisory behaviour |
|---|---|---|
| `MONITORING` | No active predictive conflict or general caution | Permanent crossing controls remain authoritative |
| `OCCLUDED` | Hidden pedestrian entry risk or uncertain passing movement | General caution |
| `CONFLICT` | Predicted overlap in space and time | Active caution warning |
| `CRITICAL` | Predicted overlap with a currently detected pedestrian and no remaining stopping margin | Immediate reduce-speed warning |
| `DEGRADED` | Required observations are missing or invalid | Predictive output suspended; obey fixed signs |

```mermaid
flowchart LR
    A["MONITORING"] --> B["OCCLUDED"]
    B --> C["CONFLICT"]
    C --> D["CRITICAL"]

    A -. Invalid observations .-> E["DEGRADED"]
    B -. Invalid observations .-> E
    C -. Invalid observations .-> E
    D -. Invalid observations .-> E

    E -. Healthy observations restored .-> F["Re-evaluate risk"]
    F --> A
    F --> B
    F --> C
    F --> D
```

The diagram represents the conceptual escalation path. Intermediate states may be bypassed when the current observations justify immediate escalation.

Implementation rules:

- Escalation occurs immediately.
- Packets older than 300 ms are rejected.
- Future timestamps and failed sensor heartbeats trigger degraded operation.
- Recovery from a fault requires two healthy updates.
- Other warning releases require three lower-priority updates.
- No operating state displays a green "safe to cross" signal.
- An inactive warning never constitutes crossing clearance.

General caution cannot replace a timely predictive warning. When sensing becomes unavailable, the system loses predictive coverage.

### 3.5 Local operation and system dependencies

| Dependency | Required for core local operation? |
|---|---|
| Vehicle-mounted hardware | No |
| Smartphone application | No |
| GPS positioning | No |
| V2X connectivity | No |
| Internet connection | No, after dependency installation |
| External inference API | No |
| Cloud model training | No |

The local simulation, decision engine and warning interface operate without external service calls.

The hosted Render workbench requires internet access because the browser connects to a remote server. The workbench's offline-mode switch represents a simulated fault setting; it does not physically disconnect the browser or server.

---

## 4. Setup and Reproducibility

### 4.1 Technology stack

| Layer | Implementation |
|---|---|
| Backend | Python, FastAPI, Uvicorn |
| Frontend | React, TypeScript, Vite |
| Simulation | Custom physical and geometric simulation |
| Decision engine | Deterministic Python implementation |
| Benchmarking | Seeded scenario evaluation |
| Automated testing | pytest |
| Data and audit export | JSON, CSV |
| Deployment | Multi-stage Docker build, Render |

Recommended local environment:

- Python 3.13
- Node.js 22.19
- npm
- Git
- Modern Chromium-based browser

The Docker runtime uses Python 3.12 and Node.js 22 for the frontend build.

### 4.2 Clone the repository

```bash
git clone https://github.com/ANKITDEVOPS41/CHAKSHU.git
cd CHAKSHU
```

### 4.3 Windows PowerShell

Run the following commands from the repository root:

```powershell
python -m venv .venv

.\.venv\Scripts\python.exe -m pip install -r requirements.txt

cd frontend
npm ci
npm run build
cd ..

powershell -NoProfile -ExecutionPolicy Bypass -File .\start.ps1
```

For subsequent runs:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\start.ps1
```

The [startup script](start.ps1) launches FastAPI and Vite, checks service health and prints the local console address.

Open:

- Workbench: http://127.0.0.1:5173/
- API health: http://127.0.0.1:8000/api/health

### 4.4 Linux / WSL2

Create the Python environment and install dependencies:

```bash
python3 -m venv .venv
source .venv/bin/activate

python -m pip install -r requirements.txt

(cd frontend && npm ci && npm run build)
```

Start the backend:

```bash
python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
```

In a second terminal, from the repository root:

```bash
cd frontend
npm run dev -- --host 127.0.0.1 --port 5173 --strictPort
```

Open the workbench at:

```text
http://127.0.0.1:5173/
```

The production frontend build can also be served directly by FastAPI:

```text
http://127.0.0.1:8000/
```

### 4.5 Docker single-service deployment

The [Dockerfile](Dockerfile) builds the React frontend in a separate stage and copies the production assets into the Python runtime.

Build the image:

```bash
docker build -t chakshu:v2.0 .
```

Run the container:

```bash
docker run --rm -p 8000:8000 chakshu:v2.0
```

Open:

```text
http://localhost:8000/
```

The [render.yaml](render.yaml) deployment configuration uses the same Docker image structure and `/api/health` for service health checks.

### 4.6 API verification

Check the local API:

```bash
curl http://127.0.0.1:8000/api/health
```

The response should include the following fields:

```json
{
  "status": "ok",
  "processing_hz": 10,
  "offline_capable": true
}
```

Principal evaluation endpoints:

| Method | Endpoint | Purpose |
|---|---|---|
| `GET` | `/api/health` | Service health and local-processing capability |
| `POST` | `/api/sim/custom` | Execute a custom simulation |
| `GET` | `/api/benchmark/cases` | Retrieve and filter benchmark cases |
| `GET` | `/api/benchmark/case/{case_id}/replay` | Replay a saved case with its original conditions |
| `POST` | `/api/sim/export` | Export the selected simulation audit |

### 4.7 Automated release checks

**[MEASURED PoC RESULT] — v2.0 release verification record.**

| Verification | Result |
|---|---|
| Core safety and integration tests | 59/59 passing |
| Deployment-endpoint checks | 3/3 passing |
| Total automated tests | **62/62 passing** |
| Frontend production build | Passing |

Reproduce the backend test suite from the repository root after activating the Python environment:

```bash
pytest
```

Reproduce the frontend production build:

```bash
cd frontend
npm run build
```

The test count describes our release verification run. It is not a claim of independent road-safety certification or field validation.

### 4.8 Reproduce the benchmark

From the repository root, activate the Python environment and execute:

```bash
python benchmark/run_benchmark.py --scenarios 1000 --seed 2026
```

The command generates:

- [results/benchmark_summary.json](results/benchmark_summary.json)
- [results/benchmark_cases.csv](results/benchmark_cases.csv)

The benchmark command replaces the saved reports. Copy the existing files before running it if the original release timings need to be preserved.

Seeded scenario trajectories and warning decisions are repeatable. Wall-clock latency measurements vary with hardware, operating system and runtime load.

For a smaller demonstration without replacing the saved reports, use the benchmark workbench interface.

<details>
<summary>Optional: record a local demonstration on Windows</summary>

Start the local application first. Install Chrome or Edge, FFmpeg and an English Windows SAPI voice.

From the repository root:

```powershell
.\.venv\Scripts\python.exe -m pip install playwright==1.66.1

.\.venv\Scripts\python.exe -m playwright install ffmpeg

.\.venv\Scripts\python.exe scripts\record_demo.py
```

The recording script saves silent and locally narrated MP4 files under `docs/videos/`.

Generated videos are excluded from Git and the submission ZIP.

</details>

### 4.9 Repository structure

```text
CHAKSHU/
├── backend/
│   ├── core/
│   └── simulation/
├── frontend/
├── benchmark/
│   ├── run_benchmark.py
│   └── ground_truth.py
├── data/
│   └── site_geometry.json
├── docs/
│   └── console.png
├── results/
│   ├── benchmark_summary.json
│   └── benchmark_cases.csv
├── scripts/
├── tests/
├── requirements.txt
├── pytest.ini
├── start.ps1
├── Dockerfile
├── render.yaml
└── README.md
```

| Directory | Contents |
|---|---|
| [backend/](backend/) | Decision engine, physical simulation, sensor emulation and API |
| [frontend/](frontend/) | React engineering workbench and visual telemetry |
| [benchmark/](benchmark/) | Independent ground truth and reproducible evaluation |
| [data/](data/) | Synthetic site geometry and configuration |
| [docs/](docs/) | Project documentation and workbench screenshot |
| [results/](results/) | Saved benchmark metrics and individual case records |
| [scripts/](scripts/) | Supporting execution and recording utilities |
| [tests/](tests/) | Automated software verification |

---

## 5. Data, Deployment and Preliminary Unit Economics

### 5.1 Synthetic scenario data

The [site geometry configuration](data/site_geometry.json) defines the bus bay, crossing, kerb and sensor positions in metres.

The scenario generator produces:

- Bus-obstructed pedestrian crossings.
- Motorcycle overtaking manoeuvres.
- Multiple approaching motorcycles.
- Stationary pedestrians.
- Pedestrian direction reversals.
- Sudden pedestrian emergence.
- Empty crossings.
- Rain-related sensing uncertainty.
- Night glare.
- Approach and kerb sensor dropout.
- Delayed and stale observations.

No surveyed Balugaon geometry or physical radar recordings are represented as field data.

The benchmark case export contains 4,000 rows, corresponding to 1,000 scenarios evaluated across four decision methods.

### 5.2 Case-level audit records

The [benchmark_cases.csv](results/benchmark_cases.csv) file exposes the following field groups:

| Field group | Representative columns |
|---|---|
| Scenario identity | `case`, `seed`, `cohort`, `motion`, `bus_present`, `method` |
| Weather conditions | `rain_intensity`, `night_glare` |
| Sensor faults | `kerb_sensor_dropped`, `approach_sensor_dropped`, `stale_packet_ms` |
| Connectivity condition | `offline_mode` |
| Event timing | `collision_s`, `first_warning_s`, `lead_s`, `stopping_lead_s` |
| Evaluation outcome | `hit`, `false_warning`, `late` |
| Exposure | `frames`, `degraded_frames`, `caution_frames`, `caution_episodes` |

Blank timing values indicate unavailable or inapplicable measurements.

Case Replay allows evaluators to inspect the original conditions associated with a selected benchmark row.

### 5.3 Preliminary installation cost

**[MODELED CALCULATION] — Estimated field-pilot cost per monitored carriageway.**

| Component | Lower estimate | Upper estimate |
|---|---:|---:|
| Two approach radar units | ₹70,000 | ₹1,40,000 |
| Kerb occupancy sensing | ₹20,000 | ₹45,000 |
| Local edge controller | ₹15,000 | ₹30,000 |
| Approved warning displays | ₹40,000 | ₹90,000 |
| Power, mounting and installation | ₹55,000 | ₹1,10,000 |
| **Total per carriageway** | **₹2,00,000** | **₹4,15,000** |

Estimated cost for two monitored carriageways: ₹4.00–8.30 lakh under the same component assumptions.

These are preliminary engineering estimates. Supplier quotations and site-specific installation assessments remain pending.

The estimate excludes:

- Major civil works.
- Certification and statutory approvals.
- Taxes.
- Recurring maintenance.
- Site-specific infrastructure modifications.

### 5.4 Proposed deployment stakeholders

| Stakeholder | Proposed responsibility |
|---|---|
| NHAI | Highway site approval and infrastructure integration |
| Odisha Works Department | State-road deployment and engineering review |
| District Road Safety Committee | Site prioritisation and safety evaluation |
| Responsible highway concessionaire | Installation, maintenance and equipment health monitoring |

No deployment agreement or field approval is claimed.

CHAKSHU supplements raised crossings, advance yield lines, lighting, bus-bay improvements and speed-calming measures. It does not replace them.

Where conventional civil engineering adequately removes the conflict, that treatment should take priority.

### 5.5 Balugaon pilot sequence

```mermaid
flowchart TD
    A["Phase 1 — Site geometry and coverage survey"]
    B["Phase 2 — Shadow-mode logging"]
    C["Phase 3 — Independent annotated conflict audit"]
    D["Phase 4 — Road-authority-approved warning trial"]
    E["Phase 5 — Exposure-adjusted impact evaluation"]

    A --> B --> C --> D --> E
```

| Phase | Required work |
|---|---|
| **1. Site survey** | Verify crossing geometry, bus stopping positions, sensor coverage, approach speeds, mounting access and warning distance |
| **2. Shadow mode** | Record observations and predictions without activating public warnings |
| **3. Independent audit** | Compare predictions with manually annotated conflicts; investigate misses, late warnings and unnecessary activations |
| **4. Controlled warning trial** | Activate approved advisory displays only after engineering review and road-authority authorisation |
| **5. Impact evaluation** | Measure changes in road-user behaviour and near-conflicts, adjusted for traffic exposure |

### 5.6 Proposed field evaluation KPIs

| KPI | Measurement |
|---|---|
| Approach-speed reduction | Change in median and upper-percentile speeds at a fixed upstream reference point |
| Rider yielding rate | Proportion of eligible vehicle-pedestrian interactions in which riders yield |
| Near-conflict rate | Independently annotated hazardous interactions per unit of crossing exposure |
| Warning lead time | Time between warning activation and the relevant observed conflict |
| False-warning burden | Unnecessary warning activations and duration |
| Predictive availability | Proportion of operating time with valid sensor coverage |

We do not claim that synthetic recall translates directly into fewer fatalities.

### 5.7 Scalability and future roadmap

The roadside deployment model makes warnings available to passing road users without requiring compatible vehicle electronics.

Each installation still requires its own geometry, coverage and warning-distance assessment.

| Stage | Engineering objective |
|---|---|
| Current release | v2.0 software PoC, reproducible benchmarks and fault-injection evaluation |
| 0–6 months | Physical sensor bench testing, calibration, independent scenario evaluation and proposed site survey |
| 6–12 months | Seek technical review and road-authority approval for Balugaon shadow-mode evaluation |
| 12–24 months | Consider additional surveyed bus-bay and school-zone crossings following successful pilot evaluation |
| Subsequent development | Weather-related sensing improvements, lower-cost component evaluation and optional V2X integration |

These are proposed development stages, subject to funding, technical validation and institutional approval.

---

## 6. Road Safety Impact, Benchmark Results and Known Limitations

### 6.1 Stopping-distance example

**[MODELED CALCULATION]**

Consider a motorcycle approaching a bus-obstructed crossing at 45 km/h.

| Parameter | Scenario assumption |
|---|---:|
| Approach speed | 45 km/h |
| Converted speed | 12.5 m/s |
| Reaction time | 2.0 s |
| Effective braking deceleration | 3.0 m/s² |
| Mutual visibility distance | 15 m |
| Assumed upstream warning distance | 70 m |

Required stopping distance:

$$
D_{stop} = 12.5(2.0) + \frac{12.5^2}{2(3.0)}
$$

$$
D_{stop} = 51.04\ m
$$

At the assumed mutual visibility distance:

$$
15 - 51.04 = -36.04\ m
$$

At the assumed upstream warning distance:

$$
70 - 51.04 = +18.96\ m
$$

Additional warning opportunity at unchanged speed:

$$
\Delta t = \frac{70-15}{12.5} = 4.40\ s
$$

The modeled intervention provides an additional 4.40 seconds of warning opportunity and approximately 19.0 metres of stopping margin.

These are scenario calculations. The 70 m warning distance is an assumption, not verified physical sensor performance.

Under less favourable braking conditions, the available distance may remain insufficient.

For example, at 60 km/h, a reaction time of 2.0 seconds and effective deceleration of 2.0 m/s², the required stopping distance increases to 102.78 m. A warning issued at 70 m would leave a modeled deficit of 32.78 m.

CHAKSHU cannot compensate for excessive approach speed, inadequate braking capability or a rider who ignores the warning.

### 6.2 Benchmark methodology

**[MEASURED PoC RESULT] — Saved v2.0 software benchmark.**

| Configuration | Value |
|---|---|
| Total scenarios | 1,000 |
| Master seed | 2026 |
| Simulation frequency | 10 Hz |
| Nominal cohort | 620 scenarios |
| Degraded cohort | 380 scenarios |
| Nominal physical conflicts | 272 |
| Degraded physical conflicts | 161 |
| Ground truth | Independent physical footprint contact evaluation |
| Field sensor validation | Not performed |

The evaluator checks physical contact between moving rectangular footprints, including contact occurring between simulation ticks.

Four warning methods are evaluated against the same physical scenarios:

| Method | Decision mechanism |
|---|---|
| Line-of-Sight | Warns when the pedestrian becomes geometrically visible from the rider's viewpoint |
| Presence-Based | Warns on pedestrian detection in the configured kerb region |
| CHAKSHU | Evaluates sensor observations, reachable-zone overlap, braking margin and unknown occupancy |
| CHAKSHU Without Unknown | Runs the same decision architecture with explicit hidden-occupancy modelling disabled |

The Line-of-Sight baseline uses ideal geometric visibility. It does not represent a measured human driver's detection performance.

### 6.3 Nominal performance

**[MEASURED PoC RESULT] — 620 scenarios, including 272 physical conflicts.**

| Metric | CHAKSHU | Line-of-Sight | Presence-Based | Without Unknown |
|---|---:|---:|---:|---:|
| Physical conflicts | 272 | 272 | 272 | 272 |
| Correctly warned conflicts | 270 | 272 | 220 | 270 |
| Missed conflicts | 2 | 0 | 52 | 2 |
| False warnings | 48 | 292 | 261 | 46 |
| Late warnings | 131 | 241 | 13 | 138 |
| Conflict recall | **99.26%** | 100.00% | 80.88% | 99.26% |
| False-warning rate | **13.79%** | 83.91% | 75.00% | 13.22% |
| Late warnings among hits | **48.52%** | 88.60% | 5.91% | 51.11% |
| Median warning lead | **4.26 s** | 1.48 s | 5.38 s | 4.18 s |
| P25 warning lead | 1.85 s | 1.00 s | 4.74 s | 1.45 s |
| P50 decision latency | 0.077 ms | 0.0025 ms | 0.0017 ms | 0.0643 ms |
| P95 decision latency | 0.136 ms | 0.0042 ms | 0.0027 ms | 0.1239 ms |
| Availability | 100.00% | 100.00% | 100.00% | 100.00% |
| General caution fraction | 56.87% | 0.00% | 0.00% | 0.98% |

Compared with Line-of-Sight, CHAKSHU produced a median warning lead improvement of 2.78 seconds and substantially fewer false warnings.

Presence-Based warning produced earlier warnings among its detected conflicts, but missed 52 of the 272 physical conflicts and generated 261 false warnings.

CHAKSHU missed two conflicts under nominal conditions. Both involved sudden pedestrian emergence.

Of the 270 detected conflicts, 131 warnings were classified as late under the benchmark's stopping-time criterion.

Therefore, only 139 of the 272 nominal conflicts received a non-late predictive warning:

$$
\frac{139}{272} \times 100 = 51.10\%
$$

High conflict recall does not establish sufficient stopping opportunity.

### 6.4 Degraded performance

**[MEASURED PoC RESULT] — 380 scenarios, including 161 physical conflicts.**

This cohort includes rain, night glare, sensor dropout and stale-packet injection.

| Metric | CHAKSHU | Line-of-Sight | Presence-Based | Without Unknown |
|---|---:|---:|---:|---:|
| Physical conflicts | 161 | 161 | 161 | 161 |
| Correctly warned conflicts | 75 | 161 | 85 | 75 |
| Missed conflicts | 86 | 0 | 76 | 86 |
| False warnings | 39 | 182 | 130 | 37 |
| Late warnings | 42 | 146 | 19 | 42 |
| Conflict recall | **46.58%** | 100.00% | 52.80% | 46.58% |
| False-warning rate | **17.81%** | 83.11% | 59.36% | 16.89% |
| Late warnings among hits | **56.00%** | 90.68% | 22.35% | 56.00% |
| Median warning lead | **4.27 s** | 1.20 s | 5.18 s | 4.19 s |
| P25 warning lead | 0.92 s | 0.73 s | 4.48 s | 0.92 s |
| P50 decision latency | 0.010 ms | 0.0021 ms | 0.0014 ms | 0.0081 ms |
| P95 decision latency | 0.120 ms | 0.0040 ms | 0.0023 ms | 0.1115 ms |
| Availability | 46.87% | 100.00% | 66.60% | 46.87% |
| General caution fraction | 81.08% | 0.00% | 33.40% | 53.62% |

All 86 degraded CHAKSHU conflict misses occurred when sensor dropout or stale packets forced the engine into `DEGRADED` and suspended predictive warnings.

The saved case records attribute these misses to:

| Fault condition | Missed conflicts |
|---|---:|
| Stale packets | 31 |
| Approach sensor loss | 29 |
| Kerb sensor loss | 26 |
| **Total** | **86** |

Suspending prediction prevents the engine from issuing unsupported conflict estimates. It also leaves approaching road users without active predictive protection during those intervals.

The degraded median warning lead is calculated only over detected conflicts. It does not account for the 86 missed conflicts.

These results identify sensor coverage and availability as primary engineering requirements for subsequent field development.

### 6.5 Unknown-occupancy ablation

We evaluated the contribution of explicit unknown-occupancy modelling by disabling that component while retaining the remaining CHAKSHU decision architecture.

**[MEASURED PoC RESULT] — Nominal cohort.**

| Metric | Without Unknown | With Unknown |
|---|---:|---:|
| Detected conflicts | 270 | 270 |
| Late warnings | 138 | 131 |
| False warnings | 46 | 48 |
| Median warning lead | 4.18 s | 4.26 s |
| General caution fraction | 0.98% | 56.87% |
| General caution duration | 37.3 s | 2,158.4 s |

Explicit unknown occupancy reduced late warnings from 138 to 131 without increasing the number of detected conflicts.

The trade-off was two additional false warnings and considerably longer general caution duration.

The ablation supports a limited improvement in warning timing under the tested assumptions. It does not establish that the resulting warning burden is acceptable to real road users.

Human-factors evaluation and independent field observation are required before deploying public warnings.

### 6.6 Where it fails

The current implementation has several known limitations.

| Failure condition | Current behaviour | Remaining limitation |
|---|---|---|
| Sudden pedestrian emergence | Re-evaluates risk as observations arrive | A pedestrian may enter the conflict region before adequate warning is possible |
| Bus obstructing all sensor viewpoints | Retains unknown occupancy or suspends unsupported prediction | Cannot determine whether the hidden region contains a pedestrian |
| Heavy rain | Applies configured sensor uncertainty and modeled weather effects | Physical radar performance in monsoon conditions remains unmeasured |
| Night glare | Models observation degradation | Nighttime field detection accuracy remains unknown |
| Kerb sensor dropout | Enters `DEGRADED` and suspends prediction | Pedestrian entry may remain unobserved |
| Approach radar dropout | Enters `DEGRADED` and suspends prediction | Approach speed and vehicle movement become unavailable |
| Stale sensor packets | Rejects invalid observations | Predictive coverage is reduced |
| Irregular lateral movement | Uses bounded two-dimensional reachability | Movement outside the configured bounds may be missed |
| Alert fatigue | Separates general caution from predictive alerts | Real rider response to repeated warnings has not been evaluated |
| Rider non-compliance | Issues advisory warnings | Cannot enforce braking or yielding |
| Power loss | Electronic warning output becomes unavailable | Permanent physical crossing controls must remain in place |
| Rural internet loss | Local operation can continue after installation | Remote monitoring becomes unavailable; hosted access requires internet |

Additional limitations:

- Nominal late-warning rate remains 48.52% among detected conflicts.
- Degraded conflict recall remains 46.58%.
- Predictive availability in the degraded cohort is 46.87%.
- Pedestrian reversals accounted for 29 of the 48 nominal false warnings.
- The simulator assumes stable track identities, a mapped obstruction and synthetic sensor errors.
- Development included inspection of seed 2026. Independent unseen-seed evaluation is required before drawing broader generalisation conclusions.
- Physical radar calibration, site-specific coverage assessment and actual installation reliability remain unvalidated.
- No measured reduction in crashes, injuries or fatalities is claimed.

The current release supports inspection and software-level evaluation of the proposed mechanism. It is not ready for unsupervised public-road deployment.

### 6.7 Metric definitions

| Metric | Definition |
|---|---|
| Conflict recall | Physical conflict scenarios receiving a qualifying predictive warning before first contact, divided by all physical conflict scenarios |
| False-warning rate | Non-conflict scenarios receiving a predictive warning, divided by all non-conflict scenarios |
| Warning lead | Time from first qualifying predictive alert to first physical contact |
| Late-warning rate | Detected conflicts whose warning lead falls below the modeled stopping-time criterion, divided by detected conflicts |
| Availability | Fraction of evaluated frames outside `DEGRADED` |
| General caution fraction | Fraction of evaluated frames in `OCCLUDED` or `DEGRADED` |
| Decision latency | Wall-clock execution time of the decision call, excluding sensor generation, evaluation, serialisation and rendering |

Only `CONFLICT` and `CRITICAL` count as predictive alerts.

The benchmark classifies a detected conflict as late when:

$$
t_{lead} < 2 + \frac{v}{2a_{eff}}
$$

For this benchmark:

$$
a_{eff} = 3 - rain\_intensity
$$

The late-warning criterion represents the modeled time-equivalent stopping-distance requirement. It is not an observed human reaction-time measurement.

Evaluation continues until first physical contact or until the end of a non-conflict scenario.

Full-precision values and individual scenario outcomes remain available in the saved repository artifacts:

- [Benchmark Summary — JSON](results/benchmark_summary.json)
- [Case-Level Benchmark Results — CSV](results/benchmark_cases.csv)
- [Benchmark Implementation](benchmark/)
- [Automated Test Suite](tests/)

---

## 7. Live Demo, Video and Submission Links

| Resource | Access |
|---|---|
| **Live Deployed Workbench** | [Open CHAKSHU on Render](https://chakshu-road-safety.onrender.com/) |
| **Official Demo Video — under 2 minutes** | [Watch CHAKSHU Demo on Google Drive](https://drive.google.com/file/d/1LKlg5M-ORI8Ms4GZ6Ev-Z3wHuZZH-3aL/view?usp=drivesdk) |
| **Public Source Repository** | [github.com/ANKITDEVOPS41/CHAKSHU](https://github.com/ANKITDEVOPS41/CHAKSHU) |
| **Benchmark Summary** | [benchmark_summary.json](results/benchmark_summary.json) |
| **Case-Level Evidence** | [benchmark_cases.csv](results/benchmark_cases.csv) |
| **Pitch Deck** | Submitted via IIT Madras Road Safety Hackathon 2027 (Unstop) portal |

**Render cold-start note:** The free-tier web service spins down after 15 minutes without inbound traffic. Allow approximately 45–60 seconds for startup when opening the workbench after inactivity. See [Render's free-tier documentation](https://render.com/docs/free).

The hosted workbench is provided for demonstration and evaluation. It is not intended to serve live roadside safety infrastructure.

For unrestricted local inspection, use the setup instructions in [Section 4](#4-setup-and-reproducibility).

---

## 8. Team FusionX

**C. V. Raman Global University, Bhubaneswar, Odisha, India**

| Team member | Technical ownership |
|---|---|
| **Ankit Dash** — Team Lead | System Architecture, Safety Algorithms & Full-Stack Workbench |
| **Snehashree Panda** | Edge Sensing, Fault Injection & Degraded-Mode Validation |
| **Akanksha Pattanaik** | Benchmark Suite, Evidence Analysis & Pilot Planning |
| **Rakhsanda Tanweer** | Reachable-Zone Geometry, Telemetry & Documentation |

### Development approach

We designed CHAKSHU around a specific road geometry problem rather than a general traffic-monitoring application.

The release separates physical ground truth, simulated observations, decision logic and evaluation. It exposes missed conflicts, late warnings and sensor failures through the same workbench used to demonstrate successful interventions.

Our immediate engineering priority is to reduce late warnings and improve predictive availability before seeking an authorised shadow-mode field trial.

---

## 9. References

**[1] Ministry of Road Transport and Highways (MoRTH), Government of India.**  
*Road Accidents in India 2024.* Executive Summary and Chart 1.9.

- [Official MoRTH Report](https://morth.gov.in/backend/documents/uploaded/Road%20Accidents%20in%20India%20-%202024.pdf)
- [MoSPI Road Accident Statistics](https://esankhyiki.mospi.gov.in/macroindicators?product=roadaccident)

**[2] Centre of Excellence for Road Safety (CoERS), IIT Madras.**  
*Road Safety Innovation Challenge & Hackathon 2027.* Theme 2 — Protecting Two-Wheeler Riders and Pedestrians.

- [Official Competition Website](https://coers.iitm.ac.in/road-safety-hackathon-2027/)
- [Competition Theme and Submission Brief](https://api.unstop.com/hackathons/road-safety-innovation-challenge-and-hackathon-2027-iit-madras-1849206)

**[3] Federal Highway Administration (FHWA).**  
*Investigating Improvements to Pedestrian Crossings With an Emphasis on the Rectangular Rapid-Flashing Beacon.* Appendix: Pedestrian Treatments. FHWA-HRT-15-043, 2015.

- [Multiple-Threat Crashes and Advance Yield-Line Treatments](https://www.fhwa.dot.gov/publications/research/safety/15043/008.cfm)

**[4] The Times of India.**  
*26 accident-prone stretches spotted along NH-16 in Khurda district*, 2026.

- [Khordha NH-16 Road Safety Audit Reporting](https://timesofindia.indiatimes.com/city/bhubaneswar/26-accident-prone-stretches-spotted-along-nh-16-in-khurda-district/articleshow/129832142.cms)

**[5] Journal of Advanced Transportation.**  
*A Before-and-After Study of a Collision Risk Detecting and Warning System on Local Roads*, 2023.

- DOI: [10.1155/2023/6894065](https://doi.org/10.1155/2023/6894065)

**[6] Traffic and Parking Control Co. (TAPCO).**  
*Smart Crosswalk Portfolio — Radar-Based Passive Pedestrian Detection.*

- [Commercial Smart Crosswalk Reference](https://www.tapconet.com/smart-crosswalk)

---

### Release statement

CHAKSHU v2.0 demonstrates a software implementation of occlusion-aware roadside conflict prediction, braking-aware advisory warnings and explicit failure handling.

The repository provides executable source code, synthetic scenario data, automated tests, saved benchmark results and case-level replay for technical inspection.

Physical sensing accuracy, warning effectiveness, site suitability, maintenance requirements and actual road safety outcomes remain to be established.

**No warning is a guarantee of safety. No operating state grants permission to cross.**

---

**CHAKSHU · Team FusionX**  
**IIT Madras Road Safety Innovation Challenge & Hackathon 2027**  
**Theme 2 — Protecting Two-Wheeler Riders and Pedestrians**
