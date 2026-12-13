"""Course materials and question papers written for the sample institute (original text).

Materials are Markdown; every "## " heading starts a retrievable section for the study chat.
Other courses get a generated syllabus outline in seed.py.
"""
from __future__ import annotations

# (course_code, kind, week, title, description, text)
MATERIALS: list[tuple[str, str, int | None, str, str, str]] = [
    # ------------------------------------------------------------------ CHL501 Heat Transfer
    ("CHL501", "lecture", 1, "Lecture 1 – Modes of heat transfer and Fourier's law",
     "Conduction, convection and radiation; Fourier's law; thermal conductivity of common materials.",
     """# Modes of heat transfer and Fourier's law

## Three modes
Heat moves by conduction (molecular energy exchange inside a solid or still fluid), convection (conduction plus bulk fluid motion) and radiation (electromagnetic waves, no medium needed). In most equipment two or three modes act together, so we model them as resistances in series or parallel.

## Fourier's law of conduction
The heat flux is proportional to the temperature gradient: q'' = -k dT/dx, where q'' is in W/m², k is the thermal conductivity in W/m·K, and the minus sign says heat flows from hot to cold. For a plane wall of thickness L with faces at T1 and T2 at steady state, the rate is Q = k A (T1 - T2) / L.

## Thermal conductivity values
Typical k at room temperature: copper 400, carbon steel 45, stainless steel 16, glass 1.0, water 0.6, mineral wool 0.04, air 0.026 W/m·K. Metals conduct well because free electrons carry energy; gases conduct poorly because molecules are far apart. k usually varies with temperature; for moderate ranges use the value at the mean temperature.

## Newton's law of cooling
Convection from a surface is written q'' = h (Ts - T∞), where h is the heat transfer coefficient. h is not a property of the fluid alone: it depends on flow velocity, geometry and fluid properties. Typical h: free convection in air 5–25, forced convection in air 25–250, forced convection in water 100–20,000, boiling and condensation 2,500–100,000 W/m²·K.

## Radiation in one line
A surface at absolute temperature Ts exchanging with large surroundings at Tsur emits and absorbs net flux q'' = ε σ (Ts⁴ - Tsur⁴), with σ = 5.67 × 10⁻⁸ W/m²·K⁴ and emissivity ε between 0 and 1. Always use kelvin in radiation formulas.
"""),
    ("CHL501", "lecture", 2, "Lecture 2 – Thermal resistances, composite walls and cylinders",
     "Resistance networks, overall heat transfer coefficient, critical insulation radius.",
     """# Thermal resistances

## The resistance analogy
Steady one-dimensional heat flow behaves like current in a circuit: Q = ΔT / R_total. Conduction resistance of a plane wall is R = L / (k A); convection resistance is R = 1 / (h A). Resistances in series add.

## Composite wall example
A furnace wall has 0.2 m firebrick (k = 1.2) and 0.1 m insulating brick (k = 0.15), inside gas at 900 °C with h = 40, outside air at 30 °C with h = 10 W/m²·K. Per m²: R = 1/40 + 0.2/1.2 + 0.1/0.15 + 1/10 = 0.025 + 0.167 + 0.667 + 0.100 = 0.959 m²·K/W. Flux q'' = 870 / 0.959 = 907 W/m². The insulating layer carries about 70% of the total resistance, which is why it controls heat loss.

## Cylinders
For a pipe wall, R = ln(r2/r1) / (2π k L). The temperature profile is logarithmic, not linear. For a pipe with insulation, add one log term per layer plus the inside and outside film resistances.

## Overall heat transfer coefficient
For a tube, 1/(U_o A_o) = 1/(h_i A_i) + ln(r_o/r_i)/(2π k L) + 1/(h_o A_o) + fouling terms. U is always quoted with the area it refers to (inside or outside).

## Critical radius of insulation
Adding insulation to a small cylinder can increase heat loss, because the outer surface area grows faster than the conduction resistance. Heat loss is maximum at r_cr = k_ins / h. For electrical wires this is useful (cooling); for steam pipes the outer radius is normally well above r_cr, so insulation reduces loss.
"""),
    ("CHL501", "lecture", 4, "Lecture 4 – Forced and natural convection correlations",
     "Dimensionless groups and the correlations used for pipes, plates and natural convection.",
     """# Convection correlations

## Dimensionless groups
Reynolds number Re = ρ u D / μ compares inertia with viscous forces. Prandtl number Pr = c_p μ / k compares momentum and thermal diffusivity. Nusselt number Nu = h D / k is the dimensionless heat transfer coefficient. Grashof number Gr = g β ΔT L³ / ν² drives natural convection; the Rayleigh number is Ra = Gr · Pr.

## Turbulent flow in pipes (Dittus–Boelter)
For Re > 10,000 and 0.7 < Pr < 160: Nu = 0.023 Re^0.8 Pr^n, with n = 0.4 when the fluid is heated and n = 0.3 when it is cooled. Evaluate properties at the bulk mean temperature. Because h ∝ u^0.8 / D^0.2, doubling the velocity raises h by a factor of 2^0.8 = 1.74.

## Laminar flow in pipes
For fully developed laminar flow Nu = 3.66 with constant wall temperature and Nu = 4.36 with constant heat flux. In the entry region use the Sieder–Tate form Nu = 1.86 (Re Pr D/L)^(1/3) (μ/μ_w)^0.14.

## Flat plate
Laminar boundary layer (Re_x < 5 × 10⁵): local Nu_x = 0.332 Re_x^0.5 Pr^(1/3), average Nu_L = 0.664 Re_L^0.5 Pr^(1/3).

## Natural convection
For a vertical plate, Nu = 0.59 Ra^(1/4) for 10⁴ < Ra < 10⁹ (laminar) and Nu = 0.10 Ra^(1/3) for turbulent flow. Use the film temperature (Ts + T∞)/2 for properties and β = 1/T_film for an ideal gas.
"""),
    ("CHL501", "lecture", 6, "Lecture 6 – Heat exchangers: LMTD and effectiveness-NTU",
     "Design and rating of double-pipe and shell-and-tube exchangers.",
     """# Heat exchanger analysis

## Energy balance
Hot stream duty equals cold stream duty: Q = m_h c_ph (T_h,in - T_h,out) = m_c c_pc (T_c,out - T_c,in). The product C = m c_p is the heat capacity rate.

## Log mean temperature difference
Q = U A ΔT_lm, with ΔT_lm = (ΔT1 - ΔT2) / ln(ΔT1/ΔT2). For counter-flow, ΔT1 = T_h,in - T_c,out and ΔT2 = T_h,out - T_c,in. For parallel flow, ΔT1 = T_h,in - T_c,in and ΔT2 = T_h,out - T_c,out. Counter-flow always gives the larger ΔT_lm for the same terminal temperatures, so it needs less area. For multipass shell-and-tube units multiply by the correction factor F (read from charts using P and R); designs with F below 0.75 are avoided.

## Worked example (LMTD)
Oil (c_p = 2.1 kJ/kg·K, 2 kg/s) is cooled from 120 to 70 °C by water entering at 25 °C and leaving at 55 °C in counter-flow, U = 300 W/m²·K. Q = 2 × 2.1 × 50 = 210 kW. ΔT1 = 120 - 55 = 65, ΔT2 = 70 - 25 = 45, ΔT_lm = 20 / ln(65/45) = 54.4 K. A = 210,000 / (300 × 54.4) = 12.9 m².

## Effectiveness-NTU method
Use this when outlet temperatures are unknown (rating problems). Effectiveness ε = Q / Q_max, with Q_max = C_min (T_h,in - T_c,in). NTU = U A / C_min and C_r = C_min / C_max. For counter-flow, ε = [1 - exp(-NTU(1 - C_r))] / [1 - C_r exp(-NTU(1 - C_r))]. When C_r = 0 (a condensing or boiling stream) every configuration gives ε = 1 - exp(-NTU).

## Fouling
Deposits add resistance: 1/U_dirty = 1/U_clean + R_f. Typical R_f is 0.0001–0.0002 m²·K/W for treated cooling water and up to 0.0009 for heavy fuel oil. Designers add 10–25% extra area to cover fouling.
"""),
    ("CHL501", "lecture", 8, "Lecture 8 – Radiation between surfaces",
     "Black and grey bodies, view factors, radiation shields.",
     """# Radiation exchange

## Black and grey bodies
A blackbody emits E_b = σ T⁴. A grey surface emits ε σ T⁴ and absorbs a fraction α = ε of incident radiation (Kirchhoff's law, valid for grey diffuse surfaces).

## View factor
F_ij is the fraction of radiation leaving surface i that reaches surface j. Rules: summation Σ_j F_ij = 1; reciprocity A_i F_ij = A_j F_ji. A convex or flat surface cannot see itself, so F_ii = 0.

## Two infinite parallel grey plates
q'' = σ (T1⁴ - T2⁴) / (1/ε1 + 1/ε2 - 1).

## Radiation shields
Inserting a thin shield of emissivity ε_s between two plates adds two surface resistances. With all emissivities equal, one shield halves the heat flux, and n shields cut it by a factor of (n + 1). Shields are used in cryogenic vessels and furnace thermocouples.
"""),
    ("CHL501", "tutorial", 3, "Tutorial 2 – Conduction and resistances",
     "Six problems on composite walls, insulated pipes and contact resistance, with answers.",
     """# Tutorial 2: conduction and resistances

## Problem 1
A 3 m × 2 m window has 6 mm glass (k = 0.78 W/m·K). Inside air is at 22 °C (h = 10), outside at -5 °C (h = 25). Find the heat loss. Answer: R per m² = 0.1 + 0.0077 + 0.04 = 0.148; q'' = 27/0.148 = 183 W/m²; Q = 1.10 kW.

## Problem 2
A steel pipe (k = 45, r_i = 25 mm, r_o = 30 mm) carries steam at 180 °C (h_i = 5000). It is covered with 40 mm of glass wool (k = 0.04). Ambient 25 °C, h_o = 12. Find the loss per metre. Answer: resistances per metre are 0.0013 (inside film), 0.0006 (steel), 2.34 (insulation), 0.19 (outside film); Q/L = 155/2.53 = 61 W/m. The insulation term dominates.

## Problem 3
Find the critical radius for a wire insulated with PVC (k = 0.16) in air with h = 8. Answer: r_cr = 0.16/8 = 20 mm.

## Problem 4
Two 10 mm aluminium plates (k = 237) are pressed together with a contact resistance of 2 × 10⁻⁴ m²·K/W. What fraction of the total conduction resistance is the contact? Answer: plates 2 × 4.2 × 10⁻⁵ = 8.4 × 10⁻⁵; contact is 70% of the total, so surface finish matters more than plate thickness here.
"""),
    ("CHL501", "practice", 7, "Practice set – Heat exchangers",
     "Ten exam-style questions on LMTD, F correction and effectiveness-NTU.",
     """# Practice set: heat exchangers

## Questions
1. Why does counter-flow need less area than parallel flow for the same duty? Use the definition of ΔT_lm in your answer.
2. Water (1.5 kg/s) is heated from 20 to 60 °C by hot water entering at 95 °C at 2 kg/s. Find the hot outlet temperature and the area for U = 1200 W/m²·K in counter-flow.
3. A condenser has steam condensing at 100 °C and cooling water from 30 to 45 °C. Why is the flow arrangement irrelevant here?
4. When would you choose the effectiveness-NTU method over LMTD?
5. Fouling resistance of 0.0004 m²·K/W is added to a clean U of 800 W/m²·K. Find the dirty U and the extra area needed in percent.

## Answers in brief
2. Q = 1.5 × 4.18 × 40 = 250.8 kW; T_h,out = 95 - 250.8/(2 × 4.18) = 65.0 °C; ΔT1 = 35, ΔT2 = 45, ΔT_lm = 39.8 K; A = 5.25 m².
3. One stream stays at constant temperature (C_r = 0), so ΔT_lm and ε do not depend on the arrangement.
5. 1/U = 0.00125 + 0.0004 = 0.00165, U = 606 W/m²·K, so 32% more area.
"""),
    ("CHL501", "pyq", None, "End-semester paper 2025 (with solutions)",
     "Last year's end-semester paper for Heat Transfer with worked solutions.",
     """# Heat Transfer end-semester examination, 2025

## Q1 (10 marks)
A 5 cm diameter steam pipe at 160 °C runs 30 m through a room at 25 °C. Compare the heat loss bare (h = 15 W/m²·K, ε = 0.8) and with 5 cm of insulation (k = 0.05). Solution: bare, convection 15 × 4.71 × 135 = 9.5 kW plus radiation ≈ 7.4 kW; insulated, the insulation resistance ln(7.5/2.5)/(2π × 0.05 × 30) = 0.117 K/W dominates, giving about 1.1 kW. Insulation cuts loss by about 93%.

## Q2 (15 marks)
Design a double-pipe exchanger to cool 1 kg/s of benzene from 80 to 40 °C with water from 25 to 40 °C, U = 450 W/m²·K. Solution outline: Q from benzene side, water flow from the cold-side balance, counter-flow ΔT_lm = 25.9 K, area ≈ 6.0 m², then choose pipe length for the tube diameter given.

## Q3 (10 marks)
Explain why the heat transfer coefficient in boiling rises sharply after the onset of nucleate boiling and then falls beyond the critical heat flux. Sketch the boiling curve and mark the Leidenfrost point.

## Q4 (15 marks)
Two parallel plates at 800 K (ε = 0.7) and 400 K (ε = 0.5). Find the net flux and the flux after inserting one shield with ε = 0.1 on both sides. Solution: without shield q'' = 5.67e-8 × (800⁴ - 400⁴) / (1/0.7 + 1/0.5 - 1) = 9.6 kW/m²; with the shield the denominator gains 1/0.1 + 1/0.1 - 1 = 19, so q'' drops to about 1.06 kW/m².
"""),
    # ------------------------------------------------------------------ CHL502 Chemical Reaction Engineering
    ("CHL502", "lecture", 1, "Lecture 1 – Rate laws and the Arrhenius equation",
     "Rate definition, reaction order, rate constant and its temperature dependence.",
     """# Rate laws

## Rate of reaction
For a species A, -r_A is the moles of A consumed per unit volume per unit time. For a homogeneous reaction aA + bB → cC, the rates are related by -r_A/a = -r_B/b = r_C/c.

## Elementary and non-elementary rate laws
An elementary reaction has a rate law that follows its stoichiometry: for A + B → C, -r_A = k C_A C_B. Most industrial reactions are not elementary, and their order must come from experiments. The overall order is the sum of the exponents. Units of k depend on the order: s⁻¹ for first order, m³/(mol·s) for second order.

## Arrhenius equation
k = A exp(-E/RT). Taking two temperatures: ln(k2/k1) = (E/R)(1/T1 - 1/T2). A common rule of thumb, that rates double for every 10 °C rise near room temperature, corresponds to E ≈ 53 kJ/mol. Plot ln k against 1/T: the slope is -E/R.

## Worked example
k = 0.020 s⁻¹ at 350 K and 0.080 s⁻¹ at 375 K. ln 4 = (E/8.314)(1/350 - 1/375); 1.386 = (E/8.314)(1.905 × 10⁻⁴); E = 60.5 kJ/mol.
"""),
    ("CHL502", "lecture", 3, "Lecture 3 – Interpreting batch reactor data",
     "Integral and differential methods, half-life, finding the order.",
     """# Batch reactor data

## Integral method
Guess an order, integrate the rate law and test for a straight line. Zero order: C_A = C_A0 - k t. First order: ln(C_A0/C_A) = k t. Second order (one reactant): 1/C_A - 1/C_A0 = k t. If the plot curves, try another order.

## Differential method
Estimate -dC_A/dt from the data (finite differences or a fitted polynomial), then plot ln(-dC_A/dt) against ln C_A. The slope is the order n and the intercept is ln k. The method is noisy, so smooth the data first.

## Half-life method
For an nth-order reaction, t_½ = (2^(n-1) - 1) / (k (n - 1) C_A0^(n-1)) for n ≠ 1, and t_½ = ln 2 / k for first order. If the half-life does not change with initial concentration, the reaction is first order.

## Conversion
X_A = (N_A0 - N_A)/N_A0. For a constant-volume first-order batch reactor, X_A = 1 - exp(-k t).
"""),
    ("CHL502", "lecture", 5, "Lecture 5 – Design of ideal reactors: batch, CSTR and PFR",
     "Design equations, Levenspiel plots, comparing CSTR and PFR volumes.",
     """# Ideal reactor design

## Design equations
Batch: t = N_A0 ∫ dX / (-r_A V). CSTR (well mixed, outlet equals tank contents): V = F_A0 X / (-r_A) evaluated at the exit. PFR (no axial mixing): V = F_A0 ∫₀^X dX / (-r_A). Space time τ = V / v0.

## First-order liquid-phase results
CSTR: X = k τ / (1 + k τ). PFR: X = 1 - exp(-k τ). For k τ = 2, a CSTR reaches 67% conversion and a PFR 86%.

## Levenspiel plot
Plot F_A0/(-r_A) against X. The PFR volume is the area under the curve; the CSTR volume is the rectangle up to the exit conversion. For positive-order reactions the curve rises with X, so a PFR is always smaller than a CSTR for the same conversion.

## CSTRs in series
N equal CSTRs in series for a first-order reaction give X = 1 - 1/(1 + k τ_i)^N. As N grows, the train approaches a PFR. Two or three tanks already recover most of the difference, which is why cascades are common.

## Worked example
A → B, first order, k = 0.25 min⁻¹, v0 = 10 L/min, target X = 0.9. CSTR: τ = X/(k(1 - X)) = 36 min, V = 360 L. PFR: τ = ln(10)/0.25 = 9.2 min, V = 92 L.
"""),
    ("CHL502", "lecture", 7, "Lecture 7 – Multiple reactions, selectivity and yield",
     "Parallel and series reactions; choosing reactor type and conditions.",
     """# Multiple reactions

## Parallel reactions
A → D (desired, order a1) and A → U (undesired, order a2). The instantaneous selectivity S_D/U = (k_D/k_U) C_A^(a1 - a2). If a1 > a2 keep C_A high: use a batch reactor or PFR, no inert dilution. If a1 < a2 keep C_A low: use a CSTR or dilute the feed. Temperature favours the reaction with the higher activation energy.

## Series reactions
A → B → C with B desired. B rises and then falls. For first-order steps in a PFR, the time of maximum B is t_max = ln(k2/k1)/(k2 - k1). Stopping at the right time or space time is essential; a CSTR gives a lower maximum yield of B than a PFR.

## Yield and selectivity
Overall selectivity is moles of desired product per mole of undesired product. Yield is moles of desired product per mole of A reacted (or fed; state which). Report both in design reviews.
"""),
    ("CHL502", "lecture", 9, "Lecture 9 – Non-ideal reactors and residence time distribution",
     "RTD, E(t) and F(t) curves, tanks-in-series and dispersion models.",
     """# Non-ideal flow

## Residence time distribution
Inject a pulse of tracer at the inlet and record the outlet concentration C(t). E(t) = C(t)/∫C dt is the fraction of fluid leaving with age between t and t + dt. The mean residence time t_m = ∫ t E dt should equal V/v0; if it is smaller there is dead volume, if the curve shows an early spike there is bypassing.

## Ideal RTDs
PFR: a spike at t = τ. CSTR: E(t) = (1/τ) exp(-t/τ).

## Tanks-in-series model
Fit the variance σ² of E(t): the number of tanks N = τ²/σ². Use N to predict conversion for first-order reactions with the CSTR-series formula.

## Segregation model
For first-order reactions conversion depends only on the RTD: X̄ = ∫ X_batch(t) E(t) dt. For other orders the degree of mixing also matters.
"""),
    ("CHL502", "tutorial", 6, "Tutorial 4 – CSTR and PFR sizing",
     "Problems on single reactors, cascades and Levenspiel plots.",
     """# Tutorial 4: reactor sizing

## Problem 1
Second-order liquid reaction 2A → B, k = 0.05 L/(mol·min), C_A0 = 2 mol/L, v0 = 5 L/min, X = 0.8. Find CSTR and PFR volumes. Answer: CSTR τ = X/(k C_A0 (1 - X)²) = 200 min, V = 1000 L. PFR τ = X/(k C_A0 (1 - X)) = 40 min, V = 200 L.

## Problem 2
Two equal CSTRs in series replace one CSTR of the same total volume for a first-order reaction with k τ_total = 4. Compare conversions. Answer: one tank 80%; two tanks 1 - 1/3² = 88.9%.

## Problem 3
Explain from a Levenspiel plot when a CSTR followed by a PFR is better than the reverse order. Answer: for a curve with a minimum (autocatalytic reactions) put the CSTR at the minimum and the PFR after it.
"""),
    ("CHL502", "pyq", None, "Mid-semester paper 2025 (with solutions)",
     "Last year's mid-semester paper for Chemical Reaction Engineering.",
     """# Chemical Reaction Engineering mid-semester examination, 2025

## Q1 (6 marks)
The rate of a reaction triples between 300 K and 320 K. Find the activation energy. Solution: ln 3 = (E/8.314)(1/300 - 1/320); E = 43.8 kJ/mol.

## Q2 (8 marks)
Batch data for A → products: t (min) = 0, 10, 20, 40; C_A (mol/L) = 1.00, 0.74, 0.55, 0.30. Find the order and k. Solution: ln(C_A0/C_A) = 0, 0.30, 0.60, 1.20, linear in t, so first order with k = 0.030 min⁻¹.

## Q3 (8 marks)
Size a CSTR for 75% conversion of a first-order reaction with k = 0.1 min⁻¹ and v0 = 20 L/min. Solution: τ = 0.75/(0.1 × 0.25) = 30 min, V = 600 L.

## Q4 (8 marks)
For parallel reactions with a1 = 2 and a2 = 1, which reactor and feed policy maximise selectivity? Solution: keep C_A high: PFR or batch, concentrated feed, no recycle of product-rich stream.
"""),
    # ------------------------------------------------------------------ CHL503 Process Data Analytics
    ("CHL503", "lecture", 1, "Lecture 1 – Cleaning plant data with pandas",
     "Reading historian exports, timestamps, missing values and outliers.",
     """# Cleaning plant data

## Historian exports
Plant historians export tag values with timestamps, often at uneven intervals. Read them with pandas.read_csv(parse_dates=["timestamp"]) and set the timestamp as the index. Resample to a regular interval with df.resample("1min").mean().

## Missing values
Short gaps (a few samples) can be filled by time interpolation: df.interpolate(method="time"). Long gaps should stay missing and be flagged, because filling them invents data. Never fill a gap that spans a shutdown.

## Outliers
Use a rolling median and the median absolute deviation (MAD): flag points more than 3 scaled MADs from the rolling median. This is more robust than mean ± 3σ because the mean is pulled by the very outliers you are trying to find.
"""),
    ("CHL503", "lecture", 4, "Lecture 4 – Statistical process control and control charts",
     "Shewhart X-bar and R charts, control limits, Western Electric rules.",
     """# Statistical process control

## Why control charts
Every process varies. Common-cause variation is the natural noise of a stable process; special-cause variation signals that something changed (a fouled sensor, a new raw material lot). A control chart separates the two so that operators act only on special causes.

## X-bar and R charts
Take subgroups of n samples. Plot the subgroup mean X̄ and range R. Centre lines are the grand mean X̿ and mean range R̄. Limits: X̄ chart UCL/LCL = X̿ ± A2 R̄; R chart UCL = D4 R̄, LCL = D3 R̄. For n = 5: A2 = 0.577, D3 = 0, D4 = 2.114.

## Western Electric rules
Signal a special cause if: one point is beyond 3σ; two of three consecutive points are beyond 2σ on the same side; four of five are beyond 1σ on the same side; or eight consecutive points fall on one side of the centre line.

## Control limits are not specification limits
Control limits describe what the process does; specification limits describe what the customer needs. A process can be in control and still produce out-of-spec product. Capability index Cp = (USL - LSL)/(6σ) measures this; Cp ≥ 1.33 is a common target.
"""),
    ("CHL503", "lecture", 6, "Lecture 6 – Regression on process data",
     "Least squares, residual checks, multicollinearity in plant variables.",
     """# Regression on process data

## Least squares
Fit y = Xβ + ε by minimising the sum of squared residuals: β = (XᵀX)⁻¹Xᵀy. In Python use statsmodels OLS to get standard errors and p-values, or scikit-learn for prediction pipelines.

## Check the residuals
Plot residuals against fitted values and against time. A funnel shape means non-constant variance; a pattern over time means autocorrelation, which is common in plant data sampled every minute. Use the Durbin-Watson statistic: values near 2 mean no autocorrelation.

## Multicollinearity
Plant variables move together (feed rate, steam flow and product flow). Correlated inputs inflate coefficient variance. Check the variance inflation factor; VIF above 10 is a warning. Remedies: drop redundant tags, use ridge regression, or use principal component regression.

## R² is not enough
A high R² on training data says little about prediction. Hold out a later time period for testing, because random splits leak information between neighbouring samples.
"""),
    ("CHL503", "tutorial", 5, "Tutorial 3 – Control chart exercise",
     "Build X-bar and R charts for reactor temperature subgroups.",
     """# Tutorial 3: control charts

## Data
Twenty subgroups of five reactor temperature readings have grand mean 182.4 °C and mean range 2.6 °C.

## Tasks and answers
1. Compute X̄ chart limits. Answer: 182.4 ± 0.577 × 2.6 = 180.9 to 183.9 °C.
2. Compute R chart limits. Answer: LCL 0, UCL 2.114 × 2.6 = 5.5 °C.
3. Subgroup 14 has mean 184.2 °C. What do you conclude? Answer: beyond the upper limit; investigate a special cause before using these limits for ongoing monitoring.
4. Estimate σ for individual readings. Answer: σ = R̄/d2 = 2.6/2.326 = 1.12 °C.
"""),
]

