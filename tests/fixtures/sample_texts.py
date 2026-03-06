"""
tests/fixtures/sample_texts.py
Comprehensive corpus of input texts and expected schema.org output fields,
used across the test suite.

Each entry is a dict with:
  text         - raw English input
  schema_type  - expected (or forced) @type value
  must_contain - {field_path: expected_value} assertions (dot-notation path)
  must_not_contain - list of top-level keys that must be absent
  notes        - human-readable description of what is being exercised
"""

# ---------------------------------------------------------------------------
# Helper to navigate nested dicts with dot-notation paths
# e.g. "offers.priceCurrency" -> result["offers"]["priceCurrency"]
# ---------------------------------------------------------------------------

def get_path(d: dict, path: str):
    keys = path.split(".")
    cur = d
    for k in keys:
        if not isinstance(cur, dict):
            return None
        cur = cur.get(k)
    return cur


# ---------------------------------------------------------------------------
# PERSON
# ---------------------------------------------------------------------------

PERSON_CASES = [
    {
        "notes": "full person with org, place, email, phone, url",
        "text": (
            "Dr. Jane Smith is a machine learning researcher at DeepMind "
            "in London. She won the Turing Award in 2023. "
            "Contact her at jane.smith@deepmind.com or +44 20 7946 0123. "
            "More info at https://janesmith.ai."
        ),
        "schema_type": "Person",
        "must_contain": {
            "@type": "Person",
            "@context": "https://schema.org",
            "email": "jane.smith@deepmind.com",
            "url": "https://janesmith.ai",  # trailing '.' stripped by URL pattern
        },
    },
    {
        "notes": "minimal person — name only",
        "text": "Alice Johnson is a nurse who was born in 1990.",
        "schema_type": "Person",
        "must_contain": {"@type": "Person"},
    },
    {
        "notes": "person with phone number in US format",
        "text": (
            "Bob Williams works at Acme Corp. "
            "Reach him at (555) 867-5309."
        ),
        "schema_type": "Person",
        "must_contain": {"telephone": "(555) 867-5309"},
    },
    {
        "notes": "person — no contact details present",
        "text": "Marie Curie was a physicist and chemist who pioneered research on radioactivity.",
        "schema_type": "Person",
        "must_contain": {"@type": "Person"},
        "must_not_contain": ["email", "telephone", "url"],
    },
]

# ---------------------------------------------------------------------------
# ORGANIZATION
# ---------------------------------------------------------------------------

ORGANIZATION_CASES = [
    {
        "notes": "org with location, email, url",
        "text": (
            "Acme Corporation was founded in 1985 and is headquartered in "
            "San Francisco, CA. Contact us at hello@acme.com or visit "
            "https://acme.com. We have 500 employees."
        ),
        "schema_type": "Organization",
        "must_contain": {
            "@type": "Organization",
            "email": "hello@acme.com",
            "url": "https://acme.com",
        },
    },
    {
        "notes": "nonprofit organization",
        "text": (
            "The Red Cross is a nonprofit humanitarian organization "
            "headquartered in Geneva, Switzerland."
        ),
        "schema_type": "Organization",
        "must_contain": {"@type": "Organization"},
    },
    {
        "notes": "university",
        "text": (
            "MIT (Massachusetts Institute of Technology) is a private "
            "research university in Cambridge, MA. "
            "Admissions: admissions@mit.edu."
        ),
        "schema_type": "Organization",
        "must_contain": {"@type": "Organization", "email": "admissions@mit.edu"},
    },
]

# ---------------------------------------------------------------------------
# EVENT
# ---------------------------------------------------------------------------

