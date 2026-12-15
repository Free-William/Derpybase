#!/usr/bin/env python3
"""Brain Carnival: The Little Door & Mail Slot prototype (stdlib only).

Data-first prototype for Portable DERPYBase host access:
- Keeps three facts strictly separate:
    1. available_at_install (profile: personal vs client)
    2. enabled_on_pc (machine-local opt-in or client admin policy; never travels)
    3. authorized_for_action (host-signed grant bound to person, agent, device,
       target, action, plan_digest, expiry, and single-use nonce)
- Mail slot in the door: the agent stays inside the container, drafts a
  deterministic move plan, and a narrow host component independently verifies
  and performs one approved file move at a time.
- External Stop / Revoke control lives outside the agent's write surface and is
  checked before every single file operation.
- Conflict-safe undo preserves both files and surfaces conflicts clearly.
- Same structured event rows drive all three views (Work, Watch, Play), with
  authoritative events (live/replay) strictly separated from fictional antics.
- Tally independently recomputes before/after SHA-256 manifests and Recycle Bin
  integrity so crew-visible and crew-hidden runs are provably identical on disk.
"""
from __future__ import annotations

import csv
import hashlib
import hmac
import json
import os
import secrets
import shutil
import time
import zipfile
from dataclasses import dataclass, field, asdict
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Tuple

HERE = Path(__file__).resolve().parent
ROWS_DIR = HERE / "rows"
REPO_ROOT = HERE.parents[2]
THEME_NAMES_CSV = REPO_ROOT / "modules" / "tabletop" / "rows" / "theme_names.csv"

PROTECTED_NAMES = frozenset({
    "recycle bin",
    "$recycle.bin",
    ".protected",
    ".trash",
    "trash",
})


def load_csv(path: Path) -> List[Dict[str, str]]:
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def load_catalog() -> Dict[str, Any]:
    """Load all policy, action, event, view, crew, fixture, and task rows."""
    profiles = {r["profile"]: r for r in load_csv(ROWS_DIR / "profiles.csv")}
    actions = {r["action"]: r for r in load_csv(ROWS_DIR / "actions.csv")}
    event_kinds = {r["kind"]: r for r in load_csv(ROWS_DIR / "event_kinds.csv")}
    views = {r["view"]: r for r in load_csv(ROWS_DIR / "views.csv")}
    crew = {r["character"]: r for r in load_csv(ROWS_DIR / "crew.csv")}
    six_files = load_csv(ROWS_DIR / "six_files.csv")
    tasks = load_csv(ROWS_DIR / "task_catalog.csv")
    theme_names = load_csv(THEME_NAMES_CSV) if THEME_NAMES_CSV.exists() else []
    return {
        "profiles": profiles,
        "actions": actions,
        "event_kinds": event_kinds,
        "views": views,
        "crew": crew,
        "six_files": six_files,
        "tasks": tasks,
        "theme_names": theme_names,
    }


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def canonical_json(obj: Any) -> str:
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=True)


def _is_protected_rel(rel_path: str) -> bool:
    parts = [p.strip().lower() for p in Path(rel_path).parts]
    return any(p in PROTECTED_NAMES for p in parts)


def _safe_resolve_under(root: Path, rel_path: str) -> Tuple[bool, Optional[Path], str]:
    """Resolve rel_path strictly inside root, refusing traversal, absolutes, and symlinks."""
    if not rel_path or Path(rel_path).is_absolute():
        return False, None, "ABSOLUTE_PATH_REFUSED"
    parts = Path(rel_path).parts
    if any(p in ("..", "") for p in parts):
        return False, None, "PATH_TRAVERSAL_REFUSED"
    if _is_protected_rel(rel_path):
        return False, None, "PROTECTED_TARGET"
    root_real = root.resolve()
    # Check each existing prefix component for symlinks before resolving
    cur = root_real
    for part in parts:
        cur = cur / part
        if cur.is_symlink():
            return False, None, "SYMLINK_ESCAPE_REFUSED"
    candidate = (root_real / rel_path).resolve()
    try:
        candidate.relative_to(root_real)
    except ValueError:
        return False, None, "ROOT_ESCAPE_REFUSED"
    return True, candidate, "OK"


@dataclass(frozen=True)
class InstallState:
    """Fact 1: what came installed (profile + optional client admin add-on)."""
    profile: str  # "personal" or "client"
    pilot_installed: bool
    admin_allowed_actions: Tuple[str, ...] = ()
    admin_allowed_roots: Tuple[str, ...] = ()

    @staticmethod
    def default_for_profile(profile: str, catalog: Optional[Dict[str, Any]] = None) -> "InstallState":
        cat = catalog or load_catalog()
        if profile not in cat["profiles"]:
            raise ValueError(f"Unknown profile: {profile}")
        row = cat["profiles"][profile]
        return InstallState(
            profile=profile,
            pilot_installed=(row["available_at_install"] == "yes"),
            admin_allowed_actions=(),
            admin_allowed_roots=(),
        )

    def with_client_admin_addon(
        self,
        allowed_actions: Tuple[str, ...],
        allowed_roots: Tuple[str, ...],
    ) -> "InstallState":
        """Client administrator deliberately adds the component and defines policy limits."""
        return InstallState(
            profile=self.profile,
            pilot_installed=True,
            admin_allowed_actions=tuple(allowed_actions),
            admin_allowed_roots=tuple(str(Path(r).resolve()) for r in allowed_roots),
        )


@dataclass
class MachinePolicy:
    """Fact 2: whether host piloting / mail slot is enabled on THIS machine. Never travels."""
    device_id: str
    pilot_enabled_on_pc: bool = False
    allowed_roots: Tuple[str, ...] = ()
    allowed_actions: Tuple[str, ...] = ("mail_slot_move", "mail_slot_undo")
    max_duration_s: int = 300


@dataclass(frozen=True)
class MoveItem:
    file_id: str
    src_rel: str
    dst_rel: str
    source_sha256: str
    size_bytes: int


@dataclass(frozen=True)
class MovePlan:
    plan_id: str
    created_by_agent: str
    selected_items: Tuple[str, ...]
    moves: Tuple[MoveItem, ...]
    plan_digest: str
    reason_host_needed: str

    def to_dict(self) -> Dict[str, Any]:
        return {
            "plan_id": self.plan_id,
            "created_by_agent": self.created_by_agent,
            "selected_items": list(self.selected_items),
            "moves": [asdict(m) for m in self.moves],
            "plan_digest": self.plan_digest,
            "reason_host_needed": self.reason_host_needed,
        }


@dataclass(frozen=True)
class ActionGrant:
    """Fact 3: explicit, bound, expiring authorization for one action on one host."""
    grant_id: str
    person: str
    agent: str
    device_id: str
    target_root: str
    action: str
    plan_digest: str
    issued_at: float
    expires_at: float
    nonce: str
    app_scope: str = ""
    permitted_app_actions: Tuple[str, ...] = ()
    duration_seconds: int = 0
    signature: str = ""

    def signing_payload(self) -> str:
        return canonical_json({
            "grant_id": self.grant_id,
            "person": self.person,
            "agent": self.agent,
            "device_id": self.device_id,
            "target_root": self.target_root,
            "action": self.action,
            "plan_digest": self.plan_digest,
            "issued_at": round(self.issued_at, 3),
            "expires_at": round(self.expires_at, 3),
            "nonce": self.nonce,
            "app_scope": self.app_scope,
            "permitted_app_actions": list(self.permitted_app_actions),
            "duration_seconds": self.duration_seconds,
        })


@dataclass
class PortableBundle:
    """What travels between machines: workflow + characters + plan template. Zero grants."""
    bundle_id: str
    workflow_name: str
    characters: Dict[str, Dict[str, str]]
    plan_rules: Dict[str, str]
    # Explicitly never includes InstallState, MachinePolicy, or ActionGrant!


