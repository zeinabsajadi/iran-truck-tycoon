"""Game money, the payable account (debt) and the ledger.

Rules
1. A voluntary expense (repair, purchase, inspection, fare) needs cash.
2. A mandatory expense uses the trip escrow first, then cash; the rest becomes debt.
3. Debt has no cap and no interest. It is repaid only from settlements and truck sales.
4. Cash and debt are never negative.
"""

from dataclasses import dataclass, field

from .errors import require
from .money import apply_bp


@dataclass(frozen=True)
class Entry:
    account: str  # cash | payable | escrow
    kind: str
    amount: int
    balance: int
    minute: int


@dataclass
class Wallet:
    cash: int = 0
    payable: int = 0
    escrow: int = 0  # the freight advance, usable only for that trip
    entries: list[Entry] = field(default_factory=list)
    totals: dict[str, int] = field(default_factory=dict)
    clock: int = 0

    def _post(self, account: str, kind: str, amount: int) -> None:
        if not amount:
            return
        balance = getattr(self, account) + amount
        require(balance >= 0, "NEGATIVE_BALANCE", f"{account} {kind}")
        setattr(self, account, balance)
        self.entries.append(Entry(account, kind, amount, balance, self.clock))
        key = f"{account}:{kind}"
        self.totals[key] = self.totals.get(key, 0) + amount

    def opening(self, amount: int) -> None:
        self._post("cash", "opening", amount)

    def receive(self, kind: str, amount: int) -> None:
        require(amount >= 0, "BAD_AMOUNT", kind)
        self._post("cash", kind, amount)

    def spend(self, kind: str, amount: int) -> None:
        """Voluntary spending: never creates debt."""
        require(amount >= 0, "BAD_AMOUNT", kind)
        require(self.cash >= amount, "INSUFFICIENT_FUNDS", f"{kind} needs {amount}")
        self._post("cash", kind, -amount)

    def charge(self, kind: str, amount: int) -> None:
        """Mandatory spending: escrow, then cash, then debt."""
        require(amount >= 0, "BAD_AMOUNT", kind)
        from_escrow = min(self.escrow, amount)
        self._post("escrow", kind, -from_escrow)
        from_cash = min(self.cash, amount - from_escrow)
        self._post("cash", kind, -from_cash)
        self._post("payable", kind, amount - from_escrow - from_cash)

    def advance(self, amount: int) -> None:
        require(self.escrow == 0, "ADVANCE_OUTSTANDING")
        self._post("escrow", "advance", amount)

    def settle(
        self, *, gross: int, commission: int, penalty: int, advance: int, repayment_bp: int
    ) -> int:
        """Close a trip and return the debt repaid.

        net_due   = gross - commission - penalty - (advance already spent from escrow)
        repayment = min(debt before settlement, repayment_bp of gross, max(net_due, 0))
        """
        require(min(gross, commission, penalty, advance) >= 0, "BAD_AMOUNT", "settlement")
        leftover = self.escrow
        spent = advance - leftover
        require(spent >= 0, "BAD_AMOUNT", "advance smaller than escrow")
        debt_before = self.payable
        # The unused advance goes back to the payer; it is already part of net_due below.
        self._post("escrow", "advance_closed", -leftover)
        net_due = gross - commission - penalty - spent
        if net_due >= 0:
            self._post("cash", "settlement", net_due)
        else:
            self.charge("settlement_shortfall", -net_due)
        repaid = min(debt_before, apply_bp(gross, repayment_bp), max(net_due, 0))
        self._post("cash", "debt_repayment", -repaid)
        self._post("payable", "debt_repayment", -repaid)
        return repaid

    def repay_from_sale(self) -> int:
        """Sale proceeds clear debt first, so debt cannot become an interest-free loan."""
        repaid = min(self.payable, self.cash)
        self._post("cash", "debt_repayment", -repaid)
        self._post("payable", "debt_repayment", -repaid)
        return repaid

    def reconcile(self) -> None:
        sums = {"cash": 0, "payable": 0, "escrow": 0}
        for entry in self.entries:
            sums[entry.account] += entry.amount
        for account, total in sums.items():
            require(total == getattr(self, account), "LEDGER_MISMATCH", account)
