# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""An invented team workbook for the lint's tests, written the way Tableau Desktop saves sheets: a data source with
calculated fields, and worksheets whose datasource-dependencies, column instances, marks, axis encodings and shelves
say what each sheet draws. Each sheet that should be flagged has a twin that shouldn't. Everything is invented.

  python team_workbook.py OUT.twb
"""
import sys

DS = "federated.0hx2kq1"
CALCS = {
    "Calculation_ratio": ("Paid per claim (row)", "[paid_amt] / [claim_count]"),
    "Calculation_ratio_ok": ("Paid per claim", "SUM([paid_amt]) / SUM([claim_count])"),
    "Calculation_lod": ("Paid per claim (fixed)", "{FIXED [payer_code] : SUM([paid_amt])} / [claim_count]"),
    "Calculation_lod_ok": ("Paid per claim, per payer", "{FIXED [payer_code] : SUM([paid_amt]) / SUM([claim_count])}"),
    "Calculation_cents": ("Paid (hundreds)", "[paid_amt] / 100 // a divisor that's a constant: still additive"),
    "Calculation_text": ("Payer label", '"per member / per month" + [payer_code]'),
    "Calculation_zn": ("Paid, blanks as zero", "ZN([paid_amt])"),
    "Calculation_nested": ("Paid, blanks as zero x 1", "[Calculation_zn] * 1"),
    "Calculation_ifnull": ("Allowed, blanks as zero", "IFNULL([allowed_amt], 0)"),
    "Calculation_ifnull_ok": ("Allowed or billed", "IFNULL([allowed_amt], [billed_amt])"),
    "Calculation_fx": ("Paid (EUR)", "[paid_amt] / [fx_rate]"),
    "Calculation_param": ("Paid (scaled)", "[paid_amt] / [Parameters].[Parameter 1]"),
    "Calculation_dim": ("Paid per plan year", "[paid_amt] / [plan_code]"),
    "Calculation_yoy": ("Paid change", "ZN(SUM([paid_amt])) - ZN(LOOKUP(SUM([paid_amt]), -1))"),
    "Calculation_tiny": ("Paid (thousands)", "[paid_amt] / (1e3)"),
}


def _col(name, caption, datatype, role, formula=None):
    calc = '\n          <calculation class="tableau" formula="%s" />' % _x(formula) if formula else ""
    end = ">%s\n        </column>" % calc if calc else " />"
    return '        <column caption="%s" datatype="%s" name="[%s]" role="%s" type="%s"%s' % (
        _x(caption), datatype, name, role, "quantitative" if role == "measure" else "nominal", end)


def _x(s):
    return s.replace("&", "&amp;").replace('"', "&quot;").replace("<", "&lt;").replace(">", "&gt;")


def _sheet(name, mark, rows, cols, instances, axis=None, extra_deps="", color=None, scale=None, wedge=None):
    deps = "\n".join('            <column-instance column="[%s]" derivation="%s" name="[%s]" pivot="key" type="%s"%s' % (
        c, d, n, t, ">\n              %s\n            </column-instance>" % tc if tc else " />") for c, d, n, t, tc in instances)
    cols_used = sorted({c for c, *_ in instances})
    decl = "\n".join(_col(c, CALCS[c][0], "real", "measure", CALCS[c][1]).replace("        ", "            ", 1) if c in CALCS else
                     '            <column datatype="%s" name="[%s]" role="%s" type="%s" />' % (
                         "real" if c.endswith(("amt", "rate")) or c == "claim_count" else "string", c,
                         "measure" if c.endswith(("amt", "rate")) or c == "claim_count" else "dimension",
                         "quantitative" if c.endswith(("amt", "rate")) or c == "claim_count" else "nominal") for c in cols_used)
    style = "\n        <style />"
    if axis:
        style = ('\n        <style>\n          <style-rule element="axis">\n            <encoding attr="space" class="0" field="%s" '
                 'field-type="quantitative" max="%s" min="%s" range-type="%s" scope="rows" type="space" />\n'
                 '          </style-rule>\n        </style>') % axis
    elif scale:
        style = ('\n        <style>\n          <style-rule element="axis">\n            <encoding attr="space" class="0" field="%s" '
                 'field-type="quantitative" scale="%s" scope="rows" type="space" />\n'
                 '          </style-rule>\n        </style>') % scale
    enc = ""
    if color or wedge:
        enc = "\n            <encodings>%s%s\n            </encodings>" % (
            '\n              <color column="%s" />' % _x(color) if color else "",
            '\n              <wedge-size column="%s" />' % _x(wedge) if wedge else "")
    return """    <worksheet name="%s">
      <table>
        <view>
          <datasources>
            <datasource caption="Claims (Heronwood)" name="%s" />
          </datasources>
          <datasource-dependencies datasource="%s">
