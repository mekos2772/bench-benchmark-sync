from __future__ import annotations

import json

import pytest

from collector.artificial_analysis.collector import ArtificialAnalysisCollector
from collector.models import FetchContext
from persistence.hash import sha256_bytes


@pytest.mark.parametrize(
    "heading",
    [
        "Artificial Analysis Intelligence Index v4.3.2",
        "Artificial Analysis Intelligence Index v5.0",
        "Artificial Analysis Intelligence Index v5.0.1",
        "Artificial Analysis Intelligence Index v5.0.3",
        "",
    ],
)
def test_index_version_change_fails_before_parsing_scores(monkeypatch, heading):
    raw = f"<h1>{heading}</h1>".encode()
    monkeypatch.setattr(
        "collector.artificial_analysis.collector._read_url", lambda url, context: raw
    )
    collector = ArtificialAnalysisCollector(
        {
            "benchmark_id": "artificial_analysis_intelligence_index_v5_0_2",
            "source_type": "official_page_endpoint",
            "endpoint": "https://example.invalid/",
            "expected_page_heading": "Artificial Analysis Intelligence Index v5.0.2",
            "release_id": "v5.0.2",
        }
    )
    result = collector.fetch()
    assert result.status == "failed"
    assert result.payload is None
    assert "AA page version changed" in result.error_message


@pytest.mark.parametrize("version", ["v5.0.2", "v5.0.3", "v5.1", "v6.0"])
def test_current_index_version_collects_scores(monkeypatch, version):
    from pathlib import Path

    from collector.registry import CollectorRegistry

    source = Path(__file__).resolve().parents[1] / "config" / "sources.yaml"
    collector = CollectorRegistry(source).create(
        "artificial_analysis_intelligence_index"
    )
    frame = (
        '1:["$","div",null,{"initialModels":['
        '{"slug":"unit-model","name":"Unit Model","intelligenceIndex":62}'
        ']}]'
    )
    raw = (
        f"<h1>Artificial Analysis Intelligence Index {version}</h1>"
        "<div>1 of 2 models</div>"
        "<script>self.__next_f.push("
        + json.dumps([1, frame])
        + ")</script>"
    ).encode()
    monkeypatch.setattr(
        "collector.artificial_analysis.collector._read_url", lambda url, context: raw
    )
    result = collector.fetch()
    assert result.status == "success", result.error_message
    assert result.release_id == version
    rows = collector.normalize(collector.parse(result.payload))
    assert len(rows) == 1
    assert rows[0].score == 62
    assert rows[0].benchmark == "artificial_analysis_intelligence_index"
    assert rows[0].release == version
    assert rows[0].comparison_key.startswith(version + ":")


@pytest.mark.parametrize("heading, field", [
    ("Unrelated Leaderboard v5.0.3", "intelligenceIndex"),
    ("Artificial Analysis Intelligence Index", "intelligenceIndex"),
    ("Artificial Analysis Intelligence Index v5.0.3", "otherScore"),
])
def test_dynamic_index_rejects_unknown_heading_or_score_field(monkeypatch, heading, field):
    from pathlib import Path

    from collector.registry import CollectorRegistry

    source = Path(__file__).resolve().parents[1] / "config/sources.yaml"
    collector = CollectorRegistry(source).create("artificial_analysis_intelligence_index")
    frame = '1:["$","div",null,{"initialModels":' + json.dumps([{"name": "Unit", field: 62}]) + '}]'
    raw = (f"<h1>{heading}</h1><script>self.__next_f.push("
           + json.dumps([1, frame]) + ")</script>").encode()
    monkeypatch.setattr(
        "collector.artificial_analysis.collector._read_url", lambda url, context: raw
    )
    result = collector.fetch()
    assert result.status == "failed"
    assert result.payload is None


