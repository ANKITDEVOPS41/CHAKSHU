r"""Record the local CHAKSHU workbench and produce two synchronized 1080p MP4s.

Run the app with start.ps1 first, then install the optional recording tool:
    .\.venv\Scripts\python.exe -m pip install playwright==1.66.1
    .\.venv\Scripts\python.exe -m playwright install ffmpeg
    .\.venv\Scripts\python.exe scripts\record_demo.py

Google Chrome or Microsoft Edge, FFmpeg and Windows SAPI are required.
The browser uses an isolated context, the API remains local, and no benchmark
files are rewritten. The MP4s are produced under docs/videos.
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from urllib.request import urlopen

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "docs" / "videos"
WIDTH, HEIGHT, FPS = 1920, 1080, 30
DURATION = 110

# Each clip starts at its own absolute timestamp and has room to complete.
NARRATION = [
    (1, "A pedestrian steps out in front of a stopped bus. A motorcycle approaches from behind. The bus blocks their view, leaving little time to react."),
    (12, "CHAKSHU combines two independent roadside viewpoints. The software estimates when the motorcycle and pedestrian may occupy the same part of the road."),
    (25, "The comparison timeline shows when CHAKSHU warns and when the pedestrian becomes visible to the rider. The shaded region is the rider's geometric blind zone."),
    (37, "The roadside sign gives caution only. The system never grants permission to cross. The live chart shows stopping margin and time to conflict."),
    (47, "Now we inject a lost kerb sensor and stale packets. The system enters degraded mode, rejects invalid data and suspends predictive warnings."),
    (60, "The local audit records decisions, faults and stopping margins."),
    (67, "In one thousand synthetic scenarios, nominal conflict recall was ninety nine point two six percent, with thirteen point seven nine percent false warnings."),
    (77, "Degraded conditions are reported separately. A saved missed conflict can be replayed to examine the actual simulation and sensor observations."),
    (90, "The physics lab calculates stopping distance using speed, reaction time and deceleration. These values illustrate a model and do not guarantee a stop."),
    (101, "The proposed Balugaon pilot requires a site survey, shadow observation, independent audit, approved warning trial and impact evaluation."),
]


def run(*args: str) -> None:
    print("+", " ".join(map(str, args)), flush=True)
    subprocess.run(list(map(str, args)), check=True)


def check_dependencies(base: str) -> Path:
    for program in ("ffmpeg", "ffprobe", "powershell"):
        if not shutil.which(program):
            raise RuntimeError(f"{program} is required on PATH")
    candidates = [
        Path(os.environ.get("PROGRAMFILES", r"C:\Program Files"))
        / "Google/Chrome/Application/chrome.exe",
        Path(os.environ.get("PROGRAMFILES(X86)", r"C:\Program Files (x86)"))
        / "Microsoft/Edge/Application/msedge.exe",
    ]
    browser = next((p for p in candidates if p.exists()), None)
    if browser is None:
        raise RuntimeError("Install Chrome or Edge to record the workbench")
    with urlopen(base.rstrip("/") + "/api/health", timeout=5) as response:
        health = json.load(response)
    if health.get("status") != "ok":
        raise RuntimeError(f"Unexpected local API health: {health}")
    return browser


def synthetic_speech(directory: Path) -> list[Path]:
    """Use installed Windows voices and render individual timestamped clips."""
    lines = directory / "narration.json"
    lines.write_text(json.dumps([line for _, line in NARRATION]), encoding="utf-8")
    ps = directory / "speech.ps1"
    ps.write_text(
        r"""
