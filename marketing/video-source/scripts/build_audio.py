"""Generate synchronized neural TTS narration, original ambient fintech underscore, and SRT subtitles."""

from __future__ import annotations

import json
import pathlib
import subprocess
from typing import Final

import numpy as np
from scipy.io import wavfile
from scipy.signal import butter, filtfilt

ROOT: Final[pathlib.Path] = pathlib.Path(__file__).resolve().parent.parent
AUDIO_OUT_DIR: Final[pathlib.Path] = ROOT / "assets" / "audio"
AUDIO_OUT_DIR.mkdir(parents=True, exist_ok=True)

SR: Final[int] = 48_000
DURATION_SEC: Final[float] = 43.0
VOICE: Final[str] = "en-US-AndrewNeural"

# Each tuple: (id, start_sec, end_sec_budget, spoken_text, subtitle_text)
SCENES: list[tuple[str, float, float, str, str]] = [
    (
        "s1",
        0.60,
        5.80,
        "Every transaction tells a story.",
        "Every transaction tells a story.",
    ),
    (
        "s2",
        6.40,
        11.80,
        "When bursts and wash trades converge, some patterns deserve a closer look.",
        "When bursts and wash trades converge, some patterns deserve a closer look.",
    ),
    (
        "s3",
        12.40,
        17.80,
        "Meet Trade Sentinel AI. Built for explainable surveillance.",
        "Meet Trade Sentinel AI. Built for explainable surveillance.",
    ),
    (
        "s4",
        18.40,
        25.80,
        "Score every trade statelessly with Isolation Forest models and transparent rules.",
        "Score every trade statelessly with Isolation Forest models and transparent rules.",
    ),
    (
        "s5",
        26.40,
        34.80,
        "Turn suspicious activity into structured investigations, evidence, and audit trails.",
        "Turn suspicious activity into structured investigations, evidence, and audit trails.",
    ),
    (
        "s6",
        35.50,
        42.60,
        "Trade Sentinel AI. See beyond transactions. Uncover hidden risks.",
        "Trade Sentinel AI — See Beyond Transactions. Uncover Hidden Risks.",
    ),
]


def _fmt_srt_ts(sec: float) -> str:
    ms = int(round(sec * 1000))
    hrs = ms // 3_600_000
    ms %= 3_600_000
    mins = ms // 60_000
    ms %= 60_000
    secs = ms // 1000
    rem = ms % 1000
    return f"{hrs:02d}:{mins:02d}:{secs:02d},{rem:03d}"


def _probe_duration(path: pathlib.Path) -> float:
    out = subprocess.check_output(
        [
            "ffprobe",
            "-v",
            "error",
            "-show_entries",
            "format=duration",
            "-of",
            "json",
            str(path),
        ],
        text=True,
    )
    return float(json.loads(out)["format"]["duration"])


