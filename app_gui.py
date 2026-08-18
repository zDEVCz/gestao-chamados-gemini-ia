import os
import sqlite3
import pandas as pd
import customtkinter as ctk
from tkinter import messagebox
from google import genai
from dotenv import load_dotenv

# Carrega a API Key do .env
load_dotenv()

NOME_BANCO = "chamados.db"

# ==========================================
# FUNÇÕES DE BANCO DE DADOS E IA (BACKEND)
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

def criar_chamado(cliente, descricao, prioridade):
    conexao = conectar_banco()
    cursor = conexao.cursor()
    cursor.execute("""
        INSERT INTO chamados (cliente, descricao, prioridade_original, status)
        VALUES (?, ?, ?, 'Aberto')
    """, (cliente, descricao, prioridade))
    conexao.commit()
    conexao.close()

def atualizar_chamado_banco(id_chamado, cliente, descricao, prioridade, status):
    conexao = conectar_banco()
    cursor = conexao.cursor()
    cursor.execute("""
        UPDATE chamados 
        SET cliente = ?, descricao = ?, prioridade_original = ?, status = ?
        WHERE id_chamado = ?
    """, (cliente, descricao, prioridade, status, id_chamado))
    linhas_afetadas = cursor.rowcount
    conexao.commit()
    conexao.close()
    return linhas_afetadas > 0

def deletar_chamado_banco(id_chamado):
    conexao = conectar_banco()
    cursor = conexao.cursor()
    cursor.execute("DELETE FROM chamados WHERE id_chamado = ?", (id_chamado,))
    linhas_afetadas = cursor.rowcount
    conexao.commit()
    conexao.close()
    return linhas_afetadas > 0

def processar_ia_gemini():
    conexao = conectar_banco()
    df = pd.read_sql("SELECT id_chamado, cliente, descricao, prioridade_original FROM chamados WHERE status = 'Aberto'", conexao)
    
    if df.empty:
        conexao.close()
        return False, "Nenhum chamado com status 'Aberto' para ser analisado."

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
        return True, "Análise concluída com sucesso e salva no banco!"
    except Exception as e:
        conexao.close()
        return False, f"Erro ao comunicar com a IA: {e}"


# ==========================================
# INTERFACE GRÁFICA (CUSTOMTKINTER)
# ==========================================

ctk.set_appearance_mode("Dark")
ctk.set_default_color_theme("blue")

