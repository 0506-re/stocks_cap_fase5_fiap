import io
from datetime import date
import pandas as pd
import streamlit as st

# ====== CONSTANTES ======
COLS = ["ticker", "operacao", "preco", "quantidade", "data"]


# ====== FUNÇÕES AUXILIARES ======
def ensure_schema(df: pd.DataFrame) -> pd.DataFrame:
    """Garante colunas e tipos básicos; converte data para datetime"""
    for c in COLS:
        if c not in df.columns:
            df[c] = pd.NA
    df = df[COLS].copy()

    df["ticker"] = df["ticker"].astype("string")
    df["operacao"] = df["operacao"].astype("string")
    df["preco"] = pd.to_numeric(df["preco"], errors="coerce")
    df["quantidade"] = pd.to_numeric(df["quantidade"], errors="coerce").astype("Int64")
    df["data"] = pd.to_datetime(df["data"], errors="coerce")
    return df


def new_empty_df() -> pd.DataFrame:
    return ensure_schema(pd.DataFrame(columns=COLS))


# ====== FUNÇÃO init_state (definida ANTES de ser usada) ======
def init_state() -> None:
    if "ops" not in st.session_state:
        st.session_state.ops = new_empty_df()
    if "msg" not in st.session_state:
        st.session_state.msg = ""


def df_to_csv_bytes(df: pd.DataFrame) -> bytes:
    """Converte DataFrame para bytes CSV"""
    import csv
    from io import StringIO

    buffer = StringIO()
    df.to_csv(buffer, index=False)
    return buffer.getvalue().encode("utf-8")


# ====== FUNÇÕES DE RENDERIZAÇÃO ======
def render_sidebar_import_export() -> None:
    st.sidebar.header("Dados")

    uploaded = st.sidebar.file_uploader("Importar CSV", type=["csv"])
    if uploaded is not None:
        try:
            imported = pd.read_csv(uploaded)
            imported = ensure_schema(imported)
            st.session_state.ops = pd.concat([st.session_state.ops, imported], ignore_index=True)
            st.session_state.msg = f"Importado: {len(imported)} registro(s)."
            st.rerun()
        except Exception as e:
            st.sidebar.error(f"Falha ao importar CSV: {e}")

    st.sidebar.download_button(
        "Baixar operações (CSV)",
        data=df_to_csv_bytes(st.session_state.ops),
        file_name="operacoes.csv",
        mime="text/csv",
    )
    st.sidebar.caption("Colunas: ticker, operacao, preco, quantidade, data")


def render_form_nova_operacao() -> None:
    """Formulário para nova operação"""
    st.subheader("➕ Nova Operação")
    with st.form("nova_operacao"):
        ticker = st.text_input("Ticker", placeholder="Ex: PETR4")
        operacao = st.selectbox("Operação", ["COMPRA", "VENDA"])
        preco = st.number_input("Preço", min_value=0.0, step=0.01)
        quantidade = st.number_input("Quantidade", min_value=1, step=1)
        data = st.date_input("Data", value=date.today())

        submitted = st.form_submit_button("Registrar")
        if submitted:
            nova_linha = pd.DataFrame({
                "ticker": [ticker.upper()],
                "operacao": [operacao],
                "preco": [preco],
                "quantidade": [quantidade],
                "data": [data]
            })
            nova_linha = ensure_schema(nova_linha)
            st.session_state.ops = pd.concat([st.session_state.ops, nova_linha], ignore_index=True)
            st.session_state.msg = f"✅ Operação registrada: {ticker.upper()}"
            st.rerun()


def render_posicao_carteira() -> None:
    """Mostra posição atual da carteira"""
    st.subheader("💼 Posição da Carteira")

    if st.session_state.ops.empty:
        st.info("Nenhuma operação registrada ainda.")
        return

    # Calcula posição por ticker
    ops = st.session_state.ops.copy()
    ops["valor"] = ops["preco"] * ops["quantidade"]

    posicao = ops.groupby("ticker").agg({
        "quantidade": "sum",
        "valor": "sum"
    }).reset_index()

    st.dataframe(posicao, use_container_width=True)

    total_investido = posicao["valor"].sum()
    st.metric("Total Investido", f"R$ {total_investido:,.2f}")


def render_tabela_e_filtros() -> None:
    """Mostra tabela de operações com filtros"""
    st.subheader("📊 Histórico de Operações")

    if st.session_state.ops.empty:
        st.info("Nenhuma operação registrada.")
        return

    # Filtros
    col1, col2 = st.columns(2)
    with col1:
        ticker_filter = st.text_input("Filtrar por Ticker", "")
    with col2:
        operacao_filter = st.selectbox(
            "Filtrar por Operação",
            ["TODAS", "COMPRA", "VENDA"]
        )

    # Aplica filtros
    df_filtrado = st.session_state.ops.copy()
    if ticker_filter:
        df_filtrado = df_filtrado[df_filtrado["ticker"].str.contains(ticker_filter.upper(), na=False)]
    if operacao_filter != "TODAS":
        df_filtrado = df_filtrado[df_filtrado["operacao"] == operacao_filter]

    st.dataframe(df_filtrado, use_container_width=True)

    # Estatísticas
    col1, col2, col3 = st.columns(3)
    with col1:
        st.metric("Total Operações", len(df_filtrado))
    with col2:
        compras = len(df_filtrado[df_filtrado["operacao"] == "COMPRA"])
        st.metric("Compras", compras)
    with col3:
        vendas = len(df_filtrado[df_filtrado["operacao"] == "VENDA"])
        st.metric("Vendas", vendas)


# ====== FUNÇÃO PRINCIPAL ======
def main():
    st.set_page_config(page_title="Registro de Operações", layout="wide")
    st.title("📈 Registro de Operações de Compra/Venda")

    init_state()  # ✅ Agora funciona!
    render_sidebar_import_export()

    col_left, col_right = st.columns([1.2, 1])
    with col_left:
        render_form_nova_operacao()
    with col_right:
        render_posicao_carteira()

    st.divider()
    render_tabela_e_filtros()


# ====== EXECUÇÃO ======
if __name__ == "__main__":
    main()