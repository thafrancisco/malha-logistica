# Simulador de Roteirização Logística e Análise de Fretes (End-to-End BI)

Solução completa de **Business Intelligence e Engenharia de Dados** desenvolvida para substituir cotações manuais de transporte e análises estáticas por um ecossistema híbrido que une **auditoria histórica de entregas (OTD e custos)**, **diagnóstico de malha e rotas** e **simulação dinâmica de fretes em tempo real** com geocodificação por CEP.

---

## 1. Problema de Negócio e Solução

Operações de distribuição urbana e metropolitana frequentemente sofrem com dois gargalos: falta de visibilidade sobre o trade-off entre **custo por quilômetro vs. cumprimento de prazo (OTD)** e dificuldade para simular rapidamente o impacto de peso, reajustes tarifários e desvio de malha viária antes de despachar um pedido.

Para resolver esse cenário, foi construído um fluxo ponta a ponta que:
1. **Consolida o histórico operacional** de 350 embarques a partir do CD Cajamar (SP) para diferentes municípios e modais.
2. **Automatiza a geocodificação e o cálculo de rotas** via Python + API de CEP/coordenadas, medindo distância em linha reta (Haversine), distância real viária e **Índice de Sinuosidade**.
3. **Entrega um painel executivo em 3 visões no Power BI (PBIP)** em *Light Mode* ergonômico, combinando visuais customizados em **Deneb (Vega-Lite)**, mapas em nível de logradouro (**Azure Maps**) e parâmetros *What-If*.

---

## 2. Arquitetura e Tecnologias Utilizadas

```text
[Scripts Python: ETL & Geocodificação] ──► [SQL Server: Modelagem & View Analítica] ──► [Power BI (PBIP): TMDL + DAX + Deneb + Azure Maps]
```

* **Banco de Dados (`sql/`):** SQL Server com modelagem dimensional (`Dim_Localidade`, fato de entregas e a view consolidada `vw_Analise_Entregas_BI` segmentando registros `HISTORICO` e `SIMULACAO`).
* **Automação e Engenharia (`python/`):**
  * `gerar_base_historica.py`: geração estruturada da base histórica de entregas e métricas de SLA.
  * `simulador_cep.py`: consulta de CEP, cálculo de distância Haversine, estimativa de sinuosidade urbana e gravação automática de cenários simulados no banco.
* **Modelagem Semântica e Visualização (`bi/`):**
  * **Power BI Project (PBIP / TMDL):** versionamento em código aberto das medidas DAX (`Medidas.tmdl`), tabelas e layout do relatório (`dash malha log.Report`).
  * **Deneb (Vega-Lite v5):** gráficos customizados com gradientes, pílulas dinâmicas de destaque de menor custo, anel de SLA centralizado e *cross-filtering* nativo.
  * **Azure Maps:** plotagem precisa de coordenadas geográficas em nível de rua/avenida.

---

## 3. Estrutura do Dashboard

### Página 1 — Visão Geral (Histórico Operacional)
Monitoramento dos KPIs consolidados da operação, curva de frete médio por município e indicador de nível de serviço (OTD) com filtragem cruzada interativa.

![Visão Geral Histórica](docs/images/visao-geral-historico.png)

### Página 2 — Análise de Rotas e Custos
Diagnóstico detalhado da malha logística, comparando eficiência viária, sinuosidade dos trechos, dispersão de custos por quilômetro e desempenho por transportadora e modal.

![Análise de Rotas e Custos](docs/images/rotas-custos.png)

### Página 3 — Simulador de Roteirização e Frete (Cenários What-If)
Simulação em tempo real a partir de qualquer CEP de destino, permitindo ajustar peso da carga (kg) e variação tarifária (%), visualizar o traçado urbano no Azure Maps e identificar automaticamente a transportadora de menor custo e a economia gerada frente ao modal expresso.

![Simulador de Roteirização](docs/images/simulador-roteirizacao.png)

---

