"""Narration + sound for a shot plan: Kokoro voices, synthesized SFX, captions timed to the voice.

Usage (needs kokoro-onnx + model files, see README):
  python tools/voice.py planner/shots/p1_open10.json renders/audio/p1_open10_mix.wav \
      --model kokoro-v1.0.onnx --voices voices-v1.0.bin

- Each narration line is spoken (voice, plan's voice_speed), silence-trimmed and placed at its t.
- The line's caption chunks are timed in proportion to their share of the spoken text
  (vowel groups ~ syllables), and written back into the plan's "captions".
- SFX cues ("sfx") are synthesized with numpy, so the repo needs no sound library.
The mix is a 48 kHz mono WAV, committed with the plan so CI can assemble without Kokoro.
"""
import argparse
import json
import re

import numpy as np
import soundfile as sf

SR = 48000
rng = np.random.default_rng(7)


# ---------------------------------------------------------------- tiny synth kit
def env(n, a=0.01, r=0.1):
    e = np.ones(n)
    na, nr = int(a * SR), int(r * SR)
    if na:
        e[:na] = np.linspace(0, 1, na)
    if nr:
        e[-nr:] *= np.linspace(1, 0, nr)
    return e


def lowpass(x, cutoff):
    a = np.exp(-2 * np.pi * cutoff / SR)
    y = np.empty_like(x)
    acc = 0.0
    for i, v in enumerate(x):
        acc = (1 - a) * v + a * acc
        y[i] = acc
    return y


def highpass(x, cutoff):
    return x - lowpass(x, cutoff)


def bandpass(x, lo, hi):
    """Brick-wall band filter in the frequency domain (fine for whole clips)."""
    X = np.fft.rfft(x)
    f = np.fft.rfftfreq(len(x), 1 / SR)
    X[(f < lo) | (f > hi)] = 0
    return np.fft.irfft(X, len(x))


def voice_fx(a, kind):
    """radio: AM speaker (300-3400 Hz, soft saturation). phone: narrow handset band, a bit harder."""
    if kind == "radio":
        y = bandpass(a, 300, 3400)
        y = np.tanh(2.2 * y / (np.abs(y).max() + 1e-9)) * 0.8 * np.abs(a).max()
        return y
    if kind == "phone":
        y = bandpass(a, 450, 2900)
        return np.tanh(3.0 * y / (np.abs(y).max() + 1e-9)) * 0.75 * np.abs(a).max()
    return a


def brown(n):
    b = np.cumsum(rng.standard_normal(n))
    b -= lowpass(b, 0.5)
    return b / (np.abs(b).max() + 1e-9)