EVENT_CASES = [
    {
        "notes": "conference with dates, location, url",
        "text": (
            "PyCon US 2025 will be held at the David L. Lawrence Convention "
            "Center in Pittsburgh, PA from May 14, 2025 to May 22, 2025. "
            "Organized by the Python Software Foundation. "
            "Tickets at https://us.pycon.org."
        ),
        "schema_type": "Event",
        "must_contain": {
            "@type": "Event",
            "startDate": "2025-05-14",
            "url": "https://us.pycon.org",
        },
    },
    {
        "notes": "music festival",
        "text": (
            "Glastonbury Festival 2025 will be held at Worthy Farm, Pilton "
            "in Somerset, England. Gates open June 25, 2025. "
            "Tickets sold out within hours."
        ),
        "schema_type": "Event",
        "must_contain": {"@type": "Event"},
    },
    {
        "notes": "webinar with no explicit date",
        "text": (
            "Join us for a free webinar on Python best practices. "
            "Register at https://example.com/webinar."
        ),
        "schema_type": "Event",
        "must_contain": {"@type": "Event", "url": "https://example.com/webinar"},
    },
]

# ---------------------------------------------------------------------------
# PRODUCT
# ---------------------------------------------------------------------------

PRODUCT_CASES = [
    {
        "notes": "product with USD price",
        "text": (
            "The UltraBook Pro 15 is our flagship laptop, now available for "
            "$1,299.99. Ships free within the US. Order at https://shop.example.com."
        ),
        "schema_type": "Product",
        "must_contain": {
            "@type": "Product",
            "offers.@type": "Offer",
            "offers.price": "1299.99",
            "offers.priceCurrency": "USD",
        },
    },
    {
        "notes": "product with EUR price",
        "text": (
            "The SmartWatch X is priced at 249.99 EUR. "
            "Order online at https://watches.example.eu."
        ),
        "schema_type": "Product",
        "must_contain": {
            "offers.priceCurrency": "EUR",
            "offers.price": "249.99",
        },
    },
    {
        "notes": "product with GBP price",
        "text": "Buy the Kindle Paperwhite for 129.99 GBP at https://amazon.co.uk.",
        "schema_type": "Product",
        "must_contain": {"offers.priceCurrency": "GBP"},
    },
    {
        "notes": "product — no price present",
        "text": "The AeroPress coffee maker is a compact, lightweight brewing device.",
        "schema_type": "Product",
        "must_contain": {"@type": "Product"},
        "must_not_contain": ["offers"],
    },
]

# ---------------------------------------------------------------------------
# REVIEW
# ---------------------------------------------------------------------------

REVIEW_CASES = [
    {
        "notes": "review with numeric rating",
        "text": (
            "I gave this product 4.5 out of 5 stars. The build quality is "
            "excellent and shipping was fast. Highly recommend. "
            "- Sarah Johnson"
        ),
        "schema_type": "Review",
        "must_contain": {
            "@type": "Review",
            "reviewRating.@type": "Rating",
            "reviewRating.ratingValue": "4.5",
            "reviewRating.bestRating": "5",
        },
    },
    {
        "notes": "review with slash-style rating (3/5)",
        "text": "Only 3/5 stars from me. The product arrived damaged. Very disappointed.",
        "schema_type": "Review",
        "must_contain": {
            "reviewRating.ratingValue": "3",
            "reviewRating.bestRating": "5",
        },
    },
    {
        "notes": "review with no rating — body still captured",
        "text": (
            "I absolutely love this blender. It handles ice perfectly and "
            "is easy to clean. Would buy again."
        ),
        "schema_type": "Review",
        "must_contain": {"@type": "Review", "reviewBody": "I absolutely love this blender."},
        "must_not_contain": ["reviewRating"],
    },
]

# ---------------------------------------------------------------------------
# RECIPE
# ---------------------------------------------------------------------------

