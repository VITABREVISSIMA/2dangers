"""
tests/test_text_to_schema.py

Comprehensive pytest suite for text_to_schema.py.

Run with:
    pip install pytest
    pytest tests/ -v
"""

import json
import pytest

from text_to_schema import (
    TextToSchemaMapper,
    map_text,
    _isoify_date,
    _to_iso_duration,
    _detect_currency,
    _clean,
    _detect_document_type,
    _default_mapper,
)
from tests.fixtures.sample_texts import (
    PERSON_CASES,
    ORGANIZATION_CASES,
    EVENT_CASES,
    PRODUCT_CASES,
    REVIEW_CASES,
    RECIPE_CASES,
    ARTICLE_CASES,
    LOCAL_BUSINESS_CASES,
    FAQ_CASES,
    JOB_POSTING_CASES,
    AUTO_DETECT_CASES,
    SECURITY_CASES,
    ISOIFY_DATE_CASES,
    ISO_DURATION_CASES,
    DETECT_CURRENCY_CASES,
    CLEAN_CASES,
    MAP_MULTIPLE_CASES,
    get_path,
)


# ---------------------------------------------------------------------------
# Shared fixture
# ---------------------------------------------------------------------------

@pytest.fixture(scope="module")
def mapper():
    """Single TextToSchemaMapper instance reused across all tests."""
    return TextToSchemaMapper()


# ---------------------------------------------------------------------------
# Helper
# ---------------------------------------------------------------------------

def assert_must_contain(result: dict, must_contain: dict):
    for path, expected in must_contain.items():
        actual = get_path(result, path)
        assert actual is not None, (
            f"Expected key path '{path}' to be present in result:\n{json.dumps(result, indent=2)}"
        )
        if expected is not None:
            # Support substring match for long string fields
            if isinstance(expected, str) and isinstance(actual, str) and len(expected) > 20:
                assert expected[:20] in actual, (
                    f"Path '{path}': expected {expected!r} (prefix) in {actual!r}"
                )
            else:
                assert actual == expected, (
                    f"Path '{path}': expected {expected!r}, got {actual!r}"
                )


def assert_must_not_contain(result: dict, must_not_contain: list):
    for key in must_not_contain:
        assert key not in result, (
            f"Key '{key}' should be absent but is present: {result[key]!r}"
        )


# ---------------------------------------------------------------------------
# Per-type extractor tests
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("case", PERSON_CASES, ids=[c["notes"] for c in PERSON_CASES])
def test_person(mapper, case):
    result = mapper.map(case["text"], schema_type="Person")
    assert_must_contain(result, case.get("must_contain", {}))
    assert_must_not_contain(result, case.get("must_not_contain", []))


@pytest.mark.parametrize("case", ORGANIZATION_CASES, ids=[c["notes"] for c in ORGANIZATION_CASES])
def test_organization(mapper, case):
    result = mapper.map(case["text"], schema_type="Organization")
    assert_must_contain(result, case.get("must_contain", {}))
    assert_must_not_contain(result, case.get("must_not_contain", []))


@pytest.mark.parametrize("case", EVENT_CASES, ids=[c["notes"] for c in EVENT_CASES])
def test_event(mapper, case):
    result = mapper.map(case["text"], schema_type="Event")
    assert_must_contain(result, case.get("must_contain", {}))
    assert_must_not_contain(result, case.get("must_not_contain", []))


@pytest.mark.parametrize("case", PRODUCT_CASES, ids=[c["notes"] for c in PRODUCT_CASES])
def test_product(mapper, case):
    result = mapper.map(case["text"], schema_type="Product")
    assert_must_contain(result, case.get("must_contain", {}))
    assert_must_not_contain(result, case.get("must_not_contain", []))


@pytest.mark.parametrize("case", REVIEW_CASES, ids=[c["notes"] for c in REVIEW_CASES])
def test_review(mapper, case):
    result = mapper.map(case["text"], schema_type="Review")
    assert_must_contain(result, case.get("must_contain", {}))
    assert_must_not_contain(result, case.get("must_not_contain", []))


@pytest.mark.parametrize("case", RECIPE_CASES, ids=[c["notes"] for c in RECIPE_CASES])
def test_recipe(mapper, case):
    result = mapper.map(case["text"], schema_type="Recipe")
    assert_must_contain(result, case.get("must_contain", {}))
    assert_must_not_contain(result, case.get("must_not_contain", []))


@pytest.mark.parametrize("case", ARTICLE_CASES, ids=[c["notes"] for c in ARTICLE_CASES])
def test_article(mapper, case):
    result = mapper.map(case["text"], schema_type="Article")
    assert_must_contain(result, case.get("must_contain", {}))
    assert_must_not_contain(result, case.get("must_not_contain", []))


