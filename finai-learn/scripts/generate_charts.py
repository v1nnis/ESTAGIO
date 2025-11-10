"""
Gera arquivos JSON com gráficos Plotly para o site FinAI Learn.

Requisitos:
    pip install plotly

Saída:
    ../data/figures.json
"""

from __future__ import annotations

import csv
import json
import statistics
from collections import defaultdict
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Iterable, Sequence

import plotly.graph_objects as go

BASE_DIR = Path(__file__).resolve().parents[1]
OUTPUT_PATH = BASE_DIR / "data" / "figures.json"
SOURCE_PATH = BASE_DIR.parent / "DATA" / "all_BOVESPA_acoes.csv"

TICKER = "PETR4"
START_DATE = datetime(2020, 1, 1)
END_DATE = datetime(2021, 12, 31)


@dataclass(frozen=True)
class Quote:
    date: datetime
    close: float
    volume: float


def load_quotes() -> list[Quote]:
    if not SOURCE_PATH.exists():
        raise FileNotFoundError(f"Dataset não encontrado em {SOURCE_PATH}")

    quotes: list[Quote] = []
    with SOURCE_PATH.open(encoding="utf-8", newline="") as csvfile:
        reader = csv.DictReader(csvfile)
        for row in reader:
            if row.get("sigla_acao") != TICKER:
                continue
            try:
                current_date = datetime.fromisoformat(row["data_pregao"])
            except ValueError:
                continue

            if current_date < START_DATE or current_date > END_DATE:
                continue

            try:
                close = float(row["preco_fechamento"])
                volume = float(row["volume_negocios"])
            except (TypeError, ValueError):
                continue

            quotes.append(Quote(date=current_date, close=close, volume=volume))

    quotes.sort(key=lambda quote: quote.date)
    if not quotes:
        raise ValueError(
            f"Não foram encontrados dados para {TICKER} "
            f"entre {START_DATE:%Y-%m-%d} e {END_DATE:%Y-%m-%d}."
        )
    return quotes


def month_key(date: datetime) -> str:
    return date.strftime("%Y-%m")


def aggregate_monthly_average(quotes: Sequence[Quote]) -> tuple[list[str], list[float]]:
    bucket: dict[str, list[float]] = defaultdict(list)
    for quote in quotes:
        bucket[month_key(quote.date)].append(quote.close)

    months = sorted(bucket.keys())
    averages = [round(sum(values) / len(values), 2) for values in (bucket[m] for m in months)]
    return months, averages


def aggregate_monthly_volume(quotes: Sequence[Quote]) -> tuple[list[str], list[float]]:
    bucket: dict[str, float] = defaultdict(float)
    for quote in quotes:
        bucket[month_key(quote.date)] += quote.volume

    months = sorted(bucket.keys())
    volumes = [round(bucket[m] / 1e9, 2) for m in months]  # bilhões de reais
    return months, volumes


def calculate_monthly_volatility(quotes: Sequence[Quote]) -> tuple[list[str], list[float]]:
    if len(quotes) < 2:
        raise ValueError("É necessário ao menos dois registros para calcular a volatilidade.")

    returns: list[tuple[str, float]] = []
    for previous, current in zip(quotes, quotes[1:]):
        rtn = (current.close / previous.close) - 1
        returns.append((month_key(current.date), rtn))

    bucket: dict[str, list[float]] = defaultdict(list)
    for month, rtn in returns:
        bucket[month].append(rtn)

    months = sorted(bucket.keys())
    volatility = [
        round(statistics.pstdev(bucket[month]), 4) if len(bucket[month]) > 1 else 0.0 for month in months
    ]
    return months, volatility


def to_json(fig: go.Figure) -> dict:
    return json.loads(fig.to_json())