%s
%s%s
          </datasource-dependencies>
          <aggregation value="true" />
        </view>%s
        <panes>
          <pane selection-relaxation-option="selection-relaxation-allow">
            <view>
              <breakdown value="auto" />
            </view>
            <mark class="%s" />%s
          </pane>
        </panes>
        <rows>%s</rows>
        <cols>%s</cols>
      </table>
      <simple-id uuid="{%s}" />
    </worksheet>""" % (_x(name), DS, DS, decl, deps, extra_deps, style, mark, enc, _x(rows), _x(cols), _uuid(name))


def _uuid(s):
    import uuid
    return str(uuid.uuid5(uuid.NAMESPACE_URL, "derpybase-lint:" + s)).upper()


import os as _os, sys as _sys  # Derpish fork (make_fork.py)
_dhome = [_d for _d in (_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "..", "modules", "derpish", "findings", "fork-repo"), _os.environ.get("DERPISH_FORK_HOME", "")) if _d and _os.path.isfile(_os.path.join(_d, "dfork.py"))]
if _dhome or _os.environ.get("DERPISH_FORK_STRICT"):
    _sys.path.insert(0, _dhome[0] if _dhome else "")
    import dfork as _dfork
else:
    class _dfork:
        said = staticmethod(lambda program, scope: (lambda f: f))
@_dfork.said("q()", "code/fork/modules/bi-lint/team_workbook")
def q(inst):
    return "[%s].[%s]" % (DS, inst)


PAYER = ("payer_code", "None", "none:payer_code:nk", "nominal", None)
SHEETS = [
    # (name, flagged rule or None, sheet)
    ("Paid per claim by payer", "L1", lambda: _sheet("Paid per claim by payer", "Bar", q("sum:Calculation_ratio:qk"), q("none:payer_code:nk"),
                                                     [PAYER, ("Calculation_ratio", "Sum", "sum:Calculation_ratio:qk", "quantitative", None)])),
    ("Paid per claim, averaged", "L1", lambda: _sheet("Paid per claim, averaged", "Bar", q("avg:Calculation_ratio:qk"), q("none:payer_code:nk"),
                                                      [PAYER, ("Calculation_ratio", "Avg", "avg:Calculation_ratio:qk", "quantitative", None)])),
    ("Paid per claim, ratio of sums", None, lambda: _sheet("Paid per claim, ratio of sums", "Bar", q("usr:Calculation_ratio_ok:qk"), q("none:payer_code:nk"),
                                                           [PAYER, ("Calculation_ratio_ok", "User", "usr:Calculation_ratio_ok:qk", "quantitative", None)])),
    ("Paid per claim, fixed", "L1", lambda: _sheet("Paid per claim, fixed", "Bar", q("sum:Calculation_lod:qk"), q("none:payer_code:nk"),
                                                   [PAYER, ("Calculation_lod", "Sum", "sum:Calculation_lod:qk", "quantitative", None)])),
    ("Paid per claim, per payer", None, lambda: _sheet("Paid per claim, per payer", "Bar", q("avg:Calculation_lod_ok:qk"), q("none:payer_code:nk"),
                                                       [PAYER, ("Calculation_lod_ok", "Avg", "avg:Calculation_lod_ok:qk", "quantitative", None)])),
    ("Paid in hundreds", None, lambda: _sheet("Paid in hundreds", "Bar", q("sum:Calculation_cents:qk"), q("none:payer_code:nk"),
                                              [PAYER, ("Calculation_cents", "Sum", "sum:Calculation_cents:qk", "quantitative", None)])),
    ("Share of members by plan", "L2", lambda: _sheet("Share of members by plan", "Pie", "", "",
                                                      [("plan_code", "None", "none:plan_code:nk", "nominal", None),
                                                       ("member_id", "CountD", "pcto:ctd:member_id:qk", "quantitative",
                                                        '<table-calc ordering-type="Rows" type="PctTotal" />')],
                                                      color=q("none:plan_code:nk"), wedge=q("pcto:ctd:member_id:qk"))),
    ("Share of members by plan, side by side", None, lambda: _sheet("Share of members by plan, side by side", "Bar", q("pcto:ctd:member_id:qk"), q("none:plan_code:nk"),
                                                                    [("plan_code", "None", "none:plan_code:nk", "nominal", None),
                                                                     ("member_id", "CountD", "pcto:ctd:member_id:qk", "quantitative",
                                                                      '<table-calc ordering-type="Rows" type="PctTotal" />')])),
    ("Members by plan", None, lambda: _sheet("Members by plan", "Bar", q("ctd:member_id:qk"), q("none:plan_code:nk"),
                                             [("plan_code", "None", "none:plan_code:nk", "nominal", None),
                                              ("member_id", "CountD", "ctd:member_id:qk", "quantitative", None)])),
    ("Share of paid by payer", None, lambda: _sheet("Share of paid by payer", "Bar", q("pcto:sum:paid_amt:qk"), q("none:payer_code:nk"),
                                                    [PAYER, ("paid_amt", "Sum", "pcto:sum:paid_amt:qk", "quantitative",
                                                             '<table-calc ordering-type="Rows" type="PctTotal" />')])),
    ("Share of paid by payer, pie", None, lambda: _sheet("Share of paid by payer, pie", "Pie", "", "",
                                                         [PAYER, ("paid_amt", "Sum", "pcto:sum:paid_amt:qk", "quantitative",
                                                                  '<table-calc ordering-type="Rows" type="PctTotal" />')],
                                                         color=q("none:payer_code:nk"), wedge=q("pcto:sum:paid_amt:qk"))),
    ("Paid by payer, zoomed", "L3", lambda: _sheet("Paid by payer, zoomed", "Bar", q("sum:paid_amt:qk"), q("none:payer_code:nk"),
                                                   [PAYER, ("paid_amt", "Sum", "sum:paid_amt:qk", "quantitative", None)],
                                                   axis=(q("sum:paid_amt:qk"), "320000", "100000", "fixed"))),
    ("Paid by payer, automatic, zoomed", "L3", lambda: _sheet("Paid by payer, automatic, zoomed", "Automatic", q("sum:paid_amt:qk"), q("none:payer_code:nk"),
                                                              [PAYER, ("paid_amt", "Sum", "sum:paid_amt:qk", "quantitative", None)],
                                                              axis=(q("sum:paid_amt:qk"), "320000", "100000", "fixedminuniformmax"))),
    ("Paid by year, automatic, zoomed", None, lambda: _sheet("Paid by year, automatic, zoomed", "Automatic", q("sum:paid_amt:qk"), q("yr:paid_date:ok"),
                                                             [("paid_date", "Year", "yr:paid_date:ok", "ordinal", None),
                                                              ("paid_amt", "Sum", "sum:paid_amt:qk", "quantitative", None)],
                                                             axis=(q("sum:paid_amt:qk"), "320000", "100000", "fixed"))),
    ("Paid by payer, log scale", "L3", lambda: _sheet("Paid by payer, log scale", "Bar", q("sum:paid_amt:qk"), q("none:payer_code:nk"),
                                                      [PAYER, ("paid_amt", "Sum", "sum:paid_amt:qk", "quantitative", None)],
                                                      scale=(q("sum:paid_amt:qk"), "log"))),
    ("Paid trend, zoomed", None, lambda: _sheet("Paid trend, zoomed", "Line", q("sum:paid_amt:qk"), q("none:payer_code:nk"),
                                                [PAYER, ("paid_amt", "Sum", "sum:paid_amt:qk", "quantitative", None)],
                                                axis=(q("sum:paid_amt:qk"), "320000", "100000", "fixed"))),
    ("Paid by payer, from zero", None, lambda: _sheet("Paid by payer, from zero", "Bar", q("sum:paid_amt:qk"), q("none:payer_code:nk"),
                                                      [PAYER, ("paid_amt", "Sum", "sum:paid_amt:qk", "quantitative", None)],
                                                      axis=(q("sum:paid_amt:qk"), "320000", "0", "fixed"))),
    ("Paid, blanks as zero", "L4", lambda: _sheet("Paid, blanks as zero", "Bar", q("sum:Calculation_zn:qk"), q("none:payer_code:nk"),
                                                  [PAYER, ("Calculation_zn", "Sum", "sum:Calculation_zn:qk", "quantitative", None)])),
    ("Paid, blanks as zero, one level down", "L4", lambda: _sheet("Paid, blanks as zero, one level down", "Bar", q("sum:Calculation_nested:qk"), q("none:payer_code:nk"),
                                                                  [PAYER, ("Calculation_nested", "Sum", "sum:Calculation_nested:qk", "quantitative", None)],
                                                                  extra_deps="\n" + _col("Calculation_zn", CALCS["Calculation_zn"][0], "real", "measure", CALCS["Calculation_zn"][1]))),
    ("Allowed, blanks as zero", "L4", lambda: _sheet("Allowed, blanks as zero", "Bar", q("sum:Calculation_ifnull:qk"), q("none:payer_code:nk"),
                                                     [PAYER, ("Calculation_ifnull", "Sum", "sum:Calculation_ifnull:qk", "quantitative", None)])),
    ("Allowed or billed", None, lambda: _sheet("Allowed or billed", "Bar", q("sum:Calculation_ifnull_ok:qk"), q("none:payer_code:nk"),
                                               [PAYER, ("Calculation_ifnull_ok", "Sum", "sum:Calculation_ifnull_ok:qk", "quantitative", None)])),
    ("Paid, blanks as zero, again", "L4", lambda: _sheet("Paid, blanks as zero, again", "Bar", q("sum:Calculation_zn:qk"), q("none:plan_code:nk"),
                                                         [("plan_code", "None", "none:plan_code:nk", "nominal", None),
                                                          ("Calculation_zn", "Sum", "sum:Calculation_zn:qk", "quantitative", None)])),
    ("Paid change year over year", None, lambda: _sheet("Paid change year over year", "Bar", q("usr:Calculation_yoy:qk"), q("none:payer_code:nk"),
                                                        [PAYER, ("Calculation_yoy", "User", "usr:Calculation_yoy:qk", "quantitative", None)])),
    ("Paid in euros", None, lambda: _sheet("Paid in euros", "Bar", q("sum:Calculation_fx:qk"), q("none:payer_code:nk"),
                                           [PAYER, ("Calculation_fx", "Sum", "sum:Calculation_fx:qk", "quantitative", None)])),
    ("Paid, scaled by a parameter", None, lambda: _sheet("Paid, scaled by a parameter", "Bar", q("sum:Calculation_param:qk"), q("none:payer_code:nk"),
                                                         [PAYER, ("Calculation_param", "Sum", "sum:Calculation_param:qk", "quantitative", None)])),
    ("Paid in thousands", None, lambda: _sheet("Paid in thousands", "Bar", q("sum:Calculation_tiny:qk"), q("none:payer_code:nk"),
                                               [PAYER, ("Calculation_tiny", "Sum", "sum:Calculation_tiny:qk", "quantitative", None)])),
    ("Paid per claim, only filtered", None, lambda: _sheet("Paid per claim, only filtered", "Bar", q("sum:paid_amt:qk"), q("none:payer_code:nk"),
                                                           [PAYER, ("paid_amt", "Sum", "sum:paid_amt:qk", "quantitative", None),
                                                            ("Calculation_ratio", "Sum", "sum:Calculation_ratio:qk", "quantitative", None)])),
]


def workbook(sheets=SHEETS):
    cols = [_col("paid_amt", "Paid", "real", "measure"), _col("allowed_amt", "Allowed", "real", "measure"),
            _col("billed_amt", "Billed", "real", "measure"), _col("claim_count", "Claims", "integer", "measure"),
            _col("payer_code", "Payer", "string", "dimension"), _col("plan_code", "Plan", "string", "dimension"),
            _col("member_id", "Member", "string", "dimension"), _col("fx_rate", "EUR per USD", "real", "measure"),
            _col("paid_date", "Paid date", "date", "dimension")]
    cols += [_col(k, cap, "string" if k == "Calculation_text" else "real", "dimension" if k == "Calculation_text" else "measure", f)
             for k, (cap, f) in CALCS.items()]
    return """<?xml version='1.0' encoding='utf-8' ?>
<workbook original-version="18.1" source-build="2026.2.0 (20262.26.0101.0000)" source-platform="win" version="18.1" xmlns:user="http://www.tableausoftware.com/xml/user">
  <datasources>
    <datasource caption="Claims (Heronwood)" inline="true" name="%s" version="18.1">
      <connection class="postgres" dbname="warehouse" odbc-native-protocol="" one-time-sql="" port="5432" schema="heronwood" server="warehouse.example" sslmode="" username="">
        <relation name="fct_claim" table="[heronwood].[fct_claim]" type="table" />
      </connection>
%s
    </datasource>
  </datasources>
  <worksheets>
%s
  </worksheets>
  <windows source-height="30">
%s
  </windows>
</workbook>
""" % (DS, "\n".join(cols), "\n".join(s() for _n, _r, s in sheets),
       "\n".join('    <window class="worksheet" name="%s">\n      <cards />\n      <simple-id uuid="{%s}" />\n    </window>' % (_x(n), _uuid("w" + n))
                 for n, _r, _s in sheets))


if __name__ == "__main__":
    with open(sys.argv[1], "w", encoding="utf-8") as f:
        f.write(workbook())
    print(sys.argv[1])
