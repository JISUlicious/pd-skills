# 인자 계층별 중첩 박스플롯

응답 하나를 범주형 인자의 계층(바깥 → 안쪽)으로 나누고, 가장 안쪽 수준 조합인 칸(leaf)마다
박스를 하나씩 그린 뒤 인자 수준을 그림 위에 층층이 쌓은 헤더로 적는 차트입니다.
일반 통계에서는 **중첩 박스플롯**(nested box plot) 또는 **그룹 박스플롯**(grouped box
plot)이라고 합니다. 이 차트의 역할은 *변동이 계층의 어느 단계에 있는지*를 보여 주는
것입니다. 라인 사이인지, 라인 안의 챔버 사이인지, 아니면 한 챔버 안에서 연속형 조건의
범위에 따라 생기는지를 봅니다. 모형을 적합하기 전에 그립니다.

이 차트는 검정이 아니라 관찰입니다. 박스는 변동이 어디 있는지 암시할 뿐이고,
진짜인지는 마지막의 확인 단계가 정합니다.

## 목차

- 언제 쓰는가
- 그리기 규칙 — 점은 항상
- 테이블 준비 (단위, 조인, 중첩 vs 교차, 구간화, 칸별 n)
- 칸별 통계량 — 보고하는 숫자
- 헤더 배치 — 칸 순서와 헤더 칸
- Plotly — 기본 레시피
- 정적 그림 — matplotlib
- 다른 라이브러리와 언어 (어떤 인터랙티브 도구든; 범위 직접 입력, 구간 경계 편집)
- 두 번째 응답 쌓기
- 차트가 암시한 것 확인하기 (분산성분, 중첩 모형, 칸 비교, 시간 순서)
- 함정
- 도구 대응 — JMP와 Python

## 언제 쓰는가

| 상황 | 할 일 |
|---|---|
| 범주형 인자 2–4개(하나는 구간화한 연속형이어도 됨)이고, 질문이 변동이 *어디에* 있느냐일 때 | 중첩 박스플롯 |
| 후보 인자가 수십 개이고 무엇이 중요한지 모를 때 | 먼저 선별(`rca-commonality.md` 또는 `statistical-analysis.md`의 Kruskal-Wallis 선별)하고, 남은 인자로 그림 |
| 응답 vs 연속형 조건 하나이고 그룹 질문이 없을 때 | 추세선이 있는 산점도(`visualization.md`) |
| 칸이 ~40개를 넘을 때 | 수준을 합치거나 빼고, 또는 가장 바깥 인자로 그림을 나눔 |
| 이동이 시간 효과일 수 있을 때 | 먼저 시간 순으로 그림. 중첩 박스플롯은 시간 순서를 숨김 |

다르게 나눠 볼 때마다 비교가 하나씩 늘어납니다. 그리기 전에 계층과 구간
경계를 정하고, 시도한 분할의 수를 세어 둡니다.

## 그리기 규칙 — 점은 항상

아래 모든 레시피는 어떤 언어나 라이브러리로 그리든 여섯 가지 규칙을 따릅니다.

- **박스와 함께 모든 데이터 점을 그립니다.** 박스만 그리면 n, 빈 구간, 뭉침,
  두 번째 봉우리가 사라지고, 점 6개로 그린 박스도 600개로 그린 박스만큼
  단단해 보입니다. 점은 박스 폭 안에서 옆으로 흩뿌립니다(jitter).
- **점은 보일 만큼 크게 그립니다.** 지름 약 5 px(SVG 반지름 2.5–3), 불투명도
  ~0.45로, 먼지처럼 작은 기본값을 쓰지 않습니다.
- **수염 밖의 점을 강조합니다**(Q1 − 1.5·IQR ~ Q3 + 1.5·IQR 밖). 강조색 하나로
  조금 크고 불투명하게 그립니다. 나머지 점은 모두 기본색 하나로 그립니다.
- **박스는 점 위에, 대비되는 색으로 그립니다.** 점을 먼저 깔고 박스를 마지막에
  그립니다. 박스는 중립 잉크색(밝은 배경에서는 진하게, 어두운 배경에서는 밝게)으로
  그려 점 색과도, 강조색과도 다르게 합니다. 박스는 채우지 않거나 아주 옅게만
  채웁니다. 선은 1 px 안팎으로 얇게, 중앙값만 조금 굵게 그립니다. 모든 박스 선
  아래에 배경색 헤일로(halo)를 2 px쯤 더 굵게 깔아, 점이 빽빽해도 박스가 읽히게
  합니다.
- **계층은 그림 위에 쌓은 헤더로 적습니다.** 인자마다 한 줄씩, 가장 바깥 인자를
  맨 위에 두고, 인자 이름은 왼쪽 열에 씁니다. 각 헤더 칸은 자식들의 폭을 정확히
  덮습니다. 칸 줄에는 구간 범위(`0-200h`, "범위1"이 아니라)를 쓰고 그 아래에 n을
  적습니다. 헤더 칸은 `leaves`와 `spans()`(아래 헤더 배치)로 만들고, 그림 자체의
  x 단위로 사각형과 글자를 그려 박스 위에 머물게 합니다. Plotly, matplotlib, 직접
  쓴 SVG, 그 밖의 어떤 도구에서도 마찬가지입니다. 라이브러리가 제공하더라도 헤더를
  눈금 라벨(두 단계까지만 들어감)이나 패널 제목(읽는 사람이 경로를 직접 맞춰 봐야
  함)으로 바꾸지 않습니다.
- **긴 라벨은 줄이되, 전체 글자를 볼 수 있게 합니다.** 칸보다 긴 헤더 라벨은
  "…"로 끝냅니다. 인터랙티브 차트에서는 그 칸에 마우스를 올리거나 탭하면 전체
  라벨이 보이고, 칸 줄 셀은 경로 전체와 n을 보여 줍니다. 정적 이미지에서는 그림
  아래 메모에 줄인 라벨마다 전체 글자를 적습니다. 칸 라벨조차 들어가지 않으면
  1, 2, 3과 그 아래 n을 보이고, 번호의 뜻을 차트 위에 풀어 씁니다.

강조할 점은 도구가 박스를 그릴 때 쓰는 분위수 규칙으로 골라야 합니다.
그렇지 않으면 강조한 점이 수염 안에 놓일 수 있습니다.

