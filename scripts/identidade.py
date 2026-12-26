"""
Identidade visual da Araguaia Alimentos nos gráficos do README.

Guarda as cores, as fontes e a moldura (marca, fundo e cartão branco) que o
painel usa. O script gerar_graficos.py chama quadro() para abrir a figura e salvar()
para gravar, e assim toda imagem do repositório sai com a mesma aparência.
"""

from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.patches import FancyBboxPatch, Rectangle

PASTA = Path(__file__).resolve().parent
IMAGENS = PASTA.parent / "imagens"
IMAGENS.mkdir(exist_ok=True)

# Azul-rio para o resultado, vinho para perda, dourado para contas a pagar, azul-marinho para saldos
AZUL, VINHO, CINZA, DOURADO, MARINHO = "#2A66AE", "#B0213B", "#AAB5C7", "#D8A73C", "#10213F"
FUNDO, TEXTO, APOIO, BORDA, GRADE = "#EDF0F5", "#14203A", "#56627A", "#D9DFE9", "#E4E8EF"

for arquivo in (PASTA / "marca").glob("*.ttf"):
    font_manager.fontManager.addfont(arquivo)
FONTE_TITULO = "Caladea"

plt.rcParams.update({
    "font.family": "Open Sans", "font.size": 10.5, "text.color": TEXTO,
    "axes.labelcolor": APOIO, "xtick.color": APOIO, "ytick.color": APOIO, "xtick.major.size": 0, "ytick.major.size": 0,
    "axes.spines.top": False, "axes.spines.right": False, "axes.spines.left": False, "axes.edgecolor": BORDA,
    "axes.grid": True, "grid.color": GRADE, "axes.axisbelow": True, "legend.frameon": False,
})


def br(valor, casas=0):
    """Número no padrão brasileiro: 1.234,5"""
    return f"{valor:,.{casas}f}".replace(",", "X").replace(".", ",").replace("X", ".").replace("-", "−")


def retangulo(fundo, x, y, largura, altura, cor, **opcoes):
    fundo.add_patch(Rectangle((x, y), largura, altura, **{"facecolor": cor, "lw": 0, **opcoes}))


def cartao(fundo, x, y, largura, altura, raio):
    fundo.add_patch(FancyBboxPatch((x, y), largura, altura, boxstyle=f"round,pad=0,rounding_size={raio}",
                                   facecolor="white", edgecolor=BORDA, lw=0.8))


def marca(fundo, x, y, largura=40):
    fundo.imshow(plt.imread(PASTA / "marca" / "marca.png"), extent=(x, x + largura, y + largura * 0.75, y), aspect="auto", zorder=3)


def moldura(fundo, altura, titulo, subtitulo):
    """Desenha a parte fixa e devolve a área do gráfico: esquerda, topo, direita e base."""
    retangulo(fundo, 0, 0, 960, altura, FUNDO)
    retangulo(fundo, 0, 0, 960, 170, MARINHO)
    retangulo(fundo, 0, 50, 960, 1, "#2B436E")
    marca(fundo, 22, 10)
    fundo.text(74, 18, "Araguaia Alimentos", color="white", fontsize=12.5, fontfamily=FONTE_TITULO, fontweight=700, va="center")
    fundo.text(74, 36, "Caixa e inadimplência", color="#C6D1E4", fontsize=8, va="center")
    fundo.text(22, 77, titulo, color="white", fontsize=17.5, fontfamily=FONTE_TITULO, fontweight=700, va="center")
    fundo.text(22, 103, subtitulo, color="#C6D1E4", fontsize=10, va="center")
    cartao(fundo, 20, 124, 920, altura - 144, raio=0.1)
    retangulo(fundo, 20, 124, 920, 3, DOURADO)
    return 36, 140, 926, altura - 32


def quadro(titulo, subtitulo, altura=5.4, colunas=1, **opcoes):
    """Abre uma figura de 960 pontos de largura já com a moldura da empresa."""
    fig, eixos = plt.subplots(1, colunas, figsize=(9.6, altura), layout="constrained", **opcoes)
    fundo = fig.add_axes((0, 0, 1, 1), zorder=-1)
    fundo.axis("off")
    pontos = altura * 100
    esquerda, topo, direita, base = moldura(fundo, pontos, titulo, subtitulo)
    fundo.set(xlim=(0, 960), ylim=(pontos, 0))
    fig.get_layout_engine().set(rect=(esquerda / 960, 1 - base / pontos, (direita - esquerda) / 960, (base - topo) / pontos))
    return fig, eixos


def salvar(fig, nome):
    fig.savefig(IMAGENS / nome, dpi=200)
    plt.close(fig)
