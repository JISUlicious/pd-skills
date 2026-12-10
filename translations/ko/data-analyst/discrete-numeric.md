# 값이 몇 개뿐인 수치형 칼럼 — 범주, 수치, 또는 둘 다

dtype은 수치형인데 실제로는 몇 가지 값만 반복되는 칼럼이 있습니다. 챔버 번호,
온도 설정값, 불량 등급, 눈금이 거친 게이지로 잰 두께 같은 것들입니다. pandas와
번들 프로브, 이 스킬의 선별 방법은 모두 dtype으로 칼럼을 나누므로, 이런 칼럼은
산술이 의미가 있든 없든 수치로 취급됩니다. 먼저 값이 *무엇인지* 정합니다. 그다음
칼럼을 범주로, 수치로, 또는 둘 다로 읽고, 데이터가 어느 해석을 지지하는지는
검정 하나로 정합니다.

## 목차

- 찾기
- 값이 무엇인지 정하기
- 한 모형으로 두 가지로 읽기
- 두 해석을 한 차트에
- 프로브, 선별, 모형에 넣기
- 함정

## 찾기

탐색 단계에서 `data-exploration.md`의 카디널리티 감사(Step 8)와 함께
실행합니다.

```python
import re

HINT = re.compile(r"(^|_)(id|code|no|nr|num|chamber|tool|eqp|recipe|step|slot|site|"
                  r"grade|bin|lot|shift)($|_)", re.I)

def discrete_numeric_profile(df, max_levels=20, decimals=6):
    """Numeric columns with few distinct values, with hints about what they are."""
    rows = []
    for col in df.select_dtypes(include="number").columns:
        s = df[col].dropna().round(decimals)          # 350.0과 350.0000001은 같은 수준
        levels = np.sort(s.unique())
        if not 2 <= len(levels) <= max_levels:
            continue
        gaps = np.diff(levels)
        rows.append({
            "column": col,
            "levels": len(levels),
            "values": levels[:8].tolist(),
            "min_n": int(s.value_counts().min()),
            "integer": bool(np.all(levels == np.round(levels))),
            "even_steps": bool(np.allclose(gaps, gaps[0])),
            "name_hint": bool(HINT.search(col)),
        })
    return pd.DataFrame(rows).sort_values("levels")

print(discrete_numeric_profile(df).to_string(index=False))
```

`max_levels=20`은 출발점일 뿐 규칙이 아닙니다. 이 표는 후보만 보여 줍니다.
각 칼럼이 무엇인지는 값, 단위, 칼럼 이름, 그리고 사용자가 공정에 대해 하는
설명으로 정합니다.

## 값이 무엇인지 정하기

| 값의 정체 | 예 | 수치로 읽으면 | 범주로 읽으면 | 이렇게 읽음 |
|---|---|---|---|---|
| 코드나 ID | 챔버 1–4, 장비 101, 레시피 7, 빈 코드, 웨이퍼 맵 사이트 번호 | 의미 없음: 순서와 간격이 임의 | 가능 | 범주로만 |
| 설정값, 계획된 수준 | 온도 350/375/400 °C, RF 파워, DOE −1/0/+1, PM 횟수 | 가능: 단위당 기울기 | 가능: 모양을 가정하지 않음 | 둘 다, 한 모형으로 |
| 순서상의 위치 | 웨이퍼 슬롯 1–25, 공정 스텝 번호, 로트 안 진행 순서 | 가능: 위치를 따라가는 추세 | 가능: 특정 위치 하나의 문제 | 둘 다, 한 모형으로 |
| 순서형 점수 | 등급 1–5, 심각도, 리커트 척도 | 간격이 같다고 가정함. 쓴다면 밝힘 | 순서 있는 범주 | 순서 있는 범주, 순위 기반 추세 검정 |
| 작은 개수 | 웨이퍼당 결함 0–3, 재작업 횟수 | 가능 (중요하면 개수 모형) | 표시용 | 수치 |
| 이진 0/1 | 합격/불합격, 플래그 | 범주와 같은 적합 (자유도 1) | 같음 | 아무거나. 수치로 둠 |
| 양자화된 측정값 | 0.1 nm 단위로 읽은 두께, 1 °C 단위로 기록한 온도 | 가능 | 불가: 반복은 게이지 눈금 때문 | 수치. 게이지 점검 |
| 측정값 속 특수값 | 0 = 미진행, −1, 999 | 특수값이 섞인 채로는 불가 | — | 분리: 지시변수 + 수치 |

