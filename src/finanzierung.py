"""Kernfunktionen der Python-Prototypen zur digitalen Immobilienfinanzierung.

Alle Parameter und Grenzwerte sind eigene, illustrative Setzungen und keine
realen Bankdaten. Der Routing-Prototyp steuert den Bearbeitungsweg, nicht die
Kreditentscheidung.
"""

from __future__ import annotations

import math

import numpy as np
import pandas as pd

# ---------------------------------------------------------------------------
# Formatierung
# ---------------------------------------------------------------------------


def eur(betrag: float, nachkomma: int = 2) -> str:
    """Formatiert einen Betrag im deutschen Format, z. B. 1.833,33 €."""
    text = f"{betrag:,.{nachkomma}f}"
    return text.replace(",", "X").replace(".", ",").replace("X", ".") + " €"


def prozent(wert: float, nachkomma: int = 1) -> str:
    """Formatiert einen Anteil (0.094) als deutschen Prozentwert (9,4 %)."""
    return f"{wert * 100:.{nachkomma}f} %".replace(".", ",")


# ---------------------------------------------------------------------------
# 1. Finanzierungsstruktur: Kaufnebenkosten und Beleihungsauslauf
# ---------------------------------------------------------------------------

NEBENKOSTEN_SAETZE = {
    "Grunderwerbsteuer (Niedersachsen)": 0.05,
    "Notar und Grundbuch": 0.02,
    "Makler (3,57 % inkl. USt.)": 0.0357,
}


def kaufnebenkosten(kaufpreis: float, saetze: dict | None = None) -> pd.Series:
    """Kaufnebenkosten je Position in Euro."""
    saetze = NEBENKOSTEN_SAETZE if saetze is None else saetze
    return pd.Series({name: kaufpreis * satz for name, satz in saetze.items()})


def finanzierungsstruktur(
    kaufpreis: float, eigenkapital: float, saetze: dict | None = None
) -> dict:
    """Leitet Gesamtbedarf, Darlehen und Beleihungsauslauf ab.

    Das Eigenkapital deckt zuerst die Kaufnebenkosten, da Banken diese
    üblicherweise nicht mitfinanzieren. Der Beleihungsauslauf (LTV) wird
    vereinfacht auf den Kaufpreis bezogen (in der Praxis: Beleihungswert).
    """
    nebenkosten = kaufnebenkosten(kaufpreis, saetze).sum()
    gesamtbedarf = kaufpreis + nebenkosten
    darlehen = max(gesamtbedarf - eigenkapital, 0.0)
    return {
        "Kaufpreis": kaufpreis,
        "Kaufnebenkosten": nebenkosten,
        "Gesamtbedarf": gesamtbedarf,
        "Eigenkapital": eigenkapital,
        "Darlehen": darlehen,
        "LTV": darlehen / kaufpreis,
        "Nebenkosten aus Eigenkapital gedeckt": eigenkapital >= nebenkosten,
    }


# ---------------------------------------------------------------------------
# 2. Annuitätendarlehen
# ---------------------------------------------------------------------------


def monatsrate(darlehen: float, sollzins: float, anfaengliche_tilgung: float) -> float:
    """Monatliche Annuität nach deutscher Konvention (Sollzins + anfängliche Tilgung)."""
    return darlehen * (sollzins + anfaengliche_tilgung) / 12


def tilgungsplan(
    darlehen: float,
    sollzins: float,
    anfaengliche_tilgung: float,
    monate: int | None = None,
) -> pd.DataFrame:
    """Monatlicher Tilgungsplan.

    Ohne ``monate`` läuft der Plan bis zur vollständigen Rückzahlung;
    die letzte Rate wird dann auf die Restschuld plus Zinsen reduziert.
    """
    rate = monatsrate(darlehen, sollzins, anfaengliche_tilgung)
    i = sollzins / 12
    restschuld = darlehen
    zeilen = []
    monat = 0
    while restschuld > 1e-9 and (monate is None or monat < monate):
        monat += 1
        zins = restschuld * i
        rate_m = min(rate, restschuld + zins)
        tilgung = rate_m - zins
        restschuld -= tilgung
        zeilen.append(
            {
                "Monat": monat,
                "Rate": rate_m,
                "Zinsanteil": zins,
                "Tilgungsanteil": tilgung,
                "Restschuld": max(restschuld, 0.0),
            }
        )
        if monat > 1200:  # Schutz gegen Endlosschleife (Rate deckt Zinsen nicht)
            raise ValueError("Darlehen wird nicht getilgt: Rate zu niedrig.")
    return pd.DataFrame(zeilen)


