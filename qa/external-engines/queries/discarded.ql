import go

predicate selected(CallExpr c, string pkg, string name) {
  (
    pkg = "io" and name = "ReadAll" or
    pkg = "fmt" and name = ["Fprint", "Fprintf", "Fprintln"]
  ) and c.getTarget().hasQualifiedName(pkg, name)
}

from CallExpr c, string pkg, string name
where selected(c,pkg,name) and
  (
    exists(ExprStmt s | s.getExpr() = c) or
    exists(Assignment a |
      a.getNumRhs() = 1 and a.getRhs() = c and
      a.getNumLhs() = 2 and a.getLhs(1) instanceof BlankIdent
    )
  )
select c.getLocation().getFile().getRelativePath() as path,
  c.getLocation().getStartLine() as line, c.getLocation().getStartColumn() as col,
  pkg + "." + name as callee
