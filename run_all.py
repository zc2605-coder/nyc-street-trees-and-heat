"""Run the analysis from the archived source extracts without a network request."""
from pathlib import Path
import json
import os
import subprocess
import sys

ROOT = Path(__file__).resolve().parent


def main():
    if not __debug__ or os.environ.get("PYTHONOPTIMIZE"):
        raise SystemExit("Run with standard Python settings so that validation checks remain active.")
    env = dict(os.environ, PYTHONUTF8="1", PYTHONDONTWRITEBYTECODE="1")
    steps = ("audit_data", "analyze_capacity", "audit_bronx", "plot_capacity", "build_final")
    for n, step in enumerate(steps, 1):
        print(f"\n[{n}/{len(steps)}] {step}.py", flush=True)
        subprocess.run([sys.executable, str(ROOT / "scripts" / (step + ".py"))],
                       cwd=ROOT, env=env, check=True)

    saved = json.loads((ROOT / "reports/final_results.json").read_text(encoding="utf-8"))
    codes = saved["codes"]
    focus = [codes.index(z) for z in saved["focus"]]
    assert len(codes) == len(set(codes)) == 179
    rows = []
    for mode, model in saved["model"].items():
        for rule, allocation in model["rules"].items():
            slots = allocation["slots"]
            assert sum(slots) == 1000
            assert all(0 <= count <= cap for count, cap in zip(slots, model["count"], strict=True))
            high = sum(n for n, h in zip(slots, saved["hvi"], strict=True) if h == 5)
            assert high == allocation["high"]
            rows.append({"inventory": mode, "rule": rule, "total": sum(slots),
                         "highest_risk": high, "three_bronx_areas": sum(slots[i] for i in focus)})
    assert len(rows) == 12
    summary = ROOT / "reports/scenario_summary.json"
    summary.write_text(json.dumps(rows, indent=2) + "\n", encoding="utf-8")
    assert sum(saved["model"]["fallback_dpr"]["unmatched"][i] for i in focus) == 62
    for artifact in ("Report", "Slides"):
        file = ROOT / "output/EDAV-Trees" / f"NYC-Trees-{artifact}.html"
        assert "const study = {" in file.read_text(encoding="utf-8")
    print("\nVerified all 12 allocation scenarios. Open output/EDAV-Trees/NYC-Trees-Report.html.")


if __name__ == "__main__":
    main()
