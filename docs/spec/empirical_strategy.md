# Empirical strategy

This file is the specification. Estimation code implements it. If an equation changes, change it here first, then in `paper.qmd` and `config/analysis.json`.

Source: ECON 4999B research proposal, “Effect of Institutional Quality on Exchange Rates in Developing Countries under Geopolitical Shocks after the 1990s.”

## Question

Does institutional quality cushion the bilateral dollar exchange rate of developing countries when geopolitical risk rises after the 1990s?

The proposal answers this in two steps.

1. Estimate how institutions shape capital flows under geopolitical risk.
2. Relate those capital flows to the bilateral exchange rate.

Step 2 is required by the question. Its equation is not written in the proposal. See open decision `exchange_rate_equation`.

## Mechanism

A geopolitical shock hits goods demand, then the interest rate, then the currency.

1. Geopolitical risk rises. Households cut spending and firms cut investment.
2. The IS curve shifts down and the domestic real interest rate falls. Prices are only partly flexible.
3. Domestic assets become less attractive than foreign assets.
4. Capital flows out. Lower demand for domestic assets depreciates the domestic currency.

Institutional quality enters as a modifier of the capital-flow response. The proposal’s motivating comparison is Egypt and Turkey after the Gulf War: the same regional shock, two different currency paths, alongside differences in corruption, reform, and state discretion. That comparison is motivation. It is not, by itself, the estimator.

## Measurement

### Institutions

Worldwide Governance Indicators, 2026 update. Each country-year score is built by mapping sources into six dimensions, rescaling them, and combining them with an unobserved-components model. Reported scores run from about −2.5 to +2.5, with cross-country mean near 0 and standard deviation near 1. Higher means better perceived institutions.

| Code | Dimension |
| --- | --- |
| `va` | Voice and accountability |
| `pv` | Political stability and absence of violence |
| `ge` | Government effectiveness |
| `rq` | Regulatory quality |
| `rl` | Rule of law |
| `cc` | Control of corruption |

The proposal says the project will use two or three of these dimensions. Which ones is open decision `wgi_dimensions`.

WGI is a perception measure and is annual. The stated mitigations are: use a score that is already in place when the shock arrives, and check it against another institutional index such as V-Dem. V-Dem is optional in `config/sources.json`. It is not part of the benchmark.

The continuous score in Models 2A and 2B is the lagged annual score, `InstitutionScore_{i,t-1}`. Year-\(t\) capital flows cannot determine a score recorded in \(t-1\). Model 1 still uses one dummy per country, `Institution_i`. Which lagged year defines that dummy is part of the open cutoff decision, `binary_cutoff`.

### Geopolitical risk

Caldara and Iacoviello (2022), monthly index, updated through September 2026 in the proposal. The index is 100 times the monthly share of articles about adverse geopolitical events, divided by the average share over 1985–2019. It is a news measure. In Models 2A and 2B it is a common time-series shock: the same value for every country in a given period.

### Outcomes and controls

| Symbol | Proposal definition | Where it lives before estimation |
| --- | --- | --- |
| `CapitalFlow` | Financial-account balance | `cleaned/capital_flows.csv` |
| Exchange rate | Bilateral rate versus the USD | `cleaned/exchange_rates.csv` |
| `Institution` | 1 if institutions are unfavorable, 0 otherwise | Derived in `output/` |
| `InstitutionScore_{i,t-1}` | Normalized lagged score from the chosen WGI dimensions | Derived in `output/` |
| `Post` | 0 before the shock window, 1 after | Derived in `output/` |
| `GPR` | Geopolitical risk index | `cleaned/gpr.csv` |
| `ΔGDP` | Real GDP growth | Derived from `cleaned/national_accounts.csv` |
| `TradeOpen` | Trade openness | Derived from exports, imports, and GDP unless the chosen series is itself an index |
| `CapOpen` | Capital-account openness | `cleaned/capital_openness.csv` |
| `ΔUSInterest` | Change in the US interest rate | Derived from `cleaned/us_macro.csv` |
| `ΔUSGDP` | Change in US real GDP | Derived from `cleaned/us_macro.csv` |

`cleaned/` stores primitive facts. Lecture 2 keeps derived series out of that layer so a revised input cannot leave a stale transformation behind.

## Model 1. Two-period difference-in-differences

\[
CapitalFlow_{it}
= \alpha
+ \beta_1 Institution_i
+ \beta_2 Post_t
+ \beta_3 (Institution_i \times Post_t)
+ \gamma_1 \Delta GDP_{it}
+ \gamma_2 TradeOpen_{it}
+ \gamma_3 CapOpen_{it}
+ \varepsilon_{it}.
\]

