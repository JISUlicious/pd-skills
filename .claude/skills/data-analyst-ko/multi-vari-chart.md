# 멀티바리 차트 — 인자 계층별 중첩 박스플롯

응답 하나를 범주형 인자의 계층(바깥 → 안쪽)으로 나누고, 가장 안쪽 칸마다
박스를 하나씩 그린 뒤 인자 수준을 층층이 쌓은 라벨로 적는 차트입니다.
품질공학에서는 **멀티바리 차트(multi-vari chart)**라고 부릅니다(Minitab:
*Stat > Quality Tools > Multi-Vari Chart*). JMP에서는 **Variability Chart**이고,
*Show Box Plots*를 켜면 박스플롯이 그려집니다. 일반 통계에서는 **중첩 박스플롯
(nested box plot)** 또는 **그룹 박스플롯(grouped box plot)**이라고 합니다. 이
차트의 역할은 *변동이 계층의 어느 단계에 있는지*를 보여 주는 것입니다. 라인
사이인지, 라인 안의 챔버 사이인지, 아니면 한 챔버 안에서 연속형 조건의 범위에
따라 생기는지를 봅니다. 모형을 적합하기 전에 그립니다.

이 차트는 검정이 아니라 관찰입니다. 박스는 변동이 어디 있는지 암시할 뿐이고,
진짜인지는 마지막의 확인 단계가 정합니다.

## 목차

- 언제 쓰는가
- 그리기 규칙 — 점은 항상
- 테이블 준비 (단위, 조인, 중첩 vs 교차, 구간화, 칸별 n)
- 칸별 통계량 — 보고하는 숫자
- Plotly — 기본 레시피
- 정적 그림 — seaborn
- 계층 헤더 HTML — 레이아웃 자체가 중요할 때
- 두 번째 응답 쌓기
- 차트가 암시한 것 확인하기 (분산성분, 중첩 모형, 칸 비교, 시간 순서)
- 함정
- 도구 대응 — JMP와 Python

## 언제 쓰는가

| 상황 | 할 일 |
|---|---|
| 범주형 인자 2–4개(하나는 구간화한 연속형이어도 됨)이고, 질문이 변동이 *어디에* 있느냐일 때 | 멀티바리 차트 |
| 후보 인자가 수십 개이고 무엇이 중요한지 모를 때 | 먼저 선별(`rca-commonality.md` 또는 `statistical-analysis.md`의 Kruskal-Wallis 선별)하고, 남은 인자로 그림 |
| 응답 vs 연속형 조건 하나이고 그룹 질문이 없을 때 | 추세선이 있는 산점도(`visualization.md`) |
| 말단 칸이 ~40개를 넘을 때 | 수준을 합치거나 빼고, 또는 가장 바깥 인자로 그림을 나눔 |
| 이동이 시간 효과일 수 있을 때 | 먼저 시간 순으로 그림. 멀티바리 차트는 시간 순서를 숨김 |

다르게 나눠 볼 때마다 비교가 하나씩 늘어납니다. 그리기 전에 계층과 구간
경계를 정하고, 시도한 분할의 수를 세어 둡니다.

## 그리기 규칙 — 점은 항상

아래 모든 레시피는 네 가지 규칙을 따릅니다.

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

강조할 점은 도구가 박스를 그릴 때 쓰는 분위수 규칙으로 골라야 합니다.
그렇지 않으면 강조한 점이 수염 안에 놓일 수 있습니다.

| 박스를 그리는 것 | 분위수 규칙 | numpy `method=` |
|---|---|---|
| JMP, 보고용 표, 직접 만든 HTML 페이지 | (n+1)p, Hyndman–Fan 6형 | `"weibull"` |
| Plotly (기본 `quartilemethod="linear"`) | np + ½, 5형 | `"hazen"` |
| matplotlib, seaborn | 1 + (n−1)p, 7형 | `"linear"` |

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

### 5. 빈 칸까지 포함해 말단 칸마다 n 세기