| 박스를 그리는 것 | 분위수 규칙 | numpy `method=` |
|---|---|---|
| JMP, 보고용 표, HTML/SVG 페이지 | (n+1)p, Hyndman–Fan 6형 | `"weibull"` |
| Plotly (기본 `quartilemethod="linear"`) | np + ½, 5형 | `"hazen"` |
| matplotlib, seaborn | 1 + (n−1)p, 7형 | `"linear"` |
| 그 밖의 도구 | 문서에서 확인; 확실하지 않으면 `box_stats()`로 박스를 직접 그림 | `"weibull"` |

Plotly 행은 n = 7, 12, 16, 23 표본에서 plotly.js가 계산한 사분위수와 대조해
확인했습니다.

## 테이블 준비

### 1. 분석 단위 정하기

측정 단위(로트, 웨이퍼, 개별 측정 중 무엇인지 밝힘)마다 한 행이 되게 합니다.
같은 단위가 중복되면 n이 부풀고 박스가 좁아집니다.

```python
import numpy as np
import pandas as pd

n_in = len(df)
df = df.drop_duplicates(subset="lot")
print(f"rows in {n_in} -> out {len(df)}")
```

### 2. 인자를 단위에 조인하기

긴 형식(long format)으로 둡니다. 응답마다 열 하나, 인자마다 열 하나입니다.
다른 시스템(MES 이력, 자재 로트)에 있는 인자는 단위 키로 조인하고,
`validate="many_to_one"`을 걸어 조인이 단위를 복제하지 못하게 합니다
(`merging-joining.md`). 재진입 공정에서는 인자가 장비가 아니라 *장비 × 공정
단계*입니다.

### 3. 중첩인지 교차인지 가정하지 말고 확인하기

```python
ct = pd.crosstab(df["chamber"], df["line"])
per_inner = (ct > 0).sum(axis=1)           # 안쪽 수준마다 등장하는 바깥 수준 수
structure = ("nested" if (per_inner == 1).all()
             else "crossed" if (ct > 0).all().all()
             else "partially crossed")
print(ct, structure, sep="\n")
```

- **중첩(nested).** 라인 L1의 "챔버 1"과 L2의 "챔버 1"은 서로 다른 챔버입니다.
  먼저 안쪽 인자에 전역 고유 ID(`line + "_" + chamber`)를 붙입니다. 아래
  모형들이 이 ID에 기댑니다.
- **교차(crossed).** 같은 챔버가 모든 라인에 쓰입니다. 그림은 여전히 중첩
  모양으로 그려지지만, 한 챔버가 여러 바깥 수준 아래에 나타나므로 캡션에
  밝힙니다. 모형은 "라인 안의 챔버"가 아니라 교차 `C(line) * C(chamber)`로
  세웁니다.
- **부분 교차(partially crossed).** 비어 있는 조합이 실제로 없는 것인지,
  조인이 실패한 것인지 확인합니다.

### 4. 연속형 인자는 보기 전에 경계를 정해 구간화하기

```python
edges = [-np.inf, 200, 400, np.inf]        # 공정 지식에서: PM 주기, 규격, 레시피 변경
labels = ["0-200h", "200-400h", ">400h"]
df["pm_bin"] = pd.cut(df["hours_since_pm"], edges, labels=labels, right=True)
```

경계의 출처는 이 순서로 고릅니다. 공정 지식(규격 한계, PM 주기, 레시피
변경)이 먼저이고, 그다음 분위수(`pd.qcut`, n이 같도록), 마지막이 등간격입니다.
경계와 닫힌 쪽을 캡션에 적습니다. 차이가 보일 때까지 경계를 옮기는 것은 숨은
다중비교입니다. *확인* 절의 연속형 인자 검정에는 경계가 없으므로, 구간으로
본 패턴은 그 검정으로 확인합니다.

이미 몇 가지 값만 반복되는 수치형 인자(설정값, 슬롯 번호)는 구간화할 필요가
없습니다. 그 값들을 수치 순서로 정렬해 수준으로 쓰고, 칸 레이블에 단위를
적습니다. 같은 인자를 수치로 검정하는 방법은 `discrete-numeric.md`에 있습니다.

### 5. 빈 칸까지 포함해 칸마다 n 세기

```python
responses = ["thickness", "uniformity"]
factors = ["line", "chamber", "pm_bin"]
used = df.dropna(subset=responses)         # 쌓는 모든 패널에 같은 행
print(f"rows with every response: {len(used)} of {len(df)}")

counts = used.groupby(factors, observed=True).size().rename("n")
pairs = used[["line", "chamber"]].drop_duplicates()      # 중첩을 반영한 격자
bins = pd.DataFrame({"pm_bin": pd.Categorical(labels, categories=labels, ordered=True)})
grid = (pairs.merge(bins, how="cross")
             .merge(counts.reset_index(), on=factors, how="left")
             .fillna({"n": 0}))
print(grid.query("n < 5"))                 # 이 칸은 점만 그리거나 구간을 합침
```

중첩된 인자에 `groupby(..., observed=False)`로 격자를 만들지 마세요. 모든
라인과 모든 챔버를 교차시켜, 있을 수 없는 칸(L1 × C21)을 빈 칸으로 보고합니다.

## 칸별 통계량 — 보고하는 숫자

JMP는 분위수를 (n+1)p 위치에 두며, 이는 Hyndman–Fan 6형입니다. NumPy의
`method="weibull"`도 같은 규칙입니다. 이 일치는 공식에서 추론한 것이고, JMP
문서가 numpy를 언급하지는 않습니다. pandas `.quantile()`, matplotlib/seaborn,
Plotly는 기본으로 다른 규칙을 씁니다. 차이는 n이 작을 때만 보이지만, 그때는
보고한 Q1이 JMP 값과 어긋납니다. 보고용 표는 직접 계산합니다:

```python
def box_stats(s):
    v = s.dropna().to_numpy()
    q1, med, q3 = np.quantile(v, [0.25, 0.5, 0.75], method="weibull")  # JMP의 (n+1)p 규칙
    iqr = q3 - q1
    inside = v[(v >= q1 - 1.5 * iqr) & (v <= q3 + 1.5 * iqr)]
    return pd.Series({"n": len(v), "q1": q1, "median": med, "q3": q3,
                      "mean": v.mean(), "whisker_lo": inside.min(),
                      "whisker_hi": inside.max(), "n_outside": len(v) - len(inside)})

long = used.melt(id_vars=factors, value_vars=responses,
                 var_name="response", value_name="value")
stats = (long.groupby(["response", *factors], observed=True)["value"]
             .apply(box_stats).unstack())
```

본문의 모든 숫자는 이 표에서 가져오고, 이 표는 차트의 표 보기(table view)도
겸합니다. Plotly 레시피는 원자료로 Plotly가 박스를 직접 계산하게(5형) 두므로,
n이 작으면 Plotly의 박스가 이 표와 조금 다를 수 있습니다.

수염 밖의 점을 고를 때는 박스를 그리는 쪽의 규칙을 넘깁니다:

```python
def beyond_whiskers(s, method):
    q1, q3 = np.quantile(s, [0.25, 0.75], method=method)
    iqr = q3 - q1
    return (s < q1 - 1.5 * iqr) | (s > q3 + 1.5 * iqr)
```

## 헤더 배치 — 칸 순서와 헤더 칸

모든 출력이 같은 헤더를 그리므로, 칸 순서와 헤더 칸을 한 번만 정해 둡니다:

```python
names = {"line": "Line", "chamber": "Chamber", "pm_bin": "Hours since PM"}   # 헤더 줄 제목

# 칸마다 x 위치 하나, 계층 순서대로. 헤더와 박스가 같이 씁니다.
leaves = (used.groupby(factors, observed=True).size().rename("n").reset_index()
              .sort_values(factors).reset_index(drop=True))
leaves["path"] = leaves[factors].astype(str).agg(" › ".join, axis=1)
plot_df = used.merge(leaves, on=factors, validate="many_to_one")   # 모든 행에 path와 n을 붙임
order = list(leaves["path"])

def spans(depth):
    """One header cell per run of adjacent leaves that share levels 0..depth."""
    key = leaves[factors[: depth + 1]].astype(str).agg("|".join, axis=1)
    run = (key != key.shift()).cumsum()
    return (leaves.reset_index().groupby(run)
                  .agg(x0=("index", "min"), x1=("index", "max"), label=(factors[depth], "first")))

nf, leaf_h = len(factors), 1.6          # 헤더 줄 높이(데이터 단위); 칸 줄에는 범위와 n
top = nf - 1 + leaf_h

def header_rows():
    """(depth, y0, height) per factor, outermost on top."""
    return [(d, 0, leaf_h) if d == nf - 1 else (d, top - d - 1, 1) for d in range(nf)]
```

- `leaves`가 계층 순서로 정렬한 x 순서를 한 번에 정합니다. 아래의 모든 그림은
  칸 *i*를 x = *i*에 놓습니다. 순서형 범주로 만든 구간은 알파벳 순이 아니라 범주
  순서대로 정렬됩니다.
- 행이 하나도 없는 칸은 위치를 받지 못합니다. 빈 칸도 보여야 한다면(400 h를 넘겨
  돌아 본 적이 없는 챔버 등) 5단계의 격자에서 n = 0으로 추가합니다.
- `spans(d)`는 앞의 d + 1 단계가 같은 인접 칸들의 묶음마다 헤더 칸 하나를
  돌려줍니다. 그래서 교차 인자는 하나로 합쳐지지 않고 (바깥, 안쪽) 쌍마다 칸을
  하나씩 받습니다.
- 헤더 줄 높이는 데이터 단위입니다. 바깥 인자마다 1, 칸 줄은 범위와 n을 담느라
  1.6입니다.

## Plotly — 기본 레시피

기본 도구는 Plotly입니다. 위의 그리기 규칙과 인터랙티브 요건을 지키면 다른
라이브러리나 언어도 똑같이 쓸 수 있습니다(§ 다른 라이브러리와 언어).

배치:
- **헤더 → 1행**, 빈 서브플롯입니다. 헤더 칸은 그 서브플롯의 데이터 단위로 그린 도형과 주석이라, 폭이 바뀌어도 자기 칸 위에 머뭅니다.
- **칸 → 공유 x축의 범주 하나씩**, 헤더 순서대로. 라벨은 헤더가 맡으므로 눈금 라벨은 끕니다.
- **응답 → 2행부터**, 행마다 자기 y축.

