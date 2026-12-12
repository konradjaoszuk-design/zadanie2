import pandas as pd
import streamlit as st
from magazyn import (
    generuj_towary,
    podsumowanie_magazynu,
    przyjecie,
    raport_dla_kierownictwa,
    wydanie,
    zestawienie_ruchow,
)

st.set_page_config(
    page_title="Magazyn – Etap 1 (pamięć sesji)",
    layout="centered",
)

st.title("System magazynowy – Etap 1")
st.caption(
    "Wariant: Magazyn opakowań i wyposażenia logistycznego | "
    "Dane, ruchy oraz raport wyłącznie w pamięci sesji"
)

if "towary" not in st.session_state:
    st.session_state["towary"] = generuj_towary(seed=42)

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

st.subheader("Aktualny stan magazynu")
st.dataframe(
    st.session_state["towary"],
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
)

r_kol1, r_kol2, r_kol3, r_kol4 = st.columns(4)
r_kol1.metric("Operacje w sesji", raport["liczba_operacji"])
r_kol2.metric("Suma przyjęć", raport["suma_przyjec"])
r_kol3.metric("Suma wydań", raport["suma_wydan"])
r_kol4.metric("Bilans netto", raport["bilans_netto"])

st.markdown(
    f"**Największy zapas:** {raport['lider_nazwa']} ({raport['lider_stan']} szt.)"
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