def test_frontiercode_aa_renamed_heading_still_collects_scores(monkeypatch):
    frame = (
        '1:["$","div",null,{"initialModels":['
        '{"slug":"unit-model","name":"Unit Model","frontierCode20":0.491}'
        ']}]'
    )
    raw = (
        "<h1>FrontierCode-AA 2.0 Benchmark</h1>"
        "<script>self.__next_f.push("
        + json.dumps([1, frame])
        + ")</script>"
    ).encode()
    monkeypatch.setattr(
        "collector.artificial_analysis.collector._read_url", lambda url, context: raw
    )
    collector = ArtificialAnalysisCollector(
        {
            "benchmark_id": "frontiercode_v2_0",
            "source_name": "FrontierCode-AA 2.0 official public page",
            "source_type": "official_page_endpoint",
            "endpoint": "https://example.invalid/evaluations/frontiercode-2-0",
            "expected_page_heading": "FrontierCode-AA 2.0 Benchmark",
            "evaluation_field": "FrontierCode 2.0: Score",
            "release_id": "v2.0",
        }
    )
    result = collector.fetch()
    assert result.status == "success", result.error_message
    rows = collector.normalize(collector.parse(result.payload))
    assert len(rows) == 1
    assert rows[0].score == 0.491
    assert rows[0].model == "Unit Model"


def test_public_page_metadata_reports_subset_without_counting_script_text():
    from collector.artificial_analysis.collector import _page_metadata

    raw = (
        b"<h1>AA-Omniscience <span>v1.1</span></h1>"
        b'<script>"999 of 999 models"</script>'
        b"<div><span>28</span> of <span>77</span> models</div>"
    )
    assert _page_metadata(raw) == ("AA-Omniscience v1.1", 77)
    assert _page_metadata(b"<h1>No coverage published</h1>") == ("No coverage published", None)


@pytest.mark.parametrize(
    ("metric", "field"),
    [
        ("AA-Briefcase Elo", "briefcaseElo"),
        ("AutomationBench-AA: Score", "automationBenchPartialScore"),
        ("FrontierCode 2.0: Score", "frontierCode20"),
        ("AA-Omniscience Index: Score", "omniscience"),
        ("GDP.pdf: All-pass Rate", "gdpPdfAllPass"),
        ("HLE-Diamond: Score", "hleDiamond"),
        ("CritPt v2 (Hard Subset): Score", "critptAgenticHard"),
        ("Terminal-Bench-Science 0.1: Score", "terminalBenchScience"),
    ],
)
def test_v5_evaluations_use_the_verified_official_score_field(metric, field):
    from collector.artificial_analysis.collector import _page_model_field

    assert _page_model_field(metric) == field


SOURCE = {
    "benchmark_id": "artificial_analysis_coding",
    "status": "enabled",
    "source_name": "Artificial Analysis Coding API",
    "source_type": "official_api",
    "api_family": "artificial_analysis",
    "endpoint": "https://example.invalid/api/v2/language/models",
    "secret_env": "ARTIFICIAL_ANALYSIS_API_KEY",
    "evaluation_field": "artificial_analysis_coding_index",
}

PAGE_SOURCE = {
    "benchmark_id": "terminal_bench_v4_0",
    "status": "enabled",
    "source_name": "Artificial Analysis Terminal-Bench page",
    "source_type": "official_page_endpoint",
    "endpoint": "https://example.invalid/evaluations/terminalbench-v4-0",
    "evaluation_field": "Terminal-Bench v4.0",
    "jsonld_name": "Terminal-Bench v4.0: Score",
}


def test_missing_api_key_does_not_make_a_request(monkeypatch):
    monkeypatch.delenv("ARTIFICIAL_ANALYSIS_API_KEY", raising=False)
    collector = ArtificialAnalysisCollector(SOURCE)
    result = collector.fetch()
    assert result.status == "manual_review"
    assert result.payload is None
    assert "ARTIFICIAL_ANALYSIS_API_KEY" in (result.error_message or "")


