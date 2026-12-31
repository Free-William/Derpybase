# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Rung: the same lowered Derpish as 6502 machine code, the CPU family in a Commodore 64 (its 6510 is a 6502 with an I/O port; Will, 2026-12-18: "I once used
a Commodore 64"). It walks the same trees as to_c.py, so it knows no Derpish word itself.

The 6502 has one 8-bit working register (A), two index registers (X, Y) and a carry flag. That turns out to fit
Derpish's two bit-planes well: one byte holds the yes or known answers for 8 rows, so AND, ORA and EOR do held
logic for 8 rows per instruction, and a comparison's carry is rotated (ROL) into the byte one row at a time.

Memory, laid out the way a C64 programmer would:
  $C000  the program (the C64's free 4 KB block, the classic home for machine code)
  $CE00  lanes worked out along the way (8 bytes each)
  $10+   masks worked out along the way (zero page: the fast first 256 bytes)
  $FB/$FC, $FD/$FE  pointers to the current input group and output slot (free zero page on a C64)
  $02/$03  how many groups are left
  $2000  the input: 8 rows at a time, each column as 8 value bytes then 1 known byte
  $A000  the output (RAM under BASIC ROM; writes land in RAM on a real C64)
Runs on py65 (a 6502 emulator in Python, BSD licence), and counts the CPU's clock cycles."""
import ast

from to_lang import safe_comment

from py65.assembler import Assembler
from py65.devices.mpu6502 import MPU

CODE, LANES, ZP, DATA, OUT, HALT_NAME = 0xC000, 0xCE00, 0x10, 0x2000, 0xA000, "halt"
PTR, OPTR, COUNT = 0xFB, 0xFD, 0x02
PAL_HZ, NTSC_HZ = 985248, 1022727


class Asm6502:
    def __init__(self, prog):
        self.p = prog
        self.lines, self.nzp, self.nlane, self.nlabel = [], 0, 0, 0
        self.stride = 9 * len(prog.inputs)

    # ---------------------------------------------------------------- operands: ('imm', n) ('zp', a) ('abs', a) ('ind', off)
    def zp(self):
        self.nzp += 1
        if ZP + self.nzp > 0x8F:
            raise RuntimeError("out of zero page")
        return ZP + self.nzp - 1

    def lane(self):
        self.nlane += 1
        return LANES + 8 * (self.nlane - 1)

    def label(self):
        self.nlabel += 1
        return "L%d" % self.nlabel

    def op(self, mnem, o):
        k = o[0]
        if k == "imm":
            self.lines.append("%s #$%02X" % (mnem, o[1] & 0xFF))
        elif k == "zp":
            self.lines.append("%s $%02X" % (mnem, o[1]))
        elif k == "abs":
            self.lines.append("%s $%04X" % (mnem, o[1]))
        elif k == "ind":
            self.lines.append("LDY #$%02X" % o[1])
            self.lines.append("%s ($%02X),Y" % (mnem, PTR))
        else:
            raise ValueError(o)

    def at(self, lane, i):
        """Row i of a lane, as an operand."""
        k = lane[0]
        if k == "const":
            if not 0 <= lane[1] <= 255:
                # a refusal, not a crash: the program is fine, the 8-bit rung just can't hold it (C53 audit BACK-5)
                raise NotImplementedError("a 6502 byte holds 0-255; %d needs two bytes" % lane[1])
            return ("imm", lane[1])
        if k == "input":
            return ("ind", 9 * self.p.inputs.index(lane[1]) + i)
        if k == "lane":
            return self.at_step(lane[1], i)
        if k == "addr":
            return ("abs", lane[1] + i)
        raise ValueError(lane)

    def leaf(self, node, L):
        name = node.id
        if name == "all":
            return ("imm", 0xFF)
        x = L.get(name)
        if name[0] == "x":
            return ("lane", x)
        if x is None:
            return ("imm", 0)
        if x[0] == "all":
            return ("imm", 0xFF)
        if x[0] == "valid":
            return ("ind", 9 * self.p.inputs.index(x[1]) + 8)
        if x[0] in ("known", "yes"):
            return self.masks[(x[0], x[1])]
        if x[0] == "const":
            return ("imm", 0xFF if x[1] else 0)
        if x[0] == "missing":   # not valid, and stored as 0, as in to_lang
            return self.expr(ast.parse("~mv & cmp_eq(xm, xz)", mode="eval").body, {"mv": ("valid", x[1]), "xm": ("input", x[1]), "xz": ("const", 0)})
        if x[0] == "tree":
            return self.expr(x[1], x[2])
        raise ValueError(x)

    def expr(self, node, L):
        if isinstance(node, ast.Name):
            return self.leaf(node, L)
        if isinstance(node, ast.BinOp):
            a, b = self.expr(node.left, L), self.expr(node.right, L)
            is_and = isinstance(node.op, ast.BitAnd)
            for x, y in ((a, b), (b, a)):             # the small tidy-ups a compiler makes too
                if x == ("imm", 0xFF):
                    return y if is_and else x
                if x == ("imm", 0):
                    return x if is_and else y
            self.op("LDA", a)
            self.op("AND" if is_and else "ORA", b)
            t = ("zp", self.zp())
            self.op("STA", t)
            return t
        if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.Invert):
            a = self.expr(node.operand, L)
            if a[0] == "imm":
                return ("imm", a[1] ^ 0xFF)
            self.op("LDA", a)
            self.lines.append("EOR #$FF")
            t = ("zp", self.zp())
            self.op("STA", t)
            return t
        if isinstance(node, ast.Call):
            f = node.func.id
            args = [self.expr(a, L) for a in node.args]
            if f == "cmp_ge":
                m = ("zp", self.zp())
                for i in range(7, -1, -1):                # row 7 first: after 8 rotates row i sits in bit i
                    self.op("LDA", self.at(args[0][1], i))
                    self.op("CMP", self.at(args[1][1], i))   # carry = A >= value (unsigned)
                    self.op("ROL", m)
                return m
            if f in ("fits_add", "fits_sub"):         # bytes are 0-255: carry says the answer left the byte
                m = ("zp", self.zp())
                for i in range(7, -1, -1):
                    self.lines.append("CLC" if f == "fits_add" else "SEC")
                    self.op("LDA", self.at(args[0][1], i))
                    self.op("ADC" if f == "fits_add" else "SBC", self.at(args[1][1], i))
                    self.op("ROL", m)                     # add: carry = too big; sub: carry = no borrow (fits)
                if f == "fits_add":
                    self.op("LDA", m)
                    self.lines.append("EOR #$FF")
                    self.op("STA", m)
                return m
            if f in ("cmp_eq", "member"):
                pool = [args[1][1]] if f == "cmp_eq" else [("const", c) for c in args[1][1][1]]
                out = None
                for b in pool:                            # one "not equal" mask per value, then flip and OR
                    m = ("zp", self.zp())
                    for i in range(7, -1, -1):
                        self.op("LDA", self.at(args[0][1], i))
                        self.op("EOR", self.at(b, i))     # 0 when equal
                        self.lines.append("CMP #$01")     # carry = not equal
                        self.op("ROL", m)
                    self.op("LDA", m)
                    self.lines.append("EOR #$FF")
                    if out is not None:
                        self.op("ORA", out)
                    self.op("STA", m)
                    out = m
                return out
            if f in ("add", "sub", "min", "select"):
                t = self.lane()
                if f == "select":
                    c = args[0]
                    sel = ("zp", self.zp())
                    self.op("LDA", c)
                    self.op("STA", sel)
                for i in range(8):
                    if f in ("add", "sub"):
                        self.lines.append("CLC" if f == "add" else "SEC")
                        self.op("LDA", self.at(args[0][1], i))
                        self.op("ADC" if f == "add" else "SBC", self.at(args[1][1], i))
                    elif f == "min":
                        keep = self.label()
                        self.op("LDA", self.at(args[0][1], i))
                        self.op("CMP", self.at(args[1][1], i))
                        self.lines.append("BCC " + keep)
                        self.op("LDA", self.at(args[1][1], i))
                        self.lines.append(keep + ":")
                    else:
                        other, store = self.label(), self.label()
                        self.op("LSR", sel)               # this row's bit of the condition into carry
                        self.lines.append("BCC " + other)
                        self.op("LDA", self.at(args[1][1], i))
                        self.lines.append("JMP " + store)
                        self.lines.append(other + ":")
                        self.op("LDA", self.at(args[2][1], i))
                        self.lines.append(store + ":")
                    self.op("STA", ("abs", t + i))
                return ("lane", ("addr", t))
            raise NotImplementedError(f)
        raise NotImplementedError(ast.dump(node))

    def body(self):
        self.masks, self.where = {}, {}
        for st in self.p.steps:
            n = st["name"]
            if st["word"] == "field":
                j = self.p.inputs.index(st["col"])
                self.masks[("known", n)] = ("ind", 9 * j + 8)
                self.where[n] = ("ind", None, j)
                continue
            L = st["leaves"]
            self.lines.append("; " + safe_comment(st))
            self.masks[("known", n)] = self.expr(st["known"], L)
            if st["kind"] == "bits":
                self.masks[("yes", n)] = self.expr(st["yes"], L)
            else:
                lane = self.expr(st["value"], L)[1]
                if lane[0] == "addr":
                    self.where[n] = ("abs", lane[1])
                else:
                    t = self.lane()
                    for i in range(8):
                        self.op("LDA", self.at(lane, i))
                        self.op("STA", ("abs", t + i))
                    self.where[n] = ("abs", t)

    def at_step(self, name, i):
        w = self.where[name]
        return ("ind", 9 * w[2] + i) if w[0] == "ind" else ("abs", w[1] + i)

    def source(self, groups):
        p = self.p
        L = self.lines
        for lo, hi, v in ((PTR, PTR + 1, DATA), (OPTR, OPTR + 1, OUT), (COUNT, COUNT + 1, groups)):
            L += ["LDA #$%02X" % (v & 0xFF), "STA $%02X" % lo, "LDA #$%02X" % (v >> 8), "STA $%02X" % hi]
        L.append("loop:")
        self.body()
        last = [s for s in p.steps if s["name"] == p.answer][0]
        self.out_size = 2 if last["kind"] == "bits" else 9
        self.op("LDA", self.masks[("known", p.answer)])
        L += ["LDY #$00", "STA ($%02X),Y" % OPTR]
        if last["kind"] == "bits":
            self.op("LDA", self.masks[("yes", p.answer)])
            L += ["LDY #$01", "STA ($%02X),Y" % OPTR]
        else:
            for i in range(8):
                self.op("LDA", self.at_step(p.answer, i))
                L += ["LDY #$%02X" % (i + 1), "STA ($%02X),Y" % OPTR]
        for ptr, size in ((PTR, self.stride), (OPTR, self.out_size)):   # move both pointers on (16-bit add)
            L += ["CLC", "LDA $%02X" % ptr, "ADC #$%02X" % size, "STA $%02X" % ptr,
                  "LDA $%02X" % (ptr + 1), "ADC #$00", "STA $%02X" % (ptr + 1)]
        L += ["LDA $%02X" % COUNT, "BNE nb", "DEC $%02X" % (COUNT + 1), "nb:", "DEC $%02X" % COUNT,
              "LDA $%02X" % COUNT, "ORA $%02X" % (COUNT + 1), "BEQ %s" % HALT_NAME, "JMP loop",
              HALT_NAME + ":", "JMP " + HALT_NAME]
        return "\n".join(L)

    def assemble(self, src):
        """Two passes over py65's one-line assembler: sizes first, then the label addresses."""
        a = Assembler(MPU())
        lines = [ln for ln in src.splitlines() if ln and not ln.startswith(";")]

        def one(ln, pc, labels):
            parts = ln.split()
            if len(parts) == 2 and parts[1] in labels:
                ln = "%s $%04X" % (parts[0], labels[parts[1]])
            elif len(parts) == 2 and parts[0] in ("BCC", "BCS", "BEQ", "BNE", "JMP") and not parts[1].startswith(("$", "#", "(")):
                ln = "%s $%04X" % (parts[0], pc)
            out = a.assemble(ln, pc)
            if out is None:
                raise ValueError("6502 assembler refused: %r" % ln)
            return out

        labels, pc = {}, CODE
        for ln in lines:
            if ln.endswith(":"):
                labels[ln[:-1]] = pc
            else:
                pc += len(one(ln, pc, {}))
        code, pc = [], CODE
        for ln in lines:
            if ln.endswith(":"):
                continue
            b = one(ln, pc, labels)
            code += b
            pc += len(b)
        self.halt = labels[HALT_NAME]
        return code


