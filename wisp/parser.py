"""Wisp parser: tokens -> syntax tree (SPEC section 4). Recursive descent, one method per grammar rule."""
from wisp import tree as T
from wisp.lexer import KEYWORDS, WispSyntaxError, tokenize

COMPARE = ("==", "!=", "<", "<=", ">", ">=")

DESCRIBE = {"NL": "end of line", "EOF": "end of file", "IDENT": "a name", "INT": "a number",
            "FLOAT": "a number", "STRING": "a string"}


def parse(src, filename=None):
    """Parse a whole program. Returns the list of top-level statements.

    filename is recorded on import statements: a path is relative to the importing file.
    """
    parser = Parser(tokenize(src, 1, filename))
    parser.filename = filename
    return parser.program()


class Parser:
    def __init__(self, tokens):
        self.toks = tokens
        self.pos = 0
        self.ignore_nl = False   # True inside ( ), [ ] and map literals (rule 1 of section 2)
        self.fn_depth = 0
        self.loop_depth = 0
        self.filename = None

    # ---- token helpers

    def peek(self):
        if self.ignore_nl:
            while self.toks[self.pos].kind == "NL":
                self.pos += 1
        return self.toks[self.pos]

    def kind(self):
        return self.peek().kind

    def advance(self):
        tok = self.peek()
        if tok.kind != "EOF":
            self.pos += 1
        return tok

    def accept(self, kind):
        if self.peek().kind == kind:
            return self.advance()
        return None

    def describe(self, tok):
        if tok.kind in DESCRIBE:
            return DESCRIBE[tok.kind]
        return "'%s'" % tok.kind

    def error(self, message, tok=None):
        tok = tok or self.peek()
        raise WispSyntaxError(message, tok.line)

    def expect(self, kind, what=None):
        tok = self.peek()
        if tok.kind != kind:
            self.error("expected %s, found %s" % (what or self.describe(T_(kind)), self.describe(tok)))
        return self.advance()

    def skip_nl(self):
        while self.toks[self.pos].kind == "NL":
            self.pos += 1

    # ---- program, blocks, statements

    def program(self):
        self.skip_nl()
        stmts = []
        while self.kind() != "EOF":
            stmts.append(self.statement())
            if self.kind() not in ("NL", "EOF"):
                self.error("expected end of line, found %s" % self.describe(self.peek()))
            self.skip_nl()
        return stmts

    def block(self):
        self.expect("{")
        saved = self.ignore_nl
        self.ignore_nl = False
        self.skip_nl()
        stmts = []
        while self.kind() != "}":
            if self.kind() == "EOF":
                self.error("a block is not closed: expected '}'")
            stmts.append(self.statement())
            if self.kind() not in ("NL", "}"):
                self.error("expected end of line or '}', found %s" % self.describe(self.peek()))
            self.skip_nl()
        self.expect("}")
        self.ignore_nl = saved
        return stmts

    def statement(self):
        tok = self.peek()
        k = tok.kind
        nxt = self.toks[self.pos + 1].kind if k != "EOF" else "EOF"
        if k == "let":
            self.advance()
            if self.accept("_"):
                name = None
            else:
                name = self.expect("IDENT", "a name after let").value
            self.expect("=")
            return T.Let(tok.line, name, self.expression())
        if k == "var":
            self.advance()
            name = self.expect("IDENT", "a name after var").value
            self.expect("=")
            return T.Var(tok.line, name, self.expression())
        if k == "fn" and nxt == "IDENT":
            self.advance()
            name = self.advance().value
            params, body = self.fn_rest()
            return T.FnDecl(tok.line, name, params, body)
        if k == "while":
            self.advance()
            cond = self.expression()
            return T.While(tok.line, cond, self.loop_body())
        if k == "for":
            self.advance()
            first = self.loop_name()
            second = False
            if self.accept(","):
                second = self.loop_name()
            self.expect("in")
            iterable = self.expression()
            return T.For(tok.line, first, second, iterable, self.loop_body())
        if k == "return":
            self.advance()
            if self.fn_depth == 0:
                self.error("return outside a function", tok)
            value = None
            if self.kind() not in ("NL", "}", "EOF"):
                value = self.expression()
            return T.Return(tok.line, value)
        if k in ("break", "continue"):
            self.advance()
            if self.loop_depth == 0:
                self.error("%s outside a loop" % k, tok)
            return T.Break(tok.line) if k == "break" else T.Continue(tok.line)
        if k == "import":
            self.advance()
            path = self.expect("STRING", "a string after import")
            if len(path.value) != 1 or not isinstance(path.value[0], str):
                self.error("an import path has no interpolation", path)
            self.expect("as")
            name = self.expect("IDENT", "a name after as").value
            return T.Import(tok.line, path.value[0], name, self.filename)
        if k == "IDENT" and nxt == "=":
            self.advance()
            self.advance()
            return T.Assign(tok.line, tok.value, self.expression())
        if k == "_" and nxt == "=":
            self.error("'_' cannot be assigned: write let _ = ...")
        return T.ExprStmt(tok.line, self.expression())

    def loop_name(self):
        if self.accept("_"):
            return None
        return self.expect("IDENT", "a loop variable name").value

    def loop_body(self):
        self.loop_depth += 1
        body = self.block()
        self.loop_depth -= 1
        return body

    def fn_rest(self):
        """'(' params ')' block, shared by declarations and lambdas."""
        self.expect("(")
        saved = self.ignore_nl
        self.ignore_nl = True
        params = []
        while self.kind() != ")":
            tok = self.peek()
            if self.accept("_"):
                params.append(None)
            else:
                name = self.expect("IDENT", "a parameter name").value
                if name in params:
                    self.error("parameter %s is named twice" % name, tok)
                params.append(name)
            if not self.accept(","):
                break
        self.expect(")")
        self.ignore_nl = saved
        saved_loops = self.loop_depth
        self.loop_depth = 0
        self.fn_depth += 1
        body = self.block()
        self.fn_depth -= 1
        self.loop_depth = saved_loops
        return params, body

    # ---- expressions, lowest precedence first

    def expression(self):
        left = self.pipe_expr()
        while True:
            # A newline between a '}' and `catch` is ignored (rule 4 of section 2).
            mark = self.pos
            if not self.ignore_nl and self.pos > 0 and self.toks[self.pos - 1].kind == "}":
                self.skip_nl()
            if self.kind() != "catch":
                self.pos = mark
                break
            tok = self.advance()
            name = None if self.accept("_") else self.expect("IDENT", "a name after catch").value
            left = T.Catch(tok.line, left, name, self.block())
        return left

    def pipe_expr(self):
        left = self.or_expr()
        while self.kind() == "|>":
            tok = self.advance()
            target = self.postfix()
            tries = []
            while isinstance(target, T.Try):
                tries.append(target.line)
                target = target.expr
            if isinstance(target, T.Call):
                left = T.Call(target.line, target.callee, [left] + target.args)
            else:
                left = T.Call(tok.line, target, [left])
            for line in reversed(tries):
                left = T.Try(line, left)
        return left

    def or_expr(self):
        left = self.and_expr()
        while self.kind() == "or":
            tok = self.advance()
            left = T.Logic(tok.line, "or", left, self.and_expr())
        return left

    def and_expr(self):
        left = self.not_expr()
        while self.kind() == "and":
            tok = self.advance()
            left = T.Logic(tok.line, "and", left, self.not_expr())
        return left

    def not_expr(self):
        if self.kind() == "not":
            tok = self.advance()
            return T.Not(tok.line, self.not_expr())
        return self.comparison()

    def comparison(self):
        left = self.additive()
        if self.kind() in COMPARE:
            tok = self.advance()
            left = T.Binary(tok.line, tok.kind, left, self.additive())
            if self.kind() in COMPARE:
                self.error("comparisons do not chain: use 'and'")
        return left

    def additive(self):
        left = self.term()
        while self.kind() in ("+", "-"):
            tok = self.advance()
            left = T.Binary(tok.line, tok.kind, left, self.term())
        return left

    def term(self):
        left = self.unary()
        while self.kind() in ("*", "/", "%"):
            tok = self.advance()
            left = T.Binary(tok.line, tok.kind, left, self.unary())
        return left

    def unary(self):
        if self.kind() == "-":
            tok = self.advance()
            return T.Neg(tok.line, self.unary())
        return self.postfix()

    def postfix(self):
        node = self.primary()
        while True:
            tok = self.peek()
            k = tok.kind
            if k == "(" and not tok.nl_before:
                self.advance()
                node = T.Call(node.line, node, self.sequence(")"))   # a call points at what is called
            elif k == "[" and not tok.nl_before:
                self.advance()
                saved = self.ignore_nl
                self.ignore_nl = True
                index = self.expression()
                self.expect("]")
                self.ignore_nl = saved
                node = T.Index(tok.line, node, index)
            elif k == ".":
                self.advance()
                field = self.peek()
                if field.kind != "IDENT" and field.kind not in KEYWORDS:
                    self.error("expected a field name after '.', found %s" % self.describe(field))
                self.advance()
                name = field.value
                node = T.Field(tok.line, node, name)
            elif k == "?":
                self.advance()
                node = T.Try(tok.line, node)
            else:
                return node

    def sequence(self, closer):
        """expression { ',' expression } [ ',' ] closer   (the opener is already consumed)."""
        saved = self.ignore_nl
        self.ignore_nl = True
        items = []
        while self.kind() != closer:
            items.append(self.expression())
            if not self.accept(","):
                break
        self.expect(closer)
        self.ignore_nl = saved
        return items

    def primary(self):
        tok = self.peek()
        k = tok.kind
        if k in ("INT", "FLOAT"):
            self.advance()
            return T.Lit(tok.line, tok.value)
        if k == "STRING":
            self.advance()
            return self.string(tok)
        if k == "true" or k == "false":
            self.advance()
            return T.Lit(tok.line, k == "true")
        if k == "nothing":
            self.advance()
            return T.Lit(tok.line, None)
        if k == "IDENT":
            self.advance()
            return T.Name(tok.line, tok.value)
        if k == "(":
            self.advance()
            saved = self.ignore_nl
            self.ignore_nl = True
            inner = self.expression()
            self.expect(")")
            self.ignore_nl = saved
            return T.Paren(tok.line, inner)
        if k == "[":
            self.advance()
            return T.ListLit(tok.line, self.sequence("]"))
        if k == "{":
            return self.map_literal()
        if k == "fn":
            self.advance()
            if self.kind() == "IDENT":
                self.error("a named fn is a statement: use fn(...) { } for a function value")
            params, body = self.fn_rest()
            return T.Lambda(tok.line, params, body)
        if k == "if":
            return self.if_expr()
        if k == "match":
            return self.match_expr()
        if k == "ok" or k == "err":
            self.advance()
            self.expect("(", "'(' after %s" % k)
            saved = self.ignore_nl
            self.ignore_nl = True
            inner = self.expression()
            self.accept(",")
            self.expect(")")
            self.ignore_nl = saved
            return (T.MkOk if k == "ok" else T.MkErr)(tok.line, inner)
        if k == "_":
            self.error("'_' is not a readable name")
        self.error("expected an expression, found %s" % self.describe(tok))

    def string(self, tok):
        parts = []
        offsets = iter(tok.offsets or ())
        for part in tok.value:
            if isinstance(part, str):
                parts.append(part)
            else:
                col0 = getattr(tok.line, "col", 1) + next(offsets, 1) - 1
                sub = Parser(tokenize(part[1], int(tok.line), self.filename, col0))
                sub.filename = self.filename
                sub.ignore_nl = True
                sub.fn_depth = self.fn_depth
                expr = sub.expression()
                if sub.kind() != "EOF":
                    sub.error("unexpected %s in interpolation" % sub.describe(sub.peek()))
                parts.append(expr)
        return T.Str(tok.line, parts)

    def map_literal(self):
        open_tok = self.expect("{")
        saved = self.ignore_nl
        self.ignore_nl = True
        entries = []
        while self.kind() != "}":
            tok = self.peek()
            if tok.kind == "IDENT" or tok.kind in KEYWORDS:
                self.advance()
                key = T.Lit(tok.line, tok.value)
            elif tok.kind == "STRING":
                self.advance()
                key = self.string(tok)
            elif tok.kind == "[":
                self.advance()
                key = self.expression()
                self.expect("]")
            else:
                self.error("expected a map key (a name, a string or [expression]), found %s" % self.describe(tok))
            self.expect(":", "':' after a map key")
            entries.append((key, self.expression()))
            if not self.accept(","):
                break
        self.expect("}")
        self.ignore_nl = saved
        return T.MapLit(open_tok.line, entries)

    def if_expr(self):
        tok = self.expect("if")
        cond = self.expression()
        then = self.block()
        otherwise = None
        # A newline before `else` is accepted: `else` can never start a statement.
        mark = self.pos
        if not self.ignore_nl:
            self.skip_nl()
        if self.kind() == "else":
            self.advance()
            if self.kind() == "if":
                otherwise = self.if_expr()
            else:
                otherwise = self.block()
        else:
            self.pos = mark
        return T.If(tok.line, cond, then, otherwise)

    def match_expr(self):
        tok = self.expect("match")
        subject = self.expression()
        self.expect("{", "'{' after the matched value")
        saved = self.ignore_nl
        self.ignore_nl = False
        self.skip_nl()
        arms = []
        while self.kind() != "}":
            if self.kind() == "EOF":
                self.error("a match is not closed: expected '}'")
            pattern = self.pattern()
            self.expect("=>", "'=>' after a pattern")
            if self.kind() == "{":
                arms.append((pattern, self.block(), True))
            else:
                arms.append((pattern, self.expression(), False))
            if self.kind() == ",":
                self.advance()
            elif self.kind() not in ("NL", "}"):
                self.error("expected end of line, ',' or '}' after a match arm, found %s" % self.describe(self.peek()))
            self.skip_nl()
        self.expect("}")
        self.ignore_nl = saved
        return T.Match(tok.line, subject, arms)

    def pattern(self):
        tok = self.advance()
        k = tok.kind
        if k == "_":
            return T.PWild(tok.line)
        if k == "IDENT":
            return T.PBind(tok.line, tok.value)
        if k in ("INT", "FLOAT"):
            return T.PLit(tok.line, tok.value)
        if k == "-":
            num = self.peek()
            if num.kind not in ("INT", "FLOAT"):
                self.error("expected a number after '-' in a pattern")
            self.advance()
            return T.PLit(tok.line, -num.value)
        if k == "STRING":
            # SPEC section 4: an unescaped brace in a string pattern is a syntax error.
            if len(tok.value) != 1 or not isinstance(tok.value[0], str):
                self.error("a string pattern has no interpolation: write \\{ and \\} for braces", tok)
            return T.PLit(tok.line, tok.value[0])
        if k == "true" or k == "false":
            return T.PLit(tok.line, k == "true")
        if k == "nothing":
            return T.PLit(tok.line, None)
        if k == "ok" or k == "err":
            self.expect("(", "'(' after %s" % k)
            inner = self.pattern()
            self.expect(")")
            return (T.POk if k == "ok" else T.PErr)(tok.line, inner)
        if k == "[":
            saved = self.ignore_nl
            self.ignore_nl = True
            items = []
            rest = False
            while self.kind() != "]":
                if self.accept(".."):
                    rest = None if self.accept("_") else self.expect("IDENT", "a name after '..'").value
                    self.accept(",")
                    break
                items.append(self.pattern())
                if not self.accept(","):
                    break
            self.expect("]")
            self.ignore_nl = saved
            return T.PList(tok.line, items, rest)
        self.error("expected a pattern, found %s" % self.describe(tok), tok)


class T_:
    """A stand-in token used only to describe an expected kind in a message."""
    def __init__(self, kind):
        self.kind = kind