- **사이트 번호는 코드입니다.** 수치는 웨이퍼 위 사이트의 반경이나 (x, y)
  입니다. 사이트 번호를 위치로 읽지 말고 그 값들을 유도합니다
  (`rca-wafer-spatial.md`).
- **측정값에 값이 몇 개뿐이면 게이지를 의심합니다.** 측정 칼럼에 값이 몇 개만
  나오면 게이지 눈금이 부품 간 산포보다 거칠 수 있습니다.
  ndc = 1.41 · σ_part / σ_gauge가 5보다 작으면 게이지가 부품을 구별하지
  못합니다(`rca-qualitative.md`). 데이터는 수치로 두지만, 동률(ties)이 순위
  검정, 분위수, KDE, 변화점 방법에 영향을 주고, 그림에서는 점을 흩뿌려야
  합니다.
- **특수값은 수준이 아니라 결측입니다.** 지시변수와 NaN을 넣은 수치 칼럼으로
  나눈 뒤 결측 감사를 따릅니다(`feature-importance.md` § 2).

## 한 모형으로 두 가지로 읽기

수준이 k개인 설정값이나 위치 `x`에서, 범주 해석(`C(x)`, 자유도 k − 1)은 직선
(자유도 1)을 포함합니다. 직선은 k개 수준 평균을 한 직선 위에 올려놓도록 강제한
범주 모형입니다. 직교 다항 대비(orthogonal polynomial contrasts)는 범주 해석을
Linear 성분과 그보다 높은 성분(Quadratic, Cubic, …)으로 나눕니다. Linear 성분이
수치 해석이고, 높은 성분은 직선에서 벗어난 정도입니다. 원래 칼럼에 이 항 하나를
적합하면 사본 칼럼 없이 한 모형에서 두 해석이 함께 나옵니다.

- 전체 F 검정은 범주 해석이며 `C(x)`와 같습니다.
- Linear 성분은 직선 추세를 검정합니다.
- 높은 성분을 함께 검정한 것이 직선의 적합결여 검정(lack-of-fit test)입니다.

```python
import statsmodels.formula.api as smf
from patsy.contrasts import Poly

x, y = "temp", "thickness"
d = df[[x, y]].dropna()
levels = sorted(d[x].unique().tolist())
k = len(levels)
assert k >= 3 and d.groupby(x).size().min() >= 2, "needs 3+ levels, each with replicates"
term = f"C({x}, Poly(scores={levels}))"         # scores가 실제 간격을 지킴. 없으면 Poly는 등간격을 가정
m = smf.ols(f"{y} ~ {term}", d).fit()
lin, *rest = [n for n in m.params.index if n != "Intercept"]      # Linear, Quadratic, Cubic, ...
codes = Poly(scores=levels).code_without_intercept(levels).matrix
per_unit = (codes[1, 0] - codes[0, 0]) / (levels[1] - levels[0])  # x 한 단위당 Linear 열의 변화
slope = m.params[lin] * per_unit
lo, hi = sorted(m.conf_int().loc[lin] * per_unit)
dev_p = float(m.f_test(np.eye(len(m.params))[[m.params.index.get_loc(n) for n in rest]]).pvalue)

print(f"{x}: k={k} levels, n={len(d)}; factor F p={m.f_pvalue:.3g}")
print(f"line: {slope:.4g} per unit (95% CI {lo:.4g} to {hi:.4g}), p={m.pvalues[lin]:.3g}")
print(f"departure from the line (lack of fit): p={dev_p:.3g}")

t = d.groupby(x)[y].agg(n="size", mean="mean", sd="std")
t["line"] = m.params["Intercept"] + m.params[lin] * codes[:, 0]
t["off_line"] = t["mean"] - t["line"]                              # 직선이 빗나가는 곳
print(t.round(3))
```

| Linear 성분 | 직선 이탈 | 이렇게 읽음 | 보고 |
|---|---|---|---|
| 유의 | 유의하지 않음 | 수치 | 단위당 기울기와 신뢰구간. 자유도를 1만 쓰므로 범주보다 검정력이 높고, 시험한 설정값 사이의 값에도 답할 수 있음 |
| 상관없음 | 유의 | 범주, 또는 곡선 | 수준 표: n, 평균, `off_line`이 직선이 빗나가는 곳을 보여 줌. 이탈을 Quadratic 성분이 맡으면 매끄러운 곡선이 맞음. 기울기만으로는 효과를 잘못 전함 |
| 유의하지 않음 | 유의하지 않음 | 효과가 드러나지 않음 | 그렇게 밝힘. 수준과 반복이 적으면 이탈 검정의 검정력이 낮음 |

