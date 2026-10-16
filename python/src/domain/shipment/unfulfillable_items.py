from __future__ import annotations

import re
from typing import Any

# 出品が BUYABLE で eligibility も「納品可」なのに、confirmPackingOption が
# FBA_INB_0364 と共に「納品できない商品」を返すことがある。理由は API から分からず、
# Seller Central で納品できる状態にするしかない（2026-10-14 電池入りルーペ）。
UNFULFILLABLE_MARKER = "not fulfillable"
_MSKU_PATTERN = re.compile(r"mSku=([^,}\s]+)")


def extract_unfulfillable_skus(problems: list[dict[str, Any]]) -> list[str]:
    skus: list[str] = []
    for problem in problems:
        message = str(problem.get("message", ""))
        if UNFULFILLABLE_MARKER not in message:
            continue
        for sku in _MSKU_PATTERN.findall(message):
            if sku not in skus:
                skus.append(sku)
    return skus


class UnfulfillableItemsError(RuntimeError):
    def __init__(self, skus: list[str]) -> None:
        self.skus = skus
        super().__init__(
            f"納品できない商品があるため梱包オプションを確定できません: SKU={', '.join(skus)}\n"
            "  Seller Central で納品できる状態にしてから再実行してください。"
            "同じ箱に入っているのでプランから外すことはできません"
        )
