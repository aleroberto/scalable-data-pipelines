import csv
import json
from pathlib import Path

from src.pipeline import run_pipeline


FIELDS = ["event_id", "customer_id", "event_date", "amount", "status", "updated_at"]


def write_csv(path: Path, rows: list[list[str]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.writer(stream)
        writer.writerow(FIELDS)
        writer.writerows(rows)


def jsonl(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line]


def test_pipeline_is_idempotent_for_same_batch(tmp_path: Path) -> None:
    source = tmp_path / "events.csv"
    output = tmp_path / "out"
    write_csv(source, [
        ["e-1", "c-1", "2026-01-01", "10.00", "approved", "2026-01-01T10:00:00+00:00"],
        ["e-2", "c-2", "2026-01-01", "5.50", "pending", "2026-01-01T11:00:00+00:00"],
    ])

    first = run_pipeline(source, output)
    second = run_pipeline(source, output)

    assert first["batch_id"] == second["batch_id"]
    assert second["silver_rows"] == 2
    assert len(list((output / "bronze").glob("*.jsonl"))) == 1
    assert len(jsonl(output / "silver" / "events.jsonl")) == 2


def test_incremental_merge_updates_existing_event_and_quarantines_invalid(tmp_path: Path) -> None:
    source = tmp_path / "events.csv"
    output = tmp_path / "out"
    write_csv(source, [
        ["e-1", "c-1", "2026-01-01", "10.00", "approved", "2026-01-01T10:00:00+00:00"],
        ["e-2", "c-2", "2026-01-01", "not-a-number", "approved", "2026-01-01T11:00:00+00:00"],
    ])
    run_pipeline(source, output)

    write_csv(source, [
        ["e-1", "c-1", "2026-01-01", "12.00", "approved", "2026-01-02T10:00:00+00:00"],
        ["e-3", "c-3", "2026-01-02", "7.25", "pending", "2026-01-02T11:00:00+00:00"],
    ])
    result = run_pipeline(source, output)

    silver = {row["event_id"]: row for row in jsonl(output / "silver" / "events.jsonl")}
    assert result["silver_rows"] == 2
    assert silver["e-1"]["amount"] == "12.00"
    assert "e-2" not in silver
    assert "e-3" in silver
    assert result["rejected_rows"] == 0


def test_invalid_records_are_quarantined(tmp_path: Path) -> None:
    source = tmp_path / "events.csv"
    output = tmp_path / "out"
    write_csv(source, [
        ["e-1", "c-1", "2026-01-01", "-2", "approved", "2026-01-01T10:00:00+00:00"],
    ])

    result = run_pipeline(source, output)

    assert result["rejected_rows"] == 1
    quarantine_files = list((output / "quarantine").glob("*.jsonl"))
    assert len(quarantine_files) == 1
    assert jsonl(quarantine_files[0])[0]["reason"] == "amount deve ser um decimal finito e não negativo"