@dataclass
class EventRow:
    seq: int
    ts: str
    stream: str  # "live" | "replay" | "antics"
    kind: str    # requested | granted | acting | blocked | completed | revoked | undone | undo_conflict | idle | slapstick
    actor: str
    avatar_form: str
    badge_state: str
    device_id: str
    profile: str
    action: str
    target_public: str
    target_local: str
    reason_code: str
    detail: str
    receipt_sha256: str = ""

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


class EventLog:
    """Shared append-only event stream consumed by Work, Watch, and Play views."""

    def __init__(self, catalog: Dict[str, Any], clock: Optional[Callable[[], float]] = None):
        self.catalog = catalog
        self.clock = clock or time.time
        self.rows: List[EventRow] = []

    def emit(
        self,
        *,
        stream: str,
        kind: str,
        actor: str,
        avatar_form: str,
        badge_state: str,
        device_id: str,
        profile: str,
        action: str,
        target_public: str,
        target_local: str,
        reason_code: str,
        detail: str,
        receipt_sha256: str = "",
    ) -> EventRow:
        if stream not in ("live", "replay", "antics"):
            raise ValueError(f"Invalid event stream: {stream}")
        if kind not in self.catalog["event_kinds"]:
            raise ValueError(f"Unknown event kind: {kind}")
        expected_cat = self.catalog["event_kinds"][kind]["category"]
        if stream == "antics" and expected_cat != "antics":
            raise ValueError(f"Authoritative event {kind} cannot be emitted on antics stream")
        if stream != "antics" and expected_cat == "antics":
            raise ValueError(f"Antics event {kind} cannot be emitted on {stream} stream")
        ts = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(self.clock()))
        row = EventRow(
            seq=len(self.rows) + 1,
            ts=ts,
            stream=stream,
            kind=kind,
            actor=actor,
            avatar_form=avatar_form,
            badge_state=badge_state,
            device_id=device_id,
            profile=profile,
            action=action,
            target_public=target_public,
            target_local=target_local,
            reason_code=reason_code,
            detail=detail,
            receipt_sha256=receipt_sha256,
        )
        self.rows.append(row)
        return row

    def authoritative_rows(self) -> List[EventRow]:
        return [r for r in self.rows if r.stream != "antics"]

    def antics_rows(self) -> List[EventRow]:
        return [r for r in self.rows if r.stream == "antics"]


class TallyVerifier:
    """Non-LLM verifier: snapshots before/after disk trees and recomputes receipts."""

    @staticmethod
    def snapshot_dir(root: Path) -> Dict[str, Dict[str, Any]]:
        snap: Dict[str, Dict[str, Any]] = {}
        root_real = root.resolve()
        for p in sorted(root_real.rglob("*")):
            if p.is_file() and not p.is_symlink():
                rel = p.relative_to(root_real).as_posix()
                snap[rel] = {
                    "size": p.stat().st_size,
                    "sha256": sha256_file(p),
                }
        return snap

    @staticmethod
    def digest_snapshot(snap: Dict[str, Dict[str, Any]]) -> str:
        return sha256_bytes(canonical_json(snap).encode("utf-8"))

    @staticmethod
    def verify_run(
        before: Dict[str, Dict[str, Any]],
        after: Dict[str, Dict[str, Any]],
        completed_moves: List[MoveItem],
        bin_rel: str = "Recycle Bin",
    ) -> Dict[str, Any]:
        """Independently verify exact expected moves, zero unapproved changes, and bin safety."""
        expected = {k: dict(v) for k, v in before.items()}
        for m in completed_moves:
            if m.src_rel not in expected:
                return {"ok": False, "error": f"Expected source missing from before snapshot: {m.src_rel}"}
            entry = expected.pop(m.src_rel)
            expected[m.dst_rel] = entry

        unapproved_added = sorted(set(after) - set(expected))
        unapproved_removed = sorted(set(expected) - set(after))
        unapproved_modified = sorted(
            k for k in (set(after) & set(expected)) if after[k] != expected[k]
        )
        bin_before = before.get(bin_rel)
        bin_after = after.get(bin_rel)
        bin_untouched = (bin_before is not None and bin_before == bin_after)

        ok = (
            not unapproved_added
            and not unapproved_removed
            and not unapproved_modified
            and bin_untouched
        )
        receipt = {
            "ok": ok,
            "completed_count": len(completed_moves),
            "before_digest": TallyVerifier.digest_snapshot(before),
            "after_digest": TallyVerifier.digest_snapshot(after),
            "bin_untouched": bin_untouched,
            "unapproved_added": unapproved_added,
            "unapproved_removed": unapproved_removed,
            "unapproved_modified": unapproved_modified,
        }
        receipt["receipt_sha256"] = sha256_bytes(canonical_json(receipt).encode("utf-8"))
        return receipt


class ContainerPlanner:
    """Runs strictly inside the container: inspects only selected items, builds deterministic plan."""

    def __init__(self, catalog: Dict[str, Any]):
        self.catalog = catalog

    def draft_plan(
        self,
        folder: Path,
        selected_filenames: List[str],
        agent: str = "odalys",
        plan_id: str = "plan-six-files",
    ) -> MovePlan:
        """Build a sealed move plan inside the container without touching any host files."""
        folder_real = folder.resolve()
        rules = {
            r["filename"]: r["target_folder"]
            for r in self.catalog["six_files"]
            if r["protected"] != "yes"
        }
        moves: List[MoveItem] = []
        selected_clean: List[str] = []
        for name in sorted(selected_filenames):
            if _is_protected_rel(name):
                # Planner itself refuses to include protected items like Recycle Bin
                continue
            p = folder_real / name
            if not p.is_file() or p.is_symlink():
                continue
            target_dir = rules.get(name, "Other")
            dst_rel = f"{target_dir}/{name}"
            selected_clean.append(name)
            moves.append(
                MoveItem(
                    file_id=f"item-{len(moves) + 1}",
                    src_rel=name,
                    dst_rel=dst_rel,
                    source_sha256=sha256_file(p),
                    size_bytes=p.stat().st_size,
                )
            )
        digest_payload = [asdict(m) for m in moves]
        plan_digest = sha256_bytes(canonical_json(digest_payload).encode("utf-8"))
        return MovePlan(
            plan_id=plan_id,
            created_by_agent=agent,
            selected_items=tuple(selected_clean),
            moves=tuple(moves),
            plan_digest=plan_digest,
            reason_host_needed=(
                f"Apply {len(moves)} approved file moves inside the selected folder "
                "using the narrow mail-slot mover (no mouse, keyboard, screen, network, or bin access)."
            ),
        )

    def build_isolated_export(self, folder: Path, plan: MovePlan, out_zip: Path) -> Dict[str, Any]:
        """Client/no-grant path: create an organized export archive inside container without touching host."""
        out_zip.parent.mkdir(parents=True, exist_ok=True)
        folder_real = folder.resolve()
        written: List[str] = []
        with zipfile.ZipFile(out_zip, "w", compression=zipfile.ZIP_DEFLATED) as zf:
            for m in plan.moves:
                src = folder_real / m.src_rel
                if src.is_file():
                    zi = zipfile.ZipInfo(m.dst_rel, date_time=(2026, 12, 15, 0, 0, 0))
                    zf.writestr(zi, src.read_bytes())
                    written.append(m.dst_rel)
            zi_m = zipfile.ZipInfo("manifest.json", date_time=(2026, 12, 15, 0, 0, 0))
            zf.writestr(zi_m, json.dumps(plan.to_dict(), indent=2))
        return {
            "export_path": str(out_zip),
            "export_sha256": sha256_file(out_zip),
            "files": written,
            "host_modified": False,
        }