def generate_tts_and_srt() -> tuple[pathlib.Path, list[tuple[float, float]]]:
    """Generate per-scene TTS segments and combine cleanly at exact timestamps."""
    segments_dir = AUDIO_OUT_DIR / "tts_segments"
    segments_dir.mkdir(parents=True, exist_ok=True)

    intervals: list[tuple[float, float]] = []
    srt_lines: list[str] = []
    cmd_inputs: list[str] = []
    filter_parts: list[str] = []
    mix_labels: list[str] = []

    for idx, (sid, start_s, end_budget, text, sub_text) in enumerate(SCENES, start=1):
        mp3_path = segments_dir / f"{sid}.mp3"
        subprocess.run(
            ["edge-tts", "--voice", VOICE, "--rate=-3%", "--text", text, "--write-media", str(mp3_path)],
            check=True,
        )
        dur = _probe_duration(mp3_path)
        end_s = start_s + dur
        assert end_s <= end_budget, f"Scene {sid} TTS duration {dur:.2f}s spills budget ({start_s}..{end_budget})"
        intervals.append((start_s, end_s))
        print(f"TTS {sid}: start={start_s:.2f}s dur={dur:.2f}s end={end_s:.2f}s (budget <= {end_budget:.2f}s)")

        srt_lines.append(
            f"{idx}\n{_fmt_srt_ts(start_s)} --> {_fmt_srt_ts(end_s + 0.15)}\n{sub_text}\n"
        )
        cmd_inputs.extend(["-i", str(mp3_path)])
        delay_ms = int(round(start_s * 1000))
        lbl = f"[v{idx}]"
        filter_parts.append(
            f"[{idx - 1}:a]aresample={SR},aformat=channel_layouts=stereo,adelay={delay_ms}|{delay_ms}{lbl}"
        )
        mix_labels.append(lbl)

    (ROOT / "subtitles.srt").write_text("\n".join(srt_lines), encoding="utf-8")

    voice_wav = AUDIO_OUT_DIR / "voiceover.wav"
    filter_complex = (
        ";".join(filter_parts)
        + f";{''.join(mix_labels)}amix=inputs={len(SCENES)}:duration=longest:normalize=0,"
        + f"apad=whole_dur={DURATION_SEC}"
        + "[outv]"
    )
    subprocess.run(
        [
            "ffmpeg",
            "-y",
            *cmd_inputs,
            "-filter_complex",
            filter_complex,
            "-map",
            "[outv]",
            "-t",
            str(DURATION_SEC),
            str(voice_wav),
        ],
        check=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    return voice_wav, intervals


def synthesize_underscore(voice_intervals: list[tuple[float, float]]) -> pathlib.Path:
    """Synthesize an original, zero-copyright enterprise fintech electronic score (CC0/MIT)."""
    n_samples = int(SR * DURATION_SEC)
    t = np.linspace(0.0, DURATION_SEC, n_samples, endpoint=False)

    # Warm minimal D-minor / F-major cinematic progression across 6 acts
    chords = [
        (0.0, 6.0, [146.83, 220.00, 261.63, 349.23]),   # Dm7 (Tension / Flow)
        (6.0, 12.0, [130.81, 196.00, 246.94, 329.63]),  # Cmaj7/E (Anomaly emergence)
        (12.0, 18.0, [116.54, 174.61, 220.00, 293.66]), # Bbmaj7 (Product reveal lift)
        (18.0, 26.0, [146.83, 220.00, 261.63, 392.00]), # Dm11 (AI telemetry motion)
        (26.0, 35.0, [130.81, 196.00, 261.63, 392.00]), # Csus2 (Resolution & structure)
        (35.0, 43.0, [146.83, 220.00, 293.66, 440.00]), # D5/A open resolve (Final logo)
    ]

    pad = np.zeros((n_samples, 2), dtype=np.float64)
    for start, end, freqs in chords:
        mask = (t >= start) & (t < end)
        lt = t[mask] - start
        dur = end - start
        env = np.minimum(lt / 0.9, 1.0) * np.minimum((dur - lt) / 0.9, 1.0)
        sig_l = np.zeros_like(lt)
        sig_r = np.zeros_like(lt)
        for j, f in enumerate(freqs):
            detune = 0.28 * (1 if j % 2 == 0 else -1)
            sig_l += 0.14 * np.sin(2.0 * np.pi * (f + detune) * lt)
            sig_r += 0.14 * np.sin(2.0 * np.pi * (f - detune) * lt)
            # Soft warm second harmonic
            sig_l += 0.04 * np.sin(2.0 * np.pi * 2.0 * f * lt)
            sig_r += 0.04 * np.sin(2.0 * np.pi * 2.0 * f * lt)
        # Subtle sub bass root
        root = freqs[0] / 2.0
        sub = 0.18 * np.sin(2.0 * np.pi * root * lt)
        pad[mask, 0] += (sig_l + sub) * env
        pad[mask, 1] += (sig_r + sub) * env

    # Subtle clockwork fintech telemetry tick (every 0.5s cleanly during active scenes 0..35s)
    pulse = np.zeros((n_samples, 2), dtype=np.float64)
    for step_idx in range(1, 70):
        tick_t = step_idx * 0.5
        if tick_t >= 35.5:
            break
        idx0 = int(tick_t * SR)
        tick_len = int(0.09 * SR)
        if idx0 + tick_len >= n_samples:
            break
        tt = np.linspace(0.0, 0.09, tick_len, endpoint=False)
        tick_freq = 880.0 if step_idx % 4 == 0 else 587.33
        if 6.0 <= tick_t < 12.0 and step_idx % 2 == 1:
            tick_freq = 1046.5  # subtle anomaly ping accent in Scene 2
        amp = 0.055 if step_idx % 4 == 0 else 0.028
        click = amp * np.sin(2.0 * np.pi * tick_freq * tt) * np.exp(-tt * 42.0)
        pan = 0.55 if step_idx % 2 == 0 else 0.45
        pulse[idx0 : idx0 + tick_len, 0] += click * pan
        pulse[idx0 : idx0 + tick_len, 1] += click * (1.0 - pan)

    # Reveal shimmer swell at 12.0s and 35.0s
    sfx = np.zeros((n_samples, 2), dtype=np.float64)
    for cue_t in (12.0, 18.0, 35.0):
        idx0 = int(cue_t * SR)
        dur_sfx = 1.1
        slen = int(dur_sfx * SR)
        if idx0 + slen < n_samples:
            st = np.linspace(0.0, dur_sfx, slen, endpoint=False)
            chime = (
                0.08 * np.sin(2.0 * np.pi * 587.33 * st)
                + 0.06 * np.sin(2.0 * np.pi * 880.0 * st)
            ) * np.exp(-st * 2.8)
            sfx[idx0 : idx0 + slen, 0] += chime
            sfx[idx0 : idx0 + slen, 1] += chime

    raw_music = pad + pulse + sfx
    # Gentle low-pass smoothing at 2.8 kHz so narration stays crystal clear
    b, a = butter(3, 2800.0 / (SR / 2.0), btype="low")
    raw_music[:, 0] = filtfilt(b, a, raw_music[:, 0])
    raw_music[:, 1] = filtfilt(b, a, raw_music[:, 1])

    # Duck music cleanly (-8 dB) wherever narration plays + smooth fade in/out
    duck = np.ones(n_samples, dtype=np.float64) * 0.42
    for v_start, v_end in voice_intervals:
        pad_s = max(0.0, v_start - 0.18)
        pad_e = min(DURATION_SEC, v_end + 0.25)
        m = (t >= pad_s) & (t <= pad_e)
        duck[m] = 0.18
    # Smooth ducking envelope
    b_d, a_d = butter(2, 4.0 / (SR / 2.0), btype="low")
    duck = np.clip(filtfilt(b_d, a_d, duck), 0.16, 0.44)

    master_fade = np.minimum(t / 0.6, 1.0) * np.minimum((DURATION_SEC - t) / 1.4, 1.0)
    music = raw_music * (duck * master_fade)[:, None]
    music = np.clip(music, -0.95, 0.95)

    music_wav = AUDIO_OUT_DIR / "underscore.wav"
    wavfile.write(music_wav, SR, (music * 32767.0).astype(np.int16))
    return music_wav


def mix_master_audio(voice_wav: pathlib.Path, music_wav: pathlib.Path) -> pathlib.Path:
    """Mix spoken narration + ducked original score into broadcast-clean stereo AAC/WAV."""
    master_wav = AUDIO_OUT_DIR / "master_mix.wav"
    subprocess.run(
        [
            "ffmpeg",
            "-y",
            "-i",
            str(voice_wav),
            "-i",
            str(music_wav),
            "-filter_complex",
            "[0:a]highpass=f=85,acompressor=threshold=-18dB:ratio=2.5:attack=10:release=120,volume=1.18[v];"
            "[1:a]volume=0.88[m];"
            "[v][m]amix=inputs=2:duration=shortest:normalize=0,alimiter=limit=0.92[out]",
            "-map",
            "[out]",
            "-t",
            str(DURATION_SEC),
            str(master_wav),
        ],
        check=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    print(f"Master audio mix written cleanly to {master_wav}")
    return master_wav


if __name__ == "__main__":
    v_wav, v_intervals = generate_tts_and_srt()
    m_wav = synthesize_underscore(v_intervals)
    mix_master_audio(v_wav, m_wav)
