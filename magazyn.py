from __future__ import annotations

import random
import pandas as pd

TOWARY_BAZOWE: list[str] = [
    "Paleta drewniana EUR",
    "Folia stretch czarna",
    "Taśma pakowa akrylowa",
    "Karton klapowy 600x400",
    "Narożnik tekturowy",
    "Etykieta logistyczna termiczna",
    "Wózek paletowy ręczny",
]

# Przykładowe stawki VAT dla poszczególnych towarów (w procentach)
STAWKI_VAT_BAZOWE: dict[str, int] = {
    "Paleta drewniana EUR": 23,
    "Folia stretch czarna": 23,
    "Taśma pakowa akrylowa": 23,
    "Karton klapowy 600x400": 23,
    "Narożnik tekturowy": 23,
    "Etykieta logistyczna termiczna": 23,
    "Wózek paletowy ręczny": 23,
}

# Przykładowe ceny jednostkowe netto (w PLN)
CENY_NETTO_BAZOWE: dict[str, float] = {
    "Paleta drewniana EUR": 65.0,
    "Folia stretch czarna": 28.0,
    "Taśma pakowa akrylowa": 6.5,
    "Karton klapowy 600x400": 4.2,
    "Narożnik tekturowy": 1.8,
    "Etykieta logistyczna termiczna": 14.0,
    "Wózek paletowy ręczny": 1450.0,
}


def _waliduj_ilosc(n: int) -> int:
    """Sprawdza, czy podana ilość jest dodatnią liczbą całkowitą."""
    if isinstance(n, bool) or not isinstance(n, int) or n <= 0:
        raise ValueError("Ilość musi być liczbą całkowitą większą od zera.")
    return n


def generuj_towary(seed: int = 42) -> pd.DataFrame:
    """Generuje powtarzalny DataFrame z kolumnami 'nazwa' oraz 'liczba' (>= 0)."""
    rng = random.Random(seed)
    dane = [
        {"nazwa": nazwa, "liczba": rng.randint(0, 50)}
        for nazwa in TOWARY_BAZOWE
    ]
    df = pd.DataFrame(dane, columns=["nazwa", "liczba"])
    df["nazwa"] = df["nazwa"].astype("string")
    df["liczba"] = df["liczba"].astype("int64")
    return df


def pobierz_parametry_cenowe(
    nazwy: list[str],
    seed: int = 42,
    domyslny_vat: int = 23,
) -> pd.DataFrame:
    """Zwraca tabelę z ceną netto (PLN) i stawką VAT (%) dla podanych towarów."""
    rng = random.Random(seed + 100)
    wiersze = []
    for nazwa in nazwy:
        nazwa_czyszczona = str(nazwa).strip()
        if nazwa_czyszczona in CENY_NETTO_BAZOWE:
            cena_netto = float(CENY_NETTO_BAZOWE[nazwa_czyszczona])
        else:
            # Powtarzalna cena dla nowego towaru dodanego w trakcie sesji
            cena_netto = float(rng.choice([10.0, 15.0, 25.0, 45.0, 80.0]))

        if nazwa_czyszczona in STAWKI_VAT_BAZOWE:
            vat_pct = int(STAWKI_VAT_BAZOWE[nazwa_czyszczona])
        else:
            vat_pct = int(domyslny_vat)

        wiersze.append(
            {
                "nazwa": nazwa_czyszczona,
                "cena_netto": round(cena_netto, 2),
                "vat_pct": vat_pct,
            }
        )

    if not wiersze:
        return pd.DataFrame(columns=["nazwa", "cena_netto", "vat_pct"])

    cennik = pd.DataFrame(wiersze, columns=["nazwa", "cena_netto", "vat_pct"])
    cennik["nazwa"] = cennik["nazwa"].astype("string")
    cennik["cena_netto"] = cennik["cena_netto"].astype("float64")
    cennik["vat_pct"] = cennik["vat_pct"].astype("int64")
    return cennik


