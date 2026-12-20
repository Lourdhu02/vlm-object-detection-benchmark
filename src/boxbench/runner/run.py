from collections.abc import Mapping
from dataclasses import dataclass

from boxbench.boxes.check import ProfileCheckResult
from boxbench.cache.store import ResponseCache
from boxbench.metrics.cost import Price
from boxbench.metrics.labels import ClassLookup
from boxbench.runner.evaluate import ModelResult, profile_check_from_outcomes, score_model
from boxbench.runner.execute import Adapter, Progress, ResponseOutcome, collect_responses
from boxbench.runner.plan import RunPlan

ModelOutcomes = dict[str, list[ResponseOutcome]]
ModelChecks = dict[str, ProfileCheckResult | None]


@dataclass(frozen=True)
class RunResult:
    run_id: str
    started_at: str
    finished_at: str
    tool_version: str
    plan: RunPlan
    models: tuple[ModelResult, ...]
    warnings: tuple[str, ...]


def run_calibration(
    plan: RunPlan,
    cache: ResponseCache,
    adapters: Mapping[str, Adapter],
    progress: Progress,
) -> tuple[ModelOutcomes, ModelChecks]:
    outcomes: ModelOutcomes = {}
    checks: ModelChecks = {}
    lookup = ClassLookup(plan.dataset.class_names)
    for model in plan.models:
        if not plan.calibration:
            outcomes[model.name] = []
            checks[model.name] = None
            continue
        progress(f"{model.name}: checking profile {model.profile.reference}")
        collected = collect_responses(
            model,
            plan.calibration,
            plan.dataset.class_names,
            cache,
            adapters[model.name],
            plan.options,
            progress,
            repeat=1,
        )
        outcomes[model.name] = collected
        checks[model.name] = profile_check_from_outcomes(
            model, plan.calibration, collected, lookup, plan.options.profile_margin
        )
    return outcomes, checks


def flagged_models(checks: ModelChecks) -> list[str]:
    return [name for name, check in checks.items() if check is not None and check.warning]


def run_models(
    plan: RunPlan,
    cache: ResponseCache,
    adapters: Mapping[str, Adapter],
    progress: Progress,
    calibration_outcomes: ModelOutcomes,
) -> ModelOutcomes:
    outcomes: ModelOutcomes = {}
    for model in plan.models:
        known = {
            (item.image_id, item.repeat_index): item
            for item in calibration_outcomes.get(model.name, [])
        }
        progress(f"{model.name}: {len(plan.sampled)} images, {plan.options.repeat} repeat(s)")
        outcomes[model.name] = collect_responses(
            model,
            plan.sampled,
            plan.dataset.class_names,
            cache,
            adapters[model.name],
            plan.options,
            progress,
            known=known,
        )
    return outcomes


def run_warnings(plan: RunPlan, checks: ModelChecks) -> list[str]:
    warnings = list(plan.dataset.issues.warnings())
    if not plan.calibration:
        warnings.append("calibration was skipped, so box profiles were not checked")
    for model in plan.models:
        if not model.profile.verified:
            warnings.append(
                f"{model.name}: profile {model.profile.reference} is unverified; "
                "no fixture confirms its box convention yet"
            )
        check = checks.get(model.name)
        if check is not None and check.warning:
            warnings.append(
                f"{model.name}: reading '{check.best.name}' ({check.best.convention.label}) "
                f"scored F1 {check.best.f1_50:.3f} on the calibration images against "
                f"{check.declared.f1_50:.3f} for profile {model.profile.reference}"
            )
    return warnings


def score_run(
    plan: RunPlan,
    outcomes: ModelOutcomes,
    checks: ModelChecks,
    prices: Mapping[str, Price],
    started_at: str,
    finished_at: str,
    tool_version: str,
) -> RunResult:
    models = tuple(
        score_model(
            model,
            plan.sampled,
            outcomes.get(model.name, []),
            plan.dataset.class_names,
            prices.get(model.entry.model),
            checks.get(model.name),
            plan.options.repeat,
        )
        for model in plan.models
    )
    return RunResult(
        run_id=plan.run_id,
        started_at=started_at,
        finished_at=finished_at,
        tool_version=tool_version,
        plan=plan,
        models=models,
        warnings=tuple(run_warnings(plan, checks)),
    )