```python
import html, json
import plotly.graph_objects as go
from plotly.subplots import make_subplots

BASE, ACCENT, INK = "#0072B2", "#E69F00", "#262626"    # Okabe-Ito 파랑 / 주황; 중립 잉크색
keys = list(dict.fromkeys(leaves[factors[-1]].astype(str)))   # 칸 라벨, 들어가지 않으면 번호로
small = "<br><span style='font-size:10px;color:#666'>{}</span>"
fig = make_subplots(rows=1 + len(responses), cols=1, shared_xaxes=True, vertical_spacing=0.02,
                    row_heights=[32 * top] + [300] * len(responses))
cells = []                             # 페이지가 칸 폭에 맞출 헤더 글자
for d, y0, h in header_rows():         # 1행: 헤더, 그 서브플롯의 데이터 단위로 그림
    leaf, f = d == nf - 1, factors[d]
    for s in spans(d).itertuples():
        fig.add_shape(type="rect", xref="x", yref="y", line_width=0, layer="below",
                      x0=s.x0 - 0.47, x1=s.x1 + 0.47, y0=y0 + 0.05, y1=y0 + h - 0.05,
                      fillcolor="#e4e4e4" if d == 0 else "#f0f0f0")
        cell = {"k": len(fig.layout.annotations), "label": str(s.label), "span": int(s.x1 - s.x0 + 1)}
        if leaf:
            cell.update(leaf=1, n=int(leaves["n"][s.x0]), path=order[s.x0],
                        num=str(keys.index(str(s.label)) + 1))
        cells.append(cell)
        fig.add_annotation(xref="x", yref="y", x=(s.x0 + s.x1) / 2, y=y0 + h / 2,
                           text=html.escape(cell["label"]) + (small.format(f"n={cell['n']}") if leaf else ""),
                           showarrow=False, font=dict(size=12, color="#1a1a1a"))
    cells.append({"k": len(fig.layout.annotations), "label": names[f], "name": 1})
    fig.add_annotation(xref="paper", yref="y", x=0, y=y0 + h / 2, xanchor="right", xshift=-8,
                       text=html.escape(names[f]), showarrow=False, font=dict(size=12, color="#666"))
fig.update_yaxes(range=[0, top], visible=False, fixedrange=True, row=1, col=1)

bounds = {d: spans(d)["x1"].to_numpy()[:-1] + 0.5 for d in range(nf - 1)}
for r, resp in enumerate(responses, start=2):                    # 2행부터: 응답마다 한 행
    flag = plot_df.groupby("path")[resp].transform(beyond_whiskers, method="hazen")  # Plotly의 규칙
    fig.add_trace(go.Box(                                        # 1. 모든 점, 박스는 숨김
        x=plot_df["path"], y=plot_df[resp], showlegend=False, hoveron="points",
        boxpoints="all", jitter=0.6, pointpos=0, line=dict(width=0), fillcolor="rgba(0,0,0,0)",
        selectedpoints=np.flatnonzero(flag.to_numpy()),
        selected=dict(marker=dict(color=ACCENT, size=8, opacity=0.95)),
        unselected=dict(marker=dict(color=BASE, size=5, opacity=0.45))), row=r, col=1)
    boxed = plot_df[plot_df["n"] >= 5]                           # 5 미만은 점만
    for color, width in [("rgba(255,255,255,0.9)", 3), (INK, 1.1)]:   # 2. 헤일로, 3. 맨 위에 박스
        fig.add_trace(go.Box(
            x=boxed["path"], y=boxed[resp], showlegend=False, hoveron="boxes",
            boxpoints="outliers", marker=dict(opacity=0), line=dict(color=color, width=width),
            fillcolor="rgba(0,0,0,0)", hoverinfo="skip" if color != INK else None), row=r, col=1)
    for d, xs in bounds.items():                                 # 바깥 경계는 진하게, 안쪽은 옅게
        for b in xs:
            fig.add_shape(type="line", xref="x", yref=f"y{r} domain", x0=b, x1=b, y0=0, y1=1,
                          layer="below", line=dict(color="#a8a8a8" if d == 0 else "#e0e0e0",
                                                   width=1.5 if d == 0 else 1))
    fig.update_yaxes(title_text=resp, row=r, col=1)

fig.update_xaxes(type="category", categoryorder="array", categoryarray=order,
                 range=[-0.5, len(order) - 0.5], fixedrange=True,   # 끌면 y만 바뀜
                 showticklabels=False, showgrid=False)
note = "dark box over the points · orange = beyond the 1.5×IQR whiskers"
fig.update_layout(template="plotly_white", boxmode="overlay",
                  height=32 * top + 300 * len(responses) + 110, margin=dict(l=110, r=10, t=70, b=20),
                  title=dict(text=f"{' / '.join(responses)} by {' › '.join(factors)}<br><sup>{note}</sup>",
                             yref="container", y=1, yanchor="top", pad=dict(t=20)))

# 페이지는 열릴 때와 폭이 바뀔 때마다 헤더를 그림 폭에 맞춥니다. 칸보다 긴 라벨은 "…"로
# 줄이고, 호버하면 전체가 보입니다. 칸 줄 셀은 호버하면 경로와 n이 나옵니다. 칸 라벨이
# 들어가지 않으면 1, 2, 3으로 바꾸고 제목에 풀어 씁니다. 560 px 미만에서는 제목이 줄을
# 바꾸고 왼쪽 여백이 줄어듭니다.
js = lambda o: json.dumps(o, ensure_ascii=False).replace("</", "<\\/")
legend = f"{names[factors[-1]]}: " + " · ".join(f"{i + 1} = {k}" for i, k in enumerate(keys))
titles = [fig.layout.title.text,
          f"{' / '.join(responses)}<br>by {' › '.join(factors)}<br><sup>{note.replace(' · ', '<br>')}</sup>"]
post = """
const gd = document.getElementById('{plot_id}'), NL = __NL__;
const cells = __CELLS__, titles = __TITLES__, legend = __LEGEND__;
const esc = s => String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
const small = s => "<br><span style='font-size:10px;color:#666'>" + s + "</span>";
const ctx = document.createElement('canvas').getContext('2d');
ctx.font = '12px "Open Sans", verdana, arial, sans-serif';          // Plotly 기본 글꼴
const cut = (s, w) => {                                               // w px에 들어가게 "…"로 줄임
  if (ctx.measureText(s).width <= w) return s;
  while (s && ctx.measureText(s + '…').width > w) s = s.slice(0, -1).trimEnd();
  return s + '…';
};
function fit() {
  const m = gd.clientWidth < 560, ml = m ? 72 : 110, lw = (gd.clientWidth - ml - 10) / NL;
  const num = cells.some(c => c.leaf && ctx.measureText(c.label).width > lw - 8);
  const u = {'title.text': titles[+m] + (num ? '<br><sup>' + esc(legend) + '</sup>' : ''),
             'title.font.size': m ? 14 : 17, 'margin.l': ml, 'margin.t': (m ? 96 : 70) + (num ? 18 : 0)};
  cells.forEach(c => {
    const full = c.leaf && num ? c.num : c.label, s = cut(full, c.name ? ml - 12 : c.span * lw - 8);
    u[`annotations[${c.k}].text`] = esc(s) + (c.leaf ? small(num ? c.n : 'n=' + c.n) : '');
    u[`annotations[${c.k}].hovertext`] = c.leaf ? esc(c.path) + '<br>n=' + c.n : s !== full ? esc(full) : '';
  });
  Plotly.relayout(gd, u);
}
let raf = 0;
fit(); window.addEventListener('resize', () => { cancelAnimationFrame(raf); raf = requestAnimationFrame(fit); });
"""
post = (post.replace("__NL__", str(len(order))).replace("__CELLS__", js(cells))
            .replace("__TITLES__", js(titles)).replace("__LEGEND__", js(legend)))
page = fig.to_html(include_plotlyjs=True, post_script=post,       # plotly.js를 파일 안에
                   config={"responsive": True, "displaylogo": False})
viewport = ('<meta name="viewport" content="width=device-width, initial-scale=1">'
            "<style>@media (max-width: 560px) {.modebar-container {display: none}}</style>")
with open("nested_box.html", "w", encoding="utf-8") as fh:   # 이 태그가 없으면 휴대폰이 페이지를 축소함
    fh.write(page.replace("<head>", "<head>" + viewport, 1))
```

