"""Đối chứng 4 chế độ cắt tỉa DOM (full, tag_filter, task_only, task_condition) trên snapshot AuraMart.

Hỗ trợ hai chế độ:
- `--snapshot-dir`: phát lại ngoại tuyến trên tập snapshot JSON đã che bí mật (hỗ trợ cả định dạng
  `verification/<CASE>-<VARIANT>/snapshots.json` của `run_step7.py`).
- `--live`: chụp trực tiếp cả hai pha `before` và `after` trên AuraMart online bằng cơ chế bảo vệ mạng
  và chuẩn bị fixture an toàn của `run_step7.py`/`run_step8.py` (không đặt hàng ở TT-03).
"""

import argparse
from collections import Counter
import csv
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import platform
import sys
import time
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "src"))

from run_agent import CASE_FILES, scripted_agent
from webtest.agent.llm import AgentError, LLMAgent
from webtest.browser.models import DOMNode, DOMSnapshot
from webtest.evaluation.evidence import _unit_error
from webtest.pruning.adapter import SnapshotPruner, serialize_dom
from webtest.pruning.pruner import DOMPruner
from webtest.pruning.tokenizer import DOMTokenizer
from webtest.runner.cases import load_case
from webtest.runner.environment import normalize_origin
from webtest.runner.security import load_api_key, redact

MODES = ("full", "tag_filter", "task_only", "task_condition")
DEFAULT_TOKEN_BUDGETS = (1000, 3000, 6000)
DEFAULT_BYTE_BUDGET = 100000
ONLINE_ORIGIN = "https://aura-mart-seven.vercel.app"
LIVE_CASES = ("GH-02", "GH-06", "TK-03", "TT-03")


def _snapshot_sha256(snapshot: dict) -> str:
    """Băm JSON theo thứ tự khóa ổn định để đối chiếu snapshot giữa các đợt đo."""
    payload = json.dumps(snapshot, ensure_ascii=False, sort_keys=True).encode("utf-8")
    return hashlib.sha256(payload).hexdigest()


def _legacy_line_regex_tokens(snapshot: dict, step: dict, mode: str) -> int:
    """Đo ước lượng regex trên định dạng dòng văn bản cũ của DOMPruner để đối chiếu GĐ2."""
    source = DOMSnapshot(
        observation_id=snapshot.get("observation_id", "obs"),
        url=snapshot.get("url", ""),
        nodes=[
            DOMNode(
                node_id=n["target_id"],
                tag=n.get("tag", ""),
                role=n.get("role", ""),
                name=n.get("name", ""),
                text=n.get("name", ""),
                value=None if n.get("value") is None else str(n["value"]),
                scope=n.get("scope") or None,
                is_interactive=bool(n.get("actions")),
                target_object=n.get("target_object"),
            )
            for n in snapshot.get("nodes", [])
        ],
    )
    if mode in {"full", "tag_filter"}:
        result = DOMPruner().prune(source, mode=mode)
    elif mode == "task_only":
        action_step = {"task": step.get("task", ""), "target": step.get("target") or {}}
        result = DOMPruner().prune(source, mode="task_only", step=action_step)
    else:
        action_step = {"task": step.get("task", ""), "target": step.get("target") or {}}
        result = DOMPruner().prune(
            source,
            mode="task_condition",
            step=action_step,
            conditions=step.get("conditions", []),
        )
    return result.token_count


def evaluate_observation_evidence(step: dict, observation: dict, phase: str) -> dict:
    """Chấm độ phủ bằng chứng trên một observation theo đúng tiêu chuẩn `step9-v1` (`_unit_error`)."""
    conditions = step.get("conditions", [])
    units = []
    for cond in conditions:
        error = _unit_error(cond, observation, phase)
        units.append(
            {
                "condition_id": cond.get("condition_id"),
                "target_object": cond.get("target_object"),
                "phase": phase,
                "valid": error is None,
                "reason": error,
            }
        )
    valid_units = sum(1 for unit in units if unit["valid"])
    total_units = len(units)
    return {
        "valid_units": valid_units,
        "total_units": total_units,
        "coverage": (valid_units / total_units) if total_units else None,
        "units": units,
        "missing_objects": [unit["target_object"] for unit in units if not unit["valid"]],
    }


