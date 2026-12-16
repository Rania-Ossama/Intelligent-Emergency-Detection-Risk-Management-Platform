import re


# arabic diacritics (tashkeel) unicode range
ARABIC_DIACRITICS_RE = re.compile(r"[\u0617-\u061A\u064B-\u0652\u0670]")
# punctuation and arabic punctuation kept out of wer/cer scoring
PUNCTUATION_RE = re.compile(r"[^\w\s\u0621-\u063A\u0641-\u064A]|[\u060C\u061B\u061F\u066A-\u066D\u06D4]")
WHITESPACE_RE = re.compile(r"\s+")


def normalize_arabic_text(text):
    """normalize arabic orthography before computing wer and cer."""
    if not text:
        return ""
    cleaned = str(text).strip().lower()
    # remove tatweel elongation character
    cleaned = cleaned.replace("\u0640", "")
    # remove arabic diacritics
    cleaned = ARABIC_DIACRITICS_RE.sub("", cleaned)
    # unify alef variants
    cleaned = re.sub(r"[أإآٱ]", "ا", cleaned)
    # unify alef maqsura and ta marbuta for dialectal consistency
    cleaned = cleaned.replace("ى", "ي")
    cleaned = cleaned.replace("ة", "ه")
    # unify hamza forms on waw/ya
    cleaned = cleaned.replace("ؤ", "و")
    cleaned = cleaned.replace("ئ", "ي")
    # strip punctuation and normalize whitespace
    cleaned = PUNCTUATION_RE.sub(" ", cleaned)
    cleaned = WHITESPACE_RE.sub(" ", cleaned).strip()
    return cleaned


def levenshtein_distance(reference_seq, hypothesis_seq):
    """compute exact levenshtein edit distance between two sequences."""
    ref_len = len(reference_seq)
    hyp_len = len(hypothesis_seq)

    if ref_len == 0:
        return hyp_len
    if hyp_len == 0:
        return ref_len

    previous_row = list(range(hyp_len + 1))
    for i, ref_item in enumerate(reference_seq, start=1):
        current_row = [i]
        for j, hyp_item in enumerate(hypothesis_seq, start=1):
            insert_cost = current_row[j - 1] + 1
            delete_cost = previous_row[j] + 1
            replace_cost = previous_row[j - 1] + (0 if ref_item == hyp_item else 1)
            current_row.append(min(insert_cost, delete_cost, replace_cost))
        previous_row = current_row

    return previous_row[-1]


def compute_wer(reference, hypothesis, normalize=True):
    """compute word error rate between reference and predicted transcript."""
    ref_text = normalize_arabic_text(reference) if normalize else str(reference).strip()
    hyp_text = normalize_arabic_text(hypothesis) if normalize else str(hypothesis).strip()

    ref_words = ref_text.split()
    hyp_words = hyp_text.split()

    if not ref_words:
        return 0.0 if not hyp_words else 1.0

    edits = levenshtein_distance(ref_words, hyp_words)
    return edits / len(ref_words)


def compute_cer(reference, hypothesis, normalize=True):
    """compute character error rate between reference and predicted transcript."""
    ref_text = normalize_arabic_text(reference) if normalize else str(reference).strip()
    hyp_text = normalize_arabic_text(hypothesis) if normalize else str(hypothesis).strip()

    if not ref_text:
        return 0.0 if not hyp_text else 1.0

    edits = levenshtein_distance(list(ref_text), list(hyp_text))
    return edits / len(ref_text)


def evaluate_predictions(records, normalize=True):
    """compute corpus-level wer, cer, and average latency across prediction rows.

    each record expects keys: 'reference', 'hypothesis', and optional 'latency_sec'.
    """
    total_word_edits = 0
    total_ref_words = 0
    total_char_edits = 0
    total_ref_chars = 0
    latencies = []
    sample_results = []

    for row in records:
        raw_ref = row.get("reference", "")
        raw_hyp = row.get("hypothesis", "")
        ref_norm = normalize_arabic_text(raw_ref) if normalize else str(raw_ref).strip()
        hyp_norm = normalize_arabic_text(raw_hyp) if normalize else str(raw_hyp).strip()

        ref_words = ref_norm.split()
        hyp_words = hyp_norm.split()
        word_edits = levenshtein_distance(ref_words, hyp_words)

        ref_chars = list(ref_norm)
        hyp_chars = list(hyp_norm)
        char_edits = levenshtein_distance(ref_chars, hyp_chars)

        total_word_edits += word_edits
        total_ref_words += len(ref_words)
        total_char_edits += char_edits
        total_ref_chars += len(ref_chars)

        if "latency_sec" in row and row["latency_sec"] is not None:
            latencies.append(float(row["latency_sec"]))

        sample_results.append(
            {
                "reference_norm": ref_norm,
                "hypothesis_norm": hyp_norm,
                "wer": round(word_edits / len(ref_words), 4) if ref_words else (0.0 if not hyp_words else 1.0),
                "cer": round(char_edits / len(ref_chars), 4) if ref_chars else (0.0 if not hyp_chars else 1.0),
                "latency_sec": row.get("latency_sec"),
            }
        )

    corpus_wer = (total_word_edits / total_ref_words) if total_ref_words else 0.0
    corpus_cer = (total_char_edits / total_ref_chars) if total_ref_chars else 0.0
    avg_latency = (sum(latencies) / len(latencies)) if latencies else None

    return {
        "samples": len(records),
        "corpus_wer": round(corpus_wer, 4),
        "corpus_cer": round(corpus_cer, 4),
        "avg_latency_sec": round(avg_latency, 4) if avg_latency is not None else None,
        "details": sample_results,
    }