- 범주 축에서 범주 *i*는 x = *i*에 놓입니다. 칸 x0..x1을 덮는 헤더 칸은
  x0 − 0.5부터 x1 + 0.5까지이고, 틈을 두려고 조금 안쪽으로 그립니다.
- n은 각 칸 헤더의 범위 아래에 있어 호버하지 않아도 보입니다. 박스에 호버하면
  칸 경로와 Plotly 자체 사분위수가 나옵니다. 표와 맞추는 문제는 위의 설명을
  보세요.
- 응답 행마다 트레이스가 셋이고, 나중 트레이스가 위에 그려집니다. 첫째는 박스를
  숨긴 채 점을 담고, 둘째는 넓은 흰 박스(헤일로), 셋째가 잉크색 박스입니다.
  n < 5인 칸은 점만 그립니다.
- 박스 트레이스는 `boxpoints="outliers"`에 보이지 않는 마커를 씁니다.
  `boxpoints=False`로 두면 Plotly가 수염을 최솟값과 최댓값까지 늘립니다.
- 점 트레이스는 `selectedpoints`로 강조할 점에 다른 색과 크기를 줍니다. 강조는
  Plotly의 규칙(`"hazen"`)으로 골라서, 강조한 점이 수염 안에 놓이지 않습니다.
- 값 축의 확대·축소는 켜 둡니다. x에 `fixedrange=True`를 주면 끌어도 y만 바뀌어
  헤더가 박스에서 어긋나지 않고, 헤더 행은 양방향으로 고정됩니다. 더블클릭이나
  두 번 탭하면 처음 범위로 돌아갑니다.
- 극단값 몇 개가 패널을 납작하게 만들면, 그 행의 처음 y 범위를 강건한 분위수로
  정하고(`fig.update_yaxes(range=[lo, hi], row=r)`) 범위 밖 점이 몇 개인지
  캡션에 적습니다. Plotly는 현재 범위 밖의 점을 흔적 없이 빼므로, 읽는 사람이
  축소해야 보입니다.
- **네트워크 없이 열리는 파일 하나.** `include_plotlyjs=True`는 plotly.js(~4.8 MB)를
  파일 안에 넣습니다. `"cdn"`으로 두면 파일은 ~200 KB지만 열 때 plotly.js를
  내려받습니다. 그러면 외부 스크립트를 막는 뷰어(많은 채팅·파일 미리보기 앱)나
  네트워크가 없는 기기에서는 빈 페이지나 "Script error"가 뜹니다. `"cdn"`은 웹
  호스트에서 서비스하고 일반 브라우저로 여는 페이지에만 씁니다.
- **큰 파일 미리보기.** 일부 미리보기, 특히 휴대폰 앱은 수 MB짜리 HTML 파일을
  그리지 않고 소스 코드로 보여 줍니다. 처음 볼 때는 PNG를 보내고, 인터랙티브
  버전은 읽는 사람의 브라우저가 열 수 있는 곳에 HTML을 올려 둡니다.
- **긴 라벨.** `post_script`가 현재 폭에서 헤더 라벨마다 칸 폭과 비교해, 들어가지
  않으면 "…"로 줄입니다. 주석의 `hovertext`에 전체 라벨이 있어 호버하면 보이고,
  칸 줄 셀은 언제나 호버하면 경로와 n이 나옵니다. 왼쪽 열의 인자 이름도 같은
  방식으로 여백에 맞춰 줄입니다.
- **휴대폰.** viewport 태그가 없으면 휴대폰이 페이지 전체를 축소합니다. 칸 라벨이
  들어가지 않으면 칸 줄에 1, 2, 3과 그 아래 n을 보이고, 번호의 뜻은 제목에 풀어
  씁니다. 560 px 미만에서는 제목이 줄을 바꾸고, 도구 막대는 제목을 가리므로
  숨깁니다.
- 교차된 안쪽 인자도 레시피는 같습니다. 같은 챔버 이름이 모든 라인 아래에
  나오므로 캡션에 밝힙니다.

## 정적 그림 — matplotlib

결과물이 꼭 정적 이미지여야 할 때만 씁니다. 위 헤더 배치의 `leaves`, `spans()`,
`header_rows()`를 그대로 씁니다.

