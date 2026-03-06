"""
text_to_schema.py
Maps English language text to schema.org structures (JSON-LD format).

Usage:
    from text_to_schema import TextToSchemaMapper
    mapper = TextToSchemaMapper()
    result = mapper.map("John Smith is a software engineer at Google in Mountain View, CA.")
    print(result)

Dependencies:
    pip install spacy
    python -m spacy download en_core_web_sm
"""

import re
import json
import logging
from datetime import datetime
from typing import Any

logger = logging.getLogger(__name__)

try:
    import spacy
    _SPACY_AVAILABLE = True
except ImportError:
    _SPACY_AVAILABLE = False


# ---------------------------------------------------------------------------
# Schema.org type registry
# ---------------------------------------------------------------------------

SCHEMA_BASE = "https://schema.org/"

# spaCy NER label -> schema.org @type
NER_TO_SCHEMA_TYPE: dict[str, str] = {
    "PERSON":   "Person",
    "ORG":      "Organization",
    "GPE":      "Place",          # geo-political entity
    "LOC":      "Place",
    "FAC":      "Place",          # facility
    "PRODUCT":  "Product",
    "EVENT":    "Event",
    "WORK_OF_ART": "CreativeWork",
    "LAW":      "Legislation",
    "MONEY":    "MonetaryAmount",
    "DATE":     None,             # handled separately
    "TIME":     None,
    "QUANTITY": None,
    "NORP":     "Audience",       # nationality / political / religious group
    "LANGUAGE": "Language",
}

# Keywords that signal a high-level document schema type
DOCUMENT_TYPE_SIGNALS: list[tuple[str, list[str]]] = [
    ("Recipe",         ["ingredient", "ingredients", "recipe", "cook", "bake", "serves", "tablespoon", "teaspoon", "cup", "preheat"]),
    ("Review",         ["review", "rating", "stars", "recommend", "pros", "cons", "verdict", "out of 5"]),
    ("Event",          ["event", "concert", "conference", "festival", "workshop", "webinar", "meetup", "tickets", "venue", "admission"]),
    ("JobPosting",     ["job", "position", "hiring", "salary", "apply", "resume", "qualifications", "responsibilities", "employer"]),
    ("Product",        ["product", "price", "$", "buy", "purchase", "order", "shipping", "in stock", "add to cart"]),
    ("LocalBusiness",  ["hours", "open", "closed", "address", "phone", "located", "visit us", "store", "restaurant", "shop"]),
    ("Article",        ["published", "author", "article", "wrote", "according to", "reported", "study", "research", "findings"]),
    ("FAQPage",        ["faq", "frequently asked", "question", "answer", "q:", "a:"]),
    ("Person",         ["born", "biography", "graduated", "career", "award", "is a", "was a"]),
    ("Organization",   ["founded", "headquarters", "employees", "ceo", "company", "corporation", "nonprofit", "university"]),
]

# Regex patterns for extracting specific values
_PATTERNS = {
    "url":      re.compile(r"https?://[^\s,\"'<>]+(?<![.,;!?:])", re.I),
    "email":    re.compile(r"[\w.+-]+@[\w-]+\.[a-z]{2,}", re.I),
    "phone":    re.compile(r"\(?\+?[\d][\d\s\-\(\)]{7,}\d"),
    "price":    re.compile(r"\$\s?\d[\d,]*(?:\.\d{2})?|\d[\d,]*(?:\.\d{2})?\s?(?:USD|EUR|GBP|dollars?)", re.I),
    "date":     re.compile(
        r"\b(?:\d{1,2}[\/\-]\d{1,2}[\/\-]\d{2,4}"
        r"|\w+ \d{1,2},?\s+\d{4}"
        r"|\d{4}[\/\-]\d{2}[\/\-]\d{2})\b",
        re.I,
    ),
    "rating":   re.compile(r"\b(\d(?:\.\d)?)\s*(?:out of|\/)\s*(\d)\b", re.I),
    "duration": re.compile(r"\b(\d+)\s*(hour|hr|minute|min|second|sec)s?\b", re.I),
    "zip":      re.compile(r"\b\d{5}(?:-\d{4})?\b"),
    "state":    re.compile(
        r"\b(AL|AK|AZ|AR|CA|CO|CT|DE|FL|GA|HI|ID|IL|IN|IA|KS|KY|LA|ME"
        r"|MD|MA|MI|MN|MS|MO|MT|NE|NV|NH|NJ|NM|NY|NC|ND|OH|OK|OR|PA|RI"
        r"|SC|SD|TN|TX|UT|VT|VA|WA|WV|WI|WY|DC)\b"
    ),
}

