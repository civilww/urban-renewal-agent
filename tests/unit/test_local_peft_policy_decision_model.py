from __future__ import annotations

import json
from contextlib import nullcontext
from pathlib import Path

from urban_renewal_agent.infrastructure.policy_decision_adapters import (
    LocalPeftPolicyDecisionModel,
    LocalPeftPolicyDecisionModelSettings,
    LocalPeftRuntime,
)


def test_local_peft_model_uses_training_metadata_for_auditable_adapter_identity(
    tmp_path: Path,
) -> None:
    (tmp_path / "cityagent-training-metadata.json").write_text(
        json.dumps({"base_model_id": "local-base", "adapter_id": "policy-action-lora-v1"}),
        encoding="utf-8",
    )
    model = LocalPeftPolicyDecisionModel(
        LocalPeftPolicyDecisionModelSettings(tmp_path),
        runtime_loader=lambda adapter_dir, base_model_id: _runtime(adapter_dir, base_model_id),
    )

    response = model.generate("只输出 JSON")

    assert response.text == '{"decision":"refuse"}'
    assert response.model_id == "local-base"
    assert response.adapter_id == "policy-action-lora-v1"
    assert response.input_tokens == 3
    assert response.output_tokens == 2


def test_local_peft_model_rejects_missing_or_invalid_metadata_before_loading_runtime(
    tmp_path: Path,
) -> None:
    model = LocalPeftPolicyDecisionModel(
        LocalPeftPolicyDecisionModelSettings(tmp_path),
        runtime_loader=lambda *_args: (_ for _ in ()).throw(AssertionError("must not load")),
    )

    try:
        model.generate("prompt")
    except RuntimeError as error:
        assert "metadata" in str(error)
    else:
        raise AssertionError("missing adapter metadata must be rejected")


def test_local_peft_model_rejects_base_adapter_identity_after_normalization(tmp_path: Path) -> None:
    (tmp_path / "cityagent-training-metadata.json").write_text(
        json.dumps({"base_model_id": "local-base", "adapter_id": " base "}),
        encoding="utf-8",
    )
    model = LocalPeftPolicyDecisionModel(
        LocalPeftPolicyDecisionModelSettings(tmp_path),
        runtime_loader=lambda *_args: (_ for _ in ()).throw(AssertionError("must not load")),
    )

    try:
        model.generate("prompt")
    except RuntimeError as error:
        assert "trained adapter identity" in str(error)
    else:
        raise AssertionError("base adapter identity must be rejected after normalization")


def _runtime(adapter_dir: Path, base_model_id: str) -> LocalPeftRuntime:
    assert adapter_dir.name.startswith("test_local")
    assert base_model_id == "local-base"
    return LocalPeftRuntime(_Model(), _Tokenizer(), nullcontext)


class _Model:
    device = "cpu"

    def eval(self) -> None:
        return None

    def generate(self, input_ids: _Tensor, **kwargs: object) -> list[list[int]]:
        assert kwargs == {"max_new_tokens": 800, "do_sample": False}
        return [[1, 2, 3, 4, 5]]


class _Tokenizer:
    def apply_chat_template(self, messages: list[dict[str, str]], **kwargs: object) -> _Tensor:
        assert messages == [{"role": "user", "content": "只输出 JSON"}]
        assert kwargs == {
            "tokenize": True,
            "add_generation_prompt": True,
            "return_tensors": "pt",
        }
        return _Tensor([1, 2, 3])

    def decode(self, token_ids: list[int], **kwargs: object) -> str:
        assert token_ids == [4, 5]
        assert kwargs == {"skip_special_tokens": True}
        return '{"decision":"refuse"}'


class _Tensor:
    def __init__(self, ids: list[int]) -> None:
        self._ids = ids
        self.shape = (1, len(ids))

    def to(self, device: str) -> _Tensor:
        assert device == "cpu"
        return self
