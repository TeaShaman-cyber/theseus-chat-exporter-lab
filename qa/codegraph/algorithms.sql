-- Execute from the generated whole-graph output directory.
CREATE TABLE graph_distances AS SELECT * FROM read_csv_auto('algorithms/distances.csv',header=true);
CREATE TABLE graph_membership AS SELECT * FROM read_csv_auto('algorithms/membership.csv',header=true);
CREATE TABLE graph_condensation AS SELECT * FROM read_csv_auto('algorithms/condensation.csv',header=true);
SELECT CASE WHEN count(*)=0 THEN 'distance endpoints PASS' ELSE error('invalid distance endpoint') END
FROM graph_distances d LEFT JOIN functions a ON d.root=a.id LEFT JOIN functions b ON d.node=b.id
WHERE a.id IS NULL OR b.id IS NULL;
SELECT CASE WHEN count(*)=0 THEN 'distance closure parity PASS' ELSE error('distance closure mismatch') END
FROM (
 (SELECT layer,root,node FROM graph_distances WHERE distance>=0
 EXCEPT (SELECT 'static' AS layer,root,node FROM static_reach UNION ALL SELECT 'possible',root,node FROM possible_reach))
 UNION ALL
 ((SELECT 'static' AS layer,root,node FROM static_reach UNION ALL SELECT 'possible',root,node FROM possible_reach)
 EXCEPT SELECT layer,root,node FROM graph_distances WHERE distance>=0)
);
SELECT CASE WHEN count(*)=0 THEN 'condensation order PASS' ELSE error('condensation is not acyclic') END
FROM graph_condensation WHERE src_rank>=dst_rank;
SELECT layer,count(*) pairs,count(*) FILTER(WHERE distance>=0) reachable,max(distance) max_shortest FROM graph_distances GROUP BY layer;
