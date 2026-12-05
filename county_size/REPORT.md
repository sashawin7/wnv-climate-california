# WNV incidence in large vs. small California counties, 2006–2025

**Research question:** Is there differential WNV incidence and case count in counties with
larger populations vs. not, and how do counties within each group differ from one another?

These three figures go alongside the existing figures (a) and (b) and use the same definitions:
**Large** = average population over 2006–2025 of 250,000 or more (26 counties), **Small** =
under 250,000 (32 counties). The full county list is in [DEFINITIONS.md](DEFINITIONS.md). All
numbers cover MMWR years 2006–2025. 2026 is left out because it is incomplete.

| Group | Counties | Cases | Average cases per 100,000 per year |
|---|---:|---:|---:|
| Large | 26 | 5,562 | 0.77 |
| Small | 32 | 956 | 1.92 |
| Statewide | 58 | 6,518 | 0.85 |

---

## Figure A: Funnel plot (county incidence vs. population)

![Figure A](figures/fig_a_funnel.png)

**Caption.** Each dot is one county's average yearly WNV cases per 100,000 residents, 2006–2025,
plotted against its average population. The black line is the statewide average (0.85). The
gray curves show how far a county's rate could stray from that average by chance alone if
every county had the same true rate. Counties above the funnel have more cases than chance would
explain, and counties below have fewer. The y-axis is stretched at the low end so that the many
counties near zero can be told apart. Counties with no cases sit on the 0 line.

**Key takeaways**
1. **Almost every county with too many cases is in the Central Valley, large or small.** 17
   counties are above the 99.8% limit. 15 of them are Central Valley counties (9 small, 6 large).
   The other two are Los Angeles and Orange, which sit just above the line.
2. **The groups differ less than their averages suggest.** The *typical* county has about the same
   rate in both groups: the median is 0.38 for large counties and 0.35 for small ones. The small
   group's high average comes from a cluster of small Sacramento/San Joaquin Valley counties
   (Glenn, Butte, Colusa, Yuba, Yolo, Sutter, Tehama, Kings, Madera). Most other small counties
   are inside the funnel or below it.

**Where each county falls (99.8% limits)**

| | Above the funnel | Below the funnel |
|---|---|---|
| **Large (26)** | **8:** Stanislaus, Kern, Tulare, Fresno, Merced, San Joaquin, Orange, Los Angeles | **15:** San Bernardino, Solano, Contra Costa, San Diego, Ventura, San Luis Obispo, Santa Clara, Monterey, Marin, Santa Barbara, Santa Cruz, San Mateo, Sonoma, Alameda, San Francisco |
| **Small (32)** | **9:** Glenn, Butte, Colusa, Yuba, Yolo, Sutter, Tehama, Kings, Madera | **5:** Imperial, El Dorado, Napa, Humboldt, San Benito |

Between the 95% and 99.8% limits: Placer (large, above) and Nevada, Mendocino, Tuolumne, Lassen,
Del Norte (small, below). Inside the 95% limits: Riverside and Sacramento (large), plus 13 small
counties. Those 13 include five counties that never had a case (Plumas, Mariposa, Trinity,
Sierra, Alpine): they are so small that zero cases is still consistent with the state rate. Each county's expected and observed counts are in
`tables/funnel_counties.csv`.

37 of the 58 counties are outside the 99.8% limits. If chance alone were at work, we would
expect about 0.1 county (0.2% of 58). So counties really do differ in WNV risk, most likely
because of geography, climate and mosquito habitat, not just because some counties are small.

---

## Figure B: Heatmap (county × year incidence)

![Figure B](figures/fig_b_heatmap.png)

**Caption.** Each row is a county and each column a year. Darker purple means more cases per
100,000 that year, and light gray means no cases at all. Large counties are on top and small
counties below, each sorted from highest to lowest 20-year average (the numbers on the right).
The colored strip beside the names shows each county's region. The colors go in bands that
roughly double (under 0.5, 0.5–1, 1–2, 2–5, 5–10, 10–20, 20+). That keeps the map readable even
though Glenn County reached 68.5 per 100,000 in 2015. The 10 county-years at 20 or more (7 of
them Glenn) all share the darkest color.