- k = 2이면 Linear 성분만 있고 두 해석은 같은 적합입니다. k = 3이면 Linear와
  Quadratic을 합친 것이 범주 모형입니다. 이탈 검정은 k ≥ 3이고 수준마다 반복이
  있어야 합니다.
- 세 숫자가 한 적합에서 나오므로 함께 보고합니다. 어느 해석을 예상하는지는
  적합하기 전에 정합니다(위의 표). 요약을 고르는 것은 이탈 검정이지, 더 작은
  p가 아닙니다.
- 수준마다 n이 다르면 Linear 성분은 모든 수준을 같은 비중으로 보므로, 모든 행을
  같은 비중으로 보는 `y ~ x`의 기울기와 조금 다를 수 있습니다.
- 단위부터 확인합니다. 행이 수준마다 몇 개 로트에서 나온 웨이퍼라면 F 검정이
  n을 부풀립니다(`nested-box-plot.md` § 테이블 준비).
- **순서형 점수**는 순서는 있지만 간격을 믿을 수 없습니다. Kruskal–Wallis는
  순서를 무시합니다. 점수와 응답 사이의 Kendall τ-b는 단조 추세를 검정하고
  동률을 보정합니다. Jonckheere–Terpstra는 같은 질문에 쓰는 고전적인 순서
  그룹 검정입니다.

```python
from scipy import stats

g = df[["grade", y]].dropna()
tau, p = stats.kendalltau(g["grade"], g[y])     # 기본값이 τ-b
print(f"Kendall τ-b {tau:.3f}, p={p:.3g}, n={len(g)}")
```

## 두 해석을 한 차트에

각 수준의 수치 위치에 박스를 놓아 고르지 않은 간격이 보이게 하고, 그 위에
적합한 직선을 그립니다. 박스는 범주 해석이고 직선은 수치 해석입니다. 둘이
어긋나는 곳에서 직선이 맞지 않습니다.

```python
import plotly.graph_objects as go

lv = d.groupby(x)[y].size()
gap = np.diff(lv.index.to_numpy()).min()
box = dict(x=d[x], y=d[y], width=0.6 * gap, fillcolor="rgba(0,0,0,0)")
fig = go.Figure([
    go.Box(**box, boxpoints="all", jitter=0.5, pointpos=0, line_width=0,    # 점, 박스는 숨김
           marker=dict(size=5, opacity=0.45, color="#0072B2")),
    go.Box(**box, boxpoints="outliers", marker_opacity=0,                    # 맨 위의 박스
           line=dict(color="#262626", width=1.1)),
])
xs = np.linspace(lv.index.min(), lv.index.max(), 50)
fig.add_trace(go.Scatter(x=xs, y=m.params["Intercept"] + slope * (xs - np.mean(levels)),
                         mode="lines", line=dict(color="#D55E00", width=2, dash="dash")))
fig.update_xaxes(tickvals=lv.index, ticktext=[f"{v:g}<br>n={n}" for v, n in lv.items()],
                 title_text=x)
fig.update_layout(template="plotly_white", boxmode="overlay", showlegend=False,
                  yaxis_title=y,
                  title=f"Boxes: each level · dashed: straight line · departure p={dev_p:.3g}")
fig.write_html("levels_vs_line.html", include_plotlyjs=True)
```

- 코드는 범주 축(`d["chamber"].astype(str)`)에 놓고, 중앙값처럼 의미 있는
  기준으로 정렬하며, 직선은 그리지 않습니다.
- 설정값은 구간화 없이 그대로 중첩 박스플롯의 한 단계가 될 수 있습니다. 값을
  수치 순서로 정렬하고 칸 레이블에 단위를 적습니다(`nested-box-plot.md`).

## 프로브, 선별, 모형에 넣기

번들 프로브(`scripts/`)와 `statistical-analysis.md`의 Kruskal–Wallis 선별은
dtype으로 칼럼을 고릅니다. 코드만 바꾸고 나머지는 그대로 둡니다.

```python
codes = ["chamber", "tool", "recipe"]            # dtype이 아니라 위의 표로 정함
df[codes] = df[codes].astype("category")
```

```bash
python scripts/premodel_audit.py data.csv --target thickness --categorical chamber tool recipe
```

- **코드는 범주가 됩니다.** 메모리에서는 `astype`으로, 프로브에서는
  `--categorical`로 바꿉니다. 프로브는 파일을 다시 읽는데, CSV는 코드를
  숫자로 되돌립니다. 범주 값이 숫자이면 Parquet도 마찬가지입니다. 범주가 되면
  Spearman과 VIF 대신 √η²와 Cramér's V로 평가되고, 선별에도 포함됩니다.