def sfx(kind, dur=1.0):
    n = int(dur * SR)
    t = np.arange(n) / SR
    if kind == "room":        # late-night diner: low murmur + fridge hum
        x = 0.5 * lowpass(brown(n), 400) + 0.08 * np.sin(2 * np.pi * 60 * t) + 0.04 * np.sin(2 * np.pi * 120 * t)
        return 0.10 * x * env(n, 0.3, 0.4)
    if kind == "studio":      # sealed room tone, faint electrical buzz
        x = 0.4 * lowpass(brown(n), 200) + 0.05 * np.sign(np.sin(2 * np.pi * 50 * t))
        return 0.07 * lowpass(x, 900) * env(n, 0.3, 0.3)
    if kind == "radio":       # AM hiss from the counter radio
        x = highpass(lowpass(rng.standard_normal(n), 3500), 900)
        return 0.035 * x * env(n, 0.2, 0.3)
    if kind == "tick":        # clock minute hand click
        m = int(0.05 * SR)
        c = rng.standard_normal(m) * np.exp(-np.arange(m) / (0.004 * SR))
        return 0.5 * highpass(c, 1500)
    if kind in ("whoosh_in", "whoosh_out"):
        x = rng.standard_normal(n)
        sweep = np.linspace(300, 4000, n) if kind == "whoosh_in" else np.linspace(4000, 300, n)
        y = np.empty(n)
        acc = 0.0
        for i in range(n):  # moving one-pole lowpass
            a = np.exp(-2 * np.pi * sweep[i] / SR)
            acc = (1 - a) * x[i] + a * acc
            y[i] = acc
        shape = np.sin(np.pi * np.linspace(0, 1, n)) ** 2
        return 0.35 * y * shape / (np.abs(y).max() + 1e-9)
    if kind == "sting":       # low dread hit under "dead."
        n = int(2.2 * SR)
        t = np.arange(n) / SR
        x = np.sin(2 * np.pi * 55 * t) + 0.5 * np.sin(2 * np.pi * 82.4 * t) + 0.3 * np.sin(2 * np.pi * 110 * t * (1 - 0.02 * t))
        thump = lowpass(rng.standard_normal(n), 120) * np.exp(-t / 0.08) * 6
        return 0.30 * (x * np.exp(-t / 0.9) + thump) * env(n, 0.005, 0.4)
    if kind == "rewind":      # clock spinning back: fast ticks speeding up then slowing
        out = np.zeros(n)
        k = sfx("tick")
        pos, gap = 0.0, 0.12
        while pos < dur - 0.06:
            i = int(pos * SR)
            out[i:i + len(k)] += 0.6 * k[: max(0, min(len(k), n - i))]
            u = pos / dur
            gap = 0.12 - 0.09 * np.sin(np.pi * u)
            pos += gap
        return out
    if kind == "title_hit":   # soft low boom for the title plate
        n = int(1.4 * SR)
        t = np.arange(n) / SR
        return 0.35 * np.sin(2 * np.pi * 48 * t) * np.exp(-t / 0.35)
    if kind == "bell":        # door bell over the diner door: two bright partials, ringing out
        n = int(1.6 * SR)
        t = np.arange(n) / SR
        x = sum(g * np.sin(2 * np.pi * f * t) * np.exp(-t / d) for f, g, d in
                ((2093, 1.0, 0.45), (3140, 0.5, 0.30), (4400, 0.25, 0.18)))
        x += 0.6 * np.sin(2 * np.pi * 2093 * (t - 0.11).clip(0)) * np.exp(-(t - 0.11).clip(0) / 0.35) * (t > 0.11)
        return 0.16 * x
    if kind == "train":       # freight passing outside: low rumble swelling and fading, wheel clacks
        x = lowpass(brown(n), 180) * 0.8
        clack = np.zeros(n)
        k = int(0.03 * SR)
        c = lowpass(rng.standard_normal(k), 1500) * np.exp(-np.arange(k) / (0.006 * SR))
        p = 0.0
        while p < dur - 0.1:
            for off in (0.0, 0.11):
                i = int((p + off) * SR)
                clack[i:i + k] += c[: max(0, min(k, n - i))]
            p += 0.55
        shape = np.sin(np.pi * np.linspace(0, 1, n)) ** 1.5
        return 0.28 * (x + 0.5 * clack) * shape
    if kind == "horn":        # train horn: two detuned reedy tones, a long pull then a short one
        x = np.zeros(n)
        for f in (311, 370, 466):
            x += np.sign(np.sin(2 * np.pi * f * t)) * 0.3 + np.sin(2 * np.pi * f * t)
        x = lowpass(x, 1800)
        gate = ((t > 0.02) & (t < dur * 0.62)) | ((t > dur * 0.72) & (t < dur * 0.97))
        g = lowpass(gate.astype(float), 25)
        return 0.13 * x * g
    if kind == "rattle":      # mug and spoon rattling on the table
        x = np.zeros(n)
        k = int(0.02 * SR)
        hit = highpass(rng.standard_normal(k), 2500) * np.exp(-np.arange(k) / (0.003 * SR))
        p = 0.0
        while p < dur - 0.03:
            i = int(p * SR)
            x[i:i + k] += hit * rng.uniform(0.3, 1.0)
            p += rng.uniform(0.04, 0.09)
        return 0.22 * x * np.sin(np.pi * np.linspace(0, 1, n))
    if kind == "cut":         # radio signal drop: short crackle then nothing
        n = int(0.25 * SR)
        x = highpass(rng.standard_normal(n), 1200) * np.exp(-np.arange(n) / (0.05 * SR))
        return 0.25 * x
    if kind == "hum":         # dead carrier: a thin hum left in the speaker
        x = 0.6 * np.sin(2 * np.pi * 120 * t) + 0.3 * np.sin(2 * np.pi * 240 * t)
        return 0.03 * x * env(n, 0.05, 0.6)
    if kind == "ring":        # old phone ring: two bursts of a warbling bell
        x = np.sin(2 * np.pi * 440 * t) + np.sin(2 * np.pi * 480 * t)
        trill = (np.sin(2 * np.pi * 20 * t) > 0).astype(float)
        gate = ((t % 1.6) < 0.7).astype(float)
        return 0.07 * x * lowpass(trill * gate, 200)
    raise ValueError(kind)


