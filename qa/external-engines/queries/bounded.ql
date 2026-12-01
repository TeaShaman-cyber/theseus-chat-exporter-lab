import go

from CallExpr limiter, CallExpr reader
where
  limiter.getTarget().hasQualifiedName("io", "LimitReader") and
  reader.getTarget().hasQualifiedName("io", "ReadAll") and
  DataFlow::localFlow(DataFlow::exprNode(limiter), DataFlow::exprNode(reader.getArgument(0)))
select reader.getLocation().getFile().getRelativePath() as path,
  reader.getLocation().getStartLine() as line,
  limiter.getLocation().getStartLine() as limiterLine
