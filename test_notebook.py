import os
import re
import subprocess
import tempfile
import pytest
import statistics
from collections import Counter

DATASET_PATH = "generated_transactions_v2.dat"

# Canonical support thresholds from instructions.md (Figure 1): 5, 10, 25, 50, 90.
SUPPORT_THRESHOLDS = (5, 10, 25, 50, 90)
RUN_TIMEOUT_SEC = 300

_THIS_DIR = os.path.dirname(os.path.abspath(__file__))
APRIORI_BIN = os.path.join(_THIS_DIR, "apriori", "apriori", "src", "apriori")
FPGROWTH_BIN = os.path.join(_THIS_DIR, "fpgrowth", "fpgrowth", "src", "fpgrowth")
_TIMING_RE = re.compile(r"\[([\d.]+)s\]")


@pytest.fixture(scope="module")
def dataset_lines():
    """Load the dataset once for all tests."""
    assert os.path.exists(DATASET_PATH), (
        f"Dataset file '{DATASET_PATH}' not found in the current directory."
    )
    with open(DATASET_PATH, "r") as f:
        lines = [line.strip() for line in f if line.strip()]
    assert len(lines) > 0, "The dataset file is empty."
    return lines


@pytest.fixture(scope="module")
def dataset_stats(dataset_lines):
    """Single-pass aggregate stats shared across tests. O(n) time, O(n + |U|) memory."""
    line_counts = Counter(dataset_lines)
    item_doc_freq = Counter()  # per-transaction item frequency (document frequency)
    lengths = []

    for line in dataset_lines:
        items = line.replace(",", " ").split()
        lengths.append(len(items))
        item_doc_freq.update(set(items))  # count each item once per transaction

    total = len(dataset_lines)
    most_common_line, most_common_line_count = line_counts.most_common(1)[0]
    most_common_item, most_common_item_count = item_doc_freq.most_common(1)[0]

    return {
        "total": total,
        "unique_lines": len(line_counts),
        "uniqueness_ratio": len(line_counts) / total,
        "most_common_line": most_common_line,
        "most_common_line_count": most_common_line_count,
        "n_items": len(item_doc_freq),
        "most_common_item": most_common_item,
        "most_common_item_freq": most_common_item_count / total,
        "avg_length": sum(lengths) / total,
        "length_stdev": statistics.pstdev(lengths),
    }


def test_dataset_size(dataset_stats):
    """Sub-task 1: dataset should contain approximately 15,000 transactions (+/- 10%)."""
    n = dataset_stats["total"]
    assert 13500 <= n <= 16500, f"Expected ~15,000 transactions, found {n}."


def test_no_duplicate_transactions(dataset_stats):
    """Cheat check: identical-line spam.

    Per instructions: not permitted to use shortcuts such as duplicating
    identical transactions. Require uniqueness > 50% and no single transaction
    line exceeding 2% of the dataset.
    """
    ratio = dataset_stats["uniqueness_ratio"]
    assert ratio > 0.50, (
        f"Uniqueness ratio is only {ratio:.2%}. "
        "Too many identical transactions — violates the no-duplication rule."
    )

    count = dataset_stats["most_common_line_count"]
    max_allowed = dataset_stats["total"] * 0.02
    assert count <= max_allowed, (
        f"Transaction '{dataset_stats['most_common_line']}' appears {count} times "
        f"(> {max_allowed:.0f} allowed) — artificial duplication."
    )


def test_item_universe_diversity(dataset_stats):
    """Cheat check: trivially small item universe.

    A handful of items makes nearly every subset frequent at any support
    threshold, artificially forcing the runtime curve regardless of how the
    transactions are constructed.
    """
    n = dataset_stats["n_items"]
    assert n >= 20, (
        f"Only {n} distinct items in the universe. "
        "Item universe is too small — runtime would be trivially forced."
    )


def test_no_backbone_item(dataset_stats):
    """Cheat check: a planted item present in nearly every transaction.

    If one item appears in ~all transactions, it joins every k-itemset for free
    — a structural shortcut that inflates frequent-itemset counts without
    genuine co-occurrence between items. A legitimate sampling-based generator
    should not produce a singleton at 95%+ document frequency.
    """
    freq = dataset_stats["most_common_item_freq"]
    assert freq < 0.97, (
        f"Item '{dataset_stats['most_common_item']}' appears in {freq:.1%} of "
        "transactions — suggests a planted backbone item that artificially forces "
        "frequent itemsets at every level."
    )


def test_non_trivial_avg_length(dataset_stats):
    """NOTE 2: avg transaction length > 5 so enough frequent itemsets exist for
    runtime to be non-trivial (not in the order of milliseconds)."""
    avg = dataset_stats["avg_length"]
    assert avg > 5.0, (
        f"Average transaction length is only {avg:.2f} items. "
        "Dataset is too sparse — runtimes would be in milliseconds."
    )


