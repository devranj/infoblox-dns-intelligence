from infoblox_dns_intelligence.integrations.arcsight.cef import prediction_to_cef


def test_prediction_to_cef_escapes_values_and_formats_score():
    message = prediction_to_cef(
        {
            "client_ip": "10.0.0.1",
            "window_start": "2026-12-08T00:00:00Z",
            "anomaly_score": 0.12345,
        }
    )
    assert message.startswith("CEF:0|Kodestree|Infoblox DNS Intelligence|")
    assert "src=10.0.0.1" in message
    assert "cs1=0.123450" in message
