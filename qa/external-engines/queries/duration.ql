import go

from MulExpr m, Name n
where
  (n = m.getLeftOperand() or n = m.getRightOperand()) and
  n.getTarget().hasQualifiedName("time", "Second")
select m.getLocation().getFile().getRelativePath() as path,
  m.getLocation().getStartLine() as line, m.getLocation().getStartColumn() as col
