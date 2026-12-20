# Artificial Analysis v5.0 source verification

Verified 2026-10-28 using unauthenticated GETs of the official public pages below.
Each page returned structured Next.js `initialModels` rows containing the listed
numeric field. Fields are read directly; the collector does not recompute AA's index.

| Board | Official page | Structured score field | Release |
| --- | --- | --- | --- |
| Intelligence Index v5.0 | https://artificialanalysis.ai/evaluations/artificial-analysis-intelligence-index | `intelligenceIndex` | `v5.0` |
| AA-Briefcase v1.1 | https://artificialanalysis.ai/evaluations/aa-briefcase | `briefcaseElo` | `v1.1` |
| AutomationBench-AA | https://artificialanalysis.ai/evaluations/automationbench-aa | `automationBenchPartialScore` | `page` |
| Terminal-Bench 4.0 | https://artificialanalysis.ai/evaluations/terminalbench-4-0 | `terminalBench40` | existing board |
| FrontierCode 2.0 | https://artificialanalysis.ai/evaluations/frontiercode-2-0 | `frontierCode20` | `v2.0` |
| AA-Omniscience v1.1 | https://artificialanalysis.ai/evaluations/omniscience | `omniscience` | `v1.1` |
| GDP.pdf | https://artificialanalysis.ai/evaluations/gdp-pdf | `gdpPdfAllPass` | `page` |
| HLE-Diamond | https://artificialanalysis.ai/evaluations/hle-diamond | `hleDiamond` | `page` |
| CritPt v2 (Hard Subset) | https://artificialanalysis.ai/evaluations/critpt-v2?critpt-subset=hard | `critptAgenticHard` | `v2:hard` |
| Terminal-Bench-Science 0.1 | https://artificialanalysis.ai/evaluations/terminal-bench-science | `terminalBenchScience` | `v0.1` |

The official index page links all nine component pages. The hard CritPt subset
uses `critptAgenticHard`, not the full-set `critptAgentic` or the earlier `critpt`.
AutomationBench uses its partial score, not objectives-completed or strict score.
GDP.pdf uses all-pass rate, not mean criterion pass rate. FrontierCode uses its
2.0 field, not the earlier `frontierCode` field.

The index and Omniscience endpoints now serve different versions from those
previously configured. Their old registry and hierarchy IDs are disabled and
excluded from the new catalog, while historical files remain untouched. New
versioned IDs prevent scores from crossing methodology boundaries. Expected
page headings guard these sources, and exports reject snapshots with a release
that differs from the source's configured release.

All newly configured pages exposed 28 selected rows during verification. The
total-index page advertised 77 models; other boards advertised their own totals.
The collector exports this coverage explicitly and preserves missing scores as
null. The larger `models` catalog contains names, not the missing score rows, and
is not treated as a complete leaderboard. No login, download controls, private
API, or guessed endpoint was used.

The export now has 31 boards: 8 LiveBench, 22 AA (current overall, nine v5.0
components, and twelve other independent evaluations), and 1 DeepSWE. The nine
components include the existing Terminal-Bench board; seven boards were added.


## 2026-11-04: v5.0.1 release

The same official index and methodology pages now explicitly identify v5.0.1.
The nine components remain listed on both pages. The public score field remains
`intelligenceIndex`; the page advertises 28 selected models out of 97.
A separate source ID `artificial_analysis_intelligence_index_v5_0_1`, runtime ID
`aa_intelligence_index_v5_0_1`, and release `v5.0.1` replace the active v5.0 board.
The old source and hierarchy entries stay disabled for auditability. Exact heading
and export release validation remain enabled; v5.0 snapshots cannot satisfy this release.


## 2026-11-25: v5.0.2 release

The official index page and the November 24 changelog confirm v5.0.2:
https://artificialanalysis.ai/changelog . Terminal-Bench now uses v4.1 verifiers
and FrontierCode 2.0 uses an updated trajectory scanner. The official index page
retains its score label and reports 28 of 155 models at verification time.
The new source and runtime IDs are `artificial_analysis_intelligence_index_v5_0_2`
and `aa_intelligence_index_v5_0_2`. The v5.0.1 entries are disabled, not deleted.
The existing `intelligenceIndex` parser remains guarded by the new exact heading;
live structured payload collection must be verified by CI. The standalone
Terminal-Bench 4.0 page still exists as a legacy evaluation and is left separate;
no unverified v4.1 score field is configured in this repair.

## 2026-12-20: AutomationBench-AA v1.5 and GDP.pdf v1.1

Both official pages changed their methodology and page headings. The collector
keeps exact heading checks, disables the superseded source and hierarchy
entries, and exports separate versioned boards. Historical snapshots are not
rewritten. Verified the new official payloads: the primary metric is
`initialModels[].score` on each page (29/140 models for AutomationBench-AA,
30/102 for GDP.pdf). AutomationBench-AA uses its guardrail-adjusted objective
score, not the raw objectives metric. GDP.pdf uses all-pass, not mean criterion
pass rate. The current static export still contains 31 boards.
