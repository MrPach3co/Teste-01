from app.core.planos import MIDIA_DRONE, RELATORIO_DEMANDA, SEM_MARCA, obter_plano, tem_recurso


def test_escada_de_planos():
    assert [obter_plano(p).limite_imoveis for p in ("essencial", "profissional", "premium")] == [150, 500, None]
    # A marca Homeclue só sai no Premium (white label).
    assert not tem_recurso("essencial", SEM_MARCA) and not tem_recurso("profissional", SEM_MARCA)
    assert tem_recurso("premium", SEM_MARCA) and not tem_recurso("gratis", SEM_MARCA)
    # Relatório de demanda e drone são o motivo para subir do Essencial ao Profissional.
    assert not tem_recurso("essencial", RELATORIO_DEMANDA) and not tem_recurso("essencial", MIDIA_DRONE)
    assert tem_recurso("profissional", RELATORIO_DEMANDA) and tem_recurso("profissional", MIDIA_DRONE)


def test_precos_padrao():
    assert [obter_plano(p).preco_mensal for p in ("essencial", "profissional", "premium")] == [497, 897, 1497]