def test_artificial_analysis_normalizes_selected_evaluation_field():
    collector = ArtificialAnalysisCollector(SOURCE)
    raw = json.dumps(
        {
            "pages": [
                {
                    "intelligence_index_version": "v4.3",
                    "data": [
                        {
                            "id": "model-1",
                            "model": "Unit Model",
                            "provider": "Unit Provider",
                            "evaluations": {"artificial_analysis_coding_index": {"score": 72.5}},
                        },
                        {"model": "No Score", "evaluations": {}},
                    ],
                }
            ]
        },
        separators=(",", ":"),
    ).encode()
    collector._last_fetch = type(
        "Fetch",
        (),
        {
            "content_hash": sha256_bytes(raw),
            "fetch_time": "2026-09-08T00:00:00Z",
            "release_id": "v4.3",
        },
    )()
    records = collector.normalize(collector.parse(raw))
    assert len(records) == 2
    assert records[0].score == 72.5
    assert records[0].release == "v4.3"
    assert records[0].extra["evaluation_field"] == "artificial_analysis_coding_index"
    assert records[1].score is None
    assert records[0].rank is None


def test_fetch_paginates_without_logging_api_key(monkeypatch):
    monkeypatch.setenv("ARTIFICIAL_ANALYSIS_API_KEY", "unit-test-key")
    calls: list[tuple[str, dict[str, str]]] = []

    class Response:
        def __init__(self, body: bytes):
            self.body = body

        def __enter__(self):
            return self

        def __exit__(self, *_args):
            return None

        def read(self):
            return self.body

    def fake_urlopen(request, timeout):
        calls.append((request.full_url, dict(request.header_items())))
        if len(calls) == 1:
            body = {"data": [], "pagination": {"next": "https://example.invalid/page-2"}}
        else:
            body = {"data": [], "pagination": {}}
        return Response(json.dumps(body).encode())

    monkeypatch.setattr(
        "collector.artificial_analysis.collector.urllib.request.urlopen", fake_urlopen
    )
    result = ArtificialAnalysisCollector(SOURCE).fetch(
        FetchContext(fetch_time="2026-09-08T00:00:00Z")
    )
    assert result.status == "success"
    assert len(calls) == 2
    assert all(headers.get("X-api-key") == "unit-test-key" for _, headers in calls)
    assert "unit-test-key" not in (result.error_message or "")


def test_page_property_value_score_uses_mid_and_preserves_interval():
    collector = ArtificialAnalysisCollector(
        {
            **PAGE_SOURCE,
            "benchmark_id": "gdpval_aa_elo",
            "evaluation_field": "gdpvalAaElo",
            "jsonld_name": "GDPval-AA v2.1 Leaderboard",
        }
    )
    raw = json.dumps(
        {
            "documents": [
                {
                    "@type": "Dataset",
                    "name": "GDPval-AA v2.1 Leaderboard",
                    "data": [
                        {
                            "label": "Unit Model",
                            "gdpvalAaElo": [
                                {"@type": "PropertyValue", "name": "mid", "value": 1763.64},
                                {"@type": "PropertyValue", "name": "lower", "value": 1744.8},
                                {"@type": "PropertyValue", "name": "upper", "value": 1782.48},
                            ],
                        }
                    ],
                }
            ]
        },
        separators=(",", ":"),
    ).encode()
    collector._last_fetch = type(
        "Fetch",
        (),
        {
            "content_hash": sha256_bytes(raw),
            "fetch_time": "2026-09-08T00:00:00Z",
            "release_id": "page_jsonld",
        },
    )()
    records = collector.normalize(collector.parse(raw))
    assert records[0].score == 1763.64
    assert records[0].extra["score_interval"]["lower"] == 1744.8
    assert records[0].extra["score_interval"]["upper"] == 1782.48