RECIPE_CASES = [
    {
        "notes": "full recipe with ingredients, duration, yield",
        "text": (
            "Classic Chocolate Chip Cookies. Serves 24.\n"
            "Ingredients:\n"
            "- 2 1/4 cups all-purpose flour\n"
            "- 1 teaspoon baking soda\n"
            "- 1 cup butter, softened\n"
            "- 3/4 cup granulated sugar\n"
            "- 2 large eggs\n"
            "- 2 cups chocolate chips\n"
            "Preheat oven to 375°F. Mix dry ingredients. Bake for 11 minutes."
        ),
        "schema_type": "Recipe",
        "must_contain": {
            "@type": "Recipe",
            "name": "Classic Chocolate Chip Cookies",
            "recipeYield": "24",
            "totalTime": "PT11M",
        },
    },
    {
        "notes": "recipe with hours duration",
        "text": (
            "Slow-Cooked Beef Stew. Serves 6.\n"
            "- 2 pounds beef chuck\n"
            "- 4 medium potatoes\n"
            "- 3 carrots\n"
            "Cook on low heat for 8 hours."
        ),
        "schema_type": "Recipe",
        "must_contain": {"totalTime": "PT8H", "recipeYield": "6"},
    },
    {
        "notes": "recipe with no duration or yield",
        "text": (
            "Simple Tomato Sauce. Recipe:\n"
            "- 2 cans crushed tomatoes\n"
            "- 3 cloves garlic\n"
            "- 1 tablespoon olive oil\n"
            "Simmer until thickened."
        ),
        "schema_type": "Recipe",
        "must_contain": {"@type": "Recipe"},
        "must_not_contain": ["totalTime", "recipeYield"],
    },
]

# ---------------------------------------------------------------------------
# ARTICLE
# ---------------------------------------------------------------------------

ARTICLE_CASES = [
    {
        "notes": "news article with author and publisher",
        "text": (
            "Scientists discover new exoplanet in habitable zone. "
            "Written by Dr. Emily Chen. Published by Nature on March 1, 2025. "
            "The research team at NASA announced the findings yesterday, "
            "stating this is the most Earth-like planet found to date."
        ),
        "schema_type": "Article",
        "must_contain": {
            "@type": "Article",
            "articleBody": "Scientists discover new exoplanet in habitable zone.",
        },
    },
    {
        "notes": "article headline truncated at 110 chars",
        "text": "A" * 200 + ". This is more content.",
        "schema_type": "Article",
        "must_contain": {"@type": "Article"},
    },
    {
        "notes": "blog post with URL",
        "text": (
            "10 tips for better Python code. According to recent research, "
            "clean code reduces bugs by 40%. Read more at https://blog.example.com/python-tips."
        ),
        "schema_type": "Article",
        "must_contain": {
            "@type": "Article",
            "url": "https://blog.example.com/python-tips",
        },
    },
]

# ---------------------------------------------------------------------------
# LOCAL BUSINESS
# ---------------------------------------------------------------------------

LOCAL_BUSINESS_CASES = [
    {
        "notes": "pizzeria with full contact details",
        "text": (
            "Mario's Pizzeria is open Monday–Friday 11am - 10pm and "
            "Saturday 12pm - 11pm. Located at 742 Evergreen Terrace, "
            "Springfield, IL 62701. Call us at (555) 742-1234 or visit "
            "https://mariospizzeria.com."
        ),
        "schema_type": "LocalBusiness",
        "must_contain": {
            "@type": "LocalBusiness",
            "telephone": "(555) 742-1234",
            "address.@type": "PostalAddress",
            "address.postalCode": "62701",
            "address.addressRegion": "IL",
            "url": "https://mariospizzeria.com",
        },
    },
    {
        "notes": "retail store — opening hours extracted",
        "text": (
            "TechZone is a consumer electronics store open 9am - 9pm daily. "
            "Visit us at 100 Main St, Austin, TX 78701."
        ),
        "schema_type": "LocalBusiness",
        "must_contain": {
            "@type": "LocalBusiness",
            "openingHours": "9am - 9pm",
            "address.postalCode": "78701",
        },
    },
    {
        "notes": "business with email contact",
        "text": (
            "Sunrise Bakery — open 7am - 3pm. "
            "Address: 55 Park Ave, Boston, MA 02134. "
            "Email: hello@sunrisebakery.com."
        ),
        "schema_type": "LocalBusiness",
        "must_contain": {
            "email": "hello@sunrisebakery.com",
            "address.postalCode": "02134",
        },
    },
]

# ---------------------------------------------------------------------------
# FAQ PAGE
# ---------------------------------------------------------------------------