```python
import matplotlib.pyplot as plt
import matplotlib.patheffects as pe
from matplotlib.patches import Rectangle

BASE, ACCENT = "#0072B2", "#E69F00"
halo = [pe.withStroke(linewidth=2.8, foreground="white")]
ink = dict(color="0.15", linewidth=1.0, path_effects=halo)
rng = np.random.default_rng(0)                       # 지터 고정, 다시 돌려도 같게

fig, axes = plt.subplots(1 + len(responses), 1, sharex=True,
                         figsize=(max(6, 0.8 * len(order) + 1.6), 0.3 * top + 2.6 * len(responses)),
                         gridspec_kw=dict(height_ratios=[0.3 * top] + [2.6] * len(responses), hspace=0.05))
hax = axes[0]                                        # 헤더: x를 공유하는 별도 축
hax.set(xlim=(-0.5, len(order) - 0.5), ylim=(0, top))
hax.axis("off")
texts = []                                           # (글자, 전체 라벨, 덮는 칸 수, 깊이)
for d, y0, h in header_rows():
    leaf = d == nf - 1
    for s in spans(d).itertuples():
        hax.add_patch(Rectangle((s.x0 - 0.47, y0 + 0.05), s.x1 - s.x0 + 0.94, h - 0.1,
                                facecolor="0.89" if d == 0 else "0.94", edgecolor="none"))
        mid = (s.x0 + s.x1) / 2
        texts.append((hax.text(mid, y0 + h / 2 + (0.22 if leaf else 0), str(s.label),
                                ha="center", va="center", fontsize=9), str(s.label), s.x1 - s.x0 + 1, d))
        if leaf:
            hax.text(mid, y0 + h / 2 - 0.38, f"n={leaves['n'][s.x0]}",
                     ha="center", va="center", fontsize=7.5, color="0.4")
    hax.annotate(names[factors[d]], (-0.5, y0 + h / 2), xytext=(-6, 0), textcoords="offset points",
                 ha="right", va="center", fontsize=9, color="0.4", annotation_clip=False)

boxed = list(leaves.index[leaves["n"] >= 5])         # 5 미만은 점만
for ax, resp in zip(axes[1:], responses):
    vals = [plot_df.loc[plot_df["path"] == p, resp].to_numpy() for p in order]
    for x, v in enumerate(vals):                     # 1. 모든 점; 수염 밖은 강조색
        out = beyond_whiskers(v, method="linear")    # matplotlib의 분위수 규칙
        jx = x + rng.uniform(-0.22, 0.22, len(v))
        ax.scatter(jx[~out], v[~out], s=14, color=BASE, alpha=0.45, linewidths=0, zorder=1)
        ax.scatter(jx[out], v[out], s=26, color=ACCENT, alpha=0.95, linewidths=0, zorder=2)
    ax.boxplot([vals[x] for x in boxed], positions=boxed, widths=0.55, showfliers=False,
               manage_ticks=False, boxprops=ink, whiskerprops=ink, capprops=ink,
               medianprops={**ink, "linewidth": 1.8}, zorder=3)   # 2. 맨 위에 박스, 헤일로와 함께
    for d in range(nf - 1):                          # 바깥 경계는 진하게, 안쪽은 옅게
        for b in spans(d)["x1"].to_numpy()[:-1] + 0.5:
            ax.axvline(b, color="0.66" if d == 0 else "0.88", linewidth=1.2 if d == 0 else 0.8, zorder=0)
    ax.set_ylabel(resp)
    ax.tick_params(axis="x", bottom=False, labelbottom=False)
    ax.grid(axis="y", color="0.93", zorder=0)
    ax.spines[["top", "right"]].set_visible(False)
hax.set_title(f"{' / '.join(responses)} by {' › '.join(factors)}", loc="left", fontsize=11, pad=4)
fig.align_ylabels(axes[1:])

fig.canvas.draw()                                    # 한 번 배치한 뒤 칸보다 긴 라벨을 줄임
r = fig.canvas.get_renderer()
unit = np.diff(hax.transData.transform([(0, 0), (1, 0)])[:, 0])[0]   # 칸 하나의 폭(픽셀)
cut = []
for text, full, span, d in texts:
    room, s = (span - 0.06) * unit - 4, full          # 회색 칸 폭에서 여백을 조금 뺌
    while s and text.get_window_extent(r).width > room:
        s = s[:-1].rstrip()
        text.set_text(s + "…")
    if s != full:
        cut.append(f"{names[factors[d]]}: {s}… = {full}")
if cut:                                              # PNG에는 호버가 없으니 그림 아래에 풀어 씀
    axes[-1].text(0, -0.04, "\n".join(dict.fromkeys(cut)), transform=axes[-1].transAxes,
                  ha="left", va="top", fontsize=7.5, color="0.35")
fig.savefig("nested_box.png", dpi=200, bbox_inches="tight")
```

- 헤더는 패널과 x를 공유하는 별도 축이라, 그림 크기가 바뀌어도 헤더 칸이 박스와
  맞습니다. `200-400h` 같은 범위 라벨이 칸에 들어가도록 그림 폭을 칸당 ~0.8 in로
  잡습니다.
- 점을 먼저 깔고(`zorder` 1, 2) 박스를 맨 위에 그립니다(`zorder=3`). 흰
  `path_effects` 선이 헤일로입니다.
- 산점도가 이미 모든 점을 그리므로 `showfliers=False`로 matplotlib 자체 이상점
  표시를 숨깁니다. 강조는 matplotlib의 규칙(`"linear"`)으로 고릅니다.
- `manage_ticks=False`는 `boxplot`이 x축 라벨을 바꾸지 못하게 합니다. 라벨은
  헤더가 맡습니다.
- 라벨은 `fig.canvas.draw()` 뒤에 재므로, 실제 글꼴과 그림 크기에 맞게 줄어듭니다.
  줄인 라벨은 "…"로 끝나고, 그림 아래 메모에 전체 글자가 나옵니다.
  `bbox_inches="tight"`가 메모까지 PNG에 담습니다. 한 줄에서 줄인 라벨 두 개가
  같아지면 그림 폭을 넓힙니다.
- PNG는 범위를 바꿀 수 없습니다. 극단값 몇 개가 패널을 납작하게 만들면 그 행의
  범위를 직접 정하고(강건한 분위수로 `ax.set_ylim`) 범위 밖 점의 수를 캡션에
  적습니다. 읽는 사람이 범위를 바꿔 봐야 한다면 Plotly나 HTML 버전도 함께
  넘깁니다.
- 박스는 matplotlib의 분위수 규칙을 씁니다. 숫자는 그림이 아니라 `stats` 표에서
  가져와 보고합니다.

## 다른 라이브러리와 언어

도구가 바뀌어도 차트는 같고, 코드만 바뀝니다. 무엇으로 그리든 위의 여섯 가지
그리기 규칙과 `interactive-charts.md`의 인터랙티브 요건을 지킵니다. 어느
도구에서나 일은 같은 방식으로 나뉩니다:
- **분석 코드에서 계산:** `leaves`, `spans()`, `header_rows()`, `box_stats()`,
  `beyond_whiskers()`의 강조 표시. 이것을 데이터로 차트에 넘깁니다. 도구 자체의
  분위수 규칙이 표와 다르거나 알 수 없으면, 박스를 `box_stats()`로 그리고
  강조는 `"weibull"`로 고릅니다.
- **헤더는 그림 위의 별도 패널**이고, 그림과 x 척도를 공유합니다. 칸마다
  사각형 하나와 글자 하나를 칸 x0..x1 위에 그리고, 인자 이름은 왼쪽에 둡니다.
  들어가지 않는 글자는 "…"로 줄이고, 전체 글자는 그 칸의 툴팁에 넣습니다. 칸 줄
  셀의 툴팁에는 경로와 n도 넣습니다.
