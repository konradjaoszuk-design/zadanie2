import pandas as pd
import streamlit as st
from magazyn import (
    generuj_towary,
    pobierz_parametry_cenowe,
    podsumowanie_magazynu,
    przyjecie,
    raport_dla_kierownictwa,
    wydanie,
    wylicz_wartosci_magazynu,
    zestawienie_ruchow,
)

st.set_page_config(
    page_title="Magazyn – Etap 1 (pamięć sesji)",
    layout="centered",
)

st.title("System magazynowy – Etap 1")
st.caption(
    "Wariant: Magazyn opakowań i wyposażenia logistycznego | "
    "Dane, wycena, VAT, ruchy oraz raport wyłącznie w pamięci sesji"
)

if "towary" not in st.session_state:
    st.session_state["towary"] = generuj_towary(seed=42)

if "cennik" not in st.session_state:
    st.session_state["cennik"] = pobierz_parametry_cenowe(
        st.session_state["towary"]["nazwa"].astype(str).tolist(),
        seed=42,
    )

if "historia" not in st.session_state:
    st.session_state["historia"] = pd.DataFrame(
        columns=["nr", "nazwa", "typ", "ilosc"]
    )

if "ostatni_komunikat" not in st.session_state:
    st.session_state["ostatni_komunikat"] = None

if "ostatni_blad" not in st.session_state:
    st.session_state["ostatni_blad"] = None

with st.form("formularz_operacji", clear_on_submit=False):
    st.subheader("Rejestracja operacji")

    istniejace_nazwy = st.session_state["towary"]["nazwa"].tolist()
    wybrany_towar = st.selectbox(
        "Wybierz istniejący towar (lub wpisz nowy poniżej)",
        options=[""] + istniejace_nazwy,
        index=0,
    )
    wpisany_towar = st.text_input(
        "Towar (nazwa nowego lub nadpisująca wybór z listy)",
        value="",
        placeholder="np. Folia bąbelkowa 100m",
    )

    ilosc = st.number_input(
        "Ilość",
        min_value=1,
        step=1,
        value=1,
    )

    operacja = st.radio(
        "Rodzaj operacji",
        options=["Przyjęcie", "Wydanie"],
        horizontal=True,
    )

    with st.expander("Opcjonalne parametry dla nowego towaru (cena netto i VAT)"):
        nowa_cena_netto = st.number_input(
            "Cena jednostkowa netto (PLN)",
            min_value=0.01,
            step=0.5,
            value=20.0,
        )
        nowy_vat = st.selectbox(
            "Stawka podatku VAT (%)",
            options=[23, 8, 5, 0],
            index=0,
        )

    zatwierdz = st.form_submit_button("Wykonaj operację")

if zatwierdz:
    nazwa_docelowa = wpisany_towar.strip() if wpisany_towar.strip() else wybrany_towar
    st.session_state["ostatni_blad"] = None
    st.session_state["ostatni_komunikat"] = None

    try:
        if operacja == "Przyjęcie":
            st.session_state["towary"] = przyjecie(
                st.session_state["towary"],
                nazwa_docelowa,
                int(ilosc),
            )
            nazwa_czyszczona = nazwa_docelowa.strip()
            if nazwa_czyszczona not in st.session_state["cennik"]["nazwa"].values:
                nowy_cennik = pd.DataFrame(
                    [
                        {
                            "nazwa": nazwa_czyszczona,
                            "cena_netto": round(float(nowa_cena_netto), 2),
                            "vat_pct": int(nowy_vat),
                        }
                    ],
                    columns=["nazwa", "cena_netto", "vat_pct"],
                )
                st.session_state["cennik"] = pd.concat(
                    [st.session_state["cennik"], nowy_cennik],
                    ignore_index=True,
                )
            typ_ruchu = "Przyjęcia"
            st.session_state["ostatni_komunikat"] = (
                f"Przyjęto {int(ilosc)} szt. towaru: {nazwa_docelowa}."
            )
        else:
            st.session_state["towary"] = wydanie(
                st.session_state["towary"],
                nazwa_docelowa,
                int(ilosc),
            )
            typ_ruchu = "Wydania"
            st.session_state["ostatni_komunikat"] = (
                f"Wydano {int(ilosc)} szt. towaru: {nazwa_docelowa}."
            )

        nowy_rekord = pd.DataFrame(
            [
                {
                    "nr": len(st.session_state["historia"]) + 1,
                    "nazwa": nazwa_docelowa.strip(),
                    "typ": typ_ruchu,
                    "ilosc": int(ilosc),
                }
            ],
            columns=["nr", "nazwa", "typ", "ilosc"],
        )
        st.session_state["historia"] = pd.concat(
            [st.session_state["historia"], nowy_rekord],
            ignore_index=True,
        )
    except ValueError as exc:
        st.session_state["ostatni_blad"] = str(exc)

