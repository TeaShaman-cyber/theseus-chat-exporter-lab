"""Prove the generic checker sound and execute it for every graph root in Lean."""
import argparse
import json
import pathlib
import subprocess
import tempfile


def lean_list(values):
    return "[" + ",".join(f"({a},{b})" for a,b in values) + "]"


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("graph_directory",type=pathlib.Path)
    parser.add_argument("--single",action="store_true",help="verify a single certificate directory")
    args=parser.parse_args()
    qa=pathlib.Path(__file__).resolve().parents[1]
    lean=str(pathlib.Path.home()/".elan/bin/lean")
    with tempfile.TemporaryDirectory(prefix="lean-graph-") as temp:
        # Keep import local to avoid mutating the source checkout with .olean.
        work=pathlib.Path(temp)
        core=(qa/"GraphCertificate.lean").read_text()
        for name in (("refined",) if args.single else ("static","possible")):
            d=args.graph_directory if args.single else args.graph_directory/name
            data=json.loads((d/"certificate.json").read_text())
            n=data["vertices"]
            assert len(data["rows"])==len(data["witnesses"])==n
            proof=[core,"set_option maxRecDepth 10000","set_option maxHeartbeats 0",
                   "open GraphCertificate",
                   "def graphEdges : List Edge := "+lean_list(data["edges"])]
            proof.append("def certificates : List (Nat × List Nat × List Edge) := [")
            proof.extend(f"({root},[{','.join(map(str,row))}],{lean_list(ws)})," for root,(row,ws) in enumerate(zip(data["rows"],data["witnesses"]),1))
            proof[-1]=proof[-1].removesuffix(",")
            proof.append("]")
            proof.extend([
                "#print axioms check_exact",
                "def allValid : Bool := certificates.all (fun c => check graphEdges c.1 c.2.1 c.2.2)",
                "def main : IO Unit := do",
                '  if allValid then IO.println s!"VERIFIED {certificates.length}" else throw (IO.userError "invalid graph certificate")',
            ])
            file=work/(name+".lean")
            file.write_text("\n".join(proof)+"\n")
            result=subprocess.run([lean,"--run",str(file)],cwd=qa,text=True,capture_output=True,timeout=180)
            (d/"lean-receipt.txt").write_text(result.stdout+result.stderr)
            if result.returncode or "sorryAx" in result.stdout+result.stderr or f"VERIFIED {n}" not in result.stdout.splitlines():
                raise RuntimeError(result.stdout+result.stderr)
            print(name,n,"certificates evaluated in Lean; generic checker theorem kernel checked",flush=True)


if __name__=="__main__":
    main()
