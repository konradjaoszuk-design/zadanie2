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
) -> dict[str, object]:
    """Przygotowuje zestawienie wskaźników i tabelę dla kadry kierowniczej."""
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

    if df.empty:
        lider_nazwa = "Brak danych"
        lider_stan = 0
        towary_zero: list[str] = []
        tabela_raportu = pd.DataFrame(
            columns=["nazwa", "stan_aktualny", "przyjecia", "wydania", "bilans_ruchu"]
        )
    else:
        posortowane = df.sort_values(by="liczba", ascending=False)
        lider_nazwa = str(posortowane["nazwa"].iloc[0])
        lider_stan = int(posortowane["liczba"].iloc[0])
        towary_zero = df.loc[df["liczba"] == 0, "nazwa"].astype(str).tolist()

        ruchy = zestawienie_ruchow(historia_df).reset_index()
        tabela_raportu = df.merge(ruchy, on="nazwa", how="left")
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
        )[["nazwa", "stan_aktualny", "przyjecia", "wydania", "bilans_ruchu"]]

    return {
        "liczba_operacji": liczba_operacji,
        "suma_przyjec": suma_przyjec,
        "suma_wydan": suma_wydan,
        "bilans_netto": bilans_netto,
        "lider_nazwa": lider_nazwa,
        "lider_stan": lider_stan,
        "towary_zero": towary_zero,
        "tabela_raportu": tabela_raportu,
    }