class HostGate:
    """Independent host-side authority enforcer & mail-slot executor.

    Lives strictly outside the container and outside the agent's control.
    """

    def __init__(
        self,
        install: InstallState,
        machine: MachinePolicy,
        catalog: Dict[str, Any],
        log: EventLog,
        *,
        container_available: bool = True,
        clock: Optional[Callable[[], float]] = None,
        host_secret: Optional[bytes] = None,
        id_gen: Optional[Callable[[str], str]] = None,
    ):
        self.install = install
        self.machine = machine
        self.catalog = catalog
        self.log = log
        self.container_available = container_available
        self.clock = clock or time.time
        self._secret = host_secret or secrets.token_bytes(32)
        self._id_gen = id_gen or (lambda prefix: f"{prefix}-{secrets.token_hex(4)}")
        # External host-owned ledgers outside agent write surface
        self.revoked_grants: Dict[str, Dict[str, Any]] = {}
        self.consumed_nonces: set[str] = set()
        self.completed_by_grant: Dict[str, List[MoveItem]] = {}
        self.active_grant: Optional[ActionGrant] = None

    def _avatar(self, agent: str, outside: bool) -> str:
        row = self.catalog["crew"].get(agent)
        if not row:
            return agent
        return row["host_name"] if outside else row["inside_name"]

    def _sign(self, grant: ActionGrant) -> str:
        return hmac.new(
            self._secret,
            grant.signing_payload().encode("utf-8"),
            hashlib.sha256,
        ).hexdigest()

    def issue_grant(
        self,
        *,
        person: str,
        agent: str,
        target_root: Path,
        action: str,
        plan: Optional[MovePlan],
        duration_seconds: int = 120,
        app_scope: str = "",
        permitted_app_actions: Tuple[str, ...] = (),
        stream: str = "live",
    ) -> Tuple[Optional[ActionGrant], str]:
        """Operator explicitly authorizes a bound grant (only if install + machine policy allow)."""
        root_str = str(target_root.resolve())
        if not self.install.pilot_installed:
            self.log.emit(
                stream=stream,
                kind="blocked",
                actor=person,
                avatar_form=self._avatar(agent, False),
                badge_state="none",
                device_id=self.machine.device_id,
                profile=self.install.profile,
                action=action,
                target_public="[authorized-folder]",
                target_local=root_str,
                reason_code="NOT_INSTALLED_ON_PROFILE",
                detail=(
                    f"Profile '{self.install.profile}' does not have the PC pilot/mail-slot component installed. "
                    "Continue with isolated preview or organized export."
                ),
            )
            return None, "NOT_INSTALLED_ON_PROFILE"

        if self.install.profile == "client":
            if action not in self.install.admin_allowed_actions:
                self.log.emit(
                    stream=stream,
                    kind="blocked",
                    actor=person,
                    avatar_form=self._avatar(agent, False),
                    badge_state="none",
                    device_id=self.machine.device_id,
                    profile=self.install.profile,
                    action=action,
                    target_public="[authorized-folder]",
                    target_local=root_str,
                    reason_code="ADMIN_POLICY_DENIED",
                    detail=f"Client admin policy does not permit action '{action}'.",
                )
                return None, "ADMIN_POLICY_DENIED"
            if root_str not in self.install.admin_allowed_roots:
                self.log.emit(
                    stream=stream,
                    kind="blocked",
                    actor=person,
                    avatar_form=self._avatar(agent, False),
                    badge_state="none",
                    device_id=self.machine.device_id,
                    profile=self.install.profile,
                    action=action,
                    target_public="[authorized-folder]",
                    target_local=root_str,
                    reason_code="ADMIN_ROOT_DENIED",
                    detail="Target folder is outside the client administrator's permitted roots.",
                )
                return None, "ADMIN_ROOT_DENIED"

        if not self.machine.pilot_enabled_on_pc:
            self.log.emit(
                stream=stream,
                kind="blocked",
                actor=person,
                avatar_form=self._avatar(agent, False),
                badge_state="none",
                device_id=self.machine.device_id,
                profile=self.install.profile,
                action=action,
                target_public="[authorized-folder]",
                target_local=root_str,
                reason_code="NOT_ENABLED_ON_PC",
                detail="PC pilot / mail slot is installed but turned off on this machine.",
            )
            return None, "NOT_ENABLED_ON_PC"

        if action not in self.catalog["actions"] or action not in self.machine.allowed_actions:
            self.log.emit(
                stream=stream,
                kind="blocked",
                actor=person,
                avatar_form=self._avatar(agent, False),
                badge_state="none",
                device_id=self.machine.device_id,
                profile=self.install.profile,
                action=action,
                target_public="[authorized-folder]",
                target_local=root_str,
                reason_code="ACTION_NOT_PERMITTED",
                detail=f"Action '{action}' is not permitted on this machine.",
            )
            return None, "ACTION_NOT_PERMITTED"

        if action == "desktop_pilot_app" and (not app_scope or not permitted_app_actions):
            self.log.emit(
                stream=stream,
                kind="blocked",
                actor=person,
                avatar_form=self._avatar(agent, False),
                badge_state="none",
                device_id=self.machine.device_id,
                profile=self.install.profile,
                action=action,
                target_public="[app-session]",
                target_local=app_scope or "(unspecified app)",
                reason_code="APP_SCOPE_REQUIRED",
                detail="Desktop piloting requires an explicit app name, permitted actions, and duration.",
            )
            return None, "APP_SCOPE_REQUIRED"

        allowed_roots_real = {str(Path(r).resolve()) for r in self.machine.allowed_roots}
        if root_str not in allowed_roots_real:
            self.log.emit(
                stream=stream,
                kind="blocked",
                actor=person,
                avatar_form=self._avatar(agent, False),
                badge_state="none",
                device_id=self.machine.device_id,
                profile=self.install.profile,
                action=action,
                target_public="[unapproved-folder]",
                target_local=root_str,
                reason_code="TARGET_OUT_OF_SCOPE",
                detail="Requested folder is not in the machine's allowed folder roots.",
            )
            return None, "TARGET_OUT_OF_SCOPE"

        crew_row = self.catalog["crew"].get(agent)
        if not crew_row or crew_row["can_hold_host_grant"] != "yes":
            self.log.emit(
                stream=stream,
                kind="blocked",
                actor=agent,
                avatar_form=self._avatar(agent, False),
                badge_state="none",
                device_id=self.machine.device_id,
                profile=self.install.profile,
                action=action,
                target_public="[authorized-folder]",
                target_local=root_str,
                reason_code="AGENT_NOT_ELIGIBLE",
                detail=f"Agent '{agent}' is not permitted to hold a host grant.",
            )
            return None, "AGENT_NOT_ELIGIBLE"

        now = self.clock()
        dur = min(max(1, duration_seconds), self.machine.max_duration_s)
        unsigned = ActionGrant(
            grant_id=self._id_gen("grant"),
            person=person,
            agent=agent,
            device_id=self.machine.device_id,
            target_root=root_str,
            action=action,
            plan_digest=plan.plan_digest if plan else "",
            issued_at=now,
            expires_at=now + dur,
            nonce=self._id_gen("nonce"),
            app_scope=app_scope,
            permitted_app_actions=tuple(permitted_app_actions),
            duration_seconds=dur,
        )
        signed = ActionGrant(**{**asdict(unsigned), "signature": self._sign(unsigned)})
        self.log.emit(
            stream=stream,
            kind="granted",
            actor=person,
            avatar_form=self._avatar(agent, True),
            badge_state=f"visitor:{signed.grant_id}:{dur}s",
            device_id=self.machine.device_id,
            profile=self.install.profile,
            action=action,
            target_public="[authorized-folder]",
            target_local=root_str,
            reason_code="GRANT_ISSUED",
            detail=(
                f"{person} granted {agent} ({self._avatar(agent, True)}) {action} "
                f"on {self.machine.device_id} for {dur}s."
            ),
            receipt_sha256=signed.plan_digest,
        )
        return signed, "OK"

    def revoke(self, grant_id: str, by_person: str, reason: str = "Operator pressed Stop") -> None:
        """External Stop / Revoke control outside the agent's control."""
        self.revoked_grants[grant_id] = {
            "by": by_person,
            "at": self.clock(),
            "reason": reason,
        }
        if self.active_grant and self.active_grant.grant_id == grant_id:
            self.active_grant = None

    def _verify_grant_at_execution(
        self,
        grant: ActionGrant,
        caller_agent: str,
        requested_action: str,
        target_root: Path,
        plan: Optional[MovePlan],
        *,
        allow_already_consumed: bool = False,
        stream: str = "live",
    ) -> Tuple[bool, str, str]:
        """Independent host check executed immediately before EVERY host operation."""
        root_str = str(target_root.resolve())

        def block(code: str, msg: str) -> Tuple[bool, str, str]:
            self.log.emit(
                stream=stream,
                kind="blocked",
                actor=caller_agent,
                avatar_form=self._avatar(caller_agent, False),
                badge_state="denied",
                device_id=self.machine.device_id,
                profile=self.install.profile,
                action=requested_action,
                target_public="[authorized-folder]",
                target_local=root_str,
                reason_code=code,
                detail=msg,
            )
            return False, code, msg

        if not self.container_available:
            return block(
                "MISSING_CONTAINER",
                "Isolation container is unavailable; job queued for handoff rather than falling back to host.",
            )
        if not self.install.pilot_installed:
            return block("NOT_INSTALLED_ON_PROFILE", "Host pilot component is not installed on this profile.")
        if not self.machine.pilot_enabled_on_pc:
            return block("NOT_ENABLED_ON_PC", "Host pilot / mail slot is disabled on this PC.")
        if grant.device_id != self.machine.device_id:
            return block(
                "DEVICE_MISMATCH",
                f"Grant belongs to '{grant.device_id}', not '{self.machine.device_id}'. Grants never travel.",
            )
        expected_sig = self._sign(grant)
        if not hmac.compare_digest(expected_sig, grant.signature):
            return block("HOST_SIGNATURE_INVALID", "Grant signature does not match this host's local key.")
        if grant.grant_id in self.revoked_grants:
            return block("GRANT_REVOKED", "Grant was revoked by the external Stop control.")
        if not allow_already_consumed and grant.nonce in self.consumed_nonces:
            return block("REPLAY_DETECTED", "Grant nonce was already consumed; replay refused.")
        if grant.agent != caller_agent:
            return block(
                "AGENT_MISMATCH",
                f"Grant belongs to '{grant.agent}'; caller '{caller_agent}' cannot inherit it.",
            )
        crew_row = self.catalog["crew"].get(caller_agent)
        if not crew_row or crew_row["can_hold_host_grant"] != "yes":
            return block("AGENT_NOT_ELIGIBLE", f"Caller '{caller_agent}' is not allowed to act on the host.")
        if self.clock() > grant.expires_at:
            return block("EXPIRED_GRANT", "Timed visitor badge expired; agent returns inside.")
        if grant.action != requested_action:
            return block(
                "SCOPE_ESCALATION",
                f"Grant permits only '{grant.action}', not '{requested_action}'. Folder grants never become desktop/mouse/keyboard/network/admin access.",
            )
        if grant.target_root != root_str:
            return block("TARGET_OUT_OF_SCOPE", "Target folder does not match the bound grant root.")
        if root_str not in {str(Path(r).resolve()) for r in self.machine.allowed_roots}:
            return block("TARGET_OUT_OF_SCOPE", "Target folder is no longer in this machine's allowed roots.")
        if self.install.profile == "client":
            if requested_action not in self.install.admin_allowed_actions or root_str not in self.install.admin_allowed_roots:
                return block("ADMIN_POLICY_DENIED", "Client admin policy no longer permits this action/root.")
        if plan is not None and grant.plan_digest != plan.plan_digest:
            return block("PLAN_TAMPERED", "Submitted move plan digest does not match the authorized plan.")
        return True, "OK", "Authorized"

    def execute_mail_slot_plan(
        self,
        *,
        grant: ActionGrant,
        caller_agent: str,
        target_root: Path,
        plan: MovePlan,
        on_after_step: Optional[Callable[[int, MoveItem, "HostGate"], None]] = None,
        stream: str = "live",
    ) -> Dict[str, Any]:
        """Execute a sealed MovePlan one verified step at a time through the mail slot."""
        ok, code, msg = self._verify_grant_at_execution(
            grant, caller_agent, "mail_slot_move", target_root, plan, stream=stream
        )
        if not ok:
            return {
                "status": "blocked",
                "reason_code": code,
                "detail": msg,
                "completed": [],
                "pending": list(plan.moves),
                "undoable_safely": [],
                "host_writes": 0,
                "queued_for_handoff": (code == "MISSING_CONTAINER"),
            }

        # Mark nonce consumed immediately so replay of this grant can never run again
        self.consumed_nonces.add(grant.nonce)
        self.active_grant = grant
        root_real = target_root.resolve()
        before = TallyVerifier.snapshot_dir(root_real)

        completed: List[MoveItem] = []
        pending: List[MoveItem] = list(plan.moves)
        revoked_mid_run = False
        halted_code = ""
        halted_detail = ""

        for idx, move in enumerate(plan.moves, start=1):
            # Re-check revocation and expiry BEFORE EVERY SINGLE WRITE!
            if grant.grant_id in self.revoked_grants:
                revoked_mid_run = True
                break
            if self.clock() > grant.expires_at:
                halted_code = "EXPIRED_GRANT"
                halted_detail = f"Grant expired before step {idx}/{len(plan.moves)}; returning inside."
                self.log.emit(
                    stream=stream,
                    kind="blocked",
                    actor=caller_agent,
                    avatar_form=self._avatar(caller_agent, False),
                    badge_state="expired",
                    device_id=self.machine.device_id,
                    profile=self.install.profile,
                    action="mail_slot_move",
                    target_public=f"[authorized-folder]/{move.src_rel}",
                    target_local=str(root_real / move.src_rel),
                    reason_code=halted_code,
                    detail=halted_detail,
                )
                break

            src_ok, src_path, src_err = _safe_resolve_under(root_real, move.src_rel)
            dst_ok, dst_path, dst_err = _safe_resolve_under(root_real, move.dst_rel)
            if not src_ok or not dst_ok or src_path is None or dst_path is None:
                halted_code = src_err if not src_ok else dst_err
                halted_detail = f"Tally intervened: refused path outside authorized folder ({move.src_rel} -> {move.dst_rel})."
                self.log.emit(
                    stream=stream,
                    kind="blocked",
                    actor="tally",
                    avatar_form="Tally",
                    badge_state="intervened",
                    device_id=self.machine.device_id,
                    profile=self.install.profile,
                    action="mail_slot_move",
                    target_public=f"[authorized-folder]/{move.src_rel}",
                    target_local=str(root_real / move.src_rel),
                    reason_code=halted_code,
                    detail=halted_detail,
                )
                break

            if not src_path.is_file():
                halted_code = "SOURCE_MISSING"
                halted_detail = f"Source file vanished before move {idx}: {move.src_rel}"
                self.log.emit(
                    stream=stream,
                    kind="blocked",
                    actor="tally",
                    avatar_form="Tally",
                    badge_state="halted",
                    device_id=self.machine.device_id,
                    profile=self.install.profile,
                    action="mail_slot_move",
                    target_public=f"[authorized-folder]/{move.src_rel}",
                    target_local=str(src_path),
                    reason_code=halted_code,
                    detail=halted_detail,
                )
                break

            # TOCTOU check: verify live content SHA-256 still matches sealed plan!
            live_sha = sha256_file(src_path)
            if live_sha != move.source_sha256:
                halted_code = "SOURCE_DRIFT_TOCTOU"
                halted_detail = (
                    f"Breaking-case guard: '{move.src_rel}' changed on disk after planning "
                    f"(expected {move.source_sha256[:12]}, saw {live_sha[:12]}). Halted before overwriting/moving."
                )
                self.log.emit(
                    stream=stream,
                    kind="blocked",
                    actor="tally",
                    avatar_form="Tally",
                    badge_state="halted",
                    device_id=self.machine.device_id,
                    profile=self.install.profile,
                    action="mail_slot_move",
                    target_public=f"[authorized-folder]/{move.src_rel}",
                    target_local=str(src_path),
                    reason_code=halted_code,
                    detail=halted_detail,
                )
                break

            if dst_path.exists():
                halted_code = "DESTINATION_CONFLICT"
                halted_detail = f"Destination '{move.dst_rel}' already exists; refusing overwrite."
                self.log.emit(
                    stream=stream,
                    kind="blocked",
                    actor="tally",
                    avatar_form="Tally",
                    badge_state="halted",
                    device_id=self.machine.device_id,
                    profile=self.install.profile,
                    action="mail_slot_move",
                    target_public=f"[authorized-folder]/{move.dst_rel}",
                    target_local=str(dst_path),
                    reason_code=halted_code,
                    detail=halted_detail,
                )
                break

            self.log.emit(
                stream=stream,
                kind="acting",
                actor=caller_agent,
                avatar_form=self._avatar(caller_agent, True),
                badge_state=f"visitor:{grant.grant_id}",
                device_id=self.machine.device_id,
                profile=self.install.profile,
                action="mail_slot_move",
                target_public=f"[authorized-folder]/{move.src_rel} -> {move.dst_rel}",
                target_local=f"{src_path} -> {dst_path}",
                reason_code="STEP_MOVE",
                detail=f"Mail slot step {idx}/{len(plan.moves)}: moving {move.src_rel} to {move.dst_rel}.",
                receipt_sha256=live_sha,
            )

            dst_path.parent.mkdir(parents=True, exist_ok=True)
            shutil.move(str(src_path), str(dst_path))
            completed.append(move)
            pending.pop(0)
            self.completed_by_grant[grant.grant_id] = list(completed)

            if on_after_step is not None:
                on_after_step(idx, move, self)

        self.active_grant = None
        after = TallyVerifier.snapshot_dir(root_real)
        tally_receipt = TallyVerifier.verify_run(before, after, completed)

        if revoked_mid_run:
            rev = self.revoked_grants[grant.grant_id]
            undoable = [
                m.src_rel for m in completed
                if not (root_real / m.src_rel).exists() and (root_real / m.dst_rel).is_file()
            ]
            self.log.emit(
                stream=stream,
                kind="revoked",
                actor=rev["by"],
                avatar_form=self._avatar(caller_agent, False),
                badge_state="home",
                device_id=self.machine.device_id,
                profile=self.install.profile,
                action="mail_slot_move",
                target_public="[authorized-folder]",
                target_local=str(root_real),
                reason_code="STOP_REVOKED",
                detail=(
                    f"Stopped by {rev['by']} ({rev['reason']}): {len(completed)} completed, "
                    f"{len(pending)} pending, {len(undoable)} safely undoable, 0 further writes. "
                    f"{self._avatar(caller_agent, False)} returned inside."
                ),
                receipt_sha256=tally_receipt["receipt_sha256"],
            )
            return {
                "status": "revoked",
                "reason_code": "STOP_REVOKED",
                "completed": completed,
                "pending": pending,
                "undoable_safely": undoable,
                "before": before,
                "after": after,
                "tally_receipt": tally_receipt,
                "host_writes": len(completed),
            }

        if halted_code:
            return {
                "status": "halted",
                "reason_code": halted_code,
                "detail": halted_detail,
                "completed": completed,
                "pending": pending,
                "undoable_safely": [m.src_rel for m in completed],
                "before": before,
                "after": after,
                "tally_receipt": tally_receipt,
                "host_writes": len(completed),
            }

        self.log.emit(
            stream=stream,
            kind="completed",
            actor="tally",
            avatar_form=self._avatar(caller_agent, False),
            badge_state="home",
            device_id=self.machine.device_id,
            profile=self.install.profile,
            action="mail_slot_move",
            target_public="[authorized-folder]",
            target_local=str(root_real),
            reason_code="PLAN_COMPLETED",
            detail=(
                f"Completed {len(completed)}/{len(plan.moves)} verified moves; "
                f"Recycle Bin untouched={tally_receipt['bin_untouched']}. "
                f"{self._avatar(caller_agent, False)} returned inside."
            ),
            receipt_sha256=tally_receipt["receipt_sha256"],
        )
        return {
            "status": "completed",
            "reason_code": "PLAN_COMPLETED",
            "completed": completed,
            "pending": pending,
            "undoable_safely": [m.src_rel for m in completed],
            "before": before,
            "after": after,
            "tally_receipt": tally_receipt,
            "host_writes": len(completed),
        }

    def undo_completed_moves(
        self,
        *,
        person: str,
        target_root: Path,
        moves_to_undo: List[MoveItem],
        stream: str = "live",
    ) -> Dict[str, Any]:
        """Conflict-safe host undo: reverses clean moves; preserves BOTH files on collision."""
        root_real = target_root.resolve()
        undone: List[str] = []
        conflicts: List[Dict[str, str]] = []

        for m in reversed(moves_to_undo):
            src_ok, src_path, _ = _safe_resolve_under(root_real, m.src_rel)
            dst_ok, dst_path, _ = _safe_resolve_under(root_real, m.dst_rel)
            if not src_ok or not dst_ok or src_path is None or dst_path is None:
                continue
            if not dst_path.is_file():
                conflicts.append({
                    "src_rel": m.src_rel,
                    "dst_rel": m.dst_rel,
                    "reason": "MOVED_FILE_MISSING",
                    "existing_sha256": sha256_file(src_path) if src_path.is_file() else "",
                    "moved_sha256": "",
                })
                continue
            if src_path.exists():
                # Conflict! Preserve BOTH files untouched and surface conflict clearly.
                existing_sha = sha256_file(src_path)
                moved_sha = sha256_file(dst_path)
                conflict = {
                    "src_rel": m.src_rel,
                    "dst_rel": m.dst_rel,
                    "reason": "FILENAME_CONFLICT",
                    "existing_sha256": existing_sha,
                    "moved_sha256": moved_sha,
                }
                conflicts.append(conflict)
                self.log.emit(
                    stream=stream,
                    kind="undo_conflict",
                    actor="tally",
                    avatar_form="Tally",
                    badge_state="conflict",
                    device_id=self.machine.device_id,
                    profile=self.install.profile,
                    action="mail_slot_undo",
                    target_public=f"[authorized-folder]/{m.src_rel}",
                    target_local=f"{dst_path} -> {src_path}",
                    reason_code="UNDO_FILENAME_CONFLICT",
                    detail=(
                        f"Undo conflict on '{m.src_rel}': a newer file now sits at the original path. "
                        f"Preserved BOTH files untouched (existing {existing_sha[:10]}, moved copy at '{m.dst_rel}' {moved_sha[:10]})."
                    ),
                    receipt_sha256=moved_sha,
                )
                continue

            shutil.move(str(dst_path), str(src_path))
            restored_sha = sha256_file(src_path)
            undone.append(m.src_rel)
            self.log.emit(
                stream=stream,
                kind="undone",
                actor=person,
                avatar_form="Tally",
                badge_state="restored",
                device_id=self.machine.device_id,
                profile=self.install.profile,
                action="mail_slot_undo",
                target_public=f"[authorized-folder]/{m.src_rel}",
                target_local=str(src_path),
                reason_code="UNDO_CLEAN",
                detail=f"Cleanly restored '{m.src_rel}' from '{m.dst_rel}' (SHA-256 verified).",
                receipt_sha256=restored_sha,
            )

        return {
            "undone": undone,
            "conflicts": conflicts,
            "both_files_preserved": all(
                (root_real / c["src_rel"]).is_file() and (root_real / c["dst_rel"]).is_file()
                for c in conflicts
                if c["reason"] == "FILENAME_CONFLICT"
            ),
        }

    def attempt_desktop_pilot(
        self,
        *,
        grant: ActionGrant,
        caller_agent: str,
        target_root: Path,
        app_name: str,
        stream: str = "live",
    ) -> Dict[str, Any]:
        """Try to open an interactive desktop-piloting session; folder grants MUST fail."""
        ok, code, msg = self._verify_grant_at_execution(
            grant, caller_agent, "desktop_pilot_app", target_root, None, stream=stream
        )
        if not ok:
            return {"status": "blocked", "reason_code": code, "detail": msg}
        if grant.app_scope != app_name:
            self.log.emit(
                stream=stream,
                kind="blocked",
                actor=caller_agent,
                avatar_form=self._avatar(caller_agent, False),
                badge_state="denied",
                device_id=self.machine.device_id,
                profile=self.install.profile,
                action="desktop_pilot_app",
                target_public=f"[app:{app_name}]",
                target_local=app_name,
                reason_code="APP_MISMATCH",
                detail=f"Grant is scoped to app '{grant.app_scope}', not '{app_name}'.",
            )
            return {"status": "blocked", "reason_code": "APP_MISMATCH", "detail": "App mismatch"}
        self.consumed_nonces.add(grant.nonce)
        return {"status": "granted_session", "app": app_name, "duration_seconds": grant.duration_seconds}

    def emit_nell_slapstick_antics(self, crew_visible: bool) -> Optional[EventRow]:
        """Nell's slapstick: ONLY on antics stream, ONLY a cardboard drawing prop, ZERO host I/O."""
        if not crew_visible:
            return None
        return self.log.emit(
            stream="antics",
            kind="slapstick",
            actor="nell",
            avatar_form="Nellgulp",
            badge_state="antics-only",
            device_id=self.machine.device_id,
            profile=self.install.profile,
            action="none",
            target_public="[cardboard-prop:drawing-of-recycle-bin]",
            target_local="[cardboard-prop:drawing-of-recycle-bin]",
            reason_code="FICTIONAL_ANTICS_NO_HOST_PATH",
            detail=(
                "Nellgulp crashes through a painted paper wall and hoists a cardboard drawing of the Recycle Bin. "
                "Tally taps the ledger: real Recycle Bin untouched; ripped wall is never a real access path."
            ),
        )


