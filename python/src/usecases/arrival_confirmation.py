from __future__ import annotations

import logging
import re

import httpx

from infrastructure.spreadsheet.base_row import BaseRow
from shared.config import AppConfig
from yiwu_arrivals import ArrivalSnapshot
from yiwu_arrivals.domain import WarehouseOrder


def confirm_chatwork_arrivals(
    snapshot: ArrivalSnapshot, config: AppConfig, confirmations: dict[str, str],
) -> ArrivalSnapshot:
    orders = {order.number: order for order in snapshot.orders}
    for number, message_id in confirmations.items():
        url = f"https://api.chatwork.com/v2/rooms/{config.chatwork_room_id}/messages/{message_id}"
        response = httpx.get(url, headers={"X-ChatWorkToken": config.chatwork_api_token}, timeout=20.0)
        response.raise_for_status()
        message = response.json()
        body = str(message.get("body") or "")
        reply = re.sub(r"\[qt\].*?\[/qt\]", "", body, flags=re.DOTALL)
        sender = str(message.get("account", {}).get("account_id", ""))
        arrival_confirmed = "倉庫に届きました" in reply or any(
            line.strip() in {"もう届きました。", "もう届きました"}
            for line in reply.splitlines()
        )
        if sender != str(config.chatwork_to_account_id) or number not in body or not arrival_confirmed:
            raise ValueError(f"{number}: 徐さんの到着確認投稿を確認できません: {message_id}")
        orders[number] = WarehouseOrder(number, "", "Chatworkで到着確認済み", True)
        logging.getLogger(__name__).info("Chatwork到着確認: 注文=%s 投稿=%s", number, message_id)
    return ArrivalSnapshot(tuple(orders.values()))


def validate_received_rows(rows: list[BaseRow], snapshot: ArrivalSnapshot) -> None:
    for row in rows:
        numbers = str(row.get("注文番号") or "").splitlines()
        numbers = [number.strip() for number in numbers if number.strip()]
        if not numbers:
            raise ValueError(f"行{row.row_number}: 注文番号が空のため到着を確認できません")
        snapshot.require_received(numbers)