_INGREDIENT_LINE = re.compile(
    r"^[\-\*]?\s*\d[\d/.\s]*\s+\w.*$", re.MULTILINE
)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _clean(text: str) -> str:
    return " ".join(text.split())


def _first(pattern: re.Pattern, text: str) -> str | None:
    m = pattern.search(text)
    return m.group(0) if m else None


def _all(pattern: re.Pattern, text: str) -> list[str]:
    return pattern.findall(text)


def _isoify_date(raw: str) -> str:
    """Best-effort conversion to ISO-8601; returns raw string on failure."""
    for fmt in ("%m/%d/%Y", "%m-%d-%Y", "%B %d, %Y", "%B %d %Y",
                "%b %d, %Y", "%b %d %Y", "%Y-%m-%d", "%Y/%m/%d"):
        try:
            return datetime.strptime(raw.strip(), fmt).strftime("%Y-%m-%d")
        except ValueError:
            pass
    return raw.strip()


_MAX_DURATION_VALUE = 99_999  # sanity cap; ~11 years in hours

def _to_iso_duration(value: str, unit: str) -> str:
    """Convert plain duration string to ISO 8601 duration."""
    v = min(int(value), _MAX_DURATION_VALUE)
    u = unit.lower()
    if u.startswith("hour") or u.startswith("hr"):
        return f"PT{v}H"
    if u.startswith("min"):
        return f"PT{v}M"
    if u.startswith("sec"):
        return f"PT{v}S"
    return f"PT{v}M"


_CURRENCY_CODES = {
    "EUR": "EUR", "GBP": "GBP", "USD": "USD",
    "dollar": "USD", "dollars": "USD", "$": "USD",
}

def _detect_currency(price_str: str) -> str:
    """Infer ISO 4217 currency code from a raw price string."""
    for token, code in _CURRENCY_CODES.items():
        if token in price_str:
            return code
    return "USD"  # default


def _jsonld_wrap(schema_type: str, props: dict[str, Any]) -> dict[str, Any]:
    doc: dict[str, Any] = {
        "@context": "https://schema.org",
        "@type": schema_type,
    }
    doc.update({k: v for k, v in props.items() if v not in (None, [], {}, "")})
    return doc


# ---------------------------------------------------------------------------
# Document-level type detector
# ---------------------------------------------------------------------------

def _detect_document_type(text: str) -> str:
    lower = text.lower()
    scores: dict[str, int] = {}
    for schema_type, keywords in DOCUMENT_TYPE_SIGNALS:
        score = sum(1 for kw in keywords if kw in lower)
        if score:
            scores[schema_type] = score
    if not scores:
        return "Article"  # safe default
    return max(scores, key=lambda k: scores[k])


# ---------------------------------------------------------------------------
# Per-type extractors
# ---------------------------------------------------------------------------

class _Extractor:
    """Base class; subclasses override `extract`."""

    def extract(self, text: str, nlp_doc: Any) -> dict[str, Any]:
        raise NotImplementedError