**Key takeaways**
1. **Within each group, counties split into "nearly every year" and "almost never."**
   - Central Valley counties, large and small, have cases in most years.
   - Bay Area and Central Coast large counties (Alameda, San Francisco, San Mateo, Sonoma, Santa
     Cruz, Santa Barbara) have a stray case every few years.
   - Eight small counties had no cases in all 20 years: San Benito, Lassen, Del Norte, Plumas,
     Mariposa, Trinity, Sierra, Alpine.
2. **The small-county spike years come from a handful of Sacramento Valley counties.** In every
   spike year, Central Valley counties made up 90–97% of all small-county cases. Butte, Glenn,
   Yolo, Sutter and Yuba led each time.

**Who caused the small-county spikes** (each county's share of that year's small-county cases;
counties with at least 5% shown; full table in `tables/small_county_spike_shares.csv`)

| Year | Small-county cases (rate per 100,000) | Main contributors |
|---|---|---|
| 2006 | 107 (4.47) | Butte 31 (29%), Yolo 26 (24%), Glenn 12 (11%), Sutter 12 (11%) |
| 2013 | 70 (2.85) | Butte 23 (33%), Sutter 10 (14%), Glenn 9 (13%), Yuba 9 (13%), Yolo 6 (9%) |
| 2014 | 82 (3.32) | Butte 24 (29%), Yolo 15 (18%), Glenn 10 (12%), Sutter 8 (10%), Yuba 6 (7%) |
| 2015 | 113 (4.56) | Butte 53 (47%), Glenn 19 (17%), Yuba 10 (9%), Yolo 8 (7%) |
| 2016 | 91 (3.65) | Butte 21 (23%), Yolo 16 (18%), Sutter 12 (13%), Yuba 11 (12%), Kings 8 (9%), Glenn 6 (7%), Madera 6 (7%), Tehama 5 (5%) |
| 2023 | 109 (4.31) | Yolo 39 (36%), Butte 18 (17%), Kings 9 (8%), Madera 9 (8%), Sutter 7 (6%), Lake 6 (6%), Shasta 6 (6%) |

Butte alone is the largest contributor in five of the six years. Over the whole period, Butte
and Glenn together account for 36% of all small-county cases.

---

## Figure C: Does the size gap hold within regions?

### C1: Pooled incidence by size group and region

![Figure C1](figures/fig_c1_region_bars.png)

**Caption.** Average yearly cases per 100,000 for large and small counties in each of the three
Snyder et al. (2020) regions. Each bar pools all counties in its group. The number of counties
and total cases are under each bar, and the small-to-large ratio is under each region name.
Southern California has only one small county (Imperial). Its bar is hatched and flagged
because it is a single county's rate, not a group average.

### C2: Funnel plot by region

![Figure C2](figures/fig_c2_region_funnels.png)

**Caption.** The Figure A funnel split into one panel per region, with the same axes and the same
statewide limits in every panel. The text above each panel counts how many large and small
counties fall above and below the funnel. County names are in Figure A.

**Key takeaways**
1. **Within the Central Valley and Other California, small counties do have higher rates.**
   - Central Valley: small 3.66 vs. large 1.73, so small is 2.1 times large.
   - Other California: small 0.29 vs. large 0.12, so small is 2.5 times large. Both of these are
     well below the state average, though, and rest on only 64 and 204 cases.
   - Southern California has only Imperial as a small county (0.40 vs. 0.79 for large), so it
     can't answer the question.
2. **Much of the headline gap comes from *where* small counties are, not just their size.** 48%
   of small-county residents live in the Central Valley, the region with by far the most WNV,
   compared with 16% of large-county residents. Most large-county residents (60%) live in
   Southern California, which has a moderate rate. The Central Valley supplies 92% of all
   small-county cases. In C2, the Central Valley panel is the only one where many counties sit
   above the funnel, and that is true of its large counties as well as its small ones.

**In plain language: is it size, or region?** Both, but region is the bigger part.
- **Size matters within regions:** inside the Central Valley, and to a lesser degree in the rest
  of Northern/Central California, small counties have about twice the rate of large counties in
  the same region.
- **Region drives the overall gap:** the overall 2.5-times gap between small and large counties
  (1.92 vs. 0.77) is larger than the gap inside any region with enough counties to judge. That
  happens because so many small-county residents live in the Central Valley.
