from __future__ import annotations

import pytest

from domain.shipment.unfulfillable_items import UnfulfillableItemsError, extract_unfulfillable_skus

UNFULFILLABLE_PROBLEM = {
    "severity": "ERROR",
    "code": "FBA_INB_0364",
    "details": "There's an input error with the resource 'po1c08d88b-f95d-465e-b683-810391cda98a'.",
    "message": (
        "ERROR: Something went wrong with placement. Please regenerate the packing options. "
        "Validation failed due to: Units in the request are not fulfillable., for items: "
        "Item{asin=B0G1J3NW6Y, mSku=LK-EMGO-63DL, fnsku=X001BZE9Q9, condition=NewItem, numberOfUnits=500}"
    ),
}

STALE_PACKING_PROBLEM = {
    "severity": "ERROR",
    "code": "FBA_INB_0364",
    "message": "ERROR: Something went wrong with placement. Please regenerate the packing options. {details}",
}


def test_納品不可のSKUを取り出す() -> None:
    assert extract_unfulfillable_skus([UNFULFILLABLE_PROBLEM]) == ["LK-EMGO-63DL"]


def test_複数のSKUを重複なく取り出す() -> None:
    problem = {
        **UNFULFILLABLE_PROBLEM,
        "message": "not fulfillable., for items: Item{mSku=A-1, numberOfUnits=1}, Item{mSku=B-2}, Item{mSku=A-1}",
    }
    assert extract_unfulfillable_skus([problem]) == ["A-1", "B-2"]


def test_SKUを含まない0364は対象外() -> None:
    assert extract_unfulfillable_skus([STALE_PACKING_PROBLEM]) == []


def test_エラーにSellerCentralで直す案内を含む() -> None:
    error = UnfulfillableItemsError(["LK-EMGO-63DL"])
    assert error.skus == ["LK-EMGO-63DL"]
    assert "LK-EMGO-63DL" in str(error)
    assert "Seller Central" in str(error)


def test_wait_operationが納品不可のSKUを報告する(mocker) -> None:
    from infrastructure.amazon.inbound_plan_creator import InboundPlanCreator

    response = mocker.Mock()
    response.json.return_value = {"operationStatus": "FAILED", "operationProblems": [UNFULFILLABLE_PROBLEM]}
    mocker.patch("infrastructure.amazon.inbound_plan_creator.httpx.get", return_value=response)

    with pytest.raises(UnfulfillableItemsError) as raised:
        InboundPlanCreator("token")._wait_operation("op-1")

    assert raised.value.skus == ["LK-EMGO-63DL"]