class _PersonExtractor(_Extractor):
    def extract(self, text: str, nlp_doc: Any) -> dict[str, Any]:
        props: dict[str, Any] = {}
        if nlp_doc:
            persons = [ent.text for ent in nlp_doc.ents if ent.label_ == "PERSON"]
            orgs    = [ent.text for ent in nlp_doc.ents if ent.label_ == "ORG"]
            places  = [ent.text for ent in nlp_doc.ents if ent.label_ in ("GPE", "LOC")]
            if persons:
                props["name"] = persons[0]
            if orgs:
                props["worksFor"] = {"@type": "Organization", "name": orgs[0]}
            if places:
                props["homeLocation"] = {"@type": "Place", "name": places[0]}
        email = _first(_PATTERNS["email"], text)
        phone = _first(_PATTERNS["phone"], text)
        url   = _first(_PATTERNS["url"], text)
        if email: props["email"] = email
        if phone: props["telephone"] = phone
        if url:   props["url"] = url
        return props


class _OrganizationExtractor(_Extractor):
    def extract(self, text: str, nlp_doc: Any) -> dict[str, Any]:
        props: dict[str, Any] = {}
        if nlp_doc:
            orgs   = [ent.text for ent in nlp_doc.ents if ent.label_ == "ORG"]
            places = [ent.text for ent in nlp_doc.ents if ent.label_ in ("GPE", "LOC", "FAC")]
            persons = [ent.text for ent in nlp_doc.ents if ent.label_ == "PERSON"]
            if orgs:
                props["name"] = orgs[0]
            if places:
                props["location"] = {"@type": "Place", "name": places[0]}
            if persons:
                props["employee"] = [{"@type": "Person", "name": p} for p in persons]
        email = _first(_PATTERNS["email"], text)
        phone = _first(_PATTERNS["phone"], text)
        url   = _first(_PATTERNS["url"], text)
        if email: props["email"] = email
        if phone: props["telephone"] = phone
        if url:   props["url"] = url
        return props


class _EventExtractor(_Extractor):
    def extract(self, text: str, nlp_doc: Any) -> dict[str, Any]:
        props: dict[str, Any] = {}
        if nlp_doc:
            events  = [ent.text for ent in nlp_doc.ents if ent.label_ == "EVENT"]
            places  = [ent.text for ent in nlp_doc.ents if ent.label_ in ("GPE", "LOC", "FAC")]
            dates   = [ent.text for ent in nlp_doc.ents if ent.label_ in ("DATE", "TIME")]
            orgs    = [ent.text for ent in nlp_doc.ents if ent.label_ == "ORG"]
            if events:  props["name"] = events[0]
            if places:  props["location"] = {"@type": "Place", "name": places[0]}
            if dates:   props["startDate"] = _isoify_date(dates[0])
            if len(dates) > 1: props["endDate"] = _isoify_date(dates[1])
            if orgs:    props["organizer"] = {"@type": "Organization", "name": orgs[0]}
        # Regex-based date fallback when spaCy is unavailable
        if "startDate" not in props:
            date_matches = _PATTERNS["date"].findall(text)
            if date_matches:
                props["startDate"] = _isoify_date(date_matches[0])
            if len(date_matches) > 1:
                props["endDate"] = _isoify_date(date_matches[1])
        url = _first(_PATTERNS["url"], text)
        if url: props["url"] = url
        return props


class _ProductExtractor(_Extractor):
    def extract(self, text: str, nlp_doc: Any) -> dict[str, Any]:
        props: dict[str, Any] = {}
        if nlp_doc:
            products = [ent.text for ent in nlp_doc.ents if ent.label_ == "PRODUCT"]
            orgs     = [ent.text for ent in nlp_doc.ents if ent.label_ == "ORG"]
            if products: props["name"] = products[0]
            if orgs:     props["brand"] = {"@type": "Brand", "name": orgs[0]}
        price_raw = _first(_PATTERNS["price"], text)
        if price_raw:
            digits = re.sub(r"[^\d.]", "", price_raw)
            currency = _detect_currency(price_raw)
            props["offers"] = {
                "@type": "Offer",
                "price": digits,
                "priceCurrency": currency,
            }
        url = _first(_PATTERNS["url"], text)
        if url: props["url"] = url
        return props


