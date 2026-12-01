import go

from CallExpr c, string pkg, string name
where
  (
    pkg = "io" and name = ["LimitReader", "ReadAll"] or
    pkg = "fmt" and name = ["Fprint", "Fprintf", "Fprintln"] or
    pkg = "context" and name = "WithTimeout" or
    pkg = "encoding/json" and name = "Unmarshal"
  ) and
  c.getTarget().hasQualifiedName(pkg, name)
select c.getLocation().getFile().getRelativePath() as path,
  c.getLocation().getStartLine() as line, c.getLocation().getStartColumn() as col,
  pkg + "." + name as callee
