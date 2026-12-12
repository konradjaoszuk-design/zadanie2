import streamlit as st
from magazyn import generuj_towary, podsumowanie_magazynu, przyjecie, wydanie

st.set_page_config(
    page_title="Magazyn – Etap 1 (pamięć sesji)",
    layout="centered",
)

st.title("System magazynowy – Etap 1")
st.caption(
    "Wariant: Magazyn opakowań i wyposażenia logistycznego | "
    "Dane wyłącznie w pamięci sesji (bez pliku i bazy danych)"
)

# Generowanie danych tylko raz na sesję użytkownika
if "towary" not in st.session_state:
    st.session_state["towary"] = generuj_towary(seed=42)

if "ostatni_komunikat" not in st.session_state:
    st.session_state["ostatni_komunikat"] = None

if "ostatni_blad" not in st.session_state:
    st.session_state["ostatni_blad"] = None

# Formularz operacji magazynowych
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
            st.session_state["ostatni_komunikat"] = (
                f"Przyjęto {int(ilosc)} szt. towaru: {nazwa_docelowa}."
            )
        else:
            st.session_state["towary"] = wydanie(
                st.session_state["towary"],
                nazwa_docelowa,
                int(ilosc),
            )
            st.session_state["ostatni_komunikat"] = (
                f"Wydano {int(ilosc)} szt. towaru: {nazwa_docelowa}."
            )
    except ValueError as exc:
        st.session_state["ostatni_blad"] = str(exc)

if st.session_state["ostatni_blad"]:
    st.error(st.session_state["ostatni_blad"])

if st.session_state["ostatni_komunikat"]:
    st.success(st.session_state["ostatni_komunikat"])

# Dodatkowa funkcja: podsumowanie stanu magazynu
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