class _ReviewExtractor(_Extractor):
    def extract(self, text: str, nlp_doc: Any) -> dict[str, Any]:
        props: dict[str, Any] = {}
        rating_m = _PATTERNS["rating"].search(text)
        if rating_m:
            props["reviewRating"] = {
                "@type": "Rating",
                "ratingValue": rating_m.group(1),
                "bestRating":  rating_m.group(2),
            }
        if nlp_doc:
            persons  = [ent.text for ent in nlp_doc.ents if ent.label_ == "PERSON"]
            products = [ent.text for ent in nlp_doc.ents if ent.label_ == "PRODUCT"]
            if persons:  props["author"] = {"@type": "Person", "name": persons[0]}
            if products: props["itemReviewed"] = {"@type": "Product", "name": products[0]}
        props["reviewBody"] = _clean(text)
        return props


class _RecipeExtractor(_Extractor):
    def extract(self, text: str, nlp_doc: Any) -> dict[str, Any]:
        props: dict[str, Any] = {}
        # Try to extract a name from the first sentence
        first_sent = text.split(".")[0].strip()
        props["name"] = first_sent if len(first_sent) < 80 else "Recipe"

        # Ingredients: lines that start with a quantity
        ingredients = _INGREDIENT_LINE.findall(text)
        if ingredients:
            props["recipeIngredient"] = [i.strip().lstrip("-* ") for i in ingredients]

        # Duration
        dur_m = _PATTERNS["duration"].search(text)
        if dur_m:
            props["totalTime"] = _to_iso_duration(dur_m.group(1), dur_m.group(2))

        # Yield / servings
        serves_m = re.search(r"serves?\s+(\d+)", text, re.I)
        if serves_m:
            props["recipeYield"] = serves_m.group(1)

        return props


class _ArticleExtractor(_Extractor):
    def extract(self, text: str, nlp_doc: Any) -> dict[str, Any]:
        props: dict[str, Any] = {}
        # Headline: first sentence, capped at 110 chars
        sentences = re.split(r"(?<=[.!?])\s+", text.strip())
        props["headline"] = sentences[0][:110] if sentences else ""
        props["articleBody"] = _clean(text)

        if nlp_doc:
            persons = [ent.text for ent in nlp_doc.ents if ent.label_ == "PERSON"]
            dates   = [ent.text for ent in nlp_doc.ents if ent.label_ == "DATE"]
            orgs    = [ent.text for ent in nlp_doc.ents if ent.label_ == "ORG"]
            if persons: props["author"] = {"@type": "Person", "name": persons[0]}
            if dates:   props["datePublished"] = _isoify_date(dates[0])
            if orgs:    props["publisher"] = {"@type": "Organization", "name": orgs[0]}

        url = _first(_PATTERNS["url"], text)
        if url: props["url"] = url
        return props


class _LocalBusinessExtractor(_Extractor):
    def extract(self, text: str, nlp_doc: Any) -> dict[str, Any]:
        props: dict[str, Any] = {}
        if nlp_doc:
            orgs   = [ent.text for ent in nlp_doc.ents if ent.label_ == "ORG"]
            places = [ent.text for ent in nlp_doc.ents if ent.label_ in ("GPE", "LOC", "FAC")]
            if orgs:   props["name"] = orgs[0]
            if places: props["address"] = {"@type": "PostalAddress", "addressLocality": places[0]}

        zip_code = _first(_PATTERNS["zip"], text)
        state    = _first(_PATTERNS["state"], text)
        if zip_code or state:
            addr = props.setdefault("address", {"@type": "PostalAddress"})
            if zip_code: addr["postalCode"] = zip_code
            if state:    addr["addressRegion"] = state

        phone = _first(_PATTERNS["phone"], text)
        url   = _first(_PATTERNS["url"], text)
        email = _first(_PATTERNS["email"], text)
        if phone: props["telephone"] = phone
        if url:   props["url"] = url
        if email: props["email"] = email

        # Opening hours hint
        hours_m = re.search(
            r"\b(\d{1,2}(?::\d{2})?\s*(?:am|pm))\s*[-–to]+\s*(\d{1,2}(?::\d{2})?\s*(?:am|pm))\b",
            text, re.I
        )
        if hours_m:
            props["openingHours"] = f"{hours_m.group(1)} - {hours_m.group(2)}"

        return props


