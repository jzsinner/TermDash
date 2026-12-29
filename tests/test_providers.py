"""Exercise dashboard providers without a real configuration or network."""

from unittest.mock import Mock

import pytest
import requests

from termdash import cli


@pytest.fixture
def get(monkeypatch):
    mock = Mock()
    monkeypatch.setattr(cli.requests, "get", mock)
    monkeypatch.setattr(cli, "CONFIG", {"city": "London", "units": "metric", "quotes": ["Local"]})
    return mock


def test_weather_strips_whitespace_and_requests_metric_units(get):
    get.return_value = Mock(status_code=200, text="  Sunny: +15°C\n")
    assert cli.get_weather() == "Sunny: +15°C"
    url = get.call_args.args[0]
    assert "London" in url
    assert url.endswith("&m")


def test_weather_distinguishes_unavailable_service_from_network_error(get):
    get.side_effect = [Mock(status_code=503), requests.Timeout()]
    assert cli.get_weather() == "🌡️ Weather unavailable"
    assert cli.get_weather() == "🌡️ No connection"


def test_stock_result_is_independent_for_each_symbol(get):
    response = Mock(status_code=200)
    response.json.return_value = {"chart": {"result": [{"meta": {"regularMarketPrice": 12.5}}]}}
    get.side_effect = [Mock(status_code=404), requests.Timeout(), response]

    assert cli.get_stock_prices(["AAA", "BBB", "CCC"]) == {
        "AAA": "N/A",
        "BBB": "ERR",
        "CCC": "$12.50",
    }


def test_crypto_formats_available_prices_and_marks_missing_ones(get):
    get.return_value.status_code = 200
    get.return_value.json.return_value = {"first": {"usd": 1234.25}}

    assert cli.get_crypto_prices(["first", "second"]) == {"first": "$1,234", "second": "N/A"}
    get.assert_called_once()


def test_crypto_connection_failure_affects_the_whole_batch(get):
    get.side_effect = requests.ConnectionError()
    assert cli.get_crypto_prices(["first", "second"]) == {"first": "ERR", "second": "ERR"}


def test_quote_falls_back_to_config_when_the_service_is_unavailable(get):
    get.side_effect = [Mock(status_code=503), requests.Timeout()]
    assert cli.get_quote() == "💬 Local"
    assert cli.get_quote() == "💬 Local"
