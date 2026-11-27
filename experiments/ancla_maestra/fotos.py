"""Contrasta huellas de pantalla con cierres de AAPL. La FPGA nunca recibe este histórico."""
from argparse import ArgumentParser
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd

from medir import medir, OUT
from datos import escribir_csv, escribir_texto, huella_archivo, serializar
from fuentes_feedback23 import sessions
from reference import COMMISSION, INITIAL_CASH

N = 20000
SHA_PARQUET = "9b60b62251d48fa7202910a945e06bbcffb7d24ecab5e882279962e89f79dd93"
SHA_ALGOSEEK = "77998fc97449109b1ec3e275687b89d883ff594a1142b93e2881061d328d3a95"


def aperturas(precio, mantener):
    disponibles = INITIAL_CASH-COMMISSION
    return [p for p in range(1,256)
            if disponibles % p + (disponibles // p)*precio == mantener]


def contrastar(ruta, ampliar=False):
    assert aperturas(115,10262)==[112] and aperturas(172,8115)==[212]
    digest=huella_archivo(ruta)
    if digest==SHA_PARQUET:
        fuente="SabineRiffel/Project-Trading"
        revision="d363f1d2e4fb3fc43880cc88609911199b142bf1"
        sufijo="_panel_52_53" if ampliar else ""
        df = pd.read_parquet(ruta, columns=["symbol","timestamp","close","volume"],
                             filters=[("symbol","==","AAPL")])
    elif ampliar and digest==SHA_ALGOSEEK:
        fuente="julianwileymac/Intraday-Stock-Forecasting-with-R"
        revision="2704981eed2c09c6f028285e0b7ef42ab6733693"
        sufijo="_algoseek_52_53"
        df = pd.read_parquet(ruta, columns=["BarDateTime","LastTradePrice","TotalTrades"]).rename(
            columns={"BarDateTime":"timestamp","LastTradePrice":"close","TotalTrades":"volume"}
        ).sort_values("timestamp")
    else:
        raise ValueError("Se necesita una de las ediciones documentadas.")
    t = pd.DatetimeIndex(pd.to_datetime(df.timestamp, utc=True)).tz_convert("America/New_York")
    calendario = sessions(date(2022,7,1), min(date(2022,10,31),t[-1].date()))
    dias = sorted(calendario)
    ultimo = pd.Series(t.date).map(calendario).to_numpy()
    minuto = t.hour*60+t.minute
    valores = df.close.to_numpy(dtype=float)
    filtro = (df.volume.to_numpy()>0) & np.isfinite(valores) & (valores>0) & (minuto>=570) & (minuto<ultimo)
    t = t[filtro]
    x = valores[filtro]
    assert t.is_monotonic_increasing and not t.has_duplicates and np.all(np.isfinite(x) & (x>0))
    indices = np.arange(len(t))
    dia = np.searchsorted(dias,t.date)
    assert list(np.unique(t.date))==dias
    reloj = {d:i for i,d in enumerate(t) if d.hour==13 and d.minute==56}
    cortes_hora = {d.date():i for d,i in reloj.items()}
    candidatos = indices[(t.month==7) & (indices+N<=len(t))]
    duraciones = (52,53) if ampliar else (52,)
    largos = dia[candidatos+N-1]-dia[candidatos]+1
    candidatos = candidatos[np.isin(largos,duraciones)]
    lo = pd.Series(x).rolling(N).min().to_numpy()[N-1:]
    hi = pd.Series(x).rolling(N).max().to_numpy()[N-1:]
    def bytes_en(s,consulta):
        return np.rint(100+155*(x[consulta]-lo[s])/(hi[s]-lo[s])).astype(int)
    inicios = candidatos[bytes_en(candidatos,candidatos)==112]
    hipotetico = 49*390+(13*60+56-570)
    casos = []
    pruebas = {}
    for modo in ("reloj_desde_inicio","hora_bursatil"):
        if modo=="reloj_desde_inicio":
            cortes = inicios + hipotetico
        else:
            cortes = np.array([cortes_hora.get(dias[dia[s]+49],-1) for s in inicios],dtype=int)
        validos = (cortes>=inicios)&(cortes<inicios+N)
        inis, cts = inicios[validos], cortes[validos]
        ok = bytes_en(inis,cts)==115
        pruebas[modo] = dict(abren_en_112=len(inicios),con_minuto=len(cts),coincidencias_de_precios=int(ok.sum()))
        for s,c in zip(inis[ok],cts[ok]):
            raw = bytes_en(s,slice(s,s+N)).astype(np.uint8).tobytes()
            datos=medir(raw,"SW1",int(c-s))
            assert len(raw)==N and raw[0]==112 and raw[c-s]==115
            casos.append(dict(reloj=modo,inicio=t[s].isoformat(),corte=t[c].isoformat(),
                              fin=t[s+N-1].isoformat(),sesiones=int(dia[s+N-1]-dia[s]+1),tick_corte=int(c-s),**datos))
    cortes_exactos=[r for r in casos if r["parcial"]==9772]
    cierres_exactos=[r for r in casos if r["patrimonio"]==11275]
    ambas=[r for r in cortes_exactos if r["patrimonio"]==11275]
    if casos:
        escribir_csv(OUT/("apple_compatibles"+sufijo+".csv"),casos)
    else:
        (OUT/("apple_compatibles"+sufijo+".csv")).unlink(missing_ok=True)
    resumen = dict(fuente_sha256=digest,fuente=fuente,revision=revision,
                   inicios_por_sesiones={s:int(np.count_nonzero(largos==s)) for s in duraciones},pruebas=pruebas,
                   carteras_corte_exactas=len(cortes_exactos),carteras_finales_exactas=len(cierres_exactos),
                   carteras_ambas_exactas=len(ambas),
                   inicios_distintos_compatibles=len({r["inicio"] for r in casos}),
                   precio_inicial_apple=112,precio_inicial_tesla=212)
    if not ampliar:
        resumen["inicios_julio_con_52_sesiones"] = int(np.count_nonzero(largos == 52))
    escribir_texto(OUT/("contraste_fotos"+sufijo+".json"),serializar(resumen))
    print(serializar(resumen))


if __name__=="__main__":
    parser=ArgumentParser(description=__doc__)
    parser.add_argument("parquet", type=Path)
    parser.add_argument("--ampliar",action="store_true",help="Considerar también 53 sesiones tocadas y la fuente alternativa.")
    args=parser.parse_args()
    contrastar(args.parquet, args.ampliar)