```python
responses = ["thickness", "uniformity"]
factors = ["line", "chamber", "pm_bin"]
used = df.dropna(subset=responses)         # 쌓는 모든 패널에 같은 행
print(f"rows with every response: {len(used)} of {len(df)}")

cells = used.groupby(factors, observed=True).size().rename("n")
pairs = used[["line", "chamber"]].drop_duplicates()      # 중첩을 반영한 격자
bins = pd.DataFrame({"pm_bin": pd.Categorical(labels, categories=labels, ordered=True)})
grid = (pairs.merge(bins, how="cross")
             .merge(cells.reset_index(), on=factors, how="left")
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
겸합니다. Plotly는 박스를 자체 규칙(5형)으로 계산하고, 2단 축에서는 미리 계산한
박스를 받지 못합니다. 그래서 n이 작으면 Plotly의 박스가 이 표와 조금 다를 수
있습니다.

수염 밖의 점을 고를 때는 박스를 그리는 쪽의 규칙을 넘깁니다:

```python
def beyond_whiskers(s, method):
    q1, q3 = np.quantile(s, [0.25, 0.75], method=method)
    iqr = q3 - q1
    return (s < q1 - 1.5 * iqr) | (s > q3 + 1.5 * iqr)
```

## Plotly — 기본 레시피

대응 방식:
- **바깥 인자 → 서브플롯 열.** 열 제목이 위에 붙습니다.
- **안쪽 인자와 구간 → 2단 `multicategory` x축.** 라벨이 JMP처럼 그림 아래에 층층이 쌓입니다.
- **응답 → 행.**

Plotly의 multicategory 축은 정확히 두 단계만 담으므로, 세 번째 단계는 열로
보내야 합니다.

```python
import plotly.graph_objects as go
from plotly.subplots import make_subplots

outer, inner, binned = "line", "chamber", "pm_bin"
plot_df = used.sort_values([outer, inner, binned]).copy()   # 축 순서 = 처음 등장한 순서
n_leaf = plot_df.groupby([outer, inner, binned], observed=True)[outer].transform("size")
plot_df["leaf"] = plot_df[binned].astype(str) + "<br>n=" + n_leaf.astype(str)

outer_levels = list(plot_df[outer].unique())
BASE, ACCENT, INK = "#0072B2", "#E69F00", "#262626"   # Okabe-Ito 파랑 / 주황; 중립 잉크색
fig = make_subplots(rows=len(responses), cols=len(outer_levels),
                    shared_yaxes=True, shared_xaxes=True,
                    column_titles=[f"{outer} = {lvl}" for lvl in outer_levels],
                    horizontal_spacing=0.02, vertical_spacing=0.06)
for r, resp in enumerate(responses, start=1):
    flag = (plot_df.groupby([outer, inner, binned], observed=True)[resp]
                   .transform(beyond_whiskers, method="hazen"))   # Plotly 자체 규칙
    for c, lvl in enumerate(outer_levels, start=1):
        in_col = (plot_df[outer] == lvl).to_numpy()
        sub = plot_df[in_col]
        x = [sub[inner].astype(str), sub["leaf"]]             # 2단 축
        fig.add_trace(go.Box(                                  # 1. 모든 점, 박스는 숨김
            x=x, y=sub[resp], showlegend=False, hoveron="points",
            boxpoints="all", jitter=0.6, pointpos=0,
            line=dict(width=0), fillcolor="rgba(0,0,0,0)",
            selectedpoints=np.flatnonzero(flag[in_col].to_numpy()),
            selected=dict(marker=dict(color=ACCENT, size=8, opacity=0.95)),
            unselected=dict(marker=dict(color=BASE, size=5, opacity=0.45)),
        ), row=r, col=c)
        for color, width in [("rgba(255,255,255,0.9)", 3), (INK, 1.1)]:   # 2. 헤일로, 3. 맨 위의 박스
            fig.add_trace(go.Box(
                x=x, y=sub[resp], showlegend=False, hoveron="boxes",
                boxpoints="outliers", marker=dict(opacity=0),  # 수염은 1.5×IQR에서 멈춤
                line=dict(color=color, width=width), fillcolor="rgba(0,0,0,0)",
                hoverinfo="skip" if color != INK else None,
            ), row=r, col=c)
    fig.update_yaxes(title_text=resp, row=r, col=1)          # 축 제목이 응답 이름을 밝힘
fig.update_xaxes(type="multicategory", fixedrange=True)   # 끌면 y만 확대·축소
fig.update_layout(template="plotly_white", height=320 * len(responses) + 80,
                  boxmode="overlay",
                  title=f"{' / '.join(responses)} by {outer} › {inner} › {binned}"
                        "<br><sup>dark box over the points · orange = beyond the 1.5×IQR whiskers</sup>")