## 4. Principais Achados Analíticos

A análise exploratória dos **350 embarques históricos** e das simulações de rota revelou padrões relevantes para a gestão de transportes:

* **Nível de Serviço (OTD Global):** **85,7%** das entregas foram realizadas dentro do prazo prometido, enquanto **14,3%** apresentaram atrasos concentrados em faixas de maior densidade urbana e janelas curtas.
* **Eficiência de Custo:** O frete médio histórico da operação situou-se em **R$ 114,48**, com custo médio de **R$ 2,08 por km rodado**.
* **Fricção Urbana (Índice de Sinuosidade):** Rotas na Região Metropolitana de São Paulo apresentam fator médio de desvio viário em torno de **1,32x** em relação à distância em linha reta (Haversine), evidenciando o impacto do traçado urbano no tempo de trânsito e na precificação.
* **Estudo de Caso (Simulação CD Cajamar → Av. Paulista, CEP `01310-100`):**
  * Para uma carga de **5,0 kg** percorrendo **42,20 km** (32,06 km em linha reta, tempo estimado de 41 min), o modal **Econômico (`Rodoviário Nacional`)** apresentou custo de **R$ 58,43**, contra **R$ 77,08** do *Same-Day* (`TransRápido Urbano`) e **R$ 92,57** do *Expresso* (`LogFast Express`).
  * **Impacto Financeiro:** A seleção orientada pelo simulador gera uma **economia imediata de R$ 34,14 por envio (-36,9% de redução de custo)** frente ao modal expresso, mantendo o mesmo prazo de entrega de **1 dia útil** dentro da Grande São Paulo.

---

## 5. Recomendações Estratégicas para a Operação

1. **Regra Automática de Roteirização por Raio Urbano (Quick Win):** Configurar o TMS/ERP para bloquear contratações no modal *Expresso* em entregas de até **50 km** na Região Metropolitana onde o SLA do modal *Econômico* já atende em D+1 — capturando até **36,9% de economia direta** sem perda de nível de serviço.
2. **Revisão de Tabela por Fator de Sinuosidade:** Incorporar o **Índice de Sinuosidade** na negociação de tabelas de frete fracionado, diferenciando rotas rodoviárias diretas (sinuosidade `< 1,20x`) de zonas de alta capilaridade e restrição de circulação (`> 1,35x`).
3. **Plano de Ação nos 14,3% de Atrasos:** Auditar os embarques fora do prazo por transportadora e faixa de CEP para recalibrar prazos prometidos no checkout ou redistribuir volume para parceiros com OTD superior a 92%.

---

## 6. Como Executar Localmente

1. **Banco de Dados:** Execute os scripts da pasta `sql/` no SQL Server para criar o banco `malha log simulador`, as tabelas dimensionais e a view `vw_Analise_Entregas_BI`.
2. **Ambiente Python:**
   ```bash
   pip install pyodbc requests pandas
   python python/gerar_base_historica.py
   python python/simulador_cep.py
   ```
3. **Power BI:** Abra o arquivo `bi/dash malha log.pbip` no **Power BI Desktop** (com suporte a PBIP/TMDL habilitado) e clique em **Atualizar**.

---

## 7. Estrutura do Repositório

```text
malha-logistica/
├── bi/
│   ├── dash malha log.pbip              # Arquivo principal do Power BI Project
│   ├── dash malha log.Report/           # Definição JSON das páginas, tema e visuais Deneb (PBIR)
│   └── dash malha log.SemanticModel/    # Modelo tabular e medidas DAX em TMDL
├── docs/
│   └── images/                          # Capturas de tela das 3 páginas do dashboard
├── python/
│   ├── gerar_base_historica.py          # Carga inicial dos 350 registros históricos
│   └── simulador_cep.py                 # Simulador interativo de rotas e fretes via CEP
├── sql/                                 # Scripts DDL de criação das tabelas e view analítica
├── .gitignore
└── README.md
```
