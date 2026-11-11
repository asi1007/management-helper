from datetime import date
from unittest.mock import Mock

import pytest

from usecases.inquire_arrival import collect_inquiry_orders, build_arrival_inquiry


def row(order: str, asin: str, purchased: str, arrived: str = "") -> dict:
    return {"注文番号": order, "ASIN": asin, "購入日": purchased, "到着日": arrived,
            "商品名": "テスト商品", "購入数": "300"}


def test_asin_and_order_are_resolved_independently_and_grouped() -> None:
    rows = [row("Y001", "B001", "09-28"), row("Y005", "B005", "09-28"), row("Y005", "B006", "09-28")]
    orders = collect_inquiry_orders(rows, ["Y005", "B001"], "09-28")
    assert {o.number for o in orders} == {"Y001", "Y005"}
    assert len(next(o for o in orders if o.number == "Y005").products) == 2


def test_purchase_date_limits_repeated_asin_orders() -> None:
    rows = [row("Y001", "B001", "09-28"), row("Y002", "B001", "10-21")]
    assert [o.number for o in collect_inquiry_orders(rows, ["B001"], "09-28")] == ["Y001"]


def test_arrived_rows_are_not_reported_as_unarrived() -> None:
    with pytest.raises(ValueError, match="未到着"):
        collect_inquiry_orders([row("Y001", "B001", "09-28", "10/01")], ["Y001"], None)


def test_unknown_identifier_stops_instead_of_sending_partial_inquiry() -> None:
    with pytest.raises(ValueError, match="UNKNOWN"):
        collect_inquiry_orders([row("Y001", "B001", "09-28")], ["Y001", "UNKNOWN"], None)


def test_inquiry_does_not_assert_that_physical_goods_are_missing() -> None:
    orders = collect_inquiry_orders([row("Y001", "B001", "09-28")], ["Y001"], None)
    message = build_arrival_inquiry(orders, date(2026, 10, 23), "986396")
    assert "Y001" in message and "https://www.amazon.co.jp/dp/B001" in message
    assert "到着の有無" in message and "現在の状況" in message
    assert "到着予定" not in message and "内訳" not in message
    assert "未記入" in message


@pytest.mark.parametrize("existing", [None, "12345"])
def test_post_is_verified_and_existing_message_is_not_resent(monkeypatch: pytest.MonkeyPatch, existing: str | None) -> None:
    from usecases import inquire_arrival as module

    sheet = Mock(all_data=[row("Y001", "B001", "09-28")])
    config = Mock(chatwork_api_token="test", chatwork_room_id="room", chatwork_to_account_id="986396")
    monkeypatch.setattr(module, "PurchaseSheet", Mock(return_value=sheet))
    monkeypatch.setattr(module, "_find_post", Mock(side_effect=[existing, "12345"]))
    sender = Mock()
    monkeypatch.setattr(module, "_send_to_chatwork", sender)
    module.inquire_arrival(config, Mock(), ["Y001"], send=True)
    assert sender.call_count == (0 if existing else 1)


def test_uncertain_send_is_not_retried(monkeypatch: pytest.MonkeyPatch) -> None:
    from usecases import inquire_arrival as module

    monkeypatch.setattr(module, "PurchaseSheet", Mock(return_value=Mock(all_data=[row("Y001", "B001", "09-28")])))
    monkeypatch.setattr(module, "_find_post", Mock(return_value=None))
    sender = Mock()
    monkeypatch.setattr(module, "_send_to_chatwork", sender)
    config = Mock(chatwork_api_token="test", chatwork_room_id="room", chatwork_to_account_id="986396")
    with pytest.raises(RuntimeError, match="重複送信せず"):
        module.inquire_arrival(config, Mock(), ["Y001"], send=True)
    sender.assert_called_once()
