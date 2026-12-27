"""Reproduce the c1 comparison and replay the Lean 4.19.0 mini experiment."""
import argparse
import hashlib
import importlib.util
import json
import os
import platform
import shutil
import subprocess
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SOURCES = ("ComponentLoss", "Separation", "Facts", "Example")
PROOFS = {
    "ComponentLoss": """image_eq_iff_represented image_eq_iff_all_queries
        all_queries_iff_represented covers_mono loss_iff_extra_uncovered image_comp
        image_eq_coarsen covers_comp loss_comp""",
    "Separation": "omitted_iff same_files least_suite",
    "Facts": "left right",
    "Packed": "pair direct chain",
    "Split": "direct chain",
}
AXIOMS = {"propext", "Classical.choice", "Quot.sound"}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def inventory():
    manifest = ROOT / "SHA256SUMS"
    checked = {}
    for line in manifest.read_text(encoding="utf8").splitlines():
        expected, name = line.split("  ", 1)
        require(name not in checked, f"duplicate: {name}")
        path = ROOT / name
        require(path.resolve().is_relative_to(ROOT), f"bad path: {name}")
        require(digest(path) == expected, f"SHA-256 mismatch: {name}")
        checked[name] = expected
    required = {"verify.py", "historical.py", "lean-toolchain", "tests/test_historical.py",
                "data/roots.tsv", "data/values_c1.tsv.gz", "data/expected_incidence.tsv",
                "data/expected_changes.tsv", "data/expected_switches.tsv",
                *(m + ".lean" for m in (*SOURCES, "Audit"))}
    require(required <= checked.keys(), "incomplete manifest")
    return {"sha256": digest(manifest), "files": checked}


def command(argv, cwd, env=None, reject=None):
    run = subprocess.run(argv, cwd=cwd, env=env, stdout=subprocess.PIPE,
                         stderr=subprocess.STDOUT, encoding="utf8", errors="replace", timeout=180)
    out = run.stdout.strip()
    if reject:
        require(run.returncode != 0 and reject in out,
                f"expected rejection containing {reject!r}, got {run.returncode}\n{out}")
    elif run.returncode != 0:
        raise ValueError(f"{Path(argv[0]).name} {' '.join(argv[1:])} failed ({run.returncode})\n{out}")
    return out


def mini(rows, history):
    nodes = {r["name"]: r for r in rows}
    expected = {p + "." + n for p, names in PROOFS.items() for n in names.split()}
    require(len(nodes) == len(rows) == 25, "unexpected declaration inventory")
    require({n for n, r in nodes.items() if r["kind"] == "theorem"} == expected,
            "theorem inventory changed")
    require(all(set(r["axioms"]) <= AXIOMS for r in rows), "unexpected axiom")
    require(all(not r["axioms"] for r in rows if r["module"] in ("Example", "Facts")),
            "mini example acquired axioms")
    # Use the historical graph traversal on actual references from Lean.
    lines = []
    for r in rows:
        module = r["module"]
        if module in ("Example", "Facts"):
            kind = "thmInfo" if r["kind"] == "theorem" else "defnInfo"
            lines.append("\t".join(["mini", r["name"], module, kind, str(len(r["values"])),
                                    *r["values"], *r["types"]]))
    graphs, ends = history.read_graph(lines, "mini", local="Example")
    both = {"Facts.left", "Facts.right"}
    require(ends == dict.fromkeys(both, "Facts"), "endpoint change")
    clients = ["Packed.direct", "Packed.chain", "Split.direct", "Split.chain"]
    results = {}
    for mode, graph in graphs.items():
        d = history.demands(graph, ends, clients)
        for root in clients:
            want = both if root.startswith("Packed.") or (
                root == "Split.chain" and mode != "T") else {"Facts.right"}
            require(d["name"][root] == want and d["file"][root] == {"Facts"},
                    f"wrong reachability: {mode} {root}")
        results[mode] = {unit: {n: sorted(v) for n, v in mapping.items()}
                         for unit, mapping in d.items()}
    return results