def wylicz_wartosci_magazynu(
    df: pd.DataFrame,
    cennik_df: pd.DataFrame | None = None,
    seed: int = 42,
) -> pd.DataFrame:
    """Dołącza cenę netto, podatek VAT (%) oraz wartości netto, VAT i brutto."""
    if df.empty:
        return pd.DataFrame(
            columns=[
                "nazwa",
                "liczba",
                "cena_netto",
                "vat_pct",
                "wartosc_netto",
                "kwota_vat",
                "wartosc_brutto",
            ]
        )

    if cennik_df is None:
        cennik_df = pobierz_parametry_cenowe(
            df["nazwa"].astype(str).tolist(),
            seed=seed,
        )

    polaczone = df.copy().merge(cennik_df, on="nazwa", how="left")
    polaczone["cena_netto"] = polaczone["cena_netto"].fillna(10.0).astype("float64")
    polaczone["vat_pct"] = polaczone["vat_pct"].fillna(23).astype("int64")

    polaczone["wartosc_netto"] = (
        polaczone["liczba"] * polaczone["cena_netto"]
    ).round(2)
    polaczone["kwota_vat"] = (
        polaczone["wartosc_netto"] * (polaczone["vat_pct"] / 100.0)
    ).round(2)
    polaczone["wartosc_brutto"] = (
        polaczone["wartosc_netto"] + polaczone["kwota_vat"]
    ).round(2)
    return polaczone


def przyjecie(df: pd.DataFrame, nazwa: str, n: int) -> pd.DataFrame:
    """Zwiększa stan istniejącego towaru lub dopisuje nowy towar przez pd.concat."""
    ilosc = _waliduj_ilosc(n)
    nazwa_czyszczona = nazwa.strip()
    if not nazwa_czyszczona:
        raise ValueError("Nazwa towaru nie może być pusta.")

    kopia = df.copy()
    maska = kopia["nazwa"] == nazwa_czyszczona

    if maska.any():
        obecny_stan = int(kopia.loc[maska, "liczba"].iloc[0])
        kopia.loc[maska, "liczba"] = obecny_stan + ilosc
        return kopia

    nowy_wiersz = pd.DataFrame(
        [{"nazwa": nazwa_czyszczona, "liczba": ilosc}],
        columns=["nazwa", "liczba"],
    )
    nowy_wiersz["nazwa"] = nowy_wiersz["nazwa"].astype("string")
    nowy_wiersz["liczba"] = nowy_wiersz["liczba"].astype("int64")

    wynik = pd.concat([kopia, nowy_wiersz], ignore_index=True)
    return wynik


def wydanie(df: pd.DataFrame, nazwa: str, n: int) -> pd.DataFrame:
    """Zmniejsza stan towaru; zgłasza ValueError, gdy brak towaru lub jego ilości."""
    ilosc = _waliduj_ilosc(n)
    nazwa_czyszczona = nazwa.strip()
    if not nazwa_czyszczona:
        raise ValueError("Nazwa towaru nie może być pusta.")

    kopia = df.copy()
    maska = kopia["nazwa"] == nazwa_czyszczona

    if not maska.any():
        raise ValueError(f"Towar '{nazwa_czyszczona}' nie istnieje w magazynie.")

    obecny_stan = int(kopia.loc[maska, "liczba"].iloc[0])
    if obecny_stan < ilosc:
        raise ValueError(
            f"Za mało towaru '{nazwa_czyszczona}': dostępnych {obecny_stan} szt., "
            f"żądano wydania {ilosc} szt."
        )

    kopia.loc[maska, "liczba"] = obecny_stan - ilosc
    return kopia


def podsumowanie_magazynu(df: pd.DataFrame) -> dict[str, int]:
    """Dodatkowa funkcja: zwraca podstawowe wskaźniki stanu magazynu."""
    if df.empty:
        return {
            "liczba_pozycji": 0,
            "suma_sztuk": 0,
            "pozycje_zerowe": 0,
        }

    return {
        "liczba_pozycji": int(len(df)),
        "suma_sztuk": int(df["liczba"].sum()),
        "pozycje_zerowe": int((df["liczba"] == 0).sum()),
    }