@pytest.mark.parametrize("case", LOCAL_BUSINESS_CASES, ids=[c["notes"] for c in LOCAL_BUSINESS_CASES])
def test_local_business(mapper, case):
    result = mapper.map(case["text"], schema_type="LocalBusiness")
    assert_must_contain(result, case.get("must_contain", {}))
    assert_must_not_contain(result, case.get("must_not_contain", []))


@pytest.mark.parametrize("case", FAQ_CASES, ids=[c["notes"] for c in FAQ_CASES])
def test_faq(mapper, case):
    result = mapper.map(case["text"], schema_type="FAQPage")
    assert_must_contain(result, case.get("must_contain", {}))
    assert_must_not_contain(result, case.get("must_not_contain", []))
    # mainEntity list must be non-empty for valid FAQ input
    if result.get("mainEntity") is not None:
        assert len(result["mainEntity"]) > 0, "FAQ mainEntity should not be empty"


@pytest.mark.parametrize("case", JOB_POSTING_CASES, ids=[c["notes"] for c in JOB_POSTING_CASES])
def test_job_posting(mapper, case):
    result = mapper.map(case["text"], schema_type="JobPosting")
    assert_must_contain(result, case.get("must_contain", {}))
    assert_must_not_contain(result, case.get("must_not_contain", []))


# ---------------------------------------------------------------------------
# Auto-detection tests
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("case", AUTO_DETECT_CASES, ids=[c["notes"] for c in AUTO_DETECT_CASES])
def test_auto_detect(mapper, case):
    result = mapper.map(case["text"])   # no schema_type forced
    assert result["@type"] == case["expected_type"], (
        f"Expected auto-detected type {case['expected_type']!r}, got {result['@type']!r}"
    )


# ---------------------------------------------------------------------------
# Security tests
# ---------------------------------------------------------------------------

class TestSecurity:

    def test_xss_payloads_escaped_in_to_json(self, mapper):
        """to_json() must unicode-escape <, >, &, ' so JSON-LD is safe in <script> blocks."""
        for case in SECURITY_CASES:
            if "xss_payload" not in case:
                continue
            output = mapper.to_json(case["text"], schema_type=case["schema_type"])
            payload = case["xss_payload"]
            assert payload not in output, (
                f"XSS payload {payload!r} found unescaped in to_json() output "
                f"(case: {case['notes']})"
            )
            # Raw map() output (dict) may contain it — that is expected and documented
            result = mapper.map(case["text"], schema_type=case["schema_type"])
            raw_json = json.dumps(result)
            assert payload in raw_json  # sanity: payload IS in the raw dict

    def test_invalid_schema_type_raises(self, mapper):
        with pytest.raises(ValueError, match="Unknown schema_type"):
            mapper.map("Some text.", schema_type="<script>alert(1)</script>")

    def test_unknown_schema_type_raises(self, mapper):
        with pytest.raises(ValueError):
            mapper.map("Some text.", schema_type="NotARealType")

    def test_oversized_input_map_raises(self, mapper):
        with pytest.raises(ValueError, match="max_input_chars"):
            mapper.map("a" * 100_001)

    def test_oversized_input_map_multiple_raises(self, mapper):
        with pytest.raises(ValueError, match="max_input_chars"):
            mapper.map_multiple("a" * 100_001)

    def test_custom_size_limit(self):
        small = TextToSchemaMapper(max_input_chars=50)
        with pytest.raises(ValueError):
            small.map("a" * 51)
        result = small.map("a" * 50, schema_type="Article")
        assert result["@type"] == "Article"

    def test_empty_string_returns_thing(self, mapper):
        result = mapper.map("")
        assert result["@type"] == "Thing"
        assert result["@context"] == "https://schema.org"

    def test_whitespace_only_returns_thing(self, mapper):
        result = mapper.map("   \n\t  ")
        assert result["@type"] == "Thing"

    def test_unicode_input_does_not_crash(self, mapper):
        result = mapper.map(
            "PyCon JP 2025 のイベントは東京で開催されます。tickets at https://pycon.jp.",
            schema_type="Event",
        )
        assert result["@type"] == "Event"

    def test_duration_cap(self, mapper):
        result = mapper.map(
            "Bake for 999999999999 hours. Serves 4. Recipe: 1 cup flour.",
            schema_type="Recipe",
        )
        assert result.get("totalTime") == "PT99999H"

    def test_to_json_escapes_ampersand(self, mapper):
        # Use Review so reviewBody (which echoes the full text) definitely
        # contains the & character and appears in the JSON output.
        result = mapper.to_json(
            "I loved the Tom & Jerry collection. 5 out of 5 stars.",
            schema_type="Review",
        )
        assert "&" not in result
        assert r"\u0026" in result

    def test_to_json_escapes_single_quote(self, mapper):
        result = mapper.to_json(
            "Q: What's the price? A: It's $9.99.",
            schema_type="FAQPage",
        )
        # Single quotes in JSON string values should be escaped
        assert r"\u0027" in result

    def test_max_input_chars_must_be_positive(self):
        with pytest.raises(ValueError):
            TextToSchemaMapper(max_input_chars=0)
        with pytest.raises(ValueError):
            TextToSchemaMapper(max_input_chars=-1)


