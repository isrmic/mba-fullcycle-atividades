from search import search_prompt

EXIT_COMMANDS = {"sair", "exit", "quit"}


def main():
    chain = search_prompt()

    if not chain:
        print("Não foi possível iniciar o chat. Verifique os erros de inicialização.")
        return

    print("Chat iniciado! Digite sua pergunta sobre o PDF.")
    print("Para encerrar, digite 'sair', 'exit', 'quit' ou pressione Ctrl+C.\n")

    while True:
        try:
            question = input("PERGUNTA: ").strip()
        except (KeyboardInterrupt, EOFError):
            print("\nEncerrando o chat. Até mais!")
            break

        if not question:
            continue

        if question.lower() in EXIT_COMMANDS:
            print("Encerrando o chat. Até mais!")
            break

        try:
            answer = chain(question)
            print(f"RESPOSTA: {answer}\n")
        except Exception as exc:
            print(f"Erro ao processar a pergunta: {exc}\n")


if __name__ == "__main__":
    main()