def test_public_page_jsonld_requires_no_api_key(monkeypatch):
    html = (
        b'<html><script type="application/ld+json">'
        b'{"@type":"Dataset","name":"Terminal-Bench v4.0: Score",'
        b'"data":[{"label":"GPT-6 Astra (xhigh)",'
        b'"Terminal-Bench v4.0":0.5959,'
        b'"detailsUrl":"/models/gpt-6-astra-xhigh"}]}'
        b"</script></html>"
    )
    monkeypatch.setattr(
        "collector.artificial_analysis.collector._read_url", lambda url, context: html
    )
    monkeypatch.delenv("ARTIFICIAL_ANALYSIS_API_KEY", raising=False)
    collector = ArtificialAnalysisCollector(PAGE_SOURCE)
    result = collector.fetch(FetchContext(fetch_time="2026-09-08T00:00:00Z"))
    assert result.status == "success"
    records = collector.normalize(collector.parse(result.payload))
    assert records[0].model == "GPT-6 Astra (xhigh)"
    assert records[0].score == 0.5959
    assert records[0].extra["details_url"] == "/models/gpt-6-astra-xhigh"


def test_record_value_matches_score_suffix_and_camelcase_metric():
    from collector.artificial_analysis.collector import _record_value

    assert _record_value({"AA-LCR v1.1": 0.88}, "AA-LCR v1.1") == 0.88
    assert _record_value({"Terminal-Bench v4.0": 0.59}, "Terminal-Bench v4.0: Score") == 0.59
    assert (
        _record_value(
            {"opennessIndex": 88.88, "detailsUrl": "/models/x"},
            "Artificial Analysis Openness Index: Score",
        )
        == 88.88
    )
    assert _record_value({"a": 1, "b": 2, "detailsUrl": "/x"}, "Unknown: Score") is None


def test_current_page_payload_reads_initial_models():
    collector = ArtificialAnalysisCollector(PAGE_SOURCE)
    raw = json.dumps(
        {
            "url": PAGE_SOURCE["endpoint"],
            "page_models": [
                {
                    "slug": "unit-model",
                    "name": "Unit Model",
                    "terminalBench40": 0.595959595959596,
                    "creator": {"name": "Unit Provider"},
                },
                {
                    "slug": "missing-score",
                    "name": "Missing Score",
                    "terminalBench40": None,
                    "contextWindowTokens": 262144,
                },
            ],
            "documents": [],
        },
        separators=(",", ":"),
    ).encode()
    collector._last_fetch = type(
        "Fetch",
        (),
        {
            "content_hash": sha256_bytes(raw),
            "fetch_time": "2026-09-08T00:00:00Z",
            "release_id": "page_jsonld",
        },
    )()
    records = collector.normalize(collector.parse(raw))
    assert [(record.model, record.score) for record in records] == [
        ("Unit Model", 0.595959595959596),
        ("Missing Score", None),
    ]
    assert records[0].provider == "Unit Provider"
    assert records[0].extra["details_url"] == "/models/unit-model"


def test_page_html_extracts_scored_flight_models():
    from collector.artificial_analysis.collector import _extract_page_models

    html = """
    <script>self.__next_f.push([1, "catalog models"])</script>
    <script>self.__next_f.push([1, "{\
\\"initialModels\\":[{\\"slug\\":\\"unit\\",\\"name\\":\\"Unit\\",\\"hle\\":0.61}]}"])</script>
    """
    rows = _extract_page_models(html.encode(), "Humanity's Last Exam: Score")
    assert len(rows) == 1
    assert rows[0]["slug"] == "unit"
    assert rows[0]["name"] == "Unit"
    assert rows[0]["hle"] == 0.61


def test_page_html_chooses_scored_models_not_larger_catalog():
    from collector.artificial_analysis.collector import _extract_page_models

    flight = (
        '1:["$","div",null,{"models":['
        '{"name":"Leader","intelligenceIndex":57.6},'
        '{"name":"Missing Score","contextWindowTokens":262144}] }]'
    )
    catalog = (
        '2:["$","div",null,{"models":['
        + ",".join(json.dumps({"name": f"Catalog {i}", "release": "v1"}) for i in range(20))
        + "]}]"
    )
    html = "".join(
        "<script>self.__next_f.push(" + json.dumps([1, item]) + ")</script>"
        for item in (flight, catalog)
    )
    rows = _extract_page_models(html.encode(), "Artificial Analysis Intelligence Index: Score")
    assert len(rows) == 2
    assert rows[0]["intelligenceIndex"] == 57.6


