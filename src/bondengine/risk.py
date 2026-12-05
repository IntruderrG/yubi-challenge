"""Interest-rate risk via central finite differences on the dirty price."""
from dataclasses import dataclass
from datetime import date
from decimal import Decimal

from .bond import Bond
from .pricing import price_from_yield
from .schedule import generate_schedule

BUMP = Decimal("0.0001")        # 1 basis point


@dataclass(frozen=True)
class RiskResult:
    macaulay: Decimal           # years
    modified: Decimal           # years
    convexity: Decimal          # years^2
    dv01: Decimal               # price change (per 100 face) for a 1bp rise in yield


def risk_measures(bond: Bond, settle: date, ytm: Decimal) -> RiskResult:
    flows = generate_schedule(bond)
    p0 = price_from_yield(bond, settle, ytm, flows).dirty
    up = price_from_yield(bond, settle, ytm + BUMP, flows).dirty
    dn = price_from_yield(bond, settle, ytm - BUMP, flows).dirty
    modified = -(up - dn) / (2 * BUMP * p0)
    convexity = (up + dn - 2 * p0) / (BUMP ** 2 * p0)
    macaulay = modified * (1 + ytm / Decimal(bond.frequency))
    dv01 = -(up - dn) / 2
    return RiskResult(macaulay, modified, convexity, dv01)