class _FAQExtractor(_Extractor):
    # Match "Q:" or "Question:" at a word boundary (case-insensitive for the
    # keyword, but NOT using re.I on the whole pattern to avoid matching
    # mid-word letters like the 'a' in "What").
    _QA = re.compile(
        r"(?:^|\n|(?<=\s))(?:Q\s*[:.]|Question\s*[:.])[ \t]*(.*?)"
        r"(?:^|\n|(?<=\s))(?:A\s*[:.]|Answer\s*[:.])[ \t]*(.*?)"
        r"(?=(?:^|\n|(?<=\s))(?:Q\s*[:.]|Question\s*[:.])|\Z)",
        re.S,
    )

    def extract(self, text: str, nlp_doc: Any) -> dict[str, Any]:
        pairs = self._QA.findall(text)
        if not pairs:
            # Fallback: split on "?" boundaries
            chunks = re.split(r"(?<=\?)\s+", text)
            pairs = []
            for i in range(0, len(chunks) - 1, 2):
                pairs.append((chunks[i], chunks[i + 1]))

        entries = [
            {
                "@type": "Question",
                "name": _clean(q),
                "acceptedAnswer": {"@type": "Answer", "text": _clean(a)},
            }
            for q, a in pairs if q.strip() and a.strip()
        ]
        return {"mainEntity": entries} if entries else {}


class _JobPostingExtractor(_Extractor):
    def extract(self, text: str, nlp_doc: Any) -> dict[str, Any]:
        props: dict[str, Any] = {}
        if nlp_doc:
            orgs   = [ent.text for ent in nlp_doc.ents if ent.label_ == "ORG"]
            places = [ent.text for ent in nlp_doc.ents if ent.label_ in ("GPE", "LOC")]
            if orgs:   props["hiringOrganization"] = {"@type": "Organization", "name": orgs[0]}
            if places: props["jobLocation"] = {"@type": "Place", "name": places[0]}

        salary_m = _PATTERNS["price"].search(text)
        if salary_m:
            props["baseSalary"] = {
                "@type": "MonetaryAmount",
                "value": re.sub(r"[^\d.]", "", salary_m.group(0)),
                "currency": _detect_currency(salary_m.group(0)),
            }

        # Job title: heuristic - first noun phrase after "position" or "job title"
        title_m = re.search(r"(?:position|role|title|job)\s*[:.]?\s*([A-Z][^\n.]{2,50})", text, re.I)
        if title_m:
            props["title"] = title_m.group(1).strip()

        props["description"] = _clean(text)
        return props


# Map schema type name -> extractor instance
_EXTRACTORS: dict[str, _Extractor] = {
    "Person":        _PersonExtractor(),
    "Organization":  _OrganizationExtractor(),
    "Event":         _EventExtractor(),
    "Product":       _ProductExtractor(),
    "Review":        _ReviewExtractor(),
    "Recipe":        _RecipeExtractor(),
    "Article":       _ArticleExtractor(),
    "LocalBusiness": _LocalBusinessExtractor(),
    "FAQPage":       _FAQExtractor(),
    "JobPosting":    _JobPostingExtractor(),
}


# ---------------------------------------------------------------------------
# Entity-level extraction (secondary objects inside the main document)
# ---------------------------------------------------------------------------

def _extract_entity_mentions(nlp_doc: Any) -> list[dict[str, Any]]:
    """Return a list of schema.org objects for named entities in the doc."""
    seen: set[str] = set()
    entities = []
    for ent in nlp_doc.ents:
        schema_type = NER_TO_SCHEMA_TYPE.get(ent.label_)
        if not schema_type or ent.text in seen:
            continue
        seen.add(ent.text)
        entities.append({"@type": schema_type, "name": ent.text})
    return entities


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

