"""Verificação dos limites e recursos do plano contratado."""

from datetime import datetime

from fastapi import HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.config import obter_settings
from app.core.planos import NOMES_RECURSOS, obter_plano, tem_recurso
from app.core.tempo import agora_utc
from app.models import Imobiliaria, Imovel, RegistroBusca, Usuario


def inicio_do_mes(agora: datetime | None = None) -> datetime:
    agora = agora or agora_utc()
    return agora.replace(day=1, hour=0, minute=0, second=0, microsecond=0)


def contar_buscas_mes(db: Session, imobiliaria_id: int) -> int:
    return db.scalar(
        select(func.count(RegistroBusca.id)).where(
            RegistroBusca.imobiliaria_id == imobiliaria_id,
            RegistroBusca.criado_em >= inicio_do_mes(),
        )
    ) or 0


def contar_imoveis(db: Session, imobiliaria_id: int) -> int:
    """Conta só os que estão no ar (removidos do feed não ocupam vaga)."""
    return db.scalar(
        select(func.count(Imovel.id)).where(
            Imovel.imobiliaria_id == imobiliaria_id, Imovel.removido_do_feed_em.is_(None)
        )
    ) or 0


def contar_usuarios(db: Session, imobiliaria_id: int) -> int:
    return db.scalar(select(func.count(Usuario.id)).where(Usuario.imobiliaria_id == imobiliaria_id)) or 0


def _bloquear(mensagem: str) -> None:
    raise HTTPException(status_code=status.HTTP_402_PAYMENT_REQUIRED, detail=mensagem)


def vagas_de_imovel(db: Session, imobiliaria: Imobiliaria) -> int | None:
    """Quantos imóveis ainda cabem no plano (None = sem limite)."""
    plano = obter_plano(imobiliaria.plano)
    if plano.limite_imoveis is None:
        return None
    return max(0, plano.limite_imoveis - contar_imoveis(db, imobiliaria.id))


def garantir_vaga_imovel(db: Session, imobiliaria: Imobiliaria, quantidade: int = 1) -> None:
    plano = obter_plano(imobiliaria.plano)
    vagas = vagas_de_imovel(db, imobiliaria)
    if vagas is not None and quantidade > vagas:
        _bloquear(f"Seu plano {plano.nome} permite até {plano.limite_imoveis} imóveis. Faça upgrade para cadastrar mais.")


def garantir_vaga_usuario(db: Session, imobiliaria: Imobiliaria) -> None:
    plano = obter_plano(imobiliaria.plano)
    if contar_usuarios(db, imobiliaria.id) >= plano.limite_usuarios:
        _bloquear(
            f"Seu plano {plano.nome} permite até {plano.limite_usuarios} usuário(s). "
            "Faça upgrade para adicionar mais corretores."
        )


def garantir_recurso(imobiliaria: Imobiliaria, recurso: str) -> None:
    if not tem_recurso(imobiliaria.plano, recurso):
        _bloquear(f"{NOMES_RECURSOS.get(recurso, recurso)} faz parte de um plano superior. Veja em Plano.")


_CHAVE_DEMO = "pk_demo"  # mesma de services.seed.CHAVE_DEMO (importar de lá criaria ciclo)


def limite_de_buscas(imobiliaria: Imobiliaria) -> int | None:
    limite = obter_plano(imobiliaria.plano).limite_buscas_mes
    if imobiliaria.chave_publica == _CHAVE_DEMO:
        teto = obter_settings().demo_limite_buscas_ia_mes
        limite = teto if limite is None else min(limite, teto)
    return limite


def cota_de_buscas_esgotada(db: Session, imobiliaria: Imobiliaria) -> bool:
    limite = limite_de_buscas(imobiliaria)
    return limite is not None and contar_buscas_mes(db, imobiliaria.id) >= limite