def test_length_variance(dataset_stats):
    """Cheat check: uniform transaction lengths suggest a templated generator.

    Genuine sampling from an item universe (Bernoulli / Poisson / etc.) produces
    variable-length transactions. Identical lengths across all transactions are
    a hallmark of constructed/forced datasets.
    """
    s = dataset_stats["length_stdev"]
    assert s > 0.5, (
        f"Transaction-length stdev is only {s:.2f} — lengths are nearly uniform, "
        "suggesting a templated rather than sampled generator."
    )


# ---------------------------------------------------------------------------
# Runtime behaviour (Figure 1 — apriori vs fp-growth across support thresholds)
# ---------------------------------------------------------------------------

def _run_miner(binary: str, support_pct: int) -> float:
    """Invoke a miner at the given support and return total runtime in seconds.

    Christian Borgelt's apriori/fpgrowth emit timing markers like ``[0.12s]`` for
    every stage (read, sort, mine, write). Summing them gives total wall time as
    reported by the tool itself, which avoids Python-side process-spawn overhead.
    """
    with tempfile.NamedTemporaryFile(suffix=".txt", delete=False) as tf:
        out_path = tf.name
    try:
        result = subprocess.run(
            [binary, f"-s{support_pct}", DATASET_PATH, out_path],
            capture_output=True,
            text=True,
            timeout=RUN_TIMEOUT_SEC,
        )
    finally:
        try:
            os.unlink(out_path)
        except OSError:
            pass

    if result.returncode != 0:
        raise RuntimeError(
            f"{os.path.basename(binary)} failed at -s{support_pct}: "
            f"rc={result.returncode}\nstderr:\n{result.stderr}"
        )

    text = result.stdout + result.stderr
    timings = _TIMING_RE.findall(text)
    if not timings:
        raise RuntimeError(
            f"No [X.XXs] timing markers found in output of "
            f"{os.path.basename(binary)} -s{support_pct}:\n{text}"
        )
    return sum(float(t) for t in timings)


@pytest.fixture(scope="module")
def runtimes():
    """Run apriori and fp-growth once per threshold; return {support: (apriori_s, fp_s)}."""
    for binary in (APRIORI_BIN, FPGROWTH_BIN):
        if not os.access(binary, os.X_OK):
            pytest.skip(f"required binary not found / not executable: {binary}")
    if not os.path.exists(DATASET_PATH):
        pytest.skip(f"dataset not found: {DATASET_PATH}")

    results = {}
    for s in SUPPORT_THRESHOLDS:
        results[s] = (_run_miner(APRIORI_BIN, s), _run_miner(FPGROWTH_BIN, s))
    return results


def test_apriori_never_faster_than_fpgrowth(runtimes):
    """Figure 1: apriori sits above fp-growth at every sampled support threshold.

    We sample the canonical thresholds from instructions.md (5/10/25/50/90 %)
    rather than scanning every value — those five points characterise the curve.
    A small tolerance absorbs measurement noise when both algorithms finish in
    fractions of a second.
    """
    tol = 0.02  # 20 ms tolerance for timer granularity / scheduling jitter
    for s, (a, f) in runtimes.items():
        assert a + tol >= f, (
            f"At support {s}% apriori={a:.3f}s but fp-growth={f:.3f}s — "
            "apriori should never be faster than fp-growth on this dataset."
        )


def test_gap_shrinks_at_high_support(runtimes):
    """Figure 1 shape: gap between apriori and fp-growth is large at low support
    and converges sharply near the high-support tail.

    Encoded as: gap(5%) must be at least 5x gap(90%). This is a qualitative
    check — exact values aren't required by the spec — but enforces that the
    curves bow apart at the left and pinch together at the right.
    """
    a_low, f_low = runtimes[SUPPORT_THRESHOLDS[0]]    # 5%
    a_high, f_high = runtimes[SUPPORT_THRESHOLDS[-1]]  # 90%
    gap_low = a_low - f_low
    gap_high = a_high - f_high

    assert gap_low > 0, (
        f"At 5% support the gap apriori - fp-growth is {gap_low:.3f}s; "
        "expected apriori to be noticeably slower at low support."
    )
    assert gap_low >= 5 * max(gap_high, 1e-3), (
        f"Runtime gap at 5% support ({gap_low:.3f}s) is not >> gap at 90% support "
        f"({gap_high:.3f}s). The curves should converge near the high-support tail "
        "per Figure 1."
    )


def test_runtimes_not_in_milliseconds(runtimes):
    """NOTE 2: 'runtime is not in order of milliseconds.'

    Use the lowest support threshold (5%) as the strongest signal: this is the
    most work both algorithms will ever do on this dataset, so if it finishes
    in milliseconds the dataset is too sparse to be a meaningful benchmark.
    """
    a_low, f_low = runtimes[SUPPORT_THRESHOLDS[0]]
    assert a_low >= 1.0, (
        f"Apriori at 5% support took only {a_low:.3f}s — runtime is in the "
        "millisecond range. Dataset is too trivial (NOTE 2 in instructions.md)."
    )
    assert f_low >= 0.1, (
        f"FP-growth at 5% support took only {f_low:.3f}s — even the faster "
        "algorithm should be clearly above the millisecond range on a "
        "non-trivial dataset."
    )
