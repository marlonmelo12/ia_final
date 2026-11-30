"""D1-D4: obtém os POIs com OSMnx, salva o bruto em data/raw/ e gera data/pois.csv.

Dono: Integrante 1. Ver BACKLOG.md.
"""
import argparse
import hashlib
import json
from datetime import datetime, timedelta, timezone

import geopandas as gpd
import osmnx

from roteiro.contratos import ARQ_OSM_BRUTO, ARQ_POIS, LOCALIDADE, RAIZ, TAGS_OSM
from roteiro.dados import baixar_features, preparar_pois

FORTALEZA = timezone(timedelta(hours=-3))


def sha256(caminho):
    h = hashlib.sha256()
    with open(caminho, "rb") as f:
        for bloco in iter(lambda: f.read(1 << 20), b""):
            h.update(bloco)
    return h.hexdigest()


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--baixar", action="store_true",
                    help="consulta o OSM de novo mesmo se o bruto já existir (o hash muda com o tempo)")
    args = ap.parse_args()

    if args.baixar or not ARQ_OSM_BRUTO.exists():
        acesso = datetime.now(FORTALEZA)
        print(f"Consulta: features_from_place({LOCALIDADE!r}, {TAGS_OSM})")
        bruto = baixar_features()
        print(f"Data de acesso: {acesso:%d/%m/%Y %H:%M} (horário de Fortaleza, UTC-3)")
        print(f"Versão do OSMnx: {osmnx.__version__}")
    else:
        print("Usando o bruto já baixado (use --baixar para consultar o OSM de novo)")
        bruto = gpd.read_file(ARQ_OSM_BRUTO)
    print(f"Arquivo bruto: {ARQ_OSM_BRUTO.relative_to(RAIZ).as_posix()}")
    print(f"SHA-256: {sha256(ARQ_OSM_BRUTO)}")

    pois = preparar_pois(bruto)
    print("Contagens:")
    print(json.dumps(pois.attrs["contagens"], indent=2, ensure_ascii=False))
    pois.attrs = {}
    pois.to_csv(ARQ_POIS, index=False, lineterminator="\n")
    print(f"Arquivo utilizado: {ARQ_POIS.relative_to(RAIZ).as_posix()}, SHA-256: {sha256(ARQ_POIS)}")


if __name__ == "__main__":
    main()