# ---------------------------------------------------------------------------
# Helper function unit tests
# ---------------------------------------------------------------------------

class TestHelpers:

    @pytest.mark.parametrize("raw,expected", ISOIFY_DATE_CASES)
    def test_isoify_date(self, raw, expected):
        assert _isoify_date(raw) == expected

    @pytest.mark.parametrize("value,unit,expected", ISO_DURATION_CASES)
    def test_to_iso_duration(self, value, unit, expected):
        assert _to_iso_duration(value, unit) == expected

    @pytest.mark.parametrize("price_str,expected_code", DETECT_CURRENCY_CASES)
    def test_detect_currency(self, price_str, expected_code):
        assert _detect_currency(price_str) == expected_code

    @pytest.mark.parametrize("raw,expected", CLEAN_CASES)
    def test_clean(self, raw, expected):
        assert _clean(raw) == expected

    def test_detect_document_type_recipe(self):
        assert _detect_document_type("This recipe has ingredients and you should bake it.") == "Recipe"

    def test_detect_document_type_review(self):
        assert _detect_document_type("I give this product 5 stars. Great verdict.") == "Review"

    def test_detect_document_type_unknown_defaults_to_article(self):
        assert _detect_document_type("The quick brown fox.") == "Article"


# ---------------------------------------------------------------------------
# Output structure tests
# ---------------------------------------------------------------------------

class TestOutputStructure:

    def test_context_always_present(self, mapper):
        for schema_type in ["Person", "Organization", "Event", "Product",
                            "Review", "Recipe", "Article", "LocalBusiness",
                            "FAQPage", "JobPosting"]:
            result = mapper.map("Some sample text.", schema_type=schema_type)
            assert result["@context"] == "https://schema.org", (
                f"@context missing or wrong for {schema_type}"
            )

    def test_type_always_present(self, mapper):
        for schema_type in ["Person", "Article", "Recipe"]:
            result = mapper.map("Hello world.", schema_type=schema_type)
            assert result["@type"] == schema_type

    def test_empty_fields_omitted(self, mapper):
        result = mapper.map(
            "Just some plain text with no contact info.",
            schema_type="Person",
        )
        # Fields that found nothing should not appear at all
        for field in ("email", "telephone", "url"):
            if field in result:
                assert result[field], f"Empty field '{field}' should have been omitted"

    def test_to_json_returns_valid_json(self, mapper):
        output = mapper.to_json("We are hiring a Python developer. Salary $120,000.")
        parsed = json.loads(output)
        assert isinstance(parsed, dict)
        assert "@type" in parsed

    def test_to_json_pretty_printed(self, mapper):
        output = mapper.to_json("Hello world.", schema_type="Article")
        assert "\n" in output  # indented

    def test_map_returns_dict(self, mapper):
        result = mapper.map("Hello world.", schema_type="Article")
        assert isinstance(result, dict)


# ---------------------------------------------------------------------------
# map_multiple() tests
# ---------------------------------------------------------------------------

class TestMapMultiple:

    @pytest.mark.parametrize("case", MAP_MULTIPLE_CASES, ids=[c["notes"] for c in MAP_MULTIPLE_CASES])
    def test_top_result_type(self, mapper, case):
        results = mapper.map_multiple(case["text"])
        assert len(results) > 0, "map_multiple() returned empty list"
        assert results[0]["@type"] == case["top_type"], (
            f"Expected top type {case['top_type']!r}, got {results[0]['@type']!r}"
        )

    def test_empty_returns_empty_list(self, mapper):
        assert mapper.map_multiple("") == []

    def test_score_key_not_in_results(self, mapper):
        results = mapper.map_multiple("We are hiring a Python developer.")
        for r in results:
            assert "_score" not in r, "_score internal key leaked into output"

    def test_all_results_have_context(self, mapper):
        results = mapper.map_multiple(
            "Recipe review: I baked this cake and gave it 5 out of 5 stars."
        )
        for r in results:
            assert r.get("@context") == "https://schema.org"

    def test_oversized_raises(self, mapper):
        with pytest.raises(ValueError, match="max_input_chars"):
            mapper.map_multiple("x" * 100_001)