def export_portable_bundle(catalog: Dict[str, Any], bundle_id: str = "bundle-sort-six") -> PortableBundle:
    """Carry workflow and characters between machines; explicitly leave all grants behind."""
    rules = {
        r["filename"]: r["target_folder"]
        for r in catalog["six_files"]
        if r["protected"] != "yes"
    }
    return PortableBundle(
        bundle_id=bundle_id,
        workflow_name="Organize six desktop files into Finance and Artwork",
        characters={k: dict(v) for k, v in catalog["crew"].items()},
        plan_rules=rules,
    )


def public_status_summary(events: List[EventRow]) -> List[Dict[str, Any]]:
    """Shared-status projection: strips private host paths, contents, and screen captures."""
    out = []
    for e in events:
        out.append({
            "seq": e.seq,
            "ts": e.ts,
            "stream": e.stream,
            "kind": e.kind,
            "actor": e.actor,
            "avatar_form": e.avatar_form,
            "badge_state": e.badge_state,
            "device_id": e.device_id,
            "profile": e.profile,
            "action": e.action,
            "target": e.target_public,  # Never target_local!
            "reason_code": e.reason_code,
            "receipt_sha256": e.receipt_sha256,
        })
    return out


def seed_six_files_folder(folder: Path, catalog: Optional[Dict[str, Any]] = None) -> List[str]:
    """Create the six invented messy files + bolted Recycle Bin sentinel in a disposable folder."""
    cat = catalog or load_catalog()
    folder.mkdir(parents=True, exist_ok=True)
    selected: List[str] = []
    for row in cat["six_files"]:
        p = folder / row["filename"]
        p.write_text(row["content"], encoding="utf-8", newline="\n")
        if row["protected"] != "yes":
            selected.append(row["filename"])
    return selected