if st.session_state["ostatni_blad"]:
    st.error(st.session_state["ostatni_blad"])

if st.session_state["ostatni_komunikat"]:
    st.success(st.session_state["ostatni_komunikat"])

stats = podsumowanie_magazynu(st.session_state["towary"])
kol1, kol2, kol3 = st.columns(3)
kol1.metric("Liczba pozycji", stats["liczba_pozycji"])
kol2.metric("Łączna liczba sztuk", stats["suma_sztuk"])
kol3.metric("Pozycje o stanie 0", stats["pozycje_zerowe"])

st.subheader("Aktualny stan i wartość magazynu")
tabela_wyceny = wylicz_wartosci_magazynu(
    st.session_state["towary"],
    cennik_df=st.session_state["cennik"],
)
st.dataframe(
    tabela_wyceny,
    use_container_width=True,
    hide_index=True,
)

st.subheader("Wykres przyjęć i wydań według towaru")
wykres_towary = zestawienie_ruchow(st.session_state["historia"])
if wykres_towary.empty:
    st.info("Wykonaj pierwsze przyjęcie lub wydanie, aby zobaczyć wykres ruchów.")
else:
    st.bar_chart(wykres_towary)

    st.subheader("Przebieg kolejnych operacji (przyjęcia vs wydania)")
    przebieg = st.session_state["historia"].pivot_table(
        index="nr",
        columns="typ",
        values="ilosc",
        aggfunc="sum",
        fill_value=0,
    )
    for kol in ["Przyjęcia", "Wydania"]:
        if kol not in przebieg.columns:
            przebieg[kol] = 0
    st.bar_chart(przebieg[["Przyjęcia", "Wydania"]])

st.divider()
st.header("Raport dla kierownictwa")

raport = raport_dla_kierownictwa(
    st.session_state["towary"],
    st.session_state["historia"],
    cennik_df=st.session_state["cennik"],
)

r_kol1, r_kol2, r_kol3, r_kol4 = st.columns(4)
r_kol1.metric("Operacje w sesji", raport["liczba_operacji"])
r_kol2.metric("Suma przyjęć", raport["suma_przyjec"])
r_kol3.metric("Suma wydań", raport["suma_wydan"])
r_kol4.metric("Bilans netto (szt.)", raport["bilans_netto"])

w_kol1, w_kol2, w_kol3 = st.columns(3)
w_kol1.metric("Wartość netto (PLN)", f"{raport['wartosc_netto_razem']:.2f}")
w_kol2.metric("Podatek VAT (PLN)", f"{raport['kwota_vat_razem']:.2f}")
w_kol3.metric("Wartość brutto (PLN)", f"{raport['wartosc_brutto_razem']:.2f}")

st.markdown(
    f"**Największa wartość brutto na stanie:** {raport['lider_nazwa']} "
    f"(stan: {raport['lider_stan']} szt.)"
)

if raport["towary_zero"]:
    lista_zerowych = ", ".join(raport["towary_zero"])
    st.warning(f"Pozycje wyczerpane (stan 0 szt.): {lista_zerowych}")
else:
    st.info("Brak pozycji wyczerpanych (żaden towar nie ma stanu 0 szt.).")

st.dataframe(
    raport["tabela_raportu"],
    use_container_width=True,
    hide_index=True,
)
