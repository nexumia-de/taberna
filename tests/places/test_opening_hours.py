"""OpenStreetMap opening hours in words; what is not simple stays raw."""

import pytest

from taberna.places.opening_hours import in_words


@pytest.mark.parametrize(
    ("value", "words"),
    [
        ("24/7", "Open 24 hours"),
        ("Mo-Su 10:00-20:00", "Every day: 10:00–20:00"),
        ("08:00-18:00", "Every day: 08:00–18:00"),
        ("Mo-Fr 08:00-18:00; Sa 9:00-13:00", "Mon–Fri: 08:00–18:00\nSat: 09:00–13:00\nSun: closed"),
        ("Mo-Fr 08:00-12:00, 14:00-18:00;", "Mon–Fri: 08:00–12:00, 14:00–18:00\nSat–Sun: closed"),
        # A later rule replaces an earlier one for its days.
        ("Mo-Su 11:00-22:00; We off", "Mon–Tue: 11:00–22:00\nWed: closed\nThu–Sun: 11:00–22:00"),
        ("10:00-18:00; Tu closed", "Mon: 10:00–18:00\nTue: closed\nWed–Sun: 10:00–18:00"),
        # Over the end of the week, over midnight, open end, whole days.
        ("Sa-Mo 10:00-12:00", "Mon: 10:00–12:00\nTue–Fri: closed\nSat–Sun: 10:00–12:00"),
        ("Fr,Sa 18:00-02:00", "Mon–Thu: closed\nFri–Sat: 18:00–02:00\nSun: closed"),
        ("Mo-Su 18:00-26:00", "Every day: 18:00–02:00"),
        ("Mo-Su 18:00+", "Every day: from 18:00"),
        ("Mo-Su 00:00-24:00", "Every day: open 24 hours"),
        ("Mo-Su,PH 10:00-20:00", "Every day: 10:00–20:00\nPublic holidays: 10:00–20:00"),
        ("Mo-Su off", "Every day: closed"),
        ("Mo-Su 10:00-20:00; PH off", "Every day: 10:00–20:00\nPublic holidays: closed"),
    ],
)
def test_simple_forms_are_put_into_words(value, words):
    assert in_words(value) == words


@pytest.mark.parametrize(
    "value",
    [
        "Mo-Fr 08:00-18:00 || by appointment",
        'Mo-Fr 10:00-18:00 "ring the bell"',
        "Apr-Oct: Mo-Su 10:00-20:00",
        "Mo-Fr 08:00-12:00, Sa 10:00-12:00",
        "Mo[1] 10:00-12:00",
        "sunrise-sunset",
        "SH off",
        "PH off",
        # Only the closed days are known, not that the others are closed too.
        "Sa,Su off",
        "Mo off; PH off",
        "PH-Mo 10:00-12:00",
        "Mo-Fr 08:00-18:70",
        "Mo-Fr 25:00-26:00",
        "Mo-Fr 08:00-49:00",
        "Mo-Fr 10:00-36:00",
        "Mo-Fr",
        "ask inside",
        ";",
    ],
)
def test_everything_else_stays_as_it_is_written(value):
    assert in_words(f" {value} ") == value
