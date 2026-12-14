import requests
import pyodbc
import math
import random
from datetime import datetime

CONN_STR = (
    "DRIVER={ODBC Driver 17 for SQL Server};"
    "SERVER=DESKTOP-2KJSMV5;"
    "DATABASE=malha log simulador;"
    "Trusted_Connection=yes;"
    "TrustServerCertificate=yes;"
)

def calcular_haversine(lat1, lon1, lat2, lon2):
    R = 6371.0
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlambda = math.radians(lon2 - lon1)
    a = math.sin(dphi / 2)**2 + math.cos(phi1) * math.cos(phi2) * math.sin(dlambda / 2)**2
    return round(R * (2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))), 2)

def buscar_endereco_cep(cep):
    cep_limpo = "".join(filter(str.isdigit, cep))
    if len(cep_limpo) != 8:
        raise ValueError("CEP inválido. Digite 8 números.")

    url = f"https://brasilapi.com.br/api/cep/v2/{cep_limpo}"
    resp = requests.get(url, timeout=10)
    if resp.status_code != 200:
        raise ValueError(f"CEP {cep_limpo} não encontrado na BrasilAPI.")
    
    data = resp.json()
    coords = data.get("location", {}).get("coordinates", {})
    lat, lon = coords.get("latitude"), coords.get("longitude")

    if not lat or not lon:
        cidade = data.get("city", "")
        uf = data.get("state", "")
        nom_url = f"https://nominatim.openstreetmap.org/search?city={cidade}&state={uf}&country=Brazil&format=json&limit=1"
        nom_resp = requests.get(nom_url, headers={"User-Agent": "PortfolioBI_SimuladorLogistica/1.0"}, timeout=10).json()
        if nom_resp:
            lat, lon = float(nom_resp[0]["lat"]), float(nom_resp[0]["lon"])
        else:
            raise ValueError("Não foi possível obter coordenadas geográficas para este CEP.")

    return {
        "cep": cep_limpo,
        "logradouro": (data.get("street") or "Não informado")[:150],
        "bairro": (data.get("neighborhood") or "Centro")[:100],
        "cidade": data.get("city")[:100],
        "uf": data.get("state"),
        "lat": float(lat),
        "lon": float(lon)
    }

def calcular_rota(lat_orig, lon_orig, lat_dest, lon_dest):
    url = f"http://router.project-osrm.org/route/v1/driving/{lon_orig},{lat_orig};{lon_dest},{lat_dest}?overview=false"
    resp = requests.get(url, timeout=10).json()
    if resp.get("code") != "Ok":
        raise RuntimeError("Não foi possível traçar rota rodoviária entre origem e destino.")
    rota = resp["routes"][0]
    return round(rota["distance"] / 1000.0, 2), int(round(rota["duration"] / 60.0))

def simular():
    conn = pyodbc.connect(CONN_STR)
    cursor = conn.cursor()

    cursor.execute("SELECT ID_CD, Nome_CD, Cidade, UF, Latitude, Longitude FROM Dim_CD WHERE ID_CD = 1")
    cd = cursor.fetchone()

    cursor.execute("SELECT ID_Transportadora, Nome_Transportadora, Modal, Taxa_Fixa_BRL, Custo_Por_Km_BRL, Velocidade_Media_KmH FROM Dim_Transportadora")
    transportadoras = cursor.fetchall()

    print("=" * 65)
    print(f" SIMULADOR DE ROTEIRIZAÇÃO E FRETE | Origem: {cd.Nome_CD}")
    print("=" * 65)

    cep_input = input("Digite o CEP de destino (ex: 01310-100): ").strip()
    peso_kg = float(input("Digite o peso do pacote em Kg (ex: 3.5): ").replace(",", "."))

    print("\nConsultando geocodificação e traçando rota real...")
    destino = buscar_endereco_cep(cep_input)
    dist_reta = calcular_haversine(float(cd.Latitude), float(cd.Longitude), destino["lat"], destino["lon"])
    dist_rota, tempo_min = calcular_rota(float(cd.Latitude), float(cd.Longitude), destino["lat"], destino["lon"])

    fator_detour = round(dist_rota / dist_reta, 2) if dist_reta > 0 else 1.0

    print("\n" + "-" * 65)
    print(f"DESTINO: {destino['logradouro']}, {destino['bairro']} - {destino['cidade']}/{destino['uf']}")
    print(f"DISTÂNCIA EM LINHA RETA: {dist_reta} km | ROTA REAL (OSRM): {dist_rota} km (Índice Sinuosidade: {fator_detour}x)")
    print(f"TEMPO ESTIMADO DE DIREÇÃO: {tempo_min} min (~{round(tempo_min/60, 1)} horas)")
    print("-" * 65)
    print(f"{'ID':<4} {'Transportadora':<24} {'Modal':<22} {'Frete (R$)':<12} {'Prazo'}")
    print("-" * 65)

    fator_peso = 1.0 if peso_kg <= 5 else (1.15 if peso_kg <= 15 else 1.35)
    opcoes = {}

    for t in transportadoras:
        frete = round((float(t.Taxa_Fixa_BRL) + (dist_rota * float(t.Custo_Por_Km_BRL))) * fator_peso, 2)
        horas_op = (dist_rota / float(t.Velocidade_Media_KmH)) + 12
        prazo_dias = max(1, math.ceil(horas_op / 24))
        opcoes[t.ID_Transportadora] = (t, frete, prazo_dias)
        print(f"{t.ID_Transportadora:<4} {t.Nome_Transportadora:<24} {t.Modal:<22} R$ {frete:<9.2f} {prazo_dias} dia(s)")

    print("-" * 65)
    escolha = input("\nDeseja gravar alguma opção no banco como SIMULAÇÃO? (Digite o ID ou 'N' para sair): ").strip().upper()

    if escolha.isdigit() and int(escolha) in opcoes:
        t_escolhida, frete_final, prazo_final = opcoes[int(escolha)]

        cursor.execute("SELECT COUNT(1) FROM Dim_Localidade WHERE CEP = ?", destino["cep"])
        if cursor.fetchone()[0] == 0:
            regiao = "Grande São Paulo" if destino["cep"].startswith(("01","02","03","04","05","06","07","08","09")) else f"Interior/{destino['uf']}"
            cursor.execute("""
                INSERT INTO Dim_Localidade (CEP, Logradouro, Bairro, Cidade, UF, Regiao_Metropolitana, Latitude, Longitude)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """, destino["cep"], destino["logradouro"], destino["bairro"], destino["cidade"], destino["uf"], regiao, destino["lat"], destino["lon"])

        cod_sim = f"SIM-{random.randint(1000, 9999)}"
        cursor.execute("""
            INSERT INTO Fato_Entregas (
                Codigo_Pedido, Tipo_Registro, Data_Pedido, ID_CD, ID_Transportadora, CEP_Destino,
                Peso_Kg, Distancia_Reta_Km, Distancia_Rota_Km, Tempo_Estimado_Min,
                Valor_Frete_Calculado, Prazo_Prometido_Dias, Data_Entrega_Real, Status_SLA
            ) VALUES (?, 'SIMULACAO', ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, NULL, 'Simulado')
        """, cod_sim, datetime.now(), cd.ID_CD, t_escolhida.ID_Transportadora, destino["cep"],
             peso_kg, dist_reta, dist_rota, tempo_min, frete_final, prazo_final)

        conn.commit()
        print(f"\nSimulação {cod_sim} ({t_escolhida.Nome_Transportadora}) salva no SQL Server! Atualize seu BI para visualizar.")

    cursor.close()
    conn.close()

if __name__ == "__main__":
    simular()