class TextToSchemaMapper:
    """
    Maps plain English text to schema.org JSON-LD structures.

    Parameters
    ----------
    spacy_model : str
        Name of the spaCy model to load.  Falls back to rule-based heuristics
        if spaCy is not installed or the model is unavailable.
    """

    #: Hard ceiling on input length. Override at construction time if needed.
    #: Prevents resource exhaustion from arbitrarily large strings.
    MAX_INPUT_CHARS_DEFAULT = 100_000  # ~20,000 words

    def __init__(
        self,
        spacy_model: str = "en_core_web_sm",
        max_input_chars: int = MAX_INPUT_CHARS_DEFAULT,
    ):
        if max_input_chars < 1:
            raise ValueError("max_input_chars must be a positive integer")
        self.max_input_chars = max_input_chars
        self._nlp = None
        if _SPACY_AVAILABLE:
            try:
                import spacy
                self._nlp = spacy.load(spacy_model)
            except OSError:
                logger.warning(
                    "spaCy model %r not found; running in heuristics-only mode. "
                    "Install with: python -m spacy download %s",
                    spacy_model, spacy_model,
                )

    # ------------------------------------------------------------------
    # Primary interface
    # ------------------------------------------------------------------

    def map(
        self,
        text: str,
        *,
        schema_type: str | None = None,
        include_entities: bool = True,
    ) -> dict[str, Any]:
        """
        Analyse *text* and return a schema.org JSON-LD dict.

        Parameters
        ----------
        text : str
            The English language input text.
        schema_type : str | None
            Force a specific schema.org type (e.g. ``"Recipe"``).
            If ``None`` the type is inferred automatically.
        include_entities : bool
            When ``True``, attach a ``mentions`` array of secondary
            named-entity schema objects to the output.

        Returns
        -------
        dict
            JSON-LD compatible dict with ``@context`` and ``@type``.
        """
        text = text.strip()
        if not text:
            return {"@context": "https://schema.org", "@type": "Thing"}

        # Validate caller-supplied type against the known whitelist to prevent
        # arbitrary content being injected into the @type field.
        if schema_type is not None and schema_type not in _EXTRACTORS:
            raise ValueError(
                f"Unknown schema_type {schema_type!r}. "
                f"Allowed values: {sorted(_EXTRACTORS)}"
            )

        if len(text) > self.max_input_chars:
            raise ValueError(
                f"Input exceeds max_input_chars limit ({self.max_input_chars}). "
                "Truncate before calling map()."
            )

        nlp_doc = self._nlp(text) if self._nlp else None

        detected_type = schema_type or _detect_document_type(text)
        extractor = _EXTRACTORS.get(detected_type, _ArticleExtractor())
        props = extractor.extract(text, nlp_doc)

        result = _jsonld_wrap(detected_type, props)

        if include_entities and nlp_doc:
            mentions = _extract_entity_mentions(nlp_doc)
            if mentions:
                result["mentions"] = mentions

        return result

    def map_multiple(self, text: str) -> list[dict[str, Any]]:
        """
        Run *all* schema type detectors against *text* and return the
        results sorted by confidence (highest-scoring first).

        Useful for text that contains information relevant to several types.
        """
        text = text.strip()
        if not text:
            return []

        if len(text) > self.max_input_chars:
            raise ValueError(
                f"Input exceeds max_input_chars limit ({self.max_input_chars}). "
                "Truncate before calling map_multiple()."
            )

        nlp_doc = self._nlp(text) if self._nlp else None
        lower = text.lower()
        results = []

        for schema_type, keywords in DOCUMENT_TYPE_SIGNALS:
            score = sum(1 for kw in keywords if kw in lower)
            if score == 0:
                continue
            extractor = _EXTRACTORS.get(schema_type, _ArticleExtractor())
            props = extractor.extract(text, nlp_doc)
            entry = _jsonld_wrap(schema_type, props)
            entry["_score"] = score          # internal confidence hint
            results.append(entry)

        results.sort(key=lambda x: x.pop("_score", 0), reverse=True)
        return results

    def to_json(self, text: str, **kwargs) -> str:
        """Return the JSON-LD output as a formatted JSON string.

        The output is safe for embedding inside an HTML
        ``<script type="application/ld+json">`` block: the characters
        ``<``, ``>``, ``&``, and ``'`` are unicode-escaped so that a
        string like ``</script>`` cannot break out of the enclosing tag.
        """
        raw = json.dumps(self.map(text, **kwargs), indent=2, ensure_ascii=False)
        # Escape characters that are dangerous inside HTML script blocks.
        # This mirrors what Django's json_script filter does.
        return (
            raw
            .replace("&", r"\u0026")
            .replace("<", r"\u003c")
            .replace(">", r"\u003e")
            .replace("'", r"\u0027")
        )


