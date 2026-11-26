from datetime import date
from pydantic import Field
from app.models.enums import PrioridadeTarefa
from app.schemas.base import EsquemaDeSaida

class ConcluidasNoDia(EsquemaDeSaida):
    """Quantas tarefas foram concluidas em um dia."""

    dia: date
    quantidade: int

class AnalyticsOut(EsquemaDeSaida):
    """Análises das tarefas dousuario, calculando os pandas. """

    total: int 
    concluidas: int
    taxa_conclusao: int = Field(description="Percentual de cocluidas, de - a 100")
    concluidas_na_janela: int = Field(description="Soma de `concluidasPorDia`")
    concluidas_por_dia: list[ConcluidasNoDia]
    pendentes_por_prioridade: dict[PrioridadeTarefa, int]
    tempo_medio_conclusao_dias: float | None = Field(
        description="Media de dias entre criar e concluir; `null` se nada foi concluido"
    )
    concluidas_por_dias_da_semana: dict[str, int] = Field(
        description="Conclusão de todo o historico por dia da semana, de `seg` a `dom`"
    )
    percentual_no_prazo: int | None = Field(
        description="Das concluidas que tinham prazo, % concluidas até o prazo;"
        "`null` se nenhuma tinha prazo"
    )