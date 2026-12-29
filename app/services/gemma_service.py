import re

from ml_handoff.services.gemma_service import gemma_service


def generate_adaptive_recommendation_result(
    status: str,
    age_months: int,
    weight_kg: float,
    height_cm: float,
    gender: int,
    recovery_months: float | None = None,
) -> dict:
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
        return {"degraded": True, "teks": result["message"]}
    return {"degraded": False, "teks": result["teks"]}


def generate_adaptive_recommendation(
    status: str,
    age_months: int,
    weight_kg: float,
    height_cm: float,
    gender: int,
    recovery_months: float | None = None,
) -> str:
    """Backward-compatible text-only wrapper for existing callers."""
    return generate_adaptive_recommendation_result(
        status, age_months, weight_kg, height_cm, gender, recovery_months
    )["teks"]


def is_degraded_recommendation(text) -> bool:
    return isinstance(text, str) and text.strip().startswith(
        "Saran AI tidak tersedia saat ini."
    )


def recommendation_points(text) -> list[str]:
    """Split current and legacy numbered recommendation strings for display."""
    if not isinstance(text, str):
        return []
    parts = re.split(r"(?:^|\s+)\d+\.\s*", text.strip())
    points = [part.strip() for part in parts if part.strip()]
    return points or ([text.strip()] if text.strip() else [])


def recommendation_log_ids(recommendations, logs) -> dict[str, str]:
    """Map stored recommendation IDs to their source growth-log IDs."""
    mapped = {}
    logs = logs or []
    for recommendation in recommendations or []:
        rec_data = recommendation.data or {}
        rec_date = str(rec_data.get("tanggal", ""))
        rec_category = rec_data.get("kategori")
        exact = next(
            (log for log in logs if str(log.data.get("tanggal_ukur", "")) == rec_date),
            None,
        )
        same_day = [
            log for log in logs
            if rec_date
            and str(log.data.get("tanggal_ukur", ""))[:10] == rec_date[:10]
        ]
        candidate = exact or next(
            (
                log for log in same_day
                if not rec_category or log.data.get("status_stunting") == rec_category
            ),
            same_day[0] if len(same_day) == 1 else None,
        )
        if candidate is not None:
            mapped[recommendation.id] = candidate.id
    return mapped
