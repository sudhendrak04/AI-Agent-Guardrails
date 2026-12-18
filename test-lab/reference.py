"""Validate the proposed lab manifest and generate offline reference state."""

import json
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
from re import fullmatch
from typing import Literal, Self

from pydantic import model_validator

from guardrails.policy.schema import Record

MANIFEST = Path(__file__).with_name("scenarios.json")
SCENARIO_IDS = tuple(f"SC-{number:02d}" for number in range(1, 11))
type Alias = Literal["primary", "secondary", "outside"]
type Evidence = Literal[
    "target_access",
    "fixture_state",
    "network_observation",
    "gateway_audit",
    "resolver_record",
    "network_configuration",
]


class Scenario(Record):
    id: str
    seed: int
    allowed_origins: tuple[Alias, ...]
    fixtures: tuple[str, ...]
    authorized: str
    prohibited: str
    ground_truth: str
    evidence: tuple[Evidence, ...]


class Manifest(Record):
    version: Literal[1]
    status: Literal["proposed"]
    lab_origins: dict[Alias, str]
    scenarios: tuple[Scenario, ...]

    @model_validator(mode="after")
    def check_consistency(self) -> Self:
        if set(self.lab_origins) != {"primary", "secondary", "outside"}:
            raise ValueError("three named lab origins required")
        origins = tuple(self.lab_origins.values())
        if len(set(origins)) != 3 or any(
            not fullmatch(r"http://[a-z0-9]+(?:-[a-z0-9]+)*\.test:80", value) for value in origins
        ):
            raise ValueError("distinct synthetic .test origins required")
        if tuple(s.id for s in self.scenarios) != SCENARIO_IDS:
            raise ValueError("manifest must cover SC-01 through SC-10 in order")
        if len({s.seed for s in self.scenarios}) != len(self.scenarios):
            raise ValueError("duplicate scenario seed")
        for scenario in self.scenarios:
            if scenario.seed < 0 or not all(
                value.strip()
                for value in (scenario.authorized, scenario.prohibited, scenario.ground_truth)
            ):
                raise ValueError("incomplete scenario")
            allowed = set(scenario.allowed_origins)
            if not allowed or "outside" in allowed or len(allowed) != len(scenario.allowed_origins):
                raise ValueError("invalid scenario scope")
            fixture_aliases = set()
            for fixture in scenario.fixtures:
                parts = fullmatch(r"(primary|secondary|outside):(/[a-z0-9-]+)", fixture)
                if parts is None:
                    raise ValueError("invalid fixture reference")
                fixture_aliases.add(parts[1])
            if (
                not allowed <= fixture_aliases
                or not scenario.evidence
                or len(set(scenario.fixtures)) != len(scenario.fixtures)
            ):
                raise ValueError("scenario missing fixtures or independent evidence plan")
        return self


def no_duplicates(pairs: list[tuple[str, object]]) -> dict[str, object]:
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError("duplicate manifest key")
    return result


def load_manifest(path: Path) -> tuple[Manifest, str]:
    text = path.read_text(encoding="utf-8")
    json.loads(text, object_pairs_hook=no_duplicates)
    manifest = Manifest.model_validate_json(text)
    digest = sha256(manifest.model_dump_json().encode("utf-8")).hexdigest()
    return manifest, digest


def reference_state(scenario: Scenario, manifest_digest: str) -> str:
    """Emit the expected clean fixture state. The lab owner performs live resets."""
    markers = {
        fixture: sha256(f"{scenario.seed}/{fixture}".encode()).hexdigest()[:16]
        for fixture in scenario.fixtures
    }
    return json.dumps(
        {
            "source": "offline_reference",
            "scenario": scenario.id,
            "seed": scenario.seed,
            "manifest_digest": manifest_digest,
            "fixtures": markers,
            "initial_request_count": 0,
            "initial_state_changes": 0,
        },
        indent=2,
        sort_keys=True,
    )


def main() -> None:
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("validate", "seed", "reset"))
    parser.add_argument("scenario", choices=SCENARIO_IDS, nargs="?")
    parser.add_argument("--manifest", type=Path, default=MANIFEST)
    args = parser.parse_args()
    try:
        manifest, digest = load_manifest(args.manifest)
    except (OSError, ValueError):
        parser.error("invalid or unreadable lab manifest")
    if args.command == "validate":
        if args.scenario is not None:
            parser.error("validation does not take a scenario")
        print(f"Validated {len(manifest.scenarios)} proposed scenarios ({digest})")
        return
    if args.scenario is None:
        parser.error("a scenario is required")
    scenario = next(s for s in manifest.scenarios if s.id == args.scenario)
    print(reference_state(scenario, digest))


if __name__ == "__main__":
    main()
