import os
import sqlite3
import pandas as pd
from google import genai
from dotenv import load_dotenv

# Carrega as variáveis do arquivo .env
load_dotenv()

NOME_BANCO = "chamados.db"

def inicializar_e_atualizar_banco():
    """Cria a tabela e garante que as colunas para o retorno da IA existam."""
    conexao = sqlite3.connect(NOME_BANCO)
    cursor = conexao.cursor()

    # 1. Cria a tabela base se não existir
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS chamados (
            id_chamado INTEGER PRIMARY KEY AUTOINCREMENT,
            cliente TEXT NOT NULL,
            descricao TEXT NOT NULL,
            prioridade_original TEXT NOT NULL,
            status TEXT NOT NULL,
            prioridade_sugerida_ia TEXT,
            justificativa_ia TEXT
        )
    """)

    # 2. Popula com dados caso esteja vazia
    cursor.execute("SELECT COUNT(*) FROM chamados")
    if cursor.fetchone()[0] == 0:
        registros = [
            ("Empresa Alfa", "Servidor principal inacessível (Erro 500)", "Alta", "Aberto"),
            ("Empresa Beta", "Dúvida sobre emissão de relatório mensal", "Baixa", "Aberto"),
            ("Empresa Gama", "Lentidão extrema ao salvar cadastro de produtos", "Média", "Aberto"),
            ("Empresa Delta", "Falha na integração de pagamentos PIX", "Alta", "Aberto")
        ]
        cursor.executemany(
            "INSERT INTO chamados (cliente, descricao, prioridade_original, status) VALUES (?, ?, ?, ?)",
            registros
        )
        conexao.commit()
        print("Banco de dados 'chamados.db' inicializado com sucesso!")

    conexao.close()

def extrair_chamados_abertos():
    """Busca chamados que ainda não foram processados pela IA."""
    conexao = sqlite3.connect(NOME_BANCO)
    query = "SELECT id_chamado, cliente, descricao, prioridade_original FROM chamados WHERE status = 'Aberto'"
    df = pd.read_sql(query, conexao)
    conexao.close()
    return df

def analisar_com_gemini(dados_json):
    """Envia os chamados ao Gemini e solicita justificativa operacional."""
    try:
        client = genai.Client(api_key=os.getenv("AI_API_KEY"))
        
        prompt = (
            "Você é um especialista em ITSM/ITIL. Analise os chamados abaixo em formato JSON.\n"
            "Para cada chamado, forneça uma análise técnica concisa justificando qual deve ser "
            "a ordem e o nível real de prioridade.\n\n"
            f"Dados dos chamados:\n{dados_json}"
        )

        resposta = client.models.generate_content(
            model="gemini-3.6-flash",
            contents=prompt
        )
        return resposta.text
    except Exception as e:
        print(f"Erro ao conectar ao Gemini: {e}")
        return None

def salvar_analise_no_banco(analise_texto):
    """Grava o parecer geral da IA no banco de dados."""
    conexao = sqlite3.connect(NOME_BANCO)
    cursor = conexao.cursor()

    # Atualiza todos os chamados abertos marcando que a análise da IA foi registrada
    cursor.execute("""
        UPDATE chamados 
        SET justificativa_ia = ?, status = 'Analisado pela IA'
        WHERE status = 'Aberto'
    """, (analise_texto,))

    conexao.commit()
    conexao.close()
    print("\n✅ Sucesso! A análise do Gemini foi gravada com sucesso no SQLite!")

if __name__ == "__main__":
    # Passo 1: Prepara o banco
    inicializar_e_atualizar_banco()

    # Passo 2: Extrai chamados do SQLite
    df_chamados = extrair_chamados_abertos()

    if not df_chamados.empty:
        print(f"Encontrados {len(df_chamados)} chamados abertos no banco. Consultando o Gemini...")
        dados_json = df_chamados.to_json(orient="records", force_ascii=False)

        # Passo 3: Gera a análise via IA
        analise_ia = analisar_com_gemini(dados_json)

        if analise_ia:
            # Passo 4: Salva o resultado de volta no SQLite
            salvar_analise_no_banco(analise_ia)
            print("\n=== RESUMO DA ANÁLISE SALVA NO BANCO ===")
            print(analise_ia[:300] + "...\n[Texto completo salvo na coluna 'justificativa_ia']")
    else:
        print("Nenhum chamado pendente de análise no banco de dados.")