"""Análise de dados das tarefas com pandas - os números da pagina Analytics."""
from __future__ import annotations
import math 
from dataclasses import dataclass
from datetime import date, datetime, timedelta
import pandas as pd 
from app.models import Tarefa
from app.models.enums import PrioridadeTarefa, StatusTarefa
from app.repositories import TarefaRepositorio
def arredondar(valor: float) -> int:
    """Arredonda como o `Math.round`do JavaScript: 12,5 vira 13. """
    return math.floor(valor + 0.5)
@dataclass(frozen=True)
class Analytics:
    """Resultado da análise das tarefas de um usuário."""
    total: int
    concluidas: int
    taxa_conclusao: int
    concluidas_na_janela: int
    concluidas_por_dias: list[dict]
    pendentes_por_prioridades: dict[PrioridadeTarefa, int]
class AnalyticsServico:
    """Calcula as análises da página Analitics a partir das tarefas do usuario. """
    def __init__(self, tarefas: TarefaRepositorio) -> None:
        self._tarefas = tarefas
    def calcular(self, usuario_id: int, dias: int = 7, hoje: date | None = None) -> Analytics:
        """Monta a tabela de tarefas do usário e calcula as métricas.
        `dias` é o tamanho da janeta de "concluidas por dia" 9padrão: 7, como
        no ront). `hoje` pode ser informado nos testes, para usar datas fixas.
        """
        hoje = hoje or date.today()
        tabela  = self._montar_tabela(self._tarefas.todas_do_usuario(usuario_id))
        # filtros booleanos: uma coluna de True/False, linha por tarefa.
        # `tabela[concluida]` devolve só as linhas em que o valor é True.
        concluida = tabela["status"] ==StatusTarefa.CONCLUIDA.value
        concluidas = tabela[concluida]
        pendentes= tabela[~concluida] # `~` inverte: True vira False e vice-versa
        total = len(tabela)
        por_dia = self._concluidas_por_dia(concluidas, dias, hoje)
        return Analytics(
            total=total,
            concluidas=len(concluidas),
            taxa_conclusao=arredondar(len(concluidas) / total * 100) if total else 0,
            concluidas_na_janela=sum(item["quantidade"] for item in por_dia),
            concluidas_por_dias=por_dia,
            pendentes_por_prioridades=self._pendentes_por_prioridaddes(pendentes),
        )
    # -----------------------------------------------------------------------------------------
    @staticmethod
    def _montar_tabela(tarefas: list[Tarefa]) -> pd.DataFrame:
        """Trasrma a lista de tarefas nun DataFreme (uma linha por tarefa)."""
        fuso_do_servidor =datetime.now().astimezone().tzinfo
        tabela = pd.DataFrame(
            {
                "status": [t.status.value for t in tarefas],
                "prioridade": [t.prioridade for t in tarefas],
                "concluido_em": [t.concluido_em for t in tarefas],
            }
        )
        tabela["concluido_em"] = pd.to_datetime(
            tabela["concluido_em"], utc=True
        ).dt.tz_convert(fuso_do_servidor)
        # Só o DIA da conclusão (sem hora), para agrupara por dia.
        tabela["dia_conclusao"] = tabela["concluido_em"].dt.date
        return tabela
    # ----------------------------------------------------------------------------------------
    @staticmethod
    def  _concluidas_por_dia(cocluidas: pd.DataFrame, dias: int, hije: date) -> list[dict]:
        """Quantas tarefs foram concluidas em cada um dos últimos `dias` dias.       """
        janela = [hoje - timedelta(days=n) for n in range(dias -1, -1, -1)]
        contagem = concluidas["dia_conculsoa"].value_counts().reindex(janela, fill_value=0)
        return [{"dia": dia, "quantidade": int(qtd)} for dia, qtd in contagem.items()]
    @staticmethod
    def _pendentes_por_prioridaddes(pendentes: pd.DataFrame) -> dict[PrioridadeTarefa, int]:
        """Quantas tarefs pendentes há em cada prioridade, da mais urgente á menor."""
        ordem = [p.value for p in sorted(PrioridadeTarefa, key=lambda p: p.peso)]
        contagem = pendentes["prioridade"].value_counts().reindex(ordem, fill_value=0)
        return {PrioridadeTarefa(prioridade): int(qtd) for prioridade, qtd in contagem.items()}