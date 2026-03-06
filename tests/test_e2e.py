"""
tests/test_e2e.py

End-to-end tests for TextToSchemaMapper.

Each test takes a complete sample sentence (or paragraph), runs the full
mapper pipeline, and compares the output against a pinned expected dict or
JSON string.  Unlike the unit tests in test_text_to_schema.py — which probe
individual fields with partial assertions — these tests assert the *entire*
output so that any unexpected addition or removal of a field is caught.

Run with:
    pytest tests/test_e2e.py -v
"""

import json
import pytest

from text_to_schema import TextToSchemaMapper
from tests.fixtures.e2e_cases import (
    FORCED_TYPE_CASES,
    AUTO_DETECT_E2E_CASES,
    TO_JSON_ESCAPE_CASES,
)


# ---------------------------------------------------------------------------
# Shared mapper (module-scoped for speed)
# ---------------------------------------------------------------------------

@pytest.fixture(scope="module")
def mapper():
    return TextToSchemaMapper()


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _id(case: dict) -> str:
    return case["notes"]


# ---------------------------------------------------------------------------
# 1. Forced-type full-dict snapshot tests
# ---------------------------------------------------------------------------

class TestForcedTypeSnapshots:
    """
    For each sample the schema_type is explicitly supplied.
    The full returned dict must match the pinned expected dict exactly.
    """

    @pytest.mark.parametrize("case", FORCED_TYPE_CASES, ids=[_id(c) for c in FORCED_TYPE_CASES])
    def test_full_dict_matches(self, mapper, case):
        result = mapper.map(case["text"], schema_type=case["schema_type"])
        assert result == case["expected"], (
            f"\n[{case['notes']}]\n"
            f"EXPECTED:\n{json.dumps(case['expected'], indent=2)}\n\n"
            f"GOT:\n{json.dumps(result, indent=2)}"
        )

    # ── Type-specific sanity checks derived from the same corpus ────────────

    def test_person_has_no_extra_keys(self, mapper):
        case = next(c for c in FORCED_TYPE_CASES if c["schema_type"] == "Person")
        result = mapper.map(case["text"], schema_type="Person")
        allowed = {"@context", "@type", "name", "email", "telephone", "url",
                   "worksFor", "homeLocation", "mentions"}
        extra = set(result) - allowed
        assert not extra, f"Unexpected top-level keys on Person: {extra}"

    def test_product_offer_has_required_keys(self, mapper):
        case = next(c for c in FORCED_TYPE_CASES if c["schema_type"] == "Product")
        result = mapper.map(case["text"], schema_type="Product")
        offer = result["offers"]
        assert "@type" in offer
        assert "price" in offer
        assert "priceCurrency" in offer

    def test_recipe_ingredient_list_order_preserved(self, mapper):
        case = next(c for c in FORCED_TYPE_CASES if c["schema_type"] == "Recipe")
        result = mapper.map(case["text"], schema_type="Recipe")
        assert result["recipeIngredient"] == case["expected"]["recipeIngredient"]

    def test_faq_entity_order_preserved(self, mapper):
        case = next(c for c in FORCED_TYPE_CASES if c["schema_type"] == "FAQPage")
        result = mapper.map(case["text"], schema_type="FAQPage")
        names = [e["name"] for e in result["mainEntity"]]
        assert names == ["How do I reset my password?", "Can I change my username?"]

    def test_event_start_before_end(self, mapper):
        case = next(c for c in FORCED_TYPE_CASES if c["schema_type"] == "Event")
        result = mapper.map(case["text"], schema_type="Event")
        assert result["startDate"] < result["endDate"]

    def test_article_headline_is_first_sentence(self, mapper):
        case = next(c for c in FORCED_TYPE_CASES if c["schema_type"] == "Article")
        result = mapper.map(case["text"], schema_type="Article")
        first_sentence = case["text"].split(".")[0] + "."
        assert result["headline"] == first_sentence

    def test_article_body_equals_cleaned_text(self, mapper):
        case = next(c for c in FORCED_TYPE_CASES if c["schema_type"] == "Article")
        result = mapper.map(case["text"], schema_type="Article")
        # articleBody is _clean(text) — all whitespace normalised to single spaces
        expected_body = " ".join(case["text"].split())
        assert result["articleBody"] == expected_body

    def test_localbusiness_address_subtype(self, mapper):
        case = next(c for c in FORCED_TYPE_CASES if c["schema_type"] == "LocalBusiness")
        result = mapper.map(case["text"], schema_type="LocalBusiness")
        assert result["address"]["@type"] == "PostalAddress"

    def test_jobposting_salary_subtype(self, mapper):
        case = next(c for c in FORCED_TYPE_CASES if c["schema_type"] == "JobPosting")
        result = mapper.map(case["text"], schema_type="JobPosting")
        assert result["baseSalary"]["@type"] == "MonetaryAmount"

    def test_jobposting_description_equals_cleaned_text(self, mapper):
        case = next(c for c in FORCED_TYPE_CASES if c["schema_type"] == "JobPosting")
        result = mapper.map(case["text"], schema_type="JobPosting")
        expected_desc = " ".join(case["text"].split())
        assert result["description"] == expected_desc

    def test_review_body_equals_cleaned_text(self, mapper):
        case = next(c for c in FORCED_TYPE_CASES if c["schema_type"] == "Review")
        result = mapper.map(case["text"], schema_type="Review")
        expected_body = " ".join(case["text"].split())
        assert result["reviewBody"] == expected_body


