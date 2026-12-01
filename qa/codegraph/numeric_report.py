"""Small-repository adapter for Brain CLI's analyzers; JSON tolerates empty relations."""
import json
import pathlib
import subprocess
import sys
from arithmetic_witnesses import synthesize, generate_go
from field_contracts import analyze as fields
from interval_flow import Analyzer, load_projection
from intervals import analyze_function
from loop_invariants import certify
from relational_invariants import infer, verify as verify_relational
from symbolic_paths import classify
from verify_loop_invariants import verify as verify_loop

def classify_sites(functions, operations):
    fs = {f["function"]: f for f in functions}
    anchors = {name: certify(f) for name, f in fs.items()}
    for name, certs in anchors.items():
        for certificate in certs:
            verify_loop(fs[name], certificate)
    related = {name: infer(fs[name], certs) for name, certs in anchors.items()}
    for name, certs in related.items():
        for certificate in certs:
            verify_relational(fs[name], certificate, anchors[name])
    sites = []
    for op in operations:
        name, value = op["function"], op["value"]
        if not op["may_wrap"]:
            sites.append({"function":name,"value":value,"status":"SAFE_IN_INTERVAL_MODEL"})
            continue
        result = classify(fs[name], value)
        if result["status"] == "UNKNOWN_BUDGET":
            result = classify(fs[name], value, visit_limit=24,state_limit=2000,target_priority=True)
        result["symbolic_status"] = result["status"]
        if result["status"] == "UNKNOWN_BUDGET":
            if any(c["value"] == value for c in anchors[name]):
                result["status"] = "SAFE_IN_INDUCTIVE_MODEL"
            elif any(t["value"] == value for c in related[name] for t in c["targets"]):
                result["status"] = "SAFE_IN_RELATIONAL_MODEL"
        sites.append(result)
    unresolved = [s for s in sites if not s["status"].startswith("SAFE_IN_")]
    return {"sites":sites,"unit_certificates":anchors,"relational_certificates":related,
            "status":"NO_APPLICABLE_OPERATIONS" if not sites else "REVIEW_REQUIRED" if unresolved else "SAFE_IN_SUPPORTED_MODELS"}

def run(root, out):
    fs = list(map(json.loads, (root/"numeric_projection.jsonl").read_text().splitlines()))
    base = [op for f in fs for op in analyze_function(f)["operations"]]
    flow = Analyzer(load_projection(root)).run()
    field = fields(root)
    seeds = {}
    for row in field["loads"]:
        if row["status"] == "NARROW":
            seeds.setdefault(row["function"], {})[row["value"]] = [row["lo"],row["hi"]]
    refined = Analyzer(load_projection(root,seeds)).run()
    key = lambda rows: {(r["function"],r["value"]) for r in rows}
    if key(base) != key(flow["operations"]) or key(base) != key(refined["operations"]):
        raise ValueError("arithmetic operation scope changed")
    result = classify_sites(fs,refined["operations"])
    ops = [{**r,"may_wrap":str(r["may_wrap"])} for r in refined["operations"]]
    witnesses, boundaries, replay = synthesize(ops)
    out.mkdir()
    if replay:
        (out/"replay.go").write_text(generate_go(replay))
        receipt = subprocess.check_output(["go","run",str(out/"replay.go")],text=True,timeout=60)
        if f"VERIFIED {len(replay)} arithmetic replay cases" not in receipt:
            raise ValueError("replay receipt missing")
    else:
        receipt = "NO_APPLICABLE_REPLAY_CASES"
    result.update(baseline=base,flow=flow,refined=refined,field=field,witnesses=witnesses,
                  boundaries=boundaries,replay=replay,replay_receipt=receipt,
                  scope="SUPPORTED_NUMERIC_PROJECTION_ONLY; NOT A WHOLE PROGRAM PROOF")
    (out/"report.json").write_text(json.dumps(result,indent=2)+"\n")
    print(result["status"],"sites",len(result["sites"]), "replay",len(replay),
          "unit certificates",sum(map(len,result["unit_certificates"].values())))
    return result

if __name__ == "__main__":
    run(pathlib.Path(sys.argv[1]),pathlib.Path(sys.argv[2]))