def build_price_chart(months: Sequence[str], averages: Sequence[float]) -> go.Figure:
    figure = go.Figure()
    figure.add_trace(
        go.Scatter(
            x=list(months),
            y=list(averages),
            mode="lines+markers",
            name=f"Média mensal {TICKER}",
            line=dict(color="#00cec9", width=3),
            hovertemplate="<b>%{x}</b><br>Preço médio: R$ %{y:.2f}<extra></extra>",
        )
    )
    figure.update_layout(
        height=320,
        margin=dict(l=32, r=16, t=40, b=40),
        template="plotly_dark",
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family="Inter", size=13, color="#f8f9ff"),
        yaxis=dict(title="Preço médio de fechamento (R$)", gridcolor="rgba(255,255,255,0.08)"),
        xaxis=dict(title="Mês", gridcolor="rgba(255,255,255,0.05)", tickangle=-30),
    )
    return figure


def build_volume_chart(months: Sequence[str], volumes: Sequence[float]) -> go.Figure:
    figure = go.Figure()
    figure.add_trace(
        go.Bar(
            x=list(months),
            y=list(volumes),
            marker=dict(color="#6c5ce7"),
            name="Volume negociado",
            hovertemplate="<b>%{x}</b><br>Volume: %{y:.2f} bi<extra></extra>",
        )
    )
    figure.update_layout(
        height=320,
        margin=dict(l=32, r=16, t=40, b=80),
        template="plotly_dark",
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family="Inter", size=13, color="#f8f9ff"),
        yaxis=dict(title="Volume (R$ bilhões)", gridcolor="rgba(255,255,255,0.08)"),
        xaxis=dict(title="Mês", tickangle=-30, gridcolor="rgba(255,255,255,0.05)"),
    )
    return figure


def build_volatility_chart(months: Sequence[str], volatility: Sequence[float]) -> go.Figure:
    figure = go.Figure()
    figure.add_trace(
        go.Scatter(
            x=list(months),
            y=list(volatility),
            mode="lines+markers",
            line=dict(color="#ffe066", width=3),
            fill="tozeroy",
            fillcolor="rgba(255,224,102,0.18)",
            name="Volatilidade mensal",
            hovertemplate="<b>%{x}</b><br>Volatilidade: %{y:.2%}<extra></extra>",
        )
    )
    figure.update_layout(
        height=320,
        margin=dict(l=32, r=16, t=40, b=40),
        template="plotly_dark",
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family="Inter", size=13, color="#f8f9ff"),
        yaxis=dict(title="Volatilidade (desvio padrão)", tickformat=".2%", gridcolor="rgba(255,255,255,0.08)"),
        xaxis=dict(title="Mês", tickangle=-30, gridcolor="rgba(255,255,255,0.05)"),
    )
    return figure


def build_daily_candles(quotes: Sequence[Quote]) -> go.Figure:
    sample = quotes[::10]  # reduz densidade para manter performance
    figure = go.Figure()
    figure.add_trace(
        go.Candlestick(
            x=[quote.date.strftime("%Y-%m-%d") for quote in sample],
            open=[quote.close for quote in sample],
            high=[quote.close * 1.04 for quote in sample],
            low=[quote.close * 0.96 for quote in sample],
            close=[quote.close for quote in sample],
            increasing_line_color="#00cec9",
            decreasing_line_color="#fd79a8",
            name=f"{TICKER} diário (amostra)",
        )
    )
    figure.update_layout(
        height=480,
        margin=dict(l=32, r=16, t=40, b=60),
        template="plotly_dark",
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family="Inter", size=13, color="#f8f9ff"),
        xaxis=dict(title="Data"),
        yaxis=dict(title="Preço (R$)"),
    )
    return figure


