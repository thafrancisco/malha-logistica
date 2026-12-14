import requests
import pyodbc
import random
import math
import time
from datetime import datetime, timedelta

CONN_STR = (
    "DRIVER={ODBC Driver 17 for SQL Server};"
    "SERVER=DESKTOP-2KJSMV5;"
    "DATABASE=malha log simulador;"
    "Trusted_Connection=yes;"
    "TrustServerCertificate=yes;"
)

CEPS_DESTINO = [
    ("01310100", "Grande São Paulo"),
    ("04538132", "Grande São Paulo"),
    ("05424020", "Grande São Paulo"),
    ("03318000", "Grande São Paulo"),
    ("08410000", "Grande São Paulo"),
    ("02011200", "Grande São Paulo"),
    ("05001200", "Grande São Paulo"),
    ("04101300", "Grande São Paulo"),
    ("06010060", "Grande São Paulo"),
    ("06454000", "Grande São Paulo"),
    ("07010000", "Grande São Paulo"),
    ("09010000", "Grande São Paulo"),
    ("09715000", "Grande São Paulo"),
    ("13201000", "Interior SP"),
    ("13010111", "Interior SP"),
    ("18010000", "Interior SP"),
    ("12210000", "Vale do Paraíba"),
    ("11010001", "Baixada Santista"),
]

COORDS_FALLBACK = {
    "01310100": (-23.5614, -46.6559), "04538132": (-23.5868, -46.6822),
    "05424020": (-23.5672, -46.7019), "03318000": (-23.5432, -46.5764),
    "08410000": (-23.5425, -46.4158), "02011200": (-23.5015, -46.6248),
    "05001200": (-23.5328, -46.6745), "04101300": (-23.5891, -46.6347),
    "06010060": (-23.5325, -46.7917), "06454000": (-23.4958, -46.8489),
    "07010000": (-23.4628, -46.5333), "09010000": (-23.6639, -46.5383),
    "09715000": (-23.6944, -46.5654), "13201000": (-23.1864, -46.8845),
    "13010111": (-22.9056, -47.0608), "18010000": (-23.5015, -47.4526),
    "12210000": (-23.1791, -45.8872), "11010001": (-23.9321, -46.3333),
}

def calcular_haversine(lat1, lon1, lat2, lon2):
    R = 6371.0
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlambda = math.radians(lon2 - lon1)
    a = math.sin(dphi / 2)**2 + math.cos(phi1) * math.cos(phi2) * math.sin(dlambda / 2)**2
    return round(R * (2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))), 2)

def consultar_cep(cep, regiao):
    url = f"https://brasilapi.com.br/api/cep/v2/{cep}"
    resp = requests.get(url, timeout=10)
    data = resp.json()
    coords = data.get("location", {}).get("coordinates", {})
    lat = coords.get("latitude")
    lon = coords.get("longitude")
    
    if not lat or not lon:
        lat, lon = COORDS_FALLBACK.get(cep, (-23.5505, -46.6333))
        
    return {
        "cep": cep,
        "logradouro": (data.get("street") or "Avenida Principal")[:150],
        "bairro": (data.get("neighborhood") or "Centro")[:100],
        "cidade": (data.get("city") or "São Paulo")[:100],
        "uf": data.get("state", "SP"),
        "regiao": regiao,
        "lat": float(lat),
        "lon": float(lon)
    }

def consultar_rota_osrm(lat_orig, lon_orig, lat_dest, lon_dest):
    url = f"http://router.project-osrm.org/route/v1/driving/{lon_orig},{lat_orig};{lon_dest},{lat_dest}?overview=false"
    resp = requests.get(url, timeout=10)
    data = resp.json()
    rota = data["routes"][0]
    dist_km = round(rota["distance"] / 1000.0, 2)
    tempo_min = int(round(rota["duration"] / 60.0))
    return dist_km, tempo_min