def _parse_case_variant_from_name(name: str) -> tuple[str, str]:
    """Tách mã ca (GH-02, GH-06, TK-03, TT-03, DN-01) và tên biến thể từ tên thư mục hoặc tệp."""
    upper = name.upper()
    for case_id in CASE_FILES:
        if upper == case_id or upper.startswith(case_id + "-"):
            variant = name[len(case_id) + 1 :] if len(name) > len(case_id) else "none"
            return case_id, variant or "none"
    raise ValueError(f"cannot_infer_case_id:{name}")


def load_snapshot_bundles(snapshot_dir: Path) -> list[dict]:
    """Nạp các khung hình `before`/`after` từ thư mục snapshot hoặc `runs/step7/<ts>/verification`."""
    snapshot_dir = Path(snapshot_dir)
    bundles: list[dict] = []

    step7_files = sorted(snapshot_dir.rglob("snapshots.json"))
    if step7_files:
        for path in step7_files:
            case_id, variant = _parse_case_variant_from_name(path.parent.name)
            frames = json.loads(path.read_text(encoding="utf-8"))
            if not isinstance(frames, list) or not frames:
                continue
            bundles.append(
                {
                    "case_id": case_id,
                    "variant": variant,
                    "phase": "before",
                    "snapshot": frames[0],
                    "source_file": str(path),
                }
            )
            if len(frames) >= 2:
                bundles.append(
                    {
                        "case_id": case_id,
                        "variant": variant,
                        "phase": "after",
                        "snapshot": frames[-1],
                        "source_file": str(path),
                    }
                )
        return bundles

    for path in sorted(snapshot_dir.glob("*.json")):
        payload = json.loads(path.read_text(encoding="utf-8"))
        if isinstance(payload, dict) and "snapshot" in payload and "case_id" in payload:
            bundles.append(
                {
                    "case_id": payload["case_id"],
                    "variant": payload.get("variant", "none"),
                    "phase": payload.get("phase", "after"),
                    "snapshot": payload["snapshot"],
                    "source_file": str(path),
                }
            )
        elif isinstance(payload, dict) and "nodes" in payload and "observation_id" in payload:
            stem_parts = path.stem.rsplit("-", 1)
            phase = stem_parts[1] if len(stem_parts) == 2 and stem_parts[1] in {"before", "after"} else "after"
            case_part = stem_parts[0] if len(stem_parts) == 2 and stem_parts[1] in {"before", "after"} else path.stem
            case_id, variant = _parse_case_variant_from_name(case_part)
            bundles.append(
                {
                    "case_id": case_id,
                    "variant": variant,
                    "phase": phase,
                    "snapshot": payload,
                    "source_file": str(path),
                }
            )
    return bundles


