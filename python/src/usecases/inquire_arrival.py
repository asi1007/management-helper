from __future__ import annotations

from collections import defaultdict
from datetime import date
from typing import Any

import click
import httpx

from domain.shipment.arrival_inquiry import InquiryOrder, InquiryProduct
from infrastructure.spreadsheet.base_sheets_repository import BaseSheetsRepository
from infrastructure.spreadsheet.purchase_sheet import PurchaseSheet
from shared.config import AppConfig
from usecases.inquire_undelivered import CHATWORK_MESSAGE_URL, _send_to_chatwork


def collect_inquiry_orders(
    rows: list[Any], identifiers: list[str], purchased_on: str | None,
) -> list[InquiryOrder]:
    grouped: dict[str, list[Any]] = defaultdict(list)
    matched: set[str] = set()
    for row in rows:
        if str(row.get("到着日") or "").strip() not in ("", "#N/A"):
            continue
        purchased = str(row.get("購入日") or "").strip()
        if purchased_on and purchased != purchased_on:
            continue
        numbers = [n.strip() for n in str(row.get("注文番号") or "").splitlines() if n.strip()]
        asin = str(row.get("ASIN") or "").strip()
        hits = set(identifiers) & (set(numbers) | {asin})
        if not hits:
            continue
        matched.update(hits)
        for number in numbers:
            grouped[number].append(row)
    missing = sorted(set(identifiers) - matched)
    if missing:
        raise ValueError(f"未到着の対象行が見つかりません: {missing}")
    return [InquiryOrder(number, str(items[0].get("購入日") or ""), tuple(
        InquiryProduct(str(r.get("商品名") or ""), str(r.get("ASIN") or ""), str(r.get("購入数") or ""))
        for r in items
    )) for number, items in sorted(grouped.items())]


def build_arrival_inquiry(orders: list[InquiryOrder], today: date, to_account_id: str) -> str:
    lines = [f"[To:{to_account_id}]徐雪蘭さん", f"【到着状況の確認 {today:%Y-%m-%d}】",
             "お世話になっております。下記注文について、仕入管理の到着日が未記入のため確認をお願いいたします。", ""]
    for order in orders:
        lines.append(f"■ 注文番号：{order.number}（購入日：{order.purchased_on}）")
        for product in order.products:
            lines.extend([f"・{product.name}：{product.quantity}個", f"  https://www.amazon.co.jp/dp/{product.asin}"])
    lines.extend(["", "義烏倉庫への到着の有無と、現在の状況を教えてください。"])
    return "\n".join(lines)


def _find_post(config: AppConfig, message: str) -> str | None:
    response = httpx.get(CHATWORK_MESSAGE_URL.format(room_id=config.chatwork_room_id),
                         headers={"X-ChatWorkToken": config.chatwork_api_token},
                         params={"force": 1}, timeout=30.0)
    response.raise_for_status()
    return next((str(m["message_id"]) for m in response.json() if m.get("body") == message), None)


def inquire_arrival(
    config: AppConfig, repo: BaseSheetsRepository, identifiers: list[str],
    *, purchased_on: str | None = None, send: bool = False,
) -> str:
    sheet = PurchaseSheet(repo, config.sheet_id, config.purchase_sheet_name)
    orders = collect_inquiry_orders(sheet.all_data, identifiers, purchased_on)
    message = build_arrival_inquiry(orders, date.today(), config.chatwork_to_account_id)
    click.echo(message)
    if not send:
        return message
    if not config.chatwork_api_token or not config.chatwork_room_id or not config.chatwork_to_account_id:
        raise ValueError("Chatworkの送信設定がありません")
    message_id = _find_post(config, message)
    if message_id is None:
        _send_to_chatwork(config, message)
        message_id = _find_post(config, message)
    if message_id is None:
        raise RuntimeError("送信後の投稿を確認できません。重複送信せずChatworkを確認してください")
    click.echo(f"送信確認: https://www.chatwork.com/#!rid{config.chatwork_room_id}-{message_id}")
    return message
