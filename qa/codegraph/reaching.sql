CREATE TABLE memory_events AS SELECT * FROM read_csv_auto('memory_events.csv',header=true);
CREATE TABLE reaching_definitions AS SELECT * FROM read_csv_auto('reaching/definitions.csv',header=true);
CREATE TABLE reaching_edges AS SELECT * FROM read_csv_auto('reaching/edges.csv',header=true,all_varchar=true);
SELECT CASE WHEN count(*)=0 THEN 'memory events identity PASS' ELSE error('duplicate memory coordinate') END
FROM (SELECT function_id,block,ordinal FROM memory_events GROUP BY ALL HAVING count(*)<>1);
SELECT CASE WHEN count(*)=0 THEN 'memory event endpoints PASS' ELSE error('invalid memory event') END
FROM memory_events m
LEFT JOIN instructions i USING(function_id,block,ordinal)
LEFT JOIN provenance_nodes a ON a.id=m.cell AND a.function_id=m.function_id
LEFT JOIN provenance_nodes v ON v.id=m.value AND v.function_id=m.function_id
WHERE a.id IS NULL OR i.function_id IS NULL OR m.kind NOT IN ('alloc','store','load')
 OR (m.kind='alloc' AND (i.kind<>'*ssa.Alloc' OR m.value IS NOT NULL))
 OR (m.kind='store' AND (i.kind<>'*ssa.Store' OR v.id IS NULL))
 OR (m.kind='load' AND (i.kind<>'*ssa.UnOp' OR v.id IS NULL));
-- Independently walk forward from each reachable definition. Kill it when a
-- new allocation or store of the SAME cell is encountered.
CREATE VIEW memory_reachable_blocks AS
WITH RECURSIVE reach(function_id,block) AS (
 SELECT function_id,block FROM blocks WHERE block=0
 UNION SELECT r.function_id,c.dst FROM reach r JOIN cfg c ON c.function_id=r.function_id AND c.src=r.block
) SELECT * FROM reach;
CREATE VIEW memory_pending_definitions AS
WITH RECURSIVE walk(function_id,cell,def_block,def_ordinal,def_kind,block,ordinal) AS (
 SELECT m.function_id,m.cell,m.block,m.ordinal,m.kind,e.dst_block,e.dst_ordinal
 FROM memory_events m JOIN memory_reachable_blocks r USING(function_id,block)
 JOIN obligation_instruction_edges e ON e.function_id=m.function_id AND e.src_block=m.block AND e.src_ordinal=m.ordinal
 WHERE m.kind IN ('alloc','store')
 UNION
 SELECT w.function_id,w.cell,w.def_block,w.def_ordinal,w.def_kind,e.dst_block,e.dst_ordinal
 FROM walk w JOIN obligation_instruction_edges e ON e.function_id=w.function_id AND e.src_block=w.block AND e.src_ordinal=w.ordinal
 WHERE NOT EXISTS (SELECT 1 FROM memory_events m WHERE m.function_id=w.function_id AND m.cell=w.cell AND m.block=w.block AND m.ordinal=w.ordinal AND m.kind IN ('alloc','store'))
) SELECT * FROM walk;
CREATE VIEW relational_reaching_definitions AS
SELECT DISTINCT w.function_id,w.cell,w.def_block,w.def_ordinal,w.def_kind,m.block AS load_block,m.ordinal AS load_ordinal
FROM memory_pending_definitions w JOIN memory_events m USING(function_id,cell,block,ordinal) WHERE m.kind='load';
SELECT CASE WHEN count(*)=0 THEN 'reaching definitions parity PASS' ELSE error('definition mismatch') END
FROM ((SELECT * FROM relational_reaching_definitions EXCEPT SELECT * FROM reaching_definitions)
 UNION ALL (SELECT * FROM reaching_definitions EXCEPT SELECT * FROM relational_reaching_definitions));
CREATE VIEW relational_reaching_edges AS
SELECT DISTINCT d.value AS src,l.value AS dst,'reaching_store_load' AS kind,NULL::VARCHAR AS callsite
FROM reaching_definitions r JOIN memory_events d ON d.function_id=r.function_id AND d.cell=r.cell AND d.block=r.def_block AND d.ordinal=r.def_ordinal
JOIN memory_events l ON l.function_id=r.function_id AND l.cell=r.cell AND l.block=r.load_block AND l.ordinal=r.load_ordinal
WHERE r.def_kind='store';
SELECT CASE WHEN count(*)=0 THEN 'reaching value edge parity PASS' ELSE error('value edge mismatch') END
FROM ((SELECT * FROM relational_reaching_edges EXCEPT SELECT * FROM reaching_edges)
 UNION ALL (SELECT * FROM reaching_edges EXCEPT SELECT * FROM relational_reaching_edges));
CREATE VIEW memory_load_audit AS
SELECT m.function_id,m.cell,m.block,m.ordinal,b.comment,
 CASE WHEN count(q.block)=0 THEN 'UNKNOWN_NON_NORMAL_ENTRY'
 WHEN count(r.def_ordinal)=0 THEN 'UNKNOWN_NO_DEFINITION'
 ELSE 'DEFINITION_EVIDENCE' END AS status,
 count(r.def_ordinal) AS definitions
FROM memory_events m JOIN blocks b USING(function_id,block)
LEFT JOIN memory_reachable_blocks q USING(function_id,block)
LEFT JOIN reaching_definitions r ON r.function_id=m.function_id AND r.cell=m.cell AND r.load_block=m.block AND r.load_ordinal=m.ordinal
WHERE m.kind='load' GROUP BY m.function_id,m.cell,m.block,m.ordinal,b.comment;
SELECT status,count(*) FROM memory_load_audit GROUP BY 1 ORDER BY 1;
SELECT count(*) AS additional_value_edges FROM (
 SELECT src,dst FROM reaching_edges EXCEPT SELECT src,dst FROM provenance_edges WHERE kind='local_store_load');
SELECT function_id,def_block,def_ordinal,load_block,load_ordinal FROM reaching_definitions WHERE def_block<>load_block ORDER BY ALL;
