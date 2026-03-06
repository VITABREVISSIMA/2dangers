"""
tests/fixtures/e2e_cases.py

End-to-end snapshot corpus.  Every entry maps a realistic English sentence (or
paragraph) to the *exact* JSON-LD dict that TextToSchemaMapper.map() must
produce in heuristics-only mode (no spaCy).  Outputs were captured by running
the live mapper and are pinned here so regressions are caught immediately.

Structure of each entry
-----------------------
text        : str   - raw input
schema_type : str | None
                    - forced type; None → auto-detect
expected    : dict  - full expected dict (compared with ==)
notes       : str   - what this case exercises
"""

# ---------------------------------------------------------------------------
# Forced-type end-to-end snapshots
# ---------------------------------------------------------------------------

FORCED_TYPE_CASES = [
    # ── Person ──────────────────────────────────────────────────────────────
    {
        "notes": "Person — email, phone, url all extracted",
        "schema_type": "Person",
        "text": (
            "Dr. Amelia Watson is a cardiologist at Johns Hopkins Hospital in "
            "Baltimore, MD. Reach her at a.watson@jhu.edu or (410) 955-5000. "
            "More at https://hopkinsmedicine.org/amelia-watson"
        ),
        "expected": {
            "@context": "https://schema.org",
            "@type": "Person",
            "email": "a.watson@jhu.edu",
            "telephone": "(410) 955-5000",
            "url": "https://hopkinsmedicine.org/amelia-watson",
        },
    },

    # ── Organization ────────────────────────────────────────────────────────
    {
        "notes": "Organization — email and url extracted; zip/state in text ignored (no address extractor on Org)",
        "schema_type": "Organization",
        "text": (
            "Horizon Energy Inc. was founded in 2001 and is headquartered in "
            "Houston, TX 77002. For inquiries email contact@horizonenergy.com "
            "or visit https://horizonenergy.com"
        ),
        "expected": {
            "@context": "https://schema.org",
            "@type": "Organization",
            "email": "contact@horizonenergy.com",
            "url": "https://horizonenergy.com",
        },
    },

    # ── Event ───────────────────────────────────────────────────────────────
    {
        "notes": "Event — two dates → startDate + endDate; url captured",
        "schema_type": "Event",
        "text": (
            "DjangoCon Europe 2025 takes place June 4, 2025 through "
            "June 8, 2025 in Dublin, Ireland. "
            "Register at https://djangocon.eu/2025"
        ),
        "expected": {
            "@context": "https://schema.org",
            "@type": "Event",
            "startDate": "2025-06-04",
            "endDate": "2025-06-08",
            "url": "https://djangocon.eu/2025",
        },
    },

    # ── Product ─────────────────────────────────────────────────────────────
    {
        "notes": "Product — USD price parsed into Offer sub-object; url captured",
        "schema_type": "Product",
        "text": (
            "Buy the Sony WH-1000XM5 noise-cancelling headphones for $349.99. "
            "Free 2-day shipping. "
            "Order now at https://buy.example.com/wh1000xm5"
        ),
        "expected": {
            "@context": "https://schema.org",
            "@type": "Product",
            "offers": {
                "@type": "Offer",
                "price": "349.99",
                "priceCurrency": "USD",
            },
            "url": "https://buy.example.com/wh1000xm5",
        },
    },

    # ── Review ──────────────────────────────────────────────────────────────
    {
        "notes": "Review — slash-style rating (4/5); full text in reviewBody",
        "schema_type": "Review",
        "text": (
            "Giving this espresso machine 4 out of 5 stars. "
            "Pulls a rich shot and heats up in 20 seconds. "
            "Docking one star because the water tank is small."
        ),
        "expected": {
            "@context": "https://schema.org",
            "@type": "Review",
            "reviewRating": {
                "@type": "Rating",
                "ratingValue": "4",
                "bestRating": "5",
            },
            "reviewBody": (
                "Giving this espresso machine 4 out of 5 stars. "
                "Pulls a rich shot and heats up in 20 seconds. "
                "Docking one star because the water tank is small."
            ),
        },
    },

    # ── Recipe ──────────────────────────────────────────────────────────────
    {
        "notes": "Recipe — name, four ingredients, duration, yield all extracted",
        "schema_type": "Recipe",
        "text": (
            "Blueberry Banana Smoothie. Serves 2.\n"
            "- 1 cup frozen blueberries\n"
            "- 2 ripe bananas\n"
            "- 1 cup almond milk\n"
            "- 1 tablespoon honey\n"
            "Blend for 1 minute until smooth."
        ),
        "expected": {
            "@context": "https://schema.org",
            "@type": "Recipe",
            "name": "Blueberry Banana Smoothie",
            "recipeIngredient": [
                "1 cup frozen blueberries",
                "2 ripe bananas",
                "1 cup almond milk",
                "1 tablespoon honey",
            ],
            "totalTime": "PT1M",
            "recipeYield": "2",
        },
    },

    # ── Article ─────────────────────────────────────────────────────────────
    {
        "notes": "Article — headline (first sentence), articleBody, url",
        "schema_type": "Article",
        "text": (
            "Scientists at CERN announce discovery of a new particle. "
            "Published by Nature on April 1, 2025. "
            "The research team says this finding could reshape our understanding "
            "of the Standard Model. "
            "More at https://nature.com/cern-2025"
        ),
        "expected": {
            "@context": "https://schema.org",
            "@type": "Article",
            "headline": "Scientists at CERN announce discovery of a new particle.",
            "articleBody": (
                "Scientists at CERN announce discovery of a new particle. "
                "Published by Nature on April 1, 2025. "
                "The research team says this finding could reshape our understanding "
                "of the Standard Model. "
                "More at https://nature.com/cern-2025"
            ),
            "url": "https://nature.com/cern-2025",
        },
    },

    # ── LocalBusiness ───────────────────────────────────────────────────────
    {
        "notes": "LocalBusiness — address (zip + state), phone, email, hours",
        "schema_type": "LocalBusiness",
        "text": (
            "The Rusty Anchor Pub is open 11am - 11pm daily. "
            "Find us at 22 Harbour Road, Portland, OR 97201. "
            "Call (503) 555-0198 or email info@rustyanchor.com"
        ),
        "expected": {
            "@context": "https://schema.org",
            "@type": "LocalBusiness",
            "address": {
                "@type": "PostalAddress",
                "postalCode": "97201",
                "addressRegion": "OR",
            },
            "telephone": "(503) 555-0198",
            "email": "info@rustyanchor.com",
            "openingHours": "11am - 11pm",
        },
    },

    # ── FAQPage ─────────────────────────────────────────────────────────────
    {
        "notes": "FAQPage — two Q:/A: pairs produce two mainEntity entries",
        "schema_type": "FAQPage",
        "text": (
            "Q: How do I reset my password? "
            "A: Click the Forgot Password link on the login page and follow "
            "the email instructions. "
            "Q: Can I change my username? "
            "A: Yes, go to Account Settings and select Edit Profile."
        ),
        "expected": {
            "@context": "https://schema.org",
            "@type": "FAQPage",
            "mainEntity": [
                {
                    "@type": "Question",
                    "name": "How do I reset my password?",
                    "acceptedAnswer": {
                        "@type": "Answer",
                        "text": (
                            "Click the Forgot Password link on the login page "
                            "and follow the email instructions."
                        ),
                    },
                },
                {
                    "@type": "Question",
                    "name": "Can I change my username?",
                    "acceptedAnswer": {
                        "@type": "Answer",
                        "text": "Yes, go to Account Settings and select Edit Profile.",
                    },
                },
            ],
        },
    },

    # ── JobPosting ──────────────────────────────────────────────────────────
    {
        "notes": "JobPosting — salary, title, description all extracted",
        "schema_type": "JobPosting",
        "text": (
            "We are hiring a Senior DevOps Engineer at CloudStack Ltd. "
            "Position: Senior DevOps Engineer. "
            "Salary: $145,000 per year. "
            "Location: Austin, TX. "
            "Qualifications: 5+ years Kubernetes experience. "
            "Apply at https://jobs.cloudstack.io"
        ),
        "expected": {
            "@context": "https://schema.org",
            "@type": "JobPosting",
            "baseSalary": {
                "@type": "MonetaryAmount",
                "value": "145000",
                "currency": "USD",
            },
            "title": "Senior DevOps Engineer",
            "description": (
                "We are hiring a Senior DevOps Engineer at CloudStack Ltd. "
                "Position: Senior DevOps Engineer. "
                "Salary: $145,000 per year. "
                "Location: Austin, TX. "
                "Qualifications: 5+ years Kubernetes experience. "
                "Apply at https://jobs.cloudstack.io"
            ),
        },
    },
]


