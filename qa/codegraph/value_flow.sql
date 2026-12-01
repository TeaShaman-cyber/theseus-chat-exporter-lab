CREATE TABLE dynamic_vta AS SELECT * FROM read_csv_auto('dynamic_vta.csv',header=true,all_varchar=false);
CREATE TABLE dependency_cha AS SELECT * FROM read_csv_auto('dependency-dispatch/dynamic.csv',header=true);
CREATE TABLE dependency_vta AS SELECT * FROM read_csv_auto('dependency-dispatch/dynamic_vta.csv',header=true);
CREATE TABLE dispatch_scope AS SELECT * FROM read_csv_auto('dispatch_scope.csv',header=true)
UNION ALL SELECT * FROM read_csv_auto('dependency-dispatch/dispatch_scope.csv',header=true);
-- Preserve callsite identity, not merely caller/callee names.
SELECT CASE WHEN count(*)=0 THEN 'VTA subset PASS' ELSE error('VTA outside initial CHA') END
FROM ((SELECT * FROM dynamic_vta EXCEPT SELECT * FROM dynamic)
 UNION ALL (SELECT * FROM dependency_vta EXCEPT SELECT * FROM dependency_cha));
SELECT CASE WHEN count(*)=0 THEN 'dispatch endpoints PASS' ELSE error('invalid VTA callsite or local endpoint') END
FROM (SELECT * FROM dynamic_vta UNION ALL SELECT * FROM dependency_vta) d
LEFT JOIN calls c USING(caller,block,ordinal) LEFT JOIN functions f ON d.callee=f.id
WHERE c.caller IS NULL OR c.resolution NOT IN ('indirect','interface') OR (d.scope='local' AND f.id IS NULL);
CREATE VIEW dispatch_candidates AS
SELECT 'app_cha' AS layer,* FROM dynamic
UNION ALL SELECT 'app_vta',* FROM dynamic_vta
UNION ALL SELECT 'deps_cha',* FROM dependency_cha
UNION ALL SELECT 'deps_vta',* FROM dependency_vta;
CREATE VIEW dispatch_audit AS
SELECT l.layer,c.caller,c.block,c.ordinal,c.callee AS declared_target,c.resolution,
 count(d.callee) AS candidates,count(d.callee) FILTER(WHERE d.scope='local') AS local_candidates,
 CASE WHEN count(d.callee)=0 THEN 'UNRESOLVED' ELSE 'CANDIDATES_ONLY' END AS status
FROM calls c CROSS JOIN (VALUES ('app_cha'),('app_vta'),('deps_cha'),('deps_vta')) l(layer)
LEFT JOIN dispatch_candidates d ON d.layer=l.layer AND d.caller=c.caller AND d.block=c.block AND d.ordinal=c.ordinal
WHERE c.resolution IN ('indirect','interface') GROUP BY ALL;
CREATE VIEW refined_edges AS
SELECT DISTINCT caller,callee FROM calls WHERE resolution='static_local'
UNION SELECT DISTINCT caller,callee FROM dependency_vta WHERE scope='local';
CREATE TABLE refined_reach AS
WITH RECURSIVE reach(root,node) AS (
 SELECT id,id FROM functions
 UNION SELECT r.root,e.callee FROM reach r JOIN refined_edges e ON r.node=e.caller
) SELECT * FROM reach;
SELECT CASE WHEN count(*)=0 THEN 'static paths preserved PASS' ELSE error('lost static reachability') END
FROM (SELECT * FROM static_reach EXCEPT SELECT * FROM refined_reach);
SELECT layer,count(*) sites,sum(candidates) candidates,sum(local_candidates) local_candidates,
 count(*) FILTER(WHERE status='UNRESOLVED') unresolved FROM dispatch_audit GROUP BY layer ORDER BY layer;
SELECT count(*) refined_edges FROM refined_edges;
SELECT count(*) refined_pairs FROM refined_reach;
