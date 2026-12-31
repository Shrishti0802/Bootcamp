from dotenv import load_dotenv

load_dotenv()

import argparse
import asyncio
import csv
import os
import sys
import time
from pathlib import Path

os.environ.setdefault("HF_HUB_DISABLE_SYMLINKS_WARNING", "1")
os.environ.setdefault("KMP_DUPLICATE_LIB_OK", "TRUE")

import edge_tts
from faster_whisper import WhisperModel
from openai import OpenAI

from metrics import FALLBACK_VOICES, cer, mask_pii, median, pick_voice, wer

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

MODEL = os.getenv("LLM_MODEL") or os.getenv("MODEL")
MAX_TOKENS = int(os.getenv("LLM_MAX_TOKENS", "400"))  # reasoning models need room to think before they answer
client = OpenAI(base_url=os.getenv("LLM_BASE_URL", "https://openrouter.ai/api/v1"),
                api_key=os.getenv("LLM_API_KEY") or os.getenv("OPENROUTER_API_KEY") or "missing",
                max_retries=0, timeout=60)

SYSTEM = ("You are a friendly voice assistant for hospital equipment support. Reply with 1 or 2 short spoken "
          "sentences (under 40 words). No lists, no markdown, no emojis. Reply in the same language as the user: "
          "if the user speaks Tamil, answer in Tamil script; if they mix Tamil and English, answer in Tamil and keep "
          "English technical words. If you do not know, say so briefly.")
FALLBACK_REPLY = {"en": "Sorry, I could not get an answer right now.",
                  "ta": "மன்னிக்கவும், இப்போது பதில் அளிக்க முடியவில்லை."}


# ---------- the three stages, each timed on its own ----------
def load_stt(name):
    t0 = time.perf_counter()
    model = WhisperModel(name, device="cpu", compute_type="int8")
    return model, (time.perf_counter() - t0) * 1000


def stt_stage(model, path):
    t0 = time.perf_counter()
    segments, info = model.transcribe(str(path), beam_size=1, vad_filter=False)
    text = " ".join(s.text.strip() for s in segments).strip()  # the generator does the real work here
    return text, info.language, float(info.language_probability), float(info.duration), (time.perf_counter() - t0) * 1000


def llm_stage(question, lang):
    """Returns (reply, first_token_ms, total_ms, error)."""
    t0 = time.perf_counter()
    first, text = None, ""
    try:
        if not question.strip():
            raise RuntimeError("no speech recognised")
        stream = client.chat.completions.create(
            model=MODEL, temperature=0, max_tokens=MAX_TOKENS, stream=True,
            messages=[{"role": "system", "content": SYSTEM}, {"role": "user", "content": question}])
        for chunk in stream:
            if chunk.choices:
                piece = chunk.choices[0].delta.content or ""
                if piece:
                    if first is None:
                        first = (time.perf_counter() - t0) * 1000
                    text += piece
        if not text.strip():
            raise RuntimeError("the model returned an empty reply")
        return text.strip(), first, (time.perf_counter() - t0) * 1000, ""
    except Exception as exc:
        return FALLBACK_REPLY.get(lang, FALLBACK_REPLY["en"]), None, (time.perf_counter() - t0) * 1000, \
            f"{type(exc).__name__}: {str(exc)[:90]}"


async def _synth(text, voice, path):
    t0 = time.perf_counter()
    first = None
    with open(path, "wb") as f:
        async for chunk in edge_tts.Communicate(text, voice).stream():
            if chunk["type"] == "audio":
                if first is None:
                    first = (time.perf_counter() - t0) * 1000
                f.write(chunk["data"])
    if first is None:
        raise RuntimeError("no audio received")
    return first, (time.perf_counter() - t0) * 1000


def tts_stage(text, lang, path):
    """Returns (voice, first_audio_ms, total_ms, error)."""
    err = ""
    for voice in (pick_voice(lang), FALLBACK_VOICES.get(lang, FALLBACK_VOICES["en"])):
        try:
            first, total = asyncio.run(_synth(text, voice, path))
            return voice, first, total, ""
        except Exception as exc:
            err = f"{type(exc).__name__}: {str(exc)[:90]}"
    return pick_voice(lang), None, None, err


# ---------- one clip through the whole loop ----------
def run_clip(model, path, expected, declared):
    text, lang, prob, dur, stt_ms = stt_stage(model, path)
    safe_text, _ = mask_pii(text)  # personal data never goes to the LLM or into the reports
    reply, ttft, llm_ms, llm_err = llm_stage(safe_text, lang)
    reply_path = Path("out") / f"{Path(path).stem}_reply.mp3"
    voice, tts_first, tts_ms, tts_err = tts_stage(reply, lang, reply_path)
    ok = not llm_err and tts_ms is not None
    return {
        "clip": Path(path).name, "declared": declared, "heard_lang": lang, "lang_prob": round(prob, 2),
        "audio_s": round(dur, 1), "stt_ms": round(stt_ms), "llm_first_token_ms": None if ttft is None else round(ttft),
        "llm_ms": round(llm_ms), "tts_first_audio_ms": None if tts_first is None else round(tts_first),
        "tts_ms": None if tts_ms is None else round(tts_ms),
        "total_ms": round(stt_ms + llm_ms + tts_ms) if tts_ms is not None else None,
        "wer": wer(expected, safe_text) if expected else None, "cer": cer(expected, safe_text) if expected else None,
        "llm_ok": not llm_err, "tts_ok": tts_ms is not None, "ok": ok,
        "expected": expected, "transcript": safe_text, "reply": mask_pii(reply)[0], "voice": voice,
        "llm_error": llm_err, "tts_error": tts_err, "reply_file": str(reply_path),
    }


