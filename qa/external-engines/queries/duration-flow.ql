import go

predicate scale(MulExpr m) {
  exists(Name n |
    (n = m.getLeftOperand() or n = m.getRightOperand()) and
    n.getTarget().hasQualifiedName("time", "Second")
  )
}

from MulExpr m, string consumer, int consumerLine
where scale(m) and
  (
    exists(CallExpr c, string pkg, string name, int slot |
      (
        pkg = "context" and name = "WithTimeout" and slot = 1 or
        pkg = "github.com/icheer/brain-cli/internal/app" and name = "FetchModels" and slot = 2 or
        pkg = "github.com/icheer/brain-cli/internal/gateway" and name = "New" and slot = 2 or
        pkg = "github.com/icheer/brain-cli/internal/decide" and name = "New" and slot = 2 or
        pkg = "github.com/icheer/brain-cli/internal/draw" and name = "New" and slot = 3 or
        pkg = "time" and name = "Sleep" and slot = 0
      ) and c.getTarget().hasQualifiedName(pkg,name) and
      DataFlow::localFlow(DataFlow::exprNode(m),DataFlow::exprNode(c.getArgument(slot))) and
      consumer = pkg + "." + name and consumerLine = c.getLocation().getStartLine()
    )
    or
    exists(ReturnStmt r |
      DataFlow::localFlow(DataFlow::exprNode(m),DataFlow::exprNode(r.getExpr())) and
      consumer = "return" and consumerLine = r.getLocation().getStartLine()
    )
  )
select m.getLocation().getFile().getRelativePath() as path,
  m.getLocation().getStartLine() as line,
  consumer, consumerLine
