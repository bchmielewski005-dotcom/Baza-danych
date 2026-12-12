from datetime import datetime
import random
import pandas as pd
import streamlit as st


# ==========================================
# 1. LOGIKA MAGAZYNOWA
# ==========================================

def generuj_towary(seed=42):
    """Generuje przykładowe towary w magazynie paletowym i świątecznym."""
    losowanie = random.Random(seed)
    nazwy = [
        "Palety EUR (1200x800 mm)",
        "Palety przemysłowe (1200x1000 mm)",
        "Palety jednorazowe",
        "Palety plastikowe",
        "Nadstawki paletowe",
        "Pokrywy paletowe",
        "Palety CP",
        "Palety nietypowe",
        "Choinka świąteczna - jodła kaukaska (180-220 cm)",
        "Choinka świąteczna - świerk pospolity (150-180 cm)",
        "Choinka świąteczna w doniczce (100-130 cm)",
    ]
    dane = [{"nazwa": nazwa, "liczba": losowanie.randint(10, 100)} for nazwa in nazwy]
    return pd.DataFrame(dane, columns=["nazwa", "liczba"])


def _waliduj_dane(nazwa, n):
    if not isinstance(n, int) or isinstance(n, bool) or n < 1:
        raise ValueError("Ilość musi być dodatnią liczbą całkowitą.")
    if not isinstance(nazwa, str) or not nazwa.strip():
        raise ValueError("Podaj nazwę towaru.")
    return nazwa.strip()


def _znajdz_indeks(df, nazwa):
    maska = df["nazwa"].str.casefold() == nazwa.casefold()
    indeksy = df.index[maska]
    return indeksy[0] if len(indeksy) > 0 else None


def przyjecie(df, nazwa, n):
    """Przyjmuje palety, choinki lub inne towary do magazynu."""
    nazwa = _waliduj_dane(nazwa, n)
    nowy_df = df.copy()
    indeks = _znajdz_indeks(nowy_df, nazwa)

    if indeks is not None:
        nowy_stan = int(nowy_df.at[indeks, "liczba"]) + n
        nowy_df.at[indeks, "liczba"] = nowy_stan
        kanoniczna_nazwa = nowy_df.at[indeks, "nazwa"]
    else:
        nowy_stan = n
        nowy_towar = pd.DataFrame([{"nazwa": nazwa, "liczba": n}])
        nowy_df = pd.concat([nowy_df, nowy_towar], ignore_index=True)
        kanoniczna_nazwa = nazwa

    return nowy_df, kanoniczna_nazwa, nowy_stan


def wydanie(df, nazwa, n):
    """Wydaje palety, choinki lub inne towary z magazynu."""
    nazwa = _waliduj_dane(nazwa, n)
    nowy_df = df.copy()
    indeks = _znajdz_indeks(nowy_df, nazwa)

    if indeks is None:
        raise ValueError("Nie ma takiego towaru w magazynie.")

    aktualny_stan = int(nowy_df.at[indeks, "liczba"])
    if aktualny_stan < n:
        raise ValueError(
            f"Brak wystarczającej ilości towaru. Dostępny stan: {aktualny_stan} szt."
        )

    nowy_stan = aktualny_stan - n
    nowy_df.at[indeks, "liczba"] = nowy_stan
    return nowy_df, nowy_df.at[indeks, "nazwa"], nowy_stan


def suma_magazynu(df):
    """Oblicza całkowitą liczbę sztuk w magazynie."""
    return int(df["liczba"].sum())


def generuj_raport_kierownika(df, historia, prog_niskiego_stanu=20):
    """Tworzy tekstowy raport magazynowy dla kierownika."""
    teraz = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    maska_choinki = df["nazwa"].str.contains("choink", case=False, na=False)
    choinki_df = df[maska_choinki]
    pozostale_df = df[~maska_choinki]
    niski_stan_df = df[df["liczba"] <= prog_niskiego_stanu].sort_values("liczba")

    lacznie_przyjeto = sum(
        wpis["ilosc"] for wpis in historia if wpis["operacja"] == "Przyjęcie"
    )
    lacznie_wydano = sum(
        wpis["ilosc"] for wpis in historia if wpis["operacja"] == "Wydanie"
    )

    linie = [
        "RAPORT MAGAZYNOWY DLA KIEROWNIKA",
        f"Data wygenerowania: {teraz}",
        "=" * 48,
        f"Liczba pozycji asortymentowych: {len(df)}",
        f"Łączny stan magazynu: {suma_magazynu(df)} szt.",
        f"  - Palety i osprzęt: {suma_magazynu(pozostale_df)} szt.",
        f"  - Choinki świąteczne: {suma_magazynu(choinki_df)} szt.",
        "",
        "RUCH W BIEŻĄCEJ SESJI",
        f"Liczba operacji: {len(historia)}",
        f"Łącznie przyjęto: {lacznie_przyjeto} szt.",
        f"Łącznie wydano: {lacznie_wydano} szt.",
        f"Bilans netto sesji: {lacznie_przyjeto - lacznie_wydano:+d} szt.",
        "",
        f"POZYCJE DO UZUPEŁNIENIA (stan <= {prog_niskiego_stanu} szt.)",
    ]

    if niski_stan_df.empty:
        linie.append("Brak pozycji poniżej progu alarmowego.")
    else:
        for _, wiersz in niski_stan_df.iterrows():
            linie.append(f"  - {wiersz['nazwa']}: {int(wiersz['liczba'])} szt.")

    linie.append("")
    linie.append("PEŁNY STAN MAGAZYNU")
    for _, wiersz in df.iterrows():
        linie.append(f"  - {wiersz['nazwa']}: {int(wiersz['liczba'])} szt.")

    if historia:
        linie.append("")
        linie.append("HISTORIA OPERACJI W SESJI")
        for wpis in historia:
            linie.append(
                f"  [{wpis['czas']}] {wpis['operacja']}: "
                f"{wpis['towar']} | {wpis['ilosc']} szt. "
                f"(stan po: {wpis['stan_po']} szt.)"
            )

    return "\n".join(linie)


