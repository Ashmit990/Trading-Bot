"""
Typed data models for order requests and results.
"""

import re
from enum import Enum
from typing import Optional

from pydantic import BaseModel, field_validator, model_validator

_SYMBOL_PATTERN = re.compile(r"^[A-Z0-9]{5,20}$")


class OrderSide(str, Enum):
    BUY = "BUY"
    SELL = "SELL"


class OrderType(str, Enum):
    MARKET = "MARKET"
    LIMIT = "LIMIT"
    STOP_LIMIT = "STOP_LIMIT"  # maps to Binance's "STOP" order type


class OrderRequest(BaseModel):
    """Validated representation of a user's order request."""

    symbol: str
    side: OrderSide
    order_type: OrderType
    quantity: float
    price: Optional[float] = None
    stop_price: Optional[float] = None

    @field_validator("symbol", mode="before")
    @classmethod
    def normalize_and_check_symbol(cls, v: str) -> str:
        if not isinstance(v, str):
            raise ValueError("Symbol must be a string")
        v = v.strip().upper()
        if not _SYMBOL_PATTERN.match(v):
            raise ValueError(f"Invalid symbol '{v}'. Expected something like 'BTCUSDT'.")
        return v

    @field_validator("side", "order_type", mode="before")
    @classmethod
    def uppercase_enum_input(cls, v):
        if isinstance(v, str):
            return v.strip().upper()
        return v

    @field_validator("quantity")
    @classmethod
    def quantity_must_be_positive(cls, v: float) -> float:
        if v <= 0:
            raise ValueError(f"Quantity must be greater than 0, got {v}.")
        return v

    @field_validator("price")
    @classmethod
    def price_must_be_positive_if_given(cls, v: Optional[float]) -> Optional[float]:
        if v is not None and v <= 0:
            raise ValueError(f"Price must be greater than 0, got {v}.")
        return v

    @field_validator("stop_price")
    @classmethod
    def stop_price_must_be_positive_if_given(cls, v: Optional[float]) -> Optional[float]:
        if v is not None and v <= 0:
            raise ValueError(f"Stop price must be greater than 0, got {v}.")
        return v

    @model_validator(mode="after")
    def price_required_for_limit_orders(self) -> "OrderRequest":
        if self.order_type == OrderType.LIMIT and self.price is None:
            raise ValueError("Price is required for LIMIT orders.")

        if self.order_type == OrderType.STOP_LIMIT:
            if self.price is None:
                raise ValueError("Price is required for STOP_LIMIT orders.")
            if self.stop_price is None:
                raise ValueError("Stop price is required for STOP_LIMIT orders.")

        return self


class OrderResult(BaseModel):
    """Normalized, typed view of Binance's raw order response."""

    order_id: int
    symbol: str
    status: str
    side: str
    order_type: str
    executed_qty: float
    avg_price: Optional[float] = None
    raw_response: dict

    @classmethod
    def from_binance_response(cls, response: dict) -> "OrderResult":
        # Regular MARKET/LIMIT orders return orderId/status/type.
        # STOP (conditional/algo) orders come back through a different
        # schema instead: algoId/algoStatus/orderType/triggerPrice.
        is_algo_order = "algoId" in response and "orderId" not in response

        if is_algo_order:
            order_id = response.get("algoId")
            status = response.get("algoStatus")
            order_type = response.get("orderType")
        else:
            order_id = response.get("orderId")
            status = response.get("status")
            order_type = response.get("type")

        return cls(
            order_id=order_id,
            symbol=response.get("symbol"),
            status=status,
            side=response.get("side"),
            order_type=order_type,
            executed_qty=float(response.get("executedQty", 0) or 0),
            avg_price=(
                float(response["avgPrice"])
                if response.get("avgPrice") not in (None, "", "0.00000")
                else None
            ),
            raw_response=response,
        )