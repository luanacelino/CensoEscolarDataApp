import pandas as pd
from pathlib import Path

# Diretório do projeto
PASTA_PROJETO = Path(__file__).parent

# Arquivos de entrada e saída
ARQUIVO_ESCOLAS = PASTA_PROJETO / "dados" / "Tabela_Escola_2025_V2.csv"
ARQUIVO_MATRICULAS = PASTA_PROJETO / "dados" / "Tabela_Matricula_2025_V2.csv"
ARQUIVO_SAIDA = PASTA_PROJETO / "saida" / "instituicoes_pb_2025.json"

# Colunas necessárias para identificar as escolas e sua localização.
COLUNAS_ESCOLAS = [
    "NU_ANO_CENSO",
    "NO_REGIAO",
    "CO_REGIAO",
    "NO_UF",
    "SG_UF",
    "CO_UF",
    "NO_MUNICIPIO",
    "CO_MUNICIPIO",
    "NO_REGIAO_GEOG_INTERM",
    "CO_REGIAO_GEOG_INTERM",
    "NO_REGIAO_GEOG_IMED",
    "CO_REGIAO_GEOG_IMED",
    "NO_ENTIDADE",
    "CO_ENTIDADE",
]

# Colunas necessárias para os indicadores de matrícula.
COLUNAS_MATRICULAS = [
    "NU_ANO_CENSO",
    "SG_UF",
    "CO_ENTIDADE",
    "QT_MAT_BAS",
    "QT_MAT_INF",
    "QT_MAT_FUND",
    "QT_MAT_MED",
    "QT_MAT_PROF",
    "QT_MAT_EJA",
    "QT_MAT_ESP",
]


def carregar_escolas():
    """Lê as escolas em blocos e mantém somente as da Paraíba em 2025."""
    blocos_filtrados = []

    for bloco in pd.read_csv(
        ARQUIVO_ESCOLAS,
        sep=";",
        encoding="latin1",
        chunksize=10000,
        dtype={"CO_ENTIDADE": "string"},
        usecols=COLUNAS_ESCOLAS,
    ):
        filtro = bloco.loc[
            (bloco["SG_UF"] == "PB") & (bloco["NU_ANO_CENSO"] == 2025)
        ]
        blocos_filtrados.append(filtro)

    if not blocos_filtrados:
        return pd.DataFrame(columns=COLUNAS_ESCOLAS)

    return pd.concat(blocos_filtrados, ignore_index=True)


def carregar_matriculas():
    """Lê as matrículas em blocos e mantém somente as da Paraíba em 2025."""
    blocos_filtrados = []

    for bloco in pd.read_csv(
        ARQUIVO_MATRICULAS,
        sep=";",
        encoding="latin1",
        chunksize=10000,
        dtype={"CO_ENTIDADE": "string"},
        usecols=COLUNAS_MATRICULAS,
    ):
        filtro = bloco.loc[
            (bloco["SG_UF"] == "PB") & (bloco["NU_ANO_CENSO"] == 2025)
        ]
        blocos_filtrados.append(
            filtro.drop(columns=["SG_UF", "NU_ANO_CENSO"])
        )

    if not blocos_filtrados:
        return pd.DataFrame(columns=[
            coluna for coluna in COLUNAS_MATRICULAS
            if coluna not in ["SG_UF", "NU_ANO_CENSO"]
        ])

    return pd.concat(blocos_filtrados, ignore_index=True)


def main():
    escolas = carregar_escolas()
    matriculas = carregar_matriculas()

    # Relaciona as duas tabelas pelo código da instituição.
    dados = pd.merge(
        escolas,
        matriculas,
        on="CO_ENTIDADE",
        how="left",
        validate="one_to_one",
    )

    # Os nomes mesorregiao/microrregiao foram mantidos conforme o enunciado.
    # A fonte de 2025 utiliza, na realidade, regiões geográficas intermediárias
    # e imediatas, respectivamente.
    resultado = pd.DataFrame({
        "no_entidade": dados["NO_ENTIDADE"],
        "co_entidade": dados["CO_ENTIDADE"],
        "no_uf": dados["NO_UF"],
        "sg_uf": dados["SG_UF"],
        "co_uf": dados["CO_UF"],
        "no_municipio": dados["NO_MUNICIPIO"],
        "co_municipio": dados["CO_MUNICIPIO"],
        "no_mesorregiao": dados["NO_REGIAO_GEOG_INTERM"],
        "co_mesorregiao": dados["CO_REGIAO_GEOG_INTERM"],
        "no_microrregiao": dados["NO_REGIAO_GEOG_IMED"],
        "co_microrregiao": dados["CO_REGIAO_GEOG_IMED"],
        "nu_ano_censo": dados["NU_ANO_CENSO"],
        "no_regiao": dados["NO_REGIAO"],
        "co_regiao": dados["CO_REGIAO"],
        "qt_mat_bas": dados["QT_MAT_BAS"],
        "qt_mat_inf": dados["QT_MAT_INF"],
        "qt_mat_fund": dados["QT_MAT_FUND"],
        "qt_mat_med": dados["QT_MAT_MED"],
        "qt_mat_prof": dados["QT_MAT_PROF"],
        "qt_mat_eja": dados["QT_MAT_EJA"],
        "qt_mat_esp": dados["QT_MAT_ESP"],
    })

    # Converte os códigos geográficos para inteiros anuláveis.
    colunas_codigos = [
        "co_uf",
        "co_municipio",
        "co_mesorregiao",
        "co_microrregiao",
        "co_regiao",
    ]
    for coluna in colunas_codigos:
        resultado[coluna] = pd.to_numeric(
            resultado[coluna], errors="coerce"
        ).astype("Int64")

    # Matrículas sem correspondência são representadas por zero.
    colunas_matriculas = [
        "qt_mat_bas",
        "qt_mat_inf",
        "qt_mat_fund",
        "qt_mat_med",
        "qt_mat_prof",
        "qt_mat_eja",
        "qt_mat_esp",
    ]
    resultado[colunas_matriculas] = (
        resultado[colunas_matriculas].fillna(0).astype(int)
    )

    ARQUIVO_SAIDA.parent.mkdir(parents=True, exist_ok=True)
    resultado.to_json(
        ARQUIVO_SAIDA,
        orient="records",
        force_ascii=False,
        indent=4,
    )

    print("Processamento concluído com sucesso!")
    print(f"Total de instituições: {len(resultado):,}".replace(",", "."))
    print(f"Arquivo JSON gerado em: {ARQUIVO_SAIDA}")
    print(f"Total de campos por registro: {len(resultado.columns)}")


if __name__ == "__main__":
    main()
