USE [malha log simulador]
GO

/****** Object:  View [dbo].[vw_Analise_Entregas_BI]    Script Date: 14/12/2026 18:49:40 ******/
SET ANSI_NULLS ON
GO

SET QUOTED_IDENTIFIER ON
GO


CREATE   VIEW [dbo].[vw_Analise_Entregas_BI] AS
SELECT 
    f.ID_Entrega,
    f.Codigo_Pedido,
    f.Tipo_Registro,
    CAST(f.Data_Pedido AS DATE) AS Data_Pedido,
    cd.Nome_CD,
    cd.Latitude AS Lat_Origem,
    cd.Longitude AS Lon_Origem,
    t.Nome_Transportadora,
    t.Modal,
    l.CEP AS CEP_Destino,
    l.Bairro,
    l.Cidade AS Cidade_Destino,
    l.UF AS UF_Destino,
    l.Regiao_Metropolitana,
    l.Latitude AS Lat_Destino,
    l.Longitude AS Lon_Destino,
    f.Peso_Kg,
    f.Distancia_Reta_Km,
    f.Distancia_Rota_Km,
    CAST(f.Distancia_Rota_Km / NULLIF(f.Distancia_Reta_Km, 0) AS DECIMAL(10, 2)) AS Indice_Sinuosidade,
    CASE 
        WHEN f.Distancia_Rota_Km <= 25 THEN '1. Curta (até 25 km)'
        WHEN f.Distancia_Rota_Km <= 60 THEN '2. Média (26 a 60 km)'
        ELSE '3. Longa (+60 km)'
    END AS Faixa_Distancia,
    f.Tempo_Estimado_Min,
    f.Valor_Frete_Calculado,
    CAST(f.Valor_Frete_Calculado / NULLIF(f.Distancia_Rota_Km, 0) AS DECIMAL(10, 2)) AS Custo_Por_Km_Real,
    f.Prazo_Prometido_Dias,
    f.Data_Entrega_Real,
    DATEDIFF(DAY, f.Data_Pedido, f.Data_Entrega_Real) AS Dias_Lead_Time_Real,
    f.Status_SLA
FROM Fato_Entregas f
INNER JOIN Dim_CD cd ON f.ID_CD = cd.ID_CD
INNER JOIN Dim_Transportadora t ON f.ID_Transportadora = t.ID_Transportadora
INNER JOIN Dim_Localidade l ON f.CEP_Destino = l.CEP;
GO

