"""Read the YAML settings and keep file paths in one place."""

import hashlib
import json
from dataclasses import dataclass, field, replace
from pathlib import Path
from types import SimpleNamespace

import yaml


@dataclass
class Config:
    run_id: str
    seed: int
    dataset: SimpleNamespace
    workload: SimpleNamespace
    database: SimpleNamespace
    hnsw: SimpleNamespace
    benchmark: SimpleNamespace
    calibration: SimpleNamespace
    data_dir: Path
    results_dir: Path
    source_path: Path
    source_sha256: str
    # Optional extras used by the paper's archived run (all off when absent from the YAML):
    # calibration-only HNSW variants, the pre-registered recall guard, B3+iter and bootstrap intervals.
    sensitivity: tuple = ()
    guard: SimpleNamespace | None = None
    evaluation: SimpleNamespace = field(
        default_factory=lambda: SimpleNamespace(
            supplementary_b3_iter=False, bootstrap_resamples=2000, bootstrap_resamples_per_level=1000
        )
    )

    @property
    def archive_path(self):
        return self.data_dir / "raw" / f"{self.dataset.name}.tgz"

    @property
    def raw_dir(self):
        return self.data_dir / "raw" / self.dataset.name

    @property
    def processed_dir(self):
        return self.data_dir / "processed" / self.run_id

    @property
    def run_dir(self):
        return self.results_dir / self.run_id

    def with_run_id(self, name):
        return replace(self, run_id=name)


def load_config(path, run_id=None):
    path = Path(path).resolve()
    contents = path.read_bytes()
    settings = yaml.safe_load(contents)
    root = path.parent.parent
    sections = {
        name: SimpleNamespace(**settings[name])
        for name in ("dataset", "workload", "database", "hnsw", "benchmark", "calibration")
    }
    workload = sections["workload"]
    if not 0 < workload.calibration_fraction < 1:
        raise ValueError("calibration_fraction must be in (0, 1)")
    if any(not 0 < value < 1 for value in workload.selectivities):
        raise ValueError("selectivities must be in (0, 1)")
    if sorted(workload.selectivities) != list(workload.selectivities):
        raise ValueError("selectivities must be sorted ascending")
    if sections["benchmark"].repetitions < 1:
        raise ValueError("repetitions must be >= 1")
    paths = settings.get("paths", {})
    sensitivity = tuple(
        SimpleNamespace(
            name=v["name"],
            ef_search=v.get("ef_search"),
            iterative_scan=v.get("iterative_scan"),
            max_scan_tuples=v.get("max_scan_tuples"),
        )
        for v in settings.get("sensitivity") or ()
    )
    for variant in sensitivity:
        # Variants force HNSW like B2, so their SQL uses the B2 predicate rewrite.
        if not variant.name.startswith("B2-"):
            raise ValueError(f"sensitivity variant {variant.name!r} must be named B2-...")
    guard = SimpleNamespace(**settings["guard"]) if settings.get("guard") else None
    if guard is not None and not any(
        v.ef_search == guard.ef_search and v.iterative_scan in (None, "relaxed_order") and v.max_scan_tuples is None
        for v in sensitivity
    ):
        raise ValueError("the recall guard needs a sensitivity variant with ef_search == guard.ef_search")
    evaluation = SimpleNamespace(
        **{
            "supplementary_b3_iter": False,
            "bootstrap_resamples": 2000,
            "bootstrap_resamples_per_level": 1000,
            **(settings.get("evaluation") or {}),
        }
    )
    return Config(
        run_id or settings["run_id"],
        settings["seed"],
        **sections,
        data_dir=root / paths.get("data_dir", "data"),
        results_dir=root / paths.get("results_dir", "results"),
        source_path=path,
        source_sha256=hashlib.sha256(contents).hexdigest(),
        sensitivity=sensitivity,
        guard=guard,
        evaluation=evaluation,
    )


def connection_string(database, dbname=None):
    return (
        f"host={database.host} port={database.port} user={database.user} "
        f"password={database.password} dbname={dbname or database.dbname}"
    )


def write_json(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2, default=lambda x: x.item()), encoding="utf-8")