def zestawienie_ruchow(historia_df: pd.DataFrame) -> pd.DataFrame:
    """Agreguje przyjęte i wydane sztuki dla każdego towaru pod wykres słupkowy."""
    kolumny = ["Przyjęcia", "Wydania"]
    if historia_df.empty:
        return pd.DataFrame(columns=kolumny).set_index(
            pd.Index([], name="nazwa")
        )

    tabela = historia_df.pivot_table(
        index="nazwa",
        columns="typ",
        values="ilosc",
        aggfunc="sum",
        fill_value=0,
    )

    for kol in kolumny:
        if kol not in tabela.columns:
            tabela[kol] = 0

    wynik = tabela[kolumny].astype("int64")
    return wynik


def raport_dla_kierownictwa(
    df: pd.DataFrame,
    historia_df: pd.DataFrame,
    cennik_df: pd.DataFrame | None = None,
) -> dict[str, object]:
    """Przygotowuje zestawienie wskaźników, wartości, VAT i tabelę dla kierownictwa."""
    suma_przyjec = 0
    suma_wydan = 0
    liczba_operacji = 0

    if not historia_df.empty:
        liczba_operacji = int(len(historia_df))
        suma_przyjec = int(
            historia_df.loc[historia_df["typ"] == "Przyjęcia", "ilosc"].sum()
        )
        suma_wydan = int(
            historia_df.loc[historia_df["typ"] == "Wydania", "ilosc"].sum()
        )

    bilans_netto = suma_przyjec - suma_wydan
    wycenione = wylicz_wartosci_magazynu(df, cennik_df=cennik_df)

    if wycenione.empty:
        lider_nazwa = "Brak danych"
        lider_stan = 0
        towary_zero: list[str] = []
        wartosc_netto_razem = 0.0
        kwota_vat_razem = 0.0
        wartosc_brutto_razem = 0.0
        tabela_raportu = pd.DataFrame(
            columns=[
                "nazwa",
                "stan_aktualny",
                "cena_netto",
                "vat_pct",
                "wartosc_netto",
                "wartosc_brutto",
                "przyjecia",
                "wydania",
                "bilans_ruchu",
            ]
        )
    else:
        posortowane = wycenione.sort_values(by="wartosc_brutto", ascending=False)
        lider_nazwa = str(posortowane["nazwa"].iloc[0])
        lider_stan = int(posortowane["liczba"].iloc[0])
        towary_zero = (
            wycenione.loc[wycenione["liczba"] == 0, "nazwa"].astype(str).tolist()
        )
        wartosc_netto_razem = round(float(wycenione["wartosc_netto"].sum()), 2)
        kwota_vat_razem = round(float(wycenione["kwota_vat"].sum()), 2)
        wartosc_brutto_razem = round(float(wycenione["wartosc_brutto"].sum()), 2)

        ruchy = zestawienie_ruchow(historia_df).reset_index()
        tabela_raportu = wycenione.merge(ruchy, on="nazwa", how="left")
        tabela_raportu["Przyjęcia"] = (
            tabela_raportu["Przyjęcia"].fillna(0).astype("int64")
        )
        tabela_raportu["Wydania"] = (
            tabela_raportu["Wydania"].fillna(0).astype("int64")
        )
        tabela_raportu["bilans_ruchu"] = (
            tabela_raportu["Przyjęcia"] - tabela_raportu["Wydania"]
        ).astype("int64")
        tabela_raportu = tabela_raportu.rename(
            columns={
                "liczba": "stan_aktualny",
                "Przyjęcia": "przyjecia",
                "Wydania": "wydania",
            }
        )[
            [
                "nazwa",
                "stan_aktualny",
                "cena_netto",
                "vat_pct",
                "wartosc_netto",
                "wartosc_brutto",
                "przyjecia",
                "wydania",
                "bilans_ruchu",
            ]
        ]

    return {
        "liczba_operacji": liczba_operacji,
        "suma_przyjec": suma_przyjec,
        "suma_wydan": suma_wydan,
        "bilans_netto": bilans_netto,
        "lider_nazwa": lider_nazwa,
        "lider_stan": lider_stan,
        "towary_zero": towary_zero,
        "wartosc_netto_razem": wartosc_netto_razem,
        "kwota_vat_razem": kwota_vat_razem,
        "wartosc_brutto_razem": wartosc_brutto_razem,
        "tabela_raportu": tabela_raportu,
    }
