import os
import uuid
from typing import TypedDict, List, Annotated
from dotenv import load_dotenv
from langgraph.graph import StateGraph, END
from langgraph.checkpoint.memory import MemorySaver
from langchain_core.messages import BaseMessage, HumanMessage, AIMessage

# --- GESTÃO DE CHAVES ---
load_dotenv()

# --- REDUCER (ETAPA 3) ---
def reduce_messages(left: list, right: list):
    """Garante que mensagens com o mesmo ID sejam substituídas em vez de apenas anexadas."""
    # Transforma 'right' em lista se for uma única mensagem
    if not isinstance(right, list):
        right = [right]
    
    # Cria uma cópia da lista atual
    new_messages = left.copy()
    
    for m_new in right:
        # Se a mensagem tiver ID, tenta substituir uma existente
        if hasattr(m_new, 'id') and m_new.id:
            for i, m_old in enumerate(new_messages):
                if hasattr(m_old, 'id') and m_old.id == m_new.id:
                    new_messages[i] = m_new
                    break
            else:
                new_messages.append(m_new)
        else:
            new_messages.append(m_new)
            
    return new_messages

# --- ESTADO ---
class AgentState(TypedDict):
    messages: Annotated[List[BaseMessage], reduce_messages]
    comentario_original: str
    status_da_moderacao: str
    justificativa_final: str

# --- AGENTES (NÓS) ---
def agente_analisador(state: AgentState):
    print("--- 🤖 AGENTE ANALISADOR EM AÇÃO ---")
    try:
        # Aqui você chamaria o modelo (ex: Gemini)
        return {"messages": [AIMessage(content="O comentário parece problemático.", id="analise")]}
    except Exception as e:
        print(f"Erro no analisador: {e}")
        return {"messages": [AIMessage(content=f"Erro na análise: {e}", id="analise")]}

def agente_pesquisador(state: AgentState):
    print("--- 🔍 AGENTE PESQUISADOR EM AÇÃO ---")
    try:
        # Aqui você chamaria a ferramenta de busca (ex: Tavily)
        return {"messages": [AIMessage(content="Regra encontrada: Proibido ofensas.", id="pesquisa")]}
    except Exception as e:
        print(f"Erro na pesquisa de políticas: {e}")
        # Retorna uma mensagem amigável para não travar o fluxo
        return {"messages": [AIMessage(content="Não foi possível recuperar políticas no momento.", id="pesquisa")]}

def agente_revisor(state: AgentState):
    print("--- ⚖️ AGENTE REVISOR EM AÇÃO ---")
    try:
        # Validação defensiva dos dados anteriores
        justificativa = "Uso de linguagem inadequada."
        return {
            "status_da_moderacao": "Remover", 
            "justificativa_final": justificativa,
            "messages": [AIMessage(content=justificativa, id="revisao")]
        }
    except Exception as e:
        return {
            "status_da_moderacao": "Erro",
            "justificativa_final": f"Erro interno na revisão: {e}",
            "messages": [AIMessage(content="Ocorreu um erro ao processar a revisão.", id="revisao")]
        }

def executar_acao_final(state: AgentState):
    print("--- ✅ AÇÃO FINAL EXECUTADA! ---")
    # Log final para auditoria
    return state

# --- LÓGICA CONDICIONAL ---
def deve_pesquisar(state: AgentState):
    try:
        # Pega o conteúdo da última mensagem de análise de forma segura
        messages = state.get("messages", [])
        if not messages:
            return "finalizar"
            
        ultima_msg = messages[-1].content.lower()
        if "problemático" in ultima_msg:
            return "pesquisar"
    except Exception as e:
        print(f"Erro na lógica condicional: {e}")
    return "finalizar"

# --- CONSTRUÇÃO DO GRAFO ---
workflow = StateGraph(AgentState)
workflow.add_node("analisador", agente_analisador)
workflow.add_node("pesquisador", agente_pesquisador)
workflow.add_node("revisor", agente_revisor)
workflow.add_node("executar_acao_final", executar_acao_final)

workflow.set_entry_point("analisador")
workflow.add_conditional_edges("analisador", deve_pesquisar, {"pesquisar": "pesquisador", "finalizar": END})
workflow.add_edge("pesquisador", "revisor")
workflow.add_edge("revisor", "executar_acao_final")
workflow.add_edge("executar_acao_final", END)

# PERSISTÊNCIA (Checkpoint)
memory = MemorySaver()

# COMPILAÇÃO COM INTERRUPÇÃO
graph = workflow.compile(checkpointer=memory, interrupt_before=["executar_acao_final"])

# --- VISUALIZAÇÃO DO GRAFO ---
try:
    graph.get_graph().draw_mermaid_png(output_file_path="grafo_moderador.png")
    print("--- 📊 GRAFO GERADO: grafo_moderador.png ---")
except Exception as e:
    print(f"Não foi possível gerar a imagem do grafo: {e}")

# --- EXECUÇÃO COM HUMAN-IN-THE-LOOP ---
if __name__ == "__main__":
    # IDs de Thread Dinâmicos
    thread_id = str(uuid.uuid4())
    thread_config = {"configurable": {"thread_id": thread_id}}
    
    # Solicita o comentário inicial dinamicamente
    comentario = input("Digite o comentário que deseja moderar: ").strip()
    if not comentario:
        print("Comentário vázio. Encerrando.")
        exit()

    initial_state = {
        "comentario_original": comentario,
        "messages": [HumanMessage(content=comentario)]
    }
    
    # Inicia a execução
    print(f"\nIniciando Thread: {thread_id}")
    for event in graph.stream(initial_state, thread_config):
        print(event)

    # Verifica se parou no ponto de interrupção (SNAPSHOT)
    snapshot = graph.get_state(thread_config)
    if snapshot.next:
        print("\n🛑 O SISTEMA ESTÁ AGUARDANDO SUA APROVAÇÃO!")
        print(f"Sugestão do Revisor: {snapshot.values.get('status_da_moderacao')}")
        print(f"Justificativa Atual: {snapshot.values.get('justificativa_final')}")
        
        escolha = input("\nVocê deseja [A]provar, [M]odificar a justificativa ou [C]ancelar? (a/m/c): ").strip().lower()
        
        if escolha == "a":
            print("Aprovado! Retomando execução...")
            for event in graph.stream(None, thread_config):
                print(event)
        elif escolha == "m":
            nova_justificativa = input("Digite a nova justificativa final: ").strip()
            # ETAPA 3: Injetando a nova informação (AIMessage com o mesmo ID para substituir)
            intervencao = AIMessage(content=nova_justificativa, id="revisao")
            
            # Atualiza o estado do grafo com a nova mensagem e o campo de texto
            graph.update_state(thread_config, {
                "justificativa_final": nova_justificativa,
                "messages": [intervencao]
            })
            
            print("Estado atualizado com sucesso! Retomando execução...")
            for event in graph.stream(None, thread_config):
                print(event)
        elif escolha == "c":
            print("Execução cancelada pelo moderador.")
        else:
            print("Opção inválida. Execução interrompida.")