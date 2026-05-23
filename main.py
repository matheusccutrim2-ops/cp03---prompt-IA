import argparse
from src.chain import AssistantChain
from src.guardrails import GuardrailSystem
from src.evaluator import Evaluator


def modo_interativo():
    guardrails = GuardrailSystem()
    chain = AssistantChain()
    print("TechStore Smart Assistant iniciado. Digite 'sair' para encerrar.\n")
    while True:
        texto = input("Cliente: ").strip()
        if texto.lower() in {"sair", "exit", "quit"}:
            print("Encerrando. Até mais!")
            break
        seguro, motivo = guardrails.validar_input(texto)
        if not seguro:
            print(f"Bloqueado pelo guardrail: {motivo}\n")
            continue
        resultado = chain.executar(texto)
        seguro_saida, motivo_saida = guardrails.validar_output(resultado.resposta)
        if not seguro_saida:
            print(f"Saída bloqueada: {motivo_saida}\n")
            continue
        print(f"Assistente: {resultado.resposta}")
        print(f"Confiança: {resultado.confianca} | Ação: {resultado.acao_sugerida}\n")


def main():
    parser = argparse.ArgumentParser(description="Smart Assistant - Checkpoint 03")
    parser.add_argument("--eval", action="store_true", help="Executa avaliação automática")
    args = parser.parse_args()
    if args.eval:
        metricas = Evaluator().avaliar()
        print("Avaliação concluída:")
        for chave, valor in metricas.items():
            print(f"- {chave}: {valor}")
    else:
        modo_interativo()

if __name__ == "__main__":
    main()
