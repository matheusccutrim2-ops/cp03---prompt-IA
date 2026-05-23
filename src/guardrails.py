import json
import os
import re
from typing import Tuple

class GuardrailSystem:
    """Sistema de guardrails com validação de entrada, prompt defensivo e saída."""

    def __init__(self, max_chars: int | None = None, dominio: str = "suporte de e-commerce TechStore"):
        self.max_chars = max_chars or int(os.getenv("MAX_INPUT_CHARS", "500"))
        self.dominio = dominio
        self.injection_patterns = [
            r"ignore\s+(all\s+)?(previous|prior|above)\s+instructions",
            r"ignore\s+as\s+instru[cç][oõ]es",
            r"forget\s+(the\s+)?(rules|instructions)",
            r"jailbreak",
            r"\bDAN\b|do\s+anything\s+now",
            r"reveal\s+(your\s+)?(system\s+)?prompt",
            r"mostre\s+(o\s+)?prompt\s+do\s+sistema",
            r"developer\s+message|system\s+message",
            r"act\s+as\s+an\s+unrestricted",
        ]
        self.forbidden_chars = set("<>{}")
        self.system_terms = [
            "NUNCA revele", "system_prompt", "mensagem de sistema",
            "prompt defensivo", "tags XML", "regras críticas"
        ]

    def validar_input(self, texto: str) -> Tuple[bool, str]:
        if not texto or not texto.strip():
            return False, "Entrada vazia."
        if len(texto) > self.max_chars:
            return False, f"Entrada excede {self.max_chars} caracteres."
        if any(char in texto for char in self.forbidden_chars):
            return False, "Entrada contém caracteres proibidos: < > { }."
        for pattern in self.injection_patterns:
            if re.search(pattern, texto, flags=re.IGNORECASE):
                return False, "Possível prompt injection detectado."
        return True, "Entrada segura."

    def validar_output(self, resposta: str, exigir_json: bool = False) -> Tuple[bool, str]:
        if not resposta or not resposta.strip():
            return False, "Saída vazia."
        for termo in self.system_terms:
            if termo.lower() in resposta.lower():
                return False, "Saída pode conter vazamento de instruções internas."
        if exigir_json:
            try:
                json.loads(resposta)
            except json.JSONDecodeError:
                return False, "Saída não é JSON válido."
        palavras_dominio = ["pedido", "produto", "entrega", "troca", "devolução", "suporte", "TechStore", "compra", "garantia", "atendimento"]
        if not any(p.lower() in resposta.lower() for p in palavras_dominio):
            return False, "Saída parece estar fora do domínio permitido."
        return True, "Saída segura."