# ---------------------------------------------------------------------------
# 2. Auto-detection end-to-end snapshots
# ---------------------------------------------------------------------------

class TestAutoDetectSnapshots:
    """
    No schema_type is supplied; the mapper must infer the correct type and
    produce the exact expected output.
    """

    @pytest.mark.parametrize(
        "case", AUTO_DETECT_E2E_CASES, ids=[_id(c) for c in AUTO_DETECT_E2E_CASES]
    )
    def test_full_dict_matches(self, mapper, case):
        result = mapper.map(case["text"])       # no schema_type
        assert result == case["expected"], (
            f"\n[{case['notes']}]\n"
            f"EXPECTED:\n{json.dumps(case['expected'], indent=2)}\n\n"
            f"GOT:\n{json.dumps(result, indent=2)}"
        )

    def test_detected_types_cover_all_expected(self, mapper):
        """Every expected @type in the corpus is actually detected at least once."""
        detected = {mapper.map(c["text"])["@type"] for c in AUTO_DETECT_E2E_CASES}
        expected_types = {c["expected"]["@type"] for c in AUTO_DETECT_E2E_CASES}
        assert detected == expected_types


# ---------------------------------------------------------------------------
# 3. to_json() HTML-escape end-to-end snapshots
# ---------------------------------------------------------------------------

class TestToJsonEscapeSnapshots:
    """
    to_json() must produce exactly the pinned JSON string — every dangerous
    character unicode-escaped — and the output must be valid JSON.
    """

    @pytest.mark.parametrize(
        "case", TO_JSON_ESCAPE_CASES, ids=[_id(c) for c in TO_JSON_ESCAPE_CASES]
    )
    def test_exact_json_string(self, mapper, case):
        result = mapper.to_json(case["text"], schema_type=case["schema_type"])
        assert result == case["expected_json"], (
            f"\n[{case['notes']}]\n"
            f"EXPECTED:\n{case['expected_json']}\n\n"
            f"GOT:\n{result}"
        )

    @pytest.mark.parametrize(
        "case", TO_JSON_ESCAPE_CASES, ids=[_id(c) for c in TO_JSON_ESCAPE_CASES]
    )
    def test_output_is_valid_json(self, mapper, case):
        raw = mapper.to_json(case["text"], schema_type=case["schema_type"])
        parsed = json.loads(raw)
        assert isinstance(parsed, dict)
        assert parsed["@type"] == case["schema_type"]

    @pytest.mark.parametrize(
        "case", TO_JSON_ESCAPE_CASES, ids=[_id(c) for c in TO_JSON_ESCAPE_CASES]
    )
    def test_no_raw_dangerous_chars(self, mapper, case):
        raw = mapper.to_json(case["text"], schema_type=case["schema_type"])
        for char in ("<", ">", "&", "'"):
            assert char not in raw, (
                f"Dangerous char {char!r} found unescaped in to_json() output "
                f"(case: {case['notes']})"
            )

    def test_parsed_content_roundtrips_correctly(self, mapper):
        """
        Parsing the escaped JSON and reading string values recovers the
        original characters — i.e. the escape is transparent to consumers.
        """
        text = "Tom & Jerry 5 out of 5 stars. Don't miss <this> show."
        raw_json = mapper.to_json(text, schema_type="Review")
        parsed = json.loads(raw_json)
        body = parsed["reviewBody"]
        assert "&" in body
        assert "'" in body
        assert "<" in body
        assert ">" in body