fig.write_html("multi_vari.html", include_plotlyjs="cdn")
```

- `shared_yaxes=True`는 응답 행 안에서만 y축을 공유하므로 응답마다 자기
  눈금을 유지합니다. `shared_xaxes=True`는 말단 라벨을 맨 아래 행에 한 번만
  표시합니다.
- n은 말단 라벨에 넣어 호버 없이도 보이게 합니다. 호버에는 Plotly가 자체
  계산한 사분위수가 나오니, 위의 표와 맞추는 방법을 참고합니다.
- 패널마다 trace가 세 개이고, 나중 trace가 위에 그려집니다. 첫째는 박스를 숨긴
  점 trace, 둘째는 넓은 흰색 박스(헤일로), 셋째는 잉크색 박스입니다.
- 박스 trace는 마커를 보이지 않게 한 채 `boxpoints="outliers"`를 유지합니다.
  `boxpoints=False`로 두면 Plotly가 수염을 최솟값과 최댓값까지 늘립니다.
- 점 trace에서 강조할 점에만 다른 색과 크기를 주는 방법이 `selectedpoints`
  입니다. Plotly는 multicategory 축에서 미리 계산한 박스를 받지 못하므로, 강조
  대상은 표의 규칙이 아니라 Plotly의 규칙(`"hazen"`)으로 고릅니다.
- 값 축의 확대·축소는 켜 둡니다. 범주 x축에 `fixedrange=True`를 주면 끌어서
  확대할 때 y만 바뀌고, `shared_yaxes`가 같은 행의 패널에 함께 적용합니다.
  더블클릭하면 처음 범위로 돌아갑니다.
- 극단값 몇 개 때문에 패널이 납작해지면, 그 행의 처음 y 범위를 강건한 분위수로
  정하고(`fig.update_yaxes(range=[lo, hi], row=r)`) 범위 밖 점이 몇 개인지
  캡션에 적습니다. Plotly는 현재 범위 밖 점을 아무 표시 없이 잘라 내므로, 그
  점들은 축소해야 보입니다.
- 안쪽 인자가 교차 구조여도 레시피는 같습니다. 같은 챔버가 모든 열에
  나온다는 점을 캡션에 적습니다.

## 정적 그림 — seaborn

결과물이 반드시 정적 이미지여야 할 때만 씁니다.

```python
import seaborn as sns

import matplotlib.pyplot as plt
import matplotlib.patheffects as pe

BASE, ACCENT = "#0072B2", "#E69F00"
long = long.sort_values(["line", "chamber", "pm_bin"])   # 패널과 축 순서
long["leaf"] = long["chamber"].astype(str) + "\n" + long["pm_bin"].astype(str)
long["outside"] = (long.groupby(["response", *factors], observed=True)["value"]
                       .transform(beyond_whiskers, method="linear"))  # matplotlib 규칙
halo = [pe.withStroke(linewidth=2.8, foreground="white")]
ink = dict(color="0.15", linewidth=1.0, path_effects=halo)

def layers(data, **kw):                    # 점을 먼저, 그 위에 박스
    ax, order = plt.gca(), list(data["leaf"].unique())
    for outside, color, size, alpha, z in [(False, BASE, 4, 0.45, 1), (True, ACCENT, 6, 0.95, 2)]:
        sns.stripplot(data=data[data["outside"] == outside], x="leaf", y="value",
                      order=order, color=color, size=size, alpha=alpha,
                      jitter=0.25, zorder=z, ax=ax)
    sns.boxplot(data=data, x="leaf", y="value", order=order, width=0.55, fill=False,
                showfliers=False, boxprops=ink, whiskerprops=ink, capprops=ink,
                medianprops={**ink, "linewidth": 1.8}, zorder=3, ax=ax)

g = sns.FacetGrid(long, row="response", col="line",
                  sharex=False, sharey="row",          # 라인마다 자기 챔버만 표시
                  height=3.2, aspect=1.4)
