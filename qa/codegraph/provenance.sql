CREATE TABLE provenance_nodes AS SELECT * FROM read_csv_auto('provenance_nodes.csv',header=true);
CREATE TABLE provenance_edges AS SELECT * FROM read_csv_auto('provenance_edges.csv',header=true);
CREATE TABLE provenance_operands AS SELECT * FROM read_csv_auto('provenance_operands.csv',header=true);
SELECT CASE WHEN count(*)=0 THEN 'provenance endpoint PASS' ELSE error('missing provenance endpoint') END
FROM provenance_edges e LEFT JOIN provenance_nodes a ON a.id=e.src LEFT JOIN provenance_nodes b ON b.id=e.dst WHERE a.id IS NULL OR b.id IS NULL;
SELECT CASE WHEN count(*)=0 THEN 'provenance identity PASS' ELSE error('duplicate provenance node') END
FROM (SELECT id FROM provenance_nodes GROUP BY id HAVING count(*)<>1);
SELECT CASE WHEN count(*)=0 THEN 'operand origin PASS' ELSE error('missing operand origin') END
FROM provenance_operands o LEFT JOIN provenance_nodes n ON n.id=o.value WHERE n.id IS NULL;
CREATE VIEW bounded_reads AS
SELECT a.caller,a.block,a.ordinal,a.line,o.site AS read_site,o.value AS limiter_site,
 o.site||':s:0' AS data_slot,o.site||':s:1' AS error_slot
FROM calls a JOIN provenance_operands o ON o.site=a.caller||'|i:'||a.block||':'||a.ordinal AND o.slot=0
JOIN calls b ON o.value=b.caller||'|i:'||b.block||':'||b.ordinal
WHERE a.callee='io.ReadAll' AND b.callee='io.LimitReader';
-- No unmatched returns: this query stays in the function containing ReadAll.
-- It reports explicit value dependencies, not all semantic dependencies.
CREATE VIEW bounded_read_local_flow AS
WITH RECURSIVE reach(read_site,node) AS (
 SELECT read_site,data_slot FROM bounded_reads
 UNION
 SELECT r.read_site,e.dst FROM reach r JOIN provenance_edges e ON e.src=r.node
 WHERE e.kind NOT IN ('call_argument','call_return','capture')
) SELECT * FROM reach;
CREATE VIEW bounded_read_audit AS
SELECT b.*, EXISTS (
 SELECT 1 FROM bounded_read_local_flow r JOIN provenance_nodes n ON n.id=r.node
 WHERE r.read_site=b.read_site AND n.kind='return_slot') AS direct_return_flow,
 EXISTS (
 SELECT 1 FROM bounded_read_local_flow r JOIN provenance_operands o ON o.value=r.node
 JOIN calls c ON o.site=c.caller||'|i:'||c.block||':'||c.ordinal
 WHERE r.read_site=b.read_site AND c.resolution='builtin' AND c.callee='len') AS len_use,
 EXISTS (
 SELECT 1 FROM bounded_read_local_flow r JOIN provenance_operands o ON o.value=r.node
 JOIN calls c ON o.site=c.caller||'|i:'||c.block||':'||c.ordinal
 WHERE r.read_site=b.read_site AND c.callee='encoding/json.Unmarshal' AND o.slot=0) AS json_consumer
FROM bounded_reads b;
SELECT kind,count(*) FROM provenance_edges GROUP BY 1 ORDER BY 1;
SELECT caller,line,direct_return_flow,len_use,json_consumer FROM bounded_read_audit ORDER BY caller,line;
