import streamlit as st
import pandas as pd
import sqlite3
import matplotlib.pyplot as plt
import seaborn as sns
import os

# ==========================================
# 1. CONFIGURAÇÃO DA PÁGINA
# ==========================================
st.set_page_config(
    page_title="S&OP Command Center",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Configuração global de estilo para os gráficos
sns.set_theme(style="whitegrid")
plt.rcParams['figure.figsize'] = (10, 4)

# ==========================================
# 2. CONEXÃO COM O DATA WAREHOUSE
# ==========================================
# Como o app.py está na pasta src/, voltamos um nível (../) para achar a pasta data/
DB_PATH = os.path.join(os.path.dirname(__file__), '../data/erp_corporativo/erp_database.db')

@st.cache_data(ttl=3600) # Cache de 1 hora para otimizar performance
def load_data(query):
    try:
        conn = sqlite3.connect(DB_PATH)
        df = pd.read_sql_query(query, conn)
        conn.close()
        return df
    except Exception as e:
        st.error(f"Erro ao conectar ao Banco de Dados: {e}")
        return pd.DataFrame()

# ==========================================
# 3. INTERFACE LATERAL (SIDEBAR)
# ==========================================
with st.sidebar:
    st.image("https://cdn-icons-png.flaticon.com/512/3256/3256038.png", width=80)
    st.title("Command Center")
    st.markdown("### Módulo Executivo S&OP")
    st.markdown("---")
    st.info("**Arquitetura Ativa:**\n\n✅ 3 Anos de Histórico\n\n✅ Modelos XGBoost\n\n✅ Rolling Forecast 90 Dias")
    
    st.markdown("---")
    if st.button("🔄 Atualizar Dados"):
        st.cache_data.clear()
        st.success("Dados atualizados com sucesso!")

# ==========================================
# 4. CORPO PRINCIPAL E ABAS
# ==========================================
st.title("📊 Painel de Inteligência e S&OP Corporativo")
st.markdown("Acompanhamento tático de Demanda, Risco de Ruptura e Gestão de Receita (Pricing).")

tab1, tab2, tab3, tab4, tab5 = st.tabs([
    "🗓️ S&OP (Matéria-Prima)", 
    "📦 Comercial (SKUs & Estoque)", 
    "⚠️ Risco Supply", 
    "💰 Pricing", 
    "👥 CRM & Simulador"
])

# ------------------------------------------
# ABA 1: S&OP TÁTICO E DEMANDA
# ------------------------------------------
with tab1:
    st.header("Planejamento de Demanda Trimestral")
    
    df_sop = load_data("SELECT * FROM fato_planejamento_sop_trimestral")
    
    if not df_sop.empty:
        col1, col2, col3 = st.columns(3)
        
        skus_criticos = len(df_sop[df_sop['status_alerta'] == 'CRÍTICO (Atraso + Falha)'])
        total_mp_kg = df_sop['necessidade_mp_kg'].sum()
        volume_total_skus = df_sop['previsao_trimestre_unidades'].sum()
        
        col1.metric("SKUs em Alerta CRÍTICO", skus_criticos, delta="- Risco de Ruptura", delta_color="inverse")
        col2.metric("Previsão de Vendas (Unidades)", f"{volume_total_skus:,.0f}")
        col3.metric("Necessidade de Matéria-Prima (Kg)", f"{total_mp_kg:,.0f}")
        
        st.markdown("---")
        st.subheader("Matriz de Criticidade de Abastecimento")
        
        # Gráfico Streamlit Nativo
        fig, ax = plt.subplots(figsize=(12, 5))
        sns.scatterplot(
            data=df_sop, 
            x='lead_time_acordado_dias', 
            y='taxa_confiabilidade_pct', 
            hue='status_alerta',
            size='necessidade_mp_kg',
            sizes=(20, 400),
            palette={'CRÍTICO (Atraso + Falha)': 'red', 'Atenção (Baixa Confiabilidade)': 'orange', 'Atenção (Alto Lead Time)': 'gold', 'Normal': 'green'},
            ax=ax
        )
        ax.axvline(x=45, color='gray', linestyle='--')
        ax.axhline(y=0.85, color='gray', linestyle='--')
        ax.set_xlabel('Lead Time do Fornecedor (Dias)')
        ax.set_ylabel('Taxa de Confiabilidade (%)')
        ax.legend(bbox_to_anchor=(1.05, 1), loc='upper left')
        st.pyplot(fig)
        
        st.markdown("### 📋 Tabela de Compras Recomendada (Top 10 Volume)")
        st.dataframe(
            df_sop.sort_values('necessidade_mp_kg', ascending=False).head(10)[
                ['item_id', 'materia_prima_id', 'nome_fornecedor', 'previsao_trimestre_unidades', 'necessidade_mp_kg', 'status_alerta']
            ],
            use_container_width=True
        )

# ------------------------------------------
# ABA 2: VISÃO COMERCIAL E ESTOQUE DE PRODUTO ACABADO (SKU)
# ------------------------------------------
import numpy as np

with tab2:
    st.header("Gestão de SKUs e Ações Comerciais (Trade Marketing)")
    st.markdown("Equilíbrio entre a Demanda Prevista (90 Dias) e o Estoque de Produto Acabado disponível.")
    
    # Carregamos a previsão trimestral que já temos
    df_comercial = load_data("SELECT item_id, previsao_trimestre_unidades FROM fato_planejamento_sop_trimestral")
    
    if not df_comercial.empty:
        # Como não temos um módulo WMS de armazém, vamos simular o estoque atual de forma determinística
        np.random.seed(42)
        # O estoque atual varia entre estar quase zerado e ter até o dobro da necessidade do trimestre
        df_comercial['estoque_atual_acabado'] = df_comercial['previsao_trimestre_unidades'] * np.random.uniform(0.1, 2.0, len(df_comercial))
        df_comercial['estoque_atual_acabado'] = np.ceil(df_comercial['estoque_atual_acabado']).astype(int)
        
        # Métrica Chave de S&OP: Cobertura de Estoque (Quantos dias o estoque dura?)
        # Fórmula: (Estoque / Previsão 90 dias) * 90
        df_comercial['cobertura_dias'] = (df_comercial['estoque_atual_acabado'] / df_comercial['previsao_trimestre_unidades']) * 90
        
        # Regras de Negócio do Comercial
        df_comercial['acao_comercial'] = 'Estoque Saudável'
        df_comercial.loc[df_comercial['cobertura_dias'] > 120, 'acao_comercial'] = '🔥 Excesso (Promocionar)'
        df_comercial.loc[df_comercial['cobertura_dias'] < 30, 'acao_comercial'] = '🚨 Risco Falta (Acelerar Produção)'
        
        # Métricas de Cabeçalho
        skus_excesso = len(df_comercial[df_comercial['acao_comercial'] == '🔥 Excesso (Promocionar)'])
        skus_falta = len(df_comercial[df_comercial['acao_comercial'] == '🚨 Risco Falta (Acelerar Produção)'])
        
        col1, col2, col3 = st.columns(3)
        col1.metric("SKUs em Excesso (Capital Parado)", skus_excesso, delta="Gatilho de Promoção", delta_color="off")
        col2.metric("SKUs em Risco de Falta", skus_falta, delta="Risco de Ruptura", delta_color="inverse")
        col3.metric("Saúde do Portfólio", f"{(len(df_comercial) - skus_excesso - skus_falta) / len(df_comercial):.1%}", "No Alvo")
        
        st.markdown("---")
        
        # Gráfico: Quadrante Comercial (Previsão vs Estoque)
        st.subheader("Matriz de Balanceamento (Previsão vs Armazém)")
        fig_com, ax_com = plt.subplots(figsize=(12, 5))
        sns.scatterplot(
            data=df_comercial, 
            x='previsao_trimestre_unidades', 
            y='estoque_atual_acabado', 
            hue='acao_comercial',
            palette={'Estoque Saudável': 'green', '🔥 Excesso (Promocionar)': 'red', '🚨 Risco Falta (Acelerar Produção)': 'orange'},
            alpha=0.7,
            ax=ax_com
        )
        
        # Linha de equilíbrio ideal (Estoque = Previsão)
        max_val = max(df_comercial['previsao_trimestre_unidades'].max(), df_comercial['estoque_atual_acabado'].max())
        ax_com.plot([0, max_val], [0, max_val], color='gray', linestyle='--', label='Ponto de Equilíbrio (1:1)')
        
        ax_com.set_xlabel('Demanda Prevista - Próximos 90 Dias (Unidades)')
        ax_com.set_ylabel('Estoque Atual no Armazém (Unidades)')
        ax_com.legend()
        st.pyplot(fig_com)
        
        st.markdown("### 🎯 Painel de Ações Trade Marketing")
        # Mostrando primeiro os itens que precisam de promoção urgente (muito estoque, pouca venda)
        st.dataframe(
            df_comercial.sort_values('cobertura_dias', ascending=False)[
                ['item_id', 'previsao_trimestre_unidades', 'estoque_atual_acabado', 'cobertura_dias', 'acao_comercial']
            ].style.format({'cobertura_dias': '{:.0f} dias'}),
            use_container_width=True
        )


# ------------------------------------------
# ABA 3: RISCO E SUPPY CHAIN (TRADE-OFF)
# ------------------------------------------
with tab3:
    st.header("Trade-off Financeiro: Custo de Estoque vs Prevenção de Churn")
    
    df_opt = load_data("SELECT * FROM fato_recomendacao_compras")
    
    if not df_opt.empty:
        # Agregando para visão executiva
        df_visao = df_opt.groupby('item_id').agg(
            capital_congelado_rs=('capital_congelado_rs', 'sum'),
            receita_em_risco_rs=('receita_em_risco_rs', 'max')
        ).reset_index()
        df_visao['lucro_preservado_liquido'] = df_visao['receita_em_risco_rs'] - df_visao['capital_congelado_rs']
        
        prejuizo_evitado = df_visao[df_visao['lucro_preservado_liquido'] > 0]['lucro_preservado_liquido'].sum()
        desperdicio_evitado = df_visao[df_visao['lucro_preservado_liquido'] < 0]['lucro_preservado_liquido'].sum() * -1
        
        col1, col2 = st.columns(2)
        col1.metric("Desperdício Evitado (Não fazer estoque extra)", f"R$ {desperdicio_evitado:,.2f}", help="Capital poupado ao não inflar compras desnecessariamente.")
        col2.metric("Oportunidades com ROI Positivo", f"R$ {prejuizo_evitado:,.2f}", help="Receita salva caso a compra seja inflada para os SKUs corretos.")
        
        st.markdown("---")
        st.subheader("ROI do Estoque de Segurança por SKU")
        
        top_skus = df_visao.sort_values('lucro_preservado_liquido', ascending=True).head(15) # Pegando os piores para ilustrar o risco
        
        fig2, ax2 = plt.subplots(figsize=(10, 5))
        sns.barplot(data=top_skus, x='lucro_preservado_liquido', y='item_id', hue='item_id', palette='coolwarm', legend=False, ax=ax2)
        ax2.set_xlabel('Lucro Líquido Preservado (R$) - Negativo = Prejuízo ao Estocar')
        ax2.set_ylabel('SKU')
        st.pyplot(fig2)

# ------------------------------------------
# ABA 4: PRICING E MARGEM BRUTA
# ------------------------------------------
with tab4:
    st.header("Auditoria de Pricing e Recuperação de Margem")
    
    df_pricing = load_data("SELECT * FROM fato_recomendacao_pricing")
    
    if not df_pricing.empty:
        dinheiro_na_mesa = df_pricing['lucro_perdido_historico_rs'].sum()
        skus_sangramento = len(df_pricing)
        
        col1, col2 = st.columns(2)
        col1.metric("SKUs Abaixo de 20% de Margem", skus_sangramento)
        col2.metric("Lucro Deixado na Mesa (Histórico)", f"R$ {dinheiro_na_mesa:,.2f}", delta="- Defasagem de Preço", delta_color="inverse")
        
        st.markdown("---")
        
        fig3, ax3 = plt.subplots(figsize=(12, 5))
        top_ofensores = df_pricing.head(15)
        
        # Preparando dados para gráfico de barras agrupadas no Matplotlib
        import numpy as np
        x = np.arange(len(top_ofensores))
        width = 0.35
        
        ax3.bar(x - width/2, top_ofensores['preco_medio_venda'], width, label='Preço Atual Praticado', color='#e74c3c')
        ax3.bar(x + width/2, top_ofensores['preco_sugerido_20pct'], width, label='Preço Alvo (Margem 20%)', color='#27ae60')
        
        ax3.set_ylabel('Valor (R$)')
        ax3.set_title('Correção de Pricing: Atual vs Sugerido (Top 15 Ofensores)')
        ax3.set_xticks(x)
        ax3.set_xticklabels(top_ofensores['item_id'], rotation=45, ha='right')
        ax3.legend()
        st.pyplot(fig3)
        
        st.markdown("### 🎯 Plano de Ação Comercial")
        st.dataframe(
            df_pricing[['item_id', 'margem_bruta_atual', 'preco_medio_venda', 'preco_sugerido_20pct', 'aumento_necessario_rs', 'lucro_perdido_historico_rs']].head(20).style.format({
                'margem_bruta_atual': '{:.2%}',
                'preco_medio_venda': 'R$ {:.2f}',
                'preco_sugerido_20pct': 'R$ {:.2f}',
                'aumento_necessario_rs': 'R$ {:.2f}',
                'lucro_perdido_historico_rs': 'R$ {:.2f}'
            }),
            use_container_width=True
        )
# ------------------------------------------
# ABA 5: CRM & SIMULADOR DE CHURN (INTERATIVIDADE ML)
# ------------------------------------------
import joblib

with tab5:
    st.header("Inteligência de CRM e Risco de Evasão")
    st.markdown("Identificação de clientes em risco e simulação de cenários logísticos.")
    
    col1, col2 = st.columns([1, 2])
    
    with col1:
        st.subheader("Simulador de Retenção (What-If)")
        st.info("Mude as variáveis logísticas para ver como a Inteligência Artificial recalcula a probabilidade de perder o cliente.")
        
        # Inputs interativos para o usuário testar o modelo
        sim_recencia = st.slider("Recência (Dias desde a última compra)", 0, 365, 45)
        sim_frequencia = st.slider("Frequência (Total de compras)", 1, 50, 10)
        sim_ticket = st.number_input("Ticket Médio (R$)", value=150.0)
        sim_exposicao = st.slider("Exposição a Falhas Logísticas (%)", 0.0, 100.0, 25.0) / 100
        sim_b2b = st.selectbox("Tipo de Cliente", ["B2C (Consumidor)", "B2B (Empresa)"])
        is_b2b = 1 if sim_b2b == "B2B (Empresa)" else 0
        
# Montando o array para o modelo prever ao vivo
        if st.button("🚀 Simular Probabilidade de Churn"):
            try:
                # Resolve o caminho absoluto baseado na localização do app.py
                BASE_DIR = os.path.dirname(__file__)
                model_path = os.path.join(BASE_DIR, '../models/modelo_churn_xgb.pkl')
                features_path = os.path.join(BASE_DIR, '../models/features_churn.pkl')
                
                # Carrega o modelo com o caminho absoluto seguro
                modelo_churn = joblib.load(model_path)
                features_churn = joblib.load(features_path)
                
                # Cria um dataframe com os dados do simulador
                input_data = pd.DataFrame([[sim_recencia, sim_frequencia, sim_ticket * sim_frequencia, sim_ticket, sim_exposicao, is_b2b]], columns=features_churn)
                
                # Inferência ao vivo
                prob_churn = modelo_churn.predict_proba(input_data)[0][1]
                
                if prob_churn > 0.5:
                    st.error(f"🚨 Risco ALTO de Churn: {prob_churn:.1%}")
                else:
                    st.success(f"✅ Risco CONTROLADO de Churn: {prob_churn:.1%}")
                    
            except FileNotFoundError:
                st.warning(f"⚠️ Arquivo não encontrado no caminho: {model_path}")
            except Exception as e:
                st.error(f"Erro na simulação: {e}")

    with col2:
        st.subheader("Mapa de Calor: Onde mora o perigo?")
        st.markdown("Historicamente, quais perfis de clientes são mais sensíveis à falta de produtos?")
        
        df_rfm = load_data("""
            SELECT 
                c.tipo_cliente,
                COUNT(DISTINCT v.cliente_id) as qtd_clientes,
                AVG(COALESCE(r.risco_maximo_falha_pct, 0)) as exposicao_media
            FROM fato_vendas v
            JOIN dim_clientes c ON v.cliente_id = c.cliente_id
            LEFT JOIN fato_risco_ruptura_sku r ON v.item_id = r.item_id
            GROUP BY c.tipo_cliente
        """)
        
        if not df_rfm.empty:
            fig4, ax4 = plt.subplots(figsize=(8, 4))
            sns.barplot(data=df_rfm, x='tipo_cliente', y='exposicao_media', hue='tipo_cliente', palette='viridis', legend=False, ax=ax4)
            ax4.set_title("Exposição a Falhas Logísticas por Perfil")
            ax4.set_ylabel("Exposição Média (%)")
            ax4.set_xlabel("")
            st.pyplot(fig4)