def restschuld_formel(darlehen: float, sollzins: float, rate: float, monate: int) -> float:
    """Restschuld nach n Monaten in geschlossener Form (Kontrollrechnung)."""
    i = sollzins / 12
    q = (1 + i) ** monate
    return darlehen * q - rate * (q - 1) / i


def effektivzins(auszahlung: float, raten: np.ndarray) -> float:
    """Effektiver Jahreszins nach PAngV-Methodik (exponentielle Verzinsung).

    Löst  auszahlung = Σ rate_t / (1 + r)^(t/12)  nach r (Bisektion).
    """
    raten = np.asarray(raten, dtype=float)
    t = np.arange(1, len(raten) + 1) / 12

    def barwert(r: float) -> float:
        return float(np.sum(raten / (1 + r) ** t)) - auszahlung

    unten, oben = 0.0, 1.0
    if barwert(unten) < 0:
        raise ValueError("Raten decken die Auszahlung nicht.")
    for _ in range(200):
        mitte = (unten + oben) / 2
        if barwert(mitte) > 0:
            unten = mitte
        else:
            oben = mitte
    return (unten + oben) / 2


def effektivzins_darlehen(
    darlehen: float,
    sollzins: float,
    anfaengliche_tilgung: float,
    einmalkosten: float = 0.0,
) -> float:
    """Effektivzins eines Annuitätendarlehens.

    Vereinfachende Annahme: Der Sollzins gilt bis zur vollständigen Rückzahlung.
    ``einmalkosten`` (z. B. Wertermittlung) mindern den Auszahlungsbetrag.
    """
    plan = tilgungsplan(darlehen, sollzins, anfaengliche_tilgung)
    return effektivzins(darlehen - einmalkosten, plan["Rate"].to_numpy())


# ---------------------------------------------------------------------------
# 3. Haushaltsrechnung (Kapitaldienstfähigkeit)
# ---------------------------------------------------------------------------

LEBENSHALTUNG = {"erster Erwachsener": 1_000, "weiterer Erwachsener": 500, "Kind": 350}


def haushaltsrechnung(
    nettoeinkommen: float,
    rate: float,
    erwachsene: int = 1,
    kinder: int = 0,
    sonstige_verpflichtungen: float = 0.0,
    bewirtschaftung: float = 300.0,
    pauschalen: dict | None = None,
) -> dict:
    """Vereinfachte Haushaltsrechnung je Monat.

    Ergebnis: frei verfügbarer Betrag nach Kapitaldienst und
    Kapitaldienstquote (DSTI = Schuldendienst / Nettoeinkommen).
    """
    p = LEBENSHALTUNG if pauschalen is None else pauschalen
    lebenshaltung = (
        p["erster Erwachsener"]
        + max(erwachsene - 1, 0) * p["weiterer Erwachsener"]
        + kinder * p["Kind"]
    )
    schuldendienst = rate + sonstige_verpflichtungen
    frei = nettoeinkommen - lebenshaltung - bewirtschaftung - schuldendienst
    return {
        "Nettoeinkommen": nettoeinkommen,
        "Lebenshaltung": lebenshaltung,
        "Bewirtschaftung": bewirtschaftung,
        "Schuldendienst": schuldendienst,
        "Frei verfügbar": frei,
        "DSTI": schuldendienst / nettoeinkommen,
    }


# ---------------------------------------------------------------------------
# 4. Regelbasiertes Routing mit Begründung
# ---------------------------------------------------------------------------

GRENZWERTE = {
    "ltv_risiko": 0.90,     # darüber: Risikofall
    "dsti_risiko": 0.40,    # darüber: Risikofall
    "ltv_standard": 0.80,   # darüber: Prüffall
    "dsti_standard": 0.35,  # darüber: Prüffall
    "puffer_min": 300.0,    # frei verfügbarer Betrag darunter: Prüffall
}

