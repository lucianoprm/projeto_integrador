import subprocess
import sys
import os

def run_command(command, description):
    print(f"\n🚀 Iniciando: {description}...")
    print("-" * 50)
    try:
        # Executa o comando no terminal e mostra o output em tempo real
        subprocess.run(command, check=True, shell=True)
        print(f"✅ {description} concluído com sucesso!")
    except subprocess.CalledProcessError as e:
        print(f"❌ ERRO CRÍTICO em {description}.")
        print(f"Detalhes do erro: {e}")
        sys.exit(1)

def main():
    print("=" * 60)
    print("🤖 S&OP COMMAND CENTER - PIPELINE DE AUTOMAÇÃO (MLOps)")
    print("=" * 60)
    
    # Cria a pasta de modelos se não existir
    os.makedirs('models', exist_ok=True)

    # 1. ETL e Banco de Dados
    run_command("python build_erp_db.py", "Geração do Data Warehouse (ETL)")

    # 2. Orquestração de Notebooks (Rodando em modo 'headless' / sem interface)
    # O jupyter nbconvert permite rodar o notebook pelo terminal e salvar os resultados
    
    notebooks = [
        ("notebooks/03_feature_engineering.ipynb", "Engenharia de Features"),
        ("notebooks/04_model_training.ipynb", "Treinamento: Demanda XGBoost"),
        ("notebooks/05_supply_chain_ruptura.ipynb", "Análise de Ruptura (BOM)"),
        ("notebooks/06_churn_prediction.ipynb", "Treinamento: Churn XGBoost"),
        ("notebooks/07_inventory_optimization.ipynb", "Otimização de Estoque"),
        ("notebooks/08_pricing_strategy.ipynb", "Auditoria de Pricing"),
        ("notebooks/09_sop_tactical_forecast.ipynb", "Previsão S&OP Trimestral")
    ]

    for nb_path, desc in notebooks:
        if os.path.exists(nb_path):
            # Comando mágico para rodar um notebook no terminal silenciosamente
            cmd = f"jupyter nbconvert --to notebook --execute --inplace {nb_path}"
            run_command(cmd, desc)
        else:
            print(f"⚠️ Aviso: Arquivo {nb_path} não encontrado. Pulando etapa.")

    print("=" * 60)
    print("🎉 PIPELINE FINALIZADO! Todos os dados e modelos estão atualizados.")
    print("Para iniciar o painel gerencial, execute: streamlit run src/app.py")
    print("=" * 60)

if __name__ == "__main__":
    main()
