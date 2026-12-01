CREATE TABLE arithmetic_witnesses AS SELECT * FROM read_csv_auto('arithmetic-witnesses/witnesses.csv',header=true,types={'raw':'HUGEINT'});
CREATE TABLE arithmetic_boundaries AS SELECT * FROM read_csv_auto('arithmetic-witnesses/boundaries.csv',header=true);
CREATE TABLE arithmetic_replay AS SELECT * FROM read_csv_auto('arithmetic-witnesses/replay.csv',header=true,types={'raw':'HUGEINT'});
CREATE VIEW replay_exact AS SELECT r.*,
 CASE r.op WHEN 'add' THEN lhs::HUGEINT+rhs::HUGEINT WHEN 'sub' THEN lhs::HUGEINT-rhs::HUGEINT WHEN 'mul' THEN lhs::HUGEINT*rhs::HUGEINT END AS expected_raw,
 -(1::HUGEINT << (r.bits-1)) AS mn,(1::HUGEINT << (r.bits-1))-1 AS mx
FROM arithmetic_replay r;
SELECT CASE WHEN count(*)=0 THEN 'witness exact arithmetic PASS' ELSE error('replay arithmetic mismatch') END
FROM replay_exact WHERE raw<>expected_raw OR expected_raw IS NULL OR overflow<>(raw<mn OR raw>mx)
 OR wrapped<>(((raw-mn)%(mx-mn+1))+(mx-mn+1))%(mx-mn+1)+mn;
SELECT CASE WHEN count(*)=0 THEN 'witness operand membership PASS' ELSE error('replay operand outside interval') END
FROM arithmetic_replay r LEFT JOIN field_flow_operations f USING(function,value)
WHERE f.function IS NULL OR f.bits<>r.bits OR f.op<>r.op OR r.lhs NOT BETWEEN f.lhs_lo AND f.lhs_hi OR r.rhs NOT BETWEEN f.rhs_lo AND f.rhs_hi;
SELECT CASE WHEN count(*)=0 THEN 'witness flagged site coverage PASS' ELSE error('flagged site mismatch') END
FROM ((SELECT function,value FROM field_flow_operations WHERE may_wrap EXCEPT SELECT function,value FROM arithmetic_witnesses)
 UNION ALL (SELECT function,value FROM arithmetic_witnesses EXCEPT SELECT function,value FROM field_flow_operations WHERE may_wrap));
SELECT CASE WHEN count(*)=0 THEN 'witness direction and wrap PASS' ELSE error('witness mismatch') END
FROM arithmetic_witnesses w WHERE NOT EXISTS(
 SELECT 1 FROM replay_exact r WHERE r.function=w.function AND r.value=w.value AND r.lhs=w.lhs AND r.rhs=w.rhs AND r.raw=w.raw AND r.wrapped=w.wrapped
 AND r.overflow AND r."case"='EXTREMAL_WITNESS' AND ((w.direction='OVERFLOW' AND r.raw>r.mx) OR (w.direction='UNDERFLOW' AND r.raw<r.mn)));
SELECT CASE WHEN count(*)=0 THEN 'adjacent boundary parity PASS' ELSE error('boundary mismatch') END
FROM arithmetic_boundaries b WHERE abs(b.safe::HUGEINT-b.unsafe::HUGEINT)<>1
 OR NOT EXISTS(SELECT 1 FROM arithmetic_replay r WHERE r.function=b.function AND r.value=b.value AND NOT r.overflow AND r."case"='ADJACENT_SAFE'
 AND (CASE WHEN b.fixed_side='rhs' THEN r.rhs=b.fixed AND r.lhs=b.safe ELSE r.lhs=b.fixed AND r.rhs=b.safe END))
 OR NOT EXISTS(SELECT 1 FROM arithmetic_replay r WHERE r.function=b.function AND r.value=b.value AND r.overflow AND r."case"='ADJACENT_UNSAFE'
 AND (CASE WHEN b.fixed_side='rhs' THEN r.rhs=b.fixed AND r.lhs=b.unsafe ELSE r.lhs=b.fixed AND r.rhs=b.unsafe END));
SELECT count(*) witnesses,count(DISTINCT (function,value)) sites FROM arithmetic_witnesses;
SELECT count(*) boundaries FROM arithmetic_boundaries;
SELECT "case",count(*) FROM arithmetic_replay GROUP BY 1 ORDER BY 1;
