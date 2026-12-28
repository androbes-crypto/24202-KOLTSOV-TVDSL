from functools import lru_cache

from .lexer import ROOT, Diagnostic, Token, DFALexer, funnylex, lex
from .parser import Node, Parser


@lru_cache(maxsize=1)
def scanner():
    spec = ROOT / "project.spec"
    folder = ROOT / "build" / "project"
    table = folder / "dfa.json"
    if not table.exists() or spec.stat().st_mtime > table.stat().st_mtime:
        funnylex.build.write_all(funnylex.build.build(str(spec)), str(folder))
    return DFALexer.from_file(str(table))


def tokenize(text):
    clean = []
    for line in text.split("\n"):
        code = line.partition("//")[0]
        clean.append(code.ljust(len(line)))
    source = "\n".join(clean)
    offsets = []
    chars = []
    for i, c in enumerate(source):
        part = "->" if c == "→" else c
        chars.append(part)
        offsets.extend([i] * len(part))
    offsets.append(len(text))
    expanded = "".join(chars)
    tokens, errors = lex(expanded, scanner())
    starts = [0] + [i + 1 for i, c in enumerate(source) if c == "\n"]
    wide = [0] + [i + 1 for i, c in enumerate(expanded) if c == "\n"]
    diags = [Diagnostic(d.line, offsets[wide[d.line-1]+d.col-1] - starts[d.line-1]+1, d.message)
             for d in errors]
    result = []
    for t in tokens:
        pos = offsets[t.offset]
        col = pos - starts[t.line - 1] + 1
        word = text[pos:offsets[t.offset + len(t.lexeme)]]
        if word.startswith("_") or word in ("&&", "||", "!"):
            diags.append(Diagnostic(t.line, col, f"invalid token {word!r}"))
        if t.kind == "INT" and (len(word) > 10 or int(word) > 2147483648):
            diags.append(Diagnostic(t.line, col, "integer out of range"))
        result.append(Token(t.kind, word, t.line, col, pos))
    return result, diags


class SyntaxFailure(Exception):
    pass


class ProjectParser(Parser):
    def error(self, tok, message):
        super().error(tok, message)
        raise SyntaxFailure

    def program(self):
        start = self.peek()
        functions = []
        formulas = []
        while not self.at("EOF"):
            name = self.expect("IDENT")
            self.expect("LPAREN")
            params = self.params()
            self.expect("RPAREN")
            if self.at("FORMULA"):
                self.advance()
                formulas.append(Node("Formula", name, name=name.lexeme, params=params,
                                     predicate=self.expr()))
                if self.at("SEMI"):
                    self.advance()
                continue
            requires = self.clause("KW_REQUIRES")
            self.expect("KW_RETURNS")
            returns = self.params()
            if not returns:
                self.expected("result")
            ensures = self.clause("KW_ENSURES")
            locals_ = []
            if self.at("KW_USES"):
                self.advance()
                for p in self.params():
                    locals_.append(Node("VarDecl", p, name=p.name, type=p.type, init=None))
                if not locals_:
                    self.expected("local variable")
            functions.append(Node("Function", name, name=name.lexeme, params=params,
                                  returns=returns, requires=requires, ensures=ensures,
                                  locals=locals_, body=self.statement()))
        if not functions and not formulas:
            self.expected("function or formula")
        return Node("Program", start, functions=functions, formulas=formulas)

    def clause(self, kind):
        if not self.at(kind):
            return []
        self.advance()
        return [self.expr()]

    def type_(self):
        self.expect("KW_INT")
        if self.at("LBRACKET"):
            self.advance()
            self.expect("RBRACKET")
            return "int[]"
        return "int"

    def while_stmt(self):
        node = super().while_stmt()
        if len(node.invariants) > 1:
            self.error(node.invariants[1], "only one invariant is allowed")
        return node

    def ident_statement(self):
        if self.tokens[self.i + 1].kind == "LPAREN":
            self.expected("assignment")
        if self.tokens[self.i + 1].kind != "COMMA":
            return super().ident_statement()
        targets = []
        while True:
            name = self.expect("IDENT")
            targets.append(Node("Target", name, name=name.lexeme))
            if not self.at("COMMA"):
                break
            self.advance()
        self.expect("ASSIGN")
        func = self.expect("IDENT")
        if not self.at("LPAREN"):
            self.expected("function call")
        call = self.call_rest(func)
        self.expect("SEMI")
        return Node("TupleAssign", targets[0], targets=targets, call=call)

    def expr(self):
        left = super().expr()
        if self.at("IMPLIES"):
            op = self.advance()
            return Node("Binary", op, op="->", left=left, right=self.expr())
        return left

    def cmp_expr(self):
        if self.at("NOT"):
            tok = self.advance()
            return Node("Unary", tok, op="!", operand=self.cmp_expr())
        return super().cmp_expr()

    def unary(self):
        if self.at("MINUS") and self.tokens[self.i+1].lexeme == "2147483648":
            tok = self.advance()
            self.advance()
            return Node("Int", tok, value=-2147483648)
        return super().unary()

    def primary(self):
        if self.at("FORALL", "EXISTS"):
            tok = self.advance()
            self.expect("LPAREN")
            param = self.param()
            self.expect("BAR")
            pred = self.expr()
            self.expect("RPAREN")
            return Node("Quantifier", tok, op=tok.lexeme, param=param, predicate=pred)
        if self.at("INT") and self.peek().lexeme == "2147483648":
            self.error(self.peek(), "integer out of range")
        return super().primary()


def parse_project(text):
    tokens, diags = tokenize(text)
    if diags:
        return None, diags
    tokens = [t._replace(lexeme={"and": "&&", "or": "||", "not": "!"}.get(t.lexeme, t.lexeme))
              for t in tokens]
    try:
        return ProjectParser(tokens, diags).program(), diags
    except SyntaxFailure:
        return None, diags
