from struct import pack


def u2(n):
    if not 0 <= n <= 65535:
        raise ValueError("JVM class file limit exceeded")
    return pack(">H", n)


class ClassFile:
    def __init__(self, name):
        self.name = name
        self.pool = {}
        self.methods = []

    def constant(self, data):
        return self.pool.setdefault(data, len(self.pool) + 1)

    def utf(self, text):
        data = text.encode("ascii")
        return u2(self.constant(b"\x01" + u2(len(data)) + data))

    def class_ref(self, name):
        return u2(self.constant(b"\x07" + self.utf(name)))

    def method_ref(self, owner, name, desc):
        signature = self.constant(b"\x0c" + self.utf(name) + self.utf(desc))
        return u2(self.constant(b"\x0a" + self.class_ref(owner) + u2(signature)))

    def method(self, name, desc, code, locals_count):
        body = code.finish()
        attr = u2(code.maximum) + u2(locals_count) + pack(">I", len(body)) + body + bytes(4)
        head = u2(0x0009) + self.utf(name) + self.utf(desc) + u2(1)
        self.methods.append(head + self.utf("Code") + pack(">I", len(attr)) + attr)

    def encode(self):
        info = u2(0x0031) + self.class_ref(self.name) + self.class_ref("java/lang/Object")
        header = pack(">IHH", 0xCAFEBABE, 0, 49) + u2(len(self.pool) + 1)
        return header + b"".join(self.pool) + info + bytes(4) + u2(len(self.methods)) + b"".join(self.methods) + u2(0)


class Code:
    def __init__(self):
        self.body = bytearray()
        self.labels = {}
        self.jumps = []
        self.depth = 0
        self.maximum = 0

    def emit(self, opcode, change=0, data=b""):
        self.body.append(opcode)
        self.body.extend(data)
        self.depth += change
        if self.depth < 0:
            raise ValueError("operand stack underflow")
        self.maximum = max(self.maximum, self.depth)

    def jump(self, label):
        self.jumps.append((len(self.body), label))
        self.emit(0xc8, 0, bytes(4))

    def finish(self):
        if not 0 < len(self.body) < 65536:
            raise ValueError("invalid JVM method size")
        for start, label in self.jumps:
            self.body[start+1:start+5] = pack(">i", self.labels[label] - start)
        return bytes(self.body)
