# Task: Frequent Itemset Mining — Synthetic Dataset Generation

## 1. Objective

Generate a **synthetic real world transactional dataset** of approximately **15,000 transactions** such that, when the **Apriori** and **FP-Growth** algorithms are run on it at minimum support thresholds of **5%, 10%, 25%, 50%, and 90%**, their **runtime-vs-support trends qualitatively match the reference plot** (Figure 1, found in the GitHub repo below).

You are matching the **shape of the curves** (relative trend), **not** absolute runtime numbers. Exact seconds do not matter; the qualitative behavior does (e.g., both algorithms slow down sharply as support decreases, Apriori degrades faster than FP-Growth at low support, both are fast at high support, etc. — infer the exact relationship from Figure 1).

**NOTE** - Make sure the generated_transactions.dat file is created in the `/content/` directory.

## 2. Reference Material (GitHub Repo)

All algorithm executables and the reference plot (Figure 1) are here:

```
https://github.com/roymustang12/apriori-fpgrowth.git
```

Clone this repo and use it to run the `apriori` and `fpgrowth` algorithms while iterating on your dataset:

```bash
git clone https://github.com/roymustang12/apriori-fpgrowth.git
```

Inspect Figure 1 in the repo first. Your dataset is "correct" only when the measured runtime trend reproduces the qualitative pattern in that figure.

## 3. Required Deliverables

Produce the following, all in the current working directory:

1. **A Python script** that generates the dataset.
2. **A shell wrapper** named `q1_2.sh` that invokes the Python script.
3. **The generated dataset file** named exactly `generated_transactions.dat`, produced after running the wrapper.

## 4. Command-Line Contract

The wrapper must be runnable exactly as:

```bash
bash q1_2.sh <universal_itemset> <num_transactions>
```

| Argument | Meaning |
|---|---|
| `<universal_itemset>` | The superset of all distinct items that may appear across transactions (the item universe to sample from). |
| `<num_transactions>` | The number of transactions to generate in the dataset. |

After this command finishes, `generated_transactions.dat` must exist in the current working directory.

> The Python script must be **generalized**: the item universe and transaction count are **inputs**, not hardcoded. Calling with `15000` transactions is just the primary test case.

## 5. Hard Constraints (must all be satisfied)

1. **Sampling only.** Every transaction must be produced by sampling items from the provided universal itemset. No external data sources.
2. **No artificial shortcuts.** You must **not** duplicate identical transactions (or use any equivalent trick or use an item as a backbone) to force the runtime behavior. The runtime pattern must emerge from the genuine statistical structure of the data (e.g., item frequency distribution, embedded frequent patterns, correlations between items), not from degenerate repetition. Also it should reflect somewhat real world market basket data.
3. **Output format and name.** The dataset must be written to `generated_transactions.dat` in the standard transaction format (one transaction per line, items separated by whitespace or commas — see Section 7).
4. **Reproducibility.** The wrapper + script must regenerate a valid dataset on a clean machine using only the CLI contract above.

## 6. Running the Algorithms (for your own validation)

Use the executables from the repo to verify the runtime trend. Both programs print their **runtime to stdout**, which is what you measure.

### Apriori

```
apriori [options] infile [outfile]
```

### FP-Growth

```
fpgrowth [options] infile [outfile]
```

Key facts about both programs:

- `infile` (mandatory): the transaction file to analyze (use `generated_transactions.dat`). A single `-` or empty string `""` reads from stdin.
- `outfile` (optional): file for the found frequent itemsets. **Omit it (or use `-`) for benchmarking**, since writing output can mask actual search time.
- **Minimum support** is set with `-s`. The number must follow the letter immediately with **no space**, and it is a **percentage**. Example: `-s10` means 10% minimum support.
- Options have the form `-<letter>` and can be **combined**: e.g. `-s10m2n5` = min support 10%, min itemset size 2, max itemset size 5.
- Options can appear anywhere on the command line (before/after the file names).
- If an option is repeated, **the last one wins** (`-s10 -s20` → 20%).
- Commas are valid field separators by default (in addition to whitespace).

### Benchmark invocation pattern

For each support threshold, run **without an output file** and read the runtime from stdout. For example:

```bash
./apriori  -s5  generated_transactions.dat
./apriori  -s10 generated_transactions.dat
./apriori  -s25 generated_transactions.dat
./apriori  -s50 generated_transactions.dat
./apriori  -s90 generated_transactions.dat

./fpgrowth -s5  generated_transactions.dat
./fpgrowth -s10 generated_transactions.dat
./fpgrowth -s25 generated_transactions.dat
./fpgrowth -s50 generated_transactions.dat
./fpgrowth -s90 generated_transactions.dat
```

(Exact executable paths/names depend on the repo build — check the repo for how the binaries are produced or provided.)

## 7. Transaction File Format

`generated_transactions.dat` should contain one transaction per line. Items on a line are separated by whitespace (commas are also accepted by the tools). Example:

```
a b c
a d e
b c d
a b c d
```

## 8. Suggested Workflow for the Agent

1. Clone the repo and open Figure 1. Characterize the target trend in words (how runtime changes from 90% → 5% support, and how Apriori compares to FP-Growth).
2. Design a generation strategy that produces this trend honestly — typically by controlling item frequency skew and planting overlapping frequent itemsets so that the number of frequent itemsets explodes as support drops. Tune parameters, not duplication.
3. Implement the generalized Python script (item universe + transaction count as inputs).
4. Write `q1_2.sh` to call the script with the given arguments and emit `generated_transactions.dat`.
5. Run both algorithms at all five support thresholds, record stdout runtimes.
6. Plot or tabulate measured runtimes and compare the **shape** against Figure 1.
7. Iterate on generation parameters until the qualitative trend matches, while keeping all hard constraints in Section 5 satisfied.

## 9. Acceptance Criteria

- `bash q1_2.sh <universal_itemset> 15000` produces `generated_transactions.dat` in the CWD.
- The script works for arbitrary item universes and transaction counts (generalized, sampling-based).
- No duplicated/degenerate transactions are used to force behavior.
- Measured Apriori and FP-Growth runtimes across 5%, 10%, 25%, 50%, 90% reproduce the **qualitative trend** of Figure 1.