FAQ_CASES = [
    {
        "notes": "two Q&A pairs with Q:/A: prefix",
        "text": (
            "Q: What is schema.org? "
            "A: Schema.org is a collaborative vocabulary for structured data. "
            "Q: How do I use JSON-LD? "
            "A: Add a script tag with type application/ld+json to your HTML."
        ),
        "schema_type": "FAQPage",
        "must_contain": {"@type": "FAQPage"},
    },
    {
        "notes": "FAQ with Question:/Answer: prefix",
        "text": (
            "Question: What payment methods do you accept? "
            "Answer: We accept Visa, MasterCard, and PayPal. "
            "Question: Do you ship internationally? "
            "Answer: Yes, we ship to over 50 countries."
        ),
        "schema_type": "FAQPage",
        "must_contain": {"@type": "FAQPage"},
    },
    {
        "notes": "FAQ — mainEntity list is non-empty",
        "text": (
            "Q: Is the software free? "
            "A: Yes, the basic plan is free forever."
        ),
        "schema_type": "FAQPage",
        "must_contain": {"@type": "FAQPage"},
    },
]

# ---------------------------------------------------------------------------
# JOB POSTING
# ---------------------------------------------------------------------------

JOB_POSTING_CASES = [
    {
        "notes": "job posting with title, location, salary (USD)",
        "text": (
            "We are hiring a Senior Python Engineer at Acme Corp in "
            "San Francisco, CA. Position: Senior Python Engineer. "
            "Salary: $150,000 per year. Apply at https://jobs.acme.com. "
            "Qualifications: 5+ years Python experience. "
            "Responsibilities include designing scalable microservices."
        ),
        "schema_type": "JobPosting",
        "must_contain": {
            "@type": "JobPosting",
            "baseSalary.@type": "MonetaryAmount",
            "baseSalary.currency": "USD",
        },
    },
    {
        "notes": "job posting with EUR salary",
        "text": (
            "Employer: BerlinTech GmbH. We are hiring a Data Scientist. "
            "Job title: Senior Data Scientist. Location: Berlin, Germany. "
            "Salary: 90000 EUR per annum. Send your resume to jobs@berlintech.de."
        ),
        "schema_type": "JobPosting",
        "must_contain": {
            "@type": "JobPosting",
            "baseSalary.currency": "EUR",
        },
    },
    {
        "notes": "job posting — description always populated",
        "text": (
            "Now hiring a Marketing Manager. Apply with your resume. "
            "Qualifications: 3+ years in digital marketing."
        ),
        "schema_type": "JobPosting",
        "must_contain": {"@type": "JobPosting", "description": "Now hiring a Marketing Manager."},
    },
]

# ---------------------------------------------------------------------------
# AUTO-DETECTION cases (no forced schema_type)
# ---------------------------------------------------------------------------

AUTO_DETECT_CASES = [
    {
        "notes": "auto-detect Recipe",
        "text": (
            "Banana Bread. Serves 8. Ingredients:\n"
            "- 3 ripe bananas\n- 1 cup flour\n- 2 tablespoons sugar\n"
            "Bake for 60 minutes at 350°F."
        ),
        "expected_type": "Recipe",
    },
    {
        "notes": "auto-detect Review",
        "text": "This headset deserves 5 out of 5 stars. Sound quality is fantastic.",
        "expected_type": "Review",
    },
    {
        "notes": "auto-detect Event",
        "text": (
            "Annual Tech Conference — May 10, 2025 at the Grand Hyatt, "
            "New York. Tickets available now. Admission is $299."
        ),
        "expected_type": "Event",
    },
    {
        "notes": "auto-detect LocalBusiness",
        "text": (
            "Corner Coffee Roasters is open 7am - 6pm daily. "
            "Find us at 88 Elm Street, Portland, OR 97201."
        ),
        "expected_type": "LocalBusiness",
    },
    {
        "notes": "auto-detect JobPosting",
        "text": (
            "We are hiring a frontend developer. Salary: $90,000. "
            "Qualifications: React experience required. Send your resume."
        ),
        "expected_type": "JobPosting",
    },
    {
        "notes": "unknown text falls back to Article",
        "text": "The quick brown fox jumped over the lazy dog.",
        "expected_type": "Article",
    },
]