g.map_dataframe(layers)
g.set_titles("{row_name} | {col_var} = {col_name}")
g.set_axis_labels("", "value")
g.savefig("multi_vari.png", dpi=300, bbox_inches="tight")
```

- `sharex=False`는 중첩된 챔버를 자기 라인 안에만 둡니다. 교차 인자라면
  `sharex=True`를 씁니다.
- 말단마다 x 위치가 하나씩이고, 라벨은 챔버 아래에 구간을 적습니다. 박스에
  hue 색이 필요 없으므로 색은 점과 강조색에만 씁니다.
- `zorder=3`이 박스 선을 점 위로 올립니다. 흰색 `path_effects` 선이 박스를
  읽히게 하는 헤일로입니다.
- `showfliers=False`는 matplotlib 자체의 이상값 표시를 끕니다. strip 층이 이미
  모든 점을 그리기 때문입니다.
- `order`는 명시적으로 넘깁니다. 어떤 패널에서 한 말단에 이상값이 없으면, 순서를
  지정하지 않은 두 번째 `stripplot`이 점을 엉뚱한 박스로 옮겨 그립니다.
- PNG는 축을 다시 조정할 수 없습니다. 극단값 몇 개 때문에 패널이 납작해지면 그
  행의 범위를 직접 정하고(강건한 분위수로 `ax.set_ylim`), 범위 밖 점의 개수를
  캡션에 적습니다. 읽는 사람이 축을 조정해야 하면 Plotly나 HTML 판도 함께
  냅니다.
- 박스는 matplotlib의 분위수 규칙을 따릅니다. 숫자는 그림이 아니라 `stats`
  표에서 보고합니다.

## 계층 헤더 HTML — 레이아웃 자체가 중요할 때

Plotly 대신 직접 만든 페이지가 필요한 경우가 있습니다:
- 계층이 그림 위에서 위→아래로 읽혀야 할 때(JMP Graph Builder의 Group X 배치, 또는 화이트보드에 스케치한 배치);
- 라벨 세 단계 이상을 한 띠에 넣어야 할 때;
- 독자가 구간 경계를 직접 바꿔 봐야 할 때;
- 휴대폰에서도 보여야 할 때.

이때는 과제마다 자체 완결형 HTML 페이지를 생성하고(스타일은 `rca-reporting.md`
§ 7b), 템플릿을 번들하지 않습니다. 레이아웃 규약:

- **헤더.** 인자마다 그림 위에 한 줄씩, 가장 바깥 인자부터 두고, 인자 이름은
  왼쪽 라벨 열에 씁니다. 각 헤더 칸은 자식 칸들의 폭을 정확히 덮고, 말단 폭 =
  그림 폭 ÷ 말단 수입니다. 말단 줄에는 "범위1"만이 아니라 구간 범위(`≤ 200`,
  `200–400`, `> 400`)를 씁니다.
- **점을 먼저, 박스는 그 위에.** 모든 원자료 점을 먼저 박스 폭에 흩뿌려 반지름
  ~3(휴대폰 ~2.5), 불투명도 ~0.45의 기본색으로 그립니다. 수염 밖 점은 강조색으로
  반지름 ~3.5, 불투명하게 그립니다. 그다음 말단마다 박스를 위에 그리되, 보고용
  `stats` 표에서 그려 같은 분위수 규칙을 씁니다. 박스 선은 얇은 중립 잉크색
  (~1 px, 중앙값 ~1.8 px)으로, 그 아래에 ~2 px 더 굵은 배경색 헤일로를 깔고,
  채우기는 많아야 옅은 배경색으로 합니다. n < 5인 말단은 점만 그립니다.
- **축 범위와 조정.** 처음 y 범위는 강건한 분위수(예: 0.5–99.5 %)로 정하되 모든
  수염이 들어가도록 넓혀, 극단값 몇 개가 패널을 납작하게 만들지 못하게 합니다.
  그다음 읽는 사람이 범위를 바꿀 수 있게 합니다. 응답마다 최솟값·최댓값
  입력칸과 확대·축소·자동·전체 버튼을 둡니다. y축 눈금 영역을 끌면 이동하고,
  휠이나 핀치로 확대·축소하며, 두 번 누르면 자동 범위로 돌아갑니다. 범위를
  바꿔도 화면만 바뀌고 통계값은 그대로입니다. 박스는 패널 안으로 잘라 그립니다.
  현재 범위 밖 점은 말단과 방향마다 패널 가장자리에 강조색 삼각형 하나와 개수로
  표시하고, 툴팁에 값을 적습니다. 범주 축은 고정합니다.
- **라벨과 구분선.** 모든 말단 아래에 n을 적습니다. 바깥 경계에는 진한 구분선,
  안쪽 경계에는 옅은 구분선을 긋습니다.
- **응답 쌓기.** 응답마다 패널 하나, 각자의 y축을 두고, 헤더는 공유합니다.
- **경계 편집.** 숫자 입력 두 개를 둡니다. 둘 다 숫자인지, 관측 범위 안인지,
  경계 1 < 경계 2인지 검증합니다. 오류가 나면 마지막으로 유효했던 차트를 그대로
  두고, 차트 위 한 줄에 닫힌 쪽을 다시 밝힙니다. 편집 가능한 경계는
  *민감도*를 보여 주는 용도이고, 보고서에는 여전히 보기 전에 정한 경계를
  씁니다.
- **상호작용.** 마우스를 올리거나 탭하면 칸 경로, n, 중앙값, 평균, Q1–Q3가
  나오는 툴팁을 띄웁니다. 표 보기로 모든 말단을 담은 접이식 표를 둡니다.
- **좁은 화면.** ~560 px 미만에서는 말단 라벨을 "1·2·3"으로 줄이고, 범위는
  차트 위 한 줄로 옮깁니다.

## 두 번째 응답 쌓기

- **말단은 같게, y축은 따로.** 응답마다 패널을 하나씩 두고, 한 패널에 두 번째
  y축을 두지 않습니다. 이중 축에서는 눈금 선택이 일치나 불일치를 만들어 냅니다.
- **같은 행.** 쌓는 응답 중 하나라도 빠진 행은 함께 제외하고, 남은 행 수를
  보고합니다. 그러면 n은 말단마다 숫자 하나입니다. 한 응답이 빠진 행을 꼭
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
                "within cell": float(m.scale)})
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

### 말단 칸 비교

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
px.scatter(used.assign(cell=np.where(suspect, "C22 > 400h", "other")),
           x="date", y="thickness", color="cell", opacity=0.6).show()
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
| 같은 색 박스 위에 점을 덮어 그림 | 점이 빽빽하면 박스와 중앙값이 묻힘 | 점을 먼저, 박스는 위에 대비되는 잉크색과 헤일로로 |
| 상호작용 차트에서 값 축을 고정함 | 빽빽한 칸이나 꼬리를 다시 그리지 않고는 볼 수 없음 | 값 축은 확대·축소할 수 있게 두고, 범주 축만 고정 |
| 박스와 다른 분위수 규칙으로 강조 대상을 고름 | 강조한 점이 수염 안에 놓임 | 그리는 도구의 규칙으로 고름(그리기 규칙 표) |
| 극단값 하나가 축을 정함 | 나머지 박스가 모두 납작해짐 | 강건한 y 범위; 범위 밖 점은 가장자리에 고정 |
| 아주 작은 칸 | 점 3개짜리 박스가 300개짜리처럼 단단해 보임 | 모든 박스 아래 n; 5 미만은 점만 |
| 바깥 효과를 칸 안 잔차로 검정 | 유사반복, p가 지나치게 작음 | 안쪽 인자를 랜덤으로 둔 혼합 모형 |
| 중첩 인자에 `observed=False` | 있을 수 없는 칸이 빈 칸으로 보고됨 | 중첩을 반영한 격자(5단계) |
| 두 응답을 이중 y축에 | 눈금 선택이 일치를 만들어 냄 | 응답마다 패널 하나 |
| 말단이 ~40개 초과 | 아무것도 읽히지 않음 | 먼저 선별; 수준 병합; 바깥 인자로 분할 |
| 기본 분위수 규칙 | n이 작으면 Q1/Q3가 JMP와 다름 | `method="weibull"` 표 |

## 도구 대응 — JMP와 Python

| 단계 | JMP | Python |
|---|---|---|
| 인자 조인 | Tables > Join, 또는 Virtual Join | `pd.merge(..., validate="many_to_one")` |
| 중첩 vs 교차 | Tabulate | `pd.crosstab` |
| 연속형 인자 구간화 | Cols > Utilities > Make Binning Formula | `pd.cut`, `pd.qcut` |
| 그리기 | Variability / Attribute Gauge Chart (Show Box Plots); Graph Builder의 Group X | 위의 Plotly 레시피 |
| 분산성분 | Variability Chart > Variance Components | `smf.mixedlm` |
| 검정 | Fit Model; Fit Y by X > Compare Means | `smf.ols` + `anova_lm`, `pairwise_tukeyhsd` |