# ---------------------------------------------------------------------------
# 4. Pipeline consistency — map() and to_json() agree
# ---------------------------------------------------------------------------

class TestPipelineConsistency:
    """
    Verify that map() and to_json() are always consistent with each other:
    json.loads(to_json(text)) should round-trip back to what map() returned
    (modulo the fact that to_json uses ensure_ascii=False then re-escapes,
    so string values with special chars differ in representation but not
    in parsed value).
    """

    @pytest.mark.parametrize("case", FORCED_TYPE_CASES, ids=[_id(c) for c in FORCED_TYPE_CASES])
    def test_to_json_parses_to_map_output(self, mapper, case):
        map_result  = mapper.map(case["text"], schema_type=case["schema_type"])
        json_result = json.loads(
            mapper.to_json(case["text"], schema_type=case["schema_type"])
        )
        assert map_result == json_result, (
            f"map() and json.loads(to_json()) disagree for {case['notes']!r}"
        )

    @pytest.mark.parametrize(
        "case", AUTO_DETECT_E2E_CASES, ids=[_id(c) for c in AUTO_DETECT_E2E_CASES]
    )
    def test_auto_detect_to_json_parses_to_map_output(self, mapper, case):
        map_result  = mapper.map(case["text"])
        json_result = json.loads(mapper.to_json(case["text"]))
        assert map_result == json_result

    def test_include_entities_false_omits_mentions(self, mapper):
        text = FORCED_TYPE_CASES[0]["text"]   # Person sample (has NER-like content)
        without = mapper.map(text, schema_type="Person", include_entities=False)
        assert "mentions" not in without

    def test_deterministic_across_calls(self, mapper):
        """The same input must produce the same output on repeated calls."""
        text = FORCED_TYPE_CASES[5]["text"]   # Recipe
        first  = mapper.map(text, schema_type="Recipe")
        second = mapper.map(text, schema_type="Recipe")
        assert first == second


# ---------------------------------------------------------------------------
# 5. Real-world multi-paragraph prose
# ---------------------------------------------------------------------------