def place(track, clip, t, gain=1.0):
    i = int(t * SR)
    j = min(len(track), i + len(clip))
    if j > i:
        track[i:j] += gain * clip[: j - i]


def syllables(s):
    return max(1, len(re.findall(r"[aeiouy]+", s.lower())))


def trim(a, thresh=0.01):
    idx = np.where(np.abs(a) > thresh)[0]
    if not len(idx):
        return a
    return a[max(0, idx[0] - int(0.02 * SR)): idx[-1] + int(0.06 * SR)]


def voice_style(k, spec):
    """'am_fenrir' or a blend like 'am_onyx:0.6+am_fenrir:0.4'."""
    if ":" not in spec:
        return spec
    return sum(float(w) * k.get_voice_style(n) for n, w in (p.split(":") for p in spec.split("+")))


def pitch_shift(a, semis):
    """Lower (negative) or raise the voice by resampling; the length changes with it."""
    r = 2 ** (semis / 12)
    return np.interp(np.arange(int(len(a) / r)) * r, np.arange(len(a)), a)


def age_voice(a, semis, sr, wob_hz=5.5, trem=0.12):
    """Older voice (Walt): pitch down with a slow wobble in pitch and a light tremolo. No added noise."""
    n, r = len(a), 2 ** (semis / 12)
    t = np.arange(int(n / r)) / sr
    wob = 1 + 0.012 * np.sin(2 * np.pi * wob_hz * t + 1.3) + 0.006 * np.sin(2 * np.pi * 2.3 * t)
    pos = np.cumsum(np.full(len(t), r) * wob)
    pos = pos[pos < n - 1]
    y = np.interp(pos, np.arange(n), a)
    y *= 1 - trem * 0.5 * (1 + np.sin(2 * np.pi * wob_hz * np.arange(len(y)) / sr))
    return y * np.abs(a).max() / (np.abs(y).max() + 1e-9)


