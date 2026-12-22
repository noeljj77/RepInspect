from datetime import date

import pytest
from desk.reservations import AlreadyReserved, reserve


def test_overlapping_reservations_are_refused(session, drill, ada, grace):
    reserve(session, drill.id, ada.id, date(2026, 5, 1), date(2026, 5, 4))

    with pytest.raises(AlreadyReserved):
        reserve(session, drill.id, grace.id, date(2026, 5, 4), date(2026, 5, 6))
