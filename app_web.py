import os
import sqlite3
import pandas as pd
import streamlit as st
from google import genai
from dotenv import load_dotenv

# Carrega as variáveis do .env (API Key)
load_dotenv()

NOME_BANCO = "chamados.db"

# Configuração de Layout do Streamlit
st.set_page_config(
    page_title="Sistema de Chamados - IA",
    page_icon="📋",
    layout="wide"
)

# ==========================================
# FUNÇÕES DE BANCO DE DADOS (BACKEND)
# ==========================================

def conectar_banco():
    return sqlite3.connect(NOME_BANCO)

def inicializar_banco():
    conexao = conectar_banco()
    cursor = conexao.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS chamados (
            id_chamado INTEGER PRIMARY KEY AUTOINCREMENT,
            cliente TEXT NOT NULL,
            descricao TEXT NOT NULL,
            prioridade_original TEXT NOT NULL,
            status TEXT NOT NULL,
            justificativa_ia TEXT
        )
    """)
    conexao.commit()
    conexao.close()

def cadastrar_chamado(cliente, descricao, prioridade):
    conexao = conectar_banco()
    cursor = conexao.cursor()
    cursor.execute("""
        INSERT INTO chamados (cliente, descricao, prioridade_original, status)
        VALUES (?, ?, ?, 'Aberto')
    """, (cliente, descricao, prioridade))
    conexao.commit()
    conexao.close()

def processar_ia_gemini():
    conexao = conectar_banco()
    df = pd.read_sql("SELECT id_chamado, cliente, descricao, prioridade_original FROM chamados WHERE status = 'Aberto'", conexao)
    
    if df.empty:
        conexao.close()
        return False, "Nenhum chamado pendente com status 'Aberto'."

    try:
        client = genai.Client(api_key=os.getenv("AI_API_KEY"))
        dados_json = df.to_json(orient="records", force_ascii=False)
        
        prompt = (
            "Você é um especialista em ITSM/ITIL. Analise os chamados abaixo em formato JSON e "
            "forneça uma análise justificando a ordem de prioridade de atendimento:\n\n"
            f"{dados_json}"
        )

        resposta = client.models.generate_content(
            model="gemini-3.6-flash",
            contents=prompt
        )

        cursor = conexao.cursor()
        cursor.execute("""
            UPDATE chamados 
            SET justificativa_ia = ?, status = 'Analisado pela IA'
            WHERE status = 'Aberto'
        """, (resposta.text,))
        
        conexao.commit()
        conexao.close()
        return True, resposta.text
    except Exception as e:
        conexao.close()
        return False, f"Erro na API do Gemini: {e}"

# Garante que o banco existe ao abrir a página
inicializar_banco()

# ==========================================
# INTERFACE WEB (FRONTEND STREAMLIT)
# ==========================================

st.title("⚙️ Painel Web de Gestão de Chamados & IA")
st.markdown("Cadastre incidentes e utilize o **Gemini AI** para priorizar o atendimento com ITIL.")

# Menu Lateral
opcao_menu = st.sidebar.radio(
    "Navegação",
    ["➕ Cadastrar Novo Chamado", "📋 Lista de Chamados & IA", "⚙️ Gerenciar / Excluir"]
)

# ------------------------------------------
# PÁGINA 1: CADASTRAR NOVO CHAMADO
# ------------------------------------------
if opcao_menu == "➕ Cadastrar Novo Chamado":
    st.subheader("Novo Chamado de Suporte")
    
    with st.form("form_novo_chamado", clear_on_submit=True):
        cliente = st.text_input("Nome do Cliente / Empresa *")
        descricao = st.text_area("Descrição detalhada do Problema / Incidente *")
        prioridade = st.selectbox("Prioridade Declarada", ["Alta", "Média", "Baixa"], index=1)
        
        btn_enviar = st.form_submit_button("🚀 Abrir Chamado")

        if btn_enviar:
            if cliente.strip() and descricao.strip():
                cadastrar_chamado(cliente.strip(), descricao.strip(), prioridade)
                st.success("✅ Chamado cadastrado com sucesso no banco de dados!")
            else:
                st.error("⚠️ Por favor, preencha todos os campos obrigatórios.")

# ------------------------------------------
# PÁGINA 2: LISTAR E EXECUTAR IA
# ------------------------------------------
elif opcao_menu == "📋 Lista de Chamados & IA":
    st.subheader("Lista de Chamados Registrados")

    conexao = conectar_banco()
    df_todos = pd.read_sql("SELECT * FROM chamados ORDER BY id_chamado DESC", conexao)
    conexao.close()

    if not df_todos.empty:
        st.dataframe(df_todos, use_container_width=True)

        st.divider()
        
        # Botão de Ação com IA
        col1, col2 = st.columns([1, 2])
        with col1:
            if st.button("🤖 Priorizar Chamados com Gemini IA", type="primary"):
                with st.spinner("O Gemini está analisando os chamados..."):
                    sucesso, resultado = processar_ia_gemini()
                    if sucesso:
                        st.success("Análise concluída!")
                        st.rerun()
                    else:
                        st.warning(resultado)

        # Exibe a última análise gravada no banco
        if "justificativa_ia" in df_todos.columns:
            ultimas_justificativas = df_todos[df_todos["justificativa_ia"].notna()]
            if not ultimas_justificativas.empty:
                st.markdown("### 📊 Último Parecer Técnico da IA")
                st.info(ultimas_justificativas.iloc[0]["justificativa_ia"])
    else:
        st.info("Nenhum chamado encontrado no banco de dados.")

# ------------------------------------------
# PÁGINA 3: GERENCIAR E EXCLUIR
# ------------------------------------------
elif opcao_menu == "⚙️ Gerenciar / Excluir":
    st.subheader("Excluir ou Alterar Chamados")
    
    conexao = conectar_banco()
    df_chamados = pd.read_sql("SELECT id_chamado, cliente, status FROM chamados", conexao)
    conexao.close()

    if not df_chamados.empty:
        id_selecionado = st.number_input("Digite o ID do Chamado", min_value=1, step=1)
        
        if st.button("❌ Excluir Chamado Definitivamente", type="secondary"):
            conexao = conectar_banco()
            cursor = conexao.cursor()
            cursor.execute("DELETE FROM chamados WHERE id_chamado = ?", (id_selecionado,))
            linhas = cursor.rowcount
            conexao.commit()
            conexao.close()

            if linhas > 0:
                st.success(f"Chamado #{id_selecionado} excluído com sucesso!")
                st.rerun()
            else:
                st.error("ID não encontrado no banco de dados.")
    else:
        st.info("Nenhum chamado no banco para gerenciar.")