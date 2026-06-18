"""
📊 Gerador de Relatório HTML — Monitor de Segurança
Abre o histórico de acessos em um arquivo HTML bonito no navegador.
"""

import json
import webbrowser
import datetime
from pathlib import Path

BASE_DIR = Path(__file__).parent
LOG_FILE = BASE_DIR / "logs" / "acessos.json"
REPORT_FILE = BASE_DIR / "relatorio_acessos.html"


def gerar_relatorio():
    logs = []
    if LOG_FILE.exists():
        with open(LOG_FILE) as f:
            try:
                logs = json.load(f)
            except Exception:
                logs = []

    linhas = ""
    for ev in reversed(logs):
        ts = ev.get("timestamp", "")[:19].replace("T", " ")
        tipo = ev.get("tipo", "?")
        usuario = ev.get("usuario", "?")
        sucesso = ev.get("sucesso", False)
        ip = ev.get("rede", {}).get("ip_local", "?")
        host = ev.get("rede", {}).get("hostname", "?")
        foto = ev.get("detalhes", {}).get("foto", "")

        badge_class = "ok" if sucesso else ("bloqueio" if "BLOQUEIO" in tipo else "falha")
        badge_texto = "✅ Autorizado" if sucesso else ("🚫 Bloqueio" if "BLOQUEIO" in tipo else "❌ Negado")

        foto_tag = f'<a href="{foto}" target="_blank">📸 Ver foto</a>' if foto else "—"

        linhas += f"""
        <tr class="{badge_class}">
            <td>{ts}</td>
            <td><span class="badge {badge_class}">{badge_texto}</span></td>
            <td>{tipo}</td>
            <td>{usuario}</td>
            <td>{ip}</td>
            <td>{host}</td>
            <td>{foto_tag}</td>
        </tr>"""

    total = len(logs)
    ok_count = sum(1 for l in logs if l.get("sucesso"))
    falha_count = total - ok_count

    html = f"""<!DOCTYPE html>
<html lang="pt-BR">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Monitor de Segurança — Relatório</title>
<style>
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  body {{ font-family: 'Segoe UI', sans-serif; background: #0f1117; color: #e2e8f0; min-height: 100vh; padding: 32px 20px; }}
  h1 {{ font-size: 1.6rem; font-weight: 700; color: #f8fafc; margin-bottom: 4px; }}
  .sub {{ color: #94a3b8; font-size: 0.85rem; margin-bottom: 28px; }}
  .cards {{ display: flex; gap: 16px; flex-wrap: wrap; margin-bottom: 32px; }}
  .card {{ background: #1e2230; border-radius: 12px; padding: 20px 28px; flex: 1; min-width: 160px; }}
  .card .num {{ font-size: 2.2rem; font-weight: 800; }}
  .card .label {{ font-size: 0.8rem; color: #94a3b8; margin-top: 2px; text-transform: uppercase; letter-spacing: .05em; }}
  .card.total .num {{ color: #60a5fa; }}
  .card.ok .num {{ color: #4ade80; }}
  .card.falha .num {{ color: #f87171; }}
  table {{ width: 100%; border-collapse: collapse; background: #1e2230; border-radius: 12px; overflow: hidden; font-size: 0.88rem; }}
  th {{ background: #151823; padding: 12px 14px; text-align: left; color: #94a3b8; font-weight: 600; font-size: 0.78rem; text-transform: uppercase; letter-spacing: .06em; }}
  td {{ padding: 11px 14px; border-bottom: 1px solid #252b3b; }}
  tr:last-child td {{ border-bottom: none; }}
  tr.ok td {{ background: rgba(74,222,128,0.04); }}
  tr.falha td {{ background: rgba(248,113,113,0.06); }}
  tr.bloqueio td {{ background: rgba(251,191,36,0.06); }}
  .badge {{ display: inline-block; padding: 3px 10px; border-radius: 20px; font-size: 0.75rem; font-weight: 600; }}
  .badge.ok {{ background: rgba(74,222,128,0.15); color: #4ade80; }}
  .badge.falha {{ background: rgba(248,113,113,0.15); color: #f87171; }}
  .badge.bloqueio {{ background: rgba(251,191,36,0.15); color: #fbbf24; }}
  a {{ color: #60a5fa; text-decoration: none; }}
  a:hover {{ text-decoration: underline; }}
  .gen {{ margin-top: 20px; font-size: 0.75rem; color: #475569; text-align: right; }}
</style>
</head>
<body>
  <h1>🔐 Monitor de Segurança</h1>
  <p class="sub">Relatório gerado em {datetime.datetime.now().strftime('%d/%m/%Y às %H:%M:%S')}</p>

  <div class="cards">
    <div class="card total"><div class="num">{total}</div><div class="label">Total de eventos</div></div>
    <div class="card ok"><div class="num">{ok_count}</div><div class="label">Acessos autorizados</div></div>
    <div class="card falha"><div class="num">{falha_count}</div><div class="label">Tentativas negadas</div></div>
  </div>

  <table>
    <thead>
      <tr>
        <th>Data / Hora</th>
        <th>Status</th>
        <th>Tipo</th>
        <th>Usuário</th>
        <th>IP</th>
        <th>Hostname</th>
        <th>Foto</th>
      </tr>
    </thead>
    <tbody>
      {linhas if linhas else '<tr><td colspan="7" style="text-align:center;color:#475569;padding:40px">Nenhum registro encontrado.</td></tr>'}
    </tbody>
  </table>
  <p class="gen">Monitor de Segurança — Python Security Monitor</p>
</body>
</html>"""

    with open(REPORT_FILE, "w", encoding="utf-8") as f:
        f.write(html)

    print(f"\n  ✅ Relatório gerado: {REPORT_FILE}")
    webbrowser.open(str(REPORT_FILE))
    return REPORT_FILE


if __name__ == "__main__":
    gerar_relatorio()
