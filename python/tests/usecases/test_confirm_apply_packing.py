from __future__ import annotations

from typing import Any

import pytest

from usecases.confirm_inbound_shipment import _apply_packing

CARTONS = [{"count": 2, "length": 50, "width": 40, "height": 23, "weight": 18.0}]


class FakeCreator:
    def __init__(self, options_after_generate: list[dict[str, Any]]) -> None:
        self.calls: list[str] = []
        self._options = options_after_generate
        self.confirmed: list[str] = []

    def generate_packing_options(self, inbound_plan_id: str) -> dict[str, Any]:
        self.calls.append("generate")
        return {}

    def list_packing_options(self, inbound_plan_id: str) -> list[dict[str, Any]]:
        self.calls.append("list")
        return self._options

    def confirm_packing_option(self, inbound_plan_id: str, packing_option_id: str) -> dict[str, Any]:
        self.calls.append("confirm")
        self.confirmed.append(packing_option_id)
        return {}

    def get_packing_group_id(self, inbound_plan_id: str) -> str:
        return "pg-1"

    def get_packing_group_items(self, inbound_plan_id: str, packing_group_id: str) -> list[dict[str, Any]]:
        return [{"msku": "A"}]

    def set_packing_information(self, inbound_plan_id: str, body: dict[str, Any]) -> dict[str, Any]:
        self.calls.append("set")
        return {}


def test_梱包オプションを作り直してから確定する() -> None:
    creator = FakeCreator([{"packingOptionId": "po-new", "status": "OFFERED"}])

    _apply_packing(creator, "wf-1", CARTONS)  # type: ignore[arg-type]

    assert creator.calls == ["generate", "list", "confirm", "set"]
    assert creator.confirmed == ["po-new"]


def test_前回失敗して残ったACCEPTEDの梱包オプションは使わない() -> None:
    creator = FakeCreator([
        {"packingOptionId": "po-old", "status": "ACCEPTED"},
        {"packingOptionId": "po-new", "status": "OFFERED"},
    ])

    _apply_packing(creator, "wf-1", CARTONS)  # type: ignore[arg-type]

    assert creator.confirmed == ["po-new"]


def test_確定できる梱包オプションが無ければ止める() -> None:
    creator = FakeCreator([{"packingOptionId": "po-old", "status": "ACCEPTED"}])

    with pytest.raises(RuntimeError, match="packingOption"):
        _apply_packing(creator, "wf-1", CARTONS)  # type: ignore[arg-type]

    assert "confirm" not in creator.calls
