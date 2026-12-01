-- Exact mathematical endpoints use HUGEINT: two signed int64 operands
-- never overflow signed 128-bit for the supported operations.
CREATE TABLE interval_operations AS SELECT * FROM read_csv_auto('intervals/operations.csv',header=true);
CREATE TABLE interval_sinks AS SELECT * FROM read_csv_auto('intervals/sinks.csv',header=true);
CREATE MACRO signed_interval_math(tbl) AS TABLE
WITH raw AS (
 SELECT *, -(1::HUGEINT << (bits-1)) AS mn,(1::HUGEINT << (bits-1))-1 AS mx,
 CASE op WHEN 'add' THEN lhs_lo::HUGEINT+rhs_lo::HUGEINT
 WHEN 'sub' THEN lhs_lo::HUGEINT-rhs_hi::HUGEINT
 WHEN 'mul' THEN least(lhs_lo::HUGEINT*rhs_lo::HUGEINT,lhs_lo::HUGEINT*rhs_hi::HUGEINT,lhs_hi::HUGEINT*rhs_lo::HUGEINT,lhs_hi::HUGEINT*rhs_hi::HUGEINT) END AS raw_lo,
 CASE op WHEN 'add' THEN lhs_hi::HUGEINT+rhs_hi::HUGEINT
 WHEN 'sub' THEN lhs_hi::HUGEINT-rhs_lo::HUGEINT
 WHEN 'mul' THEN greatest(lhs_lo::HUGEINT*rhs_lo::HUGEINT,lhs_lo::HUGEINT*rhs_hi::HUGEINT,lhs_hi::HUGEINT*rhs_lo::HUGEINT,lhs_hi::HUGEINT*rhs_hi::HUGEINT) END AS raw_hi
 FROM query_table(tbl)
), rem AS (
 SELECT *,mx-mn+1 AS width,
 (((raw_lo-mn) % (mx-mn+1))+(mx-mn+1)) % (mx-mn+1) AS rlo,
 (((raw_hi-mn) % (mx-mn+1))+(mx-mn+1)) % (mx-mn+1) AS rhi FROM raw
)
SELECT *,raw_lo<mn OR raw_hi>mx AS expected_wrap,
 CASE WHEN raw_hi-raw_lo >= width-rlo THEN mn ELSE mn+rlo END AS expected_lo,
 CASE WHEN raw_hi-raw_lo >= width-rlo THEN mx ELSE mn+rhi END AS expected_hi
FROM rem;
CREATE VIEW interval_math AS SELECT * FROM signed_interval_math('interval_operations');
SELECT CASE WHEN count(*)=0 THEN 'integer interval arithmetic parity PASS' ELSE error('integer arithmetic mismatch') END
FROM interval_math WHERE expected_wrap<>may_wrap OR expected_lo<>lo OR expected_hi<>hi OR raw_lo IS NULL;
SELECT CASE WHEN count(*)=0 THEN 'numeric operation endpoint PASS' ELSE error('missing numeric operation') END
FROM interval_operations a LEFT JOIN instructions i ON a.function=i.function_id AND a.block=i.block AND a.ordinal=i.ordinal WHERE i.function_id IS NULL OR i.kind<>'*ssa.BinOp';
SELECT CASE WHEN count(*)=0 THEN 'numeric sink endpoint PASS' ELSE error('missing numeric sink') END
FROM interval_sinks s LEFT JOIN calls c ON s.function=c.caller AND s.block=c.block AND s.ordinal=c.ordinal AND s.callee=c.callee WHERE c.caller IS NULL;
SELECT count(*) operations,count(*) FILTER(WHERE may_wrap) possible_wrap FROM interval_operations;
SELECT function,line,callee,lo,hi,acyclic FROM interval_sinks WHERE callee IN ('io.LimitReader','context.WithTimeout') ORDER BY function,line;
SELECT function,line,lhs_lo,lhs_hi,rhs_lo,rhs_hi,may_wrap FROM interval_operations WHERE type='time.Duration' AND op='mul' ORDER BY function,line;
