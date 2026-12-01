CREATE TABLE limit_arithmetic AS SELECT * FROM read_csv_auto('limit_arithmetic.csv',header=true,all_varchar=false);
SELECT CASE WHEN count(*)=0 THEN 'typed limit identity PASS' ELSE error('limit coordinate mismatch') END
FROM ((SELECT caller,block,ordinal FROM limit_arithmetic EXCEPT SELECT caller,block,ordinal FROM calls WHERE callee='io.LimitReader')
UNION ALL (SELECT caller,block,ordinal FROM calls WHERE callee='io.LimitReader' EXCEPT SELECT caller,block,ordinal FROM limit_arithmetic));
SELECT CASE WHEN count(*)=0 THEN 'limit rows unique PASS' ELSE error('duplicate limit row') END
FROM (SELECT caller,block,ordinal FROM limit_arithmetic GROUP BY ALL HAVING count(*)<>1);
SELECT a.caller,a.line,a.kind,a.detail,b.read_site FROM limit_arithmetic a
LEFT JOIN bounded_reads b ON b.limiter_site=a.caller||'|i:'||a.block||':'||a.ordinal ORDER BY a.caller,a.block,a.ordinal;
SELECT kind,count(*) FROM limit_arithmetic GROUP BY 1 ORDER BY 1;