- **A check that holds region fixed:** take each group's regional rates and weight them by the
  *other* group's regional mix of residents.
  - Small counties given large counties' regional mix: small 0.89 vs. large 0.77, a gap of only
    **1.15 times**. This version leans heavily on Imperial, because large counties' mix puts 60%
    of the weight on Southern California.
  - Large counties given small counties' regional mix: large 0.94 vs. small 1.92, a gap of
    **2.0 times**.

  Either way the gap shrinks from 2.5 times, which shows that part of it is regional mix. The
  numbers are in `tables/region_standardized.csv`.

---

## Technical choices (and why)

1. **Size groups.** Each county is Large or Small for all 20 years, based on its average yearly
   population over 2006–2025 (cutoff 250,000). This matches figure (a): its yearly values average
   about 0.76 (large) and 1.9 (small), in line with the 0.77 and 1.92 here. Details and the
   county list are in [DEFINITIONS.md](DEFINITIONS.md).
2. **"Average annual incidence" = total cases ÷ total person-years × 100,000.** Person-years are
   the 20 yearly populations added up. This is the same as asking: across all 20 years, how many
   cases per 100,000 residents per year? For a group, cases and person-years are added up across
   counties first ("pooled"). That way Los Angeles counts as the 10 million people it has, not as
   one county equal to Alpine's 1,100.
3. **Annual totals use every week** of each MMWR year (52 or 53 weeks), matching figure (a).
4. **Funnel limits use the exact Poisson distribution.** For each county I asked: if this county
   had the statewide rate, how many cases would we expect over its person-years, and what range
   would chance alone produce?
   - The Poisson distribution is the standard model for counts of rare events. Using it exactly
     (rather than the common bell-curve shortcut) matters for small counties: Alpine, for
     example, expects only 0.2 cases in 20 years.
   - The 95% and 99.8% limits are roughly "2 and 3 standard deviations." A county outside the
     99.8% limits would happen by chance about 1 time in 500.
   - Whole-number counts make exact limits jump in steps. I smoothed between the steps (the
     method in Spiegelhalter 2005, *Statistics in Medicine*), which is why the curves have small
     wiggles at the far left, where expected counts are below 1.
   - "Above" and "below" use the same limits that are drawn. I also checked them against an
     exact one-sided Poisson test, and the two agree for every county.
5. **Axes in Figures A and C2.**
   - The x-axis (population) is on a log scale because counties range from 1,100 to 10 million
     people.
   - The y-axis is stretched at the low end (position = log₁₀(rate + 0.1)). A plain log axis
     can't show zero-case counties. A plain axis squeezes the 37 counties below 1 per 100,000
     into a thin strip where their labels collide.
   - The tick labels are ordinary rates, so you read the axis normally. Just note that equal
     distances are not equal amounts.
6. **Labels in Figure A.** It labels every county outside the 99.8% limits plus the 11 counties
   with the most cases (39 labels). A short script I wrote places each label next to its dot,
   draws a thin line when the label has to move away, and stops lines from crossing. No new
   packages were installed (adjustText was not needed).
7. **Heatmap colors.**
   - Zero-case years get their own light gray. Stepped bands that roughly double each step act
     like a log scale but are easier to read than a continuous gradient.
   - The top band (20+) is a cap: it holds 10 county-years, listed below.
   - The bottom band (under 0.5) holds 164 county-years, mostly single cases in big counties.
   - Purple is used so the heatmap can't be confused with the blue/orange size groups.
   - The region strip uses muted sage, sand and slate gray, which also differ in lightness so
     they can be told apart without color. The color-blindness checker in my plotting guidelines
     needs Node.js, which isn't installed, so these colors were checked by eye rather than by the
     tool.
   - The 10 capped cells: Glenn 2006, 2007, 2012, 2013, 2014, 2015, 2016; Butte 2015; Inyo 2017;
     Modoc 2006.
8. **Heatmap row order** within each group is by the 20-year pooled incidence (the right-hand
   column). Ties at zero go in order of population.
9. **No error bars on Figure C1.** A standard confidence interval for a pooled rate assumes the
   only uncertainty is chance. Figure A shows that counties differ for real reasons, so such
   intervals would look misleadingly narrow. C2 shows the county-to-county spread directly
   instead.