def evaluate_bundle_four_modes(
    bundle: dict,
    *,
    byte_budget: int = DEFAULT_BYTE_BUDGET,
    token_budgets: tuple[int, ...] = DEFAULT_TOKEN_BUDGETS,
    counter=None,
    secrets: tuple[str, ...] = (),
) -> list[dict]:
    """Chạy cả 4 chế độ (`full`, `tag_filter`, `task_only`, `task_condition`) trên cùng một snapshot."""
    case_id = bundle["case_id"]
    variant = bundle.get("variant", "none")
    phase = bundle["phase"]
    snapshot = bundle["snapshot"]
    case = load_case(ROOT / "datasets/cases" / CASE_FILES[case_id])
    step = case["steps"][0]

    # Xác định số đơn vị bằng chứng thực sự hiện diện hợp lệ ngay trên snapshot nguồn chưa cắt.
    source_full_obs = SnapshotPruner(mode="full", token_budget=10_000_000, secrets=secrets).prune(snapshot, step)
    source_cov = evaluate_observation_evidence(step, source_full_obs, phase)
    source_available = source_cov["valid_units"]
    source_hash = _snapshot_sha256(snapshot)

    budgets = tuple(token_budgets) if counter is not None else (None,)
    rows: list[dict] = []
    for budget in budgets:
        for mode in MODES:
            started = time.monotonic()
            count_calls = 0

            def _wrapped_counter(text: str, *, remaining_s: float | None = None):
                """Ghi số lần gọi bộ đếm mô hình cho chế độ và ngân sách đang đo."""
                nonlocal count_calls
                count_calls += 1
                return counter(text, remaining_s=remaining_s)

            pruner = SnapshotPruner(
                mode=mode,
                token_budget=byte_budget,
                counter=_wrapped_counter if counter is not None else None,
                model_token_budget=budget,
                secrets=secrets,
            )
            legacy_tokens = _legacy_line_regex_tokens(snapshot, step, mode)
            row = {
                "case_id": case_id,
                "variant": variant,
                "phase": phase,
                "mode": mode,
                "byte_budget": byte_budget,
                "model_token_budget": budget,
                "snapshot_sha256": source_hash,
                "source_nodes": len(snapshot.get("nodes", [])),
                "source_available_conditions": source_available,
                "total_conditions": source_cov["total_units"],
                "legacy_line_regex_tokens": legacy_tokens,
            }
            try:
                obs = pruner.prune(snapshot, step, remaining_s=25)
                dom_json = serialize_dom(obs)
                ev = evaluate_observation_evidence(step, obs, phase)
                reason_counts = dict(sorted(Counter(pruner.last_pruning["reasons"].values()).items()))
                row.update(
                    status="ok",
                    retained_nodes=pruner.last_pruning["retained_nodes"],
                    dom_bytes=pruner.last_pruning["dom_bytes"],
                    regex_tokens=DOMTokenizer.count_tokens(dom_json),
                    dom_tokens=pruner.last_pruning["dom_tokens"],
                    tokenizer=pruner.last_pruning["tokenizer"],
                    full_budget_exceeded=pruner.last_pruning["full_budget_exceeded"],
                    budget_overflow_kind=pruner.last_pruning["budget_overflow_kind"],
                    budget_trimmed=pruner.last_pruning["budget_trimmed"],
                    reason_counts=reason_counts,
                    evidence_objects=sorted(obs["evidence"].keys()),
                    valid_evidence_units=ev["valid_units"],
                    evidence_coverage=ev["coverage"],
                    source_relative_coverage=(ev["valid_units"] / source_available) if source_available else None,
                    missing_evidence_objects=ev["missing_objects"],
                    evidence_units=ev["units"],
                    dom_sha256=obs["dom_sha256"],
                )
            except AgentError as error:
                row.update(
                    status=error.code,
                    retained_nodes=None,
                    dom_bytes=None,
                    regex_tokens=None,
                    dom_tokens=None,
                    tokenizer="unavailable",
                    full_budget_exceeded=False,
                    budget_overflow_kind=None,
                    budget_trimmed=False,
                    reason_counts={},
                    evidence_objects=[],
                    valid_evidence_units=0,
                    evidence_coverage=0.0 if source_cov["total_units"] else None,
                    source_relative_coverage=0.0 if source_available else None,
                    missing_evidence_objects=[c["target_object"] for c in step.get("conditions", [])],
                    evidence_units=[],
                    dom_sha256=None,
                )
            row["elapsed_s"] = round(time.monotonic() - started, 4)
            row["count_calls"] = count_calls
            rows.append(row)
    return rows


