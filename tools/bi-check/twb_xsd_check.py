#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# DERPYbase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Validate a .twb (or a .tds, by wrapping its <datasource> in a minimal workbook) against Tableau's official XSD.

The XSD is published by Tableau at https://github.com/tableau/tableau-document-schemas (not vendored here).
It imports the `user` and `xml` namespaces without a schemaLocation, so this script supplies two small stubs.

Run:  python twb_xsd_check.py SCHEMA_DIR_OR_XSD FILE.twb|FILE.tds [...]
Needs lxml. A pass means "valid against the published schema", which is a static check: it doesn't prove Tableau
opens the file or shows the right numbers.
"""
import glob
import os
import sys
import tempfile

from lxml import etree

USER = """<xs:schema xmlns:xs="http://www.w3.org/2001/XMLSchema" targetNamespace="http://www.tableausoftware.com/xml/user">
  <xs:attributeGroup name="UserAttributes-AG"><xs:anyAttribute namespace="##targetNamespace" processContents="skip"/></xs:attributeGroup>
</xs:schema>"""
XML = """<xs:schema xmlns:xs="http://www.w3.org/2001/XMLSchema" targetNamespace="http://www.w3.org/XML/1998/namespace">
  <xs:attribute name="base" type="xs:anyURI"/><xs:attribute name="lang" type="xs:language"/><xs:attribute name="space" type="xs:NCName"/>
</xs:schema>"""


def load_schema(path):
    if os.path.isdir(path):
        path = sorted(glob.glob(os.path.join(path, "**", "twb_*.xsd"), recursive=True))[-1]
    tmp = tempfile.mkdtemp(prefix="twbxsd-")
    open(os.path.join(tmp, "user.xsd"), "w").write(USER)
    open(os.path.join(tmp, "xml.xsd"), "w").write(XML)
    src = open(path, encoding="utf-8").read()
    src = src.replace('<xs:import namespace="http://www.tableausoftware.com/xml/user"/>',
                      '<xs:import namespace="http://www.tableausoftware.com/xml/user" schemaLocation="user.xsd"/>')
    src = src.replace('<xs:import namespace="http://www.w3.org/XML/1998/namespace"/>',
                      '<xs:import namespace="http://www.w3.org/XML/1998/namespace" schemaLocation="xml.xsd"/>')
    p = os.path.join(tmp, "twb.xsd")
    open(p, "w", encoding="utf-8").write(src)
    return etree.XMLSchema(etree.parse(p)), os.path.basename(path)


def as_workbook(doc, version="26.3"):
    """A .tds root is <datasource>; the published XSD's only root is <workbook>, so wrap it."""
    root = doc.getroot()
    if root.tag == "workbook":
        return doc
    wb = etree.Element("workbook", {"version": version, "source-build": "0.0.0 (0000.0.0.0)", "original-version": version},
                       nsmap={"user": "http://www.tableausoftware.com/xml/user"})
    man = etree.SubElement(wb, "document-format-change-manifest")
    etree.SubElement(man, "ManifestByVersion")
    ds = etree.SubElement(wb, "datasources")
    ds.append(root)
    ed = etree.SubElement(wb, "explain-data", {"enabled-for-viewer": "true", "extreme-values-enabled-for-all": "true"})
    etree.SubElement(ed, "explanation-types")   # the published schema requires this element in every workbook
    return etree.ElementTree(wb)


def check(schema, path):
    doc = as_workbook(etree.parse(path))
    ok = schema.validate(doc)
    return ok, [str(e) for e in schema.error_log][:20]


if __name__ == "__main__":
    schema, name = load_schema(sys.argv[1])
    bad = 0
    for f in sys.argv[2:]:
        ok, errs = check(schema, f)
        print(("PASS " if ok else "FAIL ") + f + "  (" + name + ")")
        for e in errs:
            print("   ", e)
        bad += not ok
    sys.exit(1 if bad else 0)