# ---------------------------------------------------------------------------
# Auto-detection end-to-end snapshots (no schema_type forced)
# ---------------------------------------------------------------------------

AUTO_DETECT_E2E_CASES = [
    {
        "notes": "auto → Recipe: keyword 'recipe' + ingredient list",
        "text": (
            "Banana Pancakes. Serves 4.\n"
            "- 2 ripe bananas\n"
            "- 1 cup all-purpose flour\n"
            "- 1 large egg\n"
            "- 1 cup milk\n"
            "Cook each pancake for 2 minutes per side."
        ),
        "expected": {
            "@context": "https://schema.org",
            "@type": "Recipe",
            "name": "Banana Pancakes",
            "recipeIngredient": [
                "2 ripe bananas",
                "1 cup all-purpose flour",
                "1 large egg",
                "1 cup milk",
            ],
            "totalTime": "PT2M",
            "recipeYield": "4",
        },
    },
    {
        "notes": "auto → Event: keyword 'takes place' + two dates + url",
        "text": (
            "PyCon AU 2025 takes place August 22, 2025 through August 25, 2025. "
            "Venue: ICC Sydney, NSW. "
            "Register at https://2025.pycon.org.au"
        ),
        "expected": {
            "@context": "https://schema.org",
            "@type": "Event",
            "startDate": "2025-08-22",
            "endDate": "2025-08-25",
            "url": "https://2025.pycon.org.au",
        },
    },
    {
        "notes": "auto → Review: 'stars' keyword + perfect score",
        "text": (
            "This noise-cancelling headset deserves 5 out of 5 stars. "
            "Crystal-clear audio on every call."
        ),
        "expected": {
            "@context": "https://schema.org",
            "@type": "Review",
            "reviewRating": {
                "@type": "Rating",
                "ratingValue": "5",
                "bestRating": "5",
            },
            "reviewBody": (
                "This noise-cancelling headset deserves 5 out of 5 stars. "
                "Crystal-clear audio on every call."
            ),
        },
    },
    {
        "notes": "auto → JobPosting: 'hiring' + 'position' + salary",
        "text": (
            "Now hiring a Backend Engineer. "
            "Position: Backend Engineer. "
            "Salary: $130,000. "
            "Qualifications: 3+ years Python."
        ),
        "expected": {
            "@context": "https://schema.org",
            "@type": "JobPosting",
            "baseSalary": {
                "@type": "MonetaryAmount",
                "value": "130000",
                "currency": "USD",
            },
            "title": "Backend Engineer",
            "description": (
                "Now hiring a Backend Engineer. "
                "Position: Backend Engineer. "
                "Salary: $130,000. "
                "Qualifications: 3+ years Python."
            ),
        },
    },
    {
        "notes": "auto → FAQPage: Q:/A: pattern wins over generic signals",
        "text": (
            "Q: What is JSON-LD? "
            "A: A lightweight Linked Data format. "
            "Q: Is it widely adopted? "
            "A: Yes, it is supported by Google Search."
        ),
        "expected": {
            "@context": "https://schema.org",
            "@type": "FAQPage",
            "mainEntity": [
                {
                    "@type": "Question",
                    "name": "What is JSON-LD?",
                    "acceptedAnswer": {
                        "@type": "Answer",
                        "text": "A lightweight Linked Data format.",
                    },
                },
                {
                    "@type": "Question",
                    "name": "Is it widely adopted?",
                    "acceptedAnswer": {
                        "@type": "Answer",
                        "text": "Yes, it is supported by Google Search.",
                    },
                },
            ],
        },
    },
    {
        "notes": "auto → LocalBusiness: 'open' + 'hours' + address cues",
        "text": (
            "Pixel Grind Coffee is open 7am - 5pm daily. "
            "Visit us at 800 Broadway, Denver, CO 80203. "
            "Call (720) 555-3344"
        ),
        "expected": {
            "@context": "https://schema.org",
            "@type": "LocalBusiness",
            "address": {
                "@type": "PostalAddress",
                "postalCode": "80203",
                "addressRegion": "CO",
            },
            "telephone": "(720) 555-3344",
            "openingHours": "7am - 5pm",
        },
    },
]


