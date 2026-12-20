import concurrent.futures
from collections.abc import Callable, Iterable, Sequence
from dataclasses import dataclass
from typing import Protocol

from boxbench.adapters.base import AdapterRequest, AdapterResponse
from boxbench.boxes.geometry import ImageSize
from boxbench.boxes.resize import ImageDescription, describe_image, encode_for_sending
from boxbench.cache.store import RequestRecord, ResponseCache, StoredResponse
from boxbench.datasets.model import ImageRecord
from boxbench.runner.plan import ModelPlan, RunOptions


class Adapter(Protocol):
    def send(self, request: AdapterRequest) -> AdapterResponse: ...


@dataclass(frozen=True)
class ResponseOutcome:
    image_id: str
    repeat_index: int
    cache_key: str
    from_cache: bool
    original_size: ImageSize
    sent_size: ImageSize
    response: StoredResponse


@dataclass(frozen=True)
class _Job:
    image: ImageRecord
    description: ImageDescription
    record: RequestRecord
    repeat_index: int


Progress = Callable[[str], None]
OutcomeKey = tuple[str, int]


def to_stored(response: AdapterResponse) -> StoredResponse:
    return StoredResponse(
        status=response.status.value,
        raw_text=response.raw_text,
        model_version_returned=response.model_version_returned,
        input_tokens=response.input_tokens,
        output_tokens=response.output_tokens,
        reported_cost=response.reported_cost,
        latency_ms=response.latency_ms,
        started_at=response.started_at,
        finished_at=response.finished_at,
        error_message=response.error_message,
    )


def request_record(
    model: ModelPlan, description: ImageDescription, class_names: Sequence[str]
) -> RequestRecord:
    prompt = model.profile.render_prompt(class_names, description.sent_size, model.entry.prompt)
    return RequestRecord(
        adapter=model.entry.adapter,
        endpoint_host=model.endpoint_host,
        model=model.entry.model,
        prompt_text=prompt,
        settings=model.settings.as_dict(),
        image_sha256=description.original_sha256,
        original_w=description.original_size.width,
        original_h=description.original_size.height,
        sent_w=description.sent_size.width,
        sent_h=description.sent_size.height,
        resize_rule=description.resize_rule,
    )


def _outcome(job: _Job, response: StoredResponse, from_cache: bool) -> ResponseOutcome:
    return ResponseOutcome(
        image_id=job.image.image_id,
        repeat_index=job.repeat_index,
        cache_key=job.record.cache_key(),
        from_cache=from_cache,
        original_size=job.description.original_size,
        sent_size=job.description.sent_size,
        response=response,
    )


def _call(adapter: Adapter, job: _Job, model: ModelPlan, timeout_s: float) -> AdapterResponse:
    prepared = encode_for_sending(job.description)
    request = AdapterRequest(
        image=prepared.data,
        media_type=prepared.media_type,
        prompt=job.record.prompt_text,
        settings=model.settings,
        timeout_s=timeout_s,
    )
    return adapter.send(request)


def _jobs(
    model: ModelPlan,
    images: Iterable[ImageRecord],
    repeat: int,
    class_names: Sequence[str],
) -> Iterable[_Job]:
    for image in images:
        description = describe_image(image.path, model.profile.resize)
        record = request_record(model, description, class_names)
        for repeat_index in range(repeat):
            yield _Job(image, description, record, repeat_index)


def collect_responses(
    model: ModelPlan,
    images: Sequence[ImageRecord],
    class_names: Sequence[str],
    cache: ResponseCache,
    adapter: Adapter,
    options: RunOptions,
    progress: Progress,
    repeat: int | None = None,
    known: dict[OutcomeKey, ResponseOutcome] | None = None,
) -> list[ResponseOutcome]:
    repeat_count = repeat if repeat is not None else options.repeat
    collected: dict[OutcomeKey, ResponseOutcome] = {}
    pending: dict[concurrent.futures.Future[AdapterResponse], _Job] = {}
    total = len(images) * repeat_count
    done = 0

    def finish(future: concurrent.futures.Future[AdapterResponse]) -> None:
        nonlocal done
        job = pending.pop(future)
        stored = to_stored(future.result())
        cache.store(job.record, job.repeat_index, stored)
        collected[(job.image.image_id, job.repeat_index)] = _outcome(job, stored, False)
        done += 1
        progress(f"{model.name}: {done}/{total} {job.image.image_id} {stored.status}")

    executor = concurrent.futures.ThreadPoolExecutor(max_workers=max(1, options.concurrency))
    try:
        for job in _jobs(model, images, repeat_count, class_names):
            key = (job.image.image_id, job.repeat_index)
            if known and key in known:
                collected[key] = known[key]
                done += 1
                continue
            cached = (
                cache.lookup(job.record.cache_key(), job.repeat_index)
                if options.read_cache
                else None
            )
            if cached is not None and cached.ok:
                collected[key] = _outcome(job, cached, True)
                done += 1
                continue
            while len(pending) >= max(1, options.concurrency):
                finished, _ = concurrent.futures.wait(
                    pending, return_when=concurrent.futures.FIRST_COMPLETED
                )
                for future in finished:
                    finish(future)
            pending[executor.submit(_call, adapter, job, model, options.timeout_s)] = job
        while pending:
            finished, _ = concurrent.futures.wait(
                pending, return_when=concurrent.futures.FIRST_COMPLETED
            )
            for future in finished:
                finish(future)
    finally:
        for future in [item for item in pending if item.done() and not item.cancelled()]:
            if future.exception() is None:
                finish(future)
        executor.shutdown(wait=False, cancel_futures=True)
    order = {image.image_id: index for index, image in enumerate(images)}
    return sorted(collected.values(), key=lambda item: (order[item.image_id], item.repeat_index))


def outcomes_from_cache(
    entries: Sequence[tuple[str, int, str, bool, ImageSize, ImageSize]],
    cache: ResponseCache,
) -> list[ResponseOutcome]:
    outcomes: list[ResponseOutcome] = []
    for image_id, repeat_index, cache_key, from_cache, original_size, sent_size in entries:
        stored = cache.lookup(cache_key, repeat_index) or StoredResponse(
            status="http_error",
            raw_text=None,
            model_version_returned=None,
            input_tokens=None,
            output_tokens=None,
            reported_cost=None,
            latency_ms=0.0,
            started_at="",
            finished_at="",
            error_message="response missing from cache",
        )
        outcomes.append(
            ResponseOutcome(
                image_id, repeat_index, cache_key, from_cache, original_size, sent_size, stored
            )
        )
    return outcomes