STANDARD_BESCHAEFTIGUNG = {"angestellt", "beamtet"}


def route_case(
    ltv: float,
    dsti: float,
    frei_verfuegbar: float,
    beschaeftigung: str,
    daten_vollstaendig: bool = True,
    daten_konsistent: bool = True,
    bewertung_sicher: bool = True,
    negativmerkmal: bool = False,
    grenzwerte: dict | None = None,
) -> tuple[str, list[str]]:
    """Ordnet einen Antrag Fast-Track, Prüffall oder Risikofall zu.

    Gibt immer die Gründe mit zurück, damit jede Zuordnung nachvollziehbar
    ist (Erklärbarkeit, vgl. DSGVO Art. 22 und EBA-Leitlinien).
    """
    g = GRENZWERTE if grenzwerte is None else grenzwerte

    risiko = []
    if negativmerkmal:
        risiko.append("Negativmerkmal (Auskunftei)")
    if ltv > g["ltv_risiko"]:
        risiko.append(f"LTV > {g['ltv_risiko'] * 100:.0f} %")
    if dsti > g["dsti_risiko"]:
        risiko.append(f"Kapitaldienstquote > {g['dsti_risiko'] * 100:.0f} %")
    if frei_verfuegbar < 0:
        risiko.append("Haushaltsrechnung negativ")
    if risiko:
        return "Risikofall", risiko

    pruef = []
    if not daten_vollstaendig:
        pruef.append("Daten unvollständig")
    if not daten_konsistent:
        pruef.append("Daten inkonsistent")
    if beschaeftigung not in STANDARD_BESCHAEFTIGUNG:
        pruef.append("Einkommen nicht standardisiert")
    if not bewertung_sicher:
        pruef.append("Bewertung nicht eindeutig")
    if ltv > g["ltv_standard"]:
        pruef.append(f"LTV > {g['ltv_standard'] * 100:.0f} %")
    if dsti > g["dsti_standard"]:
        pruef.append(f"Kapitaldienstquote > {g['dsti_standard'] * 100:.0f} %")
    if frei_verfuegbar < g["puffer_min"]:
        pruef.append(f"Puffer < {g['puffer_min']:.0f} €")
    if pruef:
        return "Prüffall", pruef

    return "Fast-Track", ["alle Kriterien erfüllt"]


# ---------------------------------------------------------------------------
# 5. Synthetisches Antragsportfolio
# ---------------------------------------------------------------------------


def simuliere_portfolio(
    n: int = 1_000,
    seed: int = 42,
    sollzins: float = 0.035,
    anfaengliche_tilgung: float = 0.02,
) -> pd.DataFrame:
    """Erzeugt n synthetische Anträge und durchläuft die gesamte Strecke.

    Kette: Finanzierungsstruktur -> Annuität -> Haushaltsrechnung -> Routing.
    Die Verteilungen sind illustrative Annahmen, keine Marktdaten.
    """
    rng = np.random.default_rng(seed)
    kaufpreis = np.clip(rng.lognormal(np.log(420_000), 0.30, n), 150_000, 1_200_000)
    ek_quote = np.clip(rng.beta(5, 9, n), 0.05, 0.70)
    netto = np.clip(rng.lognormal(np.log(5_600), 0.25, n), 1_800, 20_000)
    erwachsene = rng.choice([1, 2], n, p=[0.35, 0.65])
    kinder = np.clip(rng.poisson(0.8, n), 0, 3)
    beschaeftigung = rng.choice(
        ["angestellt", "beamtet", "selbstständig", "befristet"],
        n,
        p=[0.72, 0.08, 0.15, 0.05],
    )
    sonstige = np.where(rng.random(n) < 0.6, 0.0, rng.uniform(100, 600, n))
    vollstaendig = rng.random(n) < 0.80
    konsistent = rng.random(n) < 0.90
    bewertung = rng.random(n) < 0.85
    negativ = rng.random(n) < 0.04

    zeilen = []
    for k in range(n):
        struktur = finanzierungsstruktur(kaufpreis[k], kaufpreis[k] * ek_quote[k])
        rate = monatsrate(struktur["Darlehen"], sollzins, anfaengliche_tilgung)
        haushalt = haushaltsrechnung(
            netto[k], rate, int(erwachsene[k]), int(kinder[k]), sonstige[k]
        )
        route, gruende = route_case(
            struktur["LTV"],
            haushalt["DSTI"],
            haushalt["Frei verfügbar"],
            str(beschaeftigung[k]),
            bool(vollstaendig[k]),
            bool(konsistent[k]),
            bool(bewertung[k]),
            bool(negativ[k]),
        )
        zeilen.append(
            {
                "Kaufpreis": kaufpreis[k],
                "Darlehen": struktur["Darlehen"],
                "LTV": struktur["LTV"],
                "Rate": rate,
                "Nettoeinkommen": netto[k],
                "DSTI": haushalt["DSTI"],
                "Frei verfügbar": haushalt["Frei verfügbar"],
                "Beschäftigung": beschaeftigung[k],
                "Routing": route,
                "Gründe": gruende,
            }
        )
    return pd.DataFrame(zeilen)


