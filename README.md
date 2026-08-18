# Sistema de Gestão e Priorização de Chamados de TI com Gemini AI

Uma aplicação Web de Engenharia de Dados e Inteligência Artificial voltada para a gestão e priorização automatizada de incidentes de TI (ITSM), utilizando as boas práticas do framework **ITIL** (Impacto vs. Urgência).

---

##  Sobre o Projeto

Em equipes de suporte e operações de TI, a triagem manual de chamados pode gerar gargalos e atrasos no atendimento de incidentes críticos. 

Este projeto resolve esse problema através de um pipeline que extrai os chamados de um banco de dados relacional (**SQLite**), processa e envia as descrições técnicas para a API do **Google Gemini AI**, que por sua vez analisa o impacto operacional, classifica a prioridade real do chamado e grava o parecer de volta no banco de dados para consumo do time de TI.

---

##  Funcionalidades

- **CRUD Completo de Chamados:** Interface Web para cadastro, visualização, atualização e exclusão de incidentes.
- **Triagem Preditiva com IA:** Integração com o Google Gemini (`gemini-3.6-flash`) para análise automatizada baseada em ITIL.
- **Persistência de Dados (ETL & Feedback Loop):** Gravação do parecer técnico da IA e atualização de status diretamente na tabela do SQLite via `UPDATE`.
- **Interface Responsiva na Web:** Aplicação construída em Streamlit, acessível localmente ou via rede local (LAN).

---

##  Tecnologias Utilizadas

- **Linguagem:** [Python 3.x](https://www.python.org/)
- **Interface Web:** [Streamlit](https://streamlit.io/)
- **Banco de Dados Relacional:** [SQLite3](https://www.sqlite.org/)
- **Inteligência Artificial:** [Google Gemini API (`google-genai`)](https://ai.google.dev/)
- **Análise e Manipulação de Dados:** [Pandas](https://pandas.pydata.org/)
- **Gestão de Variáveis de Ambiente:** [python-dotenv](https://pypi.org/project/python-dotenv/)

---

##  Estrutura do Projeto

```text
├── app_web.py           # Aplicação principal da Interface Web (Streamlit)
├── chamados.db          # Banco de dados SQLite (gerado automaticamente)
├── .env                 # Variáveis de ambiente (Chaves de API - NÃO enviado ao Git)
├── .env.example         # Modelo de configuração para variáveis de ambiente
├── .gitignore           # Arquivos e pastas ignorados pelo controle de versão
├── requirements.txt     # Dependências e bibliotecas do projeto
└── README.md            # Documentação completa do projeto