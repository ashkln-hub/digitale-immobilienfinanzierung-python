import math
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import finanzierung as f  # noqa: E402


# --- Formatierung ----------------------------------------------------------

def test_eur_format():
    assert f.eur(1833.333) == "1.833,33 €"
    assert f.eur(304378.33, 0) == "304.378 €"


def test_prozent_format():
    assert f.prozent(-0.09375) == "-9,4 %"


# --- Finanzierungsstruktur -------------------------------------------------

def test_kaufnebenkosten_summe():
    assert f.kaufnebenkosten(500_000).sum() == pytest.approx(52_850)


def test_finanzierungsstruktur_eigenkapital_deckt_nebenkosten_zuerst():
    s = f.finanzierungsstruktur(500_000, 160_000)
    assert s["Darlehen"] == pytest.approx(392_850)
    assert s["LTV"] == pytest.approx(0.7857)
    assert s["Nebenkosten aus Eigenkapital gedeckt"]


def test_finanzierungsstruktur_ohne_nebenkosten_entspricht_v1():
    s = f.finanzierungsstruktur(500_000, 100_000, saetze={})
    assert s["Darlehen"] == 400_000


# --- Annuität --------------------------------------------------------------

def test_monatsrate_v1_beispiel():
    assert f.monatsrate(400_000, 0.035, 0.02) == pytest.approx(1833.3333, abs=1e-3)


def test_restschuld_plan_entspricht_formel():
    rate = f.monatsrate(400_000, 0.035, 0.02)
    plan = f.tilgungsplan(400_000, 0.035, 0.02, monate=120)
    assert plan["Restschuld"].iloc[-1] == pytest.approx(304_378.33, abs=0.01)
    assert plan["Restschuld"].iloc[-1] == pytest.approx(
        f.restschuld_formel(400_000, 0.035, rate, 120), abs=1e-6
    )


def test_vollstaendige_tilgung():
    plan = f.tilgungsplan(400_000, 0.035, 0.02)
    assert plan["Tilgungsanteil"].sum() == pytest.approx(400_000)
    assert plan["Restschuld"].iloc[-1] == pytest.approx(0, abs=1e-6)


def test_rate_unter_zins_wirft_fehler():
    with pytest.raises(ValueError):
        f.tilgungsplan(400_000, 0.035, -0.04)


# --- Effektivzins ----------------------------------------------------------

def test_effektivzins_ohne_kosten_gleich_exponentieller_sollzins():
    erwartet = (1 + 0.035 / 12) ** 12 - 1
    assert f.effektivzins_darlehen(400_000, 0.035, 0.02) == pytest.approx(erwartet, abs=1e-8)


def test_effektivzins_mit_kosten_hoeher():
    ohne = f.effektivzins_darlehen(400_000, 0.035, 0.02)
    mit = f.effektivzins_darlehen(400_000, 0.035, 0.02, einmalkosten=500)
    assert mit > ohne


# --- Haushaltsrechnung -----------------------------------------------------

def test_haushaltsrechnung():
    h = f.haushaltsrechnung(5_000, 1_500, erwachsene=2, kinder=1)
    assert h["Lebenshaltung"] == 1_850
    assert h["Frei verfügbar"] == pytest.approx(5_000 - 1_850 - 300 - 1_500)
    assert h["DSTI"] == pytest.approx(0.30)


# --- Routing ---------------------------------------------------------------

STANDARD = dict(ltv=0.70, dsti=0.25, frei_verfuegbar=1_000, beschaeftigung="angestellt")


def test_routing_fast_track():
    assert f.route_case(**STANDARD) == ("Fast-Track", ["alle Kriterien erfüllt"])


def test_routing_pruef_mit_grund():
    route, gruende = f.route_case(**{**STANDARD, "beschaeftigung": "selbstständig"})
    assert route == "Prüffall"
    assert gruende == ["Einkommen nicht standardisiert"]


@pytest.mark.parametrize(
    "aenderung, grund",
    [
        ({"ltv": 0.95}, "LTV > 90 %"),
        ({"dsti": 0.45}, "Kapitaldienstquote > 40 %"),
        ({"frei_verfuegbar": -50}, "Haushaltsrechnung negativ"),
        ({"negativmerkmal": True}, "Negativmerkmal (Auskunftei)"),
    ],
)
def test_routing_risiko(aenderung, grund):
    route, gruende = f.route_case(**{**STANDARD, **aenderung})
    assert route == "Risikofall"
    assert grund in gruende


def test_risiko_hat_vorrang_vor_pruef():
    route, _ = f.route_case(**{**STANDARD, "ltv": 0.95, "daten_vollstaendig": False})
    assert route == "Risikofall"


# --- Portfolio -------------------------------------------------------------

def test_portfolio_reproduzierbar():
    a = f.simuliere_portfolio(n=200, seed=7)
    b = f.simuliere_portfolio(n=200, seed=7)
    assert a["Routing"].tolist() == b["Routing"].tolist()
    assert set(a["Routing"]) <= {"Fast-Track", "Prüffall", "Risikofall"}


# --- Prozesskosten ---------------------------------------------------------

def test_prozesskosten_v1_ergebnisse():
    k = f.prozesskosten(0.15, 4.0, 1.5)
    assert k["Veränderung"] == pytest.approx(-0.09375)
    assert k["Entlastung p. a."] == pytest.approx(281_250)
    o = f.prozesskosten(0.20, 6.0, 1.0)
    assert o["Veränderung"] == pytest.approx(-1 / 6)
    assert o["Freie Kapazität (FTE)"] == pytest.approx(6.25)


def test_sensitivitaet_monoton():
    s = f.sensitivitaet([0.1, 0.2, 0.3], [4, 6])
    assert s.shape == (3, 2)
    assert (s.diff().dropna() < 0).all().all()  # mehr Fast-Track -> stärkere Senkung


def test_business_case():
    b = f.business_case(500_000, 800_000, 100_000)
    assert b["Amortisation (Jahre)"] == pytest.approx(2.0)
    assert math.isinf(f.business_case(50_000, 800_000, 100_000)["Amortisation (Jahre)"])
