from __future__ import annotations

import re
from typing import Any

# 過去の納品で「予定以上の数量」などの納品不備が未承諾のまま残っていると、
# その SKU を含む納品プランは作れない。解消は Seller Central の画面でしかできない。
DEFECT_PROBLEM_CODE = "FBA_INB_0054"
DEFECT_DASHBOARD_URL = "https://sellercentral.amazon.co.jp/fba/inboundperformancedashboard"
_RESOURCE_PATTERN = re.compile(r"resource '([^']+)'")


def extract_defect_skus(problems: list[dict[str, Any]]) -> list[str]:
    skus: list[str] = []
    for problem in problems:
        if problem.get("code") != DEFECT_PROBLEM_CODE:
            continue
        match = _RESOURCE_PATTERN.search(str(problem.get("details", "")))
        if match and match.group(1) not in skus:
            skus.append(match.group(1))
    return skus


class InboundDefectError(RuntimeError):
    def __init__(self, skus: list[str]) -> None:
        self.skus = skus
        super().__init__(
            f"納品不備が未解消のため納品プランを作れません ({DEFECT_PROBLEM_CODE}): SKU={', '.join(skus)}\n"
            f"  {DEFECT_DASHBOARD_URL} で不備を承諾してから再実行してください（/resolve-inbound-defect）"
        )
