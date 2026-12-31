# Voice pipeline latency

Setup: Whisper `small` on CPU (int8, loaded in 3165 ms), LLM `nvidia/nemotron-3.5-super-vl:free`, Edge neural voices for TTS. Stages run one after the other, and each is timed separately.

| Clip | Language (set / heard) | Audio s | STT ms | LLM ms (first token) | TTS ms (first audio) | Total ms | WER | CER |
|---|---|---|---|---|---|---|---|---|
| en_01.mp3 | en / en | 6.2 | 19160 | 3784 (2256) | 4185 (2557) | 27129 | 0 | 0 |
| en_02.mp3 | en / en | 3.4 | 11434 | 3177 (3176) | 4119 (2895) | 18730 | 0 | 0 |
| ta_01.mp3 | ta / ta | 2.6 | 11895 | 4476 (3415) | 3388 (2685) | 19758 | 1 | 0 |
| ta_02.mp3 | ta / ta | 4.1 | 13883 | 5267 (-) FAILED | 1893 (1566) | 21042 | 1 | 0 |
| mix_01.mp3 | mix / ta | 2.9 | 13654 | 3159 (2949) | 1454 (892) | 18266 | 1 | 0 |

**Median over the 4 clips where all three stages worked:** STT 12774 ms, LLM 3480 ms, TTS 3754 ms, **total 19244 ms**

**Slowest stage: STT** (66% of the total)

Clips left out of the median:
- ta_02.mp3: RuntimeError: the model returned an empty reply

## Transcription check (expected vs heard)

- **en_01.mp3** (heard as `en`, WER 0, CER 0)
  - expected: What is the wash capacity of the WF-T1477TP washing machine?
  - heard: What is the wash capacity of the WFT 1477TP washing machine?
- **en_02.mp3** (heard as `en`, WER 0, CER 0)
  - expected: How often should the inlet hoses be replaced?
  - heard: How often should the inlet hoses be replaced?
- **ta_01.mp3** (heard as `ta`, WER 1, CER 0)
  - expected: வாஷிங் மெஷினின் கொள்ளளவு எவ்வளவு?
  - heard: வாஷின் மேஷன் கொல்லலவு ஏவ்வலவு
- **ta_02.mp3** (heard as `ta`, WER 1, CER 0)
  - expected: நீர் குழாயை எத்தனை ஆண்டுகளுக்கு ஒருமுறை மாற்ற வேண்டும்?
  - heard: நீர் குடாயை எத்தனை ஆண்டுகளைக்கு ஒரு முறை மாற்ற வேண்டும்
- **mix_01.mp3** (heard as `ta`, WER 1, CER 0)
  - expected: child lock ஐ எப்படி activate பண்ணுவது?
  - heard: ChoyLock எப்படி அட்டிமேட் பண்ணுவது?

## Notes

(write 3 lines: which stage is slowest, how Tamil and code-mixed clips went, where you would cut latency first)