# ---------------------------------------------------------------------------
# Convenience function
# ---------------------------------------------------------------------------

_default_mapper: TextToSchemaMapper | None = None


def map_text(text: str, **kwargs) -> dict[str, Any]:
    """Module-level convenience wrapper around :class:`TextToSchemaMapper`.

    Re-uses a shared mapper instance so the spaCy model is loaded only once.
    """
    global _default_mapper
    if _default_mapper is None:
        _default_mapper = TextToSchemaMapper()
    return _default_mapper.map(text, **kwargs)


# ---------------------------------------------------------------------------
# CLI / demo
# ---------------------------------------------------------------------------

_DEMO_TEXTS = [
    (
        "Person",
        "Dr. Jane Smith is a machine learning researcher at DeepMind in London. "
        "She graduated from MIT in 2015 and won the Turing Award in 2023. "
        "Contact her at jane.smith@deepmind.com or visit https://janesmith.ai.",
    ),
    (
        "Recipe",
        "Classic Chocolate Chip Cookies. Serves 24.\n"
        "Ingredients:\n"
        "- 2 1/4 cups all-purpose flour\n"
        "- 1 teaspoon baking soda\n"
        "- 1 cup (2 sticks) butter, softened\n"
        "- 3/4 cup granulated sugar\n"
        "- 2 large eggs\n"
        "- 2 cups chocolate chips\n"
        "Preheat oven to 375°F. Mix dry ingredients. Bake for 9-11 minutes.",
    ),
    (
        "Event",
        "PyCon US 2025 will be held at the David L. Lawrence Convention Center "
        "in Pittsburgh, PA from May 14, 2025 to May 22, 2025. "
        "Organized by the Python Software Foundation. Tickets at https://pycon.org.",
    ),
    (
        "Review",
        "I gave this product 4.5 out of 5 stars. The build quality is excellent "
        "and shipping was fast. The only downside is the price. "
        "- Sarah Johnson",
    ),
    (
        "LocalBusiness",
        "Mario's Pizzeria is open Monday-Friday 11am - 10pm and Saturday 12pm - 11pm. "
        "Located at 742 Evergreen Terrace, Springfield, IL 62701. "
        "Call us at (555) 742-1234 or visit https://mariospizzeria.com.",
    ),
    (
        "FAQPage",
        "Q: What is schema.org? A: Schema.org is a collaborative vocabulary for "
        "structured data on the internet. "
        "Q: How do I use JSON-LD? A: Embed a <script type='application/ld+json'> "
        "block in your HTML page.",
    ),
]


if __name__ == "__main__":
    mapper = TextToSchemaMapper()
    for label, text in _DEMO_TEXTS:
        print(f"\n{'='*60}")
        print(f"[{label}] Input:")
        print(text[:120] + ("..." if len(text) > 120 else ""))
        print(f"\n[{label}] Schema.org JSON-LD:")
        print(mapper.to_json(text, schema_type=label if label != "Auto" else None))
