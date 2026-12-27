from __future__ import annotations

import argparse
import csv
import hashlib
import json
import os
import tempfile
from collections import defaultdict
from datetime import date, datetime, timezone
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any

REQUIRED_COLUMNS = {"event_id", "customer_id", "event_date", "amount", "status", "updated_at"}
VALID_STATUSES = {"approved", "pending", "cancelled"}


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def atomic_write_text(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temporary = tempfile.mkstemp(prefix=f".{path.name}.", dir=path.parent, text=True)
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="") as stream:
            stream.write(content)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, path)
    except Exception:
        try:
            os.unlink(temporary)
        except FileNotFoundError:
            pass
        raise


def read_source(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        columns = set(reader.fieldnames or [])
        missing = REQUIRED_COLUMNS - columns
        if missing:
            raise ValueError(f"Colunas obrigatórias ausentes: {', '.join(sorted(missing))}")
        return [{key: (value or "").strip() for key, value in row.items()} for row in reader]


def normalize(row: dict[str, str]) -> dict[str, Any]:
    event_id = row["event_id"]
    customer_id = row["customer_id"]
    if not event_id or not customer_id:
        raise ValueError("event_id e customer_id são obrigatórios")

    try:
        event_day = date.fromisoformat(row["event_date"])
        updated_at = datetime.fromisoformat(row["updated_at"].replace("Z", "+00:00"))
        amount = Decimal(row["amount"])
    except (ValueError, InvalidOperation) as exc:
        raise ValueError(f"data, updated_at ou amount inválido: {exc}") from exc

    if updated_at.tzinfo is None:
        raise ValueError("updated_at deve conter timezone")
    if not amount.is_finite() or amount < 0:
        raise ValueError("amount deve ser um decimal finito e não negativo")

    status = row["status"].lower()
    if status not in VALID_STATUSES:
        raise ValueError(f"status fora do domínio permitido: {status}")

    return {
        "event_id": event_id,
        "customer_id": customer_id,
        "event_date": event_day.isoformat(),
        "amount": format(amount.quantize(Decimal("0.01")), "f"),
        "status": status,
        "updated_at": updated_at.astimezone(timezone.utc).isoformat(),
    }


def read_jsonl(path: Path) -> list[dict[str, Any]]:
    if not path.exists():
        return []
    with path.open("r", encoding="utf-8") as stream:
        return [json.loads(line) for line in stream if line.strip()]


def write_jsonl(path: Path, rows: list[dict[str, Any]]) -> None:
    payload = "".join(json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n" for row in rows)
    atomic_write_text(path, payload)


def run_pipeline(source: Path, output: Path) -> dict[str, Any]:
    source = source.resolve()
    output = output.resolve()
    if not source.is_file():
        raise FileNotFoundError(f"Arquivo de origem não encontrado: {source}")

    batch_id = sha256_file(source)
    raw_rows = read_source(source)
    bronze_path = output / "bronze" / f"{batch_id}.jsonl"
    silver_path = output / "silver" / "events.jsonl"
    quarantine_path = output / "quarantine" / f"{batch_id}.jsonl"
    gold_path = output / "gold" / "daily_summary.csv"

    # Bronze é imutável por conteúdo: executar o mesmo lote não cria cópias.
    if not bronze_path.exists():
        bronze_rows = [
            {"batch_id": batch_id, "source_file": source.name, "ingested_at": datetime.now(timezone.utc).isoformat(), "raw": row}
            for row in raw_rows
        ]
        write_jsonl(bronze_path, bronze_rows)

    accepted: dict[str, dict[str, Any]] = {}
    rejected: list[dict[str, Any]] = []
    for index, raw in enumerate(raw_rows, start=2):
        try:
            normalized = normalize(raw)
            current = accepted.get(normalized["event_id"])
            if current is None or normalized["updated_at"] > current["updated_at"]:
                accepted[normalized["event_id"]] = normalized
        except ValueError as exc:
            rejected.append({"source_row": index, "reason": str(exc), "raw": raw})

    if rejected:
        write_jsonl(quarantine_path, rejected)

    # Merge determinístico: a versão mais recente por event_id prevalece.
    existing = {row["event_id"]: row for row in read_jsonl(silver_path)}
    for event_id, incoming in accepted.items():
        current = existing.get(event_id)
        if current is None or incoming["updated_at"] >= current["updated_at"]:
            existing[event_id] = incoming
    silver_rows = sorted(existing.values(), key=lambda row: row["event_id"])
    write_jsonl(silver_path, silver_rows)

    totals: dict[tuple[str, str], Decimal] = defaultdict(Decimal)
    counts: dict[tuple[str, str], int] = defaultdict(int)
    for row in silver_rows:
        key = (row["event_date"], row["status"])
        totals[key] += Decimal(row["amount"])
        counts[key] += 1

    lines = ["event_date,status,event_count,total_amount"]
    for (event_date, status), total in sorted(totals.items()):
        lines.append(f"{event_date},{status},{counts[(event_date, status)]},{total.quantize(Decimal('0.01'))}")
    atomic_write_text(gold_path, "\n".join(lines) + "\n")

    return {
        "batch_id": batch_id,
        "source_rows": len(raw_rows),
        "accepted_rows": len(accepted),
        "rejected_rows": len(rejected),
        "silver_rows": len(silver_rows),
        "bronze_file": str(bronze_path),
        "silver_file": str(silver_path),
        "gold_file": str(gold_path),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Pipeline batch incremental local (Bronze → Silver → Gold)")
    parser.add_argument("--source", type=Path, default=Path("data/input/events.csv"))
    parser.add_argument("--output", type=Path, default=Path("data/output"))
    args = parser.parse_args()
    result = run_pipeline(args.source, args.output)
    print(json.dumps(result, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
