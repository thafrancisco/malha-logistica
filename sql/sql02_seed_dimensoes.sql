USE [malha log simulador];
GO

INSERT INTO Dim_CD (Nome_CD, CEP_Origem, Cidade, UF, Latitude, Longitude)
VALUES 
('CD Cajamar - Matriz SP', '07750000', 'Cajamar', 'SP', -23.356389, -46.876944);

INSERT INTO Dim_Transportadora (Nome_Transportadora, Modal, Taxa_Fixa_BRL, Custo_Por_Km_BRL, Velocidade_Media_KmH)
VALUES 
('LogFast Express', 'Expresso', 14.50, 1.85, 45.00),
('TransRápido Urbano', 'Same-Day / Curta Distância', 18.00, 1.40, 35.00),
('Rodoviário Nacional', 'Econômico', 9.90, 1.15, 28.00);
GO