def fmt(v):
    return "-" if v is None else f"{v:.0f}" if isinstance(v, float) else str(v)


def write_reports(rows, whisper_name, load_ms):
    keys = list(rows[0].keys())
    with open("results.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=keys)
        w.writeheader()
        w.writerows(rows)

    good = [r for r in rows if r["ok"]]
    med = {k: median([r[k] for r in good]) for k in ("stt_ms", "llm_ms", "tts_ms", "total_ms")}
    cell = lambda s: str(s).replace("|", "/").replace("\n", " ")
    lines = [
        "# Voice pipeline latency", "",
        f"Setup: Whisper `{whisper_name}` on CPU (int8, loaded in {load_ms:.0f} ms), LLM `{MODEL}`, "
        "Edge neural voices for TTS. Stages run one after the other, and each is timed separately.", "",
        "| Clip | Language (set / heard) | Audio s | STT ms | LLM ms (first token) | TTS ms (first audio) | Total ms | WER | CER |",
        "|---|---|---|---|---|---|---|---|---|",
    ]
    for r in rows:
        llm = f"{r['llm_ms']} ({fmt(r['llm_first_token_ms'])})" + ("" if r["llm_ok"] else " FAILED")
        tts = f"{fmt(r['tts_ms'])} ({fmt(r['tts_first_audio_ms'])})" + ("" if r["tts_ok"] else " FAILED")
        lines.append(f"| {r['clip']} | {r['declared'] or '-'} / {r['heard_lang']} | {r['audio_s']} | {r['stt_ms']} | "
                     f"{llm} | {tts} | {fmt(r['total_ms'])} | {fmt(r['wer'])} | {fmt(r['cer'])} |")
    lines.append("")
    if good:
        total = med["total_ms"]
        slowest = max(("stt_ms", "llm_ms", "tts_ms"), key=lambda k: med[k])
        names = {"stt_ms": "STT", "llm_ms": "LLM", "tts_ms": "TTS"}
        lines += [f"**Median over the {len(good)} clips where all three stages worked:** "
                  f"STT {med['stt_ms']:.0f} ms, LLM {med['llm_ms']:.0f} ms, TTS {med['tts_ms']:.0f} ms, "
                  f"**total {total:.0f} ms**", "",
                  f"**Slowest stage: {names[slowest]}** ({100 * med[slowest] / total:.0f}% of the total)", ""]
    else:
        lines += ["**No clip had all three stages working**, so there is no median yet. See the errors in results.csv.", ""]
    bad = [r for r in rows if not r["ok"]]
    if bad:
        lines += ["Clips left out of the median:"]
        lines += [f"- {r['clip']}: {cell(r['llm_error'] or r['tts_error'])}" for r in bad]
        lines.append("")
    lines += ["## Transcription check (expected vs heard)", ""]
    for r in rows:
        if r["expected"]:
            lines += [f"- **{r['clip']}** (heard as `{r['heard_lang']}`, WER {fmt(r['wer'])}, CER {fmt(r['cer'])})",
                      f"  - expected: {cell(r['expected'])}", f"  - heard: {cell(r['transcript'])}"]
    lines += ["", "## Notes", "",
              "(write 3 lines: which stage is slowest, how Tamil and code-mixed clips went, where you would cut latency first)", ""]
    open("latency.md", "w", encoding="utf-8").write("\n".join(lines))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--clips", default="clips.csv")
    ap.add_argument("--file", help="run the loop once on one audio file")
    ap.add_argument("--whisper", default=os.getenv("WHISPER_MODEL", "small"))
    ap.add_argument("--load-only", action="store_true", help="just download and load the speech model")
    ap.add_argument("--play", action="store_true", help="play the last spoken answer")
    args = ap.parse_args()

    print(f"Loading Whisper '{args.whisper}' (the first run downloads it, this can take a few minutes)...")
    model, load_ms = load_stt(args.whisper)
    print(f"Loaded in {load_ms:.0f} ms")
    if args.load_only:
        return
    if args.file:
        items = [{"file": args.file, "language": "", "expected": ""}]
    else:
        items = list(csv.DictReader(open(args.clips, encoding="utf-8-sig")))
    paths = [Path(i["file"]) if Path(i["file"]).exists() else Path("clips") / i["file"] for i in items]
    Path("out").mkdir(exist_ok=True)
    stt_stage(model, paths[0])  # warm-up run, not counted
    print("Warm-up done. Timing starts now.\n")

    rows = []
    for item, path in zip(items, paths):
        r = run_clip(model, path, item.get("expected", ""), item.get("language", ""))
        rows.append(r)
        print(f"{r['clip']:<11} heard={r['heard_lang']} | STT {r['stt_ms']:>5} ms | LLM {r['llm_ms']:>5} ms "
              f"(first token {fmt(r['llm_first_token_ms'])}) | TTS {fmt(r['tts_ms']):>5} ms | total {fmt(r['total_ms'])} ms")
        print(f"            heard : {r['transcript'][:90]}")
        print(f"            answer: {r['reply'][:90]}")
        if r["llm_error"] or r["tts_error"]:
            print(f"            problem: {r['llm_error'] or r['tts_error']}")
        time.sleep(1)
    if not args.file:
        write_reports(rows, args.whisper, load_ms)
        print("\nSaved latency.md and results.csv")
    if args.play and rows[-1]["tts_ok"]:
        os.startfile(rows[-1]["reply_file"])


if __name__ == "__main__":
    main()