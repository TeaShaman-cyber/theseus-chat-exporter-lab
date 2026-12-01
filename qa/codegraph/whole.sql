-- Applied after analyze.sql; all identities are scoped to one pinned build.
CREATE TABLE dynamic AS SELECT * FROM read_csv_auto('dynamic.csv',header=true);
CREATE TABLE boundary AS SELECT * FROM read_csv_auto('boundary.csv',header=true);
SELECT CASE WHEN count(*)=0 THEN 'dynamic local endpoints PASS' ELSE error('missing candidate target') END
FROM dynamic d LEFT JOIN functions f ON d.callee=f.id WHERE d.scope='local' AND f.id IS NULL;
SELECT CASE WHEN count(*)=0 THEN 'dynamic callsites PASS' ELSE error('missing dynamic callsite') END
FROM dynamic d LEFT JOIN calls c USING(caller,block,ordinal)
WHERE c.caller IS NULL OR c.resolution NOT IN ('interface','indirect');
SELECT CASE WHEN count(*)=0 THEN 'boundary callsites PASS' ELSE error('invalid boundary') END
FROM boundary b LEFT JOIN calls c USING(caller,block,ordinal,callee)
WHERE c.caller IS NULL OR c.resolution<>'static_local';
SELECT CASE WHEN count(*)=0 THEN 'argument/parameter slots PASS' ELSE error('argument/parameter mismatch') END
FROM (SELECT caller,block,ordinal,slot FROM boundary WHERE kind IN ('argument','parameter')
GROUP BY ALL HAVING count(*)<>2 OR count(DISTINCT kind)<>2);
CREATE VIEW function_edges AS
SELECT DISTINCT caller,callee,'static' AS certainty FROM calls WHERE resolution='static_local'
UNION
SELECT DISTINCT caller,callee,'CHA candidate' FROM dynamic WHERE scope='local';
CREATE VIEW call_continuations AS
SELECT c.caller,c.block,c.ordinal,c.callee,i.kind AS call_kind,
       CASE WHEN i.kind='*ssa.Call' THEN c.ordinal+1 END AS normal_continuation
FROM calls c JOIN instructions i ON i.function_id=c.caller AND i.block=c.block AND i.ordinal=c.ordinal
WHERE c.resolution='static_local';
-- Keep callsite identity in return relation: do not flatten into context-free edges.
CREATE VIEW matched_returns AS
SELECT c.caller,c.block,c.ordinal,c.callee,r.block AS return_block,r.ordinal AS return_ordinal,c.normal_continuation
FROM call_continuations c JOIN instructions r ON r.function_id=c.callee AND r.kind='*ssa.Return'
WHERE c.normal_continuation IS NOT NULL;
SELECT CASE WHEN count(*)=0 THEN 'normal continuations PASS' ELSE error('missing continuation') END
FROM call_continuations c LEFT JOIN instructions i ON i.function_id=c.caller AND i.block=c.block AND i.ordinal=c.normal_continuation
WHERE c.normal_continuation IS NOT NULL AND i.function_id IS NULL;
CREATE TABLE static_reach AS
WITH RECURSIVE reach(root,node) AS (
 SELECT id,id FROM functions
 UNION
 SELECT r.root,e.callee FROM reach r JOIN function_edges e ON r.node=e.caller WHERE e.certainty='static'
) SELECT * FROM reach;
CREATE TABLE possible_reach AS
WITH RECURSIVE reach(root,node) AS (
 SELECT id,id FROM functions
 UNION
 SELECT r.root,e.callee FROM reach r JOIN function_edges e ON r.node=e.caller
) SELECT * FROM reach;
SELECT CASE WHEN count(*)=0 THEN 'candidate superset PASS' ELSE error('candidate graph lost static paths') END
FROM (SELECT * FROM static_reach EXCEPT SELECT * FROM possible_reach);
CREATE VIEW global_risk AS
WITH fan AS (SELECT callee,count(DISTINCT caller) AS fan_in FROM function_edges WHERE certainty='static' GROUP BY callee),
impact AS (SELECT node,count(*) AS static_ancestors FROM static_reach GROUP BY node),
roots AS (SELECT node,count(*) AS command_roots FROM static_reach r JOIN functions f ON f.id=r.root
WHERE f.name IN ('main','run') AND f.lexical_parent IS NULL AND f.package LIKE '%/cmd/chat-exporter' GROUP BY node)
SELECT r.*,coalesce(fan_in,0) fan_in,static_ancestors,coalesce(command_roots,0) command_roots
FROM risk r LEFT JOIN fan ON r.id=fan.callee JOIN impact ON r.id=impact.node LEFT JOIN roots ON r.id=roots.node;
SELECT 'dynamic_candidates' kind,count(*) FROM dynamic
UNION ALL SELECT 'boundary_records',count(*) FROM boundary
UNION ALL SELECT 'matched_returns',count(*) FROM matched_returns
UNION ALL SELECT 'static_pairs',count(*) FROM static_reach
UNION ALL SELECT 'possible_pairs',count(*) FROM possible_reach;
SELECT name,path,line,round(crap,2) crap,fan_in,static_ancestors,command_roots FROM global_risk
WHERE crap IS NOT NULL ORDER BY command_roots DESC,crap DESC LIMIT 20;
CREATE TABLE source_coverage AS SELECT * FROM read_csv_auto('source_coverage.csv',header=true);
SELECT CASE WHEN count(*)=0 THEN 'all source function syntax represented PASS' ELSE error('unrepresented source function') END
FROM source_coverage WHERE ssa_count=0;
SELECT syntax_kind,ssa_count,count(*) FROM source_coverage GROUP BY 1,2 ORDER BY 1,2;