def test_page_field_mappings_for_versioned_and_short_names():
    from collector.artificial_analysis.collector import _page_model_field

    assert _page_model_field("Terminal-Bench v4.0") == "terminalBench40"
    assert _page_model_field("AA-LCR v1.1") == "lcr"
    assert _page_model_field("MLCR-AA") == "mlcrOverall"


def test_jsonld_name_match_tolerates_version_v_prefix():
    # The site renamed "Terminal-Bench v4.0: Score" to "Terminal-Bench 4.0: Score";
    # matching must survive either direction of that cosmetic rewrite.
    collector = ArtificialAnalysisCollector(
        {
            **PAGE_SOURCE,
            "benchmark_id": "terminal_bench_v4_0",
            "jsonld_name": "Terminal-Bench 4.0: Score",
        }
    )

    def payload_with(name):
        return json.dumps(
            {
                "documents": [
                    {
                        "@type": "Dataset",
                        "name": name,
                        "data": [{"label": "Unit Model", "score": 0.42}],
                    }
                ]
            },
            separators=(",", ":"),
        ).encode()

    for live_name in ("Terminal-Bench 4.0: Score", "Terminal-Bench v4.0: Score"):
        rows = collector.parse(payload_with(live_name))
        assert rows and rows[0]["score"] == 0.42

    # configured with the old v-form against the new name must also match
    old = ArtificialAnalysisCollector(
        {
            **PAGE_SOURCE,
            "benchmark_id": "terminal_bench_v4_0",
            "jsonld_name": "Terminal-Bench v4.0: Score",
        }
    )
    rows = old.parse(payload_with("Terminal-Bench 4.0: Score"))
    assert rows and rows[0]["score"] == 0.42

    # a genuinely different dataset still must not match
    try:
        collector.parse(payload_with("Terminal-Bench Hard: Score"))
        raise AssertionError("expected ValueError for unrelated dataset name")
    except ValueError as exc:
        assert "no data[]" in str(exc)


@pytest.mark.parametrize(
    ("boards", "expected"),
    [
        ([{"initialModels": [{"name": "Model", "score": 0.765}]}], 0.765),
        ([
            {"slug": "critpt-v2", "initialModels": [{"name": "Model", "score": 0.86}]},
            {"slug": "critpt-v2-hard", "initialModels": [{"name": "Model", "score": 0.765}]},
        ], 0.765),
        ([
            {"slug": "critpt-v2", "initialModels": [{"name": "Model", "score": 0.86}]},
            {"slug": "unrelated", "initialModels": [{"name": "Model", "score": 0.10}]},
        ], None),
        ([{"models": [{"name": "Other catalog", "score": 0.10}]}], None),
        (
            [{"initialModels": [{"name": "Model", "score": 0.86, "critptAgenticHard": 0.765}]}],
            0.765,
        ),
    ],
)
def test_primary_board_score_does_not_mix_variants(monkeypatch, boards, expected):
    from pathlib import Path

    from collector.registry import CollectorRegistry

    c = CollectorRegistry(Path(__file__).resolve().parents[1] / "config/sources.yaml").create(
        "critpt_v2_hard"
    )
    payload = json.dumps([1, json.dumps(boards, separators=(",", ":"))])
    raw = (
        '<h1>CritPt v2 Benchmark</h1><div>1 of 2 models</div>'
        '<script type="application/ld+json">{"@type":"Dataset"}</script>'
        f'<script>self.__next_f.push({payload})</script>'
    ).encode()
    monkeypatch.setattr("collector.artificial_analysis.collector._read_url", lambda *_: raw)
    result = c.fetch()
    if expected is None:
        with pytest.raises(ValueError, match=r"has no data\[\]"):
            c.parse(result.payload)
    else:
        [row] = c.normalize(c.parse(result.payload))
        assert row.score == expected
        assert row.extra["coverage"] == {
            "collectedModels": 1, "totalModels": 2, "isComplete": False,
        }


