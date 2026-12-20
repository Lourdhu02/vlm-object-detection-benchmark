from pathlib import Path

import pytest

from boxbench.errors import ConfigError
from boxbench.runner.config import load_models_file, load_prices_file, resolve_api_key
from boxbench.runner.plan import model_plan

MODELS = """
models:
  - name: qwen-local
    adapter: openai-compatible
    base_url: http://localhost:11434/v1
    model: qwen3-vl:8b
    profile: qwen3-vl@1
    notes: q4_K_M on one GPU
  - name: gemini
    adapter: gemini
    model: gemini-test
    profile: gemini@1
    api_key_env: GEMINI_API_KEY
    temperature: null
    max_output_tokens: 1024
"""


def write(tmp_path: Path, name: str, text: str) -> Path:
    path = tmp_path / name
    path.write_text(text, encoding="utf-8")
    return path


def test_loads_models_file_and_plans_local_and_hosted(tmp_path: Path) -> None:
    entries = load_models_file(write(tmp_path, "models.yaml", MODELS))
    local, hosted = entries
    assert local.profile.reference == "qwen3-vl@1"
    assert local.temperature == 0.0
    assert local.notes == "q4_K_M on one GPU"
    assert hosted.temperature is None
    assert hosted.max_output_tokens == 1024
    local_plan, hosted_plan = model_plan(local), model_plan(hosted)
    assert not local_plan.hosted
    assert local_plan.endpoint_host == "localhost:11434"
    assert hosted_plan.hosted
    assert hosted_plan.endpoint_host == "generativelanguage.googleapis.com:443"
    assert hosted_plan.settings.json_output


def test_bare_list_and_profile_file_relative_to_models_file(tmp_path: Path) -> None:
    write(
        tmp_path,
        "mine.yaml",
        "name: mine\nversion: 1\norder: xyxy\nscale: pixels\nframe: original\n"
        "parser: json\nprompt: find $classes\nsource: https://example.org\nevidence: '[I]'\n",
    )
    text = (
        "- name: a\n  adapter: openai-compatible\n  base_url: http://10.0.0.2:8000/v1\n"
        "  model: m\n  profile: mine.yaml\n  hosted: true\n"
    )
    entry = load_models_file(write(tmp_path, "models.yaml", text))[0]
    assert entry.profile.reference == "mine@1"
    assert model_plan(entry).hosted


def gemini_entry(extra: str = "", name: str = "a") -> str:
    fields = f"name: '{name}', adapter: gemini, api_key_env: K, model: m, profile: gemini@1"
    return f"- {{{fields}{extra}}}\n"


def local_entry(base_url: str | None) -> str:
    url = f", base_url: '{base_url}'" if base_url else ""
    return f"- {{name: a, adapter: openai-compatible, model: m, profile: gemini@1{url}}}\n"


@pytest.mark.parametrize(
    ("text", "message"),
    [
        ("models: []\n", "non-empty list"),
        ("models: [unclosed\n", "cannot read models file"),
        ("- 3\n", "must be a mapping"),
        ("- {name: a, adapter: x, model: m, profile: gemini@1}\n", "adapter must be one of"),
        (
            "- {name: a, adapter: gemini, model: m, profile: gemini@1}\n",
            "'api_key_env' is required",
        ),
        (local_entry(None), "'base_url' is required"),
        (local_entry("http://u:p@h/v1"), "must not contain credentials"),
        (local_entry("http://h/v1?key=1"), "must not contain credentials"),
        (local_entry("ftp://h"), "must start with http"),
        (gemini_entry().replace("K,", "'BAD-NAME',"), "variable name"),
        (gemini_entry(", hosted: 2"), "true or false"),
        (gemini_entry(", max_output_tokens: 0"), "positive integer"),
        (gemini_entry(", temperature: hot"), "number or null"),
        (gemini_entry(", colour: red"), "unknown fields colour"),
        (gemini_entry(name=""), "non-empty string"),
        (gemini_entry().replace("gemini@1", "nothing@1"), "unknown profile"),
        (gemini_entry() + gemini_entry(), "duplicate names a"),
    ],
)
def test_invalid_models_files_are_config_errors(tmp_path: Path, text: str, message: str) -> None:
    with pytest.raises(ConfigError, match=message):
        load_models_file(write(tmp_path, "models.yaml", text))


def test_missing_models_file_is_a_config_error(tmp_path: Path) -> None:
    with pytest.raises(ConfigError, match="cannot read models file"):
        load_models_file(tmp_path / "absent.yaml")


def test_api_key_comes_only_from_named_variable(tmp_path: Path) -> None:
    entry = load_models_file(write(tmp_path, "models.yaml", MODELS))[1]
    assert resolve_api_key(entry, {"GEMINI_API_KEY": "value"}) == "value"
    with pytest.raises(ConfigError, match="GEMINI_API_KEY is not set"):
        resolve_api_key(entry, {})
    local = load_models_file(write(tmp_path, "models.yaml", MODELS))[0]
    assert resolve_api_key(local, {}) is None


PRICES = """
prices:
  - model: gemini-test
    input_per_million: 0.3
    output_per_million: 2.5
    currency: USD
    checked_on: 2026-12-18
    source: https://example.org/pricing
    tier: standard
"""


def test_loads_prices_with_date_and_source(tmp_path: Path) -> None:
    price = load_prices_file(write(tmp_path, "prices.yaml", PRICES))["gemini-test"]
    assert price.checked_on == "2026-12-18"
    assert price.input_per_million == 0.3
    assert price.tier == "standard"


@pytest.mark.parametrize(
    ("change", "message"),
    [
        (("    checked_on: 2026-12-18\n", ""), "'checked_on' is required"),
        (("source: https://example.org/pricing", "source: a shop"), "URL of the pricing page"),
        (("input_per_million: 0.3", "input_per_million: -1"), "zero or more"),
        (("tier: standard", "tier: standard\n    discount: 5"), "unknown fields discount"),
    ],
)
def test_invalid_prices_are_config_errors(
    tmp_path: Path, change: tuple[str, str], message: str
) -> None:
    text = PRICES.replace(*change)
    with pytest.raises(ConfigError, match=message):
        load_prices_file(write(tmp_path, "prices.yaml", text))


def test_price_entry_must_be_a_mapping(tmp_path: Path) -> None:
    with pytest.raises(ConfigError, match="must be a mapping"):
        load_prices_file(write(tmp_path, "prices.yaml", "- 1\n"))