# ---------------------------------------------------------------------------
# SECURITY / EDGE CASES
# ---------------------------------------------------------------------------

SECURITY_CASES = [
    {
        "notes": "XSS payload in text — to_json() must escape it",
        "text": (
            "Q: What is XSS? "
            "A: It's when </script><script>alert(1)</script> runs in the browser."
        ),
        "schema_type": "FAQPage",
        "xss_payload": "</script>",
    },
    {
        "notes": "XSS in article body",
        "text": "Breaking news: <img src=x onerror=alert(1)> discovered in wild.",
        "schema_type": "Article",
        "xss_payload": "<img",
    },
    {
        "notes": "invalid schema_type must raise ValueError",
        "text": "Some text.",
        "schema_type": "<script>alert(1)</script>",
        "expect_error": ValueError,
    },
    {
        "notes": "oversized input must raise ValueError",
        "text": "a" * 100_001,
        "schema_type": None,
        "expect_error": ValueError,
    },
    {
        "notes": "empty string returns Thing",
        "text": "",
        "schema_type": None,
        "must_contain": {"@type": "Thing"},
    },
    {
        "notes": "whitespace-only string treated as empty",
        "text": "   \n\t  ",
        "schema_type": None,
        "must_contain": {"@type": "Thing"},
    },
    {
        "notes": "unicode input — Japanese characters don't crash",
        "text": "PyCon JP 2025 のイベントは東京で開催されます。tickets available at https://pycon.jp.",
        "schema_type": "Event",
        "must_contain": {"@type": "Event"},
    },
    {
        "notes": "absurd duration integer is capped",
        "text": "Recipe: Serves 1. Bake for 999999999999 hours.",
        "schema_type": "Recipe",
        "must_contain": {"totalTime": "PT99999H"},
    },
]

# ---------------------------------------------------------------------------
# HELPER UNIT TEST DATA
# ---------------------------------------------------------------------------

ISOIFY_DATE_CASES = [
    ("03/15/2025",    "2025-03-15"),
    ("03-15-2025",    "2025-03-15"),
    ("March 15, 2025","2025-03-15"),
    ("Mar 15, 2025",  "2025-03-15"),
    ("2025-03-15",    "2025-03-15"),
    ("2025/03/15",    "2025-03-15"),
    ("not a date",    "not a date"),   # graceful fallback
]

ISO_DURATION_CASES = [
    ("30",  "minute", "PT30M"),
    ("2",   "hours",  "PT2H"),
    ("45",  "min",    "PT45M"),
    ("90",  "sec",    "PT90S"),
    ("1",   "hr",     "PT1H"),
    # Cap enforced
    ("999999999", "hours", "PT99999H"),
]

DETECT_CURRENCY_CASES = [
    ("$19.99",          "USD"),
    ("19.99 USD",       "USD"),
    ("49.99 EUR",       "EUR"),
    ("99.99 GBP",       "GBP"),
    ("19 dollars",      "USD"),
    ("free",            "USD"),   # default fallback
]

CLEAN_CASES = [
    ("  hello   world  ", "hello world"),
    ("line1\nline2",       "line1 line2"),
    ("a\t\tb",             "a b"),
    ("",                   ""),
]

# ---------------------------------------------------------------------------
# MAP_MULTIPLE cases — ensure top result matches expected type
# ---------------------------------------------------------------------------

MAP_MULTIPLE_CASES = [
    {
        "notes": "recipe text scores Recipe highest",
        "text": (
            "Banana Bread recipe. Serves 8. Ingredients: 3 bananas, "
            "1 cup flour, bake for 60 minutes."
        ),
        "top_type": "Recipe",
    },
    {
        "notes": "job ad scores JobPosting highest",
        "text": (
            "Hiring now! Position: Data Engineer. Salary: $120,000. "
            "Apply with your resume. Qualifications: Python, SQL."
        ),
        "top_type": "JobPosting",
    },
]
