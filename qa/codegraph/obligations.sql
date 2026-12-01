-- Bounded normal CFG obligations; no exceptional edges, ownership transfer or alias proof.
-- Success successor of a direct comparison of Client.Do's error tuple slot with nil.
CREATE VIEW http_success_branch AS
SELECT DISTINCT c.caller AS function_id,c.block request_block,c.ordinal request_ordinal,c.line,
 t.block branch_block,
 CAST(CASE WHEN ends_with(b.text,' != nil:error')
 THEN regexp_extract(t.text,'else ([0-9]+)$',1)
 ELSE regexp_extract(t.text,'goto ([0-9]+) else',1) END AS BIGINT) AS success_block
FROM calls c
JOIN defuse d ON d.function_id=c.caller AND d.def_block=c.block AND d.def_ordinal=c.ordinal
JOIN instructions x ON x.function_id=d.function_id AND x.block=d.use_block AND x.ordinal=d.use_ordinal
JOIN defuse a ON a.function_id=x.function_id AND a.def_block=x.block AND a.def_ordinal=x.ordinal
JOIN instructions b ON b.function_id=a.function_id AND b.block=a.use_block AND b.ordinal=a.use_ordinal
JOIN defuse e ON e.function_id=b.function_id AND e.def_block=b.block AND e.def_ordinal=b.ordinal
JOIN instructions t ON t.function_id=e.function_id AND t.block=e.use_block AND t.ordinal=e.use_ordinal
WHERE c.callee='(*net/http.Client).Do' AND x.kind='*ssa.Extract' AND ends_with(x.text,' #1')
 AND b.kind='*ssa.BinOp' AND (ends_with(b.text,' != nil:error') OR ends_with(b.text,' == nil:error'))
 AND t.kind='*ssa.If' AND regexp_matches(t.text,'goto [0-9]+ else [0-9]+$')
 AND c.block=x.block AND c.block=b.block AND c.block=t.block
 AND c.ordinal<x.ordinal AND x.ordinal<b.ordinal AND b.ordinal<t.ordinal;
CREATE VIEW obligation_instruction_edges AS
SELECT function_id,block AS src_block,ordinal AS src_ordinal,block AS dst_block,ordinal+1 AS dst_ordinal
FROM instructions i WHERE EXISTS (
 SELECT 1 FROM instructions j WHERE j.function_id=i.function_id AND j.block=i.block AND j.ordinal=i.ordinal+1
)
UNION ALL
SELECT c.function_id,c.src,max(i.ordinal),c.dst,0
FROM cfg c JOIN instructions i ON i.function_id=c.function_id AND i.block=c.src GROUP BY c.function_id,c.src,c.dst;
-- Traverse with obligation pending, stopping at matching close registration/execution.
CREATE VIEW http_pending_paths AS
WITH RECURSIVE pending(function_id,request_block,request_ordinal,block,ordinal) AS (
 SELECT function_id,request_block,request_ordinal,success_block,0 FROM http_success_branch
 UNION
 SELECT p.function_id,p.request_block,p.request_ordinal,e.dst_block,e.dst_ordinal
 FROM pending p JOIN obligation_instruction_edges e ON e.function_id=p.function_id AND e.src_block=p.block AND e.src_ordinal=p.ordinal
 WHERE NOT EXISTS (SELECT 1 FROM sonar_http_close_evidence c WHERE c.function_id=p.function_id
  AND c.request_block=p.request_block AND c.request_ordinal=p.request_ordinal AND c.close_block=p.block AND c.close_ordinal=p.ordinal)
 AND NOT (p.block=p.request_block AND p.ordinal=p.request_ordinal)
)
SELECT * FROM pending;
CREATE VIEW http_close_obligations AS
SELECT c.caller AS function_id,c.block,c.ordinal,c.line,
 CASE WHEN count(DISTINCT b.success_block)<>1 THEN 'UNKNOWN_SUCCESS_BRANCH'
 WHEN count(*) FILTER(WHERE i.kind IN ('*ssa.Return','*ssa.Panic') OR (p.block=c.block AND p.ordinal=c.ordinal))>0 THEN 'REVIEW_BYPASS'
 ELSE 'NO_BYPASS_IN_CFG' END AS status
FROM calls c
LEFT JOIN http_success_branch b ON b.function_id=c.caller AND b.request_block=c.block AND b.request_ordinal=c.ordinal
LEFT JOIN http_pending_paths p ON p.function_id=c.caller AND p.request_block=c.block AND p.request_ordinal=c.ordinal
LEFT JOIN instructions i ON i.function_id=p.function_id AND i.block=p.block AND i.ordinal=p.ordinal
WHERE c.callee='(*net/http.Client).Do' GROUP BY ALL;
CREATE VIEW unused_read_error AS
SELECT DISTINCT c.caller AS function_id,c.block,c.ordinal,c.line
FROM calls c JOIN defuse d ON d.function_id=c.caller AND d.def_block=c.block AND d.def_ordinal=c.ordinal
JOIN instructions x ON x.function_id=d.function_id AND x.block=d.use_block AND x.ordinal=d.use_ordinal
WHERE c.callee='io.ReadAll' AND x.kind='*ssa.Extract' AND ends_with(x.text,' #1')
 AND NOT EXISTS (SELECT 1 FROM defuse e WHERE e.function_id=x.function_id AND e.def_block=x.block AND e.def_ordinal=x.ordinal);
SELECT * FROM http_close_obligations ORDER BY function_id,block,ordinal;
SELECT * FROM unused_read_error ORDER BY function_id,block,ordinal;
