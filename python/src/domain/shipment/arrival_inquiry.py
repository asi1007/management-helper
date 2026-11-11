from dataclasses import dataclass


@dataclass(frozen=True)
class InquiryProduct:
    name: str
    asin: str
    quantity: str


@dataclass(frozen=True)
class InquiryOrder:
    number: str
    purchased_on: str
    products: tuple[InquiryProduct, ...]
