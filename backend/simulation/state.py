"""Plain state: the account (survives a new save) and one save."""

from dataclasses import dataclass, field

from .finance import Wallet
from .market import Market
from .negotiation import Session
from .trip import Result, Trip
from .vehicles import Truck


@dataclass
class Account:
    earned: int = 0
    bought: int = 0
    parts: set[str] = field(default_factory=set)  # acquired with coins
    cosmetics: set[str] = field(default_factory=set)
    coin_truck: bool = False
    achievements: set[str] = field(default_factory=set)
    km_on_time: int = 0
    milestones: int = 0

    @property
    def coins(self) -> int:
        return self.earned + self.bought


@dataclass
class Listing:
    asking: int
    disclosed: set[str]
    inquiries: int = 0
    penalised: bool = False


@dataclass
class Game:
    seed: int
    account: Account
    sale_rule: str = "keep_non_coin"  # or "keep_any", kept to reproduce the evidence
    minute: int = 0
    wallet: Wallet = field(default_factory=Wallet)
    trucks: dict[int, Truck] = field(default_factory=dict)
    spare_trailers: list[tuple[str, str]] = field(default_factory=list)  # (type, node)
    location: str = "MINE"
    reputation: int = 7000
    stage: int = 1
    deliveries: int = 0
    failures: int = 0
    revenue: int = 0
    market: Market = field(default_factory=lambda: Market(0))
    trip: Trip | None = None
    last_result: Result | None = None
    cash_parts: set[str] = field(default_factory=set)
    known_defects: dict[int, set[str]] = field(default_factory=dict)
    listings: dict[int, Listing] = field(default_factory=dict)
    sessions: dict[str, Session] = field(default_factory=dict)
    sold_listings: set[str] = field(default_factory=set)
    trust: dict[str, int] = field(default_factory=dict)  # on-time deliveries by destination
    cities: set[str] = field(default_factory=set)
    on_time_streak: int = 0
    clean_km: int = 0
    next_truck_id: int = 1
    next_trip_id: int = 1
    history: list[tuple[int, str, str, int]] = field(default_factory=list)

    @property
    def day(self) -> int:
        return self.minute // 1440