def lean_run(exe, history):
    lean = shutil.which(exe)
    if not lean:
        raise ValueError("Lean missing. Install Lean 4.19.0 or pass --lean PATH. "
                         "For historical data only, use --data-only.")
    lean = os.path.abspath(lean)  # Preserve elan's executable name.
    with tempfile.TemporaryDirectory(prefix="proof-reuse-") as tmp:
        wd = Path(tmp)
        for name in ("lean-toolchain", *(m + ".lean" for m in (*SOURCES, "Audit"))):
            shutil.copyfile(ROOT / name, wd / name)
        env = {k: v for k, v in os.environ.items() if not k.startswith(("LEAN_", "ELAN_TOOLCHAIN"))}
        env["LEAN_PATH"] = "."
        version = command([lean, "--version"], wd, env).splitlines()[-1]
        require("version 4.19.0," in version and "6caaee842e94" in version,
                f"expected official Lean 4.19.0, got {version}")
        # findSysroot inside Lean otherwise invokes a second 'lean' via PATH.
        # A standalone release or elan proxy need not be on that path.
        prefix = Path(command([lean, "--print-prefix"], wd, env))
        require(prefix.is_absolute() and (prefix / "lib" / "lean" / "Std.olean").is_file(),
                "selected Lean installation has no Std.olean")
        env["LEAN_SYSROOT"] = str(prefix)
        print(version, flush=True)

        def invoke(*args, reject=None):
            return command([lean, "-j1", "-DwarningAsError=true", *args], wd, env, reject)

        def compile_module(name):
            return invoke("-o", name + ".olean", name + ".lean")

        for m in SOURCES:
            compile_module(m)
        rows = sorted(json.loads(invoke("--run", "Audit.lean")), key=lambda r: r["name"])
        observed = mini(rows, history)
        print("PASS kernel replay: 25 declarations, 19 theorems, 2 identical client types")
        print("PASS mini: T 4->2, V 4->3, E 4->3 name links; files 2->2 in all modes")

        # All mutations are confined to this disposable build directory.
        (wd / "Incomplete.lean").write_text("theorem gap : True := by sorry\n", encoding="utf8")
        invoke("Incomplete.lean", reject="sorry")
        sample = wd / "Example.lean"
        original = sample.read_text(encoding="utf8")
        sample.write_text(original + "\naxiom unapproved : True\n", encoding="utf8")
        compile_module("Example")
        invoke("--run", "Audit.lean", reject="added axiom: unapproved")
        bad = original.replace("n + 0 = n := Facts.right n", "n = n := rfl")
        require(bad != original, "type control did not mutate")
        sample.write_text(bad, encoding="utf8")
        compile_module("Example")
        invoke("--run", "Audit.lean", reject="changed statement: direct")
        print("PASS rejected sorry, an extra axiom and a valid proof of a different statement")
        return {"version": version, "base": "Std", "modules": list(SOURCES),
                "replayed": rows, "client_types_equal": True, "demands": observed,
                "rejected": ["sorry", "extra axiom", "changed client type"]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-only", action="store_true", help="skip Lean, recompute frozen data")
    parser.add_argument("--lean", default="lean", help="Lean 4.19.0 executable")
    args = parser.parse_args()
    mode = "data-only" if args.data_only else "full"
    folder = ROOT / "results"
    folder.mkdir(exist_ok=True)
    output = folder / (mode + ".json")
    result = dict(status="RUNNING", mode=mode, python=platform.python_version(),
                  platform=platform.system(), utc=datetime.now(timezone.utc).isoformat())

    def save():
        temp = output.with_suffix(".tmp")
        temp.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf8")
        temp.replace(output)

    save()
    try:
        require(sys.version_info >= (3, 11), "Python 3.11+ required")
        result["inventory"] = inventory()
        print(f"PASS SHA-256: {len(result['inventory']['files'])} files", flush=True)
        spec = importlib.util.spec_from_file_location("history", ROOT / "historical.py")
        history = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(history)
        tests = command([sys.executable, "-I", "-B", "-X", "utf8", "-m", "unittest",
                         "discover", "-v", "-s", "tests"], ROOT)
        require("Ran 0 tests" not in tests and tests.endswith("OK"), tests)
        result["tests"] = tests.splitlines()
        print(tests, flush=True)
        result["historical"] = history.run()
        for r in result["historical"]["summary"]:
            print("PASS c1 {mode}/{unit}: {before12}->{after12} on 12; "
                  "strict {strict65}/{pairs65:,} on 65".format(**r), flush=True)
        if args.data_only:
            print("SKIP Lean (--data-only)")
        else:
            result["lean"] = lean_run(args.lean, history)
        require(inventory() == result["inventory"], "files changed during verification")
        result["status"] = "PASS"
    except Exception as error:
        result.update(status="FAIL", error=str(error))
        print(f"FAIL {mode}: {error}", file=sys.stderr)
    save()
    print(f"{result['status']} {mode} | results/{output.name}")
    return 0 if result["status"] == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