def main():
    conn = pyodbc.connect(CONN_STR)
    cursor = conn.cursor()

    cursor.execute("SELECT ID_CD, Latitude, Longitude FROM Dim_CD WHERE ID_CD = 1")
    cd = cursor.fetchone()
    id_cd, lat_cd, lon_cd = cd.ID_CD, float(cd.Latitude), float(cd.Longitude)

    cursor.execute("SELECT ID_Transportadora, Nome_Transportadora, Taxa_Fixa_BRL, Custo_Por_Km_BRL, Velocidade_Media_KmH FROM Dim_Transportadora")
    transportadoras = cursor.fetchall()

    print("1. Enriquecendo CEPs e calculando matriz de rotas reais via OSRM...")
    cache_rotas = {}

    for cep, regiao in CEPS_DESTINO:
        info = consultar_cep(cep, regiao)
        
        cursor.execute("SELECT COUNT(1) FROM Dim_Localidade WHERE CEP = ?", cep)
        if cursor.fetchone()[0] == 0:
            cursor.execute("""
                INSERT INTO Dim_Localidade (CEP, Logradouro, Bairro, Cidade, UF, Regiao_Metropolitana, Latitude, Longitude)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """, info["cep"], info["logradouro"], info["bairro"], info["cidade"], info["uf"], info["regiao"], info["lat"], info["lon"])
        
        dist_reta = calcular_haversine(lat_cd, lon_cd, info["lat"], info["lon"])
        dist_rota, tempo_min = consultar_rota_osrm(lat_cd, lon_cd, info["lat"], info["lon"])
        
        cache_rotas[cep] = {
            "dist_reta": dist_reta,
            "dist_rota": dist_rota,
            "tempo_min": tempo_min,
            "regiao": regiao
        }
        print(f"   CEP {cep} ({info['cidade']}): {dist_rota} km | ~{tempo_min} min")
        time.sleep(0.3)

    conn.commit()

    print("\n2. Gerando 350 entregas históricas com regras de frete e SLA...")
    data_base = datetime.now() - timedelta(days=90)

    for i in range(1, 351):
        cod_pedido = f"PED-{10000 + i}"
        cep = random.choice(list(cache_rotas.keys()))
        rota = cache_rotas[cep]
        
        peso_kg = round(random.uniform(0.5, 25.0), 2)
        fator_peso = 1.0 if peso_kg <= 5 else (1.15 if peso_kg <= 15 else 1.35)
        
        if rota["dist_rota"] <= 35:
            transp = random.choices(transportadoras, weights=[0.35, 0.50, 0.15])[0]
        else:
            transp = random.choices(transportadoras, weights=[0.40, 0.10, 0.50])[0]

        taxa_fixa = float(transp.Taxa_Fixa_BRL)
        custo_km = float(transp.Custo_Por_Km_BRL)
        vel_media = float(transp.Velocidade_Media_KmH)

        valor_frete = round((taxa_fixa + (rota["dist_rota"] * custo_km)) * fator_peso, 2)
        horas_operacao = (rota["dist_rota"] / vel_media) + 12
        prazo_dias = max(1, math.ceil(horas_operacao / 24))

        data_pedido = data_base + timedelta(days=random.randint(0, 89), hours=random.randint(8, 20))
        
        chance_atraso = 0.08
        if transp.ID_Transportadora == 3 and rota["dist_rota"] > 50:
            chance_atraso = 0.32
        elif transp.ID_Transportadora == 2 and rota["dist_rota"] > 45:
            chance_atraso = 0.25

        atrasou = random.random() < chance_atraso
        dias_reais = prazo_dias + random.randint(1, 3) if atrasou else max(1, prazo_dias - random.choice([0, 0, 1]))
        data_entrega_real = data_pedido + timedelta(days=dias_reais, hours=random.randint(1, 6))
        status_sla = "Em Atraso" if dias_reais > prazo_dias else "No Prazo"

        cursor.execute("""
            INSERT INTO Fato_Entregas (
                Codigo_Pedido, Tipo_Registro, Data_Pedido, ID_CD, ID_Transportadora, CEP_Destino,
                Peso_Kg, Distancia_Reta_Km, Distancia_Rota_Km, Tempo_Estimado_Min,
                Valor_Frete_Calculado, Prazo_Prometido_Dias, Data_Entrega_Real, Status_SLA
            ) VALUES (?, 'HISTORICO', ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, cod_pedido, data_pedido, id_cd, transp.ID_Transportadora, cep,
             peso_kg, rota["dist_reta"], rota["dist_rota"], rota["tempo_min"],
             valor_frete, prazo_dias, data_entrega_real, status_sla)

    conn.commit()
    cursor.close()
    conn.close()
    print("\nConcluído! 350 entregas históricas inseridas no banco [malha log simulador].")

if __name__ == "__main__":
    main()