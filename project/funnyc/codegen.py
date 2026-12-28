from struct import pack

from .classfile import ClassFile, Code, u2

ARRAY = "LImmutableIntArray;"
ARITH = {"+": 0x60, "-": 0x64, "*": 0x68, "/": 0x6c}
COMPARE = {"==": 0x9f, "!=": 0xa0, "<": 0xa1, ">=": 0xa2, ">": 0xa3, "<=": 0xa4}
ARRAY_METHODS = {"length": ("length", "()I"), "load": ("get", "(I)I"), "update": ("with", "(II)" + ARRAY)}


def descriptor(f):
    def kind(t):
        return ARRAY if t == "int[]" else "I"

    args = "".join(kind(t) for _, t in f.params)
    result = "[I" if len(f.results) > 1 else kind(f.results[0][1])
    return "(" + args + ")" + result


class Method(Code):
    def __init__(self, owner, f, signatures):
        super().__init__()
        self.owner = owner
        self.f = f
        self.signatures = signatures
        self.slots = {name: i for i, name in enumerate(f.types)}

    def local(self, name, store=False):
        index = self.slots[name]
        ref = self.f.types[name] == "int[]"
        op = (0x3a if ref else 0x36) if store else (0x19 if ref else 0x15)
        if index > 255:
            self.emit(0xc4)
            self.emit(op, -1 if store else 1, u2(index))
        else:
            self.emit(op, -1 if store else 1, bytes([index]))

    def load(self, value):
        if isinstance(value, str):
            self.local(value)
        elif -1 <= value <= 5:
            self.emit(3 + value, 1)
        elif -32768 <= value <= 32767:
            self.emit(0x11, 1, pack(">h", value))
        else:
            index = self.owner.constant(pack(">Bi", 3, value))
            self.emit(0x13, 1, u2(index))

    def run(self):
        if len(self.f.params) > 255:
            raise ValueError("too many JVM parameters")
        for name, t in list(self.f.types.items())[len(self.f.params):]:
            if name not in self.f.temps:
                self.emit(0x01 if t == "int[]" else 0x03, 1)
                self.local(name, True)
        for ins in self.f.body:
            self.instruction(ins)
            if self.depth:
                raise ValueError(f"unbalanced operand stack after {ins}")
        self.owner.method(self.f.name, self.signatures[self.f.name], self, len(self.slots))

    def instruction(self, ins):
        op = ins.op
        if op == "label":
            self.labels[ins.target] = len(self.body)
            return
        if op == "goto":
            self.jump(ins.target)
            return
        if op == "return":
            self.result(ins.args)
            return
        for arg in ins.args:
            self.load(arg)
        if op == "if":
            self.emit(0x99, -1, u2(8))
            self.jump(ins.target)
            return
        if op == "call":
            self.call(ins)
            return
        if op in ARRAY_METHODS:
            name, desc = ARRAY_METHODS[op]
            ref = self.owner.method_ref("ImmutableIntArray", name, desc)
            self.emit(0xb6, 1 - len(ins.args), ref)
        elif op == "unop":
            if ins.sym == "-":
                self.emit(0x74)
            else:
                self.load(1)
                self.emit(0x82, -1)
        elif op == "binop":
            if ins.sym in ARITH:
                self.emit(ARITH[ins.sym], -1)
            else:
                self.emit(COMPARE[ins.sym], -2, u2(7))
                self.load(0)
                self.emit(0xa7, 0, u2(4))
                self.depth = 0
                self.load(1)
        elif op != "copy":
            raise ValueError(f"unsupported instruction {ins}")
        self.local(ins.dst, True)

    def call(self, ins):
        ref = self.owner.method_ref(self.owner.name, ins.func, self.signatures[ins.func])
        self.emit(0xb8, 1 - len(ins.args), ref)
        if len(ins.dsts) == 1:
            self.local(ins.dsts[0], True)
            return
        for i, dst in enumerate(ins.dsts):
            self.emit(0x59, 1)
            self.load(i)
            self.emit(0x2e, -1)
            self.local(dst, True)
        self.emit(0x57, -1)

    def result(self, values):
        if len(values) == 1:
            self.load(values[0])
            self.emit(0xb0 if self.f.results[0][1] == "int[]" else 0xac, -1)
            return
        self.load(len(values))
        self.emit(0xbc, 0, bytes([10]))
        for i, value in enumerate(values):
            self.emit(0x59, 1)
            self.load(i)
            self.load(value)
            self.emit(0x4f, -3)
        self.emit(0xb0, -1)


def generate(name, functions):
    owner = ClassFile(name)
    signatures = {f.name: descriptor(f) for f in functions}
    for f in functions:
        Method(owner, f, signatures).run()
    return owner.encode()
