CREATE TABLE flow_operations AS SELECT * FROM read_csv_auto('interval-flow/operations.csv',header=true);
CREATE TABLE flow_sinks AS SELECT * FROM read_csv_auto('interval-flow/sinks.csv',header=true);
CREATE TABLE flow_loads AS SELECT * FROM read_csv_auto('interval-flow/loads.csv',header=true);
CREATE TABLE flow_call_results AS SELECT * FROM read_csv_auto('interval-flow/call_results.csv',header=true);
CREATE VIEW flow_math AS SELECT * FROM signed_interval_math('flow_operations');
SELECT CASE WHEN count(*)=0 THEN 'flow arithmetic parity PASS' ELSE error('flow arithmetic mismatch') END
FROM flow_math WHERE expected_wrap<>may_wrap OR expected_lo<>lo OR expected_hi<>hi OR raw_lo IS NULL;
SELECT CASE WHEN count(*)=0 THEN 'flow operation identity PASS' ELSE error('flow operation endpoint mismatch') END
FROM ((SELECT function,value FROM interval_operations EXCEPT SELECT function,value FROM flow_operations)
 UNION ALL (SELECT function,value FROM flow_operations EXCEPT SELECT function,value FROM interval_operations));
SELECT CASE WHEN count(*)=0 THEN 'flow sink identity PASS' ELSE error('flow sink endpoint mismatch') END
FROM ((SELECT function,block,ordinal,slot FROM interval_sinks EXCEPT SELECT function,block,ordinal,slot FROM flow_sinks)
 UNION ALL (SELECT function,block,ordinal,slot FROM flow_sinks EXCEPT SELECT function,block,ordinal,slot FROM interval_sinks));
SELECT CASE WHEN count(*)=0 THEN 'flow memory RD parity PASS' ELSE error('flow memory RD mismatch') END
FROM flow_loads f LEFT JOIN memory_load_audit r
ON r.function_id=f.function AND r.cell=f.function||'|'||f.cell AND r.block=f.block AND r.ordinal=f.ordinal
WHERE r.function_id IS NULL OR r.definitions<>f.definitions OR (f.status='RD_LINKED' AND r.definitions=0);
SELECT CASE WHEN count(*)=0 THEN 'flow static call identity PASS' ELSE error('flow call mismatch') END
FROM flow_call_results f LEFT JOIN calls c ON c.caller=f.function AND c.block=f.block AND c.ordinal=f.ordinal
WHERE c.caller IS NULL OR c.callee<>f.callee OR c.resolution<>'static_local';
CREATE VIEW interval_refinement AS
SELECT b.function,b.value,b.line,b.op,b.may_wrap AS baseline_wrap,f.may_wrap AS refined_wrap,
 b.lhs_lo AS old_lhs_lo,b.lhs_hi AS old_lhs_hi,f.lhs_lo,f.lhs_hi,
 b.rhs_lo AS old_rhs_lo,b.rhs_hi AS old_rhs_hi,f.rhs_lo,f.rhs_hi
FROM interval_operations b JOIN flow_operations f USING(function,value);
SELECT baseline_wrap,refined_wrap,count(*) FROM interval_refinement GROUP BY ALL ORDER BY ALL;
SELECT function,line,op,lhs_lo,lhs_hi,rhs_lo,rhs_hi FROM interval_refinement WHERE baseline_wrap AND NOT refined_wrap ORDER BY function,line;
SELECT b.function,b.line,b.callee,b.lo AS baseline_lo,b.hi AS baseline_hi,f.lo AS refined_lo,f.hi AS refined_hi
FROM interval_sinks b JOIN flow_sinks f USING(function,block,ordinal,slot)
WHERE b.lo<>f.lo OR b.hi<>f.hi ORDER BY b.function,b.line;
SELECT status,count(*) FROM flow_loads GROUP BY 1 ORDER BY 1;
SELECT status,count(*) FROM flow_call_results GROUP BY 1 ORDER BY 1;
