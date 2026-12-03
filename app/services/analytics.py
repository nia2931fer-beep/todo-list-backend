
"""Análise de dados das tarefas com pandas - os números da página Analytics."""

from __future__ import annotations

import math
from dataclasses import dataclass
from datetime import date, datetime, timedelta

import pandas as pd

from app.models import Tarefa
from app.models.enums import PrioridadeTarefa, StatusTarefa
from app.repositories import TarefaRepositorio


DIAS_DA_SEMANA = ["seg", "ter", "qua", "qui", "sex", "sab", "dom"]


def arredondar(valor: float) -> int:
    """Arredonda como o Math.round do JavaScript: 12,5 vira 13."""
    return math.floor(valor + 0.5)


@dataclass(frozen=True)
class Analytics:
    """Resultado da análise das tarefas de um usuário."""

    total: int
    concluidas: int
    taxa_conclusao: int
    concluidas_na_janela: int
    concluidas_por_dia: list[dict]
    pendentes_por_prioridade: dict[PrioridadeTarefa, int]
    tempo_medio_conclusao_dias: float | None
    concluidas_por_dias_da_semana: dict[str, int]
    percentual_no_prazo: int | None


class AnalyticsServico:
    """Calcula as análises da página Analytics a partir das tarefas do usuário."""

    def __init__(self, tarefas: TarefaRepositorio) -> None:
        self._tarefas = tarefas

    def calcular(
        self,
        usuario_id: int,
        dias: int = 7,
        hoje: date | None = None,
    ) -> Analytics:
        """Monta a tabela de tarefas e calcula as métricas."""

        hoje = hoje or date.today()

        tabela = self._montar_tabela(
            self._tarefas.todas_do_usuario(usuario_id)
        )

        concluida = tabela["status"] == StatusTarefa.CONCLUIDA.value
        concluidas = tabela[concluida]
        pendentes = tabela[~concluida]

        total = len(tabela)

        por_dia = self._concluidas_por_dia(concluidas, dias, hoje)

        return Analytics(
            total=total,
            concluidas=len(concluidas),
            taxa_conclusao=(
                arredondar(len(concluidas) / total * 100)
                if total
                else 0
        ),
        concluidas_na_janela=sum(
            item["quantidade"] for item in por_dia
        ),
        concluidas_por_dia=por_dia,
        pendentes_por_prioridade=(
            self._pendentes_por_prioridades(pendentes)
        ),
        tempo_medio_conclusao_dias=(
            self._tempo_medio_conclusao(concluidas)
        ),
        concluidas_por_dias_da_semana=(
            self._por_dia_da_semana(concluidas)
        ),
        percentual_no_prazo=(
            self._percentual_no_prazo(concluidas)
        ),
)

    # ------------------------------------------------------------------
    @staticmethod
    def _montar_tabela(tarefas: list[Tarefa]) -> pd.DataFrame:
        """Transforma a lista de tarefas em um DataFrame."""

        fuso_do_servidor = datetime.now().astimezone().tzinfo

        tabela = pd.DataFrame(
            {
                "status": [t.status.value for t in tarefas],
                "prioridade": [
                    t.prioridade.value if isinstance(t.prioridade, PrioridadeTarefa)
                    else t.prioridade
                    for t in tarefas
                ],
                "prazo": [t.prazo for t in tarefas],
                "criado_em": [t.criado_em for t in tarefas],
                "concluido_em": [t.concluido_em for t in tarefas],
            }
        )

        for coluna in ("criado_em", "concluido_em"):
            tabela[coluna] = (
                pd.to_datetime(tabela[coluna], utc=True)
                .dt.tz_convert(fuso_do_servidor)
            )

        # Apenas o dia da conclusão, sem considerar o horário.
        tabela["dia_conclusao"] = tabela["concluido_em"].dt.date

        return tabela

    # ------------------------------------------------------------------
    @staticmethod
    def _concluidas_por_dia(
        concluidas: pd.DataFrame,
        dias: int,
        hoje: date,
    ) -> list[dict]:
        """Conta quantas tarefas foram concluídas em cada um dos últimos dias."""

        janela = [
            hoje - timedelta(days=n)
            for n in range(dias - 1, -1, -1)
        ]

        contagem = (
            concluidas["dia_conclusao"]
            .value_counts()
            .reindex(janela, fill_value=0)
        )

        return [
            {"dia": dia, "quantidade": int(qtd)}
            for dia, qtd in contagem.items()
        ]

    # ------------------------------------------------------------------
    @staticmethod
    def _pendentes_por_prioridades(
        pendentes: pd.DataFrame,
    ) -> dict[PrioridadeTarefa, int]:
        """Conta as tarefas pendentes por prioridade."""

        ordem = [
            p.value
            for p in sorted(
                PrioridadeTarefa,
                key=lambda p: p.peso,
            )
        ]

        contagem = (
            pendentes["prioridade"]
            .value_counts()
            .reindex(ordem, fill_value=0)
        )

        return {
            PrioridadeTarefa(prioridade): int(qtd)
            for prioridade, qtd in contagem.items()
        }

    # ------------------------------------------------------------------
    @staticmethod
    def _tempo_medio_conclusao(
        concluidas: pd.DataFrame,
    ) -> float | None:
        """Calcula a média de dias entre criação e conclusão."""

        if concluidas.empty:
            return None

        duracao = (
            concluidas["concluido_em"]
            - concluidas["criado_em"]
        )

        return round(
            float((duracao.dt.total_seconds() / 86400).mean()),
            1,
        )

    # ------------------------------------------------------------------
    @staticmethod
    def _por_dia_da_semana(
        concluidas: pd.DataFrame,
    ) -> dict[str, int]:
        """Conta em qual dia da semana as tarefas foram concluídas."""

        contagem = (
            concluidas["concluido_em"]
            .dt.dayofweek
            .value_counts()
            .reindex(range(7), fill_value=0)
        )

        return {
            DIAS_DA_SEMANA[numero]: int(qtd)
            for numero, qtd in contagem.items()
        }

    # ------------------------------------------------------------------
    @staticmethod
    def _percentual_no_prazo(
        concluidas: pd.DataFrame,
    ) -> int | None:
        """Calcula o percentual de tarefas concluídas dentro do prazo."""

        com_prazo = concluidas[
            concluidas["prazo"].notna()
        ]

        if com_prazo.empty:
            return None

        no_prazo = (
            com_prazo["dia_conclusao"] <= com_prazo["prazo"]
        )

        return arredondar(no_prazo.mean() * 100)