- **패널:** 모든 점을 흩뿌려 그리고 수염 밖은 강조색으로, 그 위에 헤일로를 깐
  박스를 그립니다. 응답마다 자기 y축을 가진 패널 하나, 바깥 경계에는 진한
  구분선, 안쪽 경계에는 옅은 구분선.
- **상호작용:** 확대·축소와 이동은 값 축에만, 툴팁은 점, 박스, 헤더 칸에.

`html-svg-charts.md`는 이 모두를 작은 HTML 페이지 하나로 직접 만듭니다. Bokeh,
Altair, D3, ECharts, R에서는 같은 부품이 그 라이브러리의 사각형, 글자, 산점,
선 표시가 됩니다. 미리 계산한 통계량을 받는 박스 표시가 없는 라이브러리에서는
박스를 사각형과 선으로 하나씩 그립니다.

### 라이브러리로 안 되는 것

어떤 라이브러리로도 안 되는 기능이 필요할 때가 있습니다. 직접 만든 페이지에서
시작해 필요한 것만 더합니다:
- **범위 직접 입력.** 응답마다 화면 범위를 정하는 최솟값·최댓값 입력칸. 범위를
  바꿔도 화면만 바뀌고 통계값은 그대로입니다.
- **경계 편집.** 구간 경계를 정하는 숫자 입력 두 개. 점을 JSON으로 넘기고, 구간과
  박스 통계량은 페이지에서 같은 6형 규칙으로 다시 계산합니다. 둘 다 숫자인지,
  관측 범위 안인지, 경계 1 < 경계 2인지 검증합니다. 오류가 나면 마지막으로
  유효했던 차트를 그대로 두고, 차트 위 한 줄에 닫힌 쪽을 다시 밝힙니다. 편집
  가능한 경계는 *민감도*를 보여 주는 용도이고, 보고서에는 여전히 보기 전에 정한
  경계를 씁니다.
- **어두운 테마.** 배경, 잉크색, 헤일로를 함께 바꾸는
  `prefers-color-scheme: dark` 블록.

페이지는 과제마다 생성하고(스타일은 `rca-reporting.md` § 7b), 템플릿을 번들하지
않습니다.

## 두 번째 응답 쌓기

- **칸은 같게, y축은 따로.** 응답마다 패널을 하나씩 두고, 한 패널에 두 번째
  y축을 두지 않습니다. 이중 축에서는 눈금 선택이 일치나 불일치를 만들어 냅니다.
- **같은 행.** 쌓는 응답 중 하나라도 빠진 행은 함께 제외하고, 남은 행 수를
  보고합니다. 그러면 n은 칸마다 숫자 하나입니다. 한 응답이 빠진 행을 꼭
  남겨야 한다면 패널마다 n을 표시합니다.
- **색.** 응답 이름은 y축 제목이 밝히므로 모든 패널이 기본색 하나를 함께 써도
  됩니다. 그래야 강조색을 수염 밖 점에만 쓸 수 있습니다.
- **쌓아서 보이는 것**은 응답들이 같은 칸에서 나빠지는지입니다. 같은 칸이면
  공통 메커니즘을 점검할 후보이고, 다른 칸이면 별개의 문제일 가능성이 큽니다.
  응답끼리 상관이 강하면(먼저 Spearman ρ 확인) 둘 다 이동한 것은 발견 두 개가
  아니라 하나입니다.
- **비교가 늘어남.** 응답이 늘 때마다 비교가 곱으로 늘어나므로, 응답 × 칸
  전체에 BH-FDR을 적용합니다(`rca-commonality.md`).

## 차트가 암시한 것 확인하기

### 분산성분 — 어느 단계가 변동을 가지는가

```python
import statsmodels.formula.api as smf

# 수준이 적은(< ~5) 바깥 인자: 고정. 안쪽 인자(고유 ID): 랜덤.
m = smf.mixedlm("thickness ~ C(line)", used, groups=used["chamber"]).fit(reml=True)
vc = pd.Series({"chamber within line": float(m.cov_re.iloc[0, 0]),
                "within leaf": float(m.scale)})
print((100 * vc / vc.sum()).round(1))
print(m.summary().tables[1])   # 라인 효과를 챔버 간 퍼짐에 비춰 판단

# 바깥 수준이 많을 때: 둘 다 랜덤 (바깥 수준이 2–3개면 수렴하지 않음)
m2 = smf.mixedlm("thickness ~ 1", used, groups=used["line"], re_formula="1",
                 vc_formula={"chamber": "0 + C(chamber)"}).fit(reml=True)
# 바깥: m2.cov_re   바깥 안의 안쪽: m2.vcomp   잔차: m2.scale
```

바깥 인자는 칸 안 잔차가 아니라 *안쪽 단위 사이의* 변동에 비춰 판단합니다.
잔차에 비춰 검정하면 유사반복(pseudo-replication)입니다. 라인의 반복 단위는
로트가 아니라 챔버이기 때문입니다. 라인당 챔버가 두 개인 모의 데이터에서
일반 ANOVA는 라인 효과를 p < 0.001로 냈지만, 혼합 모형은 p ≈ 0.3이었습니다.
라인당 챔버 두 개로는 라인 효과와 챔버 간 퍼짐을 구분할 수 없으며, 보고서에
그 점을 밝혀야 합니다. 바깥 수준당 안쪽 단위가 ~5개 미만이면 분산성분 자체도
거칠므로, 기술적인 값으로만 인용합니다.

### 중첩 모형 — 연속형 인자는 연속형으로

```python
from statsmodels.stats.anova import anova_lm

steps = {
    "line":                       "thickness ~ C(line)",
    "+ chamber within line":      "thickness ~ C(chamber)",   # 고유 ID라 이미 라인을 포함
    "+ hours_since_pm":           "thickness ~ C(chamber) + hours_since_pm",
    "+ slope per chamber":        "thickness ~ C(chamber) * hours_since_pm",
}
fits = [smf.ols(f, used).fit() for f in steps.values()]
table = anova_lm(*fits)
table.index = list(steps)
print(table.round(4))
```

- 각 행은 한 단계를 바로 앞 단계와 비교하며, 중첩에 맞는 자유도를 씁니다.
  `C(line) + C(chamber)`를 한 식에 쓰면 계수 행렬이 랭크 부족이 되어 자유도를
  잘못 셉니다.
