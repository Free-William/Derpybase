# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Pure-Python ONNX (IR v9, opset 19) protobuf emitter + row-driven NPU/tensor lowering for M8.

Zero external dependencies: encodes valid standard ONNX .onnx files directly using protobuf wire format so
Snapdragon Windows-on-ARM (onnxruntime-qnn / QnnHtp.dll) and Android (ONNX Runtime QNN / LiteRT conversion)
can load and benchmark them directly.

Also exports a neutral JSON graph IR driven from rows/lowering.csv + npu_ops.csv so run_webnn.cjs can execute
the exact same graphs live on WebNN (deviceType: 'npu', 'gpu', 'cpu') and verify 100% row-by-row agreement
with the Derpish interpreter."""
import ast
import csv
import os
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.dirname(HERE))
import lower  # noqa: E402

# ONNX TensorProto DataType enum
DT_FLOAT = 1
DT_UINT8 = 2
DT_INT8 = 3
DT_INT32 = 6
DT_INT64 = 7
DT_BOOL = 9


# ---------------------------------------------------------------------------- minimal protobuf wire encoder
def _varint(n):
    if n < 0:
        n &= (1 << 64) - 1
    out = bytearray()
    while True:
        b = n & 0x7F
        n >>= 7
        out.append(b | (0x80 if n else 0))
        if not n:
            return bytes(out)


def _tag(field_no, wire_type):
    return _varint((field_no << 3) | wire_type)


def _pb_varint(field_no, val):
    return _tag(field_no, 0) + _varint(val)


def _pb_bytes(field_no, data):
    if isinstance(data, str):
        data = data.encode("utf-8")
    return _tag(field_no, 2) + _varint(len(data)) + data


def _pb_float(field_no, val):
    return _tag(field_no, 5) + struct.pack("<f", float(val))


def onnx_tensor(name, dtype, dims, raw_bytes):
    """ONNX TensorProto."""
    buf = bytearray()
    for d in dims:
        buf += _pb_varint(1, d)  # dims
    buf += _pb_varint(2, dtype)  # data_type
    buf += _pb_bytes(8, name)    # name
    buf += _pb_bytes(9, raw_bytes)  # raw_data
    return bytes(buf)


def onnx_value_info(name, dtype, dims):
    """ONNX ValueInfoProto with TensorTypeProto."""
    shape = bytearray()
    for d in dims:
        if isinstance(d, int):
            dim_msg = _pb_varint(1, d)      # dim_value
        else:
            dim_msg = _pb_bytes(2, str(d))  # dim_param
        shape += _pb_bytes(1, dim_msg)      # dim
    tt = _pb_varint(1, dtype) + _pb_bytes(2, bytes(shape))  # Tensor
    tp = _pb_bytes(1, tt)                                    # tensor_type
    return _pb_bytes(1, name) + _pb_bytes(2, tp)


def onnx_attr_int(name, val):
    """ONNX AttributeProto (type=INT=2)."""
    return _pb_bytes(1, name) + _pb_varint(3, val) + _pb_varint(20, 2)


def onnx_node(op_type, inputs, outputs, name="", attrs=()):
    """ONNX NodeProto."""
    buf = bytearray()
    for x in inputs:
        buf += _pb_bytes(1, x)
    for y in outputs:
        buf += _pb_bytes(2, y)
    if name:
        buf += _pb_bytes(3, name)
    buf += _pb_bytes(4, op_type)
    for a in attrs:
        buf += _pb_bytes(5, a)
    return bytes(buf)


def onnx_model(graph_name, nodes, inputs, outputs, initializers, opset=19, doc=""):
    """ONNX ModelProto (ir_version=9, opset_import=opset)."""
    g = bytearray()
    for n in nodes:
        g += _pb_bytes(1, n)
    g += _pb_bytes(2, graph_name)
    for init in initializers:
        g += _pb_bytes(5, init)
    for inp in inputs:
        g += _pb_bytes(11, inp)
    for out in outputs:
        g += _pb_bytes(12, out)
    opset_imp = _pb_bytes(1, "") + _pb_varint(2, opset)
    m = bytearray()
    m += _pb_varint(1, 9)                          # ir_version = 9
    m += _pb_bytes(2, "DERPYBase-M8-to_onnx")      # producer_name
    m += _pb_bytes(3, "1.0")                       # producer_version
    m += _pb_bytes(7, bytes(g))                    # graph
    m += _pb_bytes(8, opset_imp)                   # opset_import
    if doc:
        m += _pb_bytes(6, doc)
    return bytes(m)


# ---------------------------------------------------------------------------- row-driven Derpish -> Tensor IR
class TensorGraphBuilder:
    """Lowers lower.Program (from rows/lowering.csv) to a neutral int8/int32/uint8 tensor op graph.

    The same graph exports to:
      1. Standard ONNX .onnx (opset 19, QNN/LiteRT compatible)
      2. WebNN JSON spec (executed live by run_webnn.cjs on npu/gpu/cpu)

    Honors Playbook P54 (never-wraps):
      - Input values arrive as int8 (range [-128, 127]), with validity mask as uint8 (0 or 1).
      - Addition and subtraction widen to int32 and check [-128, 127] bounds, clearing known=0 on overflow
        so overflowing int8 arithmetic becomes held instead of wrapping silently."""

    def __init__(self, prog, name):
        self.p = prog
        self.name = name
        self.ops = []       # list of dicts: {op, inputs, output, dtype, attrs}
        self.consts = {}    # name -> (dtype, dims, values_list)
        self.n = 0

    def tmp(self, prefix):
        self.n += 1
        return "%s_%d" % (prefix, self.n)

    def const_scalar(self, dtype, val):
        key = "c_%s_%d" % (dtype, val)
        if key not in self.consts:
            self.consts[key] = (dtype, [1], [val])
        return key

    def add_op(self, op, inputs, dtype, attrs=None):
        out = self.tmp(op.lower())
        self.ops.append({"op": op, "inputs": list(inputs), "output": out, "dtype": dtype, "attrs": attrs or {}})
        return out

    def var(self, step):
        return "s%d" % [s["name"] for s in self.p.steps].index(step)

    def build_ir(self):
        p = self.p
        cur_step = [None]

        def refuse(reason):
            st = cur_step[0]
            where = "%r step %r (%s)" % (self.name, st["name"], st["word"]) if st else repr(self.name)
            raise NotImplementedError("ONNX cannot lower %s: %s" % (where, reason))

        if not p.inputs:
            refuse("program has no inputs")
        inputs = []
        for j in range(len(p.inputs)):
            inputs.append({"name": "in_%d" % j, "dtype": "int8"})
            inputs.append({"name": "valid_%d" % j, "dtype": "uint8"})
        # Cast inputs to int32 once for safe comparisons/arithmetic (keeps int8 input storage, avoids int8 wrap!)
        in32 = {}
        for j in range(len(p.inputs)):
            in32[j] = self.add_op("Cast", ["in_%d" % j], "int32", {"to": "int32"})

        c_one_u8 = self.const_scalar("uint8", 1)
        c_zero_u8 = self.const_scalar("uint8", 0)
        c_min_i8 = self.const_scalar("int32", -128)
        c_max_i8 = self.const_scalar("int32", 127)
        # Broadcast ALL mask = shape [N] of 1s via (valid_0 | ~valid_0)
        not_v0 = self.add_op("Not", ["valid_0"], "uint8")
        all_mask = self.add_op("Or", ["valid_0", not_v0], "uint8")
        zero_mask = self.add_op("And", ["valid_0", not_v0], "uint8")

        step_k, step_y, step_v = {}, {}, {}

        def checked_i8_const(val):
            if not isinstance(val, int) or isinstance(val, bool) or not (-128 <= val <= 127):
                refuse("constant %r outside int8 lane [-128, 127]" % (val,))
            return self.const_scalar("int32", val)

        def lane_tensor(lane):
            k = lane[0]
            if k == "const":
                return checked_i8_const(lane[1])
            if k == "input":
                return in32[p.inputs.index(lane[1])]
            if k == "lane":
                return step_v[lane[1]]
            if k == "tensor":
                return lane[1]
            refuse("unsupported lane kind %r" % (k,))

        def leaf(node, L):
            name = node.id
            if name == "all":
                return ("mask", all_mask)
            x = L.get(name)
            if name[0] == "x":
                return ("lane", x)
            if x is None:
                return ("mask", zero_mask)
            if x[0] == "all":
                return ("mask", all_mask)
            if x[0] == "valid":
                return ("mask", "valid_%d" % p.inputs.index(x[1]))
            if x[0] == "known":
                return ("mask", step_k[x[1]])
            if x[0] == "yes":
                return ("mask", step_y[x[1]])
            if x[0] == "const":
                return ("mask", all_mask if x[1] else zero_mask)
            refuse("unsupported leaf %r" % (x[0] if isinstance(x, tuple) and x else x,))

        def expr(node, L, guards):
            if isinstance(node, ast.Name):
                return leaf(node, L)
            if isinstance(node, ast.BinOp):
                op = {ast.BitAnd: "And", ast.BitOr: "Or"}.get(type(node.op))
                if op is None:
                    refuse("unsupported bit operator %s" % type(node.op).__name__)
                return ("mask", self.add_op(op, [expr(node.left, L, guards)[1], expr(node.right, L, guards)[1]], "uint8"))
            if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.Invert):
                return ("mask", self.add_op("Not", [expr(node.operand, L, guards)[1]], "uint8"))
            if isinstance(node, ast.Constant):
                refuse("unsupported inline constant %r" % (node.value,))
            if isinstance(node, ast.Call):
                f = node.func.id
                args = [expr(a, L, guards) for a in node.args]
                if f == "cmp_ge":
                    return ("mask", self.add_op("GreaterOrEqual", [lane_tensor(args[0][1]), lane_tensor(args[1][1])], "uint8"))
                if f == "cmp_eq":
                    return ("mask", self.add_op("Equal", [lane_tensor(args[0][1]), lane_tensor(args[1][1])], "uint8"))
                if f == "member":
                    a_t = lane_tensor(args[0][1])
                    acc = None
                    for c in args[1][1][1]:
                        eq = self.add_op("Equal", [a_t, checked_i8_const(c)], "uint8")
                        acc = eq if acc is None else self.add_op("Or", [acc, eq], "uint8")
                    return ("mask", acc if acc is not None else zero_mask)
                if f in ("add", "sub"):
                    a_t, b_t = lane_tensor(args[0][1]), lane_tensor(args[1][1])
                    res = self.add_op("Add" if f == "add" else "Sub", [a_t, b_t], "int32")
                    # P54 never-wraps int8 guard: check -128 <= res <= 127!
                    ge_min = self.add_op("GreaterOrEqual", [res, c_min_i8], "uint8")
                    le_max = self.add_op("GreaterOrEqual", [c_max_i8, res], "uint8")
                    guards.append(self.add_op("And", [ge_min, le_max], "uint8"))
                    return ("lane", ("tensor", res))
                if f == "min":
                    return ("lane", ("tensor", self.add_op("Min", [lane_tensor(args[0][1]), lane_tensor(args[1][1])], "int32")))
                if f == "select":
                    cond = args[0][1]
                    a_t, b_t = lane_tensor(args[1][1]), lane_tensor(args[2][1])
                    return ("lane", ("tensor", self.add_op("Where", [cond, a_t, b_t], "int32")))
                refuse("unsupported primitive %r" % f)
            refuse("unsupported expression %s" % ast.dump(node))

        for st in p.steps:
            cur_step[0] = st
            sname = st["name"]
            if st["word"] == "field":
                j = p.inputs.index(st["col"])
                step_k[sname] = "valid_%d" % j
                step_v[sname] = in32[j]
                continue
            L = st["leaves"]
            guards = []
            k_t = expr(st["known"], L, guards)[1]
            if st["kind"] == "bits":
                y_t = expr(st["yes"], L, guards)[1]
                for g in guards:
                    k_t = self.add_op("And", [k_t, g], "uint8")
                step_k[sname] = k_t
                step_y[sname] = y_t
            else:
                v_lane = expr(st["value"], L, guards)[1]
                for g in guards:
                    k_t = self.add_op("And", [k_t, g], "uint8")
                step_k[sname] = k_t
                step_v[sname] = lane_tensor(v_lane)
        cur_step[0] = None

        last = [s for s in p.steps if s["name"] == p.answer][0]
        outputs = [{"name": "out_known", "src": step_k[p.answer], "dtype": "uint8"}]
        if last["kind"] == "bits":
            outputs.append({"name": "out_yes", "src": step_y[p.answer], "dtype": "uint8"})
        else:
            outputs.append({"name": "out_val", "src": step_v[p.answer], "dtype": "int32"})

        return {
            "name": self.name,
            "kind": last["kind"],
            "inputs": inputs,
            "consts": {k: {"dtype": dt, "dims": dims, "values": vals} for k, (dt, dims, vals) in self.consts.items()},
            "ops": self.ops,
            "outputs": outputs,
        }


def ir_to_onnx_bytes(ir):
    """Export a TensorGraphBuilder IR dict to a valid ONNX opset-19 binary model."""
    dt_map = {"int8": DT_INT8, "uint8": DT_UINT8, "int32": DT_INT32, "float32": DT_FLOAT, "bool": DT_BOOL}
    inits = []
    for cname, c in ir["consts"].items():
        dt = c["dtype"]
        fmt = {"int8": "b", "uint8": "B", "int32": "i", "float32": "f"}[dt]
        raw = struct.pack("<" + fmt * len(c["values"]), *c["values"])
        inits.append(onnx_tensor(cname, dt_map[dt], c["dims"], raw))

    nodes = []
    # In ONNX, logical And/Or/Not and Where expect bool; Cast uint8<->bool cleanly at boundaries!
    bool_names = set()

    def as_bool(tname):
        if tname in bool_names:
            return tname
        bn = tname + "_b"
        nodes.append(onnx_node("Cast", [tname], [bn], name="cast_" + bn, attrs=[onnx_attr_int("to", DT_BOOL)]))
        bool_names.add(bn)
        return bn

    for idx, op in enumerate(ir["ops"]):
        kind = op["op"]
        ins = op["inputs"]
        out = op["output"]
        if kind == "Cast":
            to_dt = dt_map[op["attrs"]["to"]]
            nodes.append(onnx_node("Cast", ins, [out], name="n%d" % idx, attrs=[onnx_attr_int("to", to_dt)]))
        elif kind in ("And", "Or"):
            nodes.append(onnx_node(kind, [as_bool(ins[0]), as_bool(ins[1])], [out], name="n%d" % idx))
            bool_names.add(out)
        elif kind == "Not":
            nodes.append(onnx_node("Not", [as_bool(ins[0])], [out], name="n%d" % idx))
            bool_names.add(out)
        elif kind in ("GreaterOrEqual", "Equal"):
            nodes.append(onnx_node(kind, ins, [out], name="n%d" % idx))
            bool_names.add(out)
        elif kind == "Where":
            nodes.append(onnx_node("Where", [as_bool(ins[0]), ins[1], ins[2]], [out], name="n%d" % idx))
        else:
            nodes.append(onnx_node(kind, ins, [out], name="n%d" % idx))

    onnx_outs = []
    for o in ir["outputs"]:
        src = o["src"]
        if src in bool_names and o["dtype"] == "uint8":
            nodes.append(onnx_node("Cast", [src], [o["name"]], name="out_" + o["name"], attrs=[onnx_attr_int("to", DT_UINT8)]))
        else:
            nodes.append(onnx_node("Identity", [src], [o["name"]], name="out_" + o["name"]))
        onnx_outs.append(onnx_value_info(o["name"], dt_map[o["dtype"]], ["N"]))

    onnx_ins = [onnx_value_info(i["name"], dt_map[i["dtype"]], ["N"]) for i in ir["inputs"]]
    return onnx_model(ir["name"], nodes, onnx_ins, onnx_outs, inits, opset=19,
                      doc="Generated by DERPYBase M8 from rows/lowering.csv + npu_ops.csv")


def build_fair_roll_matmul_onnx():
    """Unconventional fork: encode 'is a fair roll' 6 threshold checks into a single INT8 QDQ MatMul!

    Input X_q: [N, 3] int8 = [action_die, challenge_one, challenge_two]
    Input V_u8: [N, 3] uint8 = [valid_die, valid_c1, valid_c2]
    Weight W_q: [3, 6] int8 = [[1,-1,0,0,0,0], [0,0,1,-1,0,0], [0,0,0,0,1,-1]] (exact scale=1, zp=0!)
    Bias B: [6] float32 = [-1, 6, -1, 10, -1, 10]
    Then (X @ W + B) >= 0 computes all 6 bounds in ONE NPU matrix multiply.
    Left-strict Derpish 'either' semantics are preserved across all 27 (good/bad/held)^3 states:
      yes         = y_d * y_1 * y_2
      known_false = b_d + y_d * b_1 + y_d * y_1 * b_2
      known       = yes + known_false"""
    W = [
        1, -1, 0, 0, 0, 0,
        0, 0, 1, -1, 0, 0,
        0, 0, 0, 0, 1, -1,
    ]
    B = [-1.0, 6.0, -1.0, 10.0, -1.0, 10.0]
    inits = [
        onnx_tensor("W_q", DT_INT8, [3, 6], struct.pack("<" + "b" * 18, *W)),
        onnx_tensor("s_one", DT_FLOAT, [], struct.pack("<f", 1.0)),
        onnx_tensor("zp_zero", DT_INT8, [], struct.pack("<b", 0)),
        onnx_tensor("B", DT_FLOAT, [6], struct.pack("<" + "f" * 6, *B)),
        onnx_tensor("zero_f", DT_FLOAT, [1], struct.pack("<f", 0.0)),
        onnx_tensor("pair_w", DT_FLOAT, [6, 3], struct.pack("<" + "f" * 18,
            1, 0, 0, 1, 0, 0, 0, 1, 0, 0, 1, 0, 0, 0, 1, 0, 0, 1)),
        onnx_tensor("two_f", DT_FLOAT, [1], struct.pack("<f", 2.0)),
        onnx_tensor("one_f", DT_FLOAT, [1], struct.pack("<f", 1.0)),
        onnx_tensor("e0", DT_FLOAT, [3, 1], struct.pack("<fff", 1.0, 0.0, 0.0)),
        onnx_tensor("e1", DT_FLOAT, [3, 1], struct.pack("<fff", 0.0, 1.0, 0.0)),
        onnx_tensor("e2", DT_FLOAT, [3, 1], struct.pack("<fff", 0.0, 0.0, 1.0)),
    ]
    nodes = [
        onnx_node("DequantizeLinear", ["X_q", "s_one", "zp_zero"], ["X_f"], name="dq_x"),
        onnx_node("DequantizeLinear", ["W_q", "s_one", "zp_zero"], ["W_f"], name="dq_w"),
        onnx_node("MatMul", ["X_f", "W_f"], ["mm"], name="mm_bounds"),
        onnx_node("Add", ["mm", "B"], ["shifted"], name="add_b"),
        onnx_node("GreaterOrEqual", ["shifted", "zero_f"], ["chk_b"], name="ge0"),
        onnx_node("Cast", ["chk_b"], ["chk_f"], name="c_chk", attrs=[onnx_attr_int("to", DT_FLOAT)]),
        onnx_node("MatMul", ["chk_f", "pair_w"], ["die_sum"], name="mm_pair"),
        onnx_node("GreaterOrEqual", ["die_sum", "two_f"], ["die_in_b"], name="ge2"),
        onnx_node("Cast", ["die_in_b"], ["die_in_f"], name="c_in", attrs=[onnx_attr_int("to", DT_FLOAT)]),
        onnx_node("Cast", ["V_u8"], ["V_f"], name="c_v", attrs=[onnx_attr_int("to", DT_FLOAT)]),
        onnx_node("Mul", ["V_f", "die_in_f"], ["k_ok"], name="mul_ok"),
        onnx_node("Sub", ["one_f", "die_in_f"], ["not_in"], name="sub_not"),
        onnx_node("Mul", ["V_f", "not_in"], ["k_bad"], name="mul_bad"),
        # Extract per-die columns with pure MatMul selectors (left-strict Derpish 'either'!)
        onnx_node("MatMul", ["k_ok", "e0"], ["y_d"], name="sel_yd"),
        onnx_node("MatMul", ["k_ok", "e1"], ["y_1"], name="sel_y1"),
        onnx_node("MatMul", ["k_ok", "e2"], ["y_2"], name="sel_y2"),
        onnx_node("MatMul", ["k_bad", "e0"], ["b_d"], name="sel_bd"),
        onnx_node("MatMul", ["k_bad", "e1"], ["b_1"], name="sel_b1"),
        onnx_node("MatMul", ["k_bad", "e2"], ["b_2"], name="sel_b2"),
        onnx_node("Mul", ["y_d", "y_1"], ["yd1"], name="mul_yd1"),
        onnx_node("Mul", ["yd1", "y_2"], ["yes_f"], name="mul_yes"),
        onnx_node("Mul", ["y_d", "b_1"], ["t1"], name="mul_t1"),
        onnx_node("Mul", ["yd1", "b_2"], ["t2"], name="mul_t2"),
        onnx_node("Add", ["b_d", "t1"], ["kf0"], name="add_kf0"),
        onnx_node("Add", ["kf0", "t2"], ["kf"], name="add_kf"),
        onnx_node("Add", ["yes_f", "kf"], ["known_f"], name="add_known"),
        onnx_node("Cast", ["known_f"], ["out_known"], name="out_k", attrs=[onnx_attr_int("to", DT_UINT8)]),
        onnx_node("Cast", ["yes_f"], ["out_yes"], name="out_y", attrs=[onnx_attr_int("to", DT_UINT8)]),
    ]
    ins = [
        onnx_value_info("X_q", DT_INT8, ["N", 3]),
        onnx_value_info("V_u8", DT_UINT8, ["N", 3]),
    ]
    outs = [
        onnx_value_info("out_known", DT_UINT8, ["N", 1]),
        onnx_value_info("out_yes", DT_UINT8, ["N", 1]),
    ]
    return onnx_model("fair_roll_matmul_int8", nodes, ins, outs, inits, opset=19,
                      doc="Unconventional fork: is a fair roll lowered to INT8 QDQ MatMul with exact left-strict held semantics")


def build_quant_linear_onnx(name, in_dim, out_dim, w_i8, w_scale, bias_f32, batch_sym="N", doc=""):
    """Build a valid QDQ INT8 Linear / MLP block ONNX model (QNN HTP / LiteRT friendly)."""
    inits = [
        onnx_tensor("W_q", DT_INT8, [in_dim, out_dim], struct.pack("<" + "b" * len(w_i8), *w_i8)),
        onnx_tensor("W_s", DT_FLOAT, [], struct.pack("<f", w_scale)),
        onnx_tensor("W_zp", DT_INT8, [], struct.pack("<b", 0)),
        onnx_tensor("B", DT_FLOAT, [out_dim], struct.pack("<" + "f" * len(bias_f32), *bias_f32)),
    ]
    nodes = [
        onnx_node("DequantizeLinear", ["W_q", "W_s", "W_zp"], ["W_f"], name="dq_w"),
        onnx_node("MatMul", ["X", "W_f"], ["mm"], name="mm"),
        onnx_node("Add", ["mm", "B"], ["Y"], name="add_b"),
    ]
    ins = [onnx_value_info("X", DT_FLOAT, [batch_sym, in_dim])]
    outs = [onnx_value_info("Y", DT_FLOAT, [batch_sym, out_dim])]
    return onnx_model(name, nodes, ins, outs, inits, opset=19, doc=doc)


def build_pip_ffn_onnx(d_model=1024, d_ff=3072, seed=42):
    """Build a realistic Pip / 0.8B-tier Transformer INT8 QDQ FFN block (Up -> ReLU -> Down) for Hexagon QNN / LiteRT."""
    import random
    rnd = random.Random(seed)
    # Deterministic small INT8 weights (fast to construct in pure Python for export)
    w1 = [rnd.randint(-60, 60) for _ in range(d_model * d_ff)]
    w2 = [rnd.randint(-60, 60) for _ in range(d_ff * d_model)]
    inits = [
        onnx_tensor("W1_q", DT_INT8, [d_model, d_ff], struct.pack("<" + "b" * len(w1), *w1)),
        onnx_tensor("W2_q", DT_INT8, [d_ff, d_model], struct.pack("<" + "b" * len(w2), *w2)),
        onnx_tensor("s_w", DT_FLOAT, [], struct.pack("<f", 0.01)),
        onnx_tensor("zp_w", DT_INT8, [], struct.pack("<b", 0)),
    ]
    nodes = [
        onnx_node("DequantizeLinear", ["W1_q", "s_w", "zp_w"], ["W1_f"], name="dq1"),
        onnx_node("MatMul", ["X", "W1_f"], ["h1"], name="mm_up"),
        onnx_node("Relu", ["h1"], ["h1_act"], name="relu"),
        onnx_node("DequantizeLinear", ["W2_q", "s_w", "zp_w"], ["W2_f"], name="dq2"),
        onnx_node("MatMul", ["h1_act", "W2_f"], ["Y"], name="mm_down"),
    ]
    ins = [onnx_value_info("X", DT_FLOAT, ["T", d_model])]
    outs = [onnx_value_info("Y", DT_FLOAT, ["T", d_model])]
    return onnx_model("pip_0p8b_ffn_int8", nodes, ins, outs, inits, opset=19,
                      doc="Pip / Qwen3.5-0.8B scale Transformer FFN block (d=1024, d_ff=3072, INT8 QDQ weights) for Hexagon QNN / LiteRT")