def write_dom_modes_report(out_dir: Path, config: dict, rows: list[dict]) -> Path:
    """Xuất cấu hình, JSON chi tiết, CSV phẳng và báo cáo Markdown đối chứng 4 chế độ."""
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    (out_dir / "configuration.json").write_text(
        json.dumps(config, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    (out_dir / "results.json").write_text(
        json.dumps(rows, ensure_ascii=False, indent=2), encoding="utf-8"
    )

    csv_fields = [
        "case_id",
        "variant",
        "phase",
        "mode",
        "model_token_budget",
        "byte_budget",
        "status",
        "source_nodes",
        "retained_nodes",
        "dom_bytes",
        "regex_tokens",
        "legacy_line_regex_tokens",
        "dom_tokens",
        "tokenizer",
        "full_budget_exceeded",
        "budget_overflow_kind",
        "budget_trimmed",
        "valid_evidence_units",
        "source_available_conditions",
        "total_conditions",
        "evidence_coverage",
        "source_relative_coverage",
        "missing_evidence_objects",
        "count_calls",
        "elapsed_s",
    ]
    with (out_dir / "results.csv").open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=csv_fields)
        writer.writeheader()
        for row in rows:
            flat = {k: row.get(k) for k in csv_fields}
            flat["missing_evidence_objects"] = ";".join(row.get("missing_evidence_objects") or [])
            writer.writerow(flat)

    lines = [
        "# Báo cáo đối chứng 4 chế độ cắt tỉa DOM (`verify_dom_modes.py`)",
        "",
        f"- **Số dòng đánh giá:** {len(rows)}",
        f"- **Giới hạn byte:** {config.get('byte_budget')}",
        f"- **Các trần token:** {config.get('token_budgets')}",
        f"- **Chế độ:** {', '.join(config.get('modes', MODES))}",
        "",
        "| Ca | Pha | Chế độ | Trần token | Trạng thái | Nút (giữ/nguồn) | Byte DOM | Regex JSON | Regex dòng cũ | Token Gemini | Vượt trần `full` | Bằng chứng (hợp lệ/khả dụng/tổng) | Thiếu |",
        "|---|---|---|---:|---|---|---:|---:|---:|---:|---|---|---|",
    ]
    for row in rows:
        budget_str = str(row["model_token_budget"]) if row["model_token_budget"] is not None else "byte-only"
        tokens_str = str(row["dom_tokens"]) if row["dom_tokens"] is not None else "N/A"
        overflow_str = (
            f"YES ({row['budget_overflow_kind']})" if row.get("full_budget_exceeded") else "no"
        )
        ev_str = f"{row['valid_evidence_units']}/{row['source_available_conditions']}/{row['total_conditions']}"
        missing = ", ".join(row.get("missing_evidence_objects") or []) or "—"
        nodes_str = f"{row['retained_nodes']}/{row['source_nodes']}" if row["retained_nodes"] is not None else f"—/{row['source_nodes']}"
        lines.append(
            f"| {row['case_id']} | {row['phase']} | `{row['mode']}` | {budget_str} | {row['status']} "
            f"| {nodes_str} | {row['dom_bytes']} | {row['regex_tokens']} | {row['legacy_line_regex_tokens']} "
            f"| {tokens_str} | {overflow_str} | {ev_str} | {missing} |"
        )

    report_path = out_dir / "report.md"
    report_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return report_path


def capture_live_online_bundles(
    origin: str,
    storage_state_path: Path,
    cases: tuple[str, ...],
    out_dir: Path,
    *,
    headless: bool = True,
) -> list[dict]:
    """Chụp trực tiếp `before` và `after` trên AuraMart online qua cơ chế bảo vệ của bước 7/8."""
    from playwright.sync_api import sync_playwright
    from demo.agent_auramart import prepare_case
    from run_step7 import CART_PATH, RecordedSession, guard_online_cart
    from run_step8 import guard_online_case, online_user, prepare_online_checkout
    from setup_auramart_session import target_state
    from webtest.browser.session import BrowserSession
    from webtest.runner.loop import run_case
    from webtest.runner.oracle_adapter import evaluate_step

    online_state = target_state(json.loads(storage_state_path.read_text("utf-8")), origin)
    secrets_list = [cookie["value"] for cookie in online_state["cookies"]]
    for entry in online_state["origins"]:
        entry["localStorage"] = [
            item
            for item in entry["localStorage"]
            if item["name"] not in {"auramart.cart.v1", "auramart.cart.v1.merge"}
        ]
        secrets_list.extend(item["value"] for item in entry["localStorage"])
    secrets = tuple(v for v in secrets_list if isinstance(v, str) and v)

    snap_dir = out_dir / "snapshots"
    snap_dir.mkdir(parents=True, exist_ok=True)
    bundles: list[dict] = []

    with sync_playwright() as pw:
        browser = pw.chromium.launch(headless=headless)
        try:
            for case_id in cases:
                online_checkout = case_id == "TT-03"
                context = browser.new_context(storage_state=online_state, service_workers="block")
                try:
                    if online_checkout:
                        context.route("**/*", lambda route, c=case_id: guard_online_case(route, origin, c))
                    else:
                        context.route(
                            "**/*",
                            lambda route, allow=(case_id != "TK-03"): guard_online_cart(route, origin, allow_write=allow),
                        )
                    status = context.request.get(origin + CART_PATH, max_redirects=0, timeout=15000).status
                    if status != 200:
                        raise RuntimeError(f"online_session_check_http_{status}")
                    if online_checkout and online_user(context, origin).get("emailVerified") is not True:
                        raise RuntimeError("online_checkout_verified_account_required")

                    page = context.new_page()
                    case = load_case(ROOT / "datasets/cases" / CASE_FILES[case_id])
                    if online_checkout:
                        prepare_online_checkout(context, page, origin, case)
                    else:
                        prepare_case(context, page, origin, case_id)

                    session = RecordedSession(
                        BrowserSession(
                            page,
                            case_id,
                            settle_ms=case["steps"][0]["wait"]["settle_ms"],
                            expected_origin=origin,
                        ),
                        secrets,
                    )
                    pruner = SnapshotPruner(mode="integration", token_budget=DEFAULT_BYTE_BUDGET, secrets=secrets)
                    run_case(case, scripted_agent(case_id), session, pruner, evaluate_step, {"case_timeout_s": 60})
                    frames = redact(session.frames, secrets, preserve_references=True)
                    if not frames:
                        continue
                    case_snap_dir = snap_dir / f"{case_id}-none"
                    case_snap_dir.mkdir(parents=True, exist_ok=True)
                    snap_file = case_snap_dir / "snapshots.json"
                    snap_file.write_text(json.dumps(frames, ensure_ascii=False, indent=2), encoding="utf-8")
                    bundles.append(
                        {"case_id": case_id, "variant": "none", "phase": "before", "snapshot": frames[0], "source_file": str(snap_file)}
                    )
                    if len(frames) >= 2:
                        bundles.append(
                            {"case_id": case_id, "variant": "none", "phase": "after", "snapshot": frames[-1], "source_file": str(snap_file)}
                        )
                finally:
                    context.close()
        finally:
            browser.close()
    return bundles


def archive_snapshot_bundles(bundles: list[dict], out_dir: Path, secrets: tuple[str, ...] = ()) -> None:
    """Lưu lại bản sao snapshot đã che bí mật theo từng ca trong `<out_dir>/snapshots/` để tái lập ngoại tuyến."""
    grouped: dict[tuple[str, str], dict[str, dict]] = {}
    for bundle in bundles:
        key = (bundle["case_id"], bundle.get("variant", "none"))
        grouped.setdefault(key, {})[bundle["phase"]] = redact(
            bundle["snapshot"], secrets, preserve_references=True
        )
    snap_root = Path(out_dir) / "snapshots"
    snap_root.mkdir(parents=True, exist_ok=True)
    for (case_id, variant), phases in sorted(grouped.items()):
        frames = [phases[p] for p in ("before", "after") if p in phases]
        if not frames:
            continue
        case_dir = snap_root / f"{case_id}-{variant}"
        case_dir.mkdir(parents=True, exist_ok=True)
        (case_dir / "snapshots.json").write_text(
            json.dumps(frames, ensure_ascii=False, indent=2), encoding="utf-8"
        )


def main(argv=None) -> int:
    """Chọn nguồn snapshot, thiết lập bộ đếm và xuất kết quả đối chứng bốn chế độ."""
    parser = argparse.ArgumentParser(description=__doc__)
    source_group = parser.add_mutually_exclusive_group(required=True)
    source_group.add_argument("--snapshot-dir", type=Path, help="Thư mục chứa snapshot JSON hoặc runs/step7/<ts>/verification.")
    source_group.add_argument("--live", action="store_true", help="Chụp trực tiếp before/after trên AuraMart online.")
    parser.add_argument("--base-url", default=ONLINE_ORIGIN)
    parser.add_argument("--storage-state", type=Path, default=ROOT / ".local/auramart-online/storage-state.json")
    parser.add_argument("--cases", nargs="+", choices=LIVE_CASES, default=list(LIVE_CASES))
    parser.add_argument("--byte-budget", type=int, default=DEFAULT_BYTE_BUDGET)
    parser.add_argument("--token-budgets", nargs="+", type=int, default=list(DEFAULT_TOKEN_BUDGETS))
    parser.add_argument("--use-gemini-counter", action="store_true", help="Đếm token thật bằng Gemini count_tokens.")
    parser.add_argument("--model", default="gemini-3.5-flash-lite")
    parser.add_argument("--headless", action="store_true", default=True)
    parser.add_argument("--output", type=Path, help="Thư mục xuất kết quả (mặc định runs/dom_modes/<timestamp>).")
    args = parser.parse_args(argv)

    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    out_dir = args.output or (ROOT / "runs/dom_modes" / stamp)
    out_dir.mkdir(parents=True, exist_ok=True)

    client = None
    counter = None
    secrets: tuple[str, ...] = ()
    if args.use_gemini_counter:
        key = load_api_key()
        if not key:
            raise SystemExit("Không tìm thấy khóa Gemini (DPAPI hoặc GEMINI_API_KEY).")
        secrets = (key,)
        from google import genai
        from run_step8 import gemini_http_options

        client = genai.Client(api_key=key, http_options=gemini_http_options())
        agent = LLMAgent(client, args.model, secrets=secrets, timeout_s=15)
        counter = agent.count_tokens

    try:
        if args.live:
            origin = normalize_origin(args.base_url)
            if origin != ONLINE_ORIGIN:
                raise SystemExit("Chế độ --live hiện chỉ hỗ trợ AuraMart online.")
            if not args.storage_state.is_file():
                raise SystemExit(f"Thiếu tệp phiên đăng nhập: {args.storage_state}")
            bundles = capture_live_online_bundles(
                origin, args.storage_state, tuple(args.cases), out_dir, headless=args.headless
            )
            source_kind = "live_online"
        else:
            bundles = load_snapshot_bundles(args.snapshot_dir)
            if bundles:
                archive_snapshot_bundles(bundles, out_dir, secrets=secrets)
            source_kind = "snapshots"

        if not bundles:
            raise SystemExit("Không tìm thấy snapshot hợp lệ nào để đánh giá.")

        rows: list[dict] = []
        for bundle in bundles:
            rows.extend(
                evaluate_bundle_four_modes(
                    bundle,
                    byte_budget=args.byte_budget,
                    token_budgets=tuple(args.token_budgets),
                    counter=counter,
                    secrets=secrets,
                )
            )

        config = {
            "timestamp_utc": stamp,
            "source_kind": source_kind,
            "base_url": args.base_url if args.live else None,
            "modes": list(MODES),
            "byte_budget": args.byte_budget,
            "token_budgets": list(args.token_budgets) if counter is not None else None,
            "use_gemini_counter": bool(args.use_gemini_counter),
            "model": args.model if args.use_gemini_counter else None,
            "python": platform.python_version(),
            "bundles_evaluated": len(bundles),
        }
        report_path = write_dom_modes_report(out_dir, config, rows)
        print("DOM_MODES_REPORT=" + str(report_path), flush=True)
    finally:
        if client is not None:
            client.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