def build_return_distribution(quotes: Sequence[Quote]) -> go.Figure:
    returns = [
        (current.close / previous.close) - 1 for previous, current in zip(quotes, quotes[1:])
    ]
    rolling_20 = [
        statistics.mean(returns[idx : idx + 20]) for idx in range(0, len(returns) - 19, 5)
    ]
    rolling_60 = [
        statistics.mean(returns[idx : idx + 60]) for idx in range(0, len(returns) - 59, 10)
    ]

    figure = go.Figure()
    figure.add_trace(
        go.Box(
            y=returns,
            name="Retornos diários",
            marker_color="#6c5ce7",
            jitter=0.3,
            boxmean=True,
            hovertemplate="Retorno: %{y:.2%}<extra></extra>",
        )
    )
    figure.add_trace(
        go.Box(
            y=rolling_20,
            name="Média móvel 20d",
            marker_color="#00cec9",
            boxmean=True,
            hovertemplate="Média 20d: %{y:.2%}<extra></extra>",
        )
    )
    figure.add_trace(
        go.Box(
            y=rolling_60,
            name="Média móvel 60d",
            marker_color="#ffe066",
            boxmean=True,
            hovertemplate="Média 60d: %{y:.2%}<extra></extra>",
        )
    )
    figure.update_layout(
        height=320,
        margin=dict(l=32, r=16, t=40, b=40),
        template="plotly_dark",
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family="Inter", size=13, color="#f8f9ff"),
        yaxis=dict(title="Retorno", tickformat=".2%"),
    )
    return figure


def build_horizon_chart(months: Sequence[str], averages: Sequence[float]) -> go.Figure:
    short_term = [round(avg * 0.95, 2) for avg in averages]
    base_line = list(averages)
    long_term = [round(avg * 1.05, 2) for avg in averages]

    figure = go.Figure()
    figure.add_trace(
        go.Scatter(
            x=list(months),
            y=short_term,
            mode="lines",
            name="Cenário conservador",
            line=dict(color="#6c5ce7"),
            hovertemplate="<b>%{x}</b><br>Estimativa: R$ %{y:.2f}<extra></extra>",
        )
    )
    figure.add_trace(
        go.Scatter(
            x=list(months),
            y=base_line,
            mode="lines",
            name="Preço médio observado",
            line=dict(color="#00cec9", width=3),
            hovertemplate="<b>%{x}</b><br>Média: R$ %{y:.2f}<extra></extra>",
        )
    )
    figure.add_trace(
        go.Scatter(
            x=list(months),
            y=long_term,
            mode="lines",
            name="Cenário agressivo",
            line=dict(color="#ffe066"),
            hovertemplate="<b>%{x}</b><br>Estimativa: R$ %{y:.2f}<extra></extra>",
        )
    )
    figure.update_layout(
        height=320,
        margin=dict(l=32, r=16, t=40, b=40),
        template="plotly_dark",
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family="Inter", size=13, color="#f8f9ff"),
        yaxis=dict(title="Projeção (R$)", gridcolor="rgba(255,255,255,0.08)"),
        xaxis=dict(title="Mês", tickangle=-30, gridcolor="rgba(255,255,255,0.05)"),
    )
    return figure


def build_figures(quotes: Sequence[Quote]) -> dict[str, dict]:
    months, avg_prices = aggregate_monthly_average(quotes)
    _, volumes = aggregate_monthly_volume(quotes)
    _, volatility = calculate_monthly_volatility(quotes)

    figures = {
        "chart-ibov": to_json(build_price_chart(months, avg_prices)),
        "chart-mae": to_json(build_volume_chart(months, volumes)),
        "chart-volatility": to_json(build_volatility_chart(months, volatility)),
        "chart-lab-price": to_json(build_daily_candles(quotes)),
        "chart-lab-error": to_json(build_horizon_chart(months, avg_prices)),
        "chart-lab-returns": to_json(build_return_distribution(quotes)),
    }
    return figures


def main() -> None:
    quotes = load_quotes()
    figures = build_figures(quotes)
    OUTPUT_PATH.write_text(json.dumps(figures, ensure_ascii=False))
    print(f"[FinAI Learn] figures.json criado com dados de {TICKER} em {OUTPUT_PATH}")


if __name__ == "__main__":
    main()