- **설정값은 어디서나 수치 칼럼 하나로 둡니다.** 공식에서는 `C(x)`나 Poly 항이
  그룹으로 묶고, `groupby(x)`는 그대로 묶으며, Kruskal–Wallis 선별은 `extra`
  목록으로 받습니다. 프로브에서는 수치로 평가되는데, Spearman은 단조 추세만
  보므로 가운데 수준에 봉우리가 있으면 점수가 낮게 나옵니다. 중요한 설정값에는
  Poly 모형을 돌립니다.
- **`y ~ x + C(x)`로 쓰지 않습니다.** 수치는 수준 더미의 정확한 선형결합이라
  설계행렬의 랭크가 부족하고 VIF가 무한대가 됩니다. Poly 항이 이미 직선을
  Linear 성분으로 담고 있습니다.
- **선형 모형**에는 코드를 `C(x)`로 넣고, 설정값은 Poly 항으로 넣거나, 이탈
  검정이 직선으로 충분하다고 하면 `x` 하나로 넣습니다.
- **트리 모형**은 수치 피처의 간격은 쓰지 않고 순서만 씁니다. 수치 설정값
  하나로 트리는 이미 두 해석을 다 씁니다. 수준 사이의 분기로 어떤 계단 모양이든
  만들 수 있기 때문입니다. 설정값, 위치, 점수, 개수는 수치로 넣습니다. 코드는 원-핫이나 네이티브 범주형으로
  넣습니다. 숫자 코드를 그대로 넣으면 트리가 존재하지 않는 순서로 분기합니다
  (`importance-methods.md` § XGBoost 전 범주형 인코딩).
- **중요도.** 수준이 k개인 피처는 분기점이 k − 1개뿐이라, gain과 불순도
  중요도가 연속형 피처에 비해 이 피처를 낮게 잡습니다. 순열 중요도나 SHAP으로
  순위를 매깁니다(`feature-importance.md`). 이 피처의 SHAP 의존도 그림은
  수준마다 세로 줄 하나씩으로 나타나니, 수준별 박스로 읽습니다.
- **상관.** 코드와의 Pearson r은 의미가 없습니다. 설정값과의 Pearson r은
  직선 추세만 잽니다. 순위 상관은 동률이 많으니 Kendall τ-b를 씁니다.
  `data-exploration.md` Step 6의 상관 행렬에서 코드는 뺍니다.

## 함정

| 함정 | 증상 | 해결 |
|---|---|---|
| 코드를 수치로 읽음 | `describe()`가 챔버 평균을 보여 줌. ID로 계산한 Pearson r과 VIF. 장비 번호를 따라가는 "추세" | 불러온 직후 코드를 category로 바꿈 |
| 설정값을 범주로만 읽음 | 직선이면 될 것에 자유도 k − 1을 씀. 검정력이 낮고 수준 사이 값에 답이 없음 | Poly 모형. 직선이 맞으면 기울기 보고 |
| 설정값을 수치로만 읽음 | 한 수준의 봉우리나 계단이 평평한 기울기로 평균됨 | Poly 모형. 박스와 `off_line`이 모양을 보여 줌 |
| p가 작은 해석만 보고 | 한 해석에서만 보이는 효과를 발견으로 보고 | 한 적합에서 나온 Linear 성분과 이탈 검정을 함께 보고 |
| `x`와 `C(x)`를 한 모형에 | 무한대 VIF, NaN이나 거대한 계수 | Poly 항이 둘 다 담음 |
| 수준을 문자 순서로 정렬 | 축 순서가 `10, 125, 25`. 순서 있는 범주가 틀림 | 숫자로 정렬한 뒤 레이블을 만듦 |
| 부동소수점 잡음이 수준을 쪼갬 | `350.0`과 `350.0000001`이 두 수준으로 셈 | 세거나 묶기 전에 기록 분해능으로 반올림 |
| 표본이 적은 수준 | 1–2행짜리 수준이 범주 적합을 좌우 | 수준별 n 보고. 순서 있는 종류만 인접 수준끼리 합치고 밝힘 |
| 직선 외삽 | 시험한 설정값 범위 밖에 기울기 적용 | 시험한 범위를 밝힘 |
| 게이지 눈금을 범주로 읽음 | 분해능일 뿐인 수준. 동률이 순위 검정과 변화점을 왜곡 | 수치로 둠. ndc 점검. 그림에서 흩뿌림 |
