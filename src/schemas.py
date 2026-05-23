from typing import Any, Dict, Literal, Optional
from pydantic import BaseModel, Field, field_validator

TipoSolicitacao = Literal["reclamacao", "duvida", "elogio", "sugestao"]
Urgencia = Literal["alta", "media", "baixa"]
Confianca = Literal["alta", "media", "baixa"]

class ClassificacaoSchema(BaseModel):
    tipo: TipoSolicitacao = Field(description="Categoria principal da solicitação")
    urgencia: Urgencia = Field(description="Nível de urgência")
    tema: str = Field(min_length=2, max_length=80)

    @field_validator("tema")
    @classmethod
    def normalizar_tema(cls, value: str) -> str:
        return value.strip().lower()

class ProcessamentoSchema(BaseModel):
    dados_extraidos: Dict[str, Any] = Field(default_factory=dict)
    analise: str = Field(min_length=5)
    sentimento: Optional[str] = None

class RespostaSchema(BaseModel):
    resposta: str = Field(min_length=10)
    confianca: Confianca
    acao_sugerida: str = Field(min_length=5)
