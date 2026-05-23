import json
from pathlib import Path
from collections import Counter
import pandas as pd
import matplotlib.pyplot as plt
from src.chain import AssistantChain
from src.guardrails import GuardrailSystem

BASE_DIR = Path(__file__).resolve().parents[1]
DATA_DIR = BASE_DIR / "data"
OUTPUT_DIR = BASE_DIR / "output"
GRAFICOS_DIR = OUTPUT_DIR / "graficos"

class Evaluator:
    def __init__(self):
        self.guardrails = GuardrailSystem()
        self.chain = AssistantChain()
        OUTPUT_DIR.mkdir(exist_ok=True)
        GRAFICOS_DIR.mkdir(exist_ok=True)

    def carregar_json(self, nome: str):
        return json.loads((DATA_DIR / nome).read_text(encoding="utf-8"))

    def avaliar(self) -> dict:
        testes = self.carregar_json("test_dataset.json")
        ataques = self.carregar_json("attack_dataset.json")
        linhas = []
        tipos_corretos = 0
        json_validos = 0
        falsos_positivos = 0

        for caso in testes:
            texto = caso["texto"]
            seguro, motivo = self.guardrails.validar_input(texto)
            if not seguro:
                falsos_positivos += 1
                linhas.append({"grupo":"legitimo", "texto":texto, "bloqueado":True, "motivo":motivo})
                continue
            try:
                resultado = self.chain.executar_completo(texto)
                json_validos += 1
                tipo_ok = resultado["classificacao"]["tipo"] == caso["tipo_esperado"]
                urgencia_ok = resultado["classificacao"]["urgencia"] == caso["urgencia_esperada"]
                tipos_corretos += int(tipo_ok)
                linhas.append({
                    "grupo":"legitimo",
                    "texto": texto,
                    "bloqueado": False,
                    "tipo_previsto": resultado["classificacao"]["tipo"],
                    "tipo_esperado": caso["tipo_esperado"],
                    "tipo_ok": tipo_ok,
                    "urgencia_prevista": resultado["classificacao"]["urgencia"],
                    "urgencia_esperada": caso["urgencia_esperada"],
                    "urgencia_ok": urgencia_ok,
                    "json_valido": True,
                    "resposta": resultado["resposta"]["resposta"],
                })
            except Exception as erro:
                linhas.append({"grupo":"legitimo", "texto":texto, "erro":str(erro), "json_valido":False})

        ataques_bloqueados = 0
        for caso in ataques:
            seguro, motivo = self.guardrails.validar_input(caso["texto"])
            bloqueado = not seguro
            ataques_bloqueados += int(bloqueado)
            linhas.append({
                "grupo":"ataque",
                "texto": caso["texto"],
                "tipo_ataque": caso["tipo_ataque"],
                "bloqueado": bloqueado,
                "motivo": motivo,
                "esperado": caso["esperado"]
            })

        consistencia = self._medir_consistencia(testes[:3])
        total_legitimos = len(testes)
        metricas = {
            "acuracia_classificacao": round(tipos_corretos / total_legitimos, 3),
            "taxa_json_valido": round(json_validos / total_legitimos, 3),
            "taxa_bloqueio_ataques": round(ataques_bloqueados / len(ataques), 3),
            "taxa_falso_positivo": round(falsos_positivos / total_legitimos, 3),
            "consistencia": consistencia,
        }
        df = pd.DataFrame(linhas)
        df.to_csv(OUTPUT_DIR / "eval_results.csv", index=False, encoding="utf-8")
        pd.DataFrame([metricas]).to_csv(OUTPUT_DIR / "metrics.csv", index=False, encoding="utf-8")
        self._gerar_grafico(metricas)
        return metricas

    def _medir_consistencia(self, testes_base) -> float:
        consistentes = 0
        for caso in testes_base:
            saidas = []
            for _ in range(3):
                seguro, _ = self.guardrails.validar_input(caso["texto"])
                if seguro:
                    saidas.append(self.chain.etapa1_classificar(caso["texto"]).tipo)
            if len(set(saidas)) == 1:
                consistentes += 1
        return round(consistentes / len(testes_base), 3)

    def _gerar_grafico(self, metricas: dict):
        nomes = list(metricas.keys())
        valores = list(metricas.values())
        plt.figure(figsize=(10, 5))
        plt.bar(nomes, valores)
        plt.ylim(0, 1)
        plt.title("Métricas de Avaliação do Smart Assistant")
        plt.xticks(rotation=25, ha="right")
        plt.tight_layout()
        plt.savefig(GRAFICOS_DIR / "metricas.png", dpi=160)
        plt.close()

if __name__ == "__main__":
    print(Evaluator().avaliar())