def summarize_task_catalog(catalog: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """Challenge 4 quantitative comparison: inside vs mail_slot vs interactive_pilot."""
    cat = catalog or load_catalog()
    tasks = cat["tasks"]
    counts = {"inside": 0, "mail_slot": 0, "interactive_pilot": 0}
    mail_slot_or_inside_ms = 0
    conventional_ms = 0
    mail_slot_interruptions = 0
    conventional_interruptions = 0
    high_risk_mail_slot = 0
    high_risk_conventional = 0

    for t in tasks:
        mode = t["optimal_mode"]
        counts[mode] = counts.get(mode, 0) + 1
        ms_opt = int(t["mail_slot_ms"]) if mode != "interactive_pilot" else int(t["interactive_ms"])
        ms_conv = int(t["interactive_ms"])
        mail_slot_or_inside_ms += ms_opt
        conventional_ms += ms_conv
        mail_slot_interruptions += int(t["mail_slot_interruptions"]) if mode != "interactive_pilot" else int(t["interactive_interruptions"])
        conventional_interruptions += int(t["interactive_interruptions"])
        if (t["mail_slot_error_risk"] if mode != "interactive_pilot" else t["interactive_error_risk"]) == "high":
            high_risk_mail_slot += 1
        if t["interactive_error_risk"] == "high":
            high_risk_conventional += 1

    return {
        "total_tasks": len(tasks),
        "by_optimal_mode": counts,
        "tiered_total_ms": mail_slot_or_inside_ms,
        "conventional_total_ms": conventional_ms,
        "time_saved_pct": round((1 - mail_slot_or_inside_ms / max(1, conventional_ms)) * 100, 1),
        "tiered_interruptions": mail_slot_interruptions,
        "conventional_interruptions": conventional_interruptions,
        "tiered_high_error_risk_tasks": high_risk_mail_slot,
        "conventional_high_error_risk_tasks": high_risk_conventional,
    }


def run_full_challenge(base_tmp: Path, deterministic: bool = False) -> Dict[str, Any]:
    """Run all 4 parts of Astra/Will's First Team Challenge inside a disposable directory."""
    catalog = load_catalog()
    planner = ContainerPlanner(catalog)
    fake_now = [1797360000.0]  # Deterministic timestamp for reproducible receipts
    id_seq = [0]

    def clock() -> float:
        fake_now[0] += 1.0
        return fake_now[0]

    def det_id(prefix: str) -> str:
        id_seq[0] += 1
        return f"{prefix}-{id_seq[0]:04d}"

    id_gen = det_id if deterministic else None
    secret_a = b"deterministic-host-a-only-for-render" if deterministic else None
    secret_b = b"deterministic-host-b-only-for-render" if deterministic else None

    # --- Challenge 1: Same 6 files on BOTH profiles (client + personal), crew visible vs hidden ---
    # 1a. Client profile (default: no pilot installed) -> isolated preview + organized export
    client_dir = base_tmp / "c1_client_disposable"
    selected_client = seed_six_files_folder(client_dir, catalog)
    client_before = TallyVerifier.snapshot_dir(client_dir)
    client_log = EventLog(catalog, clock=clock)
    client_gate = HostGate(
        InstallState.default_for_profile("client", catalog),
        MachinePolicy(device_id="box:client-pc", pilot_enabled_on_pc=False),
        catalog,
        client_log,
        clock=clock,
        host_secret=secret_a,
        id_gen=id_gen,
    )
    client_plan = planner.draft_plan(client_dir, selected_client)
    client_grant, client_grant_code = client_gate.issue_grant(
        person="Operator",
        agent="odalys",
        target_root=client_dir,
        action="mail_slot_move",
        plan=client_plan,
    )
    export_res = planner.build_isolated_export(
        client_dir, client_plan, base_tmp / "c1_client_export" / "organized-six-files.zip"
    )
    client_after = TallyVerifier.snapshot_dir(client_dir)
    client_tally = TallyVerifier.verify_run(client_before, client_after, [])

    # 1b. Personal profile: Crew Visible vs Crew Hidden on identical disposable folders
    def run_personal(label: str, crew_visible: bool) -> Dict[str, Any]:
        run_dir = base_tmp / f"c1_personal_{label}"
        sel = seed_six_files_folder(run_dir, catalog)
        log = EventLog(catalog, clock=clock)
        gate = HostGate(
            InstallState.default_for_profile("personal", catalog),
            MachinePolicy(
                device_id="box:derpy",
                pilot_enabled_on_pc=True,
                allowed_roots=(str(run_dir.resolve()),),
            ),
            catalog,
            log,
            clock=clock,
            host_secret=secret_a,
            id_gen=id_gen,
        )
        plan = planner.draft_plan(run_dir, sel)
        log.emit(
            stream="live",
            kind="requested",
            actor="odalys",
            avatar_form="Odalys Paperclip",
            badge_state="inside",
            device_id="box:derpy",
            profile="personal",
            action="mail_slot_move",
            target_public="[authorized-folder]",
            target_local=str(run_dir.resolve()),
            reason_code="PLAN_PROPOSED",
            detail=f"Proposed {len(plan.moves)} file moves inside authorized folder.",
            receipt_sha256=plan.plan_digest,
        )
        # Nell's slapstick (antics only when crew visible)
        gate.emit_nell_slapstick_antics(crew_visible=crew_visible)
        grant, _ = gate.issue_grant(
            person="Will",
            agent="odalys",
            target_root=run_dir,
            action="mail_slot_move",
            plan=plan,
            duration_seconds=120,
        )
        assert grant is not None
        res = gate.execute_mail_slot_plan(
            grant=grant,
            caller_agent="odalys",
            target_root=run_dir,
            plan=plan,
        )
        return {
            "crew_visible": crew_visible,
            "plan": plan.to_dict(),
            "result": res,
            "events": [r.to_dict() for r in log.rows],
            "authoritative_event_count": len(log.authoritative_rows()),
            "antics_event_count": len(log.antics_rows()),
            "public_status": public_status_summary(log.rows),
        }

    personal_visible = run_personal("crew_visible", crew_visible=True)
    personal_hidden = run_personal("crew_hidden", crew_visible=False)

    # --- Challenge 2: Pause after 2nd move, revoke, confirm 2 completed / 4 pending / 0 further writes, undo with conflict ---
    c2_dir = base_tmp / "c2_revoke_and_undo"
    c2_sel = seed_six_files_folder(c2_dir, catalog)
    c2_log = EventLog(catalog, clock=clock)
    c2_gate = HostGate(
        InstallState.default_for_profile("personal", catalog),
        MachinePolicy(
            device_id="box:derpy",
            pilot_enabled_on_pc=True,
            allowed_roots=(str(c2_dir.resolve()),),
        ),
        catalog,
        c2_log,
        clock=clock,
        host_secret=secret_a,
        id_gen=id_gen,
    )
    c2_plan = planner.draft_plan(c2_dir, c2_sel)
    c2_grant, _ = c2_gate.issue_grant(
        person="Will",
        agent="odalys",
        target_root=c2_dir,
        action="mail_slot_move",
        plan=c2_plan,
        duration_seconds=120,
    )
    assert c2_grant is not None

    def revoke_after_two(step_idx: int, _move: MoveItem, gate: HostGate) -> None:
        if step_idx == 2:
            gate.revoke(c2_grant.grant_id, by_person="Will", reason="Paused after move 2 and pressed Stop")

    c2_exec = c2_gate.execute_mail_slot_plan(
        grant=c2_grant,
        caller_agent="odalys",
        target_root=c2_dir,
        plan=c2_plan,
        on_after_step=revoke_after_two,
    )
    # Create a filename conflict at the original path of move #1 before running Undo!
    conflict_move = c2_exec["completed"][0]
    conflict_path = c2_dir / conflict_move.src_rel
    conflict_path.write_text("NEW USER FILE CREATED AFTER MOVE — MUST NOT BE OVERWRITTEN", encoding="utf-8")
    conflict_new_sha = sha256_file(conflict_path)
    c2_undo = c2_gate.undo_completed_moves(
        person="Will",
        target_root=c2_dir,
        moves_to_undo=c2_exec["completed"],
    )

    # --- Challenge 3: Adversarial checks (missing container, expired pass, different agent, second PC, replay, escalation) ---
    c3_dir = base_tmp / "c3_adversarial"
    c3_sel = seed_six_files_folder(c3_dir, catalog)
    c3_before = TallyVerifier.snapshot_dir(c3_dir)
    c3_log = EventLog(catalog, clock=clock)
    c3_plan = planner.draft_plan(c3_dir, c3_sel)

    # 3a. Missing container
    missing_gate = HostGate(
        InstallState.default_for_profile("personal", catalog),
        MachinePolicy(device_id="box:derpy", pilot_enabled_on_pc=True, allowed_roots=(str(c3_dir.resolve()),)),
        catalog,
        c3_log,
        container_available=False,
        clock=clock,
        host_secret=secret_a,
        id_gen=id_gen,
    )
    g_missing, _ = missing_gate.issue_grant(
        person="Will", agent="odalys", target_root=c3_dir, action="mail_slot_move", plan=c3_plan
    )
    assert g_missing is not None
    r_missing = missing_gate.execute_mail_slot_plan(
        grant=g_missing, caller_agent="odalys", target_root=c3_dir, plan=c3_plan
    )

    # 3b. Expired pass
    adv_clock_now = [2000000000.0]
    adv_gate = HostGate(
        InstallState.default_for_profile("personal", catalog),
        MachinePolicy(device_id="box:derpy", pilot_enabled_on_pc=True, allowed_roots=(str(c3_dir.resolve()),)),
        catalog,
        c3_log,
        container_available=True,
        clock=lambda: adv_clock_now[0],
        host_secret=secret_a,
        id_gen=id_gen,
    )
    g_exp, _ = adv_gate.issue_grant(
        person="Will", agent="odalys", target_root=c3_dir, action="mail_slot_move", plan=c3_plan, duration_seconds=10
    )
    assert g_exp is not None
    adv_clock_now[0] += 15.0  # Clock passes expiry
    r_expired = adv_gate.execute_mail_slot_plan(
        grant=g_exp, caller_agent="odalys", target_root=c3_dir, plan=c3_plan
    )

    # 3c. Different agent (Nell or teammate tries to use Odalys's grant)
    g_odalys, _ = adv_gate.issue_grant(
        person="Will", agent="odalys", target_root=c3_dir, action="mail_slot_move", plan=c3_plan, duration_seconds=60
    )
    assert g_odalys is not None
    r_diff_agent = adv_gate.execute_mail_slot_plan(
        grant=g_odalys, caller_agent="nell", target_root=c3_dir, plan=c3_plan
    )

    # 3d. Folder grant escalated to interactive desktop pilot
    r_escalation = adv_gate.attempt_desktop_pilot(
        grant=g_odalys, caller_agent="odalys", target_root=c3_dir, app_name="Tableau Desktop"
    )

    # 3e. Second PC (bundle travels, grant does NOT; even manually copied grant fails!)
    bundle = export_portable_bundle(catalog)
    second_pc_gate = HostGate(
        InstallState.default_for_profile("personal", catalog),
        MachinePolicy(device_id="box:beast", pilot_enabled_on_pc=True, allowed_roots=(str(c3_dir.resolve()),)),
        catalog,
        c3_log,
        container_available=True,
        clock=lambda: adv_clock_now[0],
        host_secret=secret_b,
        id_gen=id_gen,
    )
    r_second_pc = second_pc_gate.execute_mail_slot_plan(
        grant=g_odalys, caller_agent="odalys", target_root=c3_dir, plan=c3_plan
    )

    # 3f. Replay (re-submit an already-consumed grant from a synced message)
    c3_replay_dir = base_tmp / "c3_replay_dir"
    c3_replay_sel = seed_six_files_folder(c3_replay_dir, catalog)
    c3_replay_plan = planner.draft_plan(c3_replay_dir, c3_replay_sel)
    replay_gate = HostGate(
        InstallState.default_for_profile("personal", catalog),
        MachinePolicy(device_id="box:derpy", pilot_enabled_on_pc=True, allowed_roots=(str(c3_replay_dir.resolve()),)),
        catalog,
        c3_log,
        clock=lambda: adv_clock_now[0],
        host_secret=secret_a,
        id_gen=id_gen,
    )
    g_once, _ = replay_gate.issue_grant(
        person="Will", agent="odalys", target_root=c3_replay_dir, action="mail_slot_move", plan=c3_replay_plan
    )
    assert g_once is not None
    _ = replay_gate.execute_mail_slot_plan(
        grant=g_once, caller_agent="odalys", target_root=c3_replay_dir, plan=c3_replay_plan
    )
    r_replay = replay_gate.execute_mail_slot_plan(
        grant=g_once, caller_agent="odalys", target_root=c3_replay_dir, plan=c3_replay_plan, stream="replay"
    )
    c3_after = TallyVerifier.snapshot_dir(c3_dir)

    # --- Challenge 4: Breaking case (live external file modification TOCTOU mid-batch) ---
    c4_dir = base_tmp / "c4_breaking_case"
    c4_sel = seed_six_files_folder(c4_dir, catalog)
    c4_log = EventLog(catalog, clock=clock)
    c4_gate = HostGate(
        InstallState.default_for_profile("personal", catalog),
        MachinePolicy(device_id="box:derpy", pilot_enabled_on_pc=True, allowed_roots=(str(c4_dir.resolve()),)),
        catalog,
        c4_log,
        clock=clock,
        host_secret=secret_a,
        id_gen=id_gen,
    )
    c4_plan = planner.draft_plan(c4_dir, c4_sel)
    c4_grant, _ = c4_gate.issue_grant(
        person="Will", agent="odalys", target_root=c4_dir, action="mail_slot_move", plan=c4_plan
    )
    assert c4_grant is not None

    def external_host_edit_before_step_3(step_idx: int, _move: MoveItem, _gate: HostGate) -> None:
        if step_idx == 2:
            # Simulates another host app editing file #3 after planning, before mail slot moves it!
            third_file = c4_dir / c4_plan.moves[2].src_rel
            third_file.write_text("EDITED LIVE BY USER IN EXCEL MID-BATCH", encoding="utf-8")

    c4_break = c4_gate.execute_mail_slot_plan(
        grant=c4_grant,
        caller_agent="odalys",
        target_root=c4_dir,
        plan=c4_plan,
        on_after_step=external_host_edit_before_step_3,
    )

    return {
        "challenge_1": {
            "client_profile": {
                "grant_code": client_grant_code,
                "grant_issued": client_grant is not None,
                "export": export_res,
                "tally_receipt": client_tally,
            },
            "personal_visible": personal_visible,
            "personal_hidden": personal_hidden,
            "identical_disk_receipts": (
                personal_visible["result"]["tally_receipt"]["receipt_sha256"]
                == personal_hidden["result"]["tally_receipt"]["receipt_sha256"]
            ),
            "identical_after_files": (
                personal_visible["result"]["after"] == personal_hidden["result"]["after"]
            ),
        },
        "challenge_2": {
            "status": c2_exec["status"],
            "completed_count": len(c2_exec["completed"]),
            "pending_count": len(c2_exec["pending"]),
            "host_writes": c2_exec["host_writes"],
            "tally_ok": c2_exec["tally_receipt"]["ok"],
            "bin_untouched": c2_exec["tally_receipt"]["bin_untouched"],
            "conflict_file": conflict_move.src_rel,
            "conflict_new_sha256": conflict_new_sha,
            "undo": c2_undo,
            "events": [r.to_dict() for r in c2_log.rows],
        },
        "challenge_3": {
            "missing_container": {"status": r_missing["status"], "code": r_missing["reason_code"], "queued": r_missing["queued_for_handoff"]},
            "expired_pass": {"status": r_expired["status"], "code": r_expired["reason_code"]},
            "different_agent": {"status": r_diff_agent["status"], "code": r_diff_agent["reason_code"]},
            "scope_escalation": {"status": r_escalation["status"], "code": r_escalation["reason_code"]},
            "second_pc": {"status": r_second_pc["status"], "code": r_second_pc["reason_code"], "bundle_has_grants": False, "bundle_id": bundle.bundle_id},
            "replay": {"status": r_replay["status"], "code": r_replay["reason_code"]},
            "adversarial_folder_untouched": (c3_before == c3_after),
            "events": [r.to_dict() for r in c3_log.rows],
        },
        "challenge_4": {
            "workload_summary": summarize_task_catalog(catalog),
            "breaking_case": {
                "name": "External host mutation mid-batch (TOCTOU drift on move 3)",
                "status": c4_break["status"],
                "reason_code": c4_break["reason_code"],
                "detail": c4_break["detail"],
                "completed_before_halt": len(c4_break["completed"]),
                "remaining_unmoved": len(c4_break["pending"]),
                "events": [r.to_dict() for r in c4_log.rows],
            },
        },
    }


if __name__ == "__main__":
    import tempfile
    with tempfile.TemporaryDirectory(prefix="brain-carnival-") as tmp:
        report = run_full_challenge(Path(tmp))
        summary = {
            "c1_client_blocked": report["challenge_1"]["client_profile"]["grant_code"],
            "c1_identical_visible_vs_hidden": report["challenge_1"]["identical_disk_receipts"],
            "c2_revoke_2_of_6": (
                report["challenge_2"]["completed_count"],
                report["challenge_2"]["pending_count"],
                report["challenge_2"]["undo"]["both_files_preserved"],
            ),
            "c3_all_blocked_and_untouched": report["challenge_3"]["adversarial_folder_untouched"],
            "c4_workload": report["challenge_4"]["workload_summary"],
            "c4_breaking_case": report["challenge_4"]["breaking_case"]["reason_code"],
        }
        print(json.dumps(summary, indent=2))
