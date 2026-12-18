from decimal import Decimal

from app.accounts.models import AccountType

# (max per operation, max per day), withdrawals only
WITHDRAWAL_LIMITS: dict[AccountType, tuple[Decimal, Decimal]] = {
    AccountType.CURRENT: (Decimal("2000"), Decimal("5000")),
    AccountType.SAVINGS: (Decimal("500"), Decimal("1000")),
}