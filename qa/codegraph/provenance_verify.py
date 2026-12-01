"""Cross-check explicit local value reachability against relational recursion."""
import collections
import json
import pathlib
import subprocess
import sys

def main(db):
    def q(sql):
        return json.loads(subprocess.check_output(["duckdb","-readonly","-json",db,"-c",sql],text=True))
    adj=collections.defaultdict(set)
    for row in q("SELECT src,dst FROM provenance_edges WHERE kind NOT IN ('call_argument','call_return','capture')"):
        adj[row["src"]].add(row["dst"])
    expected=set()
    for b in q("SELECT read_site,data_slot FROM bounded_reads"):
        root=b["read_site"]
        seen={b["data_slot"]}
        pending=collections.deque(seen)
        while pending:
            for dst in adj[pending.popleft()]-seen:
                seen.add(dst)
                pending.append(dst)
        expected.update((root,v) for v in seen)
    actual={(r["read_site"],r["node"]) for r in q("SELECT * FROM bounded_read_local_flow")}
    assert actual==expected
    print(json.dumps({"local_reach_pairs":len(actual),"match":True,
                      "nodes":q("SELECT count(*) n FROM provenance_nodes")[0]["n"],
                      "edges":q("SELECT count(*) n FROM provenance_edges")[0]["n"],
                      "operands":q("SELECT count(*) n FROM provenance_operands")[0]["n"]}))
if __name__=="__main__":
    main(sys.argv[1])
