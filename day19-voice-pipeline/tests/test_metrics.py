from metrics import cer, mask_pii, median, norm, pick_voice, wer


def test_norm_removes_punctuation_but_keeps_tamil_signs():
    assert norm("Hello, World!") == "hello world"
    assert norm("வாஷிங் மெஷினின் கொள்ளளவு எவ்வளவு?") == "வாஷிங் மெஷினின் கொள்ளளவு எவ்வளவு"


def test_wer_identical_is_zero():
    assert wer("what is the capacity", "What is the capacity?") == 0.0


def test_wer_one_wrong_word_out_of_four():
    assert wer("a b c d", "a x c d") == 0.25


def test_wer_empty_transcript_is_total_error():
    assert wer("a b c", "") == 1.0


def test_cer_counts_characters():
    assert cer("abcd", "abxd") == 0.25


def test_no_reference_gives_none():
    assert wer("", "anything") is None


def test_median_ignores_missing_values():
    assert median([1000, None, 3000, 2000]) == 2000
    assert median([None]) is None


def test_voices_by_language():
    assert pick_voice("ta").startswith("ta-IN")
    assert pick_voice("en").startswith("en-")
    assert pick_voice("fr").startswith("en-")


def test_phone_numbers_are_masked():
    text, found = mask_pii("call me on 9876543210 please")
    assert "9876543210" not in text and found == ["PHONE"]