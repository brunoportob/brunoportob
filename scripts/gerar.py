"""Gera atividade.svg e linguagens.svg no estilo do portfólio. Só biblioteca padrão."""
import json, os, re, urllib.request

USUARIO = "brunoportob"
FUNDO, BORDA, TEXTO, APAGADO = "#0a0a0a", "#262626", "#f5f5f5", "#8f8f8f"
NIVEIS = ["#1c2128", "#3d3d3d", "#6e6e6e", "#a8a8a8", "#f5f5f5"]
FONTE = "ui-monospace,SFMono-Regular,Menlo,Consolas,monospace"


def baixar(url, api=False):
    cabecalhos = {"User-Agent": USUARIO}
    if api and os.environ.get("GITHUB_TOKEN"):
        cabecalhos["Authorization"] = "Bearer " + os.environ["GITHUB_TOKEN"]
    with urllib.request.urlopen(urllib.request.Request(url, headers=cabecalhos), timeout=30) as r:
        return r.read().decode()


def texto(x, y, conteudo, tamanho=13, cor=APAGADO, extra=""):
    return f'<text x="{x}" y="{y}" font-family="{FONTE}" font-size="{tamanho}" fill="{cor}" {extra}>{conteudo}</text>'


def cartao(altura, corpo):
    """Sem fundo: só uma linha no topo separando a seção."""
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="840" height="{altura}" viewBox="0 0 840 {altura}">'
            f'<line x1="0" y1="0.5" x2="840" y2="0.5" stroke="{BORDA}"/>{corpo}</svg>')


# cores da versão para o tema claro do GitHub
CLARO = {"#f5f5f5":"#1f2328","#8f8f8f":"#59636e","#111111":"none","#262626":"#d1d9e0","#0a0a0a":"#ffffff","#3a3a3a":"#d1d9e0","#1c2128":"#ebedf0","#161616":"#ebedf0","#3d3d3d":"#c6cbd1","#6e6e6e":"#8c959f","#a8a8a8":"#59636e"}


def salvar(nome, svg):
    claro = re.sub(r"#[0-9a-f]{6}", lambda m: CLARO.get(m[0], m[0]), svg)
    for arquivo, conteudo in ((f"{nome}.svg", svg), (f"{nome}-claro.svg", claro)):
        with open(arquivo, "w", encoding="utf-8") as f:
            f.write(conteudo)


def svg_atividade(dias, total):
    """dias: lista de (data ISO, nível 0..4) em ordem."""
    from datetime import date
    primeiro = date.fromisoformat(dias[0][0])
    inicio = primeiro.toordinal() - (primeiro.weekday() + 1) % 7  # domingo
    corpo = texto(28, 34, "ATIVIDADE", extra='letter-spacing="2"')
    corpo += texto(812, 34, f"{total} contribuições no último ano", extra='text-anchor="end"')
    for dia, nivel in dias:
        semana, linha = divmod(date.fromisoformat(dia).toordinal() - inicio, 7)
        corpo += f'<rect x="{28 + semana * 14.8:.1f}" y="{52 + linha * 14}" width="11" height="11" rx="2" fill="{NIVEIS[nivel]}"/>'
    return cartao(170, corpo)


def svg_linguagens(bytes_por_linguagem):
    total = sum(bytes_por_linguagem.values()) or 1
    itens = sorted(bytes_por_linguagem.items(), key=lambda i: -i[1])[:5]
    corpo = texto(28, 34, "LINGUAGENS NOS REPOSITÓRIOS PÚBLICOS", extra='letter-spacing="2"')
    for n, (nome, quantidade) in enumerate(itens):
        y, parte = 66 + n * 28, quantidade / total
        corpo += texto(28, y, nome, cor=TEXTO)
        corpo += f'<rect x="160" y="{y - 9}" width="570" height="8" rx="4" fill="{NIVEIS[0]}"/>'
        corpo += f'<rect x="160" y="{y - 9}" width="{max(8, 570 * parte):.0f}" height="8" rx="4" fill="{TEXTO}"/>'
        corpo += texto(812, y, f"{parte * 100:.1f}%", extra='text-anchor="end"')
    return cartao(62 + len(itens) * 28, corpo)


def ler_contribuicoes():
    pagina = baixar(f"https://github.com/users/{USUARIO}/contributions")
    dias = []
    for celula in re.findall(r"<td[^>]*data-date=[^>]*>", pagina):
        dia = re.search(r'data-date="([\d-]+)"', celula)
        nivel = re.search(r'data-level="(\d)"', celula)
        if dia and nivel:
            dias.append((dia.group(1), int(nivel.group(1))))
    total = re.search(r"([\d,]+)\s+contributions?\s+in", pagina)
    if not dias or not total:
        raise SystemExit("A página de contribuições mudou de formato; nada foi alterado.")
    return sorted(dias), total.group(1).replace(",", ".")


def ler_linguagens():
    soma = {}
    repos = json.loads(baixar(f"https://api.github.com/users/{USUARIO}/repos?per_page=100", api=True))
    for repo in repos:
        if repo["fork"] or repo["name"] == USUARIO:
            continue
        for nome, quantidade in json.loads(baixar(repo["languages_url"], api=True)).items():
            soma[nome] = soma.get(nome, 0) + quantidade
    return soma


if __name__ == "__main__":
    atividade = svg_atividade(*ler_contribuicoes())
    linguagens = svg_linguagens(ler_linguagens())
    salvar("atividade", atividade)
    salvar("linguagens", linguagens)
