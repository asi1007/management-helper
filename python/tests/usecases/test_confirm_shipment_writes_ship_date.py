from datetime import date
from unittest.mock import MagicMock, patch

import pytest

from usecases.confirm_inbound_shipment import confirm_inbound_shipment


@pytest.mark.parametrize("transport_fails", [False, True])
def test_ship_date_is_saved_only_after_confirmation(transport_fails: bool) -> None:
    module = "usecases.confirm_inbound_shipment"
    sheet = MagicMock()
    ship_date = date(2026, 11, 6)
    with (
        patch(f"{module}.PurchaseSheet", return_value=sheet),
        patch(f"{module}.get_auth_token"),
        patch(f"{module}.InboundPlanCreator") as creator,
        patch(f"{module}._resolve_inbound_plan_id", return_value="plan"),
        patch(f"{module}._apply_packing"),
        patch(f"{module}._apply_placement", return_value=("placement", "shipment")),
        patch(f"{module}._apply_delivery_window"),
        patch(f"{module}._apply_transportation") as transportation,
        patch(f"{module}._write_shipment_confirmation_id"),
    ):
        creator.return_value.get_shipment.return_value = {"shipmentConfirmationId": "FBA15GHML0X3"}
        sheet.data = [MagicMock(row_number=179), MagicMock(row_number=185)]
        if transport_fails:
            transportation.side_effect = RuntimeError("transport failed")
            with pytest.raises(RuntimeError, match="transport failed"):
                confirm_inbound_shipment(MagicMock(), MagicMock(), [179, 185], carton_text="1：50*40*23 18KG", ship_date=ship_date)
            sheet.update_cells.assert_not_called()
        else:
            confirm_inbound_shipment(MagicMock(), MagicMock(), [179, 185], carton_text="1：50*40*23 18KG", ship_date=ship_date)
            sheet.update_cells.assert_called_once_with([
                (179, "発送日", "2026/11/06"),
                (185, "発送日", "2026/11/06"),
            ])