- 마지막 단계, 즉 연속형 인자 원값에 대한 챔버별 기울기는 차트의 범위가 보여 준
  것의 구간 없는 버전입니다. 이것이 유의하지 않으면 구간으로 본 패턴은 경계가
  만든 것입니다.
- 이 F 검정은 라인 안의 효과에는 괜찮습니다. 라인 효과 자체에는 위의 혼합
  모형을 씁니다.

### 칸 비교

```python
from statsmodels.stats.multicomp import pairwise_tukeyhsd

leaf = used[["line", "chamber", "pm_bin"]].astype(str).agg(" › ".join, axis=1)
tk = pairwise_tukeyhsd(used["thickness"], leaf, alpha=0.05)
res = pd.DataFrame(tk.summary().data[1:], columns=tk.summary().data[0])
print(res[res["reject"]].sort_values("p-adj").head(10).to_string(index=False))
```

- **어떤 검정.** Tukey HSD는 칸이 대략 정규이고 퍼짐이 비슷하다고 가정합니다.
  치우치거나 잘린 응답에는 Steel-Dwass(`scikit_posthocs.posthoc_dscf`)를 씁니다.
- **분할이 더 있으면.** 응답이나 분할을 여러 개 봤다면 그 전체에 BH-FDR을
  적용합니다.

### 시간 순서

칸 간 차이가 시기 차이일 수 있습니다. 예를 들어 어떤 챔버가 주로 한 달에만
돌았을 수 있습니다. 인자 효과라고 말하기 전에, 의심 칸으로 색을 나눠 응답을
시간 순으로 그려 봅니다:

```python
import plotly.express as px

suspect = (used["chamber"] == "C22") & (used["pm_bin"] == ">400h")
px.scatter(used.assign(group=np.where(suspect, "C22 > 400h", "other")),
           x="date", y="thickness", color="group", opacity=0.6).show()
```

조치하기 전에 홀드아웃 로트나 계획된 실험으로 확인합니다(`rca-causal-analysis.md`,
`rca-d5-verification.md`).

## 함정

| 함정 | 무엇이 잘못되나 | 막는 법 |
|---|---|---|
| 보고 나서 구간 경계 조정 | 숨은 다중비교가 발견으로 통과됨 | 공정 지식으로 경계 설정; 연속형 인자 검정 |
| 교차 인자를 중첩으로 그림 | 한 챔버가 여러 열로 쪼개져 다른 단위처럼 읽힘 | 교차표 확인(3단계) |
| 중복 단위 | n이 부풀고 박스가 좁아짐 | 단위 키로 중복 제거; 행 수 전후 보고 |
| 점 없이 박스만 그림 | n, 빈 구간, 뭉침, 두 번째 봉우리가 사라짐 | 모든 점을 그림(그리기 규칙) |
| 수준을 눈금 라벨이나 패널 제목으로만 적음 | 읽는 사람이 박스마다 경로를 맞춰 봐야 하고, 세 번째 단계는 들어갈 자리가 없음 | 그림 위에 쌓은 헤더(헤더 배치), 어떤 도구에서든 |
| 긴 라벨이 겹치거나 잘림 | 이웃 칸 라벨이 이어져 보이거나, 수준을 구분하는 부분이 사라짐 | "…"로 줄이고, 전체 글자는 호버로, PNG면 그림 아래 메모로 |
| 헤더 칸을 박스와 따로 배치함 | 정렬하거나 칸이 빠지면 라벨이 엉뚱한 박스 위에 놓임 | `leaves` 표 하나로 둘 다 그림 |
| 같은 색 박스 위에 점을 덮어 그림 | 점이 빽빽하면 박스와 중앙값이 묻힘 | 점을 먼저, 박스는 위에 대비되는 잉크색과 헤일로로 |
| 상호작용 차트에서 값 축을 고정함 | 빽빽한 칸이나 꼬리를 다시 그리지 않고는 볼 수 없음 | 값 축은 확대·축소할 수 있게 두고, 범주 축만 고정 |
| 박스와 다른 분위수 규칙으로 강조 대상을 고름 | 강조한 점이 수염 안에 놓임 | 그리는 도구의 규칙으로 고름(그리기 규칙 표) |
| 극단값 하나가 축을 정함 | 나머지 박스가 모두 납작해짐 | 강건한 y 범위; 범위 밖 점은 가장자리에 고정 |
| 아주 작은 칸 | 점 3개짜리 박스가 300개짜리처럼 단단해 보임 | 모든 박스 아래 n; 5 미만은 점만 |
| 바깥 효과를 칸 안 잔차로 검정 | 유사반복, p가 지나치게 작음 | 안쪽 인자를 랜덤으로 둔 혼합 모형 |
| 중첩 인자에 `observed=False` | 있을 수 없는 칸이 빈 칸으로 보고됨 | 중첩을 반영한 격자(5단계) |
| 두 응답을 이중 y축에 | 눈금 선택이 일치를 만들어 냄 | 응답마다 패널 하나 |
| 칸이 ~40개 초과 | 아무것도 읽히지 않음 | 먼저 선별; 수준 병합; 바깥 인자로 분할 |
| 기본 분위수 규칙 | n이 작으면 Q1/Q3가 JMP와 다름 | `method="weibull"` 표 |

## 도구 대응 — JMP와 Python

| 단계 | JMP | Python |
|---|---|---|
| 인자 조인 | Tables > Join, 또는 Virtual Join | `pd.merge(..., validate="many_to_one")` |
| 중첩 vs 교차 | Tabulate | `pd.crosstab` |
| 연속형 인자 구간화 | Cols > Utilities > Make Binning Formula | `pd.cut`, `pd.qcut` |
| 그리기 | Variability / Attribute Gauge Chart (Show Box Plots); Graph Builder의 Group X | 기본은 Plotly, 그리기 규칙을 지키는 어떤 인터랙티브 도구든, 정적 그림은 matplotlib(모두 계층 헤더) |
| 분산성분 | Variability Chart > Variance Components | `smf.mixedlm` |
| 검정 | Fit Model; Fit Y by X > Compare Means | `smf.ols` + `anova_lm`, `pairwise_tukeyhsd` |