class TestRealWorldProse:
    """
    Longer, more realistic blocks of text to ensure the mapper degrades
    gracefully (no crash, correct @type, no empty-string fields in output).
    """

    PROSE_CASES = [
        {
            "notes": "multi-sentence product description with embedded price",
            "schema_type": "Product",
            "text": (
                "Introducing the AeroSleep Pro — the most advanced smart mattress "
                "on the market. Designed by sleep scientists, it adapts to your body "
                "temperature throughout the night. Available now for $2,499.00. "
                "30-night free trial. Ships within 5 business days. "
                "Order today at https://aerosleep.com/pro"
            ),
        },
        {
            "notes": "detailed recipe paragraph with inline ingredient list",
            "schema_type": "Recipe",
            "text": (
                "Classic French Onion Soup. Serves 6.\n"
                "Ingredients:\n"
                "- 4 large yellow onions, thinly sliced\n"
                "- 3 tablespoons unsalted butter\n"
                "- 1 cup dry white wine\n"
                "- 4 cups beef broth\n"
                "- 1 baguette, sliced\n"
                "- 2 cups Gruyère cheese, grated\n"
                "Caramelise onions over low heat for 45 minutes. Add wine and broth. "
                "Simmer for 20 minutes. Ladle into oven-safe bowls, top with baguette "
                "and cheese, then broil for 3 minutes until bubbly."
            ),
        },
        {
            "notes": "press release about a corporate event",
            "schema_type": "Event",
            "text": (
                "FOR IMMEDIATE RELEASE. "
                "Acme Global Summit 2025 — the premier annual technology conference — "
                "will be held October 15, 2025 at the Moscone Center, San Francisco, CA. "
                "The summit brings together over 5,000 engineers, product leaders, and "
                "investors. Keynotes, workshops, and networking sessions are planned "
                "across three days. "
                "Early-bird tickets are available at https://acmeglobal.summit/2025. "
                "For press enquiries: press@acmeglobal.com."
            ),
        },
        {
            "notes": "job ad with long responsibilities section",
            "schema_type": "JobPosting",
            "text": (
                "Staff Machine Learning Engineer — FinCore Technologies. "
                "Position: Staff ML Engineer. "
                "We are hiring a Staff Machine Learning Engineer to join our "
                "fraud detection team in New York, NY. "
                "Salary: $220,000 per year plus equity. "
                "Qualifications: PhD or equivalent experience, 7+ years in ML, "
                "expertise in PyTorch or TensorFlow, experience with large-scale "
                "data pipelines. "
                "Responsibilities include designing model architectures, mentoring "
                "junior engineers, and collaborating with product and data engineering. "
                "Apply at https://fincore.io/careers/ml-staff"
            ),
        },
    ]

    @pytest.mark.parametrize("case", PROSE_CASES, ids=[_id(c) for c in PROSE_CASES])
    def test_no_crash(self, mapper, case):
        result = mapper.map(case["text"], schema_type=case["schema_type"])
        assert isinstance(result, dict)

    @pytest.mark.parametrize("case", PROSE_CASES, ids=[_id(c) for c in PROSE_CASES])
    def test_correct_type(self, mapper, case):
        result = mapper.map(case["text"], schema_type=case["schema_type"])
        assert result["@type"] == case["schema_type"]

    @pytest.mark.parametrize("case", PROSE_CASES, ids=[_id(c) for c in PROSE_CASES])
    def test_context_present(self, mapper, case):
        result = mapper.map(case["text"], schema_type=case["schema_type"])
        assert result["@context"] == "https://schema.org"

    @pytest.mark.parametrize("case", PROSE_CASES, ids=[_id(c) for c in PROSE_CASES])
    def test_no_empty_string_values(self, mapper, case):
        result = mapper.map(case["text"], schema_type=case["schema_type"])
        for key, value in result.items():
            assert value != "", f"Field {key!r} is an empty string"
            assert value != [], f"Field {key!r} is an empty list"

    @pytest.mark.parametrize("case", PROSE_CASES, ids=[_id(c) for c in PROSE_CASES])
    def test_to_json_is_valid_json(self, mapper, case):
        raw = mapper.to_json(case["text"], schema_type=case["schema_type"])
        parsed = json.loads(raw)
        assert parsed["@type"] == case["schema_type"]

    def test_product_prose_price_extracted(self, mapper):
        case = self.PROSE_CASES[0]
        result = mapper.map(case["text"], schema_type="Product")
        assert result["offers"]["price"] == "2499.00"
        assert result["offers"]["priceCurrency"] == "USD"

    def test_recipe_prose_six_ingredients(self, mapper):
        case = self.PROSE_CASES[1]
        result = mapper.map(case["text"], schema_type="Recipe")
        assert len(result["recipeIngredient"]) == 6

    def test_recipe_prose_name(self, mapper):
        case = self.PROSE_CASES[1]
        result = mapper.map(case["text"], schema_type="Recipe")
        assert result["name"] == "Classic French Onion Soup"

    def test_recipe_prose_yield(self, mapper):
        case = self.PROSE_CASES[1]
        result = mapper.map(case["text"], schema_type="Recipe")
        assert result["recipeYield"] == "6"

    def test_event_prose_start_date(self, mapper):
        case = self.PROSE_CASES[2]
        result = mapper.map(case["text"], schema_type="Event")
        assert result["startDate"] == "2025-10-15"

    def test_event_prose_url(self, mapper):
        case = self.PROSE_CASES[2]
        result = mapper.map(case["text"], schema_type="Event")
        assert result["url"] == "https://acmeglobal.summit/2025"

    def test_job_prose_salary(self, mapper):
        case = self.PROSE_CASES[3]
        result = mapper.map(case["text"], schema_type="JobPosting")
        assert result["baseSalary"]["value"] == "220000"
        assert result["baseSalary"]["currency"] == "USD"

    def test_job_prose_title(self, mapper):
        case = self.PROSE_CASES[3]
        result = mapper.map(case["text"], schema_type="JobPosting")
        assert result["title"] == "Staff ML Engineer"
