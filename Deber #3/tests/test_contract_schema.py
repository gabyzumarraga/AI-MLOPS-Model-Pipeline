from app.main import app


def test_prediction_api_openapi_contract():
    schema = app.openapi()
    assert "/health" in schema["paths"]
    assert "/predict" in schema["paths"]

    predict = schema["paths"]["/predict"]["post"]
    request_ref = predict["requestBody"]["content"]["application/json"]["schema"]["$ref"]
    request_name = request_ref.rsplit("/", 1)[-1]
    input_properties = schema["components"]["schemas"][request_name]["properties"]
    expected_features = {
        "city_pop",
        "amt",
        "month",
        "day",
        "hour",
        "minute",
        "weekday",
        "is_weekend",
        "age",
        "is_outlier_amt",
        "distance_km",
        "gender_encoded",
        "state_encoded",
        "zip_encoded",
        "job_encoded",
        "profile_encoded",
        "category_encoded",
    }
    assert set(input_properties) == expected_features

    response_ref = predict["responses"]["200"]["content"]["application/json"]["schema"]["$ref"]
    response_name = response_ref.rsplit("/", 1)[-1]
    output_properties = schema["components"]["schemas"][response_name]["properties"]
    assert set(output_properties) == {
        "fraude_predicho",
        "probabilidad_fraude",
        "model_version",
    }
