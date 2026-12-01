"""Independent graph parity for the dependency-body VTA candidate projection."""
import argparse
import json
import pathlib
import subprocess
from whole_verify import closure, components, digest, wolfram

def main():
    p=argparse.ArgumentParser()
    p.add_argument("database",type=pathlib.Path)
    p.add_argument("output",type=pathlib.Path)
    p.add_argument("--wolfram",action="store_true")
    args=p.parse_args()
    args.output.mkdir()
    def sql(q):
        return json.loads(subprocess.check_output(["duckdb","-readonly","-json",str(args.database),"-c",q],text=True))
    ids={f["id"]:i for i,f in enumerate(sql("SELECT id FROM functions ORDER BY id"),1)}
    edges=sorted({(ids[e["caller"]],ids[e["callee"]]) for e in sql("SELECT * FROM refined_edges")})
    rows,witnesses=closure(len(ids),edges)
    expected=sorted((ids[r["root"]],ids[r["node"]]) for r in sql("SELECT * FROM refined_reach"))
    assert expected==[(i,j) for i,row in enumerate(rows,1) for j in row]
    groups=components(rows)
    result={"vertices":len(ids),"edges":len(edges),"pairs":len(expected),"digest":digest(rows),
            "components":len(groups),"nontrivial_components":[g for g in groups if len(g)>1],"wolfram":"NOT_RUN",
            "dispatch":sql("SELECT layer,count(*) sites,sum(candidates)::BIGINT candidates,sum(local_candidates)::BIGINT local_candidates,count(*) FILTER(WHERE status='UNRESOLVED') unresolved FROM dispatch_audit GROUP BY layer ORDER BY layer"),
            "scope":sql("SELECT * FROM dispatch_scope ORDER BY scope")}
    if args.wolfram:
        wolfram(len(ids),edges,rows,args.output)
        result["wolfram"]="MATCH"
    (args.output/"summary.json").write_text(json.dumps(result,indent=2)+"\n")
    (args.output/"certificate.json").write_text(json.dumps({"vertices":len(ids),"edges":edges,"rows":rows,"witnesses":witnesses},separators=(",",":"))+"\n")
    print(json.dumps(result))
if __name__=="__main__":
    main()
