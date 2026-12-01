CREATE TABLE error_results AS SELECT * FROM read_csv_auto('error_results.csv',header=true);
CREATE TABLE error_forwards AS SELECT * FROM read_csv_auto('error_forwards.csv',header=true);
SELECT CASE WHEN count(*)=0 THEN 'error slot identity PASS' ELSE error('duplicate error result') END
FROM (SELECT caller,block,ordinal,slot FROM error_results GROUP BY ALL HAVING count(*)<>1);
SELECT CASE WHEN count(*)=0 THEN 'forward endpoint PASS' ELSE error('invalid forward') END
FROM error_forwards f LEFT JOIN error_results r ON r.caller=f.caller AND r.block=f.block AND r.ordinal=f.ordinal AND r.slot=f.slot AND r.callee IS NOT DISTINCT FROM f.callee
WHERE r.caller IS NULL OR r.status<>'RETURNED';
-- Function/slot summaries for direct return forwarding. Context-insensitive
-- potential chains only; no branch feasibility or dynamic resolution.
CREATE VIEW error_forward_reach AS
WITH RECURSIVE flow(origin_function,origin_block,origin_ordinal,origin_slot,fn,slot) AS (
 SELECT caller,block,ordinal,slot,caller,return_slot FROM error_forwards
 UNION
 SELECT p.origin_function,p.origin_block,p.origin_ordinal,p.origin_slot,f.caller,f.return_slot
 FROM flow p JOIN error_forwards f ON f.callee=p.fn AND f.slot=p.slot
 JOIN error_results r ON r.caller=f.caller AND r.block=f.block AND r.ordinal=f.ordinal AND r.slot=f.slot AND r.callee=f.callee
 WHERE r.resolution='static_local'
) SELECT * FROM flow;
CREATE VIEW forwarded_error_discards AS
SELECT DISTINCT p.origin_function,p.origin_block,p.origin_ordinal,p.origin_slot,r.caller AS discard_function,r.line AS discard_line,r.callee,r.slot
FROM error_forward_reach p JOIN error_results r ON r.callee=p.fn AND r.slot=p.slot
WHERE r.resolution='static_local' AND r.status='UNUSED';
SELECT status,count(*) FROM error_results GROUP BY 1 ORDER BY 1;
SELECT count(*) AS direct_return_links FROM error_forwards;
SELECT count(*) AS summary_relations FROM error_forward_reach;
SELECT * FROM forwarded_error_discards ORDER BY ALL;