# ==========================================
# 2. KONFIGURACJA I STAN SESJI
# ==========================================

st.set_page_config(
    page_title="Magazyn paletowy i świąteczny",
    page_icon="🎄",
    layout="centered",
)

if "towary" not in st.session_state:
    st.session_state.towary = generuj_towary(seed=42)

if "historia" not in st.session_state:
    st.session_state.historia = []

if "komunikat" not in st.session_state:
    st.session_state.komunikat = None

st.title("📦🎄 System zarządzania magazynem")
st.write(
    "Aplikacja służy do ewidencjonowania przyjęć i wydań palet, "
    "choinek świątecznych oraz innych elementów magazynowych."
)

# ==========================================
# 3. PODSUMOWANIE MAGAZYNU
# ==========================================

st.subheader("Stan magazynowy")
maska_choinki = st.session_state.towary["nazwa"].str.contains(
    "choink", case=False, na=False
)
suma_choinek = suma_magazynu(st.session_state.towary[maska_choinki])

col1, col2, col3 = st.columns(3)
with col1:
    st.metric("Rodzaje towarów", len(st.session_state.towary))
with col2:
    st.metric("Łączna liczba sztuk", suma_magazynu(st.session_state.towary))
with col3:
    st.metric("Choinki świąteczne", suma_choinek)

if st.session_state.komunikat:
    typ, tresc = st.session_state.komunikat
    if typ == "success":
        st.success(tresc)
    else:
        st.error(tresc)
    st.session_state.komunikat = None

st.divider()

# ==========================================
# 4. FORMULARZ OPERACJI MAGAZYNOWYCH
# ==========================================

st.subheader("Operacje magazynowe")

istniejace = st.session_state.towary["nazwa"].tolist()
opcja_nowy = "➕ Nowy towar..."

wybor = st.selectbox(
    "Wybierz towar z magazynu",
    options=istniejace + [opcja_nowy],
)

with st.form("formularz_magazynowy"):
    nowa_nazwa = (
        st.text_input(
            "Nazwa nowego towaru",
            placeholder="Wpisz nazwę palety, choinki lub innego towaru",
        )
        if wybor == opcja_nowy
        else ""
    )
    ilosc = st.number_input("Ilość", min_value=1, value=1, step=1)
    operacja = st.radio("Rodzaj operacji", ["Przyjęcie", "Wydanie"], horizontal=True)
    zatwierdz = st.form_submit_button("Zatwierdź operację")

if zatwierdz:
    docelowa_nazwa = nowa_nazwa if wybor == opcja_nowy else wybor
    try:
        if operacja == "Przyjęcie":
            st.session_state.towary, zapisana, stan_po = przyjecie(
                st.session_state.towary, docelowa_nazwa, int(ilosc)
            )
            st.session_state.komunikat = (
                "success",
                f"Przyjęto {int(ilosc)} szt. towaru: {zapisana}.",
            )
        else:
            st.session_state.towary, zapisana, stan_po = wydanie(
                st.session_state.towary, docelowa_nazwa, int(ilosc)
            )
            st.session_state.komunikat = (
                "success",
                f"Wydano {int(ilosc)} szt. towaru: {zapisana}.",
            )

        st.session_state.historia.append({
            "czas": datetime.now().strftime("%H:%M:%S"),
            "operacja": operacja,
            "towar": zapisana,
            "ilosc": int(ilosc),
            "stan_po": stan_po,
        })
    except ValueError as blad:
        st.session_state.komunikat = ("error", str(blad))
    st.rerun()

# ==========================================
# 5. TABELA MAGAZYNOWA
# ==========================================

st.divider()
st.subheader("Aktualny stan magazynowy")
st.dataframe(
    st.session_state.towary,
    use_container_width=True,
    hide_index=True,
)

# ==========================================
# 6. RAPORT DLA KIEROWNIKA
# ==========================================

st.divider()
st.subheader("Raport dla kierownika")

prog = st.number_input(
    "Próg niskiego stanu (szt.)",
    min_value=1,
    value=20,
    step=5,
)

tresc_raportu = generuj_raport_kierownika(
    st.session_state.towary,
    st.session_state.historia,
    prog_niskiego_stanu=int(prog),
)

st.code(tresc_raportu, language="text")

col_txt, col_csv = st.columns(2)
with col_txt:
    st.download_button(
        "Pobierz raport (.txt)",
        data=tresc_raportu.encode("utf-8"),
        file_name=f"raport_magazynowy_{datetime.now().strftime('%Y%m%d_%H%M')}.txt",
        mime="text/plain",
        use_container_width=True,
    )
with col_csv:
    csv_dane = st.session_state.towary.to_csv(index=False).encode("utf-8-sig")
    st.download_button(
        "Pobierz stan magazynu (.csv)",
        data=csv_dane,
        file_name=f"stan_magazynu_{datetime.now().strftime('%Y%m%d_%H%M')}.csv",
        mime="text/csv",
        use_container_width=True,
    )

st.caption(
    "Magazyn paletowy i świąteczny – dane przechowywane wyłącznie "
    "w pamięci sesji do momentu pobrania raportu."
)