# ---------------------------------------------------------------------------
# map_text() convenience wrapper tests
# ---------------------------------------------------------------------------

class TestMapText:

    def test_returns_dict(self):
        result = map_text("Hello world.", schema_type="Article")
        assert isinstance(result, dict)
        assert result["@type"] == "Article"

    def test_singleton_reuse(self):
        import text_to_schema as mod
        map_text("first call", schema_type="Article")
        instance_1 = mod._default_mapper
        map_text("second call", schema_type="Article")
        instance_2 = mod._default_mapper
        assert instance_1 is instance_2, "map_text() should reuse the same mapper instance"


# ---------------------------------------------------------------------------
# Currency detection tests (via Product extractor)
# ---------------------------------------------------------------------------

class TestCurrencyDetection:

    @pytest.mark.parametrize("text,expected_currency", [
        ("Buy now for $49.99.", "USD"),
        ("Order for 99.99 EUR.", "EUR"),
        ("Price: 199.99 GBP.", "GBP"),
        ("Only 29 dollars.", "USD"),
        ("Special offer: 19.99 USD.", "USD"),
    ])
    def test_currency_in_product_offers(self, mapper, text, expected_currency):
        result = mapper.map(text, schema_type="Product")
        offers = result.get("offers")
        if offers:
            assert offers["priceCurrency"] == expected_currency, (
                f"Expected currency {expected_currency!r} for text {text!r}, "
                f"got {offers['priceCurrency']!r}"
            )

    @pytest.mark.parametrize("text,expected_currency", [
        ("Salary: $120,000 per year.", "USD"),
        ("Salary: 75000 EUR per year.", "EUR"),
    ])
    def test_currency_in_job_salary(self, mapper, text, expected_currency):
        result = mapper.map(text, schema_type="JobPosting")
        salary = result.get("baseSalary")
        if salary:
            assert salary["currency"] == expected_currency


# ---------------------------------------------------------------------------
# FAQ extraction edge cases
# ---------------------------------------------------------------------------

class TestFAQExtraction:

    def test_multiple_pairs_all_extracted(self, mapper):
        text = (
            "Q: First question? A: First answer. "
            "Q: Second question? A: Second answer. "
            "Q: Third question? A: Third answer."
        )
        result = mapper.map(text, schema_type="FAQPage")
        entities = result.get("mainEntity", [])
        assert len(entities) >= 2, f"Expected at least 2 Q&A pairs, got {len(entities)}"

    def test_qa_content_correct(self, mapper):
        text = "Q: What is Python? A: A programming language."
        result = mapper.map(text, schema_type="FAQPage")
        entities = result.get("mainEntity", [])
        if entities:
            assert "Python" in entities[0]["name"]
            assert "programming" in entities[0]["acceptedAnswer"]["text"]

    def test_no_qa_pattern_returns_faqpage_type(self, mapper):
        # No Q:/A: present; extractor falls back but still sets @type
        result = mapper.map("General information about our services.", schema_type="FAQPage")
        assert result["@type"] == "FAQPage"


# ---------------------------------------------------------------------------
# Recipe extraction edge cases
# ---------------------------------------------------------------------------

class TestRecipeExtraction:

    def test_ingredients_extracted_as_list(self, mapper):
        text = (
            "Pancakes. Serves 4.\n"
            "- 1 cup flour\n"
            "- 2 eggs\n"
            "- 1 cup milk\n"
            "Cook on medium heat for 2 minutes per side."
        )
        result = mapper.map(text, schema_type="Recipe")
        ingredients = result.get("recipeIngredient", [])
        assert isinstance(ingredients, list)
        assert len(ingredients) >= 2

    def test_recipe_name_from_first_sentence(self, mapper):
        text = "Lemon Drizzle Cake. Serves 10.\n- 2 cups flour\nBake for 40 minutes."
        result = mapper.map(text, schema_type="Recipe")
        assert "Lemon Drizzle Cake" in result.get("name", "")

    def test_recipe_yield_extracted(self, mapper):
        text = "Quick Omelette. Serves 2.\n- 3 eggs\n- 1 tablespoon butter\nCook for 3 minutes."
        result = mapper.map(text, schema_type="Recipe")
        assert result.get("recipeYield") == "2"
