"""
Fake News Detector Evaluation Script
==============================
Tests the fake news detection system against a labeled dataset
and reports accuracy, precision, recall, and F1 score.

Usage:
    python evaluate.py                    # uses built-in sample dataset
    python evaluate.py --file data.csv    # uses your own CSV file
    python evaluate.py --limit 50         # test only 50 samples

CSV format (if using your own):
    text,label
    "Article text here...",REAL
    "Another article...",FAKE
"""

import asyncio
import argparse
import json
import os
import sys
import csv
from datetime import datetime
from analyzer import analyze_text

# ── Built-in sample dataset ───────────────────────────────────────────────────
SAMPLE_DATASET = [
    # REAL news samples
    {"text": "The Federal Reserve raised interest rates by 0.25 percentage points on Wednesday, citing ongoing concerns about inflation. Fed Chair Jerome Powell stated the decision was unanimous among committee members.", "label": "REAL"},
    {"text": "NASA's James Webb Space Telescope has captured unprecedented images of galaxies forming in the early universe, approximately 13.5 billion years ago, according to a study published in Nature.", "label": "REAL"},
    {"text": "Apple Inc. reported quarterly earnings of $2.18 per share, beating analyst expectations of $2.10. Revenue rose 8% year-over-year to $94.8 billion, driven by strong iPhone sales.", "label": "REAL"},
    {"text": "The World Health Organization declared an end to the mpox public health emergency of international concern, stating that cases have declined significantly across most regions.", "label": "REAL"},
    {"text": "Scientists have developed a new vaccine candidate for malaria that showed 77% efficacy in Phase 3 clinical trials conducted across four African countries, according to The Lancet.", "label": "REAL"},
    {"text": "The United Nations Security Council passed a resolution calling for an immediate ceasefire in the conflict, with 13 member states voting in favor and two abstaining.", "label": "REAL"},
    {"text": "Google's parent company Alphabet announced it will cut approximately 12,000 jobs, representing about 6% of its global workforce, amid a broader tech industry slowdown.", "label": "REAL"},
    {"text": "Researchers at MIT have developed a new battery technology that can charge to 80% capacity in under five minutes, potentially revolutionizing electric vehicle adoption.", "label": "REAL"},

    # FAKE news samples
    {"text": "SHOCKING: Scientists have PROVEN that drinking bleach cures all diseases! Big Pharma is desperately trying to suppress this information. Share before it gets deleted!!!", "label": "FAKE"},
    {"text": "BREAKING: The government is secretly putting microchips in COVID vaccines to track every citizen. Whistleblower reveals the truth they don't want you to know. Wake up sheeple!", "label": "FAKE"},
    {"text": "Miracle cure discovered! This one weird trick that doctors HATE will completely eliminate diabetes in just 3 days. Thousands already cured but mainstream media won't report it!", "label": "FAKE"},
    {"text": "EXCLUSIVE: Barack Obama and Hillary Clinton arrested for running secret underground operation. Military tribunals begin next week. Total mainstream media blackout on this story!", "label": "FAKE"},
    {"text": "5G towers are beaming mind control signals directly into your brain. Scientists paid off to stay quiet. Aluminum foil hats actually work — here's the PROOF!", "label": "FAKE"},
    {"text": "The moon landing was FAKED in a Hollywood studio! New leaked NASA documents PROVE Stanley Kubrick filmed the entire thing. The truth is finally out!", "label": "FAKE"},
    {"text": "URGENT: New study PROVES that eating chocolate cake for breakfast boosts IQ by 50 points! Nutritionists are FURIOUS that this secret is out!", "label": "FAKE"},
    {"text": "BOMBSHELL: Chemtrails confirmed to contain mind-altering chemicals. Anonymous pilot reveals all. Government has been controlling weather AND minds for decades!", "label": "FAKE"},

    # UNCERTAIN samples (clickbait/misleading but not clearly fake)
    {"text": "Could this new supplement be the key to living past 100? Some experts say the evidence is promising, while others remain skeptical about the long-term effects.", "label": "UNCERTAIN"},
    {"text": "Anonymous sources close to the administration suggest major policy changes may be coming, though officials have neither confirmed nor denied the reports.", "label": "UNCERTAIN"},
]

# ── Verdict normalization ─────────────────────────────────────────────────────
def normalize_verdict(verdict: str) -> str:
    v = verdict.upper().strip()
    if v in ("REAL", "TRUE", "LEGITIMATE", "CREDIBLE"):
        return "REAL"
    if v in ("FAKE", "FALSE", "MISINFORMATION", "DISINFORMATION"):
        return "FAKE"
    return "UNCERTAIN"

