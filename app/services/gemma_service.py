from ml_handoff.services.gemma_service import gemma_service


def generate_adaptive_recommendation(
    status: str,
    age_months: int,
    weight_kg: float,
    height_cm: float,
    gender: int,
    recovery_months: float | None = None,
) -> str:
    # The bundled XGBoost models were trained to cross-check categories. They
    # have no recommendation labels, so pass their output only as supporting
    # context and keep Permenkes rules as the sole source of official status.
    ml_cross_check = None
    try:
        from ml_handoff.services.classifier_service import predict

        ml_cross_check = predict(age_months, gender, height_cm, weight_kg)
    except (ImportError, RuntimeError, ValueError, OSError):
        # Recommendations should remain available if optional model artifacts
        # are missing or cannot be loaded.
        pass

    result = gemma_service.generate_rekomendasi(
        official_category=status,
        usia_bulan=age_months,
        tinggi_cm=height_cm,
        jenis_kelamin=gender,
        berat_kg=weight_kg,
        ml_cross_check=ml_cross_check,
    )
    if result.get("degraded"):
        return result["message"]
    return result["teks"]
