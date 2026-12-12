
import random
import pandas as pd
import streamlit as st


# ==========================================
# 1. LOGIKA MAGAZYNOWA
# ==========================================

def generuj_towary(seed=42):
    """Generuje przykładowe towary w magazynie paletowym."""

    losowanie = random.Random(seed)

    nazwy = [
        "Palety EUR (1200x800 mm)",
        "Palety przemysłowe (1200x1000 mm)",
        "Palety jednorazowe",
        "Palety plastikowe",
        "Nadstawki paletowe",
        "Pokrywy paletowe",
        "Palety CP",
        "Palety nietypowe"
    ]

    dane = []

    for nazwa in nazwy:
        dane.append({
            "nazwa": nazwa,
            "liczba": losowanie.randint(10, 100)
        })

    return pd.DataFrame(dane, columns=["nazwa", "liczba"])


def przyjecie(df, nazwa, n):
    """Przyjmuje palety lub inne towary do magazynu."""

    if not isinstance(n, int) or isinstance(n, bool) or n < 1:
        raise ValueError(
            "Ilość musi być dodatnią liczbą całkowitą."
        )

    if not isinstance(nazwa, str) or not nazwa.strip():
        raise ValueError("Podaj nazwę towaru.")

    nowy_df = df.copy()
    nazwa = nazwa.strip()

    if nazwa in nowy_df["nazwa"].values:

        indeks = nowy_df.index[
            nowy_df["nazwa"] == nazwa
        ][0]

        nowy_df.at[indeks, "liczba"] = (
            int(nowy_df.at[indeks, "liczba"]) + n
        )

    else:

        nowy_towar = pd.DataFrame([{
            "nazwa": nazwa,
            "liczba": n
        }])

        nowy_df = pd.concat(
            [nowy_df, nowy_towar],
            ignore_index=True
        )

    return nowy_df


def wydanie(df, nazwa, n):
    """Wydaje palety z magazynu."""

    if not isinstance(n, int) or isinstance(n, bool) or n < 1:
        raise ValueError(
            "Ilość musi być dodatnią liczbą całkowitą."
        )

    if not isinstance(nazwa, str) or not nazwa.strip():
        raise ValueError("Podaj nazwę towaru.")

    nowy_df = df.copy()
    nazwa = nazwa.strip()

    if nazwa not in nowy_df["nazwa"].values:
        raise ValueError(
            "Nie ma takiego towaru w magazynie."
        )

    indeks = nowy_df.index[
        nowy_df["nazwa"] == nazwa
    ][0]

    aktualny_stan = int(
        nowy_df.at[indeks, "liczba"]
    )

    if aktualny_stan < n:
        raise ValueError(
            f"Brak wystarczającej ilości towaru. "
            f"Dostępny stan: {aktualny_stan} szt."
        )

    nowy_df.at[indeks, "liczba"] = (
        aktualny_stan - n
    )

    return nowy_df


# ==========================================
# 2. DODATKOWA FUNKCJA
# ==========================================

def suma_magazynu(df):
    """Oblicza całkowitą liczbę palet i pozostałych pozycji."""

    return int(df["liczba"].sum())


# ==========================================
# 3. KONFIGURACJA APLIKACJI
# ==========================================

st.set_page_config(
    page_title="Magazyn paletowy",
    page_icon="📦",
    layout="centered"
)

st.title("📦 System zarządzania magazynem paletowym")

st.write(
    "Aplikacja służy do ewidencjonowania przyjęć "
    "i wydań palet oraz innych elementów magazynowych."
)


# ==========================================
# 4. INICJALIZACJA DANYCH
# ==========================================

if "towary" not in st.session_state:
    st.session_state.towary = generuj_towary(seed=42)


# ==========================================
# 5. PODSUMOWANIE MAGAZYNU
# ==========================================

st.subheader("Stan magazynowy")

col1, col2 = st.columns(2)

with col1:
    st.metric(
        "Rodzaje towarów",
        len(st.session_state.towary)
    )

with col2:
    st.metric(
        "Łączna liczba sztuk",
        suma_magazynu(st.session_state.towary)
    )

st.divider()


# ==========================================
# 6. FORMULARZ OPERACJI MAGAZYNOWYCH
# ==========================================

st.subheader("Operacje magazynowe")

with st.form("formularz_magazynowy"):

    nazwa = st.text_input(
        "Towar",
        placeholder="Wpisz nazwę palety lub towaru"
    )

    ilosc = st.number_input(
        "Ilość",
        min_value=1,
        value=1,
        step=1
    )

    operacja = st.radio(
        "Rodzaj operacji",
        ["Przyjęcie", "Wydanie"],
        horizontal=True
    )

    zatwierdz = st.form_submit_button(
        "Zatwierdź operację"
    )


# ==========================================
# 7. OBSŁUGA PRZYJĘĆ I WYDAŃ
# ==========================================

if zatwierdz:

    try:

        if not nazwa.strip():
            raise ValueError(
                "Wpisz nazwę towaru."
            )

        if operacja == "Przyjęcie":

            st.session_state.towary = przyjecie(
                st.session_state.towary,
                nazwa,
                int(ilosc)
            )

            st.success(
                f"Przyjęto {ilosc} szt. towaru: {nazwa}."
            )

        elif operacja == "Wydanie":

            st.session_state.towary = wydanie(
                st.session_state.towary,
                nazwa,
                int(ilosc)
            )

            st.success(
                f"Wydano {ilosc} szt. towaru: {nazwa}."
            )

    except ValueError as blad:

        st.error(str(blad))


# ==========================================
# 8. AKTUALNA TABELA MAGAZYNOWA
# ==========================================

st.divider()

st.subheader("Aktualny stan magazynowy")

st.dataframe(
    st.session_state.towary,
    use_container_width=True,
    hide_index=True
)


# ==========================================
# 9. INFORMACJA KOŃCOWA
# ==========================================

st.caption(
    "Magazyn paletowy – dane przechowywane wyłącznie "
    "w pamięci sesji. Brak zapisu do plików i baz danych."
)