# ---------------------------------------------------------------------------
# to_json() HTML-safety snapshots
# (exact JSON strings produced by to_json(), with dangerous chars escaped)
# ---------------------------------------------------------------------------

TO_JSON_ESCAPE_CASES = [
    {
        "notes": "< and > in FAQ question/answer are escaped to \\u003c / \\u003e",
        "schema_type": "FAQPage",
        "text": (
            "Q: What does <br> do in HTML? "
            "A: It inserts a line break. "
            "Q: Is it self-closing? "
            "A: Yes, write it as <br />."
        ),
        "expected_json": (
            '{\n'
            '  "@context": "https://schema.org",\n'
            '  "@type": "FAQPage",\n'
            '  "mainEntity": [\n'
            '    {\n'
            '      "@type": "Question",\n'
            '      "name": "What does \\u003cbr\\u003e do in HTML?",\n'
            '      "acceptedAnswer": {\n'
            '        "@type": "Answer",\n'
            '        "text": "It inserts a line break."\n'
            '      }\n'
            '    },\n'
            '    {\n'
            '      "@type": "Question",\n'
            '      "name": "Is it self-closing?",\n'
            '      "acceptedAnswer": {\n'
            '        "@type": "Answer",\n'
            '        "text": "Yes, write it as \\u003cbr /\\u003e."\n'
            '      }\n'
            '    }\n'
            '  ]\n'
            '}'
        ),
    },
    {
        "notes": "& in reviewBody escaped to \\u0026; ' escaped to \\u0027",
        "schema_type": "Review",
        "text": (
            "Tom & Jerry is a classic 5 out of 5 stars animated series. "
            "Don't miss it."
        ),
        "expected_json": (
            '{\n'
            '  "@context": "https://schema.org",\n'
            '  "@type": "Review",\n'
            '  "reviewRating": {\n'
            '    "@type": "Rating",\n'
            '    "ratingValue": "5",\n'
            '    "bestRating": "5"\n'
            '  },\n'
            '  "reviewBody": "Tom \\u0026 Jerry is a classic 5 out of 5 stars '
            'animated series. Don\\u0027t miss it."\n'
            '}'
        ),
    },
    {
        "notes": "</script> injection in Article headline is fully neutered",
        "schema_type": "Article",
        "text": (
            "Alert: </script><script>alert(1)</script> discovered in wild. "
            "Security researchers urge immediate patching."
        ),
        "expected_json": (
            '{\n'
            '  "@context": "https://schema.org",\n'
            '  "@type": "Article",\n'
            '  "headline": "Alert: \\u003c/script\\u003e\\u003cscript\\u003e'
            'alert(1)\\u003c/script\\u003e discovered in wild.",\n'
            '  "articleBody": "Alert: \\u003c/script\\u003e\\u003cscript\\u003e'
            'alert(1)\\u003c/script\\u003e discovered in wild. '
            'Security researchers urge immediate patching."\n'
            '}'
        ),
    },
]