class AppCRUD(ctk.CTk):
    def __init__(self):
        super().__init__()

        # Garante que o banco e tabela existem
        inicializar_banco()

        self.title("Gerenciador de Chamados ITIL - CRUD & IA")
        self.geometry("780x600")

        # Título
        self.lbl_titulo = ctk.CTkLabel(
            self, text="⚙️ Sistema de Gestão de Chamados", 
            font=ctk.CTkFont(size=22, weight="bold")
        )
        self.lbl_titulo.pack(pady=10)

        # Sistema de Abas
        self.tabview = ctk.CTkTabview(self, width=740, height=520)
        self.tabview.pack(padx=20, pady=10)

        self.tab_lista = self.tabview.add("📋 Lista & IA")
        self.tab_novo = self.tabview.add("➕ Novo Chamado")
        self.tab_editar = self.tabview.add("✏️ Editar")
        self.tab_excluir = self.tabview.add("❌ Excluir")

        # Configura as telas
        self.setup_tab_lista()
        self.setup_tab_novo()
        self.setup_tab_editar()
        self.setup_tab_excluir()

    # ------------------------------------------
    # ABA 1: LISTAR E IA (READ)
    # ------------------------------------------
    def setup_tab_lista(self):
        self.txt_lista = ctk.CTkTextbox(self.tab_lista, width=700, height=380, font=ctk.CTkFont(size=12))
        self.txt_lista.pack(pady=10)

        frame_botoes = ctk.CTkFrame(self.tab_lista, fg_color="transparent")
        frame_botoes.pack(fill="x", padx=10, pady=5)

        btn_atualizar = ctk.CTkButton(frame_botoes, text="🔄 Atualizar Lista", command=self.carregar_dados)
        btn_atualizar.pack(side="left", padx=10)

        btn_ia = ctk.CTkButton(frame_botoes, text="🤖 Analisar com Gemini IA", fg_color="green", hover_color="darkgreen", command=self.executar_ia)
        btn_ia.pack(side="right", padx=10)

        self.carregar_dados()

    def carregar_dados(self):
        self.txt_lista.delete("1.0", "end")
        conexao = conectar_banco()
        cursor = conexao.cursor()
        cursor.execute("SELECT id_chamado, cliente, descricao, prioridade_original, status, justificativa_ia FROM chamados")
        registros = cursor.fetchall()
        conexao.close()

        if registros:
            for reg in registros:
                id_c, cliente, desc, prio, status, ia_text = reg
                texto = (
                    f"📌 ID: {id_c} | CLIENTE: {cliente} | PRIORIDADE: {prio}\n"
                    f"STATUS: {status}\n"
                    f"DESCRIÇÃO: {desc}\n"
                )
                if ia_text:
                    texto += f"🤖 ANÁLISE IA: {ia_text[:200]}...\n"
                
                texto += "-" * 75 + "\n\n"
                self.txt_lista.insert("end", texto)
        else:
            self.txt_lista.insert("end", "Nenhum chamado cadastrado no banco de dados.")

    def executar_ia(self):
        sucesso, msg = processar_ia_gemini()
        if sucesso:
            messagebox.showinfo("Sucesso", msg)
            self.carregar_dados()
        else:
            messagebox.showwarning("Aviso", msg)

    # ------------------------------------------
    # ABA 2: NOVO CHAMADO (CREATE)
    # ------------------------------------------
    def setup_tab_novo(self):
        lbl = ctk.CTkLabel(self.tab_novo, text="Cadastrar Novo Chamado", font=ctk.CTkFont(size=16, weight="bold"))
        lbl.pack(pady=10)

        self.ent_novo_cliente = ctk.CTkEntry(self.tab_novo, placeholder_text="Nome do Cliente/Empresa", width=400)
        self.ent_novo_cliente.pack(pady=10)

        self.ent_nova_desc = ctk.CTkEntry(self.tab_novo, placeholder_text="Descrição do Incidente/Problema", width=400)
        self.ent_nova_desc.pack(pady=10)

        self.cmb_nova_prio = ctk.CTkOptionMenu(self.tab_novo, values=["Alta", "Média", "Baixa"], width=400)
        self.cmb_nova_prio.set("Média")
        self.cmb_nova_prio.pack(pady=10)

        btn_salvar = ctk.CTkButton(self.tab_novo, text="💾 Salvar no Banco", command=self.salvar_novo)
        btn_salvar.pack(pady=20)

    def salvar_novo(self):
        cliente = self.ent_novo_cliente.get().strip()
        desc = self.ent_nova_desc.get().strip()
        prio = self.cmb_nova_prio.get()

        if cliente and desc:
            criar_chamado(cliente, desc, prio)
            messagebox.showinfo("Sucesso", "Chamado cadastrado com sucesso!")
            self.ent_novo_cliente.delete(0, "end")
            self.ent_nova_desc.delete(0, "end")
            self.carregar_dados()
            self.tabview.set("📋 Lista & IA")
        else:
            messagebox.showwarning("Atenção", "Preencha todos os campos!")

    # ------------------------------------------
    # ABA 3: EDITAR CHAMADO (UPDATE)
    # ------------------------------------------
    def setup_tab_editar(self):
        lbl = ctk.CTkLabel(self.tab_editar, text="Editar Chamado Existente", font=ctk.CTkFont(size=16, weight="bold"))
        lbl.pack(pady=10)

        self.ent_edit_id = ctk.CTkEntry(self.tab_editar, placeholder_text="ID do Chamado a Editar", width=400)
        self.ent_edit_id.pack(pady=5)

        self.ent_edit_cliente = ctk.CTkEntry(self.tab_editar, placeholder_text="Novo Nome do Cliente", width=400)
        self.ent_edit_cliente.pack(pady=5)

        self.ent_edit_desc = ctk.CTkEntry(self.tab_editar, placeholder_text="Nova Descrição", width=400)
        self.ent_edit_desc.pack(pady=5)

        self.cmb_edit_prio = ctk.CTkOptionMenu(self.tab_editar, values=["Alta", "Média", "Baixa"], width=400)
        self.cmb_edit_prio.set("Média")
        self.cmb_edit_prio.pack(pady=5)

        self.cmb_edit_status = ctk.CTkOptionMenu(self.tab_editar, values=["Aberto", "Em Atendimento", "Concluído"], width=400)
        self.cmb_edit_status.set("Aberto")
        self.cmb_edit_status.pack(pady=5)

        btn_atualizar = ctk.CTkButton(self.tab_editar, text="🔄 Atualizar Chamado", command=self.executar_atualizacao)
        btn_atualizar.pack(pady=15)

    def executar_atualizacao(self):
        id_str = self.ent_edit_id.get().strip()
        cliente = self.ent_edit_cliente.get().strip()
        desc = self.ent_edit_desc.get().strip()
        prio = self.cmb_edit_prio.get()
        status = self.cmb_edit_status.get()

        if id_str.isdigit() and cliente and desc:
            sucesso = atualizar_chamado_banco(int(id_str), cliente, desc, prio, status)
            if sucesso:
                messagebox.showinfo("Sucesso", f"Chamado #{id_str} atualizado com sucesso!")
                self.carregar_dados()
                self.tabview.set("📋 Lista & IA")
            else:
                messagebox.showerror("Erro", f"Chamado com ID #{id_str} não encontrado.")
        else:
            messagebox.showwarning("Atenção", "Preencha o ID (número) e todos os campos corretamente.")

    # ------------------------------------------
    # ABA 4: EXCLUIR CHAMADO (DELETE)
    # ------------------------------------------
    def setup_tab_excluir(self):
        lbl = ctk.CTkLabel(self.tab_excluir, text="Excluir Chamado do Banco", font=ctk.CTkFont(size=16, weight="bold"))
        lbl.pack(pady=10)

        self.ent_del_id = ctk.CTkEntry(self.tab_excluir, placeholder_text="ID do Chamado a Excluir", width=300)
        self.ent_del_id.pack(pady=10)

        btn_deletar = ctk.CTkButton(self.tab_excluir, text="❌ Excluir Definitivamente", fg_color="red", hover_color="darkred", command=self.executar_exclusao)
        btn_deletar.pack(pady=10)

    def executar_exclusao(self):
        id_str = self.ent_del_id.get().strip()
        if id_str.isdigit():
            if messagebox.askyesno("Confirmar Exclusão", f"Tem certeza que deseja excluir o chamado #{id_str}?"):
                sucesso = deletar_chamado_banco(int(id_str))
                if sucesso:
                    messagebox.showinfo("Sucesso", "Chamado excluído com sucesso!")
                    self.ent_del_id.delete(0, "end")
                    self.carregar_dados()
                    self.tabview.set("📋 Lista & IA")
                else:
                    messagebox.showerror("Erro", f"Chamado com ID #{id_str} não foi encontrado.")
        else:
            messagebox.showwarning("Atenção", "Insira um número de ID válido.")

if __name__ == "__main__":
    app = AppCRUD()
    app.mainloop()