`Institution_i` equals 1 for the unfavorable-institution group and 0 for the comparison group. The proposal states that \(\beta_1 < 0\) means the treated group is associated with a capital outflow. That reading depends on the sign of `CapitalFlow`, which is open decision `capital_flow_sign`.

\(\beta_3\) is the coefficient of interest: the additional post-shock gap between the unfavorable-institution group and the comparison group. The proposal does not state a sign for \(\beta_3\).

This specification has a group indicator and a period indicator. It does not have country fixed effects or year fixed effects beyond `Post_t`. Adding country fixed effects would absorb `Institution_i`.

Open decisions that this equation still needs: `binary_cutoff`, `did_shock_window`, `parallel_trends`.

## Model 2A. Continuous interaction with fixed effects

\[
CapitalFlow_{it}
= \beta (InstitutionScore_{i,t-1} \times GPR_t)
+ \gamma_1 \Delta GDP_{it}
+ \gamma_2 TradeOpen_{it}
+ \gamma_3 CapOpen_{it}
+ \alpha_i
+ \delta_t
+ \varepsilon_{it}.
\]

`InstitutionScore_{i,t-1}` is the normalized lagged score. \(\alpha_i\) are country fixed effects. \(\delta_t\) are time fixed effects.

Time fixed effects absorb a GPR shock that is common to every country. The GPR main effect is not separately estimated in Model 2A. The interaction is identified from country-year differences in the lagged score. Because the lag changes over time, country fixed effects do not absorb it. The equation still has no standalone institution term: the proposal estimates the interaction only.

The lag keeps the score predetermined: capital flows in year \(t\) do not determine the score from year \(t-1\).

## Model 2B. Interaction without time fixed effects

Model 2B is the robustness check that puts the common GPR shock back into the equation. It drops time fixed effects. It keeps country fixed effects. It adds the US controls the proposal takes from Calvo: the change in the US interest rate and the change in US GDP.

\[
\begin{aligned}
CapitalFlow_{it}
&= \beta_1 GPR_t
+ \beta_2 (InstitutionScore_{i,t-1} \times GPR_t) \\
&\quad + \gamma_1 \Delta USInterest_t
+ \gamma_2 \Delta USGDP_t
+ \gamma_3 \Delta GDP_{it} \\
&\quad + \gamma_4 TradeOpen_{it}
+ \gamma_5 CapOpen_{it}
+ \alpha_i
+ \varepsilon_{it}.
\end{aligned}
\]

The slide that introduces Model 2B also reprints the Model 2A equation. The equation above is the one labeled as the Model 2B design. Do not include \(\delta_t\) in Model 2B.

Interpretation stated in the proposal:

- \(\beta_1\): GPR effect for a country with institution score 0.
- \(\beta_2\): additional GPR effect per unit of the lagged institution score.
- Total GPR effect: \(\beta_1 + \beta_2 InstitutionScore_{i,t-1}\).

The check is whether \(\beta_2\) keeps the same sign and a similar magnitude as the interaction coefficient in Model 2A.

## Sample frame

Developing countries, with data after 1990. “Developing” is not tied to a published income rule yet (`developing_rule`). WGI is annual and its coverage is uneven across countries. GPR and the exchange rate are monthly. The alignment rule is `frequency_alignment`.

Country identifiers in every table are ISO 3166-1 alpha-3 codes. Joins use those codes. Currency is a country-year fact in `currency_regime.csv`, because a country can change currency inside the sample.

## Estimation outputs

When the pipeline is implemented, each model writes a regression table under `output/estimate/` with one row per term and at least these columns:

`term`, `label`, `estimate`, `std_error`, `p_value`, `ci_lower`, `ci_upper`, `n_obs`, `model`.

Figures go under `output/data_description/`. Paths stay stable. Git holds the history, so filenames do not carry dates or version numbers.

The configuration saved with those outputs is `config/analysis.json`, including `random_seed`. Ordinary least squares as written here has no random component. The seed is recorded so later resampling uses the same contract.

## Literature the design sits on

The proposal uses Blanchard and Wolfers (2000) and Bloom (2009) for shocks and institutions, Caldara and Iacoviello (2022) for GPR, Calvo (1998) and Calvo, Izquierdo, and Mejía (2008) for sudden stops and the US-push factors in Model 2B, Hau and Rey (2006) for exchange rates and capital flows, the IMF Global Financial Stability Report (April 2025, chapter 2) for geopolitical risk and asset prices, and the World Bank WGI 2026 update for the institution scores. Full entries are in `references.bib`.