# ── Load CSV dataset ──────────────────────────────────────────────────────────
def load_csv(filepath: str) -> list:
    samples = []
    with open(filepath, newline='', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for row in reader:
            text  = row.get("text", "").strip()
            label = normalize_verdict(row.get("label", "UNCERTAIN"))
            if text:
                samples.append({"text": text, "label": label})
    return samples

# ── Evaluation runner ─────────────────────────────────────────────────────────
async def run_evaluation(samples: list) -> dict:
    print(f"\n{'='*60}")
    print(f"  FAKE NEWS DETECTOR EVALUATION ENGINE")
    print(f"  {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"{'='*60}")
    print(f"  Testing {len(samples)} samples...\n")

    results   = []
    correct   = 0
    tp = fp = tn = fn = 0  # for FAKE as positive class

    for i, sample in enumerate(samples, 1):
        print(f"  [{i:>3}/{len(samples)}] Testing: {sample['text'][:60]}...")
        try:
            result   = await analyze_text(sample["text"])
            predicted = normalize_verdict(result.get("verdict", "UNCERTAIN"))
            actual    = sample["label"]
            is_correct = predicted == actual

            if is_correct:
                correct += 1

            # Precision/Recall for FAKE detection
            if actual == "FAKE" and predicted == "FAKE":
                tp += 1
            elif actual != "FAKE" and predicted == "FAKE":
                fp += 1
            elif actual == "FAKE" and predicted != "FAKE":
                fn += 1
            elif actual != "FAKE" and predicted != "FAKE":
                tn += 1

            status = "✓" if is_correct else "✗"
            print(f"         {status} Expected: {actual:<10} Got: {predicted:<10} Confidence: {result.get('confidence', 0)}%")

            results.append({
                "text":      sample["text"][:100],
                "expected":  actual,
                "predicted": predicted,
                "confidence":result.get("confidence", 0),
                "correct":   is_correct
            })

            # Small delay to avoid rate limiting
            await asyncio.sleep(1.5)

        except Exception as e:
            print(f"         ✗ ERROR: {e}")
            results.append({
                "text":      sample["text"][:100],
                "expected":  sample["label"],
                "predicted": "ERROR",
                "confidence": 0,
                "correct":   False
            })

    # ── Metrics ───────────────────────────────────────────────────────────────
    total    = len(samples)
    accuracy = (correct / total * 100) if total > 0 else 0
    precision = (tp / (tp + fp) * 100) if (tp + fp) > 0 else 0
    recall    = (tp / (tp + fn) * 100) if (tp + fn) > 0 else 0
    f1        = (2 * precision * recall / (precision + recall)) if (precision + recall) > 0 else 0

    # Breakdown by class
    class_breakdown = {}
    for label in ["REAL", "FAKE", "UNCERTAIN"]:
        class_samples = [r for r in results if r["expected"] == label]
        class_correct = [r for r in class_samples if r["correct"]]
        class_breakdown[label] = {
            "total":   len(class_samples),
            "correct": len(class_correct),
            "accuracy": (len(class_correct) / len(class_samples) * 100) if class_samples else 0
        }

    report = {
        "timestamp":       datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "total_samples":   total,
        "correct":         correct,
        "accuracy":        round(accuracy, 2),
        "precision":       round(precision, 2),
        "recall":          round(recall, 2),
        "f1_score":        round(f1, 2),
        "class_breakdown": class_breakdown,
        "results":         results
    }

    # ── Print report ──────────────────────────────────────────────────────────
    print(f"\n{'='*60}")
    print(f"  EVALUATION REPORT")
    print(f"{'='*60}")
    print(f"  Total Samples  : {total}")
    print(f"  Correct        : {correct}")
    print(f"  Accuracy       : {accuracy:.1f}%")
    print(f"  Precision      : {precision:.1f}%  (FAKE detection)")
    print(f"  Recall         : {recall:.1f}%  (FAKE detection)")
    print(f"  F1 Score       : {f1:.1f}%")
    print(f"\n  CLASS BREAKDOWN:")
    for label, stats in class_breakdown.items():
        if stats["total"] > 0:
            print(f"  {label:<10}: {stats['correct']}/{stats['total']} correct ({stats['accuracy']:.1f}%)")
    print(f"{'='*60}\n")

    # Save report to file
    report_path = os.path.join(os.path.dirname(__file__), "evaluation_report.json")
    with open(report_path, "w") as f:
        json.dump(report, f, indent=2)
    print(f"  Full report saved to: evaluation_report.json\n")

    return report

# ── Entry point ───────────────────────────────────────────────────────────────
async def main():
    parser = argparse.ArgumentParser(description="Fake News Detector Evaluation Script")
    parser.add_argument("--file",  type=str, help="Path to CSV file with text,label columns")
    parser.add_argument("--limit", type=int, help="Max number of samples to test")
    args = parser.parse_args()

    if args.file:
        if not os.path.exists(args.file):
            print(f"ERROR: File not found: {args.file}")
            sys.exit(1)
        print(f"Loading dataset from: {args.file}")
        samples = load_csv(args.file)
    else:
        print("Using built-in sample dataset (18 samples)")
        samples = SAMPLE_DATASET

    if args.limit:
        samples = samples[:args.limit]

    await run_evaluation(samples)

if __name__ == "__main__":
    asyncio.run(main())
