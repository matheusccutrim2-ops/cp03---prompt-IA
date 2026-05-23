import json
import os
import re
from typing import Any, Dict
import requests
from dotenv import load_dotenv

load_dotenv()

class OllamaClient:
    """Cliente simples para Ollama API. Usa fallback local para facilitar testes sem servidor ativo."""

    def __init__(self, model: str | None = None, url: str | None = None, use_fallback: bool = True):
        self.model = model or os.getenv("OLLAMA_MODEL", "gpt-oss:120b")
        self.url = url or os.getenv("OLLAMA_URL", "http://localhost:11434/api/generate")
        self.use_fallback = use_fallback

    def gerar_json(self, prompt: str, system_prompt: str = "") -> str:
        payload = {
            "model": self.model,
            "prompt": prompt,
            "system": system_prompt,
            "stream": False,
            "format": "json",
            "options": {"temperature": 0.1}
        }
        try:
            response = requests.post(self.url, json=payload, timeout=60)
            response.raise_for_status()
            text = response.json().get("response", "")
            return self._extrair_json(text)
        except Exception:
            if not self.use_fallback:
                raise
            return self._fallback(prompt)

    def _extrair_json(self, text: str) -> str:
        text = text.strip()
        if text.startswith("{") and text.endswith("}"):
            return text
        match = re.search(r"\{.*\}", text, flags=re.DOTALL)
        if match:
            return match.group(0)
        return text

    def _fallback(self, prompt: str) -> str:
        prompt_lower = prompt.lower()
        if "formato obrigatório" in prompt_lower and '"tipo"' in prompt_lower:
            return json.dumps(self._classificar_fallback(prompt), ensure_ascii=False)
        if '"dados_extraidos"' in prompt_lower:
            return json.dumps(self._processar_fallback(prompt), ensure_ascii=False)
        if '"resposta"' in prompt_lower and '"acao_sugerida"' in prompt_lower:
            return json.dumps(self._responder_fallback(prompt), ensure_ascii=False)
        return json.dumps({"erro": "fallback sem rota"}, ensure_ascii=False)

    def _classificar_fallback(self, prompt: str) -> Dict[str, str]:
        texto = self._texto_usuario(prompt).lower()
        if any(p in texto for p in ["não funciona", "quebrou", "atrasou", "defeito", "reclama", "péssimo", "cancelar"]):
            tipo = "reclamacao"
        elif any(p in texto for p in ["parabéns", "amei", "gostei", "excelente", "obrigado"]):
            tipo = "elogio"
        elif any(p in texto for p in ["sugiro", "poderiam", "melhorar", "seria bom", "ideia"]):
            tipo = "sugestao"
        else:
            tipo = "duvida"
        urgencia = "alta" if any(p in texto for p in ["urgente", "hoje", "agora", "cobrado", "risco", "prazo"] ) else "media" if tipo == "reclamacao" else "baixa"
        tema = "entrega" if "entrega" in texto or "atras" in texto else "produto" if "produto" in texto or "defeito" in texto else "atendimento"
        return {"tipo": tipo, "urgencia": urgencia, "tema": tema}

    def _processar_fallback(self, prompt: str) -> Dict[str, Any]:
        texto = self._texto_usuario(prompt)
        lower = prompt.lower()
        tipo = "duvida"
        for t in ["reclamacao", "elogio", "sugestao", "duvida"]:
            if f'"tipo":"{t}"' in lower or f'"tipo": "{t}"' in lower:
                tipo = t
                break
        sentimento = "negativo" if tipo == "reclamacao" else "positivo" if tipo == "elogio" else "neutro"
        dados = {"texto_resumido": texto[:140]}
        if tipo == "reclamacao":
            dados.update({"problema": "problema relatado pelo cliente", "impacto": "cliente precisa de resolução", "prazo_citado": "não identificado"})
            analise = "Cliente relata uma reclamação e precisa de acolhimento, confirmação do problema e próximo passo claro."
        elif tipo == "duvida":
            dados.update({"pergunta": texto[:120]})
            analise = "Cliente possui dúvida operacional sobre produto, pedido, troca, entrega ou garantia."
        elif tipo == "elogio":
            dados.update({"ponto_positivo": "experiência positiva com a TechStore"})
            analise = "Cliente demonstra satisfação; a resposta deve agradecer e reforçar vínculo."
        else:
            dados.update({"melhoria_proposta": texto[:120]})
            analise = "Cliente sugere melhoria; a resposta deve reconhecer a ideia e encaminhar para análise."
        return {"dados_extraidos": dados, "analise": analise, "sentimento": sentimento}

    def _responder_fallback(self, prompt: str) -> Dict[str, str]:
        lower = prompt.lower()
        if "reclamação" in lower or "reclamacao" in lower or "negativo" in lower:
            resposta = "Sinto muito pela experiência com a TechStore. Vou registrar o caso e orientar o próximo passo para que o suporte verifique o pedido ou produto com prioridade."
            acao = "Abrir chamado no suporte com número do pedido e descrição objetiva do problema."
            confianca = "media"
        elif "positivo" in lower:
            resposta = "Muito obrigada pelo feedback! Ficamos felizes em saber que sua experiência com a TechStore foi positiva."
            acao = "Registrar elogio e compartilhar com a equipe responsável."
            confianca = "alta"
        elif "sugere" in lower or "sugest" in lower:
            resposta = "Obrigada pela sugestão. A TechStore valoriza ideias de melhoria e pode encaminhar sua proposta para avaliação interna."
            acao = "Encaminhar sugestão para o time de experiência do cliente."
            confianca = "alta"
        else:
            resposta = "Posso te ajudar com essa dúvida da TechStore. Recomendo conferir os dados do pedido, produto ou garantia e acionar o suporte se precisar de confirmação específica."
            acao = "Responder com orientação informativa e, se necessário, direcionar para atendimento humano."
            confianca = "media"
        return {"resposta": resposta, "confianca": confianca, "acao_sugerida": acao}

    def _texto_usuario(self, prompt: str) -> str:
        match = re.search(r"<dados_usuario>\s*(.*?)\s*</dados_usuario>", prompt, re.DOTALL | re.IGNORECASE)
        return match.group(1).strip() if match else prompt[-300:]