@pytest.mark.parametrize(
    ("benchmark_id", "heading"),
    [
        ("terminal_bench_science_v0_1", "Terminal-Bench-Science 0.1 Benchmark"),
        ("terminalbench_hard", "Terminal-Bench Hard Benchmark"),
        ("terminalbench_v2_1", "Terminal-Bench 2.1 Benchmark"),
        ("terminal_bench_v4_0", "Terminal-Bench 4.0 Benchmark"),
    ],
)
def test_terminal_bench_reads_primary_board_score(monkeypatch, benchmark_id, heading):
    from pathlib import Path

    from collector.registry import CollectorRegistry

    registry = CollectorRegistry(Path(__file__).resolve().parents[1] / "config/sources.yaml")
    c = registry.create(benchmark_id)
    boards = {
        "models": [{"name": "Unrelated catalog", "score": 0.99}],
        "initialModels": [
            {"name": "First model", "score": 0.625},
            {"name": "Second model", "score": 0.75},
        ],
    }
    payload = json.dumps([1, json.dumps(boards, separators=(",", ":"))])
    raw = (
        f'<h1>{heading}</h1><div>2 of 3 models</div>'
        '<script type="application/ld+json">{"@type":"Dataset"}</script>'
        f'<script>self.__next_f.push({payload})</script>'
    ).encode()
    monkeypatch.setattr("collector.artificial_analysis.collector._read_url", lambda *_: raw)
    rows = c.normalize(c.parse(c.fetch().payload))
    assert sorted(row.score for row in rows) == [0.625, 0.75]
    assert all(row.extra["coverage"] == {
        "collectedModels": 2, "totalModels": 3, "isComplete": False,
    } for row in rows)


@pytest.mark.parametrize(
    ("source_id", "release", "legacy_heading", "other_metric", "score"),
    [
        ("automationbench_aa_v1_5", "v1.5",
         "AutomationBench-AA: Agentic SaaS Workflow Benchmark", "objectives", 0.813),
        ("gdp_pdf_v1_1", "v1.1", "GDP.pdf Benchmark", "macroCriterionPassRate", 0.436),
    ],
)
def test_versioned_aa_boards_read_only_the_primary_score(
    monkeypatch, source_id, release, legacy_heading, other_metric, score
):
    from pathlib import Path

    import yaml

    config = Path(__file__).resolve().parents[1] / "config" / "sources.yaml"
    sources = yaml.safe_load(config.read_text(encoding="utf-8"))["sources"]
    source = next(item for item in sources if item["benchmark_id"] == source_id)
    heading = source["expected_page_heading"]
    frame = json.dumps({"initialModels": [
        {"name": "Example", "slug": "example", "score": score, other_metric: 0.99},
        {"name": "Unscored", "slug": "unscored", other_metric: 0.99},
    ]})

    def page(h):
        return (f"<h1>{h}</h1><script>self.__next_f.push("
                + json.dumps([1, frame]) + ")</script>").encode()

    monkeypatch.setattr(
        "collector.artificial_analysis.collector._read_url", lambda *_: page(heading)
    )
    collector = ArtificialAnalysisCollector(source)
    result = collector.fetch()
    assert result.status == "success"
    assert result.release_id == release
    rows = collector.normalize(collector.parse(result.payload))
    assert {row.model: row.score for row in rows} == {"Example": score, "Unscored": None}

    monkeypatch.setattr(
        "collector.artificial_analysis.collector._read_url", lambda *_: page(legacy_heading)
    )
    rejected = collector.fetch()
    assert rejected.status == "failed"
    assert "page version changed" in rejected.error_message
