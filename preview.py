"""Local, temporary frontend sandbox. Run separately from the regular Flask app."""
import json
import os
import hmac
from math import isfinite
from collections import defaultdict
from datetime import date, timedelta
from types import SimpleNamespace
from uuid import uuid4

from flask import flash, redirect, render_template, request, session, url_for
from app import InvalidCSRF, create_app
from app.services.appwrite_service import appwrite
from app.blueprints.children import routes
from app.blueprints.dashboard.routes import screening_context
from ml_handoff.services.growth_service import refs, sex_name


def prediction(values):
    age = values["age"]
    sex = sex_name(values["sex"])
    position = "telentang" if age <= 24 else "berdiri"
    report = routes.classify_all(age, values["sex"], values["height"], position, values["weight"])
    result = report["indikator"]["pb_tb_u"]
    standards = refs().standards
    start = max(0, min(48, age - 8))
    points = []
    for month in range(start, start + 13):
        row = standards["pb_u" if month <= 24 else "tb_u"][sex][str(month)]
        points.append({"month": month, "median": row[3], "limit": row[1]})
    return dict(result, points=points)


class SampleRows:
    def __init__(self):
        self.tables = defaultdict(dict)

    def create_row(self, table_id, data, **kwargs):
        row = SimpleNamespace(id=uuid4().hex, data=data.copy())
        self.tables[table_id][row.id] = row
        return row

    def get_row(self, table_id, row_id, **kwargs):
        return self.tables[table_id].get(row_id)

    def update_row(self, table_id, row_id, data, **kwargs):
        row = self.tables[table_id][row_id]
        row.data = {**row.data, **data}
        return row

    def delete_row(self, table_id, row_id, **kwargs):
        self.tables[table_id].pop(row_id, None)

    def list_rows(self, table_id, queries, **kwargs):
        rows = list(self.tables[table_id].values())
        offset = 0
        limit = 100
        for query in map(json.loads, queries):
            field = query.get("attribute")
            if query["method"] == "equal":
                rows = [row for row in rows if row.data.get(field) in query["values"]]
            elif query["method"] == "orderDesc":
                rows.sort(key=lambda row: row.data[field], reverse=True)
            elif query["method"] == "offset":
                offset = query["values"][0]
            elif query["method"] == "limit":
                limit = query["values"][0]
            else:
                raise ValueError("Unsupported preview query")
        return SimpleNamespace(rows=rows[offset:offset + limit], total=len(rows))


if __name__ == "__main__":
    os.environ.setdefault("CHAT_FALLBACK_MODEL", "gemini-3.1-flash-lite")
    os.environ.setdefault("SUMMARY_FALLBACK_MODEL", "gemini-3.1-flash-lite")
    app = create_app()
    # Keep preview cookies valid across restarts and separate from the main app.
    preview_key = hmac.digest(app.secret_key.encode(), b"stuntfree-local-preview", "sha256")
    app.config.update(SECRET_KEY=preview_key, SESSION_COOKIE_NAME="stuntfree_preview",
                      LOCAL_PREVIEW=True, TEMPLATES_AUTO_RELOAD=True)
    db = SampleRows()
    appwrite._db = db
    routes.generate_adaptive_recommendation = lambda **kwargs: "Contoh tampilan rekomendasi gizi."
    parent = db.create_row("users", {"nama_orang_tua": "Ratna Kusuma"})
    today = date.today()
    child = db.create_row("children", {
        "user_id": parent.id, "nama_anak": "Arka Pratama",
        "tanggal_lahir": (today - timedelta(days=550)).isoformat(), "jenis_kelamin": 0,
    })
    for days, age, height, weight in [(61, 16, 74, 8.8), (30, 17, 75, 9), (0, 18, 76.5, 9.2)]:
        db.create_row("growth_logs", {
            "anak_id": child.id, "tanggal_ukur": (today - timedelta(days=days)).isoformat(),
            "usia_bulan": age, "tinggi_badan": height, "berat_badan": weight,
            "status_stunting": prediction(dict(age=age, sex=0, height=height, weight=weight))["category"],
        })
    db.create_row("ai_recommendations", {
        "anak_id": child.id, "tanggal": today.isoformat(), "kategori": "Simulasi",
        "nama_rekomendasi": "Contoh tampilan rekomendasi gizi.",
    })

    @app.before_request
    def preview_session():
        if request.blueprint == "auth" and request.method == "POST":
            session.clear()
            if request.endpoint == "auth.logout":
                return redirect("/home")
            return redirect("/dashboard")
        if request.blueprint == "children" or request.endpoint in ("dashboard.index", "dashboard.chat", "dashboard.summary", "simulate"):
            session["_user_id"] = parent.id
            if request.method == "GET" and request.blueprint == "children":
                flash("Demo lokal · Gunakan data fiktif. Perubahan hilang saat server dimulai ulang.", "info")

    @app.errorhandler(InvalidCSRF)
    def recover_simulation(error):
        if request.endpoint != "simulate":
            return error
        # Reject the stale POST. Only a new, explicit submission can run the prediction.
        values = {key: request.form.get(key, "")[:60] for key in ("name", "age", "height", "weight")}
        values["sex"] = 1 if request.form.get("sex") == "1" else 0
        return render_template("dashboard/preview.html", values=values, result=None,
                               expired=True), 400

    @app.get("/simulasi")
    def simulation_form():
        return redirect(url_for("dashboard.index", baru=1))

    @app.post("/simulasi")
    def simulate():
        try:
            values = dict(name=request.form["name"].strip(), age=int(request.form["age"]),
                          sex=int(request.form["sex"]), height=float(request.form["height"]),
                          weight=float(request.form["weight"]))
            if not 1 <= len(values["name"]) <= 60 or values["sex"] not in (0, 1):
                raise ValueError
            if not all(isfinite(values[key]) for key in ("height", "weight")):
                raise ValueError
            prediction(values)
        except (KeyError, ValueError, OverflowError):
            flash("Periksa kembali nama, usia, jenis kelamin, tinggi, dan berat badan.", "danger")
            return redirect(url_for("dashboard.index", baru=1))
        session["simulation"] = values
        return redirect(url_for("dashboard.index", hasil=1))

    def preview_dashboard():
        values = {}
        if not request.args.get("baru"):
            selected = db.tables["children"].get(request.args.get("child_id"), child)
            logs = routes.GrowthModel.get_by_child(selected.id).rows
            if logs:
                log = logs[0].data
                values = dict(name=selected.data["nama_anak"], sex=selected.data["jenis_kelamin"],
                              age=log["usia_bulan"], height=log["tinggi_badan"], weight=log["berat_badan"])
            if "child_id" not in request.args:
                values = session.get("simulation", values)
        result = prediction(values) if values else None
        screening = None
        if result:
            screening = screening_context().dumps({
                "usia_bulan": values["age"], "official_category": result["category"]
            })
        return render_template("dashboard/preview.html", values=values, result=result, screening=screening)

    app.view_functions["dashboard.index"] = preview_dashboard
    app.run(host="127.0.0.1", port=5050, debug=False, threaded=True)
