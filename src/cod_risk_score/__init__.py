"""cod-risk-score: explainable risk scores for cash-on-delivery orders in Bangladesh."""

__version__ = "0.1.0"

from .address import AddressInfo, check_address
from .csvio import InputError, read_history, read_orders, results_to_csv, write_results
from .history import CustomerHistory, History, normalize_status
from .phone import OPERATORS, PhoneInfo, check_phone, normalize
from .score import Blocklist, Order, Reason, RiskResult, Scorer, Weights

__all__ = [
    "OPERATORS",
    "AddressInfo",
    "Blocklist",
    "CustomerHistory",
    "History",
    "InputError",
    "Order",
    "PhoneInfo",
    "Reason",
    "RiskResult",
    "Scorer",
    "Weights",
    "__version__",
    "check_address",
    "check_phone",
    "normalize",
    "normalize_status",
    "read_history",
    "read_orders",
    "results_to_csv",
    "write_results",
]
