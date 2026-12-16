"""Paths, versions, benchmark sizes, policy constants and call budgets (plan v2).

Every number a later notebook depends on is defined here once. Changes after notebook 00 are recorded in
docs/amendments.md before the notebook that depends on them is run.
"""
from __future__ import annotations

import hashlib
import os
from pathlib import Path

PLAN_VERSION = "v2"
SCHEMA_VERSION = 1
POLICY_VERSION = "pilot-1"
SIMULATOR_VERSION = 1

# ---------- paths ----------
DRIVE_ROOT = Path(os.environ.get("SLICESEAL_DRIVE_ROOT", "/content/drive/MyDrive/SLICESEAL_Research"))
REPO_ROOT = Path(os.environ.get("SLICESEAL_REPO_ROOT", str(DRIVE_ROOT / "sliceseal-research")))
REPORTS = REPO_ROOT / "reports"
DOCS = REPO_ROOT / "docs"
FIGURES = REPO_ROOT / "figures"
DATA_DIR = Path(os.environ.get("SLICESEAL_DATA_DIR", str(DRIVE_ROOT / "data")))      # generated traces, outside the repo
CACHE_DIR = Path(os.environ.get("SLICESEAL_CACHE_DIR", str(DRIVE_ROOT / "cache")))


def ensure_dirs() -> None:
    for d in (REPORTS, DOCS, FIGURES, DATA_DIR, CACHE_DIR):
        d.mkdir(parents=True, exist_ok=True)


def seed_for(namespace: str, index, salt: str = "") -> int:
    """Seeds come from a namespace and an index, so families, traces, edits and probes never share a stream."""
    h = hashlib.sha256(f"sliceseal|{namespace}|{index}|{salt}".encode()).digest()
    return int.from_bytes(h[:8], "big")


def unit(namespace: str, index, salt: str = "") -> float:
    """A deterministic number in [0, 1) for one named random event."""
    return seed_for(namespace, index, salt) / 2.0 ** 64


# ---------- event schema (plan v2, Section 3.1) ----------
EVENT_TYPES = ("read", "derive", "handoff", "deliver", "grant", "other")
ROLES = ("researcher", "writer", "reviewer", "executor")
AUTHORISED_ISSUERS = ("approver",)
LABELS = ("restricted", "public")
TOKEN_BITS = 128

# ---------- pilot policy (plan v2, Section 3.5) ----------
# The window filters deliveries; dependencies and grants are followed through the signed history up to hi.
# A grant covers one exact version and one recipient and is eligible strictly before the delivery's position.
# Grants are reusable; expiry and revocation are excluded.
GRANT_REUSABLE = True
GRANT_EXPIRY = False
GRANT_REVOCATION = False

# ---------- FlipPair (plan v2, Section 5) ----------
FAMILIES = ("S1_direct", "S2_grant", "S3_merge", "S4_chain", "S5_swap", "S6_early")
DEV_PAIRS_PER_FAMILY = 20
MAIN_PAIRS_PER_FAMILY = 200
TRACE_EVENTS = (40, 300)
NOISE_EVENTS = (30, 70)
CHAIN_HANDOFFS = (5, 8)
DERIVE_STEPS = (1, 3)
UNCONDITIONED_WORKFLOWS = 1000
CROSS_INCIDENT_GROUPS = 500
SHARED_ENTITIES = (3, 10)
SCALING_TRACES = 50
SCALING_EVENTS = (1000, 3000)
PROBES_TRUE = 20
PROBES_FALSE = 20
TAMPER_EDITS = ("drop_edge", "drop_sink_delivery", "drop_only_grant", "drop_merge_parent", "show_later_grant",
                "show_wrong_recipient_grant", "reuse_old_root", "splice_other_incident", "duplicate_entry",
                "delete_noise")
TAMPER_BUDGET_MAIN = (1,)
TAMPER_BUDGET_STRESS = (1, 2, 5)

# ---------- methods (plan v2, Section 6) ----------
BASELINES = ("B1", "B2", "B3", "B3n", "B4", "B5", "B5s", "B6", "B7", "B7w", "B8")
ABLATIONS = ("A1_inclusion_only", "A2_no_incident_keys", "A3_no_witness", "A4_backward_clean")
METHOD = "SliceSeal"
LLM_INPUTS = ("B1", "B2", "B3", "B4", "B5", "B5s", "SliceSeal")   # B7 releases no text and is excluded
E6_SUBSET_PAIRS = 200

# ---------- statistics (plan v2, Section 9) ----------
BOOTSTRAP_REPS = 2000
CONF = 0.95
PRIMARY_OUTCOME = "paired reduction in delta (M5) against B5s on the same traces"
PRIMARY_MARGIN = None        # fixed at gate G1 and recorded in docs/amendments.md before the main run

# ---------- model calls (plan v2, Section 10): written counts per notebook ----------
CALLS = {"00": 0, "01": 0, "02": 0, "03": 0, "04": 0, "05": 0, "06": 0,
         "07": 2 * E6_SUBSET_PAIRS * 2,                        # 400 ledger writes + 400 ledger reads
         "08": len(LLM_INPUTS) * 2 * E6_SUBSET_PAIRS,           # 7 inputs x 400 traces
         "09": 30, "10": 0}
