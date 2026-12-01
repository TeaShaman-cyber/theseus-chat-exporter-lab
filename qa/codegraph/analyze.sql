-- Run from the generated evidence directory. DuckDB v1.5.5.
CREATE TABLE functions AS SELECT * FROM read_csv_auto('functions.csv',header=true);
CREATE TABLE blocks AS SELECT * FROM read_csv_auto('blocks.csv',header=true);
CREATE TABLE cfg AS SELECT * FROM read_csv_auto('cfg.csv',header=true);
CREATE TABLE instructions AS SELECT * FROM read_csv_auto('instructions.csv',header=true);
CREATE TABLE calls AS SELECT * FROM read_csv_auto('calls.csv',header=true);
CREATE TABLE defuse AS SELECT * FROM read_csv_auto('defuse.csv',header=true);
CREATE TABLE crap AS SELECT * FROM read_csv_auto('crap.csv',header=true);

-- Fail closed on ambiguous source identity and graph endpoint integrity.
SELECT CASE WHEN count(*)=count(DISTINCT id) THEN 'unique functions PASS' ELSE error('duplicate function ID') END FROM functions;
SELECT CASE WHEN count(*)=0 THEN 'call endpoints PASS' ELSE error('missing static local target') END
FROM calls c LEFT JOIN functions f ON c.callee=f.id WHERE c.resolution='static_local' AND f.id IS NULL;
SELECT CASE WHEN count(*)=0 THEN 'CFG endpoints PASS' ELSE error('missing CFG block') END
FROM cfg e LEFT JOIN blocks a ON a.function_id=e.function_id AND a.block=e.src
LEFT JOIN blocks b ON b.function_id=e.function_id AND b.block=e.dst WHERE a.function_id IS NULL OR b.function_id IS NULL;
SELECT CASE WHEN count(*)=0 THEN 'def-use endpoints PASS' ELSE error('missing SSA instruction') END
FROM defuse d LEFT JOIN instructions a ON a.function_id=d.function_id AND a.block=d.def_block AND a.ordinal=d.def_ordinal
LEFT JOIN instructions b ON b.function_id=d.function_id AND b.block=d.use_block AND b.ordinal=d.use_ordinal
WHERE a.function_id IS NULL OR b.function_id IS NULL;
SELECT CASE WHEN count(*)=0 THEN 'metric keys PASS' ELSE error('ambiguous function metric key') END
FROM (SELECT c.path,c.line FROM crap c LEFT JOIN functions f USING(path,line) GROUP BY c.path,c.line HAVING count(f.id)<>1);
CREATE VIEW risk AS SELECT f.*,c.complexity,c.statement_coverage,c.crap FROM functions f LEFT JOIN crap c USING(path,line);
SELECT 'functions' AS kind,count(*) FROM functions UNION ALL SELECT 'blocks',count(*) FROM blocks UNION ALL SELECT 'cfg',count(*) FROM cfg UNION ALL SELECT 'instructions',count(*) FROM instructions UNION ALL SELECT 'calls',count(*) FROM calls UNION ALL SELECT 'defuse',count(*) FROM defuse;
SELECT resolution,count(*) FROM calls GROUP BY 1 ORDER BY 2 DESC;
SELECT count(*) FILTER(WHERE crap IS NOT NULL) AS measured, count(*) FILTER(WHERE crap IS NULL) AS unmeasured FROM risk;
SELECT name,path,line,complexity,round(statement_coverage*100,1) coverage_pct,round(crap,2) crap FROM risk ORDER BY crap DESC NULLS LAST LIMIT 15;
-- Direct static fan-in and root reachability are structural hints, not execution proof.
SELECT r.name,r.path,r.line,round(r.crap,2) crap,r.statement_coverage,count(DISTINCT c.caller) callers
FROM risk r LEFT JOIN calls c ON r.id=c.callee AND c.resolution='static_local'
WHERE r.statement_coverage<0.7 GROUP BY ALL ORDER BY callers DESC,crap DESC LIMIT 25;
WITH RECURSIVE reach(root,node) AS (
 SELECT id,id FROM functions WHERE package LIKE '%/cmd/chat-exporter' AND name IN ('main','run') AND lexical_parent IS NULL
 UNION
 SELECT r.root,c.callee FROM reach r JOIN calls c ON r.node=c.caller WHERE c.resolution='static_local'
)
SELECT f.path,f.name,round(f.crap,2) crap,f.statement_coverage,list(DISTINCT regexp_extract(r.root,'[^.]+$') ORDER BY regexp_extract(r.root,'[^.]+$')) roots,count(DISTINCT r.root) root_count
FROM reach r JOIN risk f ON r.node=f.id WHERE f.statement_coverage<0.7 GROUP BY ALL ORDER BY root_count DESC,crap DESC LIMIT 25;
