#!/usr/bin/env python3
"""Bounded, dependency-free audit of the checked-in GmsCore proto corpus."""
from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / "play-services-core-proto/src/main/proto"
EXPECTED_IMPORTS = {
    "checkin.proto": ["deviceconfig.proto"],
    "uploaddeviceconfig.proto": ["deviceconfig.proto"],
    "cryptauth/cryptauth_devicesync.proto": [
        "cryptauth/cryptauth_common.proto",
        "cryptauth/cryptauth_directive.proto",
    ],
    "cryptauth/cryptauth_directive.proto": ["cryptauth/cryptauth_common.proto"],
    "cryptauth/cryptauth_enrollment.proto": [
        "cryptauth/cryptauth_common.proto",
        "cryptauth/cryptauth_directive.proto",
    ],
}
EXPECTED_FILES = {
    "apitoken.proto", "appcert.proto", "auth.proto", "checkin.proto",
    "controlsettings.proto",
    "cryptauth/cryptauth_better_together_device_metadata.proto",
    "cryptauth/cryptauth_better_together_feature_metadata.proto",
    "cryptauth/cryptauth_client_app_metadata.proto",
    "cryptauth/cryptauth_common.proto", "cryptauth/cryptauth_devicesync.proto",
    "cryptauth/cryptauth_directive.proto", "cryptauth/cryptauth_enrollment.proto",
    "deviceconfig.proto", "familymanagement.proto", "games.proto", "gnots.proto",
    "help.proto", "locationsharingreporter/reporting.proto",
    "locationsharingreporter/user_location_frontend_service.proto", "mcs.proto",
    "potoken.proto", "registration.proto", "snapshot.proto", "uploaddeviceconfig.proto",
}


def matches(pattern: str, source: str) -> list[str]:
    return re.findall(pattern, source, flags=re.MULTILINE)


def main() -> int:
    if not ROOT.is_dir():
        print(f"ERROR: proto source directory not found: {ROOT}", file=sys.stderr)
        return 2

    files = sorted(p for p in ROOT.rglob("*.proto") if p.is_file())
    actual = {p.relative_to(ROOT).as_posix() for p in files}
    if actual != EXPECTED_FILES:
        print("ERROR: proto source inventory changed; review and update this audit.")
        print("Missing:", sorted(EXPECTED_FILES - actual))
        print("Unexpected:", sorted(actual - EXPECTED_FILES))
        return 1

    graph: dict[str, list[str]] = {}
    failed = False
    print(f"Auditing {len(files)} checked-in proto files")
    for path in files:
        rel = path.relative_to(ROOT).as_posix()
        source = path.read_text(encoding="utf-8")
        imports = matches(r'^\s*import\s+(?:(?:public|weak)\s+)?["\']([^"\']+)["\']\s*;', source)
        graph[rel] = imports
        expected = EXPECTED_IMPORTS.get(rel, [])
        if imports != expected:
            print(f"ERROR: import contract changed for {rel}: expected {expected}, got {imports}")
            failed = True
        for imported in imports:
            if not (ROOT / imported).is_file():
                print(f"ERROR: unresolved import in {rel}: {imported}")
                failed = True

        syntax = matches(r'^\s*syntax\s*=\s*["\']([^"\']+)["\']\s*;', source)
        edition = matches(r'^\s*edition\s*=\s*["\']([^"\']+)["\']\s*;', source)
        package = matches(r'^\s*package\s+([A-Za-z0-9_.]+)\s*;', source)
        services = matches(r'^\s*service\s+([A-Za-z0-9_]+)\s*\{', source)
        spdx = matches(r'^\s*\*?\s*SPDX-License-Identifier:\s*(.+?)\s*$', source[:2500])
        print(
            f"{rel}: syntax={syntax[0] if syntax else 'implicit proto2'}; "
            f"edition={edition[0] if edition else 'none'}; "
            f"package={','.join(package) or 'none'}; "
            f"services={','.join(services) or 'none'}; "
            f"spdx={','.join(spdx) or 'not declared in file header'}"
        )

    visiting: set[str] = set()
    visited: set[str] = set()

    def visit(node: str) -> bool:
        if node in visiting:
            print(f"ERROR: import cycle detected at {node}")
            return False
        if node in visited:
            return True
        visiting.add(node)
        ok = all(visit(dep) for dep in graph.get(node, []))
        visiting.remove(node)
        visited.add(node)
        return ok

    for node in graph:
        if not visit(node):
            failed = True

    if failed:
        return 1
    edge_count = sum(map(len, graph.values()))
    print(f"PASS: {len(files)} files, {edge_count} local import edges, no unresolved imports or cycles.")
    print("NOTE: SPDX output is inventory evidence, not legal approval or a complete provenance determination.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
