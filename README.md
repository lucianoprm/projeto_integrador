# 📊 Data Science & S&OP: Arquitetura de ERP Corporativo e Previsão de Demanda

Este repositório contém o código-fonte do meu Trabalho de Conclusão de Curso (TCC) em Ciência de Dados. O projeto foca no desenvolvimento de uma arquitetura de dados corporativa de ponta a ponta, simulando o ecossistema de um ERP, para suportar análises de Planejamento de Vendas e Operações (S&OP) e Supply Chain.

## 🏗️ Arquitetura do Projeto

O projeto abandona análises isoladas para focar em um Data Warehouse relacional sistêmico, estruturado nas seguintes frentes:

1. **Engenharia de Dados (Pipeline e Data Warehouse)**
   - Conversão de dados brutos de varejo multicanal (dataset Walmart M5 - https://www.kaggle.com/competitions/m5-forecasting-accuracy/data) em um modelo relacional (Star Schema) via Python e SQLite.
   - Geração e integração de dados sintéticos complexos para simular os módulos de **Supply Chain** (Lista de Materiais/BOM, Fornecedores, Lead Times) e **CRM** (Base de Clientes, Receita).

2. **Modelagem Preditiva (Em Desenvolvimento)**
   - O banco de dados consolidado serve como fundação para três vertentes de Machine Learning:
     - **Previsão de Demanda:** Antecipação de volume de vendas usando dados históricos e feriados.
     - **Risco de Ruptura (Supply Chain):** Identificação de gargalos na cadeia de suprimentos e paradas por falta de matéria-prima.
     - **Churn Prediction:** Probabilidade de perda de clientes devido a falhas de abastecimento.

## 🛠️ Tecnologias Utilizadas

- **Linguagem:** Python 3.12
- **Engenharia de Dados & ETL:** Pandas, NumPy, SQLite3
- **Machine Learning:** Scikit-Learn, XGBoost
- **Visualização & Deploy:** Streamlit, Matplotlib, Seaborn

## 🚀 Como Executar o Projeto Localmente

**1. Clone o repositório e acesse a pasta:**
```bash
git clone [https://github.com/SEU_USUARIO/NOME_DO_REPOSITORIO.git](https://github.com/SEU_USUARIO/NOME_DO_REPOSITORIO.git)
cd NOME_DO_REPOSITORIO
