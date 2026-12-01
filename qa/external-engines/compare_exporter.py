import csv,json,sys
from pathlib import Path
from collections import Counter

CALLS={"io.LimitReader","io.ReadAll","fmt.Fprint","fmt.Fprintf","fmt.Fprintln","context.WithTimeout","encoding/json.Unmarshal"}

def read(path):
    with path.open(newline="") as file:
        return list(csv.DictReader(file))

def coordinate(row):
    return row["path"],int(row["line"]),row["callee"]

def main(graph,evidence,out):
    source=(graph/"provenance.txt").read_text().splitlines()[0].split("=",1)[1]
    if f"source={source}" not in (evidence/"provenance.txt").read_text().splitlines():
        raise ValueError("source mismatch")
    left=Counter(coordinate(r) for r in read(graph/"calls.csv") if r["callee"] in CALLS and int(r["line"])>0)
    # CodeQL may extract test and QA modules; compare the exact application source census.
    right=Counter(coordinate(r) for r in read(evidence/"source-calls.csv")
                  if r["path"].startswith(("cmd/","internal/")) and not r["path"].endswith("_test.go"))
    result={"source":source,"matches":sum((left & right).values()),
            "ssa_only":list((left-right).elements()),"codeql_only":list((right-left).elements()),
            "exact_match":left==right}
    sarif=json.loads((evidence/"default.sarif").read_text())
    result["sarif_findings"]=sum(len(run.get("results",[])) for run in sarif["runs"])
    out.write_text(json.dumps(result,indent=2)+"\n")
    print(json.dumps(result))
    if left!=right:raise SystemExit("coordinate mismatch")

if __name__=="__main__":
    main(*(Path(x) for x in sys.argv[1:]))