# ---------------------------------------------------------------------------
# 6. Prozesskosten, Sensitivität und Business Case
# ---------------------------------------------------------------------------

STUNDEN_JE_FTE = 1_600  # produktive Jahresstunden je Vollzeitkraft (Annahme)


def prozesskosten(
    anteil_fast_track: float,
    zeit_heute: float,
    zeit_fast_track: float,
    vollkostensatz: float = 75.0,
    antragsvolumen: int = 10_000,
) -> dict:
    """Prozesskosten je Antrag vor und nach Einführung des Fast-Track.

    Konservativ: Nur Fast-Track-Fälle werden entlastet; Prüf- und
    Risikofälle behalten die heutige Bearbeitungszeit.
    """
    kosten_heute = zeit_heute * vollkostensatz
    zeit_neu = (1 - anteil_fast_track) * zeit_heute + anteil_fast_track * zeit_fast_track
    kosten_neu = zeit_neu * vollkostensatz
    freie_stunden = antragsvolumen * anteil_fast_track * (zeit_heute - zeit_fast_track)
    return {
        "Kosten heute": kosten_heute,
        "Kosten neu": kosten_neu,
        "Veränderung": (kosten_neu - kosten_heute) / kosten_heute,
        "Freie Stunden p. a.": freie_stunden,
        "Freie Kapazität (FTE)": freie_stunden / STUNDEN_JE_FTE,
        "Entlastung p. a.": freie_stunden * vollkostensatz,
    }


def sensitivitaet(
    anteile: list[float],
    zeiten_heute: list[float],
    zeit_fast_track: float = 1.25,
) -> pd.DataFrame:
    """Kostenveränderung je Antrag für jede Kombination aus Fast-Track-Anteil
    und heutiger Bearbeitungszeit (eine Variable je Achse)."""
    return pd.DataFrame(
        {
            f"{t:g} h heute": [
                prozesskosten(a, t, zeit_fast_track)["Veränderung"] for a in anteile
            ]
            for t in zeiten_heute
        },
        index=pd.Index([f"{a:.0%}" for a in anteile], name="Fast-Track-Anteil"),
    )


def business_case(
    entlastung_pa: float,
    investition: float,
    laufende_kosten_pa: float,
    realisierungsquote: float = 1.0,
) -> dict:
    """Netto-Effekt und Amortisationsdauer.

    ``realisierungsquote``: Anteil der freien Kapazität, der tatsächlich als
    Kostensenkung wirksam wird (Rest z. B. für Wachstum oder Qualität genutzt).
    """
    netto_pa = entlastung_pa * realisierungsquote - laufende_kosten_pa
    amortisation = investition / netto_pa if netto_pa > 0 else math.inf
    return {
        "Realisierte Entlastung p. a.": entlastung_pa * realisierungsquote,
        "Laufende Kosten p. a.": laufende_kosten_pa,
        "Netto-Effekt p. a.": netto_pa,
        "Investition": investition,
        "Amortisation (Jahre)": amortisation,
    }