def synth_line(k, line, speed):
    """Speak a line. 'pause' > 0 speaks it sentence by sentence so gaps can sit between them.
    'phonemes' replaces the text for words TTS reads wrong (e.g. a grunt). 'pitch' in semitones."""
    v = voice_style(k, line["voice"])
    sp = line.get("speed") or speed
    if line.get("phonemes"):
        texts, kw = [line["phonemes"]], {"is_phonemes": True}
    else:
        texts = re.findall(r"[^.?!]+[.?!]+", line["say"]) if line.get("pause") else [line["say"]]
        texts = [x.strip() for x in texts] or [line["say"]]
        kw = {}
    out = []
    for txt in texts:
        a, sr = k.create(txt, voice=v, speed=sp, lang="en-us", **kw)
        a = trim(np.asarray(a, dtype=np.float64))
        if line.get("age"):
            a = age_voice(a, line.get("pitch", 0), sr)
        elif line.get("pitch"):
            a = pitch_shift(a, line["pitch"])
        if sr != SR:
            a = np.interp(np.arange(int(len(a) * SR / sr)) * sr / SR, np.arange(len(a)), a)
        a = voice_fx(a, line.get("fx"))
        out.append((a, syllables(txt if not kw else line["say"])))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("plan")
    ap.add_argument("out")
    ap.add_argument("--model", required=True)
    ap.add_argument("--voices", required=True)
    a = ap.parse_args()

    from kokoro_onnx import Kokoro
    k = Kokoro(a.model, a.voices)
    plan = json.load(open(a.plan))
    speed = plan.get("voice_speed", 1.0)
    total = np.zeros(int((plan["duration"] + 1.0) * SR))
    voice = np.zeros_like(total)
    captions = []
    # background radio talk: quiet, under everything, no captions, cut hard at its "until"
    bed = np.zeros_like(total)
    for b in plan.get("radio_bed", []):
        t = b["t0"]
        for say in b["say"]:
            if t >= b["t1"]:
                break
            segs = synth_line(k, {"voice": b["voice"], "say": say, "fx": "radio", "speed": b.get("speed", 1.0)}, 1.0)
            a_ = np.concatenate([x for x, _ in segs])
            room = int((b["t1"] - t) * SR)
            a_ = a_[:room]
            if len(a_) == room:  # fade the cut a little so it is not a click
                a_[-480:] *= np.linspace(1, 0, 480)
            place(bed, a_ * b.get("gain", 0.2), t)
            t += len(a_) / SR + b.get("gap", 0.35)
    lines = plan.get("narration", [])
    for li, line in enumerate(lines):
        segs = synth_line(k, line, speed)  # [(audio, syllables)], sentence by sentence
        gap = np.zeros(int(line.get("pause", 0.0) * SR))
        spans, parts, pos = [], [], 0
        for i, (a_, syl) in enumerate(segs):
            spans.append((pos, pos + len(a_), syl))
            parts.append(a_)
            pos += len(a_)
            if i < len(segs) - 1 and len(gap):
                parts.append(gap)
                pos += len(gap)
        audio = np.concatenate(parts)
        dur = len(audio) / SR
        nxt_t = lines[li + 1]["t"] if li + 1 < len(lines) else plan["duration"]
        if line["t"] + dur > nxt_t - 0.1:
            print(f"  !! OVERLAP: line at {line['t']} ends {line['t'] + dur:.2f}, next starts {nxt_t}")
        place(voice, audio, line["t"])

        def at(frac):  # fraction of the line's syllables -> seconds into the line (skips pauses)
            target, acc = frac * sum(x[2] for x in spans), 0
            for a0, a1, syl in spans:
                if target <= acc + syl:
                    return (a0 + (a1 - a0) * (target - acc) / syl) / SR
                acc += syl
            return spans[-1][1] / SR
        # caption chunks timed by their share of syllables in the spoken line
        weights = [syllables(re.sub(r"\d", "ab", c.replace("*", ""))) for c in line["chunks"]]
        tot, acc = sum(weights), 0
        for c, w in zip(line["chunks"], weights):
            t0 = line["t"] + at(acc / tot)
            acc += w
            t1 = line["t"] + at(acc / tot)
            captions.append({"t0": round(t0, 3), "t1": round(t1 + 0.15, 3), "text": c})
        # the last chunk of a line stays up a little longer (it is usually the punch word)
        captions[-1]["t1"] = round(min(nxt_t - 0.1, line["t"] + dur + 0.6), 3)
        print(f"{line['voice']}: {dur:.2f}s  '{line['say']}'")
    # chunks hold until the next one starts (no flicker), last one of a line holds 0.15 s longer
    for i in range(len(captions) - 1):
        if captions[i + 1]["t0"] - captions[i]["t1"] < 0.25:
            captions[i]["t1"] = captions[i + 1]["t0"]
    for cue in plan.get("sfx", []):
        place(total, sfx(cue["kind"], cue.get("dur", 1.0)), cue["t"])
    # duck the bed under the voice a little
    duck = 1.0 - 0.35 * np.clip(lowpass(np.abs(voice), 8) * 12, 0, 1)
    SFX_GAIN = 0.6   # effects sit well under the voice (Samet, 4 Dec: a bit quieter)
    bed_duck = 1.0 - 0.6 * np.clip(lowpass(np.abs(voice), 8) * 12, 0, 1)
    mix = SFX_GAIN * total * duck + bed * bed_duck + 0.9 * voice
    mix = mix[: int(plan["duration"] * SR)]
    mix /= max(1.0, np.abs(mix).max() / 0.95)
    sf.write(a.out, mix.astype(np.float32), SR)
    plan["captions"] = captions
    json.dump(plan, open(a.plan, "w"), indent=2)
    print("wrote", a.out, "and", len(captions), "captions into", a.plan)


if __name__ == "__main__":
    main()
