from .checker import Checker, Symbol, Node, INT, BOOL, ERROR, Var, Array, prune, from_annotation, show
from funny.project import parse_project


class ProjectChecker(Checker):
    def check_program(self, program):
        self.formulas = {}
        self.predicate = False
        for f in program.formulas:
            if f.name in self.formulas:
                self.error(f, f"duplicate formula {f.name}")
            self.formulas[f.name] = f
        infos = [self.declare_function(f) for f in program.functions]
        for f in program.formulas:
            self.scopes = [{}]
            self.decls = {}
            self.declaring = None
            self.phase = "formula"
            self.typed = []
            for p in f.params:
                if self.find(p.name):
                    self.error(p, f"duplicate parameter {p.name}")
                self.scopes[0][p.name] = self.bound(p, "param")
            self.condition(f.predicate, "formula")
            for node, t in self.typed:
                node.fields["type"] = show(t)
        for info in infos:
            f = info.node
            if len(f.returns) > 1 and any(p.type != "int" for p in f.returns):
                self.error(f, "multiple results must all be int")
            self.current = f
            super().check_function(info)
        self.diags.sort(key=lambda d: (d.line, d.col))

    def bound(self, p, kind):
        if not p.type:
            self.error(p, f"missing type for {p.name}")
        return Symbol(p.name, kind, from_annotation(p.type) if p.type else ERROR, p)

    def block(self, node):
        if node is self.current.body:
            for local in self.current.locals:
                self.var_decl(local)
        if node.kind == "Block":
            for stmt in node.stmts:
                self.statement(stmt)
        else:
            self.statement(node)

    def scoped(self, node):
        if node:
            self.statement(node)

    def local(self, name, at):
        sym = self.find(name)
        if sym is None:
            decl = Node("VarDecl", at, name=name, type=None, init=None)
            self.current.locals.append(decl)
            self.var_decl(decl)
            sym = self.find(name)
        if sym.kind == "param":
            self.error(at, f"read-only parameter '{name}'")
        at.fields.update(decl=sym.pos, ref=sym.kind)
        return sym

    def statement(self, s):
        if s.kind == "Assign":
            if s.fields.get("sugar"):
                sym = self.local(s.target, s)
                if isinstance(prune(sym.type), Var):
                    self.assign_to(sym, Array(INT), s)
            t = self.expr(s.value)
            if not s.fields.get("sugar"):
                sym = self.local(s.target, s)
            if t is BOOL:
                self.error(s, "cannot store a predicate")
            self.assign_to(sym, t, s)
        elif s.kind == "TupleAssign":
            self.call(s.call, True)
            info = self.functions.get(s.call.name)
            if info is None:
                return
            if len(s.targets) != len(info.results):
                self.error(s, "tuple size does not match result count")
            for target, result in zip(s.targets, info.results):
                self.assign_to(self.local(target.name, target), result.type, target)
        else:
            super().statement(s)

    def condition(self, e, where):
        previous = self.predicate
        self.predicate = where not in ("if", "while")
        super().condition(e, where)
        self.predicate = previous

    def _expr(self, n):
        if n.kind == "Quantifier":
            if not self.predicate:
                self.error(n, "quantifier outside predicate")
            p = n.param
            outer = self.find(p.name)
            if outer and outer.kind != "bound" and not (self.phase == "requires" and outer.kind == "result"):
                self.error(p, f"quantifier conflicts with {p.name}")
            self.scopes.append({p.name: self.bound(p, "bound")})
            self.condition(n.predicate, "quantifier")
            self.scopes.pop()
            return BOOL
        if n.kind == "Call" and self.predicate and n.name in self.formulas:
            params = self.formulas[n.name].params
            if len(params) != len(n.args):
                self.error(n, f"formula {n.name} expects {len(params)} arguments")
            for a, p in zip(n.args, params):
                if p.type:
                    self.need(self.expr(a), from_annotation(p.type), a, "formula argument type mismatch")
            return BOOL
        if n.kind == "Binary" and n.op in ("==", "!=", "->"):
            want = BOOL if n.op == "->" else INT
            for arg in (n.left, n.right):
                self.need(self.expr(arg), want, arg, f"{n.op} expects {want}")
            return BOOL
        return super()._expr(n)


def check_project(text):
    tree, diags = parse_project(text)
    if diags:
        return tree, diags, None
    checker = ProjectChecker()
    checker.check_program(tree)
    return tree, checker.diags, checker.summary
