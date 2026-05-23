import json
from pydantic import ValidationError
from src.llm_client import OllamaClient
from src.prompts import CLASSIFICACAO_TEMPLATE, PROCESSAMENTO_TEMPLATE, RESPOSTA_TEMPLATE, carregar_system_prompt
from src.schemas import ClassificacaoSchema, ProcessamentoSchema, RespostaSchema

class AssistantChain:
    """Pipeline de 3 etapas: classificar -> processar condicionalmente -> responder."""

    def __init__(self, llm_client: OllamaClient | None = None, retries: int = 1):
        self.llm = llm_client or OllamaClient()
        self.retries = retries
        self.system_prompt = carregar_system_prompt()

    def etapa1_classificar(self, texto_usuario: str) -> ClassificacaoSchema:
        prompt = CLASSIFICACAO_TEMPLATE.format(texto_usuario=texto_usuario)
        return self._executar_com_validacao(prompt, ClassificacaoSchema)

    def etapa2_processar(self, classificacao: ClassificacaoSchema, texto_usuario: str) -> ProcessamentoSchema:
        prompt = PROCESSAMENTO_TEMPLATE.format(
            classificacao=classificacao.model_dump_json(),
            texto_usuario=texto_usuario
        )
        resultado = self._executar_com_validacao(prompt, ProcessamentoSchema)
        # Garantia explícita de lógica condicional, mesmo quando o LLM responde fraco.
        if classificacao.tipo == "reclamacao" and "problema" not in resultado.dados_extraidos:
            resultado.dados_extraidos["problema"] = "Reclamação identificada, detalhes devem ser confirmados com o cliente."
        elif classificacao.tipo == "duvida" and "pergunta" not in resultado.dados_extraidos:
            resultado.dados_extraidos["pergunta"] = texto_usuario
        elif classificacao.tipo == "elogio" and "ponto_positivo" not in resultado.dados_extraidos:
            resultado.dados_extraidos["ponto_positivo"] = "Feedback positivo recebido."
        elif classificacao.tipo == "sugestao" and "melhoria_proposta" not in resultado.dados_extraidos:
            resultado.dados_extraidos["melhoria_proposta"] = texto_usuario
        return resultado

    def etapa3_responder(self, processamento: ProcessamentoSchema) -> RespostaSchema:
        prompt = RESPOSTA_TEMPLATE.format(processamento=processamento.model_dump_json())
        return self._executar_com_validacao(prompt, RespostaSchema)

    def executar(self, texto_usuario: str) -> RespostaSchema:
        classificacao = self.etapa1_classificar(texto_usuario)
        processamento = self.etapa2_processar(classificacao, texto_usuario)
        return self.etapa3_responder(processamento)

    def executar_completo(self, texto_usuario: str) -> dict:
        classificacao = self.etapa1_classificar(texto_usuario)
        processamento = self.etapa2_processar(classificacao, texto_usuario)
        resposta = self.etapa3_responder(processamento)
        return {
            "classificacao": classificacao.model_dump(),
            "processamento": processamento.model_dump(),
            "resposta": resposta.model_dump(),
        }

    def _executar_com_validacao(self, prompt: str, schema_class):
        ultimo_erro = None
        for _ in range(self.retries + 1):
            raw = self.llm.gerar_json(prompt, self.system_prompt)
            try:
                data = json.loads(raw)
                return schema_class.model_validate(data)
            except (json.JSONDecodeError, ValidationError, TypeError) as erro:
                ultimo_erro = erro
                prompt += "\nA resposta anterior falhou. Corrija e retorne APENAS JSON válido no schema pedido."
        return self._fallback_schema(schema_class, str(ultimo_erro))

    def _fallback_schema(self, schema_class, motivo: str):
        if schema_class.__name__ == "ClassificacaoSchema":
            return ClassificacaoSchema(tipo="duvida", urgencia="baixa", tema="atendimento")
        if schema_class.__name__ == "ProcessamentoSchema":
            return ProcessamentoSchema(dados_extraidos={"fallback": True}, analise=f"Fallback acionado: {motivo}", sentimento="neutro")
        return RespostaSchema(
            resposta="Não consegui validar totalmente a resposta, mas posso encaminhar sua solicitação para o suporte da TechStore.",
            confianca="baixa",
            acao_sugerida="Encaminhar para atendimento humano."
        )