10. **Statewide limits in every C2 panel**, as requested. This shows each region against the
    same statewide yardstick, not against its own regional average.
11. **The region-mix check** (in the Figure C takeaways) is a simple form of "direct
    standardization": compare two groups as if they had the same regional mix of residents.
12. **Style** follows the existing `visualizations/` scripts and figure (a): Arial, white
    background, light gray horizontal gridlines only, no box, bold title with a gray subtitle
    aligned left, legend on top, source line bottom right. Large = blue `#2a78d6`, Small =
    orange `#eb6834`. Each figure is 13.33 × 7.5 in (a 16:9 slide), except the heatmap, which is
    13.33 × 11.5 in so all 58 rows stay legible. The heatmap reads best on its own slide or
    cropped to one group.

---

## Limitations

- **County data can't separate urban and rural areas within a county.** Large counties such as
  Kern, Fresno and Riverside include both cities and farmland. A county's rate is an average over
  very different places, so "large county" is not the same as "urban."
- **Rates in very small counties are unstable.** One case in Alpine (about 1,100 people) is 88
  per 100,000. The funnel accounts for this, but single-year rates in the heatmap for counties
  under about 30,000 people should be read with care.
- **Cases are counted by week reported, not week of infection.** Annual totals near the start
  and end of a year may shift slightly between years.
- **The 250,000 cutoff is a choice.** Counties just above and below it (Marin 255,836; Santa Cruz
  265,365; Butte 217,833; Yolo 210,650) are more alike than different. A different cutoff would
  move some counties between groups.
- **Merced (2006–2007) and Marin (2006–2008) had fewer than 250,000 residents in those years**
  but are classed as Large throughout, because the grouping uses each county's 20-year average.
- **The funnel assumes chance is the only reason rates differ.** It is good at flagging unusual
  counties, but with 37 of 58 counties outside the limits it mostly tells us that counties truly
  differ. For the largest counties, even a small difference (Los Angeles 0.96 vs. 0.85) falls
  outside the limits, because their funnel is very narrow.
- **Small × Southern California is a single county (Imperial),** so the within-region
  comparison in Southern California can't be generalized.
- **Regions are broad.** The Snyder et al. (2020) "Other California" region combines the Bay
  Area, the Central Coast, the North Coast and the Sierra. These areas differ in climate and in
  WNV risk.
- **Population is annual Census estimates**, one value per county per year (none carried
  forward in 2006–2025).

---

## Files created

All files are inside `county_size/`. No files outside it were changed, and nothing was committed.

| File | What it is |
|---|---|
| `DEFINITIONS.md` | Size group and region rules, the 2 × 3 county count, the 58-county table (Step 1) |
| `county_definitions.csv` | The 58-county table as data (used by all figures) |
| `REPORT.md` | This report |
| `src/build_definitions.py` | Builds `county_definitions.csv` and `DEFINITIONS.md` |
| `src/common.py` | Shared data loading, funnel limits, style, label placement |
| `src/fig_a_funnel.py` | Figure A |
| `src/fig_b_heatmap.py` | Figure B |
| `src/fig_c_regions.py` | Figures C1 and C2 |
| `figures/fig_a_funnel.png`, `.svg` | Figure A |
| `figures/fig_b_heatmap.png`, `.svg` | Figure B |
| `figures/fig_c1_region_bars.png`, `.svg` | Figure C1 |
| `figures/fig_c2_region_funnels.png`, `.svg` | Figure C2 |
| `tables/funnel_counties.csv` | Each county: person-years, observed and expected cases, limits, position |
| `tables/heatmap_county_year.csv` | County × year cases, population and incidence (the heatmap data) |
| `tables/small_county_spike_shares.csv` | Each small county's share of small-county cases in 2006, 2013–2016, 2023 |
| `tables/region_size_cells.csv` | The 6 size × region cells (counties, cases, person-years, rate) |
| `tables/region_standardized.csv` | The region-mix check |

**To rebuild everything** (from the repo root, using the project's `.venv`):

```
python county_size/src/build_definitions.py
python county_size/src/fig_a_funnel.py
python county_size/src/fig_b_heatmap.py
python county_size/src/fig_c_regions.py
```
