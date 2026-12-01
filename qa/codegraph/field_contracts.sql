CREATE TABLE field_projection AS SELECT * FROM read_json_auto('field_projection.jsonl',format='newline_delimited',sample_size=-1);
CREATE VIEW field_inventory AS SELECT function,r.id AS root,r.type,r.scope,p.index,p.name,p.bits
FROM field_projection,unnest(roots) t(r),unnest(r.fields) u(p);
CREATE VIEW field_events AS SELECT function,e.* FROM field_projection,unnest(events) t(e);
CREATE VIEW field_edges AS SELECT function,e.* FROM field_projection,unnest(edges) t(e);
CREATE VIEW field_returns AS SELECT function,r.* FROM field_projection,unnest(returns) t(r);
CREATE TABLE field_contracts AS SELECT * FROM read_csv_auto('fields/contracts.csv',header=true);
CREATE TABLE field_loads AS SELECT * FROM read_csv_auto('fields/loads.csv',header=true);
CREATE TABLE field_flow_operations AS SELECT * FROM read_csv_auto('interval-field-flow/operations.csv',header=true);
CREATE TABLE field_flow_sinks AS SELECT * FROM read_csv_auto('interval-field-flow/sinks.csv',header=true);
SELECT CASE WHEN count(*)=0 THEN 'field inventory identity PASS' ELSE error('field identity mismatch') END
FROM (SELECT function,root,index FROM field_inventory GROUP BY ALL HAVING count(*)<>1);
SELECT CASE WHEN count(*)=0 THEN 'field event endpoints PASS' ELSE error('field event coordinate mismatch') END
FROM field_events e LEFT JOIN instructions i ON i.function_id=e.function AND i.block=e.block AND i.ordinal=e.ordinal
WHERE i.function_id IS NULL OR NOT EXISTS(SELECT 1 FROM field_inventory f WHERE f.function=e.function AND f.root=e.root AND (e.field=-1 OR f.index=e.field));
SELECT CASE WHEN count(*)=0 THEN 'field edge endpoints PASS' ELSE error('field CFG edge mismatch') END
FROM field_edges e LEFT JOIN cfg c ON c.function_id=e.function AND c.src=e."from" AND c.dst=e."to" WHERE c.function_id IS NULL;
SELECT CASE WHEN count(*)=0 THEN 'field load identity PASS' ELSE error('field load mismatch') END
FROM field_loads l LEFT JOIN field_events e ON e.function=l.function AND e.root=l.root AND e.field=l.index AND e.block=l.block AND e.ordinal=l.ordinal AND e.kind='load' AND e.value=l.value
LEFT JOIN field_inventory f ON f.function=l.function AND f.root=l.root AND f.index=l.index
WHERE e.function IS NULL OR f.function IS NULL OR l.field<>f.name OR l.bits<>f.bits OR l.scope<>f.scope OR l.lo>l.hi OR (l.status='NARROW' AND f.scope='OPAQUE_ESCAPE');
SELECT CASE WHEN count(*)=0 THEN 'field return contract identity PASS' ELSE error('field return mismatch') END
FROM field_contracts c WHERE NOT EXISTS(
 SELECT 1 FROM field_returns r JOIN field_inventory f ON f.function=r.function AND f.root=r.root
 WHERE r.function=c.function AND r.slot=c.slot AND r.status<>'NONNIL' AND f.index=c.index AND f.name=c.field AND f.bits=c.bits AND f.type=c.type);
SELECT CASE WHEN count(*)=0 THEN 'field arithmetic parity PASS' ELSE error('field arithmetic mismatch') END
FROM signed_interval_math('field_flow_operations') WHERE expected_wrap<>may_wrap OR expected_lo<>lo OR expected_hi<>hi OR raw_lo IS NULL;
SELECT CASE WHEN count(*)=0 THEN 'field operation identity PASS' ELSE error('field operation scope changed') END
FROM ((SELECT function,value FROM flow_operations EXCEPT SELECT function,value FROM field_flow_operations)
 UNION ALL (SELECT function,value FROM field_flow_operations EXCEPT SELECT function,value FROM flow_operations));
SELECT CASE WHEN count(*)=0 THEN 'field sink identity PASS' ELSE error('field sink scope changed') END
FROM ((SELECT function,block,ordinal,slot FROM flow_sinks EXCEPT SELECT function,block,ordinal,slot FROM field_flow_sinks)
 UNION ALL (SELECT function,block,ordinal,slot FROM field_flow_sinks EXCEPT SELECT function,block,ordinal,slot FROM flow_sinks));
SELECT function,field,lo,hi,possible_success_returns FROM field_contracts ORDER BY function,index;
SELECT scope,status,count(*) FROM field_loads GROUP BY ALL ORDER BY ALL;
SELECT f.function,f.line,f.op,b.lhs_lo AS old_lhs_lo,f.lhs_lo AS new_lhs_lo,b.lhs_hi AS old_lhs_hi,f.lhs_hi AS new_lhs_hi,f.may_wrap FROM field_flow_operations f JOIN flow_operations b USING(function,value)
WHERE f.lhs_lo<>b.lhs_lo OR f.lhs_hi<>b.lhs_hi OR f.rhs_lo<>b.rhs_lo OR f.rhs_hi<>b.rhs_hi OR f.may_wrap<>b.may_wrap ORDER BY f.function,f.line;
