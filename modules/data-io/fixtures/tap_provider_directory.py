#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""A real Singer tap, built on Meltano's Singer SDK (singer-sdk, Apache-2.0), for the bring_in demo and tests.

An invented provider directory: the kind of system a team's provider-relations staff keep, delivered as a Singer
stream. It runs as its own process, exactly as a tap from the Meltano Hub would:

    python tap_provider_directory.py --config CONFIG.json | python ../bring_in.py plan singer:- OUT
Everything is invented.
"""
from singer_sdk import Stream, Tap
from singer_sdk import typing as th

ROWS = [  # names match the Heronwood warehouse's dim_provider: one specialty newer than the warehouse's, one new provider
    ("Copperbeech Regional Hospital", "Acute care hospital", "2021-01-01", True),
    ("Dr. Anika Sorell", "Family medicine", "2024-07-01", True),
    ("Dr. Lena Moravec", "Psychiatry", "2023-02-15", False),
    ("Dr. Selma Corrigan", "Interventional cardiology", "2025-10-01", True),
    ("Kestrel Dialysis Center", "Outpatient dialysis", "2022-09-01", True),
    ("Dr. Rowan Hesketh", "Endocrinology", "2026-03-01", True),
]


class ProviderDirectory(Stream):
    name = "provider_directory"
    primary_keys = ["provider_name"]
    replication_key = None
    schema = th.PropertiesList(
        th.Property("provider_name", th.StringType, required=True, description="Provider (billing name)"),
        th.Property("specialty", th.StringType, description="Specialty as the provider directory lists it"),
        th.Property("contracted_since", th.DateType, description="First day of the provider's current contract"),
        th.Property("accepting_new", th.BooleanType, description="Whether the provider accepts new members today"),
    ).to_dict()

    def get_records(self, context):
        for name, spec, since, accepting in ROWS:
            yield {"provider_name": name, "specialty": spec, "contracted_since": since, "accepting_new": accepting}


class TapProviderDirectory(Tap):
    name = "tap-provider-directory"
    config_jsonschema = th.PropertiesList(th.Property("note", th.StringType)).to_dict()

    def discover_streams(self):
        return [ProviderDirectory(self)]


if __name__ == "__main__":
    TapProviderDirectory.cli()
