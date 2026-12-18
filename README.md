# Digitale Immobilienfinanzierung: End-to-End-Konzept mit Python-Prototypen

[![Tests](https://github.com/ashkln-hub/digitale-immobilienfinanzierung-python/actions/workflows/tests.yml/badge.svg)](https://github.com/ashkln-hub/digitale-immobilienfinanzierung-python/actions/workflows/tests.yml)
[![Open in Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/ashkln-hub/digitale-immobilienfinanzierung-python/blob/main/Digitale_Immobilienfinanzierung.ipynb)
[![nbviewer](https://img.shields.io/badge/nbviewer-Notebook%20ansehen-orange)](https://nbviewer.org/github/ashkln-hub/digitale-immobilienfinanzierung-python/blob/main/Digitale_Immobilienfinanzierung.ipynb)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

> **English summary:** Concept for a digital residential mortgage process at a German retail bank, from advice to payout,
> backed by a linked Python prototype chain: closing costs and loan-to-value → annuity schedule and effective rate →
> household affordability → rule-based routing with explanations → simulation of 1,000 synthetic applications →
> process-cost sensitivity and business case. Logic lives in a tested module (`src/`), the notebook tells the story.
> IU course project, graded 1.7 (German scale).

Konzept für eine digitale private Baufinanzierung bei einer deutschen Retailbank, von der Beratung bis zur Auszahlung, mit verknüpften Python-Prototypen.

Projekt im Rahmen der Weiterbildung **„Python und Data Science im Finanzwesen“** an der IU Internationale Hochschule (Kurs: Projekt Banken und Versicherungen, 10/2026).

**Note: 1,7**

## Leitfrage

Wie kann eine deutsche Bank den Weg von der ersten Anfrage bis zur Auszahlung digitalisieren, schneller für Kunden und Bank und ohne Abstriche bei Risiko und Regulierung?

## Zielprozess in vier Phasen

1. **Beratung & Strukturierung:** Bedarfsermittlung, Finanzierungsstruktur
2. **Daten & Kreditprüfung:** digitale Kreditakte (Once-Only-Prinzip), Bonität und Kapitaldienstfähigkeit, Immobilienbewertung
3. **Entscheidung & Abschluss:** Kreditentscheidung mit menschlicher Freigabe, Vertrag mit qualifizierter elektronischer Signatur (QES)
4. **Sicherheiten & Auszahlung:** Notar, Grundschuld, Grundbuch, Auszahlungsvoraussetzungen

## Python-Prototypen (verknüpfte Strecke)

| # | Prototyp | Was er zeigt | Ergebnis im Beispiel |
|---|---|---|---|
| 1 | **Finanzierungsstruktur** | Kaufnebenkosten (Niedersachsen), Darlehen, Beleihungsauslauf | 500.000 € Kaufpreis, 160.000 € Eigenkapital: 52.850 € Nebenkosten, Darlehen 392.850 €, LTV 78,6 % |
| 2 | **Annuitätenrechner** | Rate, Tilgungsplan, Kontrollrechnung, Effektivzins | Rate 1.800,56 €, Restschuld nach 10 Jahren 298.937,56 €, Effektivzins 3,557 % |
| 3 | **Haushaltsrechnung** | Kapitaldienstfähigkeit | 5.800 € netto, 2 Erwachsene, 1 Kind: 1.849 € frei verfügbar, Kapitaldienstquote 31,0 % |
| 4 | **Regelbasiertes Routing** | Fast-Track, Prüffall oder Risikofall aus Kennzahlen, **mit Begründung** | Beispielfall: Fast-Track |
| 5 | **Portfolio-Simulation** | 1.000 synthetische Anträge durchlaufen 1–4 | 23,6 % Fast-Track, 46,7 % Prüffall, 29,7 % Risikofall |
| 6 | **Prozesskostenmodell** | Sensitivität nach Fast-Track-Anteil und Bearbeitungszeit | simulierter Anteil: −17,7 % Kosten je Antrag, 5,5 FTE freie Kapazität |
| 7 | **Business Case** | Investition, laufende Kosten, Realisierungsquote, Amortisation | simuliert: 2,9 Jahre; konservatives v1-Szenario: 16,4 Jahre |

![Routing von 1.000 synthetischen Anträgen](abbildungen/routing_portfolio.png)

![Kostensenkung je Antrag nach Fast-Track-Anteil](abbildungen/kosten_sensitivitaet.png)

![Restschuldverlauf über die Zinsbindung](abbildungen/restschuld.png)

Alle Annahmen sind eigene, illustrative Setzungen, keine realen Bankdaten. Der Routing-Prototyp steuert den Bearbeitungsweg, nicht die Kreditentscheidung.

## Rechtlicher Rahmen

BGB §§ 505a/b (Kreditwürdigkeitsprüfung), ImmoKWPLV, EGBGB Art. 247 (ESIS), PAngV (Effektivzins), PSD2, DSGVO Art. 22, eIDAS, DORA, EBA-Leitlinien zur Kreditvergabe

## Empfehlung

**Risikoadäquate statt maximale Automatisierung:** Pilot für standardisierte Bestandsimmobilien-Finanzierungen, gemessen an vier KPIs (Durchlaufzeit, Fast-Track-Anteil, Prozesskosten je Antrag, Abbruchquote). Der Business Case zeigt: Ob sich die Investition rechnet, hängt vor allem vom erreichten Fast-Track-Anteil und der heutigen Bearbeitungszeit ab. Beide Werte sind im Pilot als Baseline zu messen.

## Projektstruktur

```
├── Digitale_Immobilienfinanzierung.ipynb    # Notebook: Strecke 1–7 mit Erläuterungen
├── src/finanzierung.py                      # gesamte Rechenlogik (Funktionen)
├── tests/test_finanzierung.py               # pytest-Tests (u. a. Kontrollrechnungen)
├── abbildungen/                             # vom Notebook erzeugte Grafiken
├── Praesentation_Digitale_Immobilienfinanzierung.pdf   # Projektpräsentation (25 Folien, Fassung v1)
├── .github/workflows/tests.yml              # automatische Tests bei jedem Push
└── requirements.txt                         # gepinnte Paketversionen
```

## Ausführen

```bash
pip install -r requirements.txt
pytest                                        # Tests
jupyter notebook Digitale_Immobilienfinanzierung.ipynb
```

Oder ohne Installation direkt über den Colab-Button oben.

## Versionen

| Version | Inhalt |
|---|---|
| `v1.0-bewertet` | Unveränderte, bewertete Fassung (Note 1,7). Die Zahlen der Präsentation (400.000 € Darlehen, Rate 1.833,33 €, 9–17 % Kostensenkung) beziehen sich auf diese Fassung. |
| `main` (12/2026) | Erweiterung: Kaufnebenkosten und LTV, Effektivzins, Haushaltsrechnung, kennzahlenbasiertes Routing mit Begründung, Portfolio-Simulation, Sensitivitätsanalyse, Business Case, Modul mit Tests und CI |

## Werkzeuge

Python, pandas, NumPy, Matplotlib, Jupyter, pytest, GitHub Actions

---

**Ashraf Al Keilani** | Hannover | [LinkedIn](https://www.linkedin.com/in/ashraf-al-keilani)
