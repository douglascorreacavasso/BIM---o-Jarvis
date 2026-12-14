def executar_sql_com_contador():
    """
    Função que simula a execução de um comando SQL e exibe um contador de linhas.
    """
    print("==================================================")
    print("COLE SEU COMANDO SQL ABAIXO:")
    print("==================================================")
    
    sql_input = input(">>> Cole seu SQL aqui e pressione Enter: ")
    
    print("\n--------------------------------------------------")
    print("Executando SQL...")
    print(f"SQL Executado: {sql_input}")
    print("--------------------------------------------------")
    
    # Simulação de processamento e contagem de linhas
    linhas = sql_input.strip().split('\n')
    contador = len(linhas)
    
    print(f"\n[INFO] Comando processado com sucesso.")
    print(f"[CONTADOR] Total de linhas detectadas no SQL: {contador}")
    print("==================================================")

if __name__ == "__main__":
    executar_sql_com_contador()