def run(prog, rows):
    """Runs the program on an emulated 6502 over rows (a multiple of 8). Returns answers, cycles, code bytes."""
    assert len(rows) % 8 == 0
    g = len(rows) // 8
    w = Asm6502(prog)
    src = w.source(g)
    code = w.assemble(src)
    # A number outside one byte is held at the 8-bit edge, as an i32 overflow is held on the wider rungs
    # (C53 audit BACK-5: it raised ValueError).
    enc = prog.encode(rows, lo=0, hi=255)
    if DATA + g * w.stride > 0x9FFF or OUT + g * w.out_size > 0xBFFF:
        raise RuntimeError("does not fit in a C64's 64 KB: fewer rows per run")
    m = MPU()
    m.memory[CODE:CODE + len(code)] = code
    for k in range(g):
        base = DATA + k * w.stride
        for j, c in enumerate(prog.inputs):
            vals, ok = enc[c]
            for i in range(8):
                v = vals[8 * k + i]
                if not 0 <= v <= 255:
                    # only a text code can still be outside a byte (blank texts count down from 1, BACK-5)
                    raise NotImplementedError("a text code outside one byte: %r" % v)
                m.memory[base + 9 * j + i] = v
            m.memory[base + 9 * j + 8] = sum(1 << i for i in range(8) if ok[8 * k + i])
    m.pc = CODE
    steps = 0
    while m.pc != w.halt:
        m.step()
        steps += 1
        if steps > 50_000_000:
            raise RuntimeError("runaway")
    kind = [s for s in prog.steps if s["name"] == prog.answer][0]["kind"]
    out = []
    for k in range(g):
        o = OUT + k * w.out_size
        known = m.memory[o]
        for i in range(8):
            if kind == "bits":
                out.append(prog.decode(kind, m.memory[o + 1] >> i & 1, known >> i & 1, None))
            else:
                out.append(prog.decode(kind, None, known >> i & 1, m.memory[o + 1 + i]))
    return out, {"cycles": m.processorCycles, "instructions": steps, "code bytes": len(code), "asm": src}