# Question papers: course_code -> assessment name -> list of (text, max_marks, topic, model_answer, common_mistake)
QUESTIONS: dict[str, dict[str, list[tuple[str, float, str, str, str]]]] = {
    "CHL501": {
        "Quiz 1": [
            ("State Fourier's law and explain the sign convention.", 4, "Conduction",
             "q'' = -k dT/dx. Heat flows down the temperature gradient, so the flux is positive when dT/dx is negative. Units: W/m², k in W/m·K.",
             "Writing q = k dT/dx without the minus sign, or giving units of k as W/m²·K."),
            ("A 0.2 m firebrick wall (k = 1.2) is backed by 0.1 m insulating brick (k = 0.15). Inside 900 °C, h = 40; outside 30 °C, h = 10. Find the heat flux.", 6, "Thermal resistances",
             "R = 1/40 + 0.2/1.2 + 0.1/0.15 + 1/10 = 0.959 m²·K/W; q'' = 870/0.959 = 907 W/m².",
             "Leaving out the two film resistances, which gives about 1,042 W/m²."),
        ],
        "Quiz 2": [
            ("Water flows in a tube at Re = 40,000, Pr = 5, D = 25 mm, k = 0.62. Find h using Dittus–Boelter (heating).", 5, "Convection",
             "Nu = 0.023 × 40000^0.8 × 5^0.4 = 0.023 × 4800 × 1.904 = 210; h = 210 × 0.62/0.025 = 5,210 W/m²·K.",
             "Using n = 0.3 for heating, or dividing by the radius instead of the diameter."),
            ("Explain why adding insulation to a thin wire can increase heat loss.", 5, "Critical radius",
             "Outer surface area (and so convective loss) grows with radius while the conduction resistance grows only as ln(r); heat loss peaks at r_cr = k/h.",
             "Stating that insulation always reduces heat loss."),
        ],
        "Assignment": [
            ("Size a counter-flow exchanger: oil 2 kg/s, c_p 2.1 kJ/kg·K, 120 → 70 °C; water 25 → 55 °C; U = 300 W/m²·K.", 10, "Heat exchangers",
             "Q = 210 kW; ΔT1 = 65, ΔT2 = 45; ΔT_lm = 54.4 K; A = 12.9 m².",
             "Using parallel-flow temperature differences for a counter-flow unit."),
            ("Repeat the design with the effectiveness-NTU method and confirm the area.", 10, "Effectiveness-NTU",
             "C_oil = 4.2 kW/K (C_min), C_water = 7.0 kW/K; ε = 50/95 = 0.526; C_r = 0.6; solve for NTU ≈ 0.92; A = NTU × C_min / U = 12.9 m².",
             "Taking C_min from the water side."),
        ],
        "Mid-sem": [
            ("Derive the temperature profile and heat rate for steady conduction through a cylindrical shell.", 6, "Conduction in cylinders",
             "From d/dr(r dT/dr) = 0: T = C1 ln r + C2; Q = 2πkL(T1 - T2)/ln(r2/r1).",
             "Using the plane-wall result Q = kAΔT/L with an arithmetic mean area without justification."),
            ("Steam pipe: r_i 25 mm, r_o 30 mm, k_steel 45, 40 mm glass wool k = 0.04, h_i 5000, h_o 12, 180 °C to 25 °C. Find loss per metre.", 8, "Composite cylinders",
             "Resistances per m: 0.0013 + 0.0006 + 2.34 + 0.19 = 2.53 K·m/W; Q/L = 155/2.53 = 61 W/m.",
             "Using the inner radius for the outside film area."),
            ("Compare h for air flow and water flow at the same Re in a tube. Which property drives the difference?", 8, "Convection",
             "Nu depends on Pr^0.4 and h = Nu k/D. Water's much higher k (0.6 vs 0.026) and higher Pr give h roughly 50–100 times larger.",
             "Attributing the difference only to velocity."),
            ("State Kirchhoff's law and find the net flux between plates at 800 K (ε 0.7) and 400 K (ε 0.5).", 8, "Radiation",
             "α = ε for a grey diffuse surface. q'' = σ(800⁴ - 400⁴)/(1/0.7 + 1/0.5 - 1) = 9.6 kW/m².",
             "Using Celsius temperatures in σT⁴."),
        ],
    },
    "CHL502": {
        "Quiz 1": [
            ("Define the rate of reaction for species A and relate -r_A to r_C for aA + bB → cC.", 4, "Rate laws",
             "-r_A is moles of A consumed per volume per time; -r_A/a = r_C/c, so r_C = (c/a)(-r_A).",
             "Mixing up the stoichiometric ratio (writing a/c)."),
            ("k = 0.020 s⁻¹ at 350 K and 0.080 s⁻¹ at 375 K. Find E.", 6, "Arrhenius equation",
             "ln 4 = (E/R)(1/350 - 1/375) → E = 8.314 × 1.386 / 1.905e-4 = 60.5 kJ/mol.",
             "Subtracting temperatures directly instead of their reciprocals."),
        ],
        "Quiz 2": [
            ("First-order reaction with k τ = 2. Find conversion in a CSTR and in a PFR.", 5, "Ideal reactors",
             "CSTR X = 2/3 = 0.67; PFR X = 1 - e⁻² = 0.86.",
             "Using the PFR formula for both reactors."),
            ("Why do two CSTRs in series beat one CSTR of the same total volume for a positive-order reaction?", 5, "CSTRs in series",
             "The first tank runs at higher concentration and so a higher rate; the train approaches plug flow on the Levenspiel plot.",
             "Saying the residence time is longer (it is the same)."),
        ],
        "Assignment": [
            ("Size a CSTR and a PFR for 2A → B, k = 0.05 L/mol·min, C_A0 = 2 mol/L, v0 = 5 L/min, X = 0.8.", 10, "Reactor sizing",
             "CSTR τ = X/(kC_A0(1 - X)²) = 200 min → 1000 L; PFR τ = X/(kC_A0(1 - X)) = 40 min → 200 L.",
             "Forgetting to square (1 - X) in the CSTR expression."),
            ("Parallel reactions with orders 2 (desired) and 1 (undesired): choose the reactor and justify with selectivity.", 10, "Selectivity",
             "S = (k_D/k_U) C_A; keep C_A high → PFR or batch, concentrated feed.",
             "Choosing a CSTR because it is 'well mixed'."),
        ],
        "Mid-sem": [
            ("Rate triples between 300 K and 320 K. Find E.", 6, "Arrhenius equation",
             "E = R ln 3/(1/300 - 1/320) = 43.8 kJ/mol.",
             "Using log base 10 without converting."),
            ("Batch data t = 0, 10, 20, 40 min; C_A = 1.00, 0.74, 0.55, 0.30. Find the order and k.", 8, "Batch data",
             "ln(C_A0/C_A) = 0, 0.30, 0.60, 1.20 is linear in t → first order, k = 0.030 min⁻¹.",
             "Testing only second order and forcing a fit."),
            ("Size a CSTR for 75% conversion, k = 0.1 min⁻¹, v0 = 20 L/min.", 8, "CSTR design",
             "τ = X/(k(1 - X)) = 30 min; V = 600 L.",
             "Using the PFR equation (gives 277 L)."),
            ("Sketch the Levenspiel plot and explain why a PFR is smaller for positive-order kinetics.", 8, "Levenspiel plot",
             "F_A0/(-r_A) rises with X; PFR volume is the area under the curve, CSTR the rectangle at exit X, which is larger.",
             "Drawing the curve falling with conversion."),
        ],
    },
    "CHL503": {
        "Quiz 1": [
            ("Why is a rolling median with MAD preferred to mean ± 3σ for outlier detection in plant data?", 4, "Data cleaning",
             "The median and MAD are robust: outliers do not pull them, while the mean and σ are inflated by the outliers themselves.",
             "Saying the median is 'more accurate' without explaining robustness."),
            ("When should a gap in historian data not be interpolated?", 6, "Missing data",
             "When the gap is long or spans a shutdown or mode change; filling it invents behaviour that never happened. Flag it instead.",
             "Recommending forward-fill for every gap."),
        ],
        "Quiz 2": [
            ("Compute X-bar chart limits for X̿ = 182.4 °C, R̄ = 2.6 °C, n = 5.", 5, "Control charts",
             "182.4 ± 0.577 × 2.6 = 180.9 to 183.9 °C.",
             "Using 3σ of all individual readings instead of A2 R̄."),
            ("Distinguish control limits from specification limits.", 5, "SPC",
             "Control limits describe process behaviour; specification limits are customer requirements. A stable process can still be out of spec.",
             "Treating them as the same thing."),
        ],
        "Assignment": [
            ("Fit a regression of yield on temperature and feed rate; report coefficients and residual checks.", 10, "Regression",
             "Use OLS, report β with standard errors, plot residuals vs fitted and vs time, check Durbin-Watson.",
             "Reporting R² only."),
            ("Two inputs have VIF 14. Explain the problem and two remedies.", 10, "Multicollinearity",
             "Correlated inputs inflate coefficient variance; drop one tag, use ridge or principal component regression.",
             "Saying the model is wrong because R² is high."),
        ],
        "Mid-sem": [
            ("List the four Western Electric rules.", 6, "SPC rules",
             "One point beyond 3σ; 2 of 3 beyond 2σ same side; 4 of 5 beyond 1σ same side; 8 in a row on one side.",
             "Listing only the 3σ rule."),
            ("Compute Cp for USL 186 °C, LSL 178 °C, σ = 1.12 °C and comment.", 8, "Capability",
             "Cp = 8/(6 × 1.12) = 1.19; below the 1.33 target, so reduce variation.",
             "Using the range instead of σ."),
            ("Why does a random train/test split overstate accuracy on minute-level plant data?", 8, "Validation",
             "Neighbouring samples are autocorrelated, so test points have near-copies in training; hold out a later time block.",
             "Saying more data always fixes it."),
            ("Write pandas code to resample a tag to 1-minute means and interpolate short gaps only.", 8, "pandas",
             "df.resample('1min').mean().interpolate(method='time', limit=5)",
             "Interpolating without a limit."),
        ],
    },
}
