from unittest.mock import Mock

import pytest

from yiwu_arrivals import ArrivalSnapshot
from usecases import batch_print_labels as batch


def test_arrival_failure_stops_before_amazon_or_sheet_writes(monkeypatch: pytest.MonkeyPatch) -> None:
    amazon = Mock()
    sheet = Mock()
    monkeypatch.setattr(batch, "refresh_arrivals", Mock(side_effect=RuntimeError("Chrome unavailable")))
    monkeypatch.setattr(batch, "get_auth_token", amazon)
    monkeypatch.setattr(batch, "PurchaseSheet", sheet)
    with pytest.raises(RuntimeError, match="Chrome unavailable"):
        batch.batch_print_labels(Mock(), Mock())
    amazon.assert_not_called()
    sheet.assert_not_called()


def test_rows_with_multiple_orders_need_all_orders_received() -> None:
    snapshot = ArrivalSnapshot.from_report({"visible_tabs": ["受取済み"], "tabs": [{
        "name": "受取済み", "expected_count": 1, "orders": [{
            "order_number": "Y001", "warehoused_at": "2026-10-23 12:00:00", "product_name": "商品"
        }]
    }]})
    row = Mock()
    row.row_number = 300
    row.get.return_value = "Y001\nY002"
    with pytest.raises(ValueError, match="Y002"):
        batch.validate_received_rows([row], snapshot)


def test_empty_order_number_is_rejected() -> None:
    row = Mock()
    row.row_number = 300
    row.get.return_value = ""
    with pytest.raises(ValueError, match="注文番号"):
        batch.validate_received_rows([row], ArrivalSnapshot(()))


def test_direct_instruction_creation_also_stops_on_arrival_failure(monkeypatch: pytest.MonkeyPatch) -> None:
    from usecases import print_labels

    amazon = Mock()
    monkeypatch.setattr(print_labels, "refresh_arrivals", Mock(side_effect=RuntimeError("Chrome unavailable")))
    monkeypatch.setattr(print_labels, "get_auth_token", amazon)
    with pytest.raises(RuntimeError, match="Chrome unavailable"):
        print_labels.generate_labels_and_instructions(Mock(), Mock(), Mock(), [300])
    amazon.assert_not_called()
