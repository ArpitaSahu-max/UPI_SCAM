"""Unit tests for the UPI payment URI parser."""

import pytest

from app.services.qr_parser import UpiParseError, parse_upi_uri


def test_valid_upi_uri():
    details = parse_upi_uri("upi://pay?pa=merchant@upi&pn=ABC%20Store&am=500&cu=INR&tn=Order")
    assert details.payee_vpa == "merchant@upi"
    assert details.payee_name == "ABC Store"
    assert details.amount == "500"
    assert details.currency == "INR"
    assert details.transaction_note == "Order"
    assert len(details.warnings) >= 1


def test_valid_upi_uri_missing_optional_amount():
    details = parse_upi_uri("upi://pay?pa=friend@okaxis&pn=Rahul")
    assert details.payee_vpa == "friend@okaxis"
    assert details.payee_name == "Rahul"
    assert details.amount is None


def test_invalid_scheme():
    with pytest.raises(UpiParseError):
        parse_upi_uri("https://pay?pa=merchant@upi&am=100")


def test_invalid_action():
    with pytest.raises(UpiParseError):
        parse_upi_uri("upi://mandate?pa=merchant@upi&am=100")


def test_malformed_uri():
    with pytest.raises(UpiParseError):
        parse_upi_uri("not a upi uri")


def test_negative_or_invalid_amount():
    with pytest.raises(UpiParseError):
        parse_upi_uri("upi://pay?pa=merchant@upi&am=-50")

    with pytest.raises(UpiParseError):
        parse_upi_uri("upi://pay?pa=merchant@upi&am=abc")