param([string]$TextPath, [string]$OutputPath)
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Speech
$engine = New-Object System.Speech.Synthesis.SpeechSynthesizer
$voices = $engine.GetInstalledVoices() | Where-Object {$_.Enabled}
$voice = $voices | Where-Object {$_.VoiceInfo.Name -eq 'Microsoft Heera'} | Select-Object -First 1
if (-not $voice) { $voice = $voices | Where-Object {$_.VoiceInfo.Culture.Name -like 'en-*'} | Select-Object -First 1 }
if (-not $voice) { throw 'No installed English Windows SAPI voice is available.' }
$engine.SelectVoice($voice.VoiceInfo.Name)
$engine.Rate = 1
$engine.Volume = 100
$texts = Get-Content -Raw -Encoding UTF8 -LiteralPath $TextPath | ConvertFrom-Json
for ($i=0; $i -lt $texts.Count; $i++) {
    $file = Join-Path $OutputPath ("voice-{0:D2}.wav" -f $i)
    $engine.SetOutputToWaveFile($file)
    $engine.Speak([string]$texts[$i])
    $engine.SetOutputToNull()
}
Write-Host ("Local SAPI voice: " + $voice.VoiceInfo.Name)
$engine.Dispose()
""",
        encoding="utf-8",
    )
    run("powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", ps,
        "-TextPath", lines, "-OutputPath", directory)
    return [directory / f"voice-{i:02}.wav" for i in range(len(NARRATION))]


def get_duration(path: Path) -> float:
    output = subprocess.check_output([
        "ffprobe", "-v", "error", "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1", str(path),
    ], text=True)
    return float(output.strip())


def record(browser_path: Path, base: str, directory: Path) -> Path:
    """Capture the actual UI with a visible pointer in a disposable context."""
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True, executable_path=str(browser_path))
        context = browser.new_context(
            viewport={"width": WIDTH, "height": HEIGHT},
            screen={"width": WIDTH, "height": HEIGHT},
            device_scale_factor=1,
            record_video_dir=str(directory),
            record_video_size={"width": WIDTH, "height": HEIGHT},
            accept_downloads=True,
        )
        context.add_init_script(
            """document.addEventListener('DOMContentLoaded', () => {
              const cursor = document.createElement('div');
              cursor.setAttribute('aria-hidden', 'true');
              Object.assign(cursor.style, {
                position:'fixed', left:'0', top:'0', width:'22px', height:'26px',
                zIndex:'2147483647', pointerEvents:'none',
                background:'#ffffff', border:'1px solid #07111f',
                clipPath:'polygon(0 0, 0 92%, 29% 68%, 48% 100%, 61% 93%, 43% 62%, 78% 62%)',
                transform:'translate(-100px,-100px)',
              });
              document.body.append(cursor);
              document.addEventListener('mousemove', event => {
                cursor.style.transform = 'translate(' + event.clientX + 'px,' + event.clientY + 'px)';
              }, {passive:true});
            });"""
        )
        page = context.new_page()
        video = page.video
        start = time.monotonic()
        page.goto(base, wait_until="domcontentloaded")
        page.locator(".work[aria-busy=false]").wait_for(timeout=15000)
        page.get_by_role("button", name="Play", exact=True).wait_for()
        page.mouse.move(1600, 56)

        def at(seconds: float) -> None:
            delay = seconds - (time.monotonic() - start)
            if delay > 0:
                page.wait_for_timeout(int(delay * 1000))

        def point(locator, dx=0, dy=0) -> None:
            box = locator.bounding_box(timeout=5000)
            if not box:
                raise RuntimeError("Target is not visible during recording")
            page.mouse.move(box["x"] + box["width"] / 2 + dx,
                            box["y"] + box["height"] / 2 + dy, steps=24)

        def press(locator) -> None:
            point(locator)
            locator.click(timeout=5000)

        button = lambda name: page.get_by_role("button", name=name, exact=True)
        link = lambda name: page.get_by_role("link", name=name, exact=True)
        switch = lambda name: page.get_by_role("switch", name=name, exact=True)
        ready = lambda: page.locator(".work[aria-busy=false]").wait_for(timeout=10000)
        at(3)
        point(page.get_by_label("Scenario preset"))
        at(5)
        press(button("Play"))
        at(10.5)
        # The first demo enters CRITICAL before physical contact.
        page.locator(".twin .dockhead").get_by_text("CRITICAL").wait_for(timeout=5000)
        press(button("Pause"))
        at(13)
        point(page.locator(".twin .dockhead"))
        at(16)
        point(page.get_by_role("img", name="Rider visibility"))
        at(20)
        press(button("Compare"))
        at(22)
        point(page.locator(".comparison").get_by_text("Line-of-Sight"))
        at(25)
        press(page.get_by_role("checkbox", name="Rider blind cone"))
        at(27)
        press(page.get_by_role("checkbox", name="Rider blind cone"))
        at(29)
        press(page.get_by_role("checkbox", name="Unknown zone"))
        at(31)
        press(page.get_by_role("checkbox", name="Unknown zone"))
        at(33)
        point(page.locator(".display"))
        at(36)
        point(page.get_by_text("NO POSITIVE CLEARANCE SIGNAL"))
        at(39)
        point(page.locator(".scope"))
        at(42)
        press(button("Replay"))
        at(44)
        press(button("Pause"))
        at(46)
        press(switch("Drop kerb sensor"))
        ready()
        at(49)
        press(switch("Inject stale packets"))
        ready()
        page.get_by_text("SYSTEM DEGRADED").wait_for(timeout=5000)
        at(53)
        point(page.get_by_text("SYSTEM DEGRADED"))
        at(56)
        point(page.get_by_text("Stale packets rejected"))
        at(60)
        with page.expect_download(timeout=10000) as download:
            press(button("Export audit"))
        download.value.delete()
        at(65)
        press(link("Benchmark lab"))
        page.get_by_role("button", name="CHAKSHU Misses").wait_for(timeout=10000)
        at(68)
        point(page.get_by_role("region", name="Benchmark comparison by method"))
        at(73)
        press(page.get_by_role("button", name="Degraded 380"))
        at(76)
        point(page.get_by_role("region", name="Benchmark comparison by method"))
        at(79)
        press(page.get_by_role("button", name="Nominal 620"))
        at(81)
        press(button("CHAKSHU Misses"))
        at(83)
        press(page.locator(".lab-replay").first)
        ready()
        at(86)
        press(link("Physics lab"))
        page.get_by_role("slider", name="Motorcycle speed").wait_for()
        at(89)
        speed = page.get_by_role("slider", name="Motorcycle speed")
        point(speed)
        speed.fill("60")
        at(92)
        press(page.get_by_role("button", name="Monsoon Wet 2.0 m/s²"))
        at(96)
        press(link("Pilot plan"))
        at(98)
        point(page.get_by_text("Shadow-mode pilot", exact=True))
        at(101)
        press(page.get_by_role("button", name="2", exact=True))
        at(104)
        point(page.get_by_text("₹4.00–8.30 lakh"))
        at(DURATION)
        context.close()
        path = Path(video.path())
        browser.close()
        return path


def make_outputs(source: Path, audio: list[Path], directory: Path) -> None:
    no_voice = OUTPUT / "CHAKSHU_Demo_NoVoice.mp4"
    with_voice = OUTPUT / "CHAKSHU_Demo_WithVoice.mp4"
    # A 30 fps CFR export, with H.264 for broad player compatibility.
    run("ffmpeg", "-hide_banner", "-loglevel", "warning", "-y", "-i", source,
        "-t", str(DURATION), "-vf", f"fps={FPS},format=yuv420p",
        "-c:v", "libx264", "-preset", "veryfast", "-threads", "2", "-crf", "19",
        "-movflags", "+faststart", "-an", no_voice)
    arguments = ["ffmpeg", "-hide_banner", "-loglevel", "warning", "-y", "-i", str(no_voice)]
    filters = []
    for i, ((start, _), clip) in enumerate(zip(NARRATION, audio), 1):
        clip_duration = get_duration(clip)
        next_start = NARRATION[i][0] if i < len(NARRATION) else DURATION
        if clip_duration > next_start - start:
            raise RuntimeError(f"Narration clip {i} is {clip_duration:.1f}s and overlaps the next clip")
        arguments += ["-i", str(clip)]
        filters.append(f"[{i}:a]adelay={int(start*1000)}:all=1[a{i}]")
    labels = "".join(f"[a{i}]" for i in range(1, len(audio) + 1))
    filters.append(f"{labels}amix=inputs={len(audio)}:duration=longest:normalize=0,apad[a]")
    arguments += ["-filter_complex", ";".join(filters), "-map", "0:v", "-map", "[a]",
                  "-c:v", "copy", "-c:a", "aac", "-b:a", "96k", "-t", str(DURATION),
                  "-movflags", "+faststart", str(with_voice)]
    run(*arguments)
    for output in (no_voice, with_voice):
        seconds = get_duration(output)
        if not 100 <= seconds <= 115:
            raise RuntimeError(f"Video is outside the required duration: {output} ({seconds:.2f}s)")
        print(f"Verified {output}: {seconds:.2f} s, {output.stat().st_size:,} bytes", flush=True)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--url", default="http://127.0.0.1:5173")
    args = parser.parse_args()
    browser = check_dependencies(args.url)
    OUTPUT.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="chakshu-record-") as tmp:
        directory = Path(tmp)
        clips = synthetic_speech(directory)
        for i, (start, _) in enumerate(NARRATION):
            end = NARRATION[i + 1][0] if i + 1 < len(NARRATION) else DURATION
            if get_duration(clips[i]) > end - start:
                raise RuntimeError(f"Voiceover segment {i + 1} does not fit its slot")
        print("Recording 110 seconds. Leave the local application running.", flush=True)
        source = record(browser, args.url, directory)
        make_outputs(source, clips, directory)


if __name__ == "__main__":
    main()
