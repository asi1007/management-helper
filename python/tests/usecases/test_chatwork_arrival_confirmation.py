from unittest.mock import Mock

import pytest

from yiwu_arrivals import ArrivalSnapshot
from usecases.arrival_confirmation import confirm_chatwork_arrivals


@pytest.mark.parametrize("account,body,accepted", [
    ("986396", "注文番号：Y001\n倉庫に届きました。", True),
    ("986396", "[qt]注文番号：Y001[/qt]\n確認しました。\nもう届きました。", True),
    ("986396", "[qt]注文番号：Y001\nもう届きました。[/qt]\n確認しています。", False),
    ("986396", "注文番号：Y001\n一部はもう届きました。", False),
    ("5437457", "注文番号：Y001\n倉庫に届きました。", False),
    ("986396", "注文番号：Y002\n倉庫に届きました。", False),
    ("986396", "注文番号：Y001\nこの荷物はまだ届かないです。", False),
])
def test_confirmation_requires_supplier_order_and_arrival_statement(
    monkeypatch: pytest.MonkeyPatch, account: str, body: str, accepted: bool,
) -> None:
    from usecases import arrival_confirmation as module

    response = Mock()
    response.json.return_value = {"account": {"account_id": account}, "body": body}
    monkeypatch.setattr(module.httpx, "get", Mock(return_value=response))
    config = Mock(chatwork_to_account_id="986396", chatwork_room_id="room", chatwork_api_token="test")
    if accepted:
        snapshot = confirm_chatwork_arrivals(ArrivalSnapshot(()), config, {"Y001": "123"})
        snapshot.require_received(["Y001"])
        with pytest.raises(ValueError):
            snapshot.require_received(["Y002"])
    else:
        with pytest.raises(ValueError):
            confirm_chatwork_arrivals(ArrivalSnapshot(()), config, {"Y001": "123"})
