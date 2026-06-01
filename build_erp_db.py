import pandas as pd
import numpy as np
import sqlite3
import os

print("🚀 Iniciando a construção do Data Warehouse (ERP Corporativo)...")

# ==========================================
# 1. Configurações e Caminhos
# ==========================================
# Diretório onde os arquivos do Kaggle M5 devem estar
data_dir = 'data/erp_corporativo'
os.makedirs(data_dir, exist_ok=True)
db_path = os.path.join(data_dir, 'erp_database.db')

# Conecta ao SQLite (se não existir, ele cria)
conn = sqlite3.connect(db_path)

# ==========================================
# 2. Processamento dos Dados do Kaggle (Walmart M5)
# ==========================================
print("📦 Lendo e transformando dados de vendas do Kaggle (M5)...")
try:
    # Lendo apenas uma amostra inicial para não sobrecarregar a memória RAM local
    # No M5, as colunas de d_1 até d_1913 representam os dias. 
    # Vamos focar apenas nas colunas de classificação e nos últimos 3 anos (d_819 a d_1913)
    colunas_base = ['id', 'item_id', 'dept_id', 'cat_id', 'store_id', 'state_id']
    dias_analise = [f'd_{i}' for i in range(819, 1914)]
    
    df_sales_raw = pd.read_csv(f'{data_dir}/sales_train_validation.csv', 
                               usecols=colunas_base + dias_analise, 
                               nrows=5000) # Limitando a 5000 itens para o protótipo inicial

    # Transformando de Largo (Wide) para Longo (Long/Transacional)
    df_sales = pd.melt(df_sales_raw, 
                       id_vars=colunas_base, 
                       var_name='dia_id', 
                       value_name='quantidade_vendida')
    
    # Remove dias sem vendas para limpar o banco
    df_sales = df_sales[df_sales['quantidade_vendida'] > 0].copy()

    # Lendo a tabela de Calendário para pegar as datas reais
    df_calendar = pd.read_csv(f'{data_dir}/calendar.csv', usecols=['d', 'date', 'event_name_1'])
    
    # Cruzando Vendas com Calendário
    df_sales = df_sales.merge(df_calendar, left_on='dia_id', right_on='d', how='left')
    df_sales.drop(columns=['d', 'dia_id'], inplace=True)

except FileNotFoundError:
    print("❌ ERRO: Arquivos do M5 não encontrados.")
    print("Certifique-se de que 'sales_train_validation.csv' e 'calendar.csv' estão na pasta 'data/erp_corporativo/'.")
    exit()

# ==========================================
# 3. Geração de Dados Sintéticos (Supply Chain)
# ==========================================
print("🏭 Gerando arquitetura de Supply Chain (Fornecedores e BOM)...")

itens_unicos = df_sales['item_id'].unique()

# 3.1 Tabela de Fornecedores de Matéria-Prima
df_fornecedores = pd.DataFrame({
    'fornecedor_id': [f'Forn_{str(i).zfill(3)}' for i in range(1, 21)], # 20 fornecedores fictícios
    'nome_fornecedor': [f'Indústria Parceira {i} LTDA' for i in range(1, 21)],
    'pais_origem': np.random.choice(['Brasil', 'China', 'EUA', 'México'], 20),
    'lead_time_acordado_dias': np.random.randint(15, 60, 20),
    'taxa_confiabilidade_pct': np.random.uniform(0.75, 0.99, 20) # De 75% a 99% de chance de entregar no prazo
})

# 3.2 Tabela de Matérias-Primas e Bill of Materials (BOM)
# Cada produto do Walmart precisará de 1 a 3 matérias-primas fictícias
lista_bom = []
materias_primas_unicas = set()

for item in itens_unicos:
    qtd_mps = np.random.randint(1, 4)
    for _ in range(qtd_mps):
        mp_id = f'MP_{np.random.randint(100, 999)}'
        materias_primas_unicas.add(mp_id)
        lista_bom.append({
            'item_id': item,
            'materia_prima_id': mp_id,
            'quantidade_necessaria_kg': round(np.random.uniform(0.1, 2.5), 2)
        })

df_bom = pd.DataFrame(lista_bom)

# 3.3 Associação Matéria-Prima com Fornecedor
df_mp = pd.DataFrame({
    'materia_prima_id': list(materias_primas_unicas),
    'fornecedor_id': np.random.choice(df_fornecedores['fornecedor_id'], len(materias_primas_unicas)),
    'custo_unitario_kg': np.round(np.random.uniform(5.0, 150.0), 2)
})

# ==========================================
# 4. Geração de Dados Sintéticos (CRM e Receita)
# ==========================================
print("👥 Gerando arquitetura de CRM (Clientes e Transações)...")

# Simulando 10.000 clientes
df_clientes = pd.DataFrame({
    'cliente_id': [f'CLI_{str(i).zfill(5)}' for i in range(1, 10001)],
    'tipo_cliente': np.random.choice(['B2C', 'B2B'], 10000, p=[0.85, 0.15]),
    'data_cadastro': pd.to_datetime('2025-01-01') - pd.to_timedelta(np.random.randint(0, 365, 10000), unit='D')
})

# Atribuindo compras a clientes de forma aleatória
df_sales['cliente_id'] = np.random.choice(df_clientes['cliente_id'], len(df_sales))

# --- CORREÇÃO DE PRICING ---
# Criando um dicionário/tabela de preços fixos únicos para cada SKU (entre R$ 10 e R$ 300)
np.random.seed(42) # Mantém a reprodutibilidade
precos_por_item = pd.DataFrame({
    'item_id': df_sales['item_id'].unique(),
    'preco_base_unitario': np.random.uniform(10.0, 300.0, len(df_sales['item_id'].unique()))
})

# Cruzando o preço fixo com a tabela de vendas
df_sales = df_sales.merge(precos_por_item, on='item_id', how='left')

# Calculando a receita real (Volume x Preço do Item específico)
df_sales['receita_bruta'] = df_sales['quantidade_vendida'] * df_sales['preco_base_unitario']

# Limpando a coluna auxiliar para não sujar o banco
df_sales.drop(columns=['preco_base_unitario'], inplace=True)

# ==========================================
# 5. Carga no SQLite (Data Warehouse)
# ==========================================
print("💾 Inserindo dados no Banco de Dados SQLite...")

# Salvando as tabelas
df_calendar.to_sql('dim_calendario', conn, if_exists='replace', index=False)
df_fornecedores.to_sql('dim_fornecedores', conn, if_exists='replace', index=False)
df_mp.to_sql('dim_materias_primas', conn, if_exists='replace', index=False)
df_bom.to_sql('fato_bill_of_materials', conn, if_exists='replace', index=False)
df_clientes.to_sql('dim_clientes', conn, if_exists='replace', index=False)
df_sales.to_sql('fato_vendas', conn, if_exists='replace', index=False)

conn.close()
print("✅ Arquitetura de dados finalizada com sucesso! O arquivo 'erp_database.db' está pronto para análise.")
