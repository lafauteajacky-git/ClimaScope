from __future__ import annotations

from unittest.mock import Mock

import pytest
import requests

from climate_monitor.models import AddressInput
from climate_monitor.providers.geocoding import (
    GeocodingError,
    IgnGeoplateformeGeocodingProvider,
)


def build_response(payload: dict, status_code: int = 200) -> Mock:
    response = Mock()
    response.status_code = status_code
    response.json.return_value = payload
    response.raise_for_status.return_value = None
    return response


def test_ign_geocoding_valid_response() -> None:
    session = Mock()
    session.get.return_value = build_response(
        {
            "features": [
                {
                    "geometry": {"coordinates": [2.3215, 48.8422]},
                    "properties": {
                        "label": "33 Avenue du Maine, 75015 Paris",
                        "score": 0.97,
                        "type": "housenumber",
                        "city": "Paris",
                        "postcode": "75015",
                        "citycode": "75056",
                        "depcode": "75",
                        "id": "addr-1",
                    },
                }
            ]
        }
    )
    provider = IgnGeoplateformeGeocodingProvider(session=session)
    result = provider.geocode(AddressInput(input_address="33 avenue du maine", mode="real"))
    assert result is not None
    assert result.normalized_address == "33 Avenue du Maine, 75015 Paris"
    assert result.city == "Paris"
    assert result.postcode == "75015"
    assert result.result_score == 97.0
    assert result.provider_kind == "ign_geoplateforme"


def test_ign_geocoding_no_result() -> None:
    session = Mock()
    session.get.return_value = build_response({"features": []})
    provider = IgnGeoplateformeGeocodingProvider(session=session)
    assert provider.geocode(AddressInput(input_address="adresse inconnue", mode="real")) is None


def test_ign_geocoding_multiple_results_keeps_best_score() -> None:
    session = Mock()
    session.get.return_value = build_response(
        {
            "features": [
                {
                    "geometry": {"coordinates": [2.0, 48.0]},
                    "properties": {"label": "B", "score": 0.80, "type": "street"},
                },
                {
                    "geometry": {"coordinates": [3.0, 47.0]},
                    "properties": {"label": "A", "score": 0.95, "type": "housenumber"},
                },
            ]
        }
    )
    provider = IgnGeoplateformeGeocodingProvider(session=session)
    result = provider.geocode(AddressInput(input_address="test", mode="real"))
    assert result is not None
    assert result.normalized_address == "A"


def test_ign_geocoding_http_error() -> None:
    session = Mock()
    session.get.side_effect = requests.HTTPError("boom")
    provider = IgnGeoplateformeGeocodingProvider(session=session)
    with pytest.raises(GeocodingError):
        provider.geocode(AddressInput(input_address="test", mode="real"))


def test_ign_geocoding_timeout() -> None:
    session = Mock()
    session.get.side_effect = requests.Timeout("slow")
    provider = IgnGeoplateformeGeocodingProvider(session=session)
    with pytest.raises(GeocodingError):
        provider.geocode(AddressInput(input_address="test", mode="real"))


def test_ign_geocoding_invalid_payload() -> None:
    session = Mock()
    session.get.return_value = build_response({"bad": "payload"})
    provider = IgnGeoplateformeGeocodingProvider(session=session)
    with pytest.raises(GeocodingError):
        provider.geocode(AddressInput(input_address="test", mode="real"))


def test_ign_geocoding_infers_department_from_postcode_when_depcode_missing() -> None:
    session = Mock()
    session.get.return_value = build_response(
        {
            "features": [
                {
                    "geometry": {"coordinates": [2.3137, 48.8162]},
                    "properties": {
                        "label": "26 Rue Auber, 92120 Montrouge",
                        "score": 0.96,
                        "type": "housenumber",
                        "city": "Montrouge",
                        "postcode": "92120",
                        "citycode": "92049",
                        "id": "addr-92",
                    },
                }
            ]
        }
    )
    provider = IgnGeoplateformeGeocodingProvider(session=session)
    result = provider.geocode(AddressInput(input_address="26 rue auber montrouge", mode="real"))
    assert result is not None
    assert result.department_code == "92"


def test_geocoded_address_infers_department_from_city_code() -> None:
    from climate_monitor.models import GeocodedAddress

    address = GeocodedAddress(
        normalized_address="Montrouge",
        latitude=48.8162,
        longitude=2.3137,
        precision="adresse",
        provider="IGN Geoplateforme",
        confidence_score=96,
        postcode=None,
        city_code="92049",
        department_code=None,
        provider_kind="ign_geoplateforme",
    )
    assert address.department_code == "92"
