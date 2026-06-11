from __future__ import annotations
import json
import hashlib
from dataclasses import dataclass, field, asdict
from datetime import datetime, timezone
from pathlib import Path

from pipeline.analyzer import PDFInfo

STATE_FILE = ".job_state.json"


@dataclass
class BatchJob:
    id: str
    start: int
    end: int
    status: str
    output_file: str


@dataclass
class JobPlan:
    pdf_path: str
    pdf_hash: str
    total_pages: int
    batch_size: int
    output_dir: str
    batches: list[BatchJob] = field(default_factory=list)
    created_at: str = ""
    updated_at: str = ""


def compute_batch_size(page_count: int) -> int:
    if page_count <= 100:
        return page_count
    elif page_count <= 500:
        return 50
    elif page_count <= 2000:
        return 100
    else:
        return 200


def _hash_file(path: Path) -> str:
    h = hashlib.md5()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def create_plan(info: PDFInfo, output_dir: Path, batch_size: int | None = None) -> JobPlan:
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    effective_batch = batch_size or compute_batch_size(info.page_count)
    pdf_hash = _hash_file(info.path) if info.path.exists() else ""
    now = datetime.now(timezone.utc).isoformat()

    batches: list[BatchJob] = []
    start = 1
    batch_num = 1
    while start <= info.page_count:
        end = min(start + effective_batch - 1, info.page_count)
        bid = f"{batch_num:03d}"
        batches.append(BatchJob(
            id=bid,
            start=start,
            end=end,
            status="pending",
            output_file=f"batch_{bid}.md",
        ))
        start = end + 1
        batch_num += 1

    return JobPlan(
        pdf_path=str(info.path),
        pdf_hash=pdf_hash,
        total_pages=info.page_count,
        batch_size=effective_batch,
        output_dir=str(output_dir),
        batches=batches,
        created_at=now,
        updated_at=now,
    )


def save_plan(plan: JobPlan, output_dir: Path) -> None:
    state_path = Path(output_dir) / STATE_FILE
    data = asdict(plan)
    state_path.write_text(json.dumps(data, indent=2))


def load_plan(output_dir: Path) -> JobPlan:
    state_path = Path(output_dir) / STATE_FILE
    if not state_path.exists():
        raise FileNotFoundError(f"No job state found at {state_path}")
    data = json.loads(state_path.read_text())
    batches = [BatchJob(**b) for b in data.pop("batches")]
    return JobPlan(**data, batches=batches)
