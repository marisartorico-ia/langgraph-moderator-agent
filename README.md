# ⚖️ Moderador de Comentários com LangGraph (HITL)

Este projeto implementa um sistema multi-agente para moderação de comentários utilizando **LangGraph**. O fluxo inclui análise automática, pesquisa de políticas e uma etapa crucial de **Human-in-the-Loop (HITL)** para revisão e intervenção humana antes da execução da ação final.

## 🚀 Funcionalidades

- **Arquitetura Multi-Agente**: Separação de responsabilidades entre Analisador, Pesquisador e Revisor.
- **Human-in-the-Loop**: Interrupção programada para aprovação ou modificação humana.
- **Persistência de Estado**: Uso de `MemorySaver` para manter o contexto da conversa.
- **Gestão de Mensagens Avançada**: Utiliza `reduce_messages` para substituição de histórico por ID.
- **Visualização**: Geração automática do diagrama do grafo em PNG.

## 🛠️ Tecnologias Utilizadas

- Python 3.10+
- [LangGraph](https://github.com/langchain-ai/langgraph)
- [LangChain Core](https://github.com/langchain-ai/langchain)
- Python-dotenv (Gestão de variáveis de ambiente)

## 📋 Pré-requisitos

1. Clone o repositório.
2. Crie um ambiente virtual e instale as dependências:
   ```bash
   pip install langgraph langchain-core python-dotenv
   ```
3. Configure o arquivo `.env` na raiz do projeto com suas chaves:
   ```env
   GEMINI_API_KEY="SUA_CHAVE_AQUI"
   TAVILY_API_KEY="SUA_CHAVE_AQUI"
   ```

## 🖥️ Como Rodar

Execute o script principal:
```bash
python moderator.py
```

O sistema irá:
1. **Pedir o comentário** no terminal.
2. Analisar o comentário automaticamente.
3. Pesquisar políticas se o comentário for "problemático".
4. **Pausar** para sua intervenção no terminal.

## 📐 Arquitetura do Grafo

Abaixo está o diagrama gerado automaticamente pelo projeto:

![Diagrama do Grafo](grafo_moderador.png)

### Fluxo de Trabalho:
1. **analisador**: Avalia o tom do comentário.
2. **pesquisador** (Condicional): Busca regras se o comentário for sinalizado.
3. **revisor**: Consolida a justificativa e o status.
4. **interrupção (HITL)**: O sistema para e aguarda `[A]provar`, `[M]odificar` ou `[C]ancelar`.
5. **executar_acao_final**: Registra a decisão final no estado.

## 📝 Exemplo de Interação

![Interação no Terminal](terminal.png)

```text
Digite o comentário que deseja moderar: Este curso é uma porcaria!
Iniciando Thread: b4f5...
--- 🤖 AGENTE ANALISADOR EM AÇÃO ---
--- 🔍 AGENTE PESQUISADOR EM AÇÃO ---
--- ⚖️ AGENTE REVISOR EM AÇÃO ---

🛑 O SISTEMA ESTÁ AGUARDANDO SUA APROVAÇÃO!
Sugestão do Revisor: Remover
Justificativa Atual: Uso de linguagem inadequada.

Você deseja [A]provar, [M]odificar a justificativa ou [C]ancelar? (a/m/c): m
Digite a nova justificativa final: Removido por violação da regra X.
Estado atualizado com sucesso! Retomando execução...
--- ✅ AÇÃO FINAL EXECUTADA! ---
```

