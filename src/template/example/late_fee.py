def late_fee(days: int) -> int:
    """Cents to pay for a book that is some days late. The first three days are free."""
    if days <= 3:
        return 0
    return min(50 + (days - 3) * 25, 500)
