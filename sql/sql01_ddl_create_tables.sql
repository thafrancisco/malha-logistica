CREATE DATABASE DB_Logistica_Portfolio;
GO
USE [malha log simulador];
GO

-- 1. Dimensão Centro de Distribuição (Origem)
CREATE TABLE Dim_CD (
    ID_CD INT PRIMARY KEY IDENTITY(1,1),
    Nome_CD VARCHAR(100) NOT NULL,
    CEP_Origem CHAR(8) NOT NULL,
    Cidade VARCHAR(100) NOT NULL,
    UF CHAR(2) NOT NULL,
    Latitude DECIMAL(10, 7) NOT NULL,
    Longitude DECIMAL(10, 7) NOT NULL
);

-- 2. Dimensão Transportadora e Tabela de Frete Base
CREATE TABLE Dim_Transportadora (
    ID_Transportadora INT PRIMARY KEY IDENTITY(1,1),
    Nome_Transportadora VARCHAR(100) NOT NULL,
    Modal VARCHAR(50) NOT NULL, -- Ex: Rodoviário Expresso, Econômico, Same-Day
    Taxa_Fixa_BRL DECIMAL(10, 2) NOT NULL,
    Custo_Por_Km_BRL DECIMAL(10, 2) NOT NULL,
    Velocidade_Media_KmH DECIMAL(5, 2) NOT NULL -- Usada para calcular o SLA esperado
);

-- 3. Dimensão Localidade (Destino enriquecido via API)
CREATE TABLE Dim_Localidade (
    CEP CHAR(8) PRIMARY KEY,
    Logradouro VARCHAR(150),
    Bairro VARCHAR(100),
    Cidade VARCHAR(100) NOT NULL,
    UF CHAR(2) NOT NULL,
    Regiao_Metropolitana VARCHAR(50),
    Latitude DECIMAL(10, 7) NOT NULL,
    Longitude DECIMAL(10, 7) NOT NULL
);

-- 4. Fato Entregas (Histórico + Simulações)
CREATE TABLE Fato_Entregas (
    ID_Entrega INT PRIMARY KEY IDENTITY(1,1),
    Codigo_Pedido VARCHAR(20) NOT NULL,
    Tipo_Registro VARCHAR(20) NOT NULL DEFAULT 'HISTORICO', -- 'HISTORICO' ou 'SIMULACAO'
    Data_Pedido DATETIME NOT NULL,
    ID_CD INT NOT NULL FOREIGN KEY REFERENCES Dim_CD(ID_CD),
    ID_Transportadora INT NOT NULL FOREIGN KEY REFERENCES Dim_Transportadora(ID_Transportadora),
    CEP_Destino CHAR(8) NOT NULL FOREIGN KEY REFERENCES Dim_Localidade(CEP),
    Peso_Kg DECIMAL(8, 2) NOT NULL,
    
    -- Métricas de Roteirização
    Distancia_Reta_Km DECIMAL(10, 2) NOT NULL,      -- Cálculo Haversine
    Distancia_Rota_Km DECIMAL(10, 2) NOT NULL,      -- Distância real via OSRM (ruas/rodovias)
    Tempo_Estimado_Min INT NOT NULL,                -- Tempo de direção via OSRM
    
    -- Métricas Financeiras e de Prazo (SLA)
    Valor_Frete_Calculado DECIMAL(10, 2) NOT NULL,
    Prazo_Prometido_Dias INT NOT NULL,
    Data_Entrega_Real DATETIME NULL,                -- Nulo quando for apenas uma simulação
    Status_SLA VARCHAR(20) NULL                     -- 'No Prazo', 'Em Atraso', 'Simulado'